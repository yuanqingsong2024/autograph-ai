"""merge heads align_schema + agent audit

Revision ID: merge_unify_develop_v1
Revises: align_schema_with_models_v1, 2026_10_15_extend_agent_audit
Create Date: 2026-10-16 23:02:59.092961

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'merge_unify_develop_v1'
down_revision: Union[str, Sequence[str], None] = ('align_schema_with_models_v1', '2026_10_15_extend_agent_audit')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
