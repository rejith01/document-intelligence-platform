import uuid
from enum import Enum

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy import Enum as SAEnum

from app.db.base import Base, TimestampMixin


class WorkflowStepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    FAILED = "failed"
    COMPLETED = "completed"


class WorkflowStep(Base, TimestampMixin):
    __tablename__ = "workflow_steps"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    workflow_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workflow_runs.id", ondelete="CASCADE"),
        nullable=False,
    )

    step_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    step_name: Mapped[str] = mapped_column(
        String(length=128),
        nullable=False,
    )

    status: Mapped[WorkflowStepStatus] = mapped_column(
        SAEnum(WorkflowStepStatus),
        nullable=False,
        default=WorkflowStepStatus.PENDING,
    )

    input_ref: Mapped[str | None] = mapped_column(
        String(length=512),
        nullable=True,
    )

    output_ref: Mapped[str | None] = mapped_column(
        String(length=512),
        nullable=True,
    )

    workflow_run = relationship(
        "WorkflowRun",
        back_populates="steps",
    )

    error_message: Mapped[str | None] = mapped_column(
    String(length=512),
    nullable=True,
    )
