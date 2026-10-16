"""geo_brand_mentions 补列 sentiment（QA R7：/geo/brand/stats 引用了不存在的列，PG 上 500）

POST /geo/brand/add 接收 sentiment 但从未落库，统计 SQL 却按 sentiment 聚合。
增量、幂等；downgrade 为 no-op（不删用户数据）。

Revision ID: geo_mentions_sentiment_v1
Revises: document_versions_fk_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "geo_mentions_sentiment_v1"
down_revision = "document_versions_fk_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("geo_brand_mentions"):
        return
    cols = {c["name"] for c in insp.get_columns("geo_brand_mentions")}
    if "sentiment" not in cols:
        op.add_column("geo_brand_mentions", sa.Column("sentiment", sa.String(20), nullable=True))


def downgrade() -> None:
    pass
