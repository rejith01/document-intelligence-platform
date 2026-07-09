from __future__ import annotations

from app.models.workflow_step import WorkflowStep, WorkflowStepStatus
from app.repositories.workflow_step import WorkflowStepRepository


WORKFLOW_STEP_ORDER = {
    "ingest": 1,
    "extract": 2,
    "classify": 3,
    "llm_extract": 4,
    "validate_structured": 5,
    "chunk": 6,
    "embed": 7,
    "retrieve": 8,
    "answer": 9,
    "finalize": 10,
}


class WorkflowStepService:
    def __init__(self, step_repo: WorkflowStepRepository):
        self.step_repo = step_repo

    async def create_pending_steps(self, workflow_run_id):
        created_steps = []

        for step_name, step_order in WORKFLOW_STEP_ORDER.items():
            step = WorkflowStep(
                workflow_run_id=workflow_run_id,
                step_order=step_order,
                step_name=step_name,
                status=WorkflowStepStatus.PENDING,
            )
            created = await self.step_repo.create(step)
            created_steps.append(created)

        return created_steps

    async def mark_running(self, step: WorkflowStep):
        return await self.step_repo.transition_status(step, WorkflowStepStatus.RUNNING)

    async def mark_completed(self, step: WorkflowStep):
        return await self.step_repo.transition_status(step, WorkflowStepStatus.COMPLETED)

    async def mark_failed(self, step: WorkflowStep, error_message: str):
        step.error_message = error_message
        return await self.step_repo.transition_status(step, WorkflowStepStatus.FAILED)