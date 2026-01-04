import pytest
import uuid

from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.repositories.document import DocumentRepository
from app.repositories.workflow_run import WorkflowRunRepository


@pytest.mark.asyncio
async def test_create_workflow_run(session):
    # Setup document + version
    doc_repo = DocumentRepository(session)
    document = await doc_repo.create(Document(name="Workflow Test"))

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://bucket/file.pdf",
        content_hash="hash123",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    run_repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.PENDING,
        triggered_by="system",
    )

    created = await run_repo.create(run)

    assert created.id is not None
    assert created.document_version_id == version.id
    assert created.status == WorkflowRunStatus.PENDING


    
@pytest.mark.asyncio
async def test_multiple_runs_allowed_for_same_version(session):
    doc_repo = DocumentRepository(session)
    document = await doc_repo.create(Document(name="Retry Test"))

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://bucket/retry.pdf",
        content_hash="hash456",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    run_repo = WorkflowRunRepository(session)

    run1 = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.FAILED,
        triggered_by="system",
    )
    run2 = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.PENDING,
        triggered_by="system",
    )

    await run_repo.create(run1)
    await run_repo.create(run2)

    runs = await run_repo.list_for_version(version.id)

    assert len(runs) == 2
    assert runs[0].status == WorkflowRunStatus.FAILED
    assert runs[1].status == WorkflowRunStatus.PENDING
