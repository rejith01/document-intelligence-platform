import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.models.user import User
from app.db.dependencies import get_db
from app.repositories.document import DocumentRepository
from app.services.document_service import DocumentService
from app.models.document_version import DocumentVersion
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.storage.local_fs import LocalFileStorage
from app.workflows.state_init import initialize_workflow_state
from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.audit_log import AuditLogRepository
from app.repositories.document_fact import DocumentFactRepository
from app.services.workflow_execution_service import WorkflowExecutionService
from app.models.document import Document
from app.models.document_fact import DocumentFact
from sqlalchemy import select
from fastapi.responses import FileResponse


router = APIRouter(prefix="/documents", tags=["documents"])


# ---------- READ ----------
@router.get("/")
async def list_documents(
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    docs = await repo.list(current_user.id, limit, offset)
    
    # Return documents with their latest status
    enriched = []
    for doc in docs:
        status = "UNKNOWN"
        run_id = None
        version_id = None
        
        if doc.versions:
            # Get latest version
            latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]
            version_id = latest_v.id
            if latest_v.workflow_runs:
                # Get latest run
                latest_run = sorted(latest_v.workflow_runs, key=lambda r: r.created_at, reverse=True)[0]
                status = latest_run.status
                run_id = latest_run.id
                
        enriched.append({
            "id": doc.id,
            "name": doc.name,
            "created_at": doc.created_at,
            "status": status,
            "workflow_run_id": run_id,
            "document_version_id": version_id
        })
    return enriched


@router.get("/{document_id}")
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    return await repo.get(document_id, current_user.id)


@router.get("/{document_id}/facts")
async def get_document_facts(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify ownership before returning facts
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    repo = DocumentFactRepository(db)
    # Get all facts for this document, ordered by newest first
    stmt = (
        select(DocumentFact)
        .where(DocumentFact.document_id == str(document_id))
        .order_by(DocumentFact.id.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/{document_id}/facts")
async def update_document_facts(
    document_id: uuid.UUID,
    facts_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Verify ownership
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 2. Get latest version
    if not doc.versions:
        raise HTTPException(status_code=400, detail="Document has no versions")
    
    latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]
    
    # 3. Create NEW fact entry (Immutability preserved)
    new_fact = DocumentFact(
        document_id=str(document_id),
        document_version_id=str(latest_v.id),
        workflow_run_id="manual_tweak", # Mark as manual correction
        facts=facts_data
    )
    
    db.add(new_fact)
    await db.commit()
    await db.refresh(new_fact)
    
    return new_fact


@router.get("/{document_id}/download")
async def download_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    doc = await repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    if not doc.versions:
        raise HTTPException(status_code=404, detail="No versions found for document")
        
    latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]
    
    storage = LocalFileStorage()
    path = storage.resolve_uri(latest_v.content_uri)
    
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found in storage")
        
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=doc.name
    )


@router.get("/{document_id}/versions/{version_number}/download")
async def download_document_version(
    document_id: uuid.UUID,
    version_number: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    doc = await repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    version = next((v for v in doc.versions if v.version_number == version_number), None)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
        
    storage = LocalFileStorage()
    path = storage.resolve_uri(version.content_uri)
    
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"v{version_number}_{doc.name}"
    )


# ---------- INGEST ----------
@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    document.owner_id = current_user.id
    await db.commit() # Save ownership
    await db.refresh(document)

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

    # 7️⃣ Trigger workflow in background
    execution_service = WorkflowExecutionService()

    background_tasks.add_task(
        execution_service.execute,
        state,
    )

    # 8️⃣ Return immediately
    return {
        "document_id": document.id,
        "document_version_id": version.id,
        "workflow_run_id": run.id,
    }