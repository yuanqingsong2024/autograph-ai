"""PG 兼容：initial_schema 中 _bool_col 建成 INTEGER 的布尔列在 PostgreSQL 上转为 BOOLEAN

模型为 Boolean，PostgreSQL 会拒绝 INSERT true 到 INTEGER 列（DatatypeMismatch）。
仅在 PostgreSQL 且列当前为整数时转换；SQLite 无操作（布尔即整数）。幂等。

Revision ID: pg_boolean_columns_v1
Revises: align_audit_tables_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "pg_boolean_columns_v1"
down_revision = "align_audit_tables_v1"
branch_labels = None
depends_on = None

COLUMNS = [
    ("ai_model_configs", "is_default"),
    ("api_keys", "is_active"),
    ("database_settings", "is_active"),
    ("platform_settings", "is_active"),
    ("security_settings", "is_active"),
    ("seo_quota", "is_active"),
    ("system_settings", "is_active"),
    ("workflows", "is_active"),
]


def _int_columns(bind):
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())
    for table, col in COLUMNS:
        if table not in tables:
            continue
        info = {c["name"]: c for c in insp.get_columns(table)}.get(col)
        if info is not None and isinstance(info["type"], sa.Integer):
            yield table, col, info.get("default")


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    for table, col, default in list(_int_columns(bind)):
        op.execute(f'ALTER TABLE "{table}" ALTER COLUMN "{col}" DROP DEFAULT')
        op.execute(f'ALTER TABLE "{table}" ALTER COLUMN "{col}" TYPE BOOLEAN USING ("{col}" <> 0)')
        if default is not None:
            val = "true" if str(default).strip("'() ") not in ("0", "false") else "false"
            op.execute(f'ALTER TABLE "{table}" ALTER COLUMN "{col}" SET DEFAULT {val}')


def downgrade() -> None:
    # 保留 BOOLEAN：与 ORM 模型一致，回退为 INTEGER 会再次破坏 PG 写入
    pass
