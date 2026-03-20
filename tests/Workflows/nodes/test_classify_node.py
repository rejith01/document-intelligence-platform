from app.workflows.nodes.classify import classify_node
from app.workflows.state import SCHEMA_VERSION
from app.workflows.hash import compute_state_hash
from typing import cast
from app.workflows.state import WorkflowState, SCHEMA_VERSION
from app.workflows.hash import compute_state_hash

def _base_state(text: str) -> WorkflowState:
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "EXTRACTED",
        "errors": [],
        "content_uri": "localfs://dummy",
        "content_hash": "dummyhash",
        "raw_text": text,
        "document_type": "",
        "confidence": 0.0,
        "parent_state_hash": None,
    }

    state["state_hash"] = compute_state_hash(state)
    return cast(WorkflowState, state)


def test_classify_invoice():
    state = _base_state("This is an INVOICE for services")

    new_state = classify_node(state)

    assert new_state["document_type"] == "invoice"
    assert new_state["confidence"] == 0.9


def test_classify_receipt():
    state = _base_state("Store receipt total 45 USD")

    new_state = classify_node(state)

    assert new_state["document_type"] == "receipt"
    assert new_state["confidence"] == 0.85


def test_classify_unknown():
    state = _base_state("Random document")

    new_state = classify_node(state)

    assert new_state["document_type"] == "unknown"
    assert new_state["confidence"] == 0.4


def test_missing_raw_text_fails():
    state = _base_state("x")
    state.pop("raw_text")

    try:
        classify_node(state)
        assert False, "Expected failure"
    except RuntimeError as exc:
        assert "raw_text" in str(exc)
