from sqlalchemy import select
from app.domain.workflow_step_rules import ALLOWED_TRANSITIONS
from app.models.workflow_step import WorkflowStep
from app.repositories.base import BaseRepository
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository


class InvalidWorkflowStepTransition(Exception):
    pass


class WorkflowStepRepository(BaseRepository):
    def __init__(self, session, audit_repo: AuditLogRepository):
        super().__init__(session)
        self.audit_repo = audit_repo

    async def transition_status(self, step, new_status):
        allowed = ALLOWED_TRANSITIONS[step.status]

        if new_status not in allowed:
            raise InvalidWorkflowStepTransition(
                f"Illegal transition {step.status} → {new_status}"
            )

        old_status = step.status

        step.status = new_status

        # ✅ FLUSH instead of commit
        await self.session.flush()
        await self.session.refresh(step)

        # ✅ Audit inside same transaction
        await self.audit_repo.record(
        AuditLog(
        actor="system",
        action="WORKFLOW_STEP_TRANSITION",
        entity_type="workflow_step",
        entity_id=str(step.id),
        event_metadata={
            "step_name": step.step_name,
            "old_status": old_status.value if hasattr(old_status, "value") else str(old_status),
            "new_status": new_status.value if hasattr(new_status, "value") else str(new_status),
            "workflow_run_id": str(step.workflow_run_id),
            "step_order": step.step_order,
            "error_message": step.error_message,
        },
    )
)

        return step

    async def create(self, step: WorkflowStep):
        self.session.add(step)
        await self.session.flush()
        await self.session.refresh(step)
        return step

    async def list_for_run(self, workflow_run_id):
        stmt = (
            select(WorkflowStep)
            .where(WorkflowStep.workflow_run_id == workflow_run_id)
            .order_by(WorkflowStep.step_order)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def delete(self, step):
        raise RuntimeError("Workflow steps are immutable and cannot be deleted")
