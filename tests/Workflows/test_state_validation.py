import pytest
from app.workflows.validation import validate_workflow_state


def test_missing_required_key_fails():
    bad_state = {
        "document_id": "x",
        "workflow_run_id": "y",
    }

    with pytest.raises(RuntimeError, match="missing required keys"):
        validate_workflow_state(bad_state)
