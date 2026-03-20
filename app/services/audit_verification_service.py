from typing import Dict

import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.repositories.audit_log import _sha256


class AuditVerificationError(Exception):
    pass


class AuditVerificationService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def verify(self) -> None:
        result = await self.session.execute(select(AuditLog))
        logs = result.scalars().all()

        if not logs:
            return

        # Build lookup by prev_hash
        by_prev: Dict[str | None, AuditLog] = {
            log.prev_hash: log for log in logs
        }

        previous_chain_hash = None
        visited = 0

        while previous_chain_hash in by_prev:
            log = by_prev[previous_chain_hash]

            # Rebuild payload EXACTLY like repository
            payload = {
                "actor": log.actor,
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "event_metadata": log.event_metadata,
            }

            payload_str = json.dumps(payload, sort_keys=True, default=str)
            recomputed_payload_hash = _sha256(payload_str)

            if recomputed_payload_hash != log.payload_hash:
                raise AuditVerificationError(
                    f"Payload hash mismatch for audit log {log.id}"
                )

            chain_source = (previous_chain_hash or "") + recomputed_payload_hash
            recomputed_chain_hash = _sha256(chain_source)

            if recomputed_chain_hash != log.chain_hash:
                raise AuditVerificationError(
                    f"Chain hash mismatch at audit log {log.id}"
                )

            previous_chain_hash = log.chain_hash
            visited += 1

        if visited != len(logs):
            raise AuditVerificationError("Audit log chain is fragmented")
