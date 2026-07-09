import asyncio
from dotenv import load_dotenv

load_dotenv()   # loads OPENAI_API_KEY / EMBEDDING_PROVIDER from .env

from app.db.session import AsyncSessionLocal
from app.repositories.document_chunk import DocumentChunkRepository
from app.services.document_index_service import DocumentIndexService


DOCUMENT_ID = "aba527bd51af4b5a96c9579925c44623"
DOCUMENT_VERSION_ID = "e4acf5ec7791425b9d2ea3aaa07ee268"
CONTENT_URI = "localfs://3634f0d5ff93fedf7a645c0c9e1dc84f9ac0ac1dcb529d029c6c9d4c28b97f21"


async def main():
    async with AsyncSessionLocal() as session:
        chunk_repo = DocumentChunkRepository(session)
        index_service = DocumentIndexService(chunk_repo=chunk_repo)

        chunk_count = await index_service.index_document_version(
            document_id=DOCUMENT_ID,
            document_version_id=DOCUMENT_VERSION_ID,
            content_uri=CONTENT_URI,
            reindex=True,
        )

        await session.commit()
        print(f"Reindexed document version successfully. chunk_count={chunk_count}")


if __name__ == "__main__":
    asyncio.run(main())