"""content_versions / version_comparisons / content_statistics（QA R5 BUG-030）

缺表按模型建表；已存在则只补缺失的可空列，保留数据。downgrade 为 no-op。
（content_statistics 即 recommendation_service 关联求平均质量的表，代码中别名为 cs。）

Revision ID: version_tables_v1
Revises: widen_citability_grade_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "version_tables_v1"
down_revision = "widen_citability_grade_v1"
branch_labels = None
depends_on = None

TABLES = ("content_versions", "version_comparisons", "content_statistics")


def ensure_tables(tables):
    from backend.models.db_models import Base

    bind = op.get_bind()
    for name in tables:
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


def upgrade() -> None:
    ensure_tables(TABLES)


def downgrade() -> None:
    pass
