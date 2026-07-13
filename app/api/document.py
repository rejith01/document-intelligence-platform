import json
import uuid
from typing import Any
from app.models.user import User
from app.services.deterministic_answer_service import DeterministicAnswerService
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import get_current_user
from app.db.dependencies import get_db
from app.db.session import AsyncSessionLocal
from app.models.audit_log import AuditLog
from app.models.document_fact import DocumentFact
from app.models.document_version import DocumentVersion
from app.models.user import User
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.repositories.audit_log import AuditLogRepository
from app.repositories.document import DocumentRepository
from app.repositories.document_chunk import DocumentChunkRepository
from app.repositories.document_fact import DocumentFactRepository
from app.repositories.workflow_step import WorkflowStepRepository
from app.services.document_qa_service import DocumentQAService
from app.services.document_service import DocumentService
from app.services.retrieval_service import RetrievalService
from app.services.workflow_execution_service import WorkflowExecutionService
from app.storage.local_fs import LocalFileStorage
from app.workflows.state_init import initialize_workflow_state
from app.core.security import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])


class AskDocumentRequest(BaseModel):
    question: str


class DocumentCitationResponse(BaseModel):
    chunk_id: str | None = None
    chunk_index: int | None = None
    score: float | None = None
    evidence: str | None = None


class AskDocumentResponse(BaseModel):
    document_id: str
    question: str
    answer_text: str
    ambiguity_note: str | None = None
    citations: list[DocumentCitationResponse]
    retrieval: dict[str, Any]


def compute_fact_diff(old_facts: dict | None, new_facts: dict | None) -> dict:
    """
    Field-level diff between previous and new fact snapshots.

    Output shape:
    {
        "field_name": {
            "old": ...,
            "new": ...
        }
    }
    """
    old_facts = old_facts or {}
    new_facts = new_facts or {}

    all_keys = sorted(set(old_facts.keys()) | set(new_facts.keys()))
    diff: dict = {}

    for key in all_keys:
        old_value = old_facts.get(key)
        new_value = new_facts.get(key)

        if old_value != new_value:
            diff[key] = {
                "old": old_value,
                "new": new_value,
            }

    return diff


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

    enriched = []
    for doc in docs:
        status = "UNKNOWN"
        run_id = None
        version_id = None

        if doc.versions:
            latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]
            version_id = latest_v.id

            run_stmt = (
                select(WorkflowRun)
                .where(WorkflowRun.document_version_id == latest_v.id)
                .order_by(WorkflowRun.created_at.desc())
                .limit(1)
            )
            run_result = await db.execute(run_stmt)
            latest_run = run_result.scalar_one_or_none()

            if latest_run is not None:
                status = latest_run.status
                run_id = latest_run.id

        enriched.append(
            {
                "id": doc.id,
                "name": doc.name,
                "created_at": doc.created_at,
                "status": status,
                "workflow_run_id": run_id,
                "document_version_id": version_id,
            }
        )

    return enriched


@router.get("/{document_id}")
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    doc = await repo.get(document_id, current_user.id)

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    status = "UNKNOWN"
    run_id = None
    version_id = None

    if doc.versions:
        latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]
        version_id = latest_v.id

        run_stmt = (
            select(WorkflowRun)
            .where(WorkflowRun.document_version_id == latest_v.id)
            .order_by(WorkflowRun.created_at.desc())
            .limit(1)
        )
        run_result = await db.execute(run_stmt)
        latest_run = run_result.scalar_one_or_none()

        if latest_run is not None:
            status = latest_run.status
            run_id = latest_run.id

    return {
        "id": doc.id,
        "name": doc.name,
        "created_at": doc.created_at,
        "status": status,
        "workflow_run_id": run_id,
        "document_version_id": version_id,
    }


@router.get("/{document_id}/facts")
async def get_document_facts(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ):
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    stmt = (
        select(DocumentFact)
        .where(DocumentFact.document_id == str(document_id))
        .order_by(DocumentFact.created_at.desc(), DocumentFact.id.desc())
    )

    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/{document_id}/ask", response_model=AskDocumentResponse)
async def ask_document(
    document_id: str,
    payload: AskDocumentRequest,
    current_user: User = Depends(get_current_user),
):
    async with AsyncSessionLocal() as session:

        #
        # Verify ownership
        #
        doc_repo = DocumentRepository(session)

        document = await doc_repo.get(
            uuid.UUID(document_id),
            current_user.id,
        )

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Document not found",
            )

        #
        # Latest immutable fact snapshot
        #
        fact_repo = DocumentFactRepository(session)

        latest_fact = await fact_repo.get_latest_for_document(
            document_id
        )

        document_type = "unknown"
        document_facts = None
        fact_source = "none"

        if latest_fact:

            document_facts = latest_fact.facts or {}

            document_type = document_facts.get(
                "document_type",
                "unknown",
            )

            fact_source = (
                "manual"
                if latest_fact.edited_by
                else "workflow"
            )

        #
        # ------------------------------------------
        # Deterministic Answer Layer
        # ------------------------------------------
        #

        deterministic_service = DeterministicAnswerService()

        deterministic = deterministic_service.answer(
            question=payload.question,
            document_facts=document_facts,
            fact_source=fact_source,
        )
        print("=" * 80)
        print("DETERMINISTIC RESULT")
        print(deterministic)
        print("=" * 80)
        if deterministic is not None:

            return {
            "document_id": document_id,
            "question": payload.question,
            "answer_text": deterministic["formatted_value"],
            "ambiguity_note": f"Answered deterministically from {deterministic['source']}.",
            "citations": [],
            "retrieval": {
                "matched_by": deterministic["matched_by"],
                "confidence": deterministic["confidence"],
                "canonical_field": deterministic["canonical_field"],
                "fact_key": deterministic["fact_key"],
                "source": deterministic["source"],
            },
        }

        #
        # ------------------------------------------
        # Retrieval + LLM Layer
        # ------------------------------------------
        #

        chunk_repo = DocumentChunkRepository(session)

        retrieval_service = RetrievalService(
            chunk_repo=chunk_repo,
        )

        qa_service = DocumentQAService(
            retrieval_service=retrieval_service,
        )

        return await qa_service.answer_question(
            document_id=document_id,
            question=payload.question,
            document_type=document_type,
            document_facts=document_facts,
            fact_source=fact_source,
        )


@router.get("/{document_id}/workflow-steps")
async def get_document_workflow_steps(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if not doc.versions:
        return []

    latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]

    run_stmt = (
        select(WorkflowRun)
        .where(WorkflowRun.document_version_id == latest_v.id)
        .order_by(WorkflowRun.created_at.desc())
        .limit(1)
    )
    run_result = await db.execute(run_stmt)
    latest_run = run_result.scalar_one_or_none()

    if latest_run is None:
        return []

    audit_repo = AuditLogRepository(db)
    step_repo = WorkflowStepRepository(db, audit_repo)

    steps = await step_repo.list_for_run(latest_run.id)

    return [
        {
            "id": str(step.id),
            "workflow_run_id": str(step.workflow_run_id),
            "step_order": step.step_order,
            "step_name": step.step_name,
            "status": step.status.value if hasattr(step.status, "value") else str(step.status),
            "error_message": step.error_message,
            "created_at": step.created_at,
            "updated_at": step.updated_at,
        }
        for step in steps
    ]


@router.get("/{document_id}/audit-logs")
async def get_document_audit_logs(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    latest_run_id = None

    if doc.versions:
        latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]

        run_stmt = (
            select(WorkflowRun)
            .where(WorkflowRun.document_version_id == latest_v.id)
            .order_by(WorkflowRun.created_at.desc())
            .limit(1)
        )
        run_result = await db.execute(run_stmt)
        latest_run = run_result.scalar_one_or_none()

        if latest_run is not None:
            latest_run_id = str(latest_run.id)

    audit_repo = AuditLogRepository(db)
    logs = await audit_repo.list_for_document(
        document_id=str(document_id),
        workflow_run_id=latest_run_id,
        limit=300,
    )

    result = []
    for log in logs:
        metadata = log.event_metadata
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except Exception:
                metadata = {"raw": metadata}

        result.append(
            {
                "id": log.id,
                "actor": log.actor,
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "event_metadata": metadata,
                "prev_hash": log.prev_hash,
                "payload_hash": log.payload_hash,
                "chain_hash": log.chain_hash,
                "created_at": log.created_at,
            }
        )

    return result


@router.post("/{document_id}/facts")
async def update_document_facts(
    document_id: uuid.UUID,
    facts_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1) Verify ownership
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.get(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 2) Latest version must exist
    if not doc.versions:
        raise HTTPException(status_code=400, detail="Document has no versions")

    latest_v = sorted(doc.versions, key=lambda v: v.version_number, reverse=True)[0]

    fact_repo = DocumentFactRepository(db)
    audit_repo = AuditLogRepository(db)

    # 3) Load previous latest snapshot for diffing
    previous_fact = await fact_repo.get_latest_for_document(str(document_id))
    previous_facts = previous_fact.facts if previous_fact else {}

    # 4) Compute field-level diff
    diff = compute_fact_diff(previous_facts, facts_data)

    # Optional: if nothing changed, reject save
    if not diff:
        raise HTTPException(
            status_code=400,
            detail="No changes detected. Manual snapshot not created.",
        )

    # 5) Create immutable manual snapshot
    latest_run_id = None

    run_stmt = (
        select(WorkflowRun)
        .where(WorkflowRun.document_version_id == latest_v.id)
        .order_by(WorkflowRun.created_at.desc())
        .limit(1)
    )
    run_result = await db.execute(run_stmt)
    latest_run = run_result.scalar_one_or_none()

    if latest_run is not None:
        latest_run_id = str(latest_run.id)

    new_fact = DocumentFact(
        document_id=str(document_id),
        document_version_id=str(latest_v.id),
        workflow_run_id=latest_run_id,
        edited_by=current_user.username,
        facts=facts_data,
    )

    await fact_repo.create(new_fact)

    await audit_repo.record(
        AuditLog(
            actor=current_user.username,
            action="MANUAL_FACT_SNAPSHOT_CREATED",
            entity_type="document_fact",
            entity_id=str(new_fact.id),
            event_metadata={
                "document_id": str(document_id),
                "document_version_id": str(latest_v.id),
                "previous_fact_id": str(previous_fact.id) if previous_fact else None,
                "edited_by": current_user.username,
                "changed_field_count": len(diff),
            },
        )
    )

    # 6) Record field-level diff audit log
    await audit_repo.record(
        AuditLog(
            actor=current_user.username,
            action="MANUAL_FACT_DIFF_RECORDED",
            entity_type="document",
            entity_id=str(document_id),
            event_metadata={
                "previous_fact_id": str(previous_fact.id) if previous_fact else None,
                "new_fact_id": str(new_fact.id),
                "edited_by": current_user.username,
                "diff": diff,
            },
        )
    )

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
        filename=doc.name,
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
        filename=f"v{version_number}_{doc.name}",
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
    await db.commit()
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

    # 6️⃣ Audit document upload
    audit_repo = AuditLogRepository(db)
    await audit_repo.record(
        AuditLog(
            actor=current_user.username,
            action="DOCUMENT_UPLOADED",
            entity_type="document",
            entity_id=str(document.id),
            event_metadata={
                "document_name": document.name,
                "document_version_id": str(version.id),
                "workflow_run_id": str(run.id),
                "content_hash": content_hash,
                "uploaded_by": current_user.username,
            },
        )
    )
    await db.commit()

    # 7️⃣ Initialize deterministic workflow state
    state = initialize_workflow_state(
        document_id=str(document.id),
        document_version_id=str(version.id),
        workflow_run_id=str(run.id),
        content_uri=content_uri,
        content_hash=content_hash,
    )

    # 8️⃣ Trigger workflow in background
    execution_service = WorkflowExecutionService()

    background_tasks.add_task(
        execution_service.execute,
        state,
    )

    # 9️⃣ Return immediately
    return {
        "document_id": document.id,
        "document_version_id": version.id,
        "workflow_run_id": run.id,
    }