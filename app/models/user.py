import uuid

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String
from sqlalchemy import Enum as SAEnum

from app.db.base import Base, TimestampMixin
from app.models.role import Role


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    email: Mapped[str] = mapped_column(
        String(length=255),
        unique=True,
        nullable=False,
    )

    role: Mapped[Role] = mapped_column(
        SAEnum(Role),
        nullable=False,
    )
