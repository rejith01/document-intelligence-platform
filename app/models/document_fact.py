from uuid import uuid4
from datetime import datetime, UTC
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, JSON, event
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Session
from app.db.base import Base, TimestampMixin


class DocumentFact(Base, TimestampMixin):
    __tablename__ = "document_facts"

    id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    document_id: Mapped[str] = mapped_column(String, nullable=False)
    document_version_id: Mapped[str] = mapped_column(String, nullable=False)
    workflow_run_id: Mapped[str] = mapped_column(String, nullable=False)

    edited_by: Mapped[str | None] = mapped_column(String, nullable=True)

    facts: Mapped[dict] = mapped_column(MutableDict.as_mutable(JSON), nullable=False)

    # Force timestamps at Python layer too
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


@event.listens_for(Session, "before_flush")
def prevent_document_fact_mutation(session, flush_context, instances):
    for obj in session.dirty:
        if isinstance(obj, DocumentFact):
            raise RuntimeError("DocumentFact is append-only and cannot be updated")

    for obj in session.deleted:
        if isinstance(obj, DocumentFact):
            raise RuntimeError("DocumentFact is append-only and cannot be deleted")