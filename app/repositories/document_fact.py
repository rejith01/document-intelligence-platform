from sqlalchemy import select

from app.models.document_fact import DocumentFact
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository


class DocumentFactRepository:

    def __init__(self, session):
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def create(
        self,
        fact: DocumentFact,
        *,
        actor: str = "system",
        action: str = "DOCUMENT_FACT_CREATED",
        event_metadata: dict | None = None,
    ) -> DocumentFact:
        """
        Append-only fact insertion with audit trail.
        """
        self.session.add(fact)
        await self.session.flush()

        await self.audit_repo.record(
            AuditLog(
                actor=actor,
                action=action,
                entity_type="document_fact",
                entity_id=str(fact.id),
                event_metadata=event_metadata,
            )
        )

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

    async def get_latest_for_document(self, document_id: str) -> DocumentFact | None:
        """
        Fetch latest fact snapshot for a document.
        """
        result = await self.session.execute(
            select(DocumentFact)
            .where(DocumentFact.document_id == document_id)
            .order_by(DocumentFact.created_at.desc(), DocumentFact.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    # 🚫 Enforce immutability at repository level too
    async def delete(self, *_):
        raise RuntimeError("DocumentFacts are append-only")

    async def update(self, *_):
        raise RuntimeError("DocumentFacts are immutable")