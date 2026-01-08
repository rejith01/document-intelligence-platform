from app.workflows.state import WorkflowState


def classify_node(state: WorkflowState) -> WorkflowState:
    """
    Deterministic document classification stub.
    No ML. No DB. No side effects.
    """

    filename = state.get("document_id", "").lower()

    if "invoice" in filename:
        doc_type = "invoice"
        confidence = 0.95
    elif "receipt" in filename:
        doc_type = "receipt"
        confidence = 0.90
    else:
        doc_type = "unknown"
        confidence = 0.50

    return {
        **state,
        "document_type": doc_type,
        "confidence": confidence,
    }
