import hashlib

from app.workflows.types import (
    ChunkedWorkflowState,
    EmbeddedWorkflowState,
    EmbeddingDescriptor,
)

EMBEDDING_DIM = 16  # small fake dimension for now
MODEL_NAME = "fake-hash-embedder-v1"


def _hash_to_vector(text: str) -> list[float]:
    """
    Deterministically convert text to a vector of floats using SHA-256.
    """
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # Take chunks of hex and convert to floats
    vector = []
    for i in range(0, EMBEDDING_DIM * 2, 2):
        hex_pair = digest[i : i + 2]
        value = int(hex_pair, 16) / 255.0  # normalize to [0, 1]
        vector.append(value)

    return vector


def _hash_vector(vector: list[float]) -> str:
    raw = ",".join(str(v) for v in vector)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def embed_node(state: ChunkedWorkflowState) -> EmbeddedWorkflowState:
    """
    Pure embedding node.

    Responsibilities:
    - Validate chunk_descriptors
    - Generate deterministic fake embeddings
    - Hash vectors
    - Attach descriptors to state

    This node:
    - Does NOT persist anything
    - Does NOT call real models
    - Is deterministic
    - Fails loudly
    """

    if "chunk_descriptors" not in state:
        raise RuntimeError("embed_node requires 'chunk_descriptors' in state")

    chunks = state["chunk_descriptors"]

    if not isinstance(chunks, list):
        raise RuntimeError("chunk_descriptors must be a list")

    if len(chunks) == 0:
        raise RuntimeError("chunk_descriptors cannot be empty")

    embedding_descriptors: list[EmbeddingDescriptor] = []

    for chunk in chunks:
        content = chunk["content"]

        vector = _hash_to_vector(content)
        vector_hash = _hash_vector(vector)

        descriptor: EmbeddingDescriptor = {
            "chunk_id": chunk["chunk_id"],
            "vector": vector,
            "vector_hash": vector_hash,
            "model": MODEL_NAME,
        }

        embedding_descriptors.append(descriptor)

    return {
        **state,
        "embedding_descriptors": embedding_descriptors,
    }
