import uuid

from app.models.document import Document
from app.repositories.document import DocumentRepository
from app.repositories.workflow_run import WorkflowRunRepository
from app.workflows.graph import build_workflow_graph


class DocumentService:
    def __init__(
        self,
        document_repo: DocumentRepository,
        workflow_run_repo: WorkflowRunRepository | None = None,
    ):
        self.document_repo = document_repo
        self.workflow_run_repo = workflow_run_repo

    # -------------------------
    # Existing functionality
    # -------------------------

    async def create_document(self, name: str) -> Document:
        document = Document(name=name)
        return await self.document_repo.create(document)

    async def get_document(self, document_id: uuid.UUID) -> Document | None:
        return await self.document_repo.get(document_id)

    # -------------------------
    # Day 8: Workflow execution
    # -------------------------

    async def run_workflow(self, state: dict) -> None:
        """
        Execute LangGraph workflow and enforce WorkflowRun truth semantics.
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
