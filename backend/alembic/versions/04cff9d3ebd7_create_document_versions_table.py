"""create document_versions table

Revision ID: 04cff9d3ebd7
Revises: ecd7e3c392d5
Create Date: 2026-03-06 15:42:19.197051

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '04cff9d3ebd7'
down_revision: Union[str, Sequence[str], None] = 'ecd7e3c392d5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'document_versions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('content_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('version_name', sa.String(length=100), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('saved_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('is_auto_save', sa.Boolean(), default=False),
        sa.ForeignKeyConstraint(['content_id'], ['generated_content.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_document_versions_content_id'), 'document_versions', ['content_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_document_versions_content_id'), table_name='document_versions')
    op.drop_table('document_versions')
