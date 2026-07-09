from uuid import uuid4
from datetime import datetime, UTC

from sqlalchemy import String, Integer, JSON, event, Text
from sqlalchemy.orm import Mapped, mapped_column, Session
from app.db.base import Base, TimestampMixin


class DocumentChunk(Base, TimestampMixin):
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    document_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    document_version_id: Mapped[str] = mapped_column(String, nullable=False, index=True)

    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)

    start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    end_offset: Mapped[int] = mapped_column(Integer, nullable=False)

    # v1 design choice:
    # store embedding directly in same table for simplicity
    embedding: Mapped[list | None] = mapped_column(JSON, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String, nullable=True)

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
def prevent_document_chunk_mutation(session, flush_context, instances):
    """
    Keep document chunks append-only for this project.
    If a document version is re-indexed, we should delete/recreate the chunk set
    at the repository/service level rather than mutate rows in place.
    """
    for obj in session.dirty:
        if isinstance(obj, DocumentChunk):
            raise RuntimeError("DocumentChunk is append-only and cannot be updated")

    for obj in session.deleted:
        if isinstance(obj, DocumentChunk):
            raise RuntimeError("DocumentChunk is append-only and cannot be deleted")