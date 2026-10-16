"""generated_contents 表（QA R5 BUG-026）

新安装缺表：按模型建表；已有该表的开发库：只补缺失列（可空），不改不删。
downgrade 为 no-op（避免丢数据）。

Revision ID: generated_contents_v1
Revises: audit_pages_columns_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "generated_contents_v1"
down_revision = "audit_pages_columns_v1"
branch_labels = None
depends_on = None

TABLE = "generated_contents"


def upgrade() -> None:
    from backend.models.db_models import Base

    bind = op.get_bind()
    insp = sa.inspect(bind)
    table = Base.metadata.tables[TABLE]
    if not insp.has_table(TABLE):
        table.create(bind, checkfirst=True)
        return
    existing = {c["name"] for c in insp.get_columns(TABLE)}
    missing = [c for c in table.columns if c.name not in existing]
    if missing:
        with op.batch_alter_table(TABLE) as batch_op:
            for col in missing:
                batch_op.add_column(sa.Column(col.name, col.type, nullable=True))


def downgrade() -> None:
    pass
