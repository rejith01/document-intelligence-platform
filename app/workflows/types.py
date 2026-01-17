from typing import TypedDict, List, NotRequired, Optional


# -----------------------------
# Base workflow state
# -----------------------------

class WorkflowState(TypedDict):
    document_id: str
    document_version_id: str
    workflow_run_id: str
    status: str
    errors: List[str]
    raw_text: str


# -----------------------------
# Chunking contracts
# -----------------------------

class ChunkDescriptor(TypedDict):
    chunk_id: str
    index: int
    content: str
    content_hash: str
    start_char: int
    end_char: int


class ChunkedWorkflowState(WorkflowState):
    chunk_descriptors: List[ChunkDescriptor]


# -----------------------------
# Classification contracts
# -----------------------------

class ClassifiedWorkflowState(ChunkedWorkflowState):
    document_type: str
    confidence: float


# -----------------------------
# Extraction contracts
# -----------------------------

class ExtractedWorkflowState(ClassifiedWorkflowState):
    extracted_fields: dict


# -----------------------------
# Finalization contracts
# -----------------------------

class FinalizedWorkflowState(ExtractedWorkflowState):
    finalized: bool


class EmbeddingDescriptor(TypedDict):
    chunk_id: str
    vector: list[float]
    vector_hash: str
    model: str

class EmbeddedWorkflowState(ChunkedWorkflowState):
    embedding_descriptors: list[EmbeddingDescriptor]