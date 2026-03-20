import asyncio
from app.db.engine import engine


async def init_db() -> None:
    """
    DB bootstrap for connectivity checks only.

    ⚠️ IMPORTANT:
    Schema is managed by Alembic.
    This function MUST NOT create tables.
    """
    async with engine.begin():
        pass


if __name__ == "__main__":
    asyncio.run(init_db())
