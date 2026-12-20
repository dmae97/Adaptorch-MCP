# mypy: disable-error-code="import-not-found,misc,no-any-return"
# pyright: reportMissingImports=false
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from adaptorch.mcp_server import (
    AdaptOrchMCPServer,
    MCPServerConfig,
    MCPToolBackend,
    NotificationSink,
)

from adaptorch_mcp import __version__
from adaptorch_mcp.public_schema import (
    ParentContractError,
    project_remote_tool,
    tool_argument_names,
)
from adaptorch_mcp.response_policy import (
    sanitize_resource_response,
    sanitize_tool_response,
)
from adaptorch_mcp.security_policy import (
    FULL_EXPOSURE_PROFILE,
    REMOTE_EXPOSURE_PROFILE,
    ExposureProfile,
    insecure_control_plane_allowed,
    resolve_exposure_profile,
    validate_control_plane_url,
    validate_http_binding,
    validate_separate_tokens,
)
from adaptorch_mcp_legacy.backend_config import ProviderCredentialConfig as ProviderCredentialConfig
from adaptorch_mcp_legacy.backend_config import build_parent_config as _parent_connector_config
from adaptorch_mcp_legacy.backend_config import parent_n8n_connector as parent_n8n_connector
from adaptorch_mcp_legacy.backend_config import valid_wait_controls
from adaptorch_mcp_legacy.control_plane_backend import (
    SafeControlPlaneConnector as N8nControlPlaneConnector,
)

__all__ = [
    "FULL_EXPOSURE_PROFILE",
    "REMOTE_EXPOSURE_PROFILE",
    "REMOTE_TOOL_NAMES",
    "ExposureProfile",
    "HardenedMCPServer",
    "build_hardened_mcp_server",
    "insecure_control_plane_allowed",
    "resolve_exposure_profile",
    "validate_control_plane_url",
    "validate_http_binding",
    "validate_parent_tools",
    "validate_separate_tokens",
]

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
    "adaptorch_navigate_evidence",
)
_FULL_ONLY_TOOL_NAMES: Final = (
    "adaptorch_get_traces",
    "adaptorch_route_topology",
)
_REQUIRED_FULL_TOOL_NAMES: Final = (*REMOTE_TOOL_NAMES, *_FULL_ONLY_TOOL_NAMES)
_REMOTE_RESOURCE_URIS: Final = frozenset({"adaptorch://server-info", "adaptorch://plans/cloud"})


class _InvalidExposureProfileError(ValueError):
    """Raised when direct construction bypasses profile parsing."""


def validate_parent_tools(
    tool_names: tuple[str, ...],
    exposure_profile: ExposureProfile,
) -> None:
    """Fail closed when the installed parent lacks the required MCP contract."""
    required = (
        REMOTE_TOOL_NAMES
        if exposure_profile == REMOTE_EXPOSURE_PROFILE
        else _REQUIRED_FULL_TOOL_NAMES
    )
    missing = [name for name in required if name not in tool_names]
    if missing:
        raise RuntimeError("parent AdaptOrch MCP is missing required tools: " + ", ".join(missing))


def _jsonrpc_error(message: Mapping[str, Any], code: int, text: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message.get("id"),
        "error": {"code": code, "message": text},
    }


def _tool_name(message: Mapping[str, Any]) -> str | None:
    params = message.get("params")
    if not isinstance(params, Mapping):
        return None
    name = params.get("name")
    return name if isinstance(name, str) else None


def _run_arguments(message: Mapping[str, Any]) -> Mapping[str, Any]:
    params = message.get("params")
    if not isinstance(params, Mapping):
        return {}
    arguments = params.get("arguments")
    return arguments if isinstance(arguments, Mapping) else {}


def _run_requests_verification_commands(message: Mapping[str, Any]) -> bool:
    payload = _run_arguments(message).get("payload")
    if not isinstance(payload, Mapping):
        return False
    metadata = payload.get("metadata")
    if not isinstance(metadata, Mapping):
        return False
    mcp_metadata = metadata.get("mcp")
    return isinstance(mcp_metadata, Mapping) and "verification_commands" in mcp_metadata


class HardenedMCPServer(AdaptOrchMCPServer):
    """Canonical parent MCP server with a fail-closed public exposure policy."""

    def __init__(
        self,
        *,
        backend: MCPToolBackend,
        exposure_profile: ExposureProfile,
    ) -> None:
        if exposure_profile not in {REMOTE_EXPOSURE_PROFILE, FULL_EXPOSURE_PROFILE}:
            raise _InvalidExposureProfileError("exposure profile must be 'remote' or 'full'")
        super().__init__(backend=backend, config=MCPServerConfig(server_version=__version__))
        self._exposure_profile: ExposureProfile = exposure_profile
        parent_response = super().handle_message(
            {"jsonrpc": "2.0", "id": 0, "method": "tools/list", "params": {}}
        )
        if parent_response is None:
            raise ParentContractError("parent AdaptOrch MCP did not return its tool contract")
        tools = parent_response.get("result", {}).get("tools", [])
        names = tuple(
            item["name"]
            for item in tools
            if isinstance(item, Mapping) and isinstance(item.get("name"), str)
        )
        validate_parent_tools(names, exposure_profile)
        self._remote_argument_names: dict[str, frozenset[str]] = {}
        if exposure_profile == REMOTE_EXPOSURE_PROFILE:
            projected_tools = tuple(
                project_remote_tool(item)
                for item in tools
                if isinstance(item, Mapping) and item.get("name") in REMOTE_TOOL_NAMES
            )
            self._remote_argument_names = {
                str(item["name"]): tool_argument_names(item) for item in projected_tools
            }

    @property
    def exposure_profile(self) -> ExposureProfile:
        return self._exposure_profile

    def set_notification_sink(self, sink: NotificationSink | None) -> None:
        super().set_notification_sink(
            sink if self._exposure_profile == FULL_EXPOSURE_PROFILE else None
        )

    def handle_message(self, message: Mapping[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        if method == "tools/call" and _tool_name(message) == "adaptorch_run":
            if not valid_wait_controls(_run_arguments(message)):
                return _jsonrpc_error(message, -32602, "Invalid tool arguments")
        if self._exposure_profile == FULL_EXPOSURE_PROFILE:
            return super().handle_message(message)

        if method == "tools/call":
            params = message.get("params")
            if not isinstance(params, Mapping):
                return _jsonrpc_error(message, -32602, "Invalid tool arguments")
            if "arguments" in params and not isinstance(params["arguments"], Mapping):
                return _jsonrpc_error(message, -32602, "Invalid tool arguments")
            name = _tool_name(message)
            if name not in REMOTE_TOOL_NAMES:
                return _jsonrpc_error(message, -32601, "Method not found")
            unknown_arguments = set(_run_arguments(message)) - self._remote_argument_names[name]
            if unknown_arguments:
                return _jsonrpc_error(message, -32602, "Invalid tool arguments")
            if name == "adaptorch_run" and _run_requests_verification_commands(message):
                return _jsonrpc_error(
                    message,
                    -32602,
                    "verification_commands is unavailable in remote profile",
                )
        if method == "resources/read":
            params = message.get("params")
            uri = params.get("uri") if isinstance(params, Mapping) else None
            if uri not in _REMOTE_RESOURCE_URIS:
                return _jsonrpc_error(message, -32601, "Method not found")
        if method == "completion/complete":
            return _jsonrpc_error(message, -32601, "Method not found")

        response = super().handle_message(message)
        if response is None:
            return None
        if method == "tools/call":
            tool_name = _tool_name(message)
            if tool_name is None:
                return _jsonrpc_error(message, -32602, "Invalid tool arguments")
            run_id = _run_arguments(message).get("run_id")
            if not isinstance(run_id, str):
                # adaptorch_run's read-only resume names its subject differently;
                # the subject binding still has to hold for that call shape.
                run_id = _run_arguments(message).get("resume_run_id")
            return sanitize_tool_response(
                response,
                tool_name=tool_name,
                expected_run_id=run_id.strip() if isinstance(run_id, str) else None,
            )
        if method == "resources/read":
            params = message.get("params")
            uri = params.get("uri") if isinstance(params, Mapping) else None
            if isinstance(uri, str):
                return sanitize_resource_response(response, uri=uri)
        result = response.get("result")
        if not isinstance(result, dict):
            return response
        if method == "tools/list":
            tools = result.get("tools", [])
            result["tools"] = [
                project_remote_tool(item)
                for item in tools
                if isinstance(item, Mapping) and item.get("name") in REMOTE_TOOL_NAMES
            ]
        elif method == "resources/list":
            resources = result.get("resources", [])
            result["resources"] = [
                item
                for item in resources
                if isinstance(item, Mapping) and item.get("uri") in _REMOTE_RESOURCE_URIS
            ]
        elif method == "resources/templates/list":
            result["resourceTemplates"] = []
        elif method == "initialize":
            capabilities = result.get("capabilities")
            if isinstance(capabilities, dict):
                capabilities.pop("completions", None)
        return response


def build_hardened_mcp_server(
    *,
    base_url: str,
    api_token: str,
    timeout_seconds: float,
    exposure_profile: ExposureProfile,
    allow_insecure: bool,
    provider_credential: ProviderCredentialConfig | None = None,
) -> HardenedMCPServer:
    """Build the parent control-plane backend behind the hardened MCP facade."""
    validated_url = validate_control_plane_url(base_url, allow_insecure=allow_insecure)
    backend = N8nControlPlaneConnector(
        _parent_connector_config(
            base_url=validated_url,
            api_token=api_token,
            timeout_seconds=timeout_seconds,
            provider_credential=provider_credential,
        )
    )
    return HardenedMCPServer(backend=backend, exposure_profile=exposure_profile)
