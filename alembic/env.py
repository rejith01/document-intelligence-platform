from logging.config import fileConfig
import asyncio

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.base import Base

# 🔑 import all models so metadata is registered
from app.models import (  # noqa
    document,
    document_version,
    workflow_run,
    workflow_step,
    audit_log,
    user,
)

# Alembic Config object
config = context.config

# Logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata for autogenerate
target_metadata = Base.metadata


# ✅ CRITICAL — get URL from Alembic runtime config
def get_url() -> str:
    url = config.get_main_option("sqlalchemy.url")

    if not url:
        raise RuntimeError("Database URL is not set in Alembic config")

    return url


# ---------------- OFFLINE ----------------

def run_migrations_offline() -> None:
    url = get_url()

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


# ---------------- ONLINE ----------------

def run_migrations_online() -> None:
    async def do_run_migrations():
        connectable = create_async_engine(
            get_url(),   # ✅ USE RUNTIME URL
            poolclass=pool.NullPool,
        )

        async with connectable.connect() as connection:
            await connection.run_sync(
                lambda conn: context.configure(
                    connection=conn,
                    target_metadata=target_metadata,
                    compare_type=True,
                )
            )

            await connection.run_sync(lambda conn: context.run_migrations())

        await connectable.dispose()

    asyncio.run(do_run_migrations())


# ---------------- ENTRYPOINT ----------------

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
