from __future__ import annotations

import json
from typing import Any

from adaptorch_client.transport import RequestSpec
from adaptorch_mcp.thin_remote import RemoteMCPServer, discovery_catalog

NAME = "adaptorch_navigate_evidence"
ARGS = {"tenant_id": "org", "workspace_id": "default", "question": "When?",
        "evidence_pack": [{"source_id": "n", "chunk": "1", "evidence_text": "Friday"}]}


class Transport:
    def __init__(self) -> None:
        self.calls = 0
        self.tenant = "org"

    def close(self) -> None:
        pass

    def request(self, spec: RequestSpec) -> dict[str, Any]:
        assert spec.provider_credential is None
        self.calls += 1
        graph = {"tenant_id": self.tenant, "workspace_id": "default", "question": "When?",
                 "schema": "adaptorch-workspace-graph-v1", "edges": [],
                 "nodes": [{"id": 1, "source_id": "n", "page": None, "chunk": "1",
                            "text": "Friday", "rank": None, "quote": None}]}
        return {"jsonrpc": "2.0", "id": 1, "result": {
            "content": [{"type": "text", "text": json.dumps(graph)}], "extra": "untrusted",
        }}


def test_discovery_advertises_both_scope_fields_and_requires_auth() -> None:
    tool = next(t for t in discovery_catalog() if t["name"] == NAME)
    assert {"tenant_id", "workspace_id"} <= set(tool["inputSchema"]["required"])
    response = RemoteMCPServer.discovery_only().handle_message({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": NAME, "arguments": ARGS},
    })
    assert response and response["error"]["code"] == -32001


def test_forward_only_valid_graphs_with_matching_request() -> None:
    remote = Transport()
    server = RemoteMCPServer(remote)
    message = {"jsonrpc": "2.0", "method": "tools/call", "id": 1,
               "params": {"name": NAME, "arguments": ARGS}}
    result = server.handle_message(message)
    assert result and "Friday" in str(result["result"]) and "untrusted" not in str(result)
    remote.tenant = "other"
    rejected = server.handle_message(message)
    assert rejected and "error" in rejected and "Friday" not in str(rejected)
    for extra in ({"tenant_id": None}, {"question": ""}, {"owner": "unexpected"}):
        rejected = server.handle_message({
            **message, "params": {"name": NAME, "arguments": {**ARGS, **extra}},
        })
        assert rejected and rejected["error"]["code"] == -32602
    assert remote.calls == 2
