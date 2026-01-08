import uuid
import pytest

from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.repositories.workflow_run import WorkflowRunRepository
from app.services.document_service import DocumentService


class FailingGraph:
    async def ainvoke(self, state: dict):
        raise RuntimeError("simulated graph failure")


@pytest.mark.asyncio
async def test_graph_failure_marks_workflow_run_failed(session):
    """
    Integration test:
    If the workflow graph fails, the WorkflowRun MUST be marked FAILED.
    """

    # Arrange
    run = WorkflowRun(
        document_version_id=uuid.uuid4(),
        triggered_by="integration-test",
        status=WorkflowRunStatus.PENDING,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    run_repo = WorkflowRunRepository(session)

    service = DocumentService(
        document_repo=None,  # not needed for this test
        workflow_run_repo=run_repo,
    )

    # Monkey-patch graph with a failing one
    service_graph = FailingGraph()

    state = {
        "document_id": str(uuid.uuid4()),
        "document_version_id": str(uuid.uuid4()),
        "workflow_run_id": run.id,
        "status": "STARTED",
        "errors": [],
    }

    # Act + Assert
    with pytest.raises(RuntimeError, match="simulated graph failure"):
        await service.run_workflow_with_graph(
            state=state,
            graph=service_graph,
        )

    # Reload run from DB
    refreshed = await run_repo._get_run(run.id)

    assert refreshed.status == WorkflowRunStatus.FAILED
