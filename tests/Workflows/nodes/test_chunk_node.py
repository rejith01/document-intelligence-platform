import hashlib
import pytest

from app.workflows.nodes.chunk import chunk_node, CHUNK_SIZE
from app.workflows.types import WorkflowState


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def make_state(raw_text: str) -> WorkflowState:
    return {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
        "raw_text": raw_text,
    }


# -----------------------------
# Happy path tests
# -----------------------------

def test_chunk_node_splits_text_deterministically():
    text = "a" * (CHUNK_SIZE * 2 + 10)
    state = make_state(text)

    result = chunk_node(state)
    chunks = result["chunk_descriptors"]

    assert len(chunks) == 3
    assert chunks[0]["content"] == text[:CHUNK_SIZE]
    assert chunks[1]["content"] == text[CHUNK_SIZE:CHUNK_SIZE * 2]
    assert chunks[2]["content"] == text[CHUNK_SIZE * 2:]


def test_chunk_indices_are_sequential():
    text = "b" * (CHUNK_SIZE + 1)
    state = make_state(text)

    result = chunk_node(state)
    chunks = result["chunk_descriptors"]

    assert chunks[0]["index"] == 0
    assert chunks[1]["index"] == 1


def test_chunk_offsets_are_correct():
    text = "c" * (CHUNK_SIZE + 5)
    state = make_state(text)

    result = chunk_node(state)
    chunks = result["chunk_descriptors"]

    assert chunks[0]["start_char"] == 0
    assert chunks[0]["end_char"] == CHUNK_SIZE

    assert chunks[1]["start_char"] == CHUNK_SIZE
    assert chunks[1]["end_char"] == len(text)


def test_chunk_hash_is_correct():
    text = "hello world"
    state = make_state(text)

    result = chunk_node(state)
    chunk = result["chunk_descriptors"][0]

    assert chunk["content_hash"] == _hash(text)


# -----------------------------
# Failure tests
# -----------------------------

def test_missing_raw_text_fails():
    state = {
        "document_id": "doc-1",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "RUNNING",
        "errors": [],
    }

    with pytest.raises(RuntimeError, match="raw_text"):
        chunk_node(state)  # type: ignore[arg-type]


def test_non_string_raw_text_fails():
    state = make_state("valid text")
    state["raw_text"] = 123  # type: ignore[assignment]

    with pytest.raises(RuntimeError, match="string"):
        chunk_node(state)


def test_empty_raw_text_fails():
    state = make_state("   ")

    with pytest.raises(RuntimeError, match="empty"):
        chunk_node(state)
