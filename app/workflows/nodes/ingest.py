from app.workflows.state import WorkflowState


def ingest_node(state: WorkflowState) -> WorkflowState:
    return {**state, "status": "INGESTED"}
