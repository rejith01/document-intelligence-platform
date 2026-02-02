import hashlib
import json
from typing import Mapping, Any


def compute_state_hash(state: Mapping[str, Any]) -> str:
    """
    Compute deterministic hash of workflow state.
    Excludes existing hash fields to avoid recursion.
    """

    filtered = {
        k: v
        for k, v in state.items()
        if k not in ("state_hash",)
    }

    encoded = json.dumps(filtered, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
