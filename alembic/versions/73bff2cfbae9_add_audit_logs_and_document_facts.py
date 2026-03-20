"""add audit_logs and document_facts

Revision ID: 73bff2cfbae9
Revises: 3041f6f11103
Create Date: 2026-02-18 11:28:14.456601
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '73bff2cfbae9'
down_revision: Union[str, Sequence[str], None] = '3041f6f11103'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('actor', sa.String(length=128), nullable=False),
        sa.Column('action', sa.String(length=128), nullable=False),
        sa.Column('entity_type', sa.String(length=128), nullable=False),
        sa.Column('entity_id', sa.String(length=64), nullable=False),
        sa.Column('event_metadata', sa.String(length=1024), nullable=True),
        sa.Column('prev_hash', sa.String(length=64), nullable=True),
        sa.Column('payload_hash', sa.String(length=64), nullable=False),
        sa.Column('chain_hash', sa.String(length=64), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        op.f('ix_audit_logs_chain_hash'),
        'audit_logs',
        ['chain_hash'],
        unique=True,
    )

    op.create_table(
        'document_facts',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('document_id', sa.String(length=36), nullable=False),
        sa.Column('document_version_id', sa.String(length=36), nullable=False),
        sa.Column('workflow_run_id', sa.String(length=36), nullable=False),
        sa.Column('facts', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:

    op.drop_table('document_facts')
    op.drop_index(op.f('ix_audit_logs_chain_hash'), table_name='audit_logs')
    op.drop_table('audit_logs')
