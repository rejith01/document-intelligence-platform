from copy import deepcopy

from app.workflows.replay import replay_workflow
from app.workflows.hash import compute_state_hash
from app.workflows.state import SCHEMA_VERSION


def make_initial_state():
    return {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "v1",
        "workflow_run_id": "run1",
        "status": "PENDING",
        "errors": [],
        "raw_text": "hello world this is a deterministic replay test",
        "retrieval_query": {
            "query_text": "hello",
            "query_embedding": [0.1] * 16,
        },
        "state_hash": "",
        "parent_state_hash": None,
    }


def test_replay_is_deterministic():
    initial = make_initial_state()
    initial["state_hash"] = compute_state_hash(initial)

    result1 = replay_workflow(deepcopy(initial))
    result2 = replay_workflow(deepcopy(initial))

    # ✅ Same output every time
    assert result1 == result2

    # ✅ Hash must match content
    expected_hash = compute_state_hash(result1)
    assert result1["state_hash"] == expected_hash


def test_replay_does_not_mutate_input():
    initial = make_initial_state()
    initial["state_hash"] = compute_state_hash(initial)

    original = deepcopy(initial)

    replay_workflow(initial)

    # ✅ Input was not mutated
    assert initial == original


def test_replay_preserves_schema_version():
    initial = make_initial_state()
    initial["state_hash"] = compute_state_hash(initial)

    result = replay_workflow(initial)

    assert result["schema_version"] == SCHEMA_VERSION


def test_replay_produces_answer():
    initial = make_initial_state()
    initial["state_hash"] = compute_state_hash(initial)

    result = replay_workflow(initial)

    assert "answer_result" in result
    assert "answer_text" in result["answer_result"]
    assert isinstance(result["answer_result"]["answer_text"], str)
