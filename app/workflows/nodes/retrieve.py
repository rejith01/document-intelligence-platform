from typing import List, Any, Dict

from app.workflows.state import WorkflowState
from app.workflows.types import (
    RetrievedChunk,
    RetrievalQuery,
)

DEFAULT_TOP_K = 5


def _dot_product(a: List[float], b: List[float]) -> float:
    if len(a) != len(b):
        raise RuntimeError("Embedding dimension mismatch during retrieval")
    return sum(x * y for x, y in zip(a, b))


def retrieve_node(state: WorkflowState) -> WorkflowState:
    """
    Pure retrieval node.

    If chunk_descriptors are present:
      → enrich results with content + offsets

    If not:
      → return minimal ranking output (for unit tests)
    """

    # -----------------------------
    # Validate embeddings
    # -----------------------------
    if "embedding_descriptors" not in state:
        raise RuntimeError("retrieve_node requires embedding_descriptors in state")

    embeddings = state["embedding_descriptors"]

    if not isinstance(embeddings, list) or len(embeddings) == 0:
        raise RuntimeError("embedding_descriptors must be a non-empty list")

    # -----------------------------
    # Validate retrieval query
    # -----------------------------
    if "retrieval_query" not in state or not state["retrieval_query"]:
        # If no query is provided (e.g. initial upload pipeline), gracefully bypass retrieval
        return {**state, "retrieval_results": []}

    query: RetrievalQuery = state["retrieval_query"]

    query_embedding = query.get("query_embedding")
    query_text = query.get("query_text")

    if not isinstance(query_embedding, list) or len(query_embedding) == 0:
        raise RuntimeError("query_embedding must be a non-empty list")

    if not isinstance(query_text, str) or not query_text.strip():
        raise RuntimeError("query_text must be a non-empty string")

    # -----------------------------
    # Build chunk lookup (optional)
    # -----------------------------
    chunks = state.get("chunk_descriptors") or []
    chunk_lookup = {c["chunk_id"]: c for c in chunks}

    # -----------------------------
    # Scoring
    # -----------------------------
    scored: List[tuple[str, float]] = []

    for emb in embeddings:
        vector = emb["vector"]
        chunk_id = emb["chunk_id"]

        score = _dot_product(query_embedding, vector)
        scored.append((chunk_id, score))

    # -----------------------------
    # Ranking
    # -----------------------------
    scored.sort(key=lambda x: x[1], reverse=True)
    top_scored = scored[:DEFAULT_TOP_K]

    retrieval_results: List[RetrievedChunk] = []

    for rank, (chunk_id, score) in enumerate(top_scored):
        if chunk_lookup:
            chunk = chunk_lookup.get(chunk_id)
            if chunk is None:
                raise RuntimeError(f"missing chunk for id {chunk_id}")

            retrieval_results.append(
                {
                    "chunk_id": chunk_id,
                    "content": chunk["content"],
                    "chunk_hash": chunk["content_hash"],
                    "start_offset": chunk["start_char"],
                    "end_offset": chunk["end_char"],
                    "score": score,
                    "rank": rank,
                }
            )
        else:
            # minimal mode (unit tests)
            retrieval_results.append(
                {
                    "chunk_id": chunk_id,
                    "score": score,
                    "rank": rank,
                }
            )

    return {
        **state,
        "retrieval_results": retrieval_results,
    }
