import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.repositories.document import DocumentRepository
from app.services.document_service import DocumentService
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.storage.local_fs import LocalFileStorage
from app.workflows.state_init import initialize_workflow_state
from app.repositories.workflow_run import WorkflowRunRepository

router = APIRouter(prefix="/documents", tags=["documents"])


# ---------- READ ----------
@router.get("/{document_id}")
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = DocumentRepository(db)
    service = DocumentService(repo)
    return await service.get_document(document_id)


# ---------- INGEST ----------
@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported",
        )

    # 1. Read bytes
    data = await file.read()

    # 2. Store file
    storage = LocalFileStorage()
    content_uri, content_hash = storage.store_bytes(data)

    # 3. Create document identity
    doc_repo = DocumentRepository(db)
    doc_service = DocumentService(doc_repo)
    document = await doc_service.create_document(file.filename)

    # 4. Create version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri=content_uri,
        content_hash=content_hash,
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)

    # 5. Create workflow run
    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.PENDING,
        triggered_by="system",
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # 6. Initialize deterministic state
    state = initialize_workflow_state(
        document_id=str(document.id),
        document_version_id=str(version.id),
        workflow_run_id=str(run.id),
        content_uri=content_uri,
        content_hash=content_hash,
    )

    # 7. Trigger workflow properly
    run_repo = WorkflowRunRepository(db)
    service = DocumentService(doc_repo, run_repo)
    await service.run_workflow(state)

    return {
        "document_id": document.id,
        "document_version_id": version.id,
        "workflow_run_id": run.id,
    }
