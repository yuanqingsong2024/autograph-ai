"""原始 SQL 引用但从未被迁移创建的表/列：一次性增量补齐（QA R5 BUG-030 全量排查）

- 新表（按模型建，已存在则补列）：collected_contents, content_templates, template_categories,
  template_usage_logs, topic_usage_logs, recommendation_logs, user_activities, keyword_quick_wins
- 补列：users.bio/preferences；trending_topics.keywords/related_topics/tags；
  user_configs.is_active（默认 1，存量行视为启用）/is_encrypted（默认 0）
纯增量、幂等；downgrade 为 no-op。由 tests/schema 的静态扫描回归保护。

Revision ID: raw_sql_schema_sweep_v1
Revises: version_tables_v1
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa

revision = "raw_sql_schema_sweep_v1"
down_revision = "version_tables_v1"
branch_labels = None
depends_on = None

NEW_TABLES = (
    "collected_contents", "content_templates", "template_categories", "template_usage_logs",
    "topic_usage_logs", "recommendation_logs", "user_activities", "keyword_quick_wins",
)
EXTRA_COLUMNS = {
    "users": [("bio", sa.Text(), None), ("preferences", sa.Text(), None)],
    "trending_topics": [("keywords", sa.Text(), None), ("related_topics", sa.Text(), None), ("tags", sa.Text(), None)],
    "user_configs": [("is_active", sa.Integer(), "1"), ("is_encrypted", sa.Integer(), "0")],
}


def _ensure_tables():
    spec = importlib.util.spec_from_file_location(
        "_version_tables_v1", Path(__file__).with_name("2026_10_17_version_tables.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.op = op
    mod.ensure_tables(NEW_TABLES)


def upgrade() -> None:
    _ensure_tables()
    bind = op.get_bind()
    for table, cols in EXTRA_COLUMNS.items():
        insp = sa.inspect(bind)
        if not insp.has_table(table):
            continue
        existing = {c["name"] for c in insp.get_columns(table)}
        missing = [(n, t, d) for n, t, d in cols if n not in existing]
        if missing:
            with op.batch_alter_table(table) as batch_op:
                for name, type_, default in missing:
                    batch_op.add_column(sa.Column(
                        name, type_, nullable=True,
                        server_default=sa.text(default) if default is not None else None))


def downgrade() -> None:
    pass
