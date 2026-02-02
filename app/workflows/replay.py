from copy import deepcopy
from typing import Any

from app.workflows.nodes.chunk import chunk_node
from app.workflows.nodes.embed import embed_node
from app.workflows.nodes.retrieve import retrieve_node
from app.workflows.nodes.answer import answer_node

from app.workflows.hash import compute_state_hash
from app.workflows.state import SCHEMA_VERSION
from app.workflows.types import WorkflowState


def replay_workflow(initial_state: WorkflowState) -> WorkflowState:
    """
    Deterministically replays the workflow from an initial state.
    """

    # 🔒 Never mutate input
    state: Any = deepcopy(initial_state)

    # ❌ DO NOT validate/migrate during replay (hash will change)
    # Only trust caller-provided initial state

    state = chunk_node(state)
    state = embed_node(state)
    state = retrieve_node(state)
    state = answer_node(state)

    # ✅ Enforce schema version
    state["schema_version"] = SCHEMA_VERSION

    # ✅ Recompute final hash
    state["state_hash"] = compute_state_hash(state)

    return state
