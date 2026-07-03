from langchain_core.runnables import RunnableConfig
from app.workflows.state import WorkflowState
from app.repositories.document_fact import DocumentFactRepository


async def finalize_node(state: WorkflowState, config: RunnableConfig) -> WorkflowState:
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

    # ✅ Persist only if session is provided in config (workflow runtime)
    session = config.get("configurable", {}).get("session")
    if session is not None:
        from app.models.document_fact import DocumentFact
        repo = DocumentFactRepository(session)

        fact = DocumentFact(
            document_id=state["document_id"],
            document_version_id=state["document_version_id"],
            workflow_run_id=state["workflow_run_id"],
            facts=dict(extracted),
        )

        await repo.create(fact)

    return {
        **state,
        "final_fields": dict(extracted),  # freeze copy
        "status": "COMPLETED",
    }