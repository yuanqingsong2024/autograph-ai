"""notifications 补列 priority / extra_data / updated_at（QA R5 BUG-028）

纯增量、幂等；downgrade 为 no-op。

Revision ID: notifications_columns_v1
Revises: generated_contents_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "notifications_columns_v1"
down_revision = "generated_contents_v1"
branch_labels = None
depends_on = None

_COLUMNS = [
    ("priority", sa.String(20)),
    ("extra_data", sa.Text()),
    ("updated_at", sa.DateTime()),
]


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("notifications"):
        return
    existing = {c["name"] for c in insp.get_columns("notifications")}
    missing = [(n, t) for n, t in _COLUMNS if n not in existing]
    if missing:
        with op.batch_alter_table("notifications") as batch_op:
            for name, type_ in missing:
                batch_op.add_column(sa.Column(name, type_, nullable=True))


def downgrade() -> None:
    pass
