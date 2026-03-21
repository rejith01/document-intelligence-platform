from sqlalchemy import select

from app.models.document_fact import DocumentFact


class DocumentFactRepository:

    def __init__(self, session):
        self.session = session

    async def create(self, fact: DocumentFact) -> DocumentFact:
        """
        Append-only fact insertion.
        """
        self.session.add(fact)
        await self.session.flush()
        return fact

    async def get_by_document_version(self, document_version_id: str):
        """
        Fetch all facts for a document version.
        """
        result = await self.session.execute(
            select(DocumentFact).where(
                DocumentFact.document_version_id == document_version_id
            )
        )
        return result.scalars().all()

    async def get_by_workflow_run(self, workflow_run_id: str):
        """
        Fetch facts produced by a workflow run.
        """
        result = await self.session.execute(
            select(DocumentFact).where(
                DocumentFact.workflow_run_id == workflow_run_id
            )
        )
        return result.scalars().all()

    # 🚫 Enforce immutability at repository level too

    async def delete(self, *_):
        raise RuntimeError("DocumentFacts are append-only")

    async def update(self, *_):
        raise RuntimeError("DocumentFacts are immutable")