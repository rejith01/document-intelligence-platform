import json
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository
from uuid import UUID

from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.models.audit_log import AuditLog

from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.audit_log import AuditLogRepository


class WorkflowRunService:
    def __init__(self, repo):
        self.repo = repo

    async def start_run(self, version_id: UUID, actor: str):
        run = WorkflowRun(
            document_version_id=version_id,
            status=WorkflowRunStatus.PENDING,
            triggered_by=actor,
        )

        return await self.repo.create(run)


    async def mark_failed(self, run):
        run.status = WorkflowRunStatus.FAILED
        await self.repo.session.commit()

    async def mark_completed(self, run):
        run.status = WorkflowRunStatus.COMPLETED
        await self.repo.session.commit()

    # ✅ NEW: persist answer provenance into audit log
    async def record_answer_provenance(self, result_state: dict):
        """
        Extracts provenance from workflow result and records it in audit log.
        """
        answer = result_state.get("answer_result")
        if not answer:
            return

        provenance = answer.get("provenance")
        if not provenance:
            return

        # build audit log row
        log = AuditLog(
            actor="system",
            action="ANSWER_GENERATED",
            entity_type="DocumentVersion",
            entity_id=provenance["used_chunks"][0]["chunk"]["document_version_id"],
            event_metadata=json.dumps(provenance),
        )

        audit_repo = AuditLogRepository(self.repo.session)
        await audit_repo.record(log)


class DeleteForbidden(Exception):
    pass


def delete(self, *_):
    raise DeleteForbidden("Deletion is forbidden for execution records")
