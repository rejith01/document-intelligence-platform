import re
from typing import cast

from app.workflows.state import WorkflowState


def classify_node(state: WorkflowState) -> WorkflowState:
    """
    Deterministic rule-based classifier.

    Rules:
    - Requires raw_text
    - Classifies into invoice / receipt / unknown
    - Produces confidence
    """

    raw_text = state.get("raw_text")

    if raw_text is None:
        raise RuntimeError("Classification requires raw_text")

    text = raw_text.lower()

    doc_type: str
    confidence: float

    if re.search(r"\binvoice\b", text):
        doc_type = "invoice"
        confidence = 0.9
    elif re.search(r"\breceipt\b", text):
        doc_type = "receipt"
        confidence = 0.85
    else:
        doc_type = "unknown"
        confidence = 0.4

    new_state = {
        **state,
        "document_type": doc_type,
        "confidence": confidence,
    }

    return cast(WorkflowState, new_state)
