from langchain_core.runnables import RunnableConfig
from app.workflows.state import WorkflowState
from app.repositories.document_fact import DocumentFactRepository
from datetime import datetime, UTC
from app.models.document_fact import DocumentFact


async def finalize_node(state: WorkflowState, config: RunnableConfig) -> WorkflowState:
    """
    Finalize workflow after validation.

    Produces:
    - final_fields
    - status = COMPLETED
    - persists immutable DocumentFacts
    """

    doc_type = state.get("document_type")
    confidence = state.get("confidence")
    extracted = state.get("extracted_fields")

    if doc_type is None:
        raise RuntimeError("Finalize requires document_type")

    if extracted is None:
        raise RuntimeError("Finalize requires extracted_fields")

    # Persist a single immutable snapshot that includes classification + extracted fields
    final_facts = {
        "document_type": doc_type,
        "classification_confidence": confidence,
        **dict(extracted),
    }

    session = config.get("configurable", {}).get("session")
    if session is not None:
        repo = DocumentFactRepository(session)

        fact = DocumentFact(
            document_id=state["document_id"],
            document_version_id=state["document_version_id"],
            workflow_run_id=state["workflow_run_id"],
            facts=final_facts,
            edited_by=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        await repo.create(fact)

    return {
        **state,
        "final_fields": final_facts,
        "status": "COMPLETED",
    }