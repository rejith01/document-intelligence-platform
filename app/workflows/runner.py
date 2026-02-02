from typing import cast

from app.workflows.graph import build_workflow_graph
from app.workflows.state import WorkflowState
from app.workflows.validation import validate_workflow_state


class WorkflowRunner:
    """
    Pure orchestration layer.

    Responsible ONLY for executing the LangGraph workflow.
    No DB logic. No status updates. No side effects.
    """

import json
import hashlib
from typing import Any, Dict


def compute_state_hash(state: Dict[str, Any]) -> str:
    """
    Deterministic hash of workflow state.
    Excludes `state_hash` itself.
    """
    clean_state = {k: v for k, v in state.items() if k != "state_hash"}

    canonical = json.dumps(
        clean_state,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
