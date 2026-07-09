import uuid

from app.workflows.graph import build_workflow_graph
from app.repositories.workflow_run import WorkflowRunRepository
from app.services.workflow_failure_service import WorkflowFailureService
from app.repositories.workflow_event_repository import WorkflowEventRepository
from app.repositories.audit_log import AuditLogRepository
from app.repositories.workflow_step import WorkflowStepRepository
from app.repositories.document_chunk import DocumentChunkRepository
from app.services.workflow_step_service import WorkflowStepService
from app.services.document_index_service import DocumentIndexService
from app.db.session import AsyncSessionLocal


class WorkflowExecutionService:

    def __init__(self):
        pass

    async def execute(self, state: dict):
        async with AsyncSessionLocal() as session:
            run_repo = WorkflowRunRepository(session)
            audit_repo = AuditLogRepository(session)
            event_repo = WorkflowEventRepository(session)
            failure_service = WorkflowFailureService(run_repo, audit_repo)
            step_repo = WorkflowStepRepository(session, audit_repo)
            step_service = WorkflowStepService(step_repo)

            run_id_str = state["workflow_run_id"]
            run_id = uuid.UUID(run_id_str)

            try:
                # 1) Audit workflow started
                await event_repo.record_event(
                    run_id,
                    "WORKFLOW_STARTED",
                )

                # 2) Mark workflow run RUNNING
                await run_repo.mark_running(run_id)

                # 3) Create all workflow steps as PENDING
                await step_service.create_pending_steps(run_id)

                await session.commit()

                graph = build_workflow_graph()

                # Step execution order must match graph order
                step_names = [
                    "ingest",
                    "extract",
                    "classify",
                    "llm_extract",
                    "validate_structured",
                    "chunk",
                    "embed",
                    "retrieve",
                    "answer",
                    "finalize",
                ]

                steps = await step_repo.list_for_run(run_id)
                step_map = {step.step_name: step for step in steps}

                current_state = state

                for step_name in step_names:
                    step = step_map[step_name]

                    await step_service.mark_running(step)
                    await session.commit()

                    try:
                        node = graph.nodes[step_name]
                        current_state = await node.ainvoke(
                            current_state,
                            config={"configurable": {"session": session}},
                        )

                        await step_service.mark_completed(step)
                        await session.commit()

                    except Exception as step_error:
                        await step_service.mark_failed(step, str(step_error))
                        await session.commit()
                        raise

                # 4) Mark workflow run COMPLETED
                await run_repo.mark_completed(run_id)

                # 5) Audit workflow completion
                await event_repo.record_event(
                    run_id,
                    "WORKFLOW_COMPLETED",
                )

                await session.commit()

                # --------------------------------------------------
                # 6) Post-workflow indexing (non-blocking to workflow status)
                # --------------------------------------------------
                try:
                    chunk_repo = DocumentChunkRepository(session)
                    index_service = DocumentIndexService(chunk_repo=chunk_repo)

                    chunk_count = await index_service.index_document_version(
                        document_id=current_state["document_id"],
                        document_version_id=current_state["document_version_id"],
                        content_uri=current_state["content_uri"],
                    )

                    await event_repo.record_event(
                        run_id,
                        "DOCUMENT_INDEXED",
                        {
                            "document_id": current_state["document_id"],
                            "document_version_id": current_state["document_version_id"],
                            "chunk_count": chunk_count,
                        },
                    )
                    await session.commit()

                except Exception as indexing_error:
                    # Important design decision:
                    # indexing failure should not retroactively fail a successful
                    # extraction workflow. We record the failure for observability.
                    await event_repo.record_event(
                        run_id,
                        "DOCUMENT_INDEXING_FAILED",
                        {
                            "document_id": current_state.get("document_id"),
                            "document_version_id": current_state.get("document_version_id"),
                            "error": str(indexing_error),
                        },
                    )
                    await session.commit()

            except Exception as e:
                # 6) Audit workflow failure
                await event_repo.record_event(
                    run_id,
                    "WORKFLOW_FAILED",
                    {"error": str(e)},
                )

                await failure_service.fail_run(
                    run_id,
                    actor="system",
                    reason=str(e),
                )

                await session.commit()
                raise