import pytest
from sqlalchemy import select

from app.models.workflow_run import WorkflowRunStatus
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.audit_log import AuditLog

from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.audit_log import AuditLogRepository

from app.services.workflow_failure_service import WorkflowFailureService


@pytest.mark.asyncio
async def test_fail_run_marks_failed_and_writes_audit(
    session,
    run_service,
):
    # 1️⃣ Create document
    document = Document(name="Test Doc")
    session.add(document)
    await session.commit()
    await session.refresh(document)

    # 2️⃣ Create version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://doc/v1",
        content_hash="abc",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    # 3️⃣ Start run
    run = await run_service.start_run(version.id, actor="system")

    run_repo = WorkflowRunRepository(session)
    audit_repo = AuditLogRepository(session)

    # ⚠️ REQUIRED STATE TRANSITION
    await run_repo.mark_running(run.id)

    # Create failure service
    failure_service = WorkflowFailureService(run_repo, audit_repo)

    # 4️⃣ Fail run
    reason = "OCR crashed"
    failed_run = await failure_service.fail_run(
        run.id,
        actor="system",
        reason=reason,
    )

    # 5️⃣ DB state check
    await session.refresh(failed_run)
    assert failed_run.status == WorkflowRunStatus.FAILED

    # 6️⃣ Audit log check
    result = await session.execute(
    select(AuditLog).where(AuditLog.entity_id == str(run.id))
)
    logs = result.scalars().all()

    assert len(logs) == 1
    log = logs[0]

    assert log.action == "WORKFLOW_RUN_FAILED"
    assert log.entity_id == str(run.id)
    assert reason in log.event_metadata


@pytest.mark.asyncio
async def test_fail_run_is_idempotent(
    session,
    run_service,
):
    # 1️⃣ Create document
    document = Document(name="Test Doc")
    session.add(document)
    await session.commit()
    await session.refresh(document)

    # 2️⃣ Create version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://doc/v1",
        content_hash="abc",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    # 3️⃣ Start run
    run = await run_service.start_run(version.id, actor="system")

    run_repo = WorkflowRunRepository(session)
    audit_repo = AuditLogRepository(session)

    # ⚠️ REQUIRED STATE TRANSITION
    await run_repo.mark_running(run.id)

    # Service
    failure_service = WorkflowFailureService(run_repo, audit_repo)

    # 4️⃣ Fail twice
    await failure_service.fail_run(run.id, actor="system", reason="first")
    await failure_service.fail_run(run.id, actor="system", reason="second")

    # Only one audit log should exist
    result = await session.execute(
    select(AuditLog).where(AuditLog.entity_id == str(run.id))
)
    logs = result.scalars().all()

    assert len(logs) == 1