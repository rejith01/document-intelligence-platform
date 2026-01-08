from app.workflows.state import WorkflowState


def extract_node(state: WorkflowState) -> WorkflowState:
    """
    Deterministic extraction stub.

    Rules:
    - Requires prior classification
    - Unknown documents are fatal
    - Partial extraction is allowed
    """

    doc_type = state.get("document_type")

    # 🔒 Guard: classification must exist
    if doc_type is None:
        raise RuntimeError("Extraction requires prior classification")

    if doc_type == "unknown":
        raise RuntimeError("Cannot extract fields from unknown document type")

    extracted: dict = {}

    # 🔒 Normalize confidence to float
    raw_confidence = state.get("confidence")
    confidence: float = raw_confidence if raw_confidence is not None else 0.5

    if doc_type == "invoice":
        # Partial extraction allowed
        extracted["invoice_number"] = "INV-001"

        # Simulate missing amount (recoverable)
        # amount intentionally omitted
        confidence = min(confidence, 0.7)

    elif doc_type == "receipt":
        extracted = {
            "merchant": "ACME Corp",
            "amount": 45.67,
            "currency": "USD",
        }

    return {
        **state,
        "extracted_fields": extracted,
        "confidence": confidence,
    }
