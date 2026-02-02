from typing import TypedDict, List, Optional


# 🔐 Global schema version
SCHEMA_VERSION = 2


class WorkflowState(TypedDict):
    # -----------------------------
    # Schema control
    # -----------------------------
    schema_version: int

    # -----------------------------
    # Identity
    # -----------------------------
    document_id: str
    document_version_id: str
    workflow_run_id: str

    # -----------------------------
    # Status
    # -----------------------------
    status: str
    errors: List[str]

    # -----------------------------
    # Input
    # -----------------------------
    raw_text: str

    # -----------------------------
    # Chunking
    # -----------------------------
    chunk_descriptors: list

    # -----------------------------
    # Embedding
    # -----------------------------
    embedding_descriptors: list

    # -----------------------------
    # Retrieval
    # -----------------------------
    retrieval_query: dict
    retrieval_results: list

    # -----------------------------
    # Answer
    # -----------------------------
    answer_result: dict

    # -----------------------------
    # Lineage (tamper detection)
    # -----------------------------
    state_hash: str
    parent_state_hash: Optional[str]
