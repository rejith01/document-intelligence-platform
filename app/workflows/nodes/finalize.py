from app.workflows.state import WorkflowState
from app.repositories.document_fact_repository import DocumentFactRepository
import asyncio


def finalize_node(state: WorkflowState, session=None) -> WorkflowState:
    """
    Finalize workflow after validation.

    Produces:
    - final_fields
    - status = COMPLETED
    - optionally persists immutable DocumentFacts
    """

    doc_type = state.get("document_type")
    extracted = state.get("extracted_fields")

    if doc_type is None:
        raise RuntimeError("Finalize requires document_type")

    if extracted is None:
        raise RuntimeError("Finalize requires extracted_fields")

    # ✅ Persist only if session is provided (workflow runtime)
    if session is not None:
        repo = DocumentFactRepository(session)

        # run async create from sync node safely
        asyncio.get_event_loop().run_until_complete(
            repo.create(
                document_id=state["document_id"],
                document_version_id=state["document_version_id"],
                workflow_run_id=state["workflow_run_id"],
                facts=dict(extracted),
            )
        )

    return {
        **state,
        "final_fields": dict(extracted),  # freeze copy
        "status": "COMPLETED",
    }
