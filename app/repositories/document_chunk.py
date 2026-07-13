from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
import math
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
    
    @staticmethod
    def _cosine_similarity(
        vector1: list[float],
        vector2: list[float],
    ) -> float:
        """
        Compute cosine similarity between two embedding vectors.
        """

        if not vector1 or not vector2:
            return 0.0

        if len(vector1) != len(vector2):
            return 0.0

        dot = sum(a * b for a, b in zip(vector1, vector2))

        norm1 = math.sqrt(sum(a * a for a in vector1))
        norm2 = math.sqrt(sum(b * b for b in vector2))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot / (norm1 * norm2)

    async def search_similar_chunks(
        self,
        *,
        document_id: str,
        query_embedding: list[float],
        top_k: int = 20,
    ) -> list[dict]:
        """
        Pure Python semantic search.

        Loads all embedded chunks for a document,
        computes cosine similarity,
        returns the highest scoring chunks.
        """

        chunks = await self.list_for_document_with_embeddings(
            document_id=document_id,
        )

        scored_chunks = []

        for chunk in chunks:

            similarity = self._cosine_similarity(
                query_embedding,
                chunk.embedding,
            )

            scored_chunks.append(
                {
                    "chunk_id": str(chunk.id),
                    "chunk_index": chunk.chunk_index,
                    "chunk_text": chunk.chunk_text,
                    "chunk_hash": chunk.chunk_hash,
                    "document_id": chunk.document_id,
                    "document_version_id": chunk.document_version_id,
                    "start_offset": chunk.start_offset,
                    "end_offset": chunk.end_offset,
                    "embedding_model": chunk.embedding_model,
                    "score": similarity,
                }
            )

        scored_chunks.sort(
            key=lambda c: c["score"],
            reverse=True,
        )

        return scored_chunks[:top_k]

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