import uuid
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository):

    async def get(self, document_id: uuid.UUID, owner_id: uuid.UUID) -> Document | None:
        stmt = (
            select(Document)
            .where(
                Document.id == document_id,
                Document.owner_id == owner_id
            )
            .options(selectinload(Document.versions))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(self, owner_id: uuid.UUID, limit: int = 100, offset: int = 0) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.owner_id == owner_id)
            .options(selectinload(Document.versions).selectinload(DocumentVersion.workflow_runs))
            .order_by(Document.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, document: Document) -> Document:
        self.session.add(document)
        await self.session.flush()
        await self.session.refresh(document)
        return document
