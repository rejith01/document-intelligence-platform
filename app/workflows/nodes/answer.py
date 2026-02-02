from typing import cast
from copy import deepcopy

from app.workflows.hash import compute_state_hash
from app.workflows.types import (
    RetrievedWorkflowState,
    AnsweredWorkflowState,
    AnswerProvenance,
    RetrievalProvenance,
)


def answer_node(state: RetrievedWorkflowState) -> AnsweredWorkflowState:
    if "retrieval_results" not in state:
        raise RuntimeError("retrieval_results missing")

    results = state["retrieval_results"]

    if not isinstance(results, list) or len(results) == 0:
        raise RuntimeError("retrieval_results must be non-empty")

    # ✅ STRICT validation
    for r in results:
        if "content" not in r:
            raise RuntimeError("content missing")
        if "chunk_id" not in r:
            raise RuntimeError("chunk_id missing")
        if "rank" not in r:
            raise RuntimeError("rank missing")

    best = min(results, key=lambda r: r["rank"])

    content = best["content"]
    chunk_id = best["chunk_id"]
    rank = best["rank"]

    confidence = 1.0 / (rank + 1)

    used_chunks: list[RetrievalProvenance] = []

    for r in results:
        used_chunks.append(
            {
                "chunk": {
                    "chunk_id": r["chunk_id"],
                    "chunk_hash": r.get("chunk_hash", "UNKNOWN"),
                    "document_version_id": state["document_version_id"],
                    "start_offset": r.get("start_offset", -1),
                    "end_offset": r.get("end_offset", -1),
                },
                "score": r.get("score", 0.0),
                "rank": r["rank"],
            }
        )

    provenance: AnswerProvenance = {
        "workflow_run_id": state["workflow_run_id"],
        "retrieval_query": state["retrieval_query"]["query_text"],
        "used_chunks": used_chunks,
    }

    answer_result = {
        "answer_text": content,
        "source_chunk_ids": [chunk_id],
        "confidence": confidence,
        "provenance": provenance,
    }

    parent_hash = state.get("state_hash")

    new_state = {
        **state,
        "retrieval_results": deepcopy(results),
        "answer_result": answer_result,
    }

    if parent_hash is not None:
        new_state["parent_state_hash"] = parent_hash
        new_state["state_hash"] = compute_state_hash(new_state)

    return cast(AnsweredWorkflowState, new_state)
