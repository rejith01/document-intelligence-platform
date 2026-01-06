from typing import TypedDict, List


class WorkflowState(TypedDict):
    document_id: str
    document_version_id: str
    workflow_run_id: str
    status: str
    errors: List[str]
