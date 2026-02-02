import hashlib
from typing import List

from app.workflows.types import (
    WorkflowState,
    ChunkDescriptor,
    ChunkedWorkflowState,
)

CHUNK_SIZE = 500  # adjust as needed


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _chunk_id(content: str, index: int) -> str:
    """
    Deterministic chunk id based on content + index.
    """
    raw = f"{index}:{content}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def chunk_node(state: WorkflowState) -> ChunkedWorkflowState:
    """
    Deterministically split raw_text into fixed-size chunks.
    """

    # -----------------------------
    # Validation
    # -----------------------------
    if "raw_text" not in state:
        raise RuntimeError("raw_text is required for chunking")

    raw_text = state["raw_text"]

    if not isinstance(raw_text, str):
        raise RuntimeError("raw_text must be a string")

    if not raw_text.strip():
        raise RuntimeError("raw_text cannot be empty")

    # -----------------------------
    # Chunking
    # -----------------------------
    chunks: List[ChunkDescriptor] = []

    for i in range(0, len(raw_text), CHUNK_SIZE):
        content = raw_text[i : i + CHUNK_SIZE]

        descriptor: ChunkDescriptor = {
            "chunk_id": _chunk_id(content, len(chunks)),
            "index": len(chunks),
            "content": content,
            "content_hash": _hash(content),
            "start_char": i,
            "end_char": min(i + CHUNK_SIZE, len(raw_text)),
        }

        chunks.append(descriptor)

    # -----------------------------
    # Return new state
    # -----------------------------
    return {
        **state,
        "chunk_descriptors": chunks,
    }
