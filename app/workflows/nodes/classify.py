from app.workflows.state import WorkflowState
def classify_node(state: WorkflowState) -> WorkflowState:
    return {**state, "status": "CLASSIFIED"}