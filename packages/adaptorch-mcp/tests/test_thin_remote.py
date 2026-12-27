from __future__ import annotations

import io
import json
import subprocess
import sys
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient

from adaptorch_client.provider import ProviderCredential
from adaptorch_client.transport import RequestSpec
from adaptorch_mcp.thin_http import create_remote_http_app
from adaptorch_mcp.thin_remote import RemoteMCPServer
from adaptorch_mcp.thin_runtime import run_remote_main
from adaptorch_mcp.thin_stdio import read_message, serve_stdio, write_message

_ANNOTATIONS = {
    "title": "Remote tool",
    "readOnlyHint": False,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}


class _Transport:
    def __init__(self) -> None:
        self.specs: list[RequestSpec] = []
        self.closed = False

    def close(self) -> None:
        self.closed = True

    def request(self, spec: RequestSpec) -> dict[str, Any]:
        self.specs.append(spec)
        request = spec.payload or {}
        request_id = request.get("id")
        method = request.get("method")
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "serverInfo": {"name": "private-core", "version": "internal"},
                    "capabilities": {"tools": {}, "completions": {}},
                },
            }
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "adaptorch_run",
                            "description": "Run remotely",
                            "inputSchema": {
                                "type": "object",
                                "properties": {"prompt": {"type": "string"}},
                                "additionalProperties": False,
                            },
                            "annotations": _ANNOTATIONS,
                        },
                        {
                            "name": "adaptorch_get_traces",
                            "description": "Internal only",
                            "inputSchema": {
                                "type": "object",
                                "additionalProperties": False,
                            },
                            "annotations": _ANNOTATIONS,
                        },
                    ]
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": "{}"}],
            },
        }


def _call(server: RemoteMCPServer, method: str, **params: Any) -> dict[str, Any]:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": 1, "method": method}
    if method == "tools/call":
        message["params"] = {"name": params.pop("name"), "arguments": params}
    elif params:
        message["params"] = params
    response = server.handle_message(message)
    assert response is not None
    return response


def test_remote_tools_are_projected_without_a_local_engine() -> None:
    transport = _Transport()
    server = RemoteMCPServer(transport)
    response = _call(server, "tools/list")
    names = [tool["name"] for tool in response["result"]["tools"]]
    assert names == ["adaptorch_run"]
    assert transport.specs[0].path == "/v1/mcp"


def test_byok_is_scoped_to_run_and_unknown_tools_do_not_leave_the_process() -> None:
    transport = _Transport()
    credential = ProviderCredential("openai", "gpt-test", "secret")
    server = RemoteMCPServer(transport, provider_credential=credential)
    _call(server, "tools/call", name="adaptorch_run", prompt="test")
    assert transport.specs[-1].provider_credential is credential
    before = len(transport.specs)
    response = _call(server, "tools/call", name="adaptorch_get_traces")
    assert response["error"]["code"] == -32601
    assert len(transport.specs) == before
    rejected = _call(
        server,
        "tools/call",
        name="adaptorch_run",
        prompt="test",
        verification_commands=["pytest"],
    )
    assert rejected["error"]["code"] == -32602
    assert len(transport.specs) == before


def test_recheck_forwards_byok_and_projects_only_receipt_fields() -> None:
    class Transport(_Transport):
        def request(self, spec: RequestSpec) -> dict[str, Any]:
            response = super().request(spec)
            response["result"]["content"][0]["text"] = json.dumps(
                {
                    "verdict": "unknown",
                    "input_tokens": None,
                    "output_tokens": None,
                    "elapsed_ms": 10,
                    "private": "must not escape",
                }
            )
            return response

    transport = Transport()
    key = ProviderCredential("openai", "fixture", "dummy")
    server = RemoteMCPServer(transport, provider_credential=key)
    args = {"claim": "A", "quotes": ["A"]}
    result = _call(server, "tools/call", name="adaptorch_recheck_claim", **args)
    assert transport.specs[-1].provider_credential is key
    assert "dummy" not in str(transport.specs[-1].payload)
    assert json.loads(result["result"]["content"][0]["text"]) == {
        "verdict": "unknown",
        "input_tokens": None,
        "output_tokens": None,
        "elapsed_ms": 10,
    }
    assert (
        _call(server, "tools/call", name="adaptorch_recheck_claim", api_key="bad", **args)[
            "error"
        ]["code"]
        == -32602
    )
    assert (
        _call(server, "tools/call", name="adaptorch_recheck_claim", claim="A", quotes=[])[
            "error"
        ]["code"]
        == -32602
    )
    assert len(transport.specs) == 1


def test_get_run_projects_run_output_v1_and_generation_observations() -> None:
    output_payload = {
        "schema_version": "run-output.v1",
        "run_id": "run-out-1",
        "status": "SUCCEEDED",
        "model": "gpt-6-luna",
        "answer": {
            "state": "RECORDED",
            "text": "42",
            "source": "raw_results.final_output",
            "bytes": 2,
            "sha256": "abc123",
        },
        "subtasks": [
            {
                "id": "s1",
                "text": "step output",
                "bytes": 11,
                "truncated": False,
                "display_truncated": False,
                "returned_bytes": 11,
            }
        ],
        "generation": {
            "schema_version": "run-generation.v1",
            "scope": "observed_usage_events",
            "state": "limit_observed",
            "settlement_events": 2,
            "limit_events": 1,
            "stop_events": 1,
            "unknown_events": 0,
        },
        "thought": {
            "state": "RECORDED",
            "visibility": "model_reported",
            "is_evidence": False,
            "segments": [],
            "dropped_segments": 0,
            "notice": "Model-reported reasoning.",
        },
        "ai_generated": True,
        "internal_secret": "must_not_escape",
    }

    class OutputTransport(_Transport):
        def request(self, spec: RequestSpec) -> dict[str, Any]:
            response = super().request(spec)
            response["result"]["content"][0]["text"] = json.dumps(
                {"run_id": "run-out-1", "status": "SUCCEEDED", "output": output_payload}
            )
            return response

    server = RemoteMCPServer(OutputTransport())
    result = _call(
        server, "tools/call", name="adaptorch_get_run", run_id="run-out-1", include_output=True
    )
    body = json.loads(result["result"]["content"][0]["text"])
    assert body["output"]["generation"]["state"] == "limit_observed"
    assert body["output"]["subtasks"][0]["display_truncated"] is False
    assert body["output"]["subtasks"][0]["returned_bytes"] == 11
    assert "internal_secret" not in body["output"]
    assert result["result"]["structuredContent"] == body

    # Malformed thought claiming is_evidence=True drops optional output without losing run summary.
    bad_output = {**output_payload, "thought": {**output_payload["thought"], "is_evidence": True}}

    class BadOutputTransport(_Transport):
        def request(self, spec: RequestSpec) -> dict[str, Any]:
            response = super().request(spec)
            response["result"]["content"][0]["text"] = json.dumps(
                {"run_id": "run-out-1", "status": "SUCCEEDED", "output": bad_output}
            )
            return response

    bad_result = _call(
        RemoteMCPServer(BadOutputTransport()),
        "tools/call",
        name="adaptorch_get_run",
        run_id="run-out-1",
        include_output=True,
    )
    bad_body = json.loads(bad_result["result"]["content"][0]["text"])
    assert bad_body["status"] == "SUCCEEDED"
    assert bad_body["output"] is None


def test_plan_catalog_preserves_annual_price_and_trial_days() -> None:
    class CatalogTransport(_Transport):
        def request(self, spec: RequestSpec) -> dict[str, Any]:
            response = super().request(spec)
            response["result"]["content"][0]["text"] = json.dumps(
                {
                    "schemaVersion": "adaptorch.cloud_plan_catalog.v1",
                    "catalogVersion": "2026-11-24.starter-retired",
                    "billingCycle": "monthly",
                    "currency": "USD",
                    "sourceOfTruth": ["src/adaptorch/plan_catalog.py"],
                    "plans": [
                        {
                            "level": "pro",
                            "name": "Pro",
                            "positioning": "Active routing control",
                            "monthly_price_usd": 39,
                            "annual_price_usd": 397.8,
                            "trial_days": 3,
                            "monthly_calls": 200,
                            "features": ["200 calls monthly"],
                            "cta": "Start free trial",
                            "internal_flag": True,
                        }
                    ],
                    "notes": ["Open-source/self-host use remains free."],
                }
            )
            return response

    result = _call(RemoteMCPServer(CatalogTransport()), "tools/call", name="adaptorch_plan_catalog")
    body = json.loads(result["result"]["content"][0]["text"])
    plan = body["plans"][0]
    assert plan["annual_price_usd"] == 397.8
    assert plan["trial_days"] == 3
    assert "internal_flag" not in plan


def test_initialize_hides_upstream_server_identity() -> None:
    server = RemoteMCPServer(_Transport())
    response = _call(server, "initialize")
    assert response["result"]["serverInfo"]["name"] == "adaptorch-mcp"
    assert "completions" not in response["result"]["capabilities"]


def test_public_package_import_does_not_load_private_engine() -> None:
    script = """
import sys
class Block:
    def find_spec(self, name, path=None, target=None):
        if name == 'adaptorch' or name.startswith('adaptorch.'):
            raise ModuleNotFoundError('private engine import attempted')
        return None
sys.meta_path.insert(0, Block())
sys.path.insert(0, 'packages/adaptorch-mcp/src')
sys.path.insert(0, 'packages/adaptorch-client/src')
import adaptorch_mcp.cli
import adaptorch_mcp.thin_runtime
print('ok')
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=".",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"


def test_stdio_and_http_use_only_the_remote_transport() -> None:
    transport = _Transport()
    server = RemoteMCPServer(transport)
    input_stream = io.BytesIO(b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n')
    output_stream = io.BytesIO()
    assert serve_stdio(server, input_stream=input_stream, output_stream=output_stream) == 0
    assert json.loads(output_stream.getvalue())["result"]["tools"][0]["name"] == "adaptorch_run"
    assert transport.closed
    framed = io.BytesIO()
    write_message(framed, {"jsonrpc": "2.0", "id": 1}, framing="content-length")
    assert read_message(io.BytesIO(framed.getvalue()), framing="content-length") == {
        "jsonrpc": "2.0",
        "id": 1,
    }
    http_server = RemoteMCPServer(_Transport())
    with TestClient(
        create_remote_http_app(server=http_server, auth_token="client-token")
    ) as client:
        unauthorized = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert unauthorized.status_code == 401
        response = client.post(
            "/mcp",
            headers={"Authorization": "Bearer client-token"},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        )
        assert response.status_code == 200
        assert response.json()["result"]["tools"][0]["name"] == "adaptorch_run"


def test_cli_constructs_remote_client_without_contacting_it() -> None:
    server = RemoteMCPServer(_Transport())
    with (
        patch(
            "adaptorch_mcp.thin_runtime.RemoteMCPServer.from_config", return_value=server
        ) as factory,
        patch("adaptorch_mcp.thin_stdio.serve_stdio", return_value=0) as serve,
    ):
        result = run_remote_main([], env={"ADAPTORCH_CONTROL_PLANE_TOKEN": "service-token"})
    assert result == 0
    assert factory.call_args.kwargs["api_token"] == "service-token"
    assert serve.call_args.kwargs["framing"] == "newline"


def test_host_orchestrate_protocol_instructions_and_client_headers() -> None:
    class _HostTransport(_Transport):
        def request(self, spec: RequestSpec) -> dict[str, Any]:
            self.specs.append(spec)
            req = spec.payload or {}
            req_id = req.get("id")
            method = req.get("method")
            if method == "initialize":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2025-11-25",
                        "serverInfo": {"name": "private-core", "version": "0.1.2"},
                        "capabilities": {"tools": {}, "resources": {}},
                        "instructions": "Use adaptorch_host_orchestrate with zero BYOK.",
                    },
                }
            if method == "resources/read":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "contents": [
                            {
                                "uri": "adaptorch://host-protocol",
                                "mimeType": "application/json",
                                "text": json.dumps(
                                    {
                                        "schema_version": "adaptorch.host_protocol.v1",
                                        "byok_supported": False,
                                        "zero_byok": True,
                                        "entry_tool": "adaptorch_host_orchestrate",
                                        "prompt_name": "adaptorch_host_orchestrate_prompt",
                                        "resource_uri": "adaptorch://host-protocol",
                                        "workflow": [
                                            {"step": 1, "action": "plan", "description": "Plan."}
                                        ],
                                        "claim_boundary": {
                                            "zero_byok": True,
                                            "is_correctness_proof": False,
                                            "generator": "host_llm",
                                            "network_calls": 0,
                                        },
                                    }
                                ),
                            }
                        ]
                    },
                }
            if method == "tools/call":
                name = req["params"]["name"]
                if name == "adaptorch_host_orchestrate":
                    action = req["params"]["arguments"]["action"]
                    if action == "plan":
                        body = {
                            "schema_version": "adaptorch.host_plan.v1",
                            "goal": "verify",
                            "topology": "sequential",
                            "synthesis_mode": "robust",
                            "recommended_candidate_count": 2,
                            "recommended_roles": ["proposer", "critic"],
                            "orchestration_verdict": "no_extra_spend",
                            "orchestration_action": "proceed",
                            "dag_features": {"node_count": 2, "bottleneck_coupling": 0.3},
                            "host_instructions": ["Generate 2 candidates."],
                            "plan_digest": "sha256:abc",
                            "claim_boundary": {
                                "zero_byok": True,
                                "is_correctness_proof": False,
                                "generator": "host_llm",
                                "network_calls": 0,
                            },
                        }
                    else:
                        body = {
                            "schema_version": "adaptorch.host_synthesis.v1",
                            "plan_digest": "sha256:abc",
                            "selected_output": "Final answer: 42",
                            "selected_candidate_id": "c1",
                            "consistency": 1.0,
                            "effective_independent_candidates": 2.0,
                            "reroute_recommended": False,
                            "reroute_directive": None,
                            "joint_gate": {
                                "admitted": True,
                                "blocking_reasons": [],
                                "claim_boundary": {
                                    "zero_byok": True,
                                    "is_correctness_proof": False,
                                    "generator": "host_llm",
                                    "network_calls": 0,
                                },
                            },
                            "next_action": "accept",
                            "focus_hint": "Proceed.",
                            "receipt_digest": "sha256:def",
                            "diagnostics": {"internal_only": "must-be-dropped"},
                            "claim_boundary": {
                                "zero_byok": True,
                                "is_correctness_proof": False,
                                "generator": "host_llm",
                                "network_calls": 0,
                            },
                        }
                    return {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": json.dumps(body)}]},
                    }
                if name == "adaptorch_usage":
                    return {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(
                                        {
                                            "tenant_id": "t1",
                                            "plan_level": "plus",
                                            "period": "2026-12",
                                            "used": 1,
                                            "limit": 150,
                                            "remaining": 149,
                                            "trial_used": 1,
                                            "trial_limit": 5,
                                            "trial_remaining": 4,
                                            "trial_model": "gpt-4.1-mini",
                                        }
                                    ),
                                }
                            ]
                        },
                    }
            return super().request(spec)

    transport = _HostTransport()
    cred = ProviderCredential("openai", "fixture", "secret")
    server = RemoteMCPServer(transport, provider_credential=cred)
    init = _call(
        server,
        "initialize",
        protocolVersion="2025-11-25",
        capabilities={},
        clientInfo={"name": "claude-code", "version": "1.0"},
    )
    assert init["result"]["protocolVersion"] == "2025-11-25"
    assert "zero BYOK" in init["result"]["instructions"]
    assert transport.specs[-1].headers is not None
    assert transport.specs[-1].headers["X-MCP-Client-Name"] == "claude-code"
    assert transport.specs[-1].headers["X-Request-ID"].startswith("mcp-")

    proto = _call(server, "resources/read", uri="adaptorch://host-protocol")
    proto_body = json.loads(proto["result"]["contents"][0]["text"])
    assert proto_body["schema_version"] == "adaptorch.host_protocol.v1"

    plan = _call(
        server,
        "tools/call",
        name="adaptorch_host_orchestrate",
        action="plan",
        goal="verify",
    )
    assert transport.specs[-1].provider_credential is None
    plan_body = json.loads(plan["result"]["content"][0]["text"])
    assert plan_body["dag_features"]["bottleneck_coupling"] == 0.3

    synth = _call(
        server,
        "tools/call",
        name="adaptorch_host_orchestrate",
        action="synthesize",
        candidates=[{"candidate_id": "c1", "output": "Final answer: 42", "confidence": 0.9}],
    )
    assert transport.specs[-1].provider_credential is None
    synth_body = json.loads(synth["result"]["content"][0]["text"])
    assert synth_body["selected_output"] == "Final answer: 42"
    assert "diagnostics" not in synth_body

    bad_host = _call(
        server,
        "tools/call",
        name="adaptorch_host_orchestrate",
        action="synthesize",
        candidates=[{"candidate_id": "c1", "output": "ok", "confidence": True}],
    )
    assert bad_host["error"]["code"] == -32602

    usage = _call(server, "tools/call", name="adaptorch_usage")
    usage_body = json.loads(usage["result"]["content"][0]["text"])
    assert usage_body["trial_remaining"] == 4
    assert usage_body["trial_model"] == "gpt-4.1-mini"


def test_stdio_content_length_eof_truncation_and_duplicate_header() -> None:
    assert read_message(io.BytesIO(b""), framing="content-length") is None

    out = io.BytesIO()
    truncated = io.BytesIO(b"Content-Length: 10\r\n")
    assert (
        serve_stdio(
            RemoteMCPServer.discovery_only(),
            framing="content-length",
            input_stream=truncated,
            output_stream=out,
        )
        == 0
    )
    err_lines = [json.loads(line) for line in out.getvalue().split(b"\r\n\r\n")[1:]]
    assert len(err_lines) == 1
    assert err_lines[0]["error"]["code"] == -32700

    out_body = io.BytesIO()
    incomplete = io.BytesIO(b"Content-Length: 10\r\n\r\n{}")
    assert (
        serve_stdio(
            RemoteMCPServer.discovery_only(),
            framing="content-length",
            input_stream=incomplete,
            output_stream=out_body,
        )
        == 0
    )
    assert out_body.getvalue().count(b"-32700") == 1

    try:
        read_message(
            io.BytesIO(b"Content-Length: 999\r\nContent-Length: 2\r\n\r\n{}"),
            framing="content-length",
        )
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate Content-Length must fail closed")


def test_stdio_drains_oversized_newline_frame_and_rejects_strict_json() -> None:
    smuggled = b"A" * (1024 * 1024 + 2) + b'{"jsonrpc":"2.0","id":77,"method":"ping"}\n'
    second = b'{"jsonrpc":"2.0","id":88,"method":"ping"}\n'
    out = io.BytesIO()
    assert (
        serve_stdio(
            RemoteMCPServer.discovery_only(),
            framing="newline",
            input_stream=io.BytesIO(smuggled + second),
            output_stream=out,
        )
        == 0
    )
    responses = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
    assert [r.get("id") for r in responses] == [None, 88]
    assert responses[0]["error"]["code"] == -32700
    assert responses[1]["result"] == {}

    deep_obj = ('{"a":' * 70 + "1" + "}" * 70).encode() + b"\n"
    for bad in (
        deep_obj,
        b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":NaN}}\n',
        b'{"jsonrpc":"2.0","id":1,"id":2,"method":"ping"}\n',
    ):
        try:
            read_message(io.BytesIO(bad), framing="newline")
        except ValueError:
            pass
        else:
            raise AssertionError(f"strict JSON check did not reject {bad[:60]!r}")


def test_http_rejects_negative_content_length_and_non_strict_json() -> None:
    app = create_remote_http_app(server=RemoteMCPServer.discovery_only(), auth_token="tok")
    with TestClient(app, raise_server_exceptions=False) as client:
        neg = client.post(
            "/mcp",
            headers={"Authorization": "Bearer tok", "Content-Length": "-5"},
            content=b"{}",
        )
        assert neg.status_code == 400
        assert neg.json() == {"error": "invalid_content_length"}

        deep_obj = ('{"a":' * 70 + "1" + "}" * 70).encode()
        for bad in (
            deep_obj,
            b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":NaN}}',
            b'{"jsonrpc":"2.0","id":1,"id":2,"method":"ping"}',
        ):
            res = client.post("/mcp", headers={"Authorization": "Bearer tok"}, content=bad)
            assert res.status_code == 400
            assert res.json()["error"]["code"] == -32700

        arr = client.post("/mcp", headers={"Authorization": "Bearer tok"}, content=b"[1,2]")
        assert arr.status_code == 400
        assert arr.json()["error"]["code"] == -32600
