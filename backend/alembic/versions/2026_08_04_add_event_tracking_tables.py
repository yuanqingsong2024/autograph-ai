"""
add_event_tracking_tables

Creates event tracking related tables:
- user_events: User behavior event records
- feature_usage: Feature usage statistics
- api_usage_logs: API usage logs
- search_query_logs: Search query logs

Revision ID: add_event_tracking_tables
Revises: add_rank_tracking_tables
Create Date: 2026-08-04
"""

from alembic import op
import sqlalchemy as sa

revision = "add_event_tracking_tables"
down_revision = "add_rank_tracking_tables"
branch_labels = None
depends_on = None


def _id_definition() -> str:
    return "SERIAL PRIMARY KEY" if op.get_bind().dialect.name == "postgresql" else "INTEGER PRIMARY KEY AUTOINCREMENT"


def upgrade():
    # 用户事件记录表
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS user_events (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            distinct_id VARCHAR(100),
            organization_id INTEGER,
            event_name VARCHAR(100) NOT NULL,
            event_category VARCHAR(50),
            event_properties TEXT,
            session_id VARCHAR(100),
            ip_address VARCHAR(50),
            user_agent VARCHAR(500),
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_event_user_time ON user_events(user_id, timestamp)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_event_name_time ON user_events(event_name, timestamp)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_event_category ON user_events(event_category, timestamp)"
    )
    
    # 功能使用统计表
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS feature_usage (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            feature_name VARCHAR(100) NOT NULL,
            feature_category VARCHAR(50),
            usage_count INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            error_count INTEGER DEFAULT 0,
            tokens_used INTEGER DEFAULT 0,
            api_calls INTEGER DEFAULT 0,
            api_cost VARCHAR(50) DEFAULT '0',
            period_start TIMESTAMP NOT NULL,
            period_end TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_feature_user_period ON feature_usage(user_id, feature_name, period_start)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_feature_category_period ON feature_usage(feature_category, period_start)"
    )
    
    # API 使用日志表
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS api_usage_logs (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            api_name VARCHAR(100) NOT NULL,
            api_endpoint VARCHAR(500),
            api_provider VARCHAR(50),
            request_method VARCHAR(10),
            request_params TEXT,
            request_body TEXT,
            response_status INTEGER,
            response_time_ms INTEGER,
            response_size_bytes INTEGER,
            tokens_used INTEGER DEFAULT 0,
            cost_usd VARCHAR(20) DEFAULT '0',
            error_message TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_api_user_time ON api_usage_logs(user_id, timestamp)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_api_name_time ON api_usage_logs(api_name, timestamp)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_api_provider ON api_usage_logs(api_provider, timestamp)"
    )
    
    # 搜索查询日志表
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS search_query_logs (
            id {_id_definition()},
            user_id INTEGER NOT NULL,
            query_type VARCHAR(50) NOT NULL,
            query_text VARCHAR(500) NOT NULL,
            results_count INTEGER DEFAULT 0,
            results_sampled TEXT,
            api_calls INTEGER DEFAULT 0,
            cost_usd VARCHAR(20) DEFAULT '0',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_search_user_time ON search_query_logs(user_id, timestamp)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_search_type ON search_query_logs(query_type, timestamp)"
    )


def downgrade():
    op.execute("DROP TABLE IF EXISTS search_query_logs")
    op.execute("DROP TABLE IF EXISTS api_usage_logs")
    op.execute("DROP TABLE IF EXISTS feature_usage")
    op.execute("DROP TABLE IF EXISTS user_events")
