"""BE-R2b：竞品自定义名称列 + 分析快照 created_at 修复（B-S4·N9 / B-S7）

背景（走查 2026-12-09 / 复验 2026-12-10）：
- B-S4·N9：`POST /api/v1/seo/competitors/add` 的 `name` 参数被丢弃 —— `competitor_profiles`
  没有 name 列，仓库层只按 (user_id, domain) 静默合并，列表只能回落显示域名。
  ⇒ 本迁移补 `name`（nullable，存量行 NULL 时列表回落显示域名，不破坏旧数据）。
- B-S7：`workspace_analysis_snapshots.created_at` 列建表时 nullable 且无默认值，
  而 `save_analysis_snapshot()` 的 INSERT 从未写入该列 ⇒ 存量行 created_at 全为 NULL，
  仪表盘趋势无法按日期归集。
  ⇒ 本迁移为 NULL 行补时间戳（数据修复：该列自建表起就没有任何写入路径，
  原值不可恢复，只能以升级时刻作为已知最早可用时间），并把写入路径改为显式赋值
  （见 routers/workspace_import.py）。⛔ 不涉及任何评分/统计数值，不伪造评分。

⚠️ 本迁移只追加新 revision，**不改动既有 head `p1_9_publish_url_v1` 的内容**。

Revision ID: be_r2b_v1
Revises: p1_9_publish_url_v1
"""

from alembic import op
import sqlalchemy as sa

revision = "be_r2b_v1"
down_revision = "p1_9_publish_url_v1"
branch_labels = None
depends_on = None

COMPETITOR_TABLE = "competitor_profiles"
COMPETITOR_COLUMN = "name"
SNAPSHOT_TABLE = "workspace_analysis_snapshots"


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    # 1) 竞品自定义名称
    cols = {c["name"] for c in inspector.get_columns(COMPETITOR_TABLE)}
    if COMPETITOR_COLUMN not in cols:
        op.add_column(
            COMPETITOR_TABLE,
            sa.Column(COMPETITOR_COLUMN, sa.String(length=255), nullable=True),
        )

    # 2) 分析快照时间戳修复（NULL 行才动，已有时间戳的行一律不覆盖）
    if inspector.has_table(SNAPSHOT_TABLE):
        conn.execute(
            sa.text(
                f"UPDATE {SNAPSHOT_TABLE} SET created_at = CURRENT_TIMESTAMP "
                "WHERE created_at IS NULL"
            )
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    cols = {c["name"] for c in inspector.get_columns(COMPETITOR_TABLE)}
    if COMPETITOR_COLUMN in cols:
        op.drop_column(COMPETITOR_TABLE, COMPETITOR_COLUMN)
    # created_at 的回填不可逆（原值不存在），不做反向清空。
