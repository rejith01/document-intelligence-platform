from typing import cast
from app.workflows.nodes.finalize import finalize_node
from app.workflows.state import WorkflowState, SCHEMA_VERSION
from app.workflows.hash import compute_state_hash


def _base_state(doc_type: str, extracted: dict) -> WorkflowState:
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "VALIDATED",
        "errors": [],
        "document_type": doc_type,
        "raw_text": "dummy",
        "extracted_fields": extracted,
        "parent_state_hash": None,
    }

    state["state_hash"] = compute_state_hash(state)
    return cast(WorkflowState, state)


async def test_finalize_sets_final_fields_and_status():
    state = _base_state("invoice", {
        "invoice_number": "inv-1",
        "total_amount": 12.5,
    })

    new_state = await finalize_node(state, {})

    assert new_state["final_fields"]["invoice_number"] == "inv-1"
    assert new_state["final_fields"]["total_amount"] == 12.5
    assert new_state["status"] == "COMPLETED"


async def test_finalize_missing_document_type_fails():
    state = _base_state("invoice", {"a": 1})
    state = cast(dict, state)
    del state["document_type"]

    try:
        await finalize_node(cast(WorkflowState, state), {})
        assert False
    except RuntimeError as exc:
        assert "document_type" in str(exc)


async def test_finalize_missing_extracted_fields_fails():
    state = _base_state("invoice", {"a": 1})
    state = cast(dict, state)
    del state["extracted_fields"]

    try:
        await finalize_node(cast(WorkflowState, state), {})
        assert False
    except RuntimeError as exc:
        assert "extracted_fields" in str(exc)
