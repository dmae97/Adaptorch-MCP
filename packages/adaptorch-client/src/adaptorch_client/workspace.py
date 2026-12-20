"""Bound the hosted graph response to this request before CLI or MCP can display it."""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from adaptorch_client.errors import AdaptOrchAPIError
from adaptorch_client.models import PayloadResult, require_array, require_object
from adaptorch_client.transport import HTTPTransport

WORKSPACE_TOOL: Final = "adaptorch_navigate_evidence"
_SCOPE = re.compile(r"[A-Za-z0-9_-]{1,128}")
_FIELDS = {"question", "tenant_id", "workspace_id", "evidence_pack"}


def _text(value: object, limit: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= limit and bool(value.strip())


def validate_arguments(args: Mapping[str, Any]) -> None:
    """Reject invalid labels and packs locally, before transmitting the source text."""
    if (set(args) != _FIELDS or not _text(args["question"], 8000)
            or not all(isinstance(args[k], str) and _SCOPE.fullmatch(args[k])
                       for k in ("tenant_id", "workspace_id"))):
        raise ValueError("invalid workspace scope or question")
    pack = args["evidence_pack"]
    if not isinstance(pack, list) or not 1 <= len(pack) <= 64:
        raise ValueError("expected 1 to 64 evidence records")
    seen: set[tuple[str, int | None, str]] = set()
    for row in pack:
        if (not isinstance(row, dict)
                or row.keys() - {"source_id", "chunk", "page", "evidence_text"}
                or not _text(row.get("source_id"), 256) or not _text(row.get("chunk"), 256)
                or not _text(row.get("evidence_text"), 16000)):
            raise ValueError("invalid evidence record")
        page = row.get("page")
        if page is not None and (type(page) is not int or not 1 <= page < 2**53):
            raise ValueError("invalid page")
        locator = (row["source_id"], page, row["chunk"])
        if locator in seen:
            raise ValueError("duplicate evidence locator")
        seen.add(locator)


@dataclass(frozen=True, slots=True)
class WorkspaceGraph(PayloadResult):
    """A display-only graph bound to the supplied pack. Contains all original text."""

    tenant_id: str
    workspace_id: str


def parse_graph(
    response: Mapping[str, Any], request_id: object, args: Mapping[str, Any],
) -> WorkspaceGraph:
    """Accept only the requested graph, without arbitrary upstream error or metadata fields."""
    error = AdaptOrchAPIError("invalid workspace graph or mismatched evidence")
    result = response.get("result")
    if (response.get("jsonrpc") != "2.0" or type(response.get("id")) is not type(request_id)
            or response.get("id") != request_id or "error" in response
            or not isinstance(result, dict) or result.get("isError", False) is not False):
        raise error
    content = result.get("content")
    if (not isinstance(content, list) or len(content) != 1 or not isinstance(content[0], dict)
            or content[0].get("type") != "text" or not isinstance(content[0].get("text"), str)):
        raise error
    raw = content[0]["text"].encode("utf-8")
    if len(raw) > 512 * 1024:
        raise error
    graph = HTTPTransport.decode_mapping(raw)
    if (set(graph) != {"schema", "question", "tenant_id", "workspace_id", "nodes", "edges"}
            or graph["schema"] != "adaptorch-workspace-graph-v1"
            or graph["tenant_id"] != args["tenant_id"]
            or graph["workspace_id"] != args["workspace_id"]
            or graph["question"] != args["question"].strip()):
        raise error
    nodes = require_array(graph["nodes"], "nodes")
    pack = args["evidence_pack"]
    if len(nodes) != len(pack):
        raise error
    ranks: set[int] = set()
    for i, raw_node in enumerate(nodes):
        node = require_object(raw_node, "node")
        row = pack[i]
        if (set(node) != {"id", "source_id", "page", "chunk", "text", "rank", "quote"}
                or type(node["id"]) is not int or node["id"] != i + 1
                or node["source_id"] != row["source_id"] or node["chunk"] != row["chunk"]
                or type(node["page"]) is not type(row.get("page"))
                or node["page"] != row.get("page") or node["text"] != row["evidence_text"]):
            raise error
        rank, quote = node["rank"], node["quote"]
        if rank is None and quote is None:
            continue
        if (type(rank) is not int or not 1 <= rank <= 11 or rank in ranks
                or not _text(quote, 420) or quote not in row["evidence_text"]):
            raise error
        ranks.add(rank)
    degree: Counter[int] = Counter()
    seen: set[tuple[int, int]] = set()
    for raw_edge in require_array(graph["edges"], "edges"):
        edge = require_object(raw_edge, "edge")
        if set(edge) != {"from", "to", "terms", "weight"}:
            raise error
        left, right, weight, terms = edge["from"], edge["to"], edge["weight"], edge["terms"]
        if (type(left) is not int or type(right) is not int or not 1 <= left < right <= len(nodes)
                or (left, right) in seen or not isinstance(weight, (int, float))
                or isinstance(weight, bool) or not 0 < weight <= 1
                or not isinstance(terms, list) or not 1 <= len(terms) <= 4
                or not all(_text(t, 80) for t in terms)):
            raise error
        seen.add((left, right))
        degree.update((left, right))
        if degree[left] > 3 or degree[right] > 3:
            raise error
    return WorkspaceGraph(graph, args["tenant_id"], args["workspace_id"])
