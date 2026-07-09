import uuid
import hashlib
import json
from sqlalchemy import select

from app.models.audit_log import AuditLog


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


class AuditLogRepository:
    def __init__(self, session):
        self.session = session
        self._last_chain_hash: str | None = None

    async def _get_last_chain_hash(self) -> str | None:

    # 1️⃣ If we already created logs in this UoW — use that
        if self._last_chain_hash:
            return self._last_chain_hash

        # 2️⃣ Otherwise load the REAL latest from DB (deterministic)
        result = await self.session.execute(
            select(AuditLog.chain_hash)
            .order_by(
                AuditLog.created_at.desc(),
                AuditLog.id.desc(),   # ✅ tie-breaker
            )
            .limit(1)
        )

        return result.scalar_one_or_none()




    async def record(self, log: AuditLog) -> AuditLog:
        """
        Append-only audit log.
        Hashes are computed here to guarantee integrity.
        """

        prev_hash = await self._get_last_chain_hash()

        metadata_dict = log.event_metadata or {}

        metadata_json = json.dumps(metadata_dict, sort_keys=True)

        payload = {
            "actor": log.actor,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "event_metadata": metadata_json,
        }

        payload_str = json.dumps(payload, sort_keys=True, default=str)
        payload_hash = _sha256(payload_str)

        chain_source = (prev_hash or "") + payload_hash
        chain_hash = _sha256(chain_source)

        log.id = str(uuid.uuid4())
        log.prev_hash = prev_hash
        log.payload_hash = payload_hash
        log.chain_hash = chain_hash
        log.event_metadata = metadata_json
        self.session.add(log)
        await self.session.flush()
        self._last_chain_hash = chain_hash
        return log

    # 🚫 IMMUTABILITY ENFORCEMENT

    async def delete(self, *_):
        raise RuntimeError("Audit logs are append-only")

    async def update(self, *_):
        raise RuntimeError("Audit logs are immutable")

    async def list_for_entity(
        self,
        *,
        entity_type: str,
        entity_id: str,
        limit: int = 200,
    ) -> list[AuditLog]:
        result = await self.session.execute(
            select(AuditLog)
            .where(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
    
    
    async def list_for_document(
    self,
    *,
    document_id: str,
    workflow_run_id: str | None = None,
    limit: int = 300,
            ) -> list[AuditLog]:
            filters = [
                (AuditLog.entity_type == "document") & (AuditLog.entity_id == document_id),
            ]

            if workflow_run_id:
                filters.append(
                    (AuditLog.entity_type == "workflow_run") & (AuditLog.entity_id == workflow_run_id)
                )

            stmt = (
                select(AuditLog)
                .where(filters[0] if len(filters) == 1 else (filters[0] | filters[1]))
                .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                .limit(limit)
            )

            result = await self.session.execute(stmt)
            return list(result.scalars().all())