from app.models.document_chunk import DocumentChunk
from app.repositories.document_chunk import DocumentChunkRepository
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.pdf_text_extraction_service import PDFTextExtractionService
from app.storage.local_fs import LocalFileStorage


class DocumentIndexService:
    def __init__(
        self,
        chunk_repo: DocumentChunkRepository,
        storage: LocalFileStorage | None = None,
        pdf_extractor: PDFTextExtractionService | None = None,
        chunking_service: ChunkingService | None = None,
        embedding_service: EmbeddingService | None = None,
    ):
        self.chunk_repo = chunk_repo
        self.storage = storage or LocalFileStorage()
        self.pdf_extractor = pdf_extractor or PDFTextExtractionService()
        self.chunking_service = chunking_service or ChunkingService()
        self.embedding_service = embedding_service or EmbeddingService()

    async def index_document_version(
        self,
        *,
        document_id: str,
        document_version_id: str,
        content_uri: str,
        reindex: bool = False,
    ) -> int:
        """
        Build retrieval chunks + embeddings for a specific immutable document version.

        Returns:
            int: number of chunks created
        """
        existing_count = await self.chunk_repo.get_count_for_version(document_version_id)

        if existing_count > 0 and not reindex:
            return existing_count

        if existing_count > 0 and reindex:
            await self.chunk_repo.delete_for_version(document_version_id)

        path = self.storage.resolve_uri(content_uri)
        raw_text = self.pdf_extractor.extract_text_from_path(path)

        chunk_descriptors = self.chunking_service.chunk_text(raw_text)

        chunk_texts = [chunk["content"] for chunk in chunk_descriptors]
        vectors = self.embedding_service.embed_texts(chunk_texts)

        if len(vectors) != len(chunk_descriptors):
            raise RuntimeError("Embedding count does not match chunk count")

        chunk_rows = []
        for chunk, vector in zip(chunk_descriptors, vectors):
            chunk_rows.append(
                DocumentChunk(
                    document_id=document_id,
                    document_version_id=document_version_id,
                    chunk_index=chunk["index"],
                    chunk_text=chunk["content"],
                    chunk_hash=chunk["content_hash"],
                    start_offset=chunk["start_char"],
                    end_offset=chunk["end_char"],
                    embedding=vector,
                    embedding_model=self.embedding_service.model_name,
                )
            )

        await self.chunk_repo.create_many(chunk_rows)

        return len(chunk_rows)