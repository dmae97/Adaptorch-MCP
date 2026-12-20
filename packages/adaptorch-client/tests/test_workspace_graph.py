from __future__ import annotations

import json
from typing import Any

import pytest
from client_test_support import LocalAPIServer

from adaptorch_client import AdaptOrchAPIError, AdaptOrchClient, ClientConfig, JSONMapping

PACK: list[JSONMapping] = [
    {"source_id": "notes", "chunk": "1", "evidence_text": "점검 금요일"},
    {"source_id": "notes", "chunk": "2", "evidence_text": "점검 안내", "page": 3},
]


def graph() -> dict[str, Any]:
    return {
        "schema": "adaptorch-workspace-graph-v1",
        "tenant_id": "team", "workspace_id": "default", "question": "언제?",
        "nodes": [
            {"id": 1, "source_id": "notes", "chunk": "1", "page": None,
             "text": "점검 금요일", "rank": 1, "quote": "금요일"},
            {"id": 2, "source_id": "notes", "chunk": "2", "page": 3,
             "text": "점검 안내", "rank": None, "quote": None},
        ],
        "edges": [{"from": 1, "to": 2, "terms": ["점검"], "weight": 0.5}],
    }


def enqueue(api: LocalAPIServer, payload: dict[str, Any]) -> None:
    api.enqueue_json({
        "id": "workspace-graph", "jsonrpc": "2.0",
        "result": {"content": [{"type": "text", "text": json.dumps(payload)}]},
    })


def client(api: LocalAPIServer) -> AdaptOrchClient:
    return AdaptOrchClient(ClientConfig(api_url=api.api_url, api_key="test-api-key"))


def test_workspace_graph_matches_input_and_keeps_all_sources(local_api: LocalAPIServer) -> None:
    enqueue(local_api, graph())
    output = client(local_api).build_workspace_graph(
        "언제?", PACK, tenant_id="team", workspace_id="default"
    )
    assert output.to_payload() == graph()
    request, = local_api.requests
    assert request.path == "/v1/mcp" and request.method == "POST"
    assert json.loads(request.body)["params"] == {
        "name": "adaptorch_navigate_evidence",
        "arguments": {"question": "언제?", "evidence_pack": PACK,
                      "tenant_id": "team", "workspace_id": "default"},
    }


@pytest.mark.parametrize("defect", ["tenant", "workspace", "source", "rank", "edge",
                                    "response", "locator", "weight", "quote", "duplicate"])
def test_workspace_graph_rejects_unbound_output(local_api: LocalAPIServer, defect: str) -> None:
    data = graph()
    if defect in ("tenant", "workspace"):
        data[defect + "_id"] = "another"
    elif defect == "source":
        data["nodes"][1]["text"] = "other source"
    elif defect == "rank":
        data["nodes"][1].update(rank=1, quote="점검")
    elif defect == "edge":
        data["edges"][0]["to"] = 3
    elif defect == "response":
        data["extra"] = "private"
    elif defect == "locator":
        data["nodes"][0]["page"] = 1
    elif defect == "weight":
        data["edges"][0]["weight"] = True
    elif defect == "quote":
        data["nodes"][0]["quote"] = "absent"
    else:
        data["edges"] *= 2
    enqueue(local_api, data)
    with pytest.raises(AdaptOrchAPIError) as error:
        client(local_api).build_workspace_graph(
            "언제?", PACK, tenant_id="team", workspace_id="default"
        )
    assert "private" not in str(error.value) and "금요일" not in str(error.value)


def test_no_request_on_invalid_scope_or_pack(local_api: LocalAPIServer) -> None:
    for pack, team in [(PACK, "a b"), ([], "t"), (PACK * 33, "t"), (PACK * 2, "t")]:
        with pytest.raises(ValueError):
            client(local_api).build_workspace_graph(
                "언제?", pack, tenant_id=team, workspace_id="default"
            )
    assert local_api.requests == []
