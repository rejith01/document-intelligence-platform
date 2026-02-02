import pytest
from typing import cast

from app.workflows.nodes.answer import answer_node
from app.workflows.types import RetrievedWorkflowState


def make_state(retrieval_results):
    return {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "chunk_descriptors": [],
        "embedding_descriptors": [],
        "retrieval_query": {
            "query_text": "what is this?",
            "query_embedding": [1.0, 0.0],
        },
        "retrieval_results": retrieval_results,
    }


def test_answer_node_creates_provenance():
    retrieval_results = [
        {
            "chunk_id": "c0",
            "content": "answer text",
            "rank": 0,
            "score": 0.9,
            "chunk_hash": "hash123",
            "start_offset": 0,
            "end_offset": 10,
        }
    ]

    state = make_state(retrieval_results)
    result = answer_node(cast(RetrievedWorkflowState, state))

    answer = result["answer_result"]

    assert "provenance" in answer

    provenance = answer["provenance"]

    assert provenance["workflow_run_id"] == "run-1"
    assert provenance["retrieval_query"] == "what is this?"
    assert len(provenance["used_chunks"]) == 1



def test_provenance_contains_chunk_and_document_version():
    retrieval_results = [
        {
            "chunk_id": "c1",
            "content": "hello",
            "rank": 0,
            "score": 0.5,
            "chunk_hash": "abc123",
            "start_offset": 5,
            "end_offset": 20,
        }
    ]

    state = make_state(retrieval_results)
    result = answer_node(cast(RetrievedWorkflowState, state))

    provenance = result["answer_result"]["provenance"]
    used = provenance["used_chunks"][0]

    assert used["chunk"]["chunk_id"] == "c1"
    assert used["chunk"]["chunk_hash"] == "abc123"
    assert used["chunk"]["document_version_id"] == "ver-1"
    assert used["chunk"]["start_offset"] == 5
    assert used["chunk"]["end_offset"] == 20



def test_provenance_preserves_rank_and_score():
    retrieval_results = [
        {
            "chunk_id": "c2",
            "content": "data",
            "rank": 0,
            "score": 0.77,
            "chunk_hash": "zzz",
            "start_offset": 1,
            "end_offset": 9,
        }
    ]

    state = make_state(retrieval_results)
    result = answer_node(cast(RetrievedWorkflowState, state))

    used = result["answer_result"]["provenance"]["used_chunks"][0]

    assert used["rank"] == 0
    assert used["score"] == 0.77
