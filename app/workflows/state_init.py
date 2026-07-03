from typing import cast
from app.workflows.state import WorkflowState, SCHEMA_VERSION
from app.workflows.hash import compute_state_hash


def initialize_workflow_state(
    document_id: str,
    document_version_id: str,
    workflow_run_id: str,
    content_uri: str,
    content_hash: str,
) -> WorkflowState:
    state = cast(
        WorkflowState,
        {
            "schema_version": SCHEMA_VERSION,
            "document_id": document_id,
            "document_version_id": document_version_id,
            "workflow_run_id": workflow_run_id,
            "status": "PENDING",
            "errors": [],
            "content_uri": content_uri,
            "content_hash": content_hash,
            "raw_text": "",  # must be str for now
            "retrieval_query": {},
            "parent_state_hash": None,
            "state_hash": "",
        },
    )

    state["state_hash"] = compute_state_hash(state)
    return state
