import uuid
from sqlalchemy import select

from app.models.workflow_run import WorkflowRun
from app.repositories.base import BaseRepository


class WorkflowRunRepository(BaseRepository):
    async def create(self, run: WorkflowRun) -> WorkflowRun:
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def list_for_version(self, document_version_id: uuid.UUID) -> list[WorkflowRun]:
        stmt = (
            select(WorkflowRun)
            .where(WorkflowRun.document_version_id == document_version_id)
            .order_by(WorkflowRun.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
