from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document_chunk import DocumentChunk


class DocumentChunkRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, chunk: DocumentChunk) -> DocumentChunk:
        self.db.add(chunk)
        await self.db.flush()
        return chunk

    async def create_many(self, chunks: list[DocumentChunk]) -> None:
        self.db.add_all(chunks)
        await self.db.flush()

    async def list_for_document(self, document_id: str) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_for_document_with_embeddings(
        self,
        document_id: str,
        embedding_model: str | None = None,
    ) -> list[DocumentChunk]:
        stmt = select(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.embedding.is_not(None),
        )

        if embedding_model:
            stmt = stmt.where(DocumentChunk.embedding_model == embedding_model)

        stmt = stmt.order_by(DocumentChunk.chunk_index.asc())

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_for_version(self, document_version_id: str) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_version_id == document_version_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_count_for_version(self, document_version_id: str) -> int:
        stmt = (
            select(func.count())
            .select_from(DocumentChunk)
            .where(DocumentChunk.document_version_id == document_version_id)
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def delete_for_version(self, document_version_id: str) -> None:
        stmt = delete(DocumentChunk).where(
            DocumentChunk.document_version_id == document_version_id
        )
        await self.db.execute(stmt)
        await self.db.flush()