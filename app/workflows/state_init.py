from typing import cast
from app.workflows.state import WorkflowState, SCHEMA_VERSION
from app.workflows.hash import compute_state_hash


def initialize_workflow_state(
    document_id: str,
    document_version_id: str,
    workflow_run_id: str,
    raw_text: str,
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
            "raw_text": raw_text,
            "parent_state_hash": None,
            "state_hash": "",  # placeholder
        },
    )

    state["state_hash"] = compute_state_hash(state)
    return state
