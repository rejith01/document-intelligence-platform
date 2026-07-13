from app.repositories.document_chunk import DocumentChunkRepository
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_reranker import RetrievalReranker


class RetrievalService:
    def __init__(
        self,
        chunk_repo: DocumentChunkRepository,
        embedding_service: EmbeddingService | None = None,
        reranker: RetrievalReranker | None = None,
    ):
        self.chunk_repo = chunk_repo
        self.embedding_service = embedding_service or EmbeddingService()
        self.reranker = reranker or RetrievalReranker()

    async def retrieve_for_document(
        self,
        *,
        document_id: str,
        query_text: str,
        top_k: int = 5,
    ) -> dict:

        #
        # Embed query
        #
        query_embedding = self.embedding_service.embed_text(query_text)

        #
        # Retrieve MORE candidates than we finally return.
        #
        candidate_count = max(top_k * 4, 20)

        candidate_chunks = await self.chunk_repo.search_similar_chunks(
            document_id=document_id,
            query_embedding=query_embedding,
            top_k=candidate_count,
        )

        #
        # Hybrid reranking
        #
        reranked_chunks = self.reranker.rerank(
            question=query_text,
            chunks=candidate_chunks,
        )

        #
        # Final Top-K
        #
        final_chunks = reranked_chunks[:top_k]

        return {
            "query_text": query_text,
            "query_embedding_model": self.embedding_service.model_name,
            "top_chunks": final_chunks,
        }