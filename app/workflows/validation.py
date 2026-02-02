from typing import Mapping, Any
from app.workflows.state import SCHEMA_VERSION
from app.workflows.migrations import migrate_state


def validate_workflow_state(state: Mapping[str, Any]) -> None:
    # 1️⃣ Required key check FIRST (before migration)
    required_keys = {
        "schema_version",
        "document_id",
        "document_version_id",
        "workflow_run_id",
        "status",
        "errors",
        "raw_text",
        "state_hash",
        "parent_state_hash",
    }

    missing = required_keys - state.keys()
    if missing:
        raise RuntimeError(f"missing required keys: {missing}")

    # 2️⃣ Migrate after basic shape is valid
    migrated = migrate_state(dict(state))

    # 3️⃣ Schema version check
    if migrated["schema_version"] != SCHEMA_VERSION:
        raise RuntimeError(
            f"unsupported schema_version: {migrated['schema_version']} "
            f"(expected {SCHEMA_VERSION})"
        )
