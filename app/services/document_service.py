import uuid

from app.models.document import Document
from app.repositories.document import DocumentRepository
from app.repositories.workflow_run import WorkflowRunRepository
from app.workflows.graph import build_workflow_graph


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

    async def create_document(self, name: str) -> Document:
        if self.document_repo is None:
            raise RuntimeError(
                "DocumentRepository not configured for DocumentService"
            )

        document = Document(name=name)
        return await self.document_repo.create(document)

    async def get_document(self, document_id: uuid.UUID) -> Document | None:
        if self.document_repo is None:
            raise RuntimeError(
                "DocumentRepository not configured for DocumentService"
            )

        return await self.document_repo.get(document_id)

    # -------------------------
    # Workflow execution (Day 8)
    # -------------------------

    async def run_workflow(self, state: dict) -> None:
        """
        Execute the default LangGraph workflow and enforce WorkflowRun truth semantics.
        """
        if self.workflow_run_repo is None:
            raise RuntimeError(
                "WorkflowRunRepository not configured for DocumentService"
            )

        run_id = state["workflow_run_id"]

        # 1️⃣ Mark run as RUNNING (authoritative)
        await self.workflow_run_repo.mark_running(run_id)

        try:
            # 2️⃣ Execute LangGraph (orchestration only)
            await build_workflow_graph.ainvoke(state)  # type: ignore[attr-defined]

            # 3️⃣ Graph completed successfully → mark COMPLETED
            await self.workflow_run_repo.mark_completed(run_id)

        except Exception as exc:
            # 4️⃣ Any failure → mark FAILED (terminal)
            await self.workflow_run_repo.mark_failed(
                run_id=run_id,
                reason=str(exc),
            )
            # 5️⃣ Preserve failure visibility
            raise

    # -------------------------
    # Workflow execution (test injection)
    # -------------------------

    async def run_workflow_with_graph(self, state: dict, graph) -> None:
        """
        Execute a provided workflow graph (used for integration tests).
        """
        if self.workflow_run_repo is None:
            raise RuntimeError(
                "WorkflowRunRepository not configured for DocumentService"
            )

        run_id = state["workflow_run_id"]

        # 1️⃣ Mark run as RUNNING
        await self.workflow_run_repo.mark_running(run_id)

        try:
            # 2️⃣ Execute injected graph
            await graph.ainvoke(state)  # type: ignore[attr-defined]

            # 3️⃣ Mark COMPLETED if successful
            await self.workflow_run_repo.mark_completed(run_id)

        except Exception as exc:
            # 4️⃣ Mark FAILED on any error
            await self.workflow_run_repo.mark_failed(
                run_id=run_id,
                reason=str(exc),
            )
            raise
