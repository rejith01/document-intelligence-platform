import asyncio
import pytest
from app.repositories.workflow_run import WorkflowRunRepository
from app.repositories.workflow_step import WorkflowStepRepository
from app.services.workflow_run_service import WorkflowRunService
from typing import AsyncGenerator
from app.repositories.audit_log import AuditLogRepository
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (  # noqa: F401
    document,
    document_version,
    workflow_run,
    workflow_step,
    audit_log,
    user,
)


from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.db.base import Base
from app.core.config import settings


# Use a separate test database
TEST_DATABASE_URL = settings.database_url


@pytest.fixture(scope="session")
def event_loop():
    """
    Create an event loop for the entire test session.
    Required for pytest-asyncio on Python 3.12+
    """
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
    )

    # Create schema once
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture
async def session(engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Provides a database session for a test.
    Rolls back everything after the test.
    """
    async_session = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session
        await session.rollback()
        
@pytest.fixture
def step_repo(session):
    audit_repo = AuditLogRepository(session)
    return WorkflowStepRepository(session, audit_repo)


@pytest.fixture
def run_service(session):
    repo = WorkflowRunRepository(session)
    return WorkflowRunService(repo)


# ADD THIS — do not replace existing code

import pytest
from app.models.workflow_step import WorkflowStep, WorkflowStepStatus
from app.models.workflow_run import WorkflowRun, WorkflowRunStatus
from app.models.document import Document
from app.models.document_version import DocumentVersion


@pytest.fixture
async def step(session):
    document = Document(name="Step Test Doc")
    session.add(document)
    await session.commit()
    await session.refresh(document)

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        content_uri="s3://doc",
        content_hash="hash",
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)

    run = WorkflowRun(
        document_version_id=version.id,
        status=WorkflowRunStatus.RUNNING,
        triggered_by="system",
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)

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
