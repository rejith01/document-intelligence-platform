import uuid
from app.workflows.graph import build_workflow_graph
from app.repositories.workflow_run import WorkflowRunRepository
from app.services.workflow_failure_service import WorkflowFailureService
from app.repositories.workflow_event_repository import WorkflowEventRepository
from app.repositories.audit_log import AuditLogRepository
from app.db.session import AsyncSessionLocal


class WorkflowExecutionService:

    def __init__(self):
        # We now manage sessions per execution to avoid issues with closed background sessions
        pass

    async def execute(self, state: dict):
        async with AsyncSessionLocal() as session:
            # Initialize repos with the fresh session
            run_repo = WorkflowRunRepository(session)
            audit_repo = AuditLogRepository(session)
            event_repo = WorkflowEventRepository(session)
            failure_service = WorkflowFailureService(run_repo, audit_repo)

            run_id_str = state["workflow_run_id"]
            run_id = uuid.UUID(run_id_str)

            try:
                # ✅ record workflow start
                await event_repo.record_event(
                    run_id,
                    "WORKFLOW_STARTED",
                )

                # mark RUNNING
                await run_repo.mark_running(run_id)
                await session.commit()

                graph = build_workflow_graph()

                # Execute graph with the session injected into config
                await graph.ainvoke(
                    state,
                    config={"configurable": {"session": session}}
                )

                # mark COMPLETED
                await run_repo.mark_completed(run_id)

                # ✅ record completion event
                await event_repo.record_event(
                    run_id,
                    "WORKFLOW_COMPLETED",
                )
                await session.commit()

            except Exception as e:
                # ✅ record failure event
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

                # Re-raise to allow background task logging
                raise