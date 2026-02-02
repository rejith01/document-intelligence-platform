import pytest
from app.workflows.validation import validate_workflow_state


def test_schema_version_mismatch_fails():
    bad_state = {
        "schema_version": 999,
        "document_id": "doc1",
        "document_version_id": "v1",
        "workflow_run_id": "run1",
        "status": "PENDING",
        "errors": [],
        "raw_text": "hello",
        "state_hash": "abc123",
        "parent_state_hash": None,
    }

    with pytest.raises(RuntimeError, match="unsupported schema_version"):
        validate_workflow_state(bad_state)
