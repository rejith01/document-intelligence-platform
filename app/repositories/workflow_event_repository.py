import uuid
import json

from app.models.audit_log import AuditLog


class WorkflowEventRepository:

    def __init__(self, session):
        self.session = session

    async def record_event(
        self,
        actor: str | None,
        action: str,
        entity_type: str,
        entity_id: str,
        metadata: dict | None = None,
    ):

        event = AuditLog(
            id=str(uuid.uuid4()),
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,

            # FIX: convert dict → JSON string
            event_metadata=json.dumps(metadata or {}),

            prev_hash=None,
            payload_hash=None,
            chain_hash=None,
        )

        self.session.add(event)

        await self.session.flush()