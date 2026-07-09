from app.models.document_fact import DocumentFact
from app.repositories.document_fact import DocumentFactRepository
from datetime import datetime, UTC

class DocumentFactService:

    def __init__(self, fact_repo: DocumentFactRepository):
        self.fact_repo = fact_repo

    async def record_facts(
        self,
        document_id: str,
        document_version_id: str,
        workflow_run_id: str,
        facts: dict,
    ) -> DocumentFact:
        """
        Persist extracted structured facts for a document version.
        Facts are append-only and traceable to the workflow run.
        """

        fact = DocumentFact(
            document_id=...,
            document_version_id=...,
            workflow_run_id=...,
            facts=...,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        return await self.fact_repo.create(fact)