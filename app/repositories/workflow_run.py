import uuid
from sqlalchemy import select

from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.repositories.base import BaseRepository
from app.domain.errors import InvalidWorkflowRunTransition


class WorkflowRunRepository(BaseRepository):
    """
    Repository responsible for enforcing WorkflowRun truth and invariants.
    """

    # ----------------------------
    # Existing methods (unchanged)
    # ----------------------------

    async def create(self, run: WorkflowRun) -> WorkflowRun:
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def list_for_version(
        self, document_version_id: uuid.UUID
    ) -> list[WorkflowRun]:
        stmt = (
            select(WorkflowRun)
            .where(WorkflowRun.document_version_id == document_version_id)
            .order_by(WorkflowRun.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # ---------------------------------
    # Day 8 additions (authoritative)
    # ---------------------------------

    async def _get_run(self, run_id: uuid.UUID) -> WorkflowRun:
        """
        Internal helper.
        Single source of truth for loading a WorkflowRun.
        """
        result = await self.session.execute(
            select(WorkflowRun).where(WorkflowRun.id == run_id)
        )
        run = result.scalar_one_or_none()

        if run is None:
            raise ValueError(f"WorkflowRun {run_id} not found")

        return run

    async def mark_running(self, run_id: uuid.UUID) -> None:
        """
        Transition: PENDING → RUNNING
        """
        run = await self._get_run(run_id)

        if run.status != WorkflowRunStatus.PENDING:
            raise InvalidWorkflowRunTransition(
                f"Cannot mark RUNNING from {run.status}"
            )

        run.status = WorkflowRunStatus.RUNNING
        await self.session.flush()

    async def mark_completed(self, run_id: uuid.UUID) -> None:
        """
        Transition: RUNNING → COMPLETED
        """
        run = await self._get_run(run_id)

        if run.status != WorkflowRunStatus.RUNNING:
            raise InvalidWorkflowRunTransition(
                f"Cannot mark COMPLETED from {run.status}"
            )

        run.status = WorkflowRunStatus.COMPLETED
        await self.session.flush()

    async def mark_failed(self, run_id: uuid.UUID, reason: str) -> None:
        """
        Transition: RUNNING → FAILED
        """
        run = await self._get_run(run_id)

        if run.status != WorkflowRunStatus.RUNNING:
            raise InvalidWorkflowRunTransition(
                f"Cannot mark FAILED from {run.status}"
            )

        run.status = WorkflowRunStatus.FAILED
        # failure reason is recorded via AuditLog / WorkflowState for now
        await self.session.flush()
