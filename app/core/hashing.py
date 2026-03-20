import json
import hashlib
from typing import Any


def hash_json(data: Any) -> str:
    """
    Deterministically hash JSON-serializable data.

    Guarantees:
    - Stable key ordering
    - No whitespace differences
    - Cryptographically strong
    """
    canonical = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
