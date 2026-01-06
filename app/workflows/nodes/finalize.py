from app.workflows.state import WorkflowState

def finalize_node(state: WorkflowState) -> WorkflowState:
    return {**state, "status": "COMPLETED"}