import uuid
import pytest

from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.repositories.workflow_run import WorkflowRunRepository
from app.domain.errors import InvalidWorkflowRunTransition


@pytest.mark.asyncio
async def test_mark_running_from_pending(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.PENDING,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    await repo.mark_running(run.id)

    assert run.status == WorkflowRunStatus.RUNNING


@pytest.mark.asyncio
async def test_mark_completed_from_pending_fails(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.PENDING,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    with pytest.raises(InvalidWorkflowRunTransition):
        await repo.mark_completed(run.id)


@pytest.mark.asyncio
async def test_mark_completed_from_running(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.RUNNING,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    await repo.mark_completed(run.id)

    assert run.status == WorkflowRunStatus.COMPLETED


@pytest.mark.asyncio
async def test_mark_failed_from_running(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.RUNNING,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    await repo.mark_failed(run.id, reason="test failure")

    assert run.status == WorkflowRunStatus.FAILED


@pytest.mark.asyncio
async def test_failed_run_cannot_restart(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.FAILED,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    with pytest.raises(InvalidWorkflowRunTransition):
        await repo.mark_running(run.id)


@pytest.mark.asyncio
async def test_completed_run_cannot_fail(session):
    repo = WorkflowRunRepository(session)

    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="test",
        status=WorkflowRunStatus.COMPLETED,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    with pytest.raises(InvalidWorkflowRunTransition):
        await repo.mark_failed(run.id, reason="late failure")
