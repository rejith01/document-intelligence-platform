import pytest

from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository
from app.services.audit_verification_service import (
    AuditVerificationService,
    AuditVerificationError,
)


# ---------------------------------------------------------
# helpers
# ---------------------------------------------------------

async def _create_log(repo: AuditLogRepository, **kwargs) -> AuditLog:
    log = AuditLog(
        actor=kwargs.get("actor", "system"),
        action=kwargs.get("action", "TEST"),
        entity_type=kwargs.get("entity_type", "test_entity"),
        entity_id=kwargs.get("entity_id", "1"),
        event_metadata=kwargs.get("event_metadata", {"seq": str(uuid4())}),
    )
    return await repo.record(log)


# ---------------------------------------------------------
# tests
# ---------------------------------------------------------

@pytest.mark.asyncio
async def test_verify_empty_log(session: AsyncSession):
    service = AuditVerificationService(session)

    # should NOT raise
    await service.verify()


@pytest.mark.asyncio
async def test_verify_single_record(session: AsyncSession):
    repo = AuditLogRepository(session)

    await _create_log(repo)

    service = AuditVerificationService(session)

    await service.verify()  # should pass


@pytest.mark.asyncio
async def test_verify_valid_chain(session: AsyncSession):
    repo = AuditLogRepository(session)

    await _create_log(repo, entity_id="1")
    await _create_log(repo, entity_id="2")
    await _create_log(repo, entity_id="3")

    service = AuditVerificationService(session)

    await service.verify()  # should pass


@pytest.mark.asyncio
async def test_detect_tampered_payload(session: AsyncSession):
    repo = AuditLogRepository(session)

    log = await _create_log(repo, entity_id="1")

    # 🚨 tamper with stored value
    log.payload_hash = "tampered"

    await session.commit()

    service = AuditVerificationService(session)

    with pytest.raises(AuditVerificationError):
        await service.verify()


@pytest.mark.asyncio
async def test_detect_broken_chain(session: AsyncSession):
    repo = AuditLogRepository(session)

    await _create_log(repo, entity_id="1")
    second = await _create_log(repo, entity_id="2")

    # 🚨 break chain
    second.prev_hash = "broken"

    await session.commit()

    service = AuditVerificationService(session)

    with pytest.raises(AuditVerificationError):
        await service.verify()
