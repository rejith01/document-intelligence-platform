import pytest
from app.models.workflow_step import WorkflowStepStatus
from app.repositories.workflow_step import InvalidWorkflowStepTransition
from app.models.document import Document
from app.models.document_version import DocumentVersion

@pytest.mark.asyncio
async def test_step_cannot_move_backward(step_repo, step):
    await step_repo.transition_status(step, WorkflowStepStatus.RUNNING)

    await step_repo.transition_status(step, WorkflowStepStatus.FAILED)

    with pytest.raises(InvalidWorkflowStepTransition):
        await step_repo.transition_status(step, WorkflowStepStatus.RUNNING)

@pytest.mark.asyncio
async def test_retry_creates_new_run(
    run_service,
    session,
):
    # 1️⃣ Create document
    document = Document(name="Test Doc")
    session.add(document)
    await session.commit()
    await session.refresh(document)

    # 2️⃣ Create document version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://doc/v1",
        content_hash="abc123",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    version_id = version.id

    # 3️⃣ First run fails
    r1 = await run_service.start_run(version_id, "system")
    await run_service.mark_failed(r1)

    # 4️⃣ Retry creates a NEW run
    r2 = await run_service.start_run(version_id, "system")

    assert r1.id != r2.id

@pytest.mark.asyncio
async def test_workflow_step_cannot_be_deleted(step_repo, step):
    with pytest.raises(Exception):
        await step_repo.delete(step)