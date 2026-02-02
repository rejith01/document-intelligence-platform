from app.workflows.hash import compute_state_hash
from app.workflows.state import SCHEMA_VERSION


def migrate_v1_to_v2(state: dict) -> dict:
    old_hash = state["state_hash"]

    new_state = dict(state)
    new_state["schema_version"] = 2
    new_state["parent_state_hash"] = old_hash
    new_state["state_hash"] = compute_state_hash(new_state)

    return new_state


MIGRATIONS = {
    1: migrate_v1_to_v2,
}


def migrate_state(state: dict) -> dict:
    version = state.get("schema_version")

    if version is None:
        raise RuntimeError("schema_version missing")

    # 🚫 reject future versions
    if version > SCHEMA_VERSION:
        raise RuntimeError(f"unsupported schema_version: {version}")

    # 🔐 ALWAYS verify integrity BEFORE migration
    expected_hash = compute_state_hash(state)
    if state.get("state_hash") != expected_hash:
        raise RuntimeError("state hash mismatch")

    # ✅ already current
    if version == SCHEMA_VERSION:
        return state

    # 🔁 migrate stepwise
    while version < SCHEMA_VERSION:
        migrate_fn = MIGRATIONS.get(version)
        if migrate_fn is None:
            raise RuntimeError(f"no migration path from {version}")
        state = migrate_fn(state)
        version = state["schema_version"]

    return state
