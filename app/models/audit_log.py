import uuid
from enum import Enum

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String
from sqlalchemy import Enum as SAEnum

from app.db.base import Base, TimestampMixin


class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    WORKFLOW_START = "workflow_start"
    WORKFLOW_STEP = "workflow_step"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_FAILED = "workflow_failed"


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    actor_id: Mapped[str] = mapped_column(
        String(length=64),
        nullable=False,
    )

    actor_role: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
    )

    action: Mapped[AuditAction] = mapped_column(
        SAEnum(AuditAction),
        nullable=False,
    )

    entity_type: Mapped[str] = mapped_column(
        String(length=64),
        nullable=False,
    )

    entity_id: Mapped[str] = mapped_column(
        String(length=64),
        nullable=False,
    )

    message: Mapped[str | None] = mapped_column(
        String(length=512),
        nullable=True,
    )
