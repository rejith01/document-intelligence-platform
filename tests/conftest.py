import asyncio
import os
from typing import AsyncGenerator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# 🔴 NEVER use settings.database_url for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


# ---------------- EVENT LOOP ----------------

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ---------------- APPLY MIGRATIONS ----------------

@pytest.fixture(scope="session", autouse=True)
def apply_migrations():
    # fresh DB every run
    if os.path.exists("test.db"):
        os.remove("test.db")

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)

    command.upgrade(alembic_cfg, "head")


# ---------------- ENGINE ----------------

@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
    )
    yield engine
    await engine.dispose()


# ---------------- SESSION ----------------

@pytest.fixture
async def session(engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session
        await session.rollback()


# =========================================================
# REPOSITORY & SERVICE FIXTURES (ASYNC — REQUIRED)
# =========================================================

@pytest.fixture
async def step_repo(session):
    from app.repositories.audit_log import AuditLogRepository
    from app.repositories.workflow_step import WorkflowStepRepository

    audit_repo = AuditLogRepository(session)
    return WorkflowStepRepository(session, audit_repo)


@pytest.fixture
async def run_service(session):
    from app.repositories.workflow_run import WorkflowRunRepository
    from app.services.workflow_run_service import WorkflowRunService

    repo = WorkflowRunRepository(session)
    return WorkflowRunService(repo)


# =========================================================
# DOMAIN OBJECT FIXTURE
# =========================================================

@pytest.fixture
async def step(session):
    from app.models.document import Document
    from app.models.document_version import DocumentVersion
    from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
    from app.models.workflow_step import WorkflowStep, WorkflowStepStatus

    # 1️⃣ Document
    document = Document(name="Step Test Doc")
    session.add(document)
    await session.commit()
    await session.refresh(document)

    # 2️⃣ Version
    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://doc",
        content_hash="hash",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    # 3️⃣ Run
    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.RUNNING,
        triggered_by="system",
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)

    # 4️⃣ Step
    step = WorkflowStep(
        workflow_run_id=run.id,
        step_name="OCR",
        step_order=1,
        status=WorkflowStepStatus.PENDING,
    )
    session.add(step)
    await session.commit()
    await session.refresh(step)

    return step
