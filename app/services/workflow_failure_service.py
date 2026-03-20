from uuid import UUID

from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.models.audit_log import AuditLog

from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.audit_log import AuditLogRepository


class WorkflowFailureService:

    def __init__(
        self,
        run_repo: WorkflowRunRepository,
        audit_repo: AuditLogRepository,
    ):
        self.run_repo = run_repo
        self.audit_repo = audit_repo

    async def fail_run(
        self,
        run_id: UUID,
        actor: str,
        reason: str,
    ) -> WorkflowRun:

        # 1️⃣ Load run
        run = await self.run_repo._get_run(run_id)

        # 2️⃣ Idempotency check
        if run.status == WorkflowRunStatus.FAILED:
            return run

        # 3️⃣ Transition to FAILED
        run = await self.run_repo.mark_failed(run_id, reason)

        # 4️⃣ Write audit log
        audit = AuditLog(
            actor=actor,
            action="WORKFLOW_RUN_FAILED",
            entity_type="workflow_run",
            entity_id=str(run.id),
            event_metadata={"reason": reason},
        )

        await self.audit_repo.record(audit)

        return run