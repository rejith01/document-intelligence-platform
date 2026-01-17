import hashlib
import pytest

from app.workflows.nodes.embed import embed_node, EMBEDDING_DIM, MODEL_NAME
from app.workflows.types import ChunkedWorkflowState


def _hash_vector(vector: list[float]) -> str:
    raw = ",".join(str(v) for v in vector)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def make_chunked_state(chunks: list[dict]) -> ChunkedWorkflowState:
    return {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "raw_text": "irrelevant here",
        "chunk_descriptors": chunks,
    }


# -----------------------------
# Happy path tests
# -----------------------------

def test_embed_node_creates_one_embedding_per_chunk():
    chunks = [
        {
            "chunk_id": "c1",
            "index": 0,
            "content": "hello",
            "content_hash": "h1",
            "start_char": 0,
            "end_char": 5,
        },
        {
            "chunk_id": "c2",
            "index": 1,
            "content": "world",
            "content_hash": "h2",
            "start_char": 5,
            "end_char": 10,
        },
    ]

    state = make_chunked_state(chunks)
    result = embed_node(state)

    embeddings = result["embedding_descriptors"]

    assert len(embeddings) == 2
    assert embeddings[0]["chunk_id"] == "c1"
    assert embeddings[1]["chunk_id"] == "c2"


def test_embeddings_have_correct_dimension():
    chunks = [
        {
            "chunk_id": "c1",
            "index": 0,
            "content": "hello",
            "content_hash": "h1",
            "start_char": 0,
            "end_char": 5,
        }
    ]

    state = make_chunked_state(chunks)
    result = embed_node(state)

    vector = result["embedding_descriptors"][0]["vector"]
    assert len(vector) == EMBEDDING_DIM


def test_embeddings_are_deterministic():
    chunks = [
        {
            "chunk_id": "c1",
            "index": 0,
            "content": "same input",
            "content_hash": "h1",
            "start_char": 0,
            "end_char": 10,
        }
    ]

    state1 = make_chunked_state(chunks)
    state2 = make_chunked_state(chunks)

    result1 = embed_node(state1)
    result2 = embed_node(state2)

    v1 = result1["embedding_descriptors"][0]["vector"]
    v2 = result2["embedding_descriptors"][0]["vector"]

    assert v1 == v2


def test_vector_hash_is_correct():
    chunks = [
        {
            "chunk_id": "c1",
            "index": 0,
            "content": "hash me",
            "content_hash": "h1",
            "start_char": 0,
            "end_char": 7,
        }
    ]

    state = make_chunked_state(chunks)
    result = embed_node(state)

    embedding = result["embedding_descriptors"][0]
    vector = embedding["vector"]
    expected_hash = _hash_vector(vector)

    assert embedding["vector_hash"] == expected_hash


def test_model_name_is_set():
    chunks = [
        {
            "chunk_id": "c1",
            "index": 0,
            "content": "hello",
            "content_hash": "h1",
            "start_char": 0,
            "end_char": 5,
        }
    ]

    state = make_chunked_state(chunks)
    result = embed_node(state)

    embedding = result["embedding_descriptors"][0]
    assert embedding["model"] == MODEL_NAME


# -----------------------------
# Failure tests
# -----------------------------

def test_missing_chunk_descriptors_fails():
    state = {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "raw_text": "hello",
    }

    with pytest.raises(RuntimeError, match="chunk_descriptors"):
        embed_node(state)  # type: ignore[arg-type]


def test_non_list_chunk_descriptors_fails():
    state = make_chunked_state([])  # valid shape
    state["chunk_descriptors"] = "not a list"  # type: ignore[assignment]

    with pytest.raises(RuntimeError, match="list"):
        embed_node(state)


def test_empty_chunk_descriptors_fails():
    state = make_chunked_state([])

    with pytest.raises(RuntimeError, match="empty"):
        embed_node(state)
