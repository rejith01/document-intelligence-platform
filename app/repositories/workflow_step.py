from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.workflow_step_rules import ALLOWED_TRANSITIONS
from app.models.workflow_step import WorkflowStep
from app.repositories.base import BaseRepository


class InvalidWorkflowStepTransition(Exception):
    pass


class WorkflowStepRepository(BaseRepository):
    async def transition_status(self, step, new_status):
        allowed = ALLOWED_TRANSITIONS[step.status]

        if new_status not in allowed:
            raise InvalidWorkflowStepTransition(
                f"Illegal transition {step.status} → {new_status}"
            )

        step.status = new_status
        await self.session.commit()
        await self.session.refresh(step)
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