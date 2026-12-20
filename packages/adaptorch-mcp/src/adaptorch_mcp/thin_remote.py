"""Remote-only JSON-RPC MCP client facade with no private engine imports."""

from __future__ import annotations

import json
from collections.abc import Mapping
from copy import deepcopy
from functools import cache
from importlib.resources import files
from threading import TIMEOUT_MAX
from typing import Any, Final, Protocol, cast
from uuid import uuid4

from adaptorch_client.config import ClientConfig
from adaptorch_client.errors import AdaptOrchAPIError
from adaptorch_client.provider import ProviderCredential
from adaptorch_client.routing import routing_arguments
from adaptorch_client.transport import HTTPTransport, RequestSpec
from adaptorch_client.workspace import WORKSPACE_TOOL, parse_graph, validate_arguments
from adaptorch_mcp import __version__
from adaptorch_mcp.audit_output import AUDIT_TOOL_NAMES, valid_audit_arguments
from adaptorch_mcp.host_orchestration_output import (
    HOST_ORCHESTRATE_TOOL,
    HOST_PROTOCOL_URI,
    valid_host_orchestrate_arguments,
)
from adaptorch_mcp.public_schema import ParentContractError, project_remote_tool
from adaptorch_mcp.response_policy import sanitize_resource_response, sanitize_tool_response

REMOTE_TOOL_NAMES: Final = (
    "adaptorch_run",
    "adaptorch_get_run",
    "adaptorch_get_artifacts",
    "adaptorch_list_runs",
    "adaptorch_cancel_run",
    "adaptorch_server_metrics",
    "adaptorch_capabilities",
    "adaptorch_usage",
    "adaptorch_plan_catalog",
    WORKSPACE_TOOL,
)
CANDIDATE_TOOL_NAMES: Final = ("adaptorch_verify_candidate", "adaptorch_get_verification_report")
ROUTING_TOOL_NAMES: Final = ("adaptorch_route_topology",)
RECHECK_TOOL: Final = "adaptorch_recheck_claim"
_REMOTE_ACCEPTED_TOOLS: Final = (
    REMOTE_TOOL_NAMES
    + CANDIDATE_TOOL_NAMES
    + AUDIT_TOOL_NAMES
    + ROUTING_TOOL_NAMES
    + (RECHECK_TOOL, HOST_ORCHESTRATE_TOOL)
)
_REMOTE_RESOURCES: Final = frozenset(
    {"adaptorch://server-info", "adaptorch://plans/cloud", HOST_PROTOCOL_URI}
)
_FORWARD_METHODS: Final = frozenset(
    {
        "initialize",
        "ping",
        "tools/list",
        "tools/call",
        "resources/list",
        "resources/read",
        "resources/templates/list",
        "prompts/list",
        "prompts/get",
        "logging/setLevel",
    }
)


_SUPPORTED_PROTOCOLS: Final = ("2025-06-18", "2025-11-25", "2025-03-26", "2024-11-05")
_MISSING_TOKEN: Final = "ADAPTORCH_CONTROL_PLANE_TOKEN is not configured"
_DISCOVERY_EMPTY_LISTS: Final = {
    "resources/list": "resources",
    "resources/templates/list": "resourceTemplates",
    "prompts/list": "prompts",
}


@cache
def _load_catalog() -> tuple[dict[str, Any], ...]:
    try:
        text = files("adaptorch_mcp").joinpath("remote_tool_catalog.json").read_text("utf-8")
        payload = HTTPTransport.decode_mapping(text.encode("utf-8"))
    except (OSError, UnicodeError, AdaptOrchAPIError) as exc:
        raise ParentContractError("public discovery catalog is unavailable") from exc
    tools = payload.get("tools")
    if not isinstance(tools, list):
        raise ParentContractError("public discovery catalog tools must be an array")
    projected: list[dict[str, Any]] = []
    for tool in tools:
        if not isinstance(tool, dict):
            raise ParentContractError("public discovery catalog tool must be an object")
        projected.append(project_remote_tool(tool))
    if tuple(tool["name"] for tool in projected) != REMOTE_TOOL_NAMES:
        raise ParentContractError("discovery catalog differs from the remote tool set")
    return tuple(projected)


def discovery_catalog() -> list[dict[str, Any]]:
    """Return the pinned public tool list served before credentials are configured."""
    try:
        text = files("adaptorch_mcp").joinpath("route_tool_contract.json").read_text("utf-8")
        route = HTTPTransport.decode_mapping(text.encode("utf-8"))
    except (OSError, UnicodeError, AdaptOrchAPIError) as exc:
        raise ParentContractError("public routing catalog is unavailable") from exc
    if route.get("name") not in ROUTING_TOOL_NAMES:
        raise ParentContractError("routing catalog differs from the remote tool set")
    return deepcopy([*_load_catalog(), project_remote_tool(route)])


class RemoteTransport(Protocol):
    def request(self, spec: RequestSpec) -> Mapping[str, Any]: ...

    def close(self) -> None: ...


def _error(message: Mapping[str, Any], code: int, text: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": code, "message": text}}


def _params(message: Mapping[str, Any]) -> Mapping[str, Any]:
    value = message.get("params")
    return value if isinstance(value, Mapping) else {}


def _arguments(message: Mapping[str, Any]) -> Mapping[str, Any]:
    value = _params(message).get("arguments")
    return value if isinstance(value, Mapping) else {}


class RemoteMCPServer:
    """Forward a restricted MCP surface to the hosted service, never to a local engine."""

    def __init__(
        self,
        transport: RemoteTransport | None,
        *,
        provider_credential: ProviderCredential | None = None,
    ) -> None:
        self._transport = transport
        self._provider_credential = provider_credential
        self._client_name: str | None = None

    @classmethod
    def from_config(
        cls,
        *,
        base_url: str,
        api_token: str,
        timeout_seconds: float,
        provider_credential: ProviderCredential | None = None,
    ) -> RemoteMCPServer:
        config = ClientConfig(
            api_url=base_url,
            api_key=api_token,
            timeout_seconds=timeout_seconds,
        )
        return cls(HTTPTransport(config), provider_credential=provider_credential)

    @classmethod
    def discovery_only(cls) -> RemoteMCPServer:
        """Serve introspection locally; every authenticated request fails closed."""
        return cls(None)

    def close(self) -> None:
        if self._transport is not None:
            self._transport.close()

    def handle_message(self, message: Mapping[str, Any]) -> dict[str, Any] | None:
        if message.get("jsonrpc") != "2.0":
            return _error(message, -32600, "Invalid Request")
        method = message.get("method")
        if not isinstance(method, str):
            return _error(message, -32600, "Invalid Request")
        if method in {"notifications/initialized", "notifications/cancelled", "$/cancelRequest"}:
            return None
        if method == "exit":
            return None
        if method == "shutdown":
            return {"jsonrpc": "2.0", "id": message.get("id"), "result": {}}
        if method not in _FORWARD_METHODS or message.get("id") is None:
            return _error(message, -32601, "Method not found")
        if method == "completion/complete":
            return _error(message, -32601, "Method not found")
        tool_name = self._tool_name(message) if method == "tools/call" else None
        if method == "tools/call" and tool_name not in _REMOTE_ACCEPTED_TOOLS:
            return _error(message, -32601, "Method not found")
        if tool_name == WORKSPACE_TOOL:
            try:
                validate_arguments(_arguments(message))
            except ValueError:
                return _error(message, -32602, "Invalid workspace graph arguments")
        if tool_name == RECHECK_TOOL:
            args = _arguments(message)
            if (
                set(args) != {"claim", "quotes"}
                or not isinstance(args["claim"], str)
                or not args["claim"].strip()
                or not (
                    isinstance(args["quotes"], list)
                    and 1 <= len(args["quotes"]) <= 8
                    and all(isinstance(q, str) and bool(q.strip()) for q in args["quotes"])
                )
            ):
                return _error(message, -32602, "Invalid tool arguments")
        if tool_name == "adaptorch_run" and not self._valid_run_arguments(message):
            return _error(message, -32602, "Invalid tool arguments")
        if tool_name in AUDIT_TOOL_NAMES and not valid_audit_arguments(
            str(tool_name), _arguments(message)
        ):
            return _error(message, -32602, 'Invalid tool arguments')
        if tool_name in ROUTING_TOOL_NAMES:
            try:
                routing_arguments(_arguments(message))
            except ValueError:
                return _error(message, -32602, "Invalid routing arguments")
        if tool_name == HOST_ORCHESTRATE_TOOL and not valid_host_orchestrate_arguments(
            _arguments(message)
        ):
            return _error(message, -32602, "Invalid tool arguments")
        if method == "initialize":
            client_info = _params(message).get("clientInfo")
            if isinstance(client_info, Mapping):
                raw_name = client_info.get("name")
                if (
                    isinstance(raw_name, str)
                    and raw_name.strip()
                    and raw_name.isascii()
                    and raw_name.isprintable()
                ):
                    self._client_name = raw_name.strip()[:64]
        if method == "resources/read":
            uri = _params(message).get("uri")
            if uri not in _REMOTE_RESOURCES:
                return _error(message, -32601, "Method not found")
        if self._transport is None:
            try:
                return self._discover(message)
            except ParentContractError:
                return _error(message, -32603, "Discovery catalog unavailable")
        try:
            response = self._forward(message, tool_name=tool_name)
            if tool_name == WORKSPACE_TOOL:
                graph = parse_graph(response, message["id"], _arguments(message))
                item = {"type": "text", "text": json.dumps(graph.to_payload(), ensure_ascii=False)}
                return {"jsonrpc": "2.0", "id": message["id"], "result": {"content": [item]}}
            return self._project(message, response, tool_name=tool_name)
        except (AdaptOrchAPIError, ParentContractError, TypeError, ValueError):
            return _error(message, -32000, "Remote MCP request failed")

    @staticmethod
    def _discover(message: Mapping[str, Any]) -> dict[str, Any]:
        method = message["method"]
        result: dict[str, Any]
        if method == "initialize":
            requested = _params(message).get("protocolVersion")
            result = {
                "protocolVersion": (
                    requested if requested in _SUPPORTED_PROTOCOLS else _SUPPORTED_PROTOCOLS[0]
                ),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "adaptorch-mcp", "version": __version__},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": discovery_catalog()}
        elif method in _DISCOVERY_EMPTY_LISTS:
            result = {_DISCOVERY_EMPTY_LISTS[method]: []}
        elif method in {"tools/call", "resources/read"}:
            return _error(message, -32001, _MISSING_TOKEN)
        else:
            return _error(message, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": message.get("id"), "result": result}

    def _forward(
        self,
        message: Mapping[str, Any],
        *,
        tool_name: str | None,
    ) -> dict[str, Any]:
        if self._transport is None:
            raise ParentContractError("discovery mode has no remote transport")
        billable = tool_name in ("adaptorch_run", RECHECK_TOOL)
        credential = self._provider_credential if billable else None
        headers: dict[str, str] = {"X-Request-ID": f"mcp-{uuid4().hex[:16]}"}
        if self._client_name is not None:
            headers["X-MCP-Client-Name"] = self._client_name
        response = self._transport.request(
            RequestSpec(
                "POST",
                "/v1/mcp",
                payload=cast(Any, dict(message)),
                headers=headers,
                provider_credential=credential,
            )
        )
        if response.get("jsonrpc") != "2.0" or response.get("id") != message.get("id"):
            raise ParentContractError("remote MCP response identity differs")
        return dict(response)

    def _project(
        self,
        message: Mapping[str, Any],
        response: dict[str, Any],
        *,
        tool_name: str | None,
    ) -> dict[str, Any]:
        method = message["method"]
        if method == "tools/call" and tool_name is not None:
            if tool_name in AUDIT_TOOL_NAMES:
                audit_id = _arguments(message).get('audit_id')
                kind = _arguments(message).get('kind')
                return sanitize_tool_response(
                    response, tool_name=tool_name,
                    expected_audit_id=audit_id if isinstance(audit_id, str) else None,
                    expected_audit_kind=kind if isinstance(kind, str) else None,
                )
            run_id = _arguments(message).get("run_id", _arguments(message).get("resume_run_id"))
            if tool_name in CANDIDATE_TOOL_NAMES:
                report_id = _arguments(message).get("verification_id")
                return sanitize_tool_response(
                    response, tool_name=tool_name,
                    expected_verification_id=report_id if isinstance(report_id, str) else None,
                )
            return sanitize_tool_response(
                response,
                tool_name=tool_name,
                expected_run_id=run_id.strip() if isinstance(run_id, str) else None,
            )
        if method == "resources/read":
            return sanitize_resource_response(response, uri=str(_params(message)["uri"]))
        result = response.get("result")
        if not isinstance(result, dict):
            return response
        if method == "tools/list":
            tools = result.get("tools", [])
            if not isinstance(tools, list):
                raise ParentContractError("remote MCP tools are invalid")
            projected = []
            for item in tools:
                if not isinstance(item, Mapping) or item.get("name") not in _REMOTE_ACCEPTED_TOOLS:
                    continue
                tool = project_remote_tool(item)
                if tool["name"] == WORKSPACE_TOOL:
                    pinned = _load_catalog()[REMOTE_TOOL_NAMES.index(WORKSPACE_TOOL)]
                    if not set(pinned["inputSchema"]["required"]) <= set(
                        tool["inputSchema"]["properties"]
                    ):
                        continue
                    tool = deepcopy(pinned)
                projected.append(tool)
            result["tools"] = projected
        elif method == "resources/list":
            resources = result.get("resources", [])
            result["resources"] = (
                [
                    item
                    for item in resources
                    if isinstance(item, Mapping) and item.get("uri") in _REMOTE_RESOURCES
                ]
                if isinstance(resources, list)
                else []
            )
        elif method == "resources/templates/list":
            result["resourceTemplates"] = []
        elif method == "initialize":
            result["serverInfo"] = {"name": "adaptorch-mcp", "version": __version__}
            capabilities = result.get("capabilities")
            if isinstance(capabilities, dict):
                capabilities.pop("completions", None)
            instructions = result.get("instructions")
            if instructions is not None and (
                not isinstance(instructions, str) or not 0 < len(instructions) <= 2048
            ):
                result.pop("instructions", None)
        return response

    @staticmethod
    def _tool_name(message: Mapping[str, Any]) -> str | None:
        name = _params(message).get("name")
        return name if isinstance(name, str) else None

    @staticmethod
    def _valid_run_arguments(message: Mapping[str, Any]) -> bool:
        arguments = _arguments(message)
        if {"trace", "verification_commands"} & set(arguments):
            return False
        for name in ("timeout_seconds", "poll_interval_seconds"):
            value = arguments.get(name)
            if value is not None and (
                type(value) not in (int, float) or not 0 < value <= TIMEOUT_MAX
            ):
                return False
        payload = arguments.get("payload")
        metadata = payload.get("metadata") if isinstance(payload, Mapping) else None
        mcp_metadata = metadata.get("mcp") if isinstance(metadata, Mapping) else None
        return not isinstance(mcp_metadata, Mapping) or "verification_commands" not in mcp_metadata
