from app.models.audit_log import AuditLog
from app.repositories.base import BaseRepository  # 👈 THIS LINE

class AuditLogRepository(BaseRepository):
    async def record(self, log: AuditLog) -> AuditLog:
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log
    
    async def delete(self, log: AuditLog):
        raise RuntimeError("Audit logs are immutable and cannot be deleted")

    async def update(self, *args, **kwargs):
        raise RuntimeError("Audit logs are immutable and cannot be updated")