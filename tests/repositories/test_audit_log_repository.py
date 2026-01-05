import pytest
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository


@pytest.mark.asyncio
async def test_audit_log_is_append_only(session):
    repo = AuditLogRepository(session)

    log = AuditLog(
        actor="system",
        action="test_event",
        entity_type="test",
        entity_id="123",
    )

    created = await repo.record(log)

    assert created.id is not None

    with pytest.raises(RuntimeError):
        await repo.delete(created)

    with pytest.raises(RuntimeError):
        await repo.update(created)

@pytest.mark.asyncio
async def test_audit_log_can_be_recorded(session):
    repo = AuditLogRepository(session)

    log = AuditLog(
        actor="system",
        action="test_event",
        entity_type="test_entity",
        entity_id="123",
        event_metadata="some details",
    )

    created = await repo.record(log)

    assert created.id is not None
    assert created.actor == "system"
    assert created.action == "test_event"

@pytest.mark.asyncio
async def test_audit_log_cannot_be_deleted(session):
    repo = AuditLogRepository(session)

    log = AuditLog(
        actor="system",
        action="delete_attempt",
        entity_type="test_entity",
        entity_id="456",
    )

    created = await repo.record(log)

    with pytest.raises(RuntimeError):
        await repo.delete(created)

@pytest.mark.asyncio
async def test_audit_log_cannot_be_updated(session):
    repo = AuditLogRepository(session)

    log = AuditLog(
        actor="system",
        action="update_attempt",
        entity_type="test_entity",
        entity_id="789",
    )

    created = await repo.record(log)

    with pytest.raises(RuntimeError):
        await repo.update(created)