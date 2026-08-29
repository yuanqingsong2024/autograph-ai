"""
add_geo_tables

Creates GEO (Generative Engine Optimization) related tables:
- geo_analyses: GEO analysis history records
- geo_platform_configs: AI platform configuration (API keys, settings)
- geo_brand_mentions: Brand mention tracking records
- geo_trends: AI search trend data

Revision ID: add_geo_tables
Revises: initial_schema
Create Date: 2026-08-01
"""

from alembic import op
import sqlalchemy as sa

revision = "add_geo_tables"
down_revision = "initial_schema"
branch_labels = None
depends_on = None


def _dt_col(name: str, default="now", nullable=False):
    """DateTime column with name, defaulting to CURRENT_TIMESTAMP."""
    return sa.Column(name, sa.DateTime, default=sa.text("CURRENT_TIMESTAMP"), nullable=nullable)


def _text_col(name: str, nullable=True, default=None):
    """Text column with name."""
    return sa.Column(name, sa.Text, nullable=nullable, default=default)


def _id_definition() -> str:
    """Return a portable auto-increment primary-key definition."""
    dialect = op.get_bind().dialect.name
    return "SERIAL PRIMARY KEY" if dialect == "postgresql" else "INTEGER PRIMARY KEY AUTOINCREMENT"


def _boolean_default(value: bool) -> str:
    """Return a boolean literal accepted by the active SQL dialect."""
    return "TRUE" if value else "FALSE"


def _create_geo_analyses():
    """GEO 分析记录表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS geo_analyses (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            title TEXT,
            content TEXT NOT NULL,
            total_score INTEGER DEFAULT 0,
            grade TEXT DEFAULT 'F',
            entity_score INTEGER DEFAULT 0,
            citation_score INTEGER DEFAULT 0,
            structure_score INTEGER DEFAULT 0,
            readability_score INTEGER DEFAULT 0,
            entity_count INTEGER DEFAULT 0,
            faq_count INTEGER DEFAULT 0,
            data_references INTEGER DEFAULT 0,
            suggestions TEXT,
            platform_scores TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_analyses_user_id ON geo_analyses(user_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_analyses_created_at ON geo_analyses(created_at)"
    )


def _create_geo_platform_configs():
    """AI 平台配置表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS geo_platform_configs (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            platform_id VARCHAR(50) NOT NULL,
            platform_name TEXT NOT NULL,
            api_key TEXT,
            api_endpoint TEXT,
            is_enabled BOOLEAN DEFAULT {_boolean_default(True)},
            settings TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(user_id, platform_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_platform_configs_user_id ON geo_platform_configs(user_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_platform_configs_platform_id ON geo_platform_configs(platform_id)"
    )


def _create_geo_brand_mentions():
    """品牌提及记录表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS geo_brand_mentions (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            brand_name TEXT NOT NULL,
            platform VARCHAR(50) NOT NULL,
            mention_type VARCHAR(20) DEFAULT 'direct',
            context TEXT,
            source_url TEXT,
            mentioned_at TIMESTAMP,
            score INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_brand_mentions_user_id ON geo_brand_mentions(user_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_brand_mentions_brand ON geo_brand_mentions(brand_name)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_brand_mentions_platform ON geo_brand_mentions(platform)"
    )


def _create_geo_trends():
    """AI 搜索趋势数据表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS geo_trends (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            keyword TEXT NOT NULL,
            platform VARCHAR(50) NOT NULL,
            trend_direction VARCHAR(20) DEFAULT 'stable',
            mention_count INTEGER DEFAULT 0,
            sentiment VARCHAR(20) DEFAULT 'neutral',
            related_topics TEXT,
            data_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_trends_user_id ON geo_trends(user_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_trends_keyword ON geo_trends(keyword)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_geo_trends_date ON geo_trends(data_date)"
    )


def upgrade():
    _create_geo_analyses()
    _create_geo_platform_configs()
    _create_geo_brand_mentions()
    _create_geo_trends()


def downgrade():
    op.execute("DROP TABLE IF EXISTS geo_trends")
    op.execute("DROP TABLE IF EXISTS geo_brand_mentions")
    op.execute("DROP TABLE IF EXISTS geo_platform_configs")
    op.execute("DROP TABLE IF EXISTS geo_analyses")
