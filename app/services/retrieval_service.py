from math import sqrt
from uuid import UUID
from app.models.document_chunk import DocumentChunk
from app.repositories.document_chunk import DocumentChunkRepository
from app.services.embedding_service import EmbeddingService


class RetrievalService:
    def __init__(
        self,
        chunk_repo: DocumentChunkRepository,
        embedding_service: EmbeddingService | None = None,
    ):
        self.chunk_repo = chunk_repo
        self.embedding_service = embedding_service or EmbeddingService()

    @staticmethod
    def _normalize_document_id(document_id: str) -> str:
        """
        Normalize UUID strings to the DB format used by this project.
        Current SQLite rows store ids as 32-char hex without hyphens.
        """
        try:
            return UUID(document_id).hex
        except ValueError:
            return document_id

    async def retrieve_for_document(
        self,
        *,
        document_id: str,
        query_text: str,
        top_k: int = 5,
    ) -> dict:
        if not document_id:
            raise RuntimeError("document_id is required")

        if not isinstance(query_text, str) or not query_text.strip():
            raise RuntimeError("query_text must be a non-empty string")

        if top_k <= 0:
            raise RuntimeError("top_k must be greater than 0")

        query_embedding = self.embedding_service.embed_text(query_text)

        normalized_document_id = self._normalize_document_id(document_id)

        chunks = await self.chunk_repo.list_for_document_with_embeddings(
            document_id=normalized_document_id,
            embedding_model=self.embedding_service.model_name,
        )

        if not chunks:
            return {
                "query_text": query_text,
                "query_embedding_model": self.embedding_service.model_name,
                "top_chunks": [],
            }

        scored_chunks = []

        for chunk in chunks:
            if not chunk.embedding:
                continue

            score = self._cosine_similarity(query_embedding, chunk.embedding)

            scored_chunks.append(
                {
                    "chunk_id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "chunk_text": chunk.chunk_text,
                    "chunk_hash": chunk.chunk_hash,
                    "document_id": chunk.document_id,
                    "document_version_id": chunk.document_version_id,
                    "start_offset": chunk.start_offset,
                    "end_offset": chunk.end_offset,
                    "embedding_model": chunk.embedding_model,
                    "score": score,
                }
            )

        scored_chunks.sort(key=lambda item: item["score"], reverse=True)

        top_chunks = scored_chunks[:top_k]

        for rank, chunk in enumerate(top_chunks, start=1):
            chunk["rank"] = rank

        return {
            "query_text": query_text,
            "query_embedding_model": self.embedding_service.model_name,
            "top_chunks": top_chunks,
        }

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            raise RuntimeError("Embedding dimension mismatch")

        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sqrt(sum(x * x for x in a))
        norm_b = sqrt(sum(y * y for y in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)