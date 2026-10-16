"""audit_pages 补列：seo_result / geo_result / error_message / crawled_at / analyzed_at（QA R4 BUG-023）

纯增量、幂等（列已存在则跳过）；downgrade 为 no-op，避免丢数据。

Revision ID: audit_pages_columns_v1
Revises: pg_boolean_columns_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "audit_pages_columns_v1"
down_revision = "pg_boolean_columns_v1"
branch_labels = None
depends_on = None

_COLUMNS = [
    ("seo_result", sa.Text()),
    ("geo_result", sa.Text()),
    ("error_message", sa.Text()),
    ("crawled_at", sa.DateTime()),
    ("analyzed_at", sa.DateTime()),
]


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("audit_pages"):
        return
    existing = {c["name"] for c in insp.get_columns("audit_pages")}
    missing = [(n, t) for n, t in _COLUMNS if n not in existing]
    if missing:
        with op.batch_alter_table("audit_pages") as batch_op:
            for name, type_ in missing:
                batch_op.add_column(sa.Column(name, type_, nullable=True))


def downgrade() -> None:
    # no-op：保留列，避免丢失审计页面数据
    pass
