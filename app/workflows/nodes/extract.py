from app.workflows.state import WorkflowState

def extract_node(state: WorkflowState) -> WorkflowState:
    return {**state, "status": "EXTRACTED"}