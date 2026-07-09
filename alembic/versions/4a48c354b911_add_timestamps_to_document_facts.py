"""add timestamps to document_facts

Revision ID: <NEW_REVISION_ID>
Revises: a6bc05e2b169
Create Date: 2026-07-04
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "<NEW_REVISION_ID>"
down_revision = "a6bc05e2b169"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "document_facts",
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "document_facts",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("document_facts", "updated_at")
    op.drop_column("document_facts", "created_at")