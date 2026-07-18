import uuid
import pytest

from app.services.document_service import DocumentService
from app.repositories.document import DocumentRepository


@pytest.mark.asyncio
async def test_create_document_commits_and_returns(session):
    repo = DocumentRepository(session)
    service = DocumentService(repo)

    owner_id = uuid.uuid4()

    document = await service.create_document(
        "Service Created Document",
        owner_id,
    )

    assert document.id is not None
    assert document.name == "Service Created Document"

    # Ensure it is actually persisted
    fetched = await repo.get(
        document.id,
        owner_id,
    )

    assert fetched is not None