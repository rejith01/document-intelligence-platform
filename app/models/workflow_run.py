import uuid
from enum import Enum

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, String, Text, DateTime
from sqlalchemy import Enum as SAEnum

from app.db.base import Base, TimestampMixin


class WorkflowRunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    FAILED = "failed"
    COMPLETED = "completed"


class WorkflowRun(Base, TimestampMixin):
    __tablename__ = "workflow_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    document_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"),
        nullable=False,
    )

    status: Mapped[WorkflowRunStatus] = mapped_column(
        SAEnum(WorkflowRunStatus),
        nullable=False,
        default=WorkflowRunStatus.PENDING,
    )

    triggered_by: Mapped[str] = mapped_column(
        String(length=64),
        nullable=False,
    )

    # failure reason
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------- NEW OBSERVABILITY FIELDS ----------

    started_at: Mapped[DateTime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_at: Mapped[DateTime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # ------------------------------------------------

    document_version = relationship(
        "DocumentVersion",
        back_populates="workflow_runs",
    )

    steps = relationship(
        "WorkflowStep",
        back_populates="workflow_run",
        cascade="all, delete-orphan",
    )