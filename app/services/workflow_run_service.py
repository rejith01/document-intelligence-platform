from app.models.workflow_run import WorkflowRun, WorkflowRunStatus

class WorkflowRunService:
    def __init__(self, repo):
        self.repo = repo

    async def start_run(self, document_version_id, triggered_by):
        run = WorkflowRun(
            document_version_id=document_version_id,
            status=WorkflowRunStatus.PENDING,
            triggered_by=triggered_by,
        )
        return await self.repo.create(run)

    async def mark_failed(self, run):
        run.status = WorkflowRunStatus.FAILED
        await self.repo.session.commit()

    async def mark_completed(self, run):
        run.status = WorkflowRunStatus.COMPLETED
        await self.repo.session.commit()

class DeleteForbidden(Exception):
    pass

def delete(self, *_):
    raise DeleteForbidden("Deletion is forbidden for execution records")