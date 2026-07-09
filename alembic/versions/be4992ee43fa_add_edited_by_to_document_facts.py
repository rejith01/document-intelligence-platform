"""add edited_by to document_facts

Revision ID: be4992ee43fa
Revises: <NEW_REVISION_ID>
Create Date: 2026-07-04 17:16:33.867698
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "be4992ee43fa"
down_revision: Union[str, Sequence[str], None] = "<NEW_REVISION_ID>"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "document_facts",
        sa.Column("edited_by", sa.String(), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("document_facts", "edited_by")