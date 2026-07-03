from typing import TypedDict, List, Optional, Dict, Any
from typing import Dict, Any
# 🔐 Global schema version
SCHEMA_VERSION = 2


class WorkflowState(TypedDict):
    schema_version: int
    document_id: str
    document_version_id: str
    workflow_run_id: str
    status: str
    errors: List[str]

    content_uri: str
    content_hash: str

    raw_text: str

    document_type: str
    confidence: float

    chunk_descriptors: List[dict]
    embedding_descriptors: List[dict]
    retrieval_results: List[dict]
    retrieval_query: Dict[str, Any]
    answer_result: Dict[str, Any]

    extracted_fields: Dict[str, Any] 
    final_fields: Dict[str, Any]  # ✅ ADD THIS
    parent_state_hash: Optional[str]
    state_hash: str
    