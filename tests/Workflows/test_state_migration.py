import pytest
from app.workflows.migrations import migrate_state
from app.workflows.hash import compute_state_hash


def test_v1_to_v2_migration_preserves_lineage():
    v1_state = {
        "schema_version": 1,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "PENDING",
        "errors": [],
        "raw_text": "hello",
        "parent_state_hash": None,
    }

    # ✅ compute a REAL hash instead of fake "oldhash"
    v1_state["state_hash"] = compute_state_hash(v1_state)

    migrated = migrate_state(dict(v1_state))

    # ✅ schema bumped
    assert migrated["schema_version"] == 2

    # ✅ identity preserved
    assert migrated["document_id"] == v1_state["document_id"]
    assert migrated["workflow_run_id"] == v1_state["workflow_run_id"]

    # ✅ lineage preserved
    assert migrated["parent_state_hash"] == v1_state["state_hash"]

    # ✅ new hash recomputed correctly
    expected_hash = compute_state_hash(migrated)
    assert migrated["state_hash"] == expected_hash


def test_migration_detects_tampered_state():
    v1_state = {
        "schema_version": 1,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "PENDING",
        "errors": [],
        "raw_text": "hello",
        "parent_state_hash": None,
    }

    # ✅ compute valid original hash
    v1_state["state_hash"] = compute_state_hash(v1_state)

    # 🚨 attacker modifies raw_text without recomputing hash
    tampered = dict(v1_state)
    tampered["raw_text"] = "EVIL DATA"

    with pytest.raises(RuntimeError, match="state hash mismatch"):
        migrate_state(tampered)
