import sys
from pathlib import Path
import asyncio

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.db.session import AsyncSessionLocal
from app.repositories.document_chunk import DocumentChunkRepository
from app.services.retrieval_service import RetrievalService


DOCUMENT_ID = "aba527bd-51af-4b5a-96c9-579925c44623"
QUERIES = [
    "What is the invoice total amount?",
    "What is the invoice number?",
    "Who is the vendor or seller?",
]


async def main():
    async with AsyncSessionLocal() as session:
        repo = DocumentChunkRepository(session)
        service = RetrievalService(chunk_repo=repo)

        for query in QUERIES:
            result = await service.retrieve_for_document(
                document_id=DOCUMENT_ID,
                query_text=query,
                top_k=3,
            )

            print("\n" + "=" * 100)
            print("Query:", result["query_text"])
            print("Embedding model:", result["query_embedding_model"])
            print("Top chunk count:", len(result["top_chunks"]))
            print("=" * 100)

            for chunk in result["top_chunks"]:
                print(f"Rank: {chunk['rank']}")
                print(f"Score: {chunk['score']:.4f}")
                print(f"Chunk index: {chunk['chunk_index']}")
                print(f"Chunk id: {chunk['chunk_id']}")
                print(f"Document version id: {chunk['document_version_id']}")
                print("Chunk text:")
                print(chunk["chunk_text"])
                print("-" * 100)


if __name__ == "__main__":
    asyncio.run(main())