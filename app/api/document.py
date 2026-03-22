import uuid
import asyncio

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.api_key import require_api_key
from app.db.dependencies import get_db

from app.repositories.document import DocumentRepository
from app.services.document_service import DocumentService

from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus

from app.storage.local_fs import LocalFileStorage

from app.workflows.state_init import initialize_workflow_state
from app.workflows.state import WorkflowState

from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.audit_log import AuditLogRepository

from app.services.workflow_execution_service import WorkflowExecutionService


router = APIRouter(prefix="/documents", tags=["documents"])


# ---------- BACKGROUND EXECUTION ----------
def run_workflow_background(
    service: WorkflowExecutionService,
    state: WorkflowState,
):
    """
    FastAPI BackgroundTasks runs inside a threadpool.
    Threads do not have an event loop.

    asyncio.run() safely creates one for this background task.
    """
    asyncio.run(service.execute(state))


# ---------- READ DOCUMENT ----------
@router.get("/{document_id}")
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_api_key),
):
    repo = DocumentRepository(db)
    service = DocumentService(repo)

    return await service.get_document(document_id)


# ---------- UPLOAD DOCUMENT ----------
@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_api_key),
):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported",
        )

    # 1️⃣ Read file bytes
    data = await file.read()

    # 2️⃣ Store file
    storage = LocalFileStorage()
    content_uri, content_hash = storage.store_bytes(data)

    # 3️⃣ Create document identity
    doc_repo = DocumentRepository(db)
    doc_service = DocumentService(doc_repo)

    document = await doc_service.create_document(file.filename)

    # 4️⃣ Create document version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri=content_uri,
        content_hash=content_hash,
    )

    db.add(version)
    await db.commit()
    await db.refresh(version)

    # 5️⃣ Create workflow run
    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.PENDING,
        triggered_by="system",
    )

    db.add(run)
    await db.commit()
    await db.refresh(run)

    # 6️⃣ Initialize deterministic workflow state
    state = initialize_workflow_state(
        document_id=str(document.id),
        document_version_id=str(version.id),
        workflow_run_id=str(run.id),
        content_uri=content_uri,
        content_hash=content_hash,
    )

    # 7️⃣ Prepare workflow execution service
    run_repo = WorkflowRunRepository(db)
    audit_repo = AuditLogRepository(db)

    execution_service = WorkflowExecutionService(
        run_repo,
        audit_repo,
    )

    # 8️⃣ Run workflow in background
    background_tasks.add_task(
        run_workflow_background,
        execution_service,
        state,
    )

    # 9️⃣ Return immediately
    return {
        "document_id": document.id,
        "document_version_id": version.id,
        "workflow_run_id": run.id,
    }