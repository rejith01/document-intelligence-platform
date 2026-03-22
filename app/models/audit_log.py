import uuid

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, JSON

from app.db.base import Base, TimestampMixin


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    actor: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    action: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    entity_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    entity_id: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    # FIX: must be JSON
    event_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    prev_hash: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    payload_hash: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    chain_hash: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )