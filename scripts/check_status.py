import asyncio
import uuid
import sys
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.repositories.workflow_run import WorkflowRunRepository

engine = create_async_engine("sqlite+aiosqlite:///./dev.db")
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def check():
    async with SessionLocal() as session:
        repo = WorkflowRunRepository(session)
        run_uuid = uuid.UUID("76f9a5cd-e4d9-4f2d-81fc-f9c9bb2e0124")
        run = await repo._get_run(run_uuid)
        print(f"Status for {run_uuid}: {run.status.name}")

asyncio.run(check())
