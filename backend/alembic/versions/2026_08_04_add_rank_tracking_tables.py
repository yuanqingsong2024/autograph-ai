"""
add_rank_tracking_tables

Creates rank tracking related tables:
- rank_tracking_configs: Tracking configurations
- tracked_keywords: Keywords to track
- rank_history: Ranking history records
- rank_tracking_runs: Tracking run records

Revision ID: add_rank_tracking_tables
Revises: add_geo_tables
Create Date: 2026-08-04
"""

from alembic import op
import sqlalchemy as sa

revision = "add_rank_tracking_tables"
down_revision = "add_geo_tables"
branch_labels = None
depends_on = None


def _dt_col(name: str, nullable=False):
    """DateTime column with name."""
    return sa.Column(name, sa.DateTime, nullable=nullable, default=sa.text("CURRENT_TIMESTAMP"))


def _text_col(name: str, nullable=True, default=None):
    """Text column with name."""
    return sa.Column(name, sa.Text, nullable=nullable, default=default)


def _id_definition() -> str:
    """Return a portable auto-increment primary-key definition."""
    return "SERIAL PRIMARY KEY" if op.get_bind().dialect.name == "postgresql" else "INTEGER PRIMARY KEY AUTOINCREMENT"


def _boolean_default(value: bool) -> str:
    """Return a portable boolean literal."""
    return "TRUE" if value else "FALSE"


def _create_rank_tracking_configs():
    """排名追踪配置表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS rank_tracking_configs (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            domain VARCHAR(500) NOT NULL,
            location_code VARCHAR(20),
            location_name VARCHAR(100),
            language_code VARCHAR(10),
            devices VARCHAR(20) DEFAULT 'both',
            serp_depth INTEGER DEFAULT 100,
            schedule_interval VARCHAR(20) DEFAULT 'weekly',
            is_active BOOLEAN DEFAULT {_boolean_default(True)},
            name VARCHAR(200),
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_run_at TIMESTAMP,
            next_run_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_rank_config_user_active ON rank_tracking_configs(user_id, is_active)"
    )


def _create_tracked_keywords():
    """追踪关键词表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS tracked_keywords (
            id {_id_definition()},
            config_id INTEGER NOT NULL,
            keyword VARCHAR(500) NOT NULL,
            tags TEXT,
            is_active BOOLEAN DEFAULT {_boolean_default(True)},
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_position_desktop INTEGER,
            last_position_mobile INTEGER,
            last_checked_at TIMESTAMP,
            last_found_url VARCHAR(1000),
            estimated_volume INTEGER,
            FOREIGN KEY (config_id) REFERENCES rank_tracking_configs(id) ON DELETE CASCADE,
            UNIQUE(config_id, keyword)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_tracked_keyword_config ON tracked_keywords(config_id)"
    )


def _create_rank_history():
    """排名历史记录表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS rank_history (
            id {_id_definition()},
            run_id INTEGER NOT NULL,
            keyword_id INTEGER NOT NULL,
            config_id INTEGER NOT NULL,
            device VARCHAR(20) NOT NULL,
            position INTEGER,
            found_url VARCHAR(1000),
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_new BOOLEAN DEFAULT {_boolean_default(False)},
            is_top3 BOOLEAN DEFAULT {_boolean_default(False)},
            is_top10 BOOLEAN DEFAULT {_boolean_default(False)},
            is_top20 BOOLEAN DEFAULT {_boolean_default(False)},
            position_change INTEGER DEFAULT 0,
            FOREIGN KEY (run_id) REFERENCES rank_tracking_runs(id) ON DELETE CASCADE,
            FOREIGN KEY (keyword_id) REFERENCES tracked_keywords(id) ON DELETE CASCADE,
            FOREIGN KEY (config_id) REFERENCES rank_tracking_configs(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_rank_history_keyword_checked ON rank_history(keyword_id, checked_at)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_rank_history_config_checked ON rank_history(config_id, checked_at)"
    )


def _create_rank_tracking_runs():
    """排名追踪执行记录表"""
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS rank_tracking_runs (
            id {_id_definition()},
            config_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            total_keywords INTEGER DEFAULT 0,
            top3_count INTEGER DEFAULT 0,
            top4to10_count INTEGER DEFAULT 0,
            top11to20_count INTEGER DEFAULT 0,
            not_ranking_count INTEGER DEFAULT 0,
            error_message TEXT,
            FOREIGN KEY (config_id) REFERENCES rank_tracking_configs(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_rank_run_config_time ON rank_tracking_runs(config_id, started_at)"
    )


def upgrade():
    _create_rank_tracking_configs()
    _create_tracked_keywords()
    _create_rank_tracking_runs()
    _create_rank_history()


def downgrade():
    op.execute("DROP TABLE IF EXISTS rank_history")
    op.execute("DROP TABLE IF EXISTS rank_tracking_runs")
    op.execute("DROP TABLE IF EXISTS tracked_keywords")
    op.execute("DROP TABLE IF EXISTS rank_tracking_configs")
