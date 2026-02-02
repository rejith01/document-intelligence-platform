from app.workflows.hash import compute_state_hash


def test_state_hash_changes_when_state_changes():
    state1 = {
        "document_id": "doc1",
        "document_version_id": "v1",
    }

    state2 = {
        "document_id": "doc1",
        "document_version_id": "v2",  # changed
    }

    h1 = compute_state_hash(state1)
    h2 = compute_state_hash(state2)

    assert h1 != h2
