import copy
from typing import cast

from app.workflows.nodes.answer import answer_node
from app.workflows.types import RetrievedWorkflowState


def test_node_does_not_mutate_input_state():
    state = cast(RetrievedWorkflowState, {
        "document_id": "doc1",
        "document_version_id": "v1",
        "workflow_run_id": "run-123",
        "retrieval_query": {
            "query_text": "hello"
        },
        "retrieval_results": [
            {
                "chunk_id": "c1",
                "content": "hello world",
                "rank": 1,
                "score": 0.9,
            }
        ],
    })

    original = copy.deepcopy(state)

    new_state = answer_node(state)

    # Input must remain unchanged
    assert state == original

    # Output must be different object
    assert new_state is not state

    # Nested list must not be reused
    assert new_state["retrieval_results"] is not state["retrieval_results"]
