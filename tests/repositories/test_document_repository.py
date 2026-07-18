import uuid
import pytest

from app.models.document import Document
from app.repositories.document import DocumentRepository


@pytest.mark.asyncio
async def test_create_and_get_document(session):
    repo = DocumentRepository(session)

    owner_id = uuid.uuid4()

    doc = Document(
        name="Test Document",
        owner_id=owner_id,
    )

    created = await repo.create(doc)

    assert created.id is not None

    fetched = await repo.get(
        created.id,
        owner_id,
    )

    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.name == "Test Document"


@pytest.mark.asyncio
async def test_get_nonexistent_document_returns_none(session):
    repo = DocumentRepository(session)

    owner_id = uuid.uuid4()

    result = await repo.get(
        uuid.uuid4(),
        owner_id,
    )

    assert result is None
