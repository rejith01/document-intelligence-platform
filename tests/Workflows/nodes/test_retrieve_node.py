import pytest
from typing import cast

from app.workflows.nodes.retrieve import retrieve_node, DEFAULT_TOP_K
from app.workflows.types import EmbeddedWorkflowState, WorkflowState


def make_state(embeddings, query_embedding, query_text="test query"):
    """
    Helper that constructs a valid EmbeddedWorkflowState for retrieve_node.
    """
    return {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "raw_text": "irrelevant",
        "chunk_descriptors": [],
        "embedding_descriptors": embeddings,
        "retrieval_query": {
            "query_text": query_text,
            "query_embedding": query_embedding,
        },
    }


# -----------------------------
# Happy path tests
# -----------------------------

def test_retrieve_node_ranks_by_score_descending():
    embeddings = [
        {"chunk_id": "c1", "vector": [1.0, 0.0]},
        {"chunk_id": "c2", "vector": [0.0, 1.0]},
        {"chunk_id": "c3", "vector": [1.0, 1.0]},
    ]

    query_embedding = [1.0, 1.0]

    state = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))
    result = retrieve_node(state)

    retrieved = result["retrieval_results"]

    assert retrieved[0]["chunk_id"] == "c3"
    assert retrieved[1]["chunk_id"] in {"c1", "c2"}
    assert retrieved[2]["chunk_id"] in {"c1", "c2"}


def test_retrieve_node_assigns_ranks_explicitly():
    embeddings = [
        {"chunk_id": "c1", "vector": [1.0, 0.0]},
        {"chunk_id": "c2", "vector": [0.0, 1.0]},
    ]

    query_embedding = [1.0, 1.0]

    state = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))
    result = retrieve_node(state)

    ranks = [r["rank"] for r in result["retrieval_results"]]
    assert ranks == [0, 1]


def test_retrieve_node_is_deterministic():
    embeddings = [
        {"chunk_id": "c1", "vector": [1.0, 0.0]},
        {"chunk_id": "c2", "vector": [0.0, 1.0]},
    ]

    query_embedding = [1.0, 1.0]

    state1 = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))
    state2 = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))

    result1 = retrieve_node(state1)
    result2 = retrieve_node(state2)

    assert result1["retrieval_results"] == result2["retrieval_results"]


def test_retrieve_node_respects_top_k():
    embeddings = [
        {"chunk_id": f"c{i}", "vector": [float(i), 0.0]}
        for i in range(10)
    ]

    query_embedding = [1.0, 0.0]

    state = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))
    result = retrieve_node(state)

    assert len(result["retrieval_results"]) == DEFAULT_TOP_K


# -----------------------------
# Failure path tests
# -----------------------------

def test_missing_embedding_descriptors_fails():
    state = {
        "retrieval_query": {
            "query_text": "x",
            "query_embedding": [1.0],
        }
    }

    with pytest.raises(RuntimeError, match="embedding_descriptors"):
        retrieve_node(state)  # type: ignore[arg-type]


def test_empty_embedding_descriptors_fails():
    state = cast(EmbeddedWorkflowState, make_state([], [1.0]))

    with pytest.raises(RuntimeError, match="non-empty"):
        retrieve_node(state)


def test_missing_retrieval_query_fails():
    state = {
        "embedding_descriptors": [{"chunk_id": "c1", "vector": [1.0]}]
    }

    with pytest.raises(RuntimeError, match="retrieval_query"):
        retrieve_node(state)  # type: ignore[arg-type]


def test_missing_query_embedding_fails():
    state = {
        "embedding_descriptors": [{"chunk_id": "c1", "vector": [1.0]}],
        "retrieval_query": {
            "query_text": "x",
        },
    }

    with pytest.raises(RuntimeError, match="query_embedding"):
        retrieve_node(state)  # type: ignore[arg-type]


def test_embedding_dimension_mismatch_fails():
    embeddings = [
        {"chunk_id": "c1", "vector": [1.0, 2.0]},
    ]

    query_embedding = [1.0]  # mismatch

    state = cast(EmbeddedWorkflowState, make_state(embeddings, query_embedding))

    with pytest.raises(RuntimeError, match="dimension"):
        retrieve_node(state)
