from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


class WorkflowEventRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def record_event(
        self,
        run_id: str,
        event: str,
        metadata: dict | None = None,
    ):

        log = AuditLog(
            action=event,
            entity_type="workflow_run",
            entity_id=str(run_id),
            event_metadata=metadata or {},
        )

        self.session.add(log)
        await self.session.flush()