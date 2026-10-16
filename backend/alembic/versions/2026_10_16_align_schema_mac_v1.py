"""补齐 Mac develop 新增模型对应的表（brands / content_tags / content_tag_relations）

align_schema_with_models_v1 写于 GitHub 分支，之后 Mac develop 的提交（66c547f9 等）
新增了这 3 个模型；合并后在全新库上它们只能靠 create_all 建出。这里按 ORM 定义补建，
已存在则跳过（与 align_schema_with_models_v1 一样幂等）。

downgrade 有意不删表：这些表在用户本地库上通常早已由 create_all 建好并有数据，
回滚迁移版本不应顺带删数据。

Revision ID: align_schema_mac_v1
Revises: merge_unify_develop_v1
Create Date: 2026-10-16
"""
from alembic import op
import sqlalchemy as sa

revision = 'align_schema_mac_v1'
down_revision = 'merge_unify_develop_v1'
branch_labels = None
depends_on = None

_TABLES = ("brands", "content_tags", "content_tag_relations")


def upgrade():
    from backend.models.db_models import Base

    bind = op.get_bind()
    existing = set(sa.inspect(bind).get_table_names())
    for name in _TABLES:
        if name not in existing:
            Base.metadata.tables[name].create(bind, checkfirst=True)


def downgrade():
    # 见模块说明：不删除可能含用户数据的表
    pass
