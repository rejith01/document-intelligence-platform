from uuid import uuid4

from app.models.document_fact import DocumentFact
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository


class DocumentFactRepository:
    def __init__(self, session):
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def create(
        self,
        document_id: str,
        document_version_id: str,
        workflow_run_id: str,
        facts: dict,
    ) -> DocumentFact:

        # 1️⃣ Create immutable fact
        fact = DocumentFact(
            id=str(uuid4()),
            document_id=document_id,
            document_version_id=document_version_id,
            workflow_run_id=workflow_run_id,
            facts=facts,
        )

        self.session.add(fact)
        await self.session.flush()
        await self.session.refresh(fact)

        # 2️⃣ Audit (hash will be computed inside AuditLogRepository)
        await self.audit_repo.record(
            AuditLog(
                actor="system",
                action="CREATE",
                entity_type="DocumentFact",
                entity_id=str(fact.id),
                event_metadata=None,
            )
        )

        # ❌ NO COMMIT HERE
        return fact
