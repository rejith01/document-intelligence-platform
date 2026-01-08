from typing import TypedDict, List, Dict, Any, Optional


class WorkflowState(TypedDict):
    # Core identifiers (truth references)
    document_id: str
    document_version_id: str
    workflow_run_id: str

    # Orchestration metadata
    status: str
    errors: List[str]

    # Intelligence outputs (NON-TRUTH)
    document_type: Optional[str]
    extracted_fields: Dict[str, Any]
    confidence: Optional[float]
