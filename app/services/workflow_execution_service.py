from app.workflows.graph import build_workflow_graph
from app.repositories.workflow_run import WorkflowRunRepository
from app.services.workflow_failure_service import WorkflowFailureService
from app.repositories.workflow_event_repository import WorkflowEventRepository


class WorkflowExecutionService:

    def __init__(self, run_repo, audit_repo):
        self.run_repo = run_repo
        self.audit_repo = audit_repo
        self.failure_service = WorkflowFailureService(run_repo, audit_repo)

        # ✅ event recorder
        self.event_repo = WorkflowEventRepository(run_repo.session)

    async def execute(self, state):

        run_id = state["workflow_run_id"]

        # ✅ record workflow start
        await self.event_repo.record_event(
            run_id,
            "WORKFLOW_STARTED",
        )

        # mark RUNNING
        await self.run_repo.mark_running(run_id)

        graph = build_workflow_graph()

        try:
            graph.invoke(state)

            await self.run_repo.mark_completed(run_id)

            # ✅ record completion event
            await self.event_repo.record_event(
                run_id,
                "WORKFLOW_COMPLETED",
            )

        except Exception as e:

            # ✅ record failure event
            await self.event_repo.record_event(
                run_id,
                "WORKFLOW_FAILED",
                {"error": str(e)},
            )

            await self.failure_service.fail_run(
                run_id,
                actor="system",
                reason=str(e),
            )

            raise