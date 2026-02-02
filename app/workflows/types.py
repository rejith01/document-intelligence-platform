from typing import TypedDict, List, Optional


# -----------------------------
# Base workflow state
# -----------------------------

class WorkflowState(TypedDict):
    schema_version: int
    document_id: str
    document_version_id: str
    workflow_run_id: str
    status: str
    errors: List[str]
    raw_text: str

    # 🔐 lineage
    state_hash: str
    parent_state_hash: Optional[str]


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


# -----------------------------
# Embedding contracts
# -----------------------------

class EmbeddingDescriptor(TypedDict):
    chunk_id: str
    vector: List[float]
    vector_hash: str
    model: str


class EmbeddedWorkflowState(ChunkedWorkflowState):
    embedding_descriptors: List[EmbeddingDescriptor]


# -----------------------------
# Retrieval contracts
# -----------------------------

class RetrievalQuery(TypedDict):
    query_text: str
    query_embedding: List[float]


class RetrievedChunk(TypedDict):
    chunk_id: str
    score: float
    rank: int
    content: str
    chunk_hash: str
    document_version_id: str
    start_offset: int
    end_offset: int


class RetrievedWorkflowState(EmbeddedWorkflowState):
    retrieval_query: RetrievalQuery
    retrieval_results: List[RetrievedChunk]


# -----------------------------
# Provenance contracts
# -----------------------------

class ChunkProvenance(TypedDict):
    chunk_id: str
    chunk_hash: str
    document_version_id: str
    start_offset: int
    end_offset: int


class RetrievalProvenance(TypedDict):
    chunk: ChunkProvenance
    score: float
    rank: int


class AnswerProvenance(TypedDict):
    workflow_run_id: str
    retrieval_query: str
    used_chunks: List[RetrievalProvenance]


# -----------------------------
# Answer contracts
# -----------------------------

class AnswerResult(TypedDict):
    answer_text: str
    source_chunk_ids: List[str]
    confidence: float
    provenance: AnswerProvenance


class AnsweredWorkflowState(RetrievedWorkflowState):
    answer_result: AnswerResult
