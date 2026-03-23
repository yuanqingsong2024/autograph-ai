"""add tags to collected_data

Revision ID: 1e84de0f7943
Revises: 04cff9d3ebd7
Create Date: 2026-03-10 17:32:29.661177

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1e84de0f7943'
down_revision: Union[str, Sequence[str], None] = '04cff9d3ebd7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('collected_data', sa.Column('tags', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('collected_data', 'tags')
