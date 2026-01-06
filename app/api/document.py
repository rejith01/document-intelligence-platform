import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.repositories.document import DocumentRepository
from app.services.document_service import DocumentService
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.workflows.graph import build_workflow_graph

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

    # 1. Create document identity
    doc_repo = DocumentRepository(db)
    doc_service = DocumentService(doc_repo)
    document = await doc_service.create_document(file.filename)

    # 2. Create version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri=f"local://{file.filename}",
        content_hash="stub-hash",
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)

    # 3. Create workflow run
    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.PENDING,
        triggered_by="system",
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # 4. Trigger workflow (mock)
    graph = build_workflow_graph()
    graph.invoke({
        "document_id": str(document.id),
        "document_version_id": str(version.id),
        "workflow_run_id": str(run.id),
        "status": "STARTED",
        "errors": [],
    })

    return {
        "document_id": document.id,
        "document_version_id": version.id,
        "workflow_run_id": run.id,
    }
