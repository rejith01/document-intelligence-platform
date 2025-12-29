import uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, ForeignKey, String

from app.db.base import Base, TimestampMixin

class DocumentVersion(Base, TimestampMixin):
    __tablename__ = "document_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content_uri: Mapped[str] = mapped_column(
        String(length=512),
        nullable=False,
    )

    content_hash: Mapped[str] = mapped_column(
        String(length=64),
        nullable=False,
    )

    document = relationship(
        "Document",
        back_populates="versions",
    )
    
    workflow_runs = relationship(
    "WorkflowRun",
    back_populates="document_version",
    cascade="all, delete-orphan",
)