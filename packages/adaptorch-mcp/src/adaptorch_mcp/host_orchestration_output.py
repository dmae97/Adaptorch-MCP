"""Bounded public DTO projection for zero-BYOK host-LLM orchestration."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Final

from adaptorch_mcp.projection_values import project_scalars, project_string_list

HOST_ORCHESTRATE_TOOL: Final = "adaptorch_host_orchestrate"
HOST_PROTOCOL_URI: Final = "adaptorch://host-protocol"
HOST_PROTOCOL_SCHEMA: Final = "adaptorch.host_protocol.v1"
HOST_PLAN_SCHEMA: Final = "adaptorch.host_plan.v1"
HOST_SYNTHESIS_SCHEMA: Final = "adaptorch.host_synthesis.v1"

_PLAN_ARG_KEYS: Final = frozenset(
    {
        "action",
        "goal",
        "subtasks",
        "dependencies",
        "prefer_ensemble_singleton",
        "verification_available",
    }
)
_SYNTHESIS_ARG_KEYS: Final = frozenset(
    {
        "action",
        "candidates",
        "plan_digest",
        "consistency_threshold",
        "synthesis_mode",
    }
)
_HOST_NEXT_ACTIONS: Final = frozenset(
    {
        "accept",
        "generate_contrastive_candidate",
        "run_host_verification",
        "abstain_and_escalate",
    }
)
_DAG_FEATURE_KEYS: Final = frozenset(
    {
        "node_count",
        "edge_count",
        "width",
        "width_mode",
        "critical_depth",
        "coupling_density",
        "effective_gamma",
        "bottleneck_coupling",
        "parallel_ratio",
    }
)
_MAX_OUTPUT_CHARS: Final = 65_536


def _bounded_text(value: Any, *, max_length: int) -> str | None:
    if not isinstance(value, str) or not 0 < len(value) <= max_length:
        return None
    return value


def _bounded_str_list(value: Any, *, max_items: int, max_length: int) -> list[str] | None:
    if not isinstance(value, list) or len(value) > max_items:
        return None
    out: list[str] = []
    for item in value:
        text = _bounded_text(item, max_length=max_length)
        if text is None:
            return None
        out.append(text)
    return out


def _project_claim_boundary(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    if value.get("zero_byok") is not True or value.get("is_correctness_proof") is not False:
        return None
    generator = _bounded_text(value.get("generator"), max_length=64)
    network_calls = value.get("network_calls")
    if (
        generator is None
        or isinstance(network_calls, bool)
        or not isinstance(network_calls, int)
        or network_calls != 0
    ):
        return None
    return {
        "zero_byok": True,
        "is_correctness_proof": False,
        "generator": generator,
        "network_calls": 0,
    }


def _valid_candidate_arg(item: Any) -> bool:
    if not isinstance(item, Mapping):
        return False
    allowed = {
        "candidate_id",
        "output",
        "confidence",
        "role",
        "verification_passed",
        "evidence_refs",
    }
    if set(item) - allowed:
        return False
    output = item.get("output")
    if not isinstance(output, str) or not output.strip() or len(output) > _MAX_OUTPUT_CHARS:
        return False
    for key in ("candidate_id", "role"):
        if key in item and item[key] is not None:
            if not isinstance(item[key], str) or not item[key].strip() or len(item[key]) > 256:
                return False
    if "confidence" in item and item["confidence"] is not None:
        conf = item["confidence"]
        if isinstance(conf, bool) or not isinstance(conf, int | float):
            return False
        try:
            numeric = float(conf)
        except OverflowError:
            return False
        if not math.isfinite(numeric) or not 0.0 <= numeric <= 1.0:
            return False
    if "verification_passed" in item and item["verification_passed"] is not None:
        if not isinstance(item["verification_passed"], bool):
            return False
    if "evidence_refs" in item and item["evidence_refs"] is not None:
        refs = item["evidence_refs"]
        if (
            not isinstance(refs, list)
            or len(refs) > 64
            or not all(isinstance(r, str) and len(r) <= 512 for r in refs)
        ):
            return False
    return True


def valid_host_orchestrate_arguments(arguments: Mapping[str, Any]) -> bool:
    """Validate bounded arguments for ``adaptorch_host_orchestrate`` before forwarding."""
    action = arguments.get("action")
    if not isinstance(action, str):
        return False
    normalized = action.strip().lower()
    if normalized == "plan":
        if set(arguments) - _PLAN_ARG_KEYS:
            return False
        goal = arguments.get("goal")
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 8192:
            return False
        for key, limit in (("subtasks", 256), ("dependencies", 4096)):
            val = arguments.get(key)
            if val is not None and (
                not isinstance(val, list)
                or len(val) > limit
                or any(not isinstance(item, dict) for item in val)
            ):
                return False
        for flag in ("prefer_ensemble_singleton", "verification_available"):
            val = arguments.get(flag)
            if val is not None and not isinstance(val, bool):
                return False
        return True
    if normalized == "synthesize":
        if set(arguments) - _SYNTHESIS_ARG_KEYS:
            return False
        candidates = arguments.get("candidates")
        if (
            not isinstance(candidates, list)
            or not 1 <= len(candidates) <= 32
            or not all(_valid_candidate_arg(c) for c in candidates)
        ):
            return False
        plan_digest = arguments.get("plan_digest")
        if plan_digest is not None and (
            not isinstance(plan_digest, str) or len(plan_digest) > 128
        ):
            return False
        threshold = arguments.get("consistency_threshold")
        if threshold is not None:
            if isinstance(threshold, bool) or not isinstance(threshold, int | float):
                return False
            try:
                num = float(threshold)
            except OverflowError:
                return False
            if not math.isfinite(num) or not 0.0 <= num <= 1.0:
                return False
        mode = arguments.get("synthesis_mode")
        if mode is not None and (not isinstance(mode, str) or len(mode) > 64):
            return False
        return True
    return False


def project_host_protocol(value: Mapping[str, Any]) -> dict[str, Any] | None:
    """Project ``adaptorch://host-protocol`` or ``capabilities.host_llm_kernel``."""
    if value.get("schema_version") != HOST_PROTOCOL_SCHEMA:
        return None
    byok_supported = value.get("byok_supported")
    zero_byok = value.get("zero_byok")
    if not isinstance(byok_supported, bool) or zero_byok is not True:
        return None
    entry_tool = _bounded_text(value.get("entry_tool"), max_length=128)
    prompt_name = _bounded_text(value.get("prompt_name"), max_length=128)
    resource_uri = _bounded_text(value.get("resource_uri"), max_length=128)
    claim_boundary = _project_claim_boundary(value.get("claim_boundary"))
    raw_workflow = value.get("workflow")
    if (
        entry_tool is None
        or prompt_name is None
        or resource_uri is None
        or claim_boundary is None
        or not isinstance(raw_workflow, list)
        or not 1 <= len(raw_workflow) <= 16
    ):
        return None
    workflow: list[dict[str, Any]] = []
    for item in raw_workflow:
        if not isinstance(item, Mapping):
            return None
        step = item.get("step")
        action = _bounded_text(item.get("action"), max_length=64)
        description = _bounded_text(item.get("description"), max_length=512)
        if (
            isinstance(step, bool)
            or not isinstance(step, int)
            or step < 1
            or action is None
            or description is None
        ):
            return None
        workflow.append({"step": step, "action": action, "description": description})
    return {
        "schema_version": HOST_PROTOCOL_SCHEMA,
        "byok_supported": byok_supported,
        "zero_byok": True,
        "entry_tool": entry_tool,
        "prompt_name": prompt_name,
        "resource_uri": resource_uri,
        "workflow": workflow,
        "claim_boundary": claim_boundary,
    }


def _project_reroute_directive(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    conflict_kind = _bounded_text(value.get("conflict_kind"), max_length=128)
    opposing_claims = _bounded_str_list(
        value.get("opposing_claims"), max_items=16, max_length=2048
    )
    failed_checks = _bounded_str_list(value.get("failed_checks"), max_items=32, max_length=128)
    required_action = _bounded_text(value.get("required_action"), max_length=1024)
    escalation_rank = value.get("escalation_rank")
    if (
        conflict_kind is None
        or opposing_claims is None
        or failed_checks is None
        or required_action is None
        or isinstance(escalation_rank, bool)
        or not isinstance(escalation_rank, int)
        or escalation_rank < 0
    ):
        return None
    return {
        "conflict_kind": conflict_kind,
        "opposing_claims": opposing_claims,
        "failed_checks": failed_checks,
        "required_action": required_action,
        "escalation_rank": escalation_rank,
    }


def _project_joint_gate(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    admitted = value.get("admitted")
    reasons = _bounded_str_list(value.get("blocking_reasons"), max_items=32, max_length=256)
    claim_boundary = _project_claim_boundary(value.get("claim_boundary"))
    if not isinstance(admitted, bool) or reasons is None or claim_boundary is None:
        return None
    return {
        "admitted": admitted,
        "blocking_reasons": reasons,
        "claim_boundary": claim_boundary,
    }


def project_host_orchestrate(value: Mapping[str, Any]) -> dict[str, Any] | None:
    """Project one ``adaptorch_host_orchestrate`` result (plan or synthesis)."""
    schema = value.get("schema_version")
    if schema == HOST_PLAN_SCHEMA:
        goal = _bounded_text(value.get("goal"), max_length=8192)
        topology = _bounded_text(value.get("topology"), max_length=64)
        synthesis_mode = _bounded_text(value.get("synthesis_mode"), max_length=64)
        count = value.get("recommended_candidate_count")
        roles = project_string_list(value.get("recommended_roles"))
        verdict = _bounded_text(value.get("orchestration_verdict"), max_length=64)
        action = _bounded_text(value.get("orchestration_action"), max_length=64)
        raw_features = value.get("dag_features")
        features = (
            project_scalars(raw_features, _DAG_FEATURE_KEYS)
            if isinstance(raw_features, Mapping)
            and not (set(raw_features) - _DAG_FEATURE_KEYS)
            else None
        )
        instructions = _bounded_str_list(
            value.get("host_instructions"), max_items=16, max_length=1024
        )
        plan_digest = _bounded_text(value.get("plan_digest"), max_length=128)
        claim_boundary = _project_claim_boundary(value.get("claim_boundary"))
        if (
            goal is None
            or topology is None
            or synthesis_mode is None
            or isinstance(count, bool)
            or not isinstance(count, int)
            or not 1 <= count <= 32
            or roles is None
            or verdict is None
            or action is None
            or features is None
            or instructions is None
            or plan_digest is None
            or claim_boundary is None
        ):
            return None
        return {
            "schema_version": HOST_PLAN_SCHEMA,
            "goal": goal,
            "topology": topology,
            "synthesis_mode": synthesis_mode,
            "recommended_candidate_count": count,
            "recommended_roles": roles,
            "orchestration_verdict": verdict,
            "orchestration_action": action,
            "dag_features": features,
            "host_instructions": instructions,
            "plan_digest": plan_digest,
            "claim_boundary": claim_boundary,
        }
    if schema == HOST_SYNTHESIS_SCHEMA:
        raw_plan_digest = value.get("plan_digest")
        plan_digest = (
            None
            if raw_plan_digest is None
            else _bounded_text(raw_plan_digest, max_length=128)
        )
        if raw_plan_digest is not None and plan_digest is None:
            return None
        selected_output = value.get("selected_output")
        if not isinstance(selected_output, str) or len(selected_output) > _MAX_OUTPUT_CHARS:
            return None
        selected_id = _bounded_text(value.get("selected_candidate_id"), max_length=256)
        consistency = value.get("consistency")
        eff_n = value.get("effective_independent_candidates")
        reroute = value.get("reroute_recommended")
        next_action = value.get("next_action")
        focus_hint = _bounded_text(value.get("focus_hint"), max_length=1024)
        receipt_digest = _bounded_text(value.get("receipt_digest"), max_length=128)
        joint_gate = _project_joint_gate(value.get("joint_gate"))
        claim_boundary = _project_claim_boundary(value.get("claim_boundary"))
        raw_directive = value.get("reroute_directive")
        directive = None if raw_directive is None else _project_reroute_directive(raw_directive)
        if raw_directive is not None and directive is None:
            return None
        if (
            selected_id is None
            or isinstance(consistency, bool)
            or not isinstance(consistency, int | float)
            or not math.isfinite(float(consistency))
            or not 0.0 <= float(consistency) <= 1.0
            or isinstance(eff_n, bool)
            or not isinstance(eff_n, int | float)
            or not math.isfinite(float(eff_n))
            or float(eff_n) < 0.0
            or not isinstance(reroute, bool)
            or next_action not in _HOST_NEXT_ACTIONS
            or focus_hint is None
            or receipt_digest is None
            or joint_gate is None
            or claim_boundary is None
        ):
            return None
        return {
            "schema_version": HOST_SYNTHESIS_SCHEMA,
            "plan_digest": plan_digest,
            "selected_output": selected_output,
            "selected_candidate_id": selected_id,
            "consistency": float(consistency),
            "effective_independent_candidates": float(eff_n),
            "reroute_recommended": reroute,
            "reroute_directive": directive,
            "joint_gate": joint_gate,
            "next_action": next_action,
            "focus_hint": focus_hint,
            "receipt_digest": receipt_digest,
            "claim_boundary": claim_boundary,
        }
    return None
