import uuid
from app.models.document import Document
from app.repositories.document import DocumentRepository


class DocumentService:
    def __init__(self, repo: DocumentRepository):
        self.repo = repo

    async def create_document(self, name: str) -> Document:
        document = Document(name=name)
        return await self.repo.create(document)

    async def get_document(self, document_id: uuid.UUID) -> Document | None:
        return await self.repo.get(document_id)
