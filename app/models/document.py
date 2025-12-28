import uuid
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String
from app.db.base import Base, TimestampMixin
from sqlalchemy.orm import relationship

class Document(Base, TimestampMixin):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(length=255),
        nullable=False,
    )

    versions = relationship(
    "DocumentVersion",
    back_populates="document",
    cascade="all, delete-orphan",
)
