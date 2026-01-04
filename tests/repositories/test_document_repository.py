import uuid
import pytest

from app.models.document import Document
from app.repositories.document import DocumentRepository


@pytest.mark.asyncio
async def test_create_and_get_document(session):
    repo = DocumentRepository(session)

    doc = Document(name="Test Document")

    created = await repo.create(doc)

    assert created.id is not None

    fetched = await repo.get(created.id)

    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.name == "Test Document"


@pytest.mark.asyncio
async def test_get_nonexistent_document_returns_none(session):
    repo = DocumentRepository(session)

    result = await repo.get(uuid.uuid4())

    assert result is None
