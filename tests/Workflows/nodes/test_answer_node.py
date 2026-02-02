import pytest
from typing import cast

from app.workflows.nodes.answer import answer_node
from app.workflows.types import RetrievedWorkflowState, AnsweredWorkflowState


def make_state(retrieval_results):
    return {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "raw_text": "irrelevant",
        "chunk_descriptors": [],
        "embedding_descriptors": [],
        "retrieval_query": {
            "query_text": "what is x?",
            "query_embedding": [1.0],
        },
        "retrieval_results": retrieval_results,
    }


# -----------------------------
# Happy path tests
# -----------------------------

def test_answer_node_uses_top_ranked_chunk():
    retrieval_results = [
        {
            "chunk_id": "c1",
            "content": "second best",
            "rank": 1,
        },
        {
            "chunk_id": "c0",
            "content": "best answer",
            "rank": 0,
        },
    ]

    state = make_state(retrieval_results)
    result = answer_node(cast(RetrievedWorkflowState, state))

    answer = result["answer_result"]

    assert answer["answer_text"] == "best answer"
    assert answer["source_chunk_ids"] == ["c0"]


def test_answer_node_assigns_confidence_from_rank():
    retrieval_results = [
        {
            "chunk_id": "c0",
            "content": "best answer",
            "rank": 0,
        }
    ]

    state = make_state(retrieval_results)
    result = answer_node(cast(RetrievedWorkflowState, state))

    confidence = result["answer_result"]["confidence"]
    assert confidence == 1.0  # 1 / (rank + 1)


def test_answer_node_is_deterministic():
    retrieval_results = [
        {
            "chunk_id": "c0",
            "content": "answer",
            "rank": 0,
        }
    ]

    state1 = make_state(retrieval_results)
    state2 = make_state(retrieval_results)

    r1 = answer_node(cast(RetrievedWorkflowState, state1))
    r2 = answer_node(cast(RetrievedWorkflowState, state2))

    assert r1["answer_result"] == r2["answer_result"]


# -----------------------------
# Failure path tests
# -----------------------------

def test_missing_retrieval_results_fails():
    state = {}

    with pytest.raises(RuntimeError, match="retrieval_results"):
        answer_node(state)  # type: ignore[arg-type]


def test_empty_retrieval_results_fails():
    state = make_state([])

    with pytest.raises(RuntimeError, match="non-empty"):
        answer_node(cast(RetrievedWorkflowState, state))


def test_missing_content_fails():
    retrieval_results = [
        {
            "chunk_id": "c0",
            "rank": 0,
        }
    ]

    state = make_state(retrieval_results)

    with pytest.raises(RuntimeError, match="content"):
        answer_node(cast(RetrievedWorkflowState, state))


def test_missing_rank_fails():
    retrieval_results = [
        {
            "chunk_id": "c0",
            "content": "hello",
        }
    ]

    state = make_state(retrieval_results)

    with pytest.raises(RuntimeError, match="rank"):
        answer_node(cast(RetrievedWorkflowState, state))
