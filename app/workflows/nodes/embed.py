import hashlib
from typing import Mapping, Any

EMBEDDING_DIM = 16
MODEL_NAME = "fake-hash-embedder-v1"


def _hash_to_vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()

    vector = []
    for i in range(0, EMBEDDING_DIM * 2, 2):
        hex_pair = digest[i : i + 2]
        value = int(hex_pair, 16) / 255.0
        vector.append(value)

    return vector


def _hash_vector(vector: list[float]) -> str:
    raw = ",".join(str(v) for v in vector)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def embed_node(state: Mapping[str, Any]) -> dict:
    if "chunk_descriptors" not in state:
        raise RuntimeError("embed_node requires 'chunk_descriptors' in state")

    chunks = state["chunk_descriptors"]

    if not isinstance(chunks, list):
        raise RuntimeError("chunk_descriptors must be a list")

    if len(chunks) == 0:
        raise RuntimeError("chunk_descriptors cannot be empty")

    embedding_descriptors: list[dict] = []

    for chunk in chunks:
        content = chunk["content"]

        vector = _hash_to_vector(content)
        vector_hash = _hash_vector(vector)

        descriptor = {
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
