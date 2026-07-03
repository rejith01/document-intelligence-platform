from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository


class WorkflowEventRepository:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def record_event(
        self,
        run_id: str,
        event: str,
        metadata: dict | None = None,
    ):

        log = AuditLog(
            actor="system",
            action=event,
            entity_type="workflow_run",
            entity_id=str(run_id),
            event_metadata=metadata or {},
        )

        await self.audit_repo.record(log)