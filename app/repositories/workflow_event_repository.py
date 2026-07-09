from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.workflow_run import WorkflowRun
from app.models.document_version import DocumentVersion
from app.repositories.audit_log import AuditLogRepository


class WorkflowEventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def _build_workflow_metadata(
        self,
        run_id: str,
        event: str,
        metadata: dict | None = None,
    ) -> dict:
        metadata = dict(metadata or {})

        stmt = (
            select(WorkflowRun, DocumentVersion)
            .join(
                DocumentVersion,
                WorkflowRun.document_version_id == DocumentVersion.id,
            )
            .where(WorkflowRun.id == run_id)
            .limit(1)
        )
        result = await self.session.execute(stmt)
        row = result.first()

        if row is None:
            return metadata

        workflow_run, document_version = row

        base_metadata = {
            "workflow_run_id": str(workflow_run.id),
            "document_version_id": str(workflow_run.document_version_id),
            "document_id": str(document_version.document_id),
        }

        if event == "WORKFLOW_STARTED":
            base_metadata["status"] = "running"
        elif event == "WORKFLOW_COMPLETED":
            base_metadata["status"] = "completed"
        elif event == "WORKFLOW_FAILED":
            base_metadata["status"] = "failed"

        base_metadata.update(metadata)
        return base_metadata

    async def record_event(
        self,
        run_id: str,
        event: str,
        metadata: dict | None = None,
    ):
        enriched_metadata = await self._build_workflow_metadata(
            run_id=run_id,
            event=event,
            metadata=metadata,
        )

        log = AuditLog(
            actor="system",
            action=event,
            entity_type="workflow_run",
            entity_id=str(run_id),
            event_metadata=enriched_metadata,
        )

        await self.audit_repo.record(log)