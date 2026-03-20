from app.workflows.nodes.validate_structured import validate_structured_node
from app.workflows.state import SCHEMA_VERSION
from app.workflows.hash import compute_state_hash
from typing import cast
from app.workflows.state import WorkflowState


def _base_state(doc_type: str, extracted: dict) -> WorkflowState:
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "STRUCTURED_EXTRACTED",
        "errors": [],
        "document_type": doc_type,
        "raw_text": "dummy",
        "extracted_fields": extracted,
        "parent_state_hash": None,
    }
    state["state_hash"] = compute_state_hash(state)
    return cast(WorkflowState, state)


def test_invoice_validation_passes():
    state = _base_state("invoice", {
        "invoice_number": "inv-1",
        "total_amount": 12.5,
    })

    new_state = validate_structured_node(state)

    assert new_state["extracted_fields"]["invoice_number"] == "inv-1"


def test_missing_invoice_field_fails():
    state = _base_state("invoice", {
        "total_amount": 12.5,
    })

    try:
        validate_structured_node(state)
        assert False
    except RuntimeError as exc:
        assert "invoice_number" in str(exc)


def test_wrong_type_fails():
    state = _base_state("invoice", {
        "invoice_number": "inv-1",
        "total_amount": "12.5",
    })

    try:
        validate_structured_node(state)
        assert False
    except RuntimeError as exc:
        assert "total_amount" in str(exc)


def test_unknown_skips_validation():
    state = _base_state("unknown", {})
    new_state = validate_structured_node(state)
    assert new_state["document_type"] == "unknown"
