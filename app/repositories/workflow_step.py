from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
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

        old_status = step.status  # capture truth BEFORE mutation

        step.status = new_status
        await self.session.commit()
        await self.session.refresh(step)

        # ✅ Audit AFTER successful state change
        await self.audit_repo.record(
            AuditLog(
                actor="system",
                action="workflow_step_transition",
                entity_type="workflow_step",
                entity_id=str(step.id),
                event_metadata=f"{old_status} -> {new_status}",
            )
        )

        return step
    
    async def create(self, step: WorkflowStep):
        self.session.add(step)
        await self.session.commit()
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