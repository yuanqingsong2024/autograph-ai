"""geo_citability_runs.grade 由 VARCHAR(2) 放宽为 VARCHAR(20)（QA R5 BUG-029）

评分器会写入 'poor' 等等级，PostgreSQL 上超长写入失败。放宽长度不丢数据；downgrade 为 no-op。

Revision ID: widen_citability_grade_v1
Revises: notifications_columns_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "widen_citability_grade_v1"
down_revision = "notifications_columns_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("geo_citability_runs"):
        return
    col = {c["name"]: c for c in insp.get_columns("geo_citability_runs")}.get("grade")
    if col is None:
        return
    length = getattr(col["type"], "length", None)
    if length is not None and length >= 20:
        return
    if bind.dialect.name == "sqlite":
        # SQLite 不校验 VARCHAR 长度；用 batch 重建以让声明与模型一致
        with op.batch_alter_table("geo_citability_runs") as batch_op:
            batch_op.alter_column("grade", type_=sa.String(20), existing_nullable=False)
    else:
        op.alter_column("geo_citability_runs", "grade", type_=sa.String(20), existing_nullable=False)


def downgrade() -> None:
    pass
