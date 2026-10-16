"""审计表纳入迁移管理（QA-1016 R1 BUG-015）

audit_pages / website_audit_reports 以前只靠应用 create_all 建表，老库不会补新列
（开发库 audit_pages 缺 updated_at，导致审计任务 failed）。本迁移：
- 表不存在：按 ORM 模型建表；
- 表已存在：把模型里有、库里没有的列以可空方式补上（不改已有列、不删任何东西）。

downgrade 不删列/表（避免丢数据）。

Revision ID: align_audit_tables_v1
Revises: align_schema_mac_v1
Create Date: 2026-10-16
"""
from alembic import op
import sqlalchemy as sa

revision = 'align_audit_tables_v1'
down_revision = 'align_schema_mac_v1'
branch_labels = None
depends_on = None

_TABLES = ("website_audit_reports", "audit_pages")


def upgrade():
    from backend.models.db_models import Base

    bind = op.get_bind()
    for name in _TABLES:
        insp = sa.inspect(bind)
        table = Base.metadata.tables[name]
        if not insp.has_table(name):
            table.create(bind, checkfirst=True)
            continue
        existing = {c["name"] for c in insp.get_columns(name)}
        missing = [c for c in table.columns if c.name not in existing]
        if missing:
            with op.batch_alter_table(name) as batch_op:
                for col in missing:
                    batch_op.add_column(sa.Column(col.name, col.type, nullable=True))


def downgrade():
    pass
