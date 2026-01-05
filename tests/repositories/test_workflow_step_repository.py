import pytest

from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.models.workflow_step import WorkflowStep, WorkflowStepStatus

from app.repositories.document import DocumentRepository
from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.workflow_step import WorkflowStepRepository
from app.repositories.audit_log import AuditLogRepository


@pytest.mark.asyncio
async def test_create_workflow_step(session):
    # ---- Setup document
    doc_repo = DocumentRepository(session)
    document = await doc_repo.create(Document(name="Step Test"))

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://bucket/step.pdf",
        content_hash="hash-step",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    # ---- Setup workflow run
    run_repo = WorkflowRunRepository(session)
    run = await run_repo.create(
        WorkflowRun(
            document_version_id=version.id,
            status=WorkflowRunStatus.RUNNING,
            triggered_by="system",
        )
    )

    # ---- NEW: audit + step repository wiring
    audit_repo = AuditLogRepository(session)
    step_repo = WorkflowStepRepository(session, audit_repo)

    step = WorkflowStep(
        workflow_run_id=run.id,
        step_name="OCR",
        step_order=1,
        status=WorkflowStepStatus.COMPLETED,
    )

    created = await step_repo.create(step)

    assert created.id is not None
    assert created.step_order == 1
    assert created.status == WorkflowStepStatus.COMPLETED


@pytest.mark.asyncio
async def test_multiple_steps_ordered_correctly(session):
    # ---- Setup document
    doc_repo = DocumentRepository(session)
    document = await doc_repo.create(Document(name="Ordering Test"))

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://bucket/order.pdf",
        content_hash="hash-order",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    # ---- Setup workflow run
    run_repo = WorkflowRunRepository(session)
    run = await run_repo.create(
        WorkflowRun(
            document_version_id=version.id,
            status=WorkflowRunStatus.RUNNING,
            triggered_by="system",
        )
    )

    # ---- NEW: audit + step repository wiring
    audit_repo = AuditLogRepository(session)
    step_repo = WorkflowStepRepository(session, audit_repo)

    step1 = WorkflowStep(
        workflow_run_id=run.id,
        step_name="OCR",
        step_order=1,
        status=WorkflowStepStatus.COMPLETED,
    )

    step2 = WorkflowStep(
        workflow_run_id=run.id,
        step_name="Classification",
        step_order=2,
        status=WorkflowStepStatus.FAILED,
        error_message="Model timeout",
    )

    await step_repo.create(step1)
    await step_repo.create(step2)

    steps = await step_repo.list_for_run(run.id)

    assert len(steps) == 2
    assert steps[0].step_order == 1
    assert steps[0].status == WorkflowStepStatus.COMPLETED
    assert steps[1].step_order == 2
    assert steps[1].status == WorkflowStepStatus.FAILED
