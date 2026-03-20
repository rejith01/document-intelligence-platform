from app.workflows.nodes.structured_extract import structured_extract_node
from app.workflows.state import SCHEMA_VERSION
from app.workflows.hash import compute_state_hash
from typing import cast
from app.workflows.state import WorkflowState


def _base_state(doc_type: str, text: str) -> WorkflowState:
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "EXTRACTED",
        "errors": [],
        "content_uri": "localfs://dummy",
        "content_hash": "hash",
        "raw_text": text,
        "document_type": doc_type,
        "confidence": 0.9,
        "chunk_descriptors": [],
        "embedding_descriptors": [],
        "retrieval_results": [],
        "extracted_fields": {},
        "parent_state_hash": None,
    }

    state["state_hash"] = compute_state_hash(state)

    return cast(WorkflowState, state)


def test_invoice_extraction():
    text = "Invoice #INV-123 Total: $45.67"
    state = _base_state("invoice", text)

    new_state = structured_extract_node(state)

    assert new_state["extracted_fields"]["invoice_number"] == "inv-123"
    assert new_state["extracted_fields"]["total_amount"] == 45.67


def test_receipt_extraction():
    text = "Merchant: ACME Corp Total=12.50"
    state = _base_state("receipt", text)

    new_state = structured_extract_node(state)

    assert new_state["extracted_fields"]["merchant"] == "acme corp"
    assert new_state["extracted_fields"]["total_amount"] == 12.50


def test_unknown_type_extracts_nothing():
    text = "Random text"
    state = _base_state("unknown", text)

    new_state = structured_extract_node(state)

    assert new_state["extracted_fields"] == {}


def test_missing_document_type_fails():
    state = _base_state("invoice", "Invoice #1")

    state = cast(dict, state)          # allow mutation
    del state["document_type"]

    try:
        structured_extract_node(cast(WorkflowState, state))  # 👈 cast back
        assert False, "Expected failure"
    except RuntimeError as exc:
        assert "document_type" in str(exc)


def test_missing_raw_text_fails():
    state = _base_state("invoice", "Invoice #1")

    state = cast(dict, state)          # allow mutation
    del state["raw_text"]

    try:
        structured_extract_node(cast(WorkflowState, state))  # 👈 cast back
        assert False, "Expected failure"
    except RuntimeError as exc:
        assert "raw_text" in str(exc)
