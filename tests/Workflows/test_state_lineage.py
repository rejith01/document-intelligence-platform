import copy
from typing import cast

from app.workflows.nodes.answer import answer_node
from app.workflows.hash import compute_state_hash
from app.workflows.types import RetrievedWorkflowState


def test_state_lineage_is_chained_correctly():
    state = cast(RetrievedWorkflowState, {
        "document_id": "doc1",
        "document_version_id": "v1",
        "workflow_run_id": "run-123",
        "status": "RETRIEVED",
        "errors": [],
        "raw_text": "hello world",
        "retrieval_query": {
            "query_text": "hello",
            "query_embedding": [0.1, 0.2],
        },
        "retrieval_results": [
            {
                "chunk_id": "c1",
                "content": "hello world",
                "rank": 1,
                "score": 0.9,
                "chunk_hash": "abc",
                "document_version_id": "v1",
                "start_offset": 0,
                "end_offset": 11,
            }
        ],
        "parent_state_hash": None,
    })

    # compute initial hash (bridge TypedDict -> dict)
    state["state_hash"] = compute_state_hash(cast(dict, state))

    original = copy.deepcopy(state)

    # run node
    new_state = answer_node(state)

    # 🔗 lineage check
    assert new_state["parent_state_hash"] == original["state_hash"]

    # 🔐 hash must change
    assert new_state["state_hash"] != original["state_hash"]

    # 🧪 tamper detection
    tampered = copy.deepcopy(new_state)
    tampered["answer_result"]["answer_text"] = "HACKED"

    assert compute_state_hash(cast(dict, tampered)) != new_state["state_hash"]
