import uuid
from typing import cast, Any

from app.models.document import Document
from app.repositories.document import DocumentRepository
from app.repositories.workflow_run import WorkflowRunRepository
from app.workflows.graph import build_workflow_graph
from app.workflows.types import WorkflowState


class DocumentService:
    def __init__(
        self,
        document_repo: DocumentRepository | None = None,
        workflow_run_repo: WorkflowRunRepository | None = None,
    ):
        self.document_repo = document_repo
        self.workflow_run_repo = workflow_run_repo

    # -------------------------
    # Document functionality
    # -------------------------

    async def create_document(
        self,
        name: str,
        owner_id: uuid.UUID,
    ) -> Document:
        if self.document_repo is None:
            raise RuntimeError(
                "DocumentRepository not configured for DocumentService"
            )

        document = Document(
        name=name,
        owner_id=owner_id,
    )
        return await self.document_repo.create(document)

    async def get_document(
        self,
        document_id: uuid.UUID,
        owner_id: uuid.UUID,
    ) -> Document | None:
        if self.document_repo is None:
            raise RuntimeError(
                "DocumentRepository not configured for DocumentService"
            )

        return await self.document_repo.get(
        document_id,
        owner_id,
    )

    # -------------------------
    # Workflow execution
    # -------------------------

    async def run_workflow(self, state: WorkflowState) -> None:
        if self.workflow_run_repo is None:
            raise RuntimeError(
                "WorkflowRunRepository not configured for DocumentService"
            )

        raw_run_id = state["workflow_run_id"]
        run_id = raw_run_id if isinstance(raw_run_id, uuid.UUID) else uuid.UUID(raw_run_id)

        # 1️⃣ Mark RUNNING
        await self.workflow_run_repo.mark_running(run_id)

        graph = build_workflow_graph()

        try:
            graph_any = cast(Any, graph)
            await graph_any.ainvoke(cast(dict, state))

            # 3️⃣ Mark COMPLETED
            await self.workflow_run_repo.mark_completed(run_id)

        except Exception as exc:
            # 4️⃣ Mark FAILED
            await self.workflow_run_repo.mark_failed(
                run_id=run_id,
                reason=str(exc),
            )
            raise

    # -------------------------
    # Workflow execution (test injection)
    # -------------------------

    async def run_workflow_with_graph(self, state: WorkflowState, graph) -> None:
        if self.workflow_run_repo is None:
            raise RuntimeError(
                "WorkflowRunRepository not configured for DocumentService"
            )

        raw_run_id = state["workflow_run_id"]
        run_id = raw_run_id if isinstance(raw_run_id, uuid.UUID) else uuid.UUID(raw_run_id)

        # 1️⃣ Mark RUNNING
        await self.workflow_run_repo.mark_running(run_id)

        try:
            graph_any = cast(Any, graph)
            await graph_any.ainvoke(cast(dict, state))

            # 3️⃣ Mark COMPLETED
            await self.workflow_run_repo.mark_completed(run_id)

        except Exception as exc:
            # 4️⃣ Mark FAILED
            await self.workflow_run_repo.mark_failed(
                run_id=run_id,
                reason=str(exc),
            )
            raise
