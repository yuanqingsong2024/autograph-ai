"""
initial unified schema

Creates all 25 tables in the autograph_ai database:
- 14 core tables from models/db_models.py (including workflows)
- 3 tables from services/ai_provider_service.py
- 3 tables from services/ai_model_service.py
- 5 tables from service-local Bases (api_key_manager, usage_tracker,
  content_optimizer, seo_quota)
- 3 SQL-only tables (data_collection_api_configs,
  user_collection_preferences, temp_collection_results)

This migration is idempotent — all tables use CREATE TABLE IF NOT EXISTS
(or op.create_table which alembic won't re-run after downgrade to this revision)
so it is safe to stamp on existing development databases.

Revision ID: initial_schema
Revises:
Create Date: 2026-07-13
"""

from alembic import op
import sqlalchemy as sa

revision = "initial_schema"
down_revision = None
branch_labels = None
depends_on = None


# ---------------------------------------------------------------------------
# Helpers — every Column MUST have a name for PostgreSQL compatibility
# ---------------------------------------------------------------------------

def _dt_col(name: str, default="now", nullable=False):
    """DateTime column with name, defaulting to CURRENT_TIMESTAMP."""
    return sa.Column(name, sa.DateTime, default=sa.text("CURRENT_TIMESTAMP"), nullable=nullable)


def _text_col(name: str, nullable=True, default=None):
    """Text column with name."""
    return sa.Column(name, sa.Text, nullable=nullable, default=default)


def _pk_sql() -> str:
    """原始 SQL 自增主键：SQLite 的 SERIAL 不是 rowid 别名，插入后 id 为 NULL（QA R4）。"""
    return "SERIAL PRIMARY KEY" if op.get_bind().dialect.name == "postgresql" else "INTEGER PRIMARY KEY AUTOINCREMENT"


def _bool_col(name: str, default=False):
    """Boolean column (Integer 0/1) with name."""
    return sa.Column(name, sa.Integer, default=1 if default else 0, nullable=False)


# ---------------------------------------------------------------------------
# 1. Core user tables
# ---------------------------------------------------------------------------

def _create_users():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(50), nullable=False, unique=True),
        sa.Column("email", sa.String(100), nullable=True, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(100), nullable=True),
        sa.Column("avatar_url", sa.String(255), nullable=True),
        sa.Column("is_active", sa.String(10), default="true"),
        sa.Column("is_admin", sa.String(10), default="false"),
        sa.Column("github_id", sa.String(50), nullable=True),
        sa.Column("google_id", sa.String(50), nullable=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
        sa.Column("last_login", sa.DateTime, nullable=True),
    )


def _create_user_config():
    op.create_table(
        "user_config",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("config_key", sa.String(100), nullable=False),
        _text_col("config_value"),
        _text_col("description"),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_notifications():
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        _text_col("content", nullable=False),
        sa.Column("type", sa.String(50), default="info"),
        sa.Column("is_read", sa.String(10), default="false"),
        _dt_col("created_at"),
    )


# ---------------------------------------------------------------------------
# 2. Content tables
# ---------------------------------------------------------------------------

def _create_collected_data():
    op.create_table(
        "collected_data",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(50), nullable=False, unique=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        _text_col("content"),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("engagement", sa.Integer, default=0),
        sa.Column("keywords", sa.Text, nullable=True),
        sa.Column("tags", sa.Text, nullable=True),
        sa.Column("status", sa.String(20), default="success"),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_generated_content():
    op.create_table(
        "generated_content",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        _text_col("content", nullable=False),
        _text_col("summary"),
        sa.Column("tags", sa.Text, nullable=True),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("content_type", sa.String(50), nullable=True),
        sa.Column("style", sa.String(50), nullable=True),
        sa.Column("status", sa.String(20), default="draft"),
        sa.Column("source_data_ids", sa.Text, nullable=True),
        sa.Column("word_count", sa.Integer, default=0),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_document_versions():
    op.create_table(
        "document_versions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("content_id", sa.Integer, sa.ForeignKey("generated_content.id"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("version_name", sa.String(100), nullable=True),
        _text_col("content", nullable=False),
        sa.Column("title", sa.String(500), nullable=True),
        _text_col("changelog"),
        _dt_col("created_at"),
        _bool_col("is_published", default=False),
    )
    op.create_index("ix_document_versions_content_id", "document_versions", ["content_id"])


def _create_publish_records():
    op.create_table(
        "publish_records",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("content_id", sa.Integer, sa.ForeignKey("generated_content.id"), nullable=True),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("platform_post_id", sa.String(100), nullable=True),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("publish_time", sa.DateTime, nullable=True),
        _text_col("error_message"),
        _text_col("metadata"),
        _dt_col("created_at"),
    )


# ---------------------------------------------------------------------------
# 3. System settings tables
# ---------------------------------------------------------------------------

def _create_system_settings():
    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("setting_key", sa.String(100), nullable=False, unique=True),
        _text_col("setting_value"),
        sa.Column("setting_type", sa.String(50), default="string"),
        _text_col("description"),
        _bool_col("is_active", default=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_system_settings_key", "system_settings", ["setting_key"])


def _create_platform_settings():
    op.create_table(
        "platform_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("platform_name", sa.String(50), nullable=False),
        sa.Column("setting_key", sa.String(100), nullable=False),
        _text_col("config_value"),
        _bool_col("is_active", default=False),
        _bool_col("is_required", default=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_platform_settings_platform_name", "platform_settings", ["platform_name"])


def _create_security_settings():
    op.create_table(
        "security_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("setting_key", sa.String(100), nullable=False, unique=True),
        _text_col("setting_value"),
        sa.Column("setting_type", sa.String(50), default="string"),
        _bool_col("is_active", default=False),
        _text_col("description"),
        _bool_col("is_visible", default=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_database_settings():
    op.create_table(
        "database_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("setting_key", sa.String(100), nullable=False, unique=True),
        _text_col("setting_value"),
        sa.Column("setting_type", sa.String(50), default="string"),
        _text_col("description"),
        _bool_col("is_active", default=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_backup_records():
    op.create_table(
        "backup_records",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("backup_type", sa.String(50), nullable=False),
        _text_col("file_path"),
        sa.Column("file_size", sa.BigInteger, nullable=True),
        sa.Column("status", sa.String(20), default="pending"),
        _text_col("error_message"),
        _dt_col("created_at"),
        sa.Column("completed_at", sa.DateTime, nullable=True),
    )


# ---------------------------------------------------------------------------
# 4. Workflow tables
# ---------------------------------------------------------------------------

def _create_workflows():
    op.create_table(
        "workflows",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        _text_col("description"),
        sa.Column("dag_config", sa.Text, nullable=True),  # JSON
        _bool_col("is_active", default=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )


def _create_workflow_runs():
    op.create_table(
        "workflow_runs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("workflow_id", sa.Integer, sa.ForeignKey("workflows.id"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("current_node", sa.String(100), nullable=True),
        _text_col("result"),
        _text_col("error_message"),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("completed_at", sa.DateTime, nullable=True),
        _dt_col("created_at"),
    )


# ---------------------------------------------------------------------------
# 5. AI Provider / Model tables
# ---------------------------------------------------------------------------

def _create_ai_providers():
    op.create_table(
        "ai_providers",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("provider_key", sa.String(50), nullable=False, unique=True),
        sa.Column("display_name", sa.String(100), nullable=False),
        _text_col("description"),
        _text_col("capabilities"),
        sa.Column("base_url", sa.String(500), nullable=True),
        sa.Column("icon_url", sa.String(500), nullable=True),
        sa.Column("website", sa.String(500), nullable=True),
        sa.Column("docs_url", sa.String(500), nullable=True),
        _bool_col("is_active", default=True),
        _bool_col("is_visible", default=True),
        sa.Column("sort_order", sa.Integer, default=0, nullable=False),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_ai_providers_key", "ai_providers", ["provider_key"])


def _create_ai_provider_models():
    op.create_table(
        "ai_provider_models",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("provider_id", sa.Integer, sa.ForeignKey("ai_providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("model_id", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("group_name", sa.String(50), nullable=True),
        sa.Column("capabilities", sa.Text, default='["chat"]'),
        sa.Column("context_length", sa.Integer, default=4096),
        sa.Column("max_output", sa.Integer, default=2048),
        sa.Column("input_price", sa.Float, default=0.0),
        sa.Column("output_price", sa.Float, default=0.0),
        sa.Column("default_temperature", sa.Float, default=0.7),
        _bool_col("is_active", default=True),
        _bool_col("is_deprecated", default=False),
        _bool_col("supports_function_calling", default=True),
        sa.Column("sort_order", sa.Integer, default=0, nullable=False),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_ai_provider_models_provider_id", "ai_provider_models", ["provider_id"])


def _create_ai_model_configs():
    op.create_table(
        "ai_model_configs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("model_name", sa.String(100), nullable=False, unique=True),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        _text_col("api_key"),
        _text_col("description"),
        sa.Column("base_url", sa.String(500), nullable=True),
        sa.Column("model_type", sa.String(50), nullable=False),
        sa.Column("max_tokens", sa.Integer, default=2000),
        sa.Column("temperature", sa.Float, default=0.7),
        sa.Column("cost_per_1k_tokens", sa.Float, default=0.0),
        _bool_col("is_active", default=False),
        _bool_col("supports_streaming", default=True),
        _bool_col("is_default", default=True),
        sa.Column("total_requests", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("total_cost", sa.Float, default=0.0),
        sa.Column("last_used_at", sa.DateTime, nullable=True),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_ai_model_configs_model_name", "ai_model_configs", ["model_name"])
    op.create_index("ix_ai_model_configs_provider", "ai_model_configs", ["provider"])


# ---------------------------------------------------------------------------
# 6. Service-local tables
# ---------------------------------------------------------------------------

def _create_api_keys():
    op.create_table(
        "api_keys",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("key_name", sa.String(100), nullable=False),
        _text_col("api_key"),
        _text_col("description"),
        _bool_col("is_active", default=True),
        _bool_col("is_verified", default=False),
        _dt_col("created_at"),
        _dt_col("updated_at"),
        sa.Column("last_used_at", sa.DateTime, nullable=True),
    )
    op.create_index("ix_api_keys_user_id", "api_keys", ["user_id"])


def _create_ai_usage_records():
    op.create_table(
        "ai_usage_records",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("request_type", sa.String(50), nullable=False),
        sa.Column("prompt_tokens", sa.Integer, default=0),
        sa.Column("completion_tokens", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("cost", sa.Float, default=0.0),
        sa.Column("duration_ms", sa.Integer, default=0),
        sa.Column("status", sa.String(20), default="success"),
        _text_col("metadata"),
        _dt_col("created_at"),
    )
    op.create_index("ix_ai_usage_records_user_id", "ai_usage_records", ["user_id"])
    op.create_index("ix_ai_usage_records_provider", "ai_usage_records", ["provider"])
    op.create_index("ix_ai_usage_records_created_at", "ai_usage_records", ["created_at"])


def _create_ai_quotas():
    op.create_table(
        "ai_quotas",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, nullable=False, unique=True),
        sa.Column("daily_limit", sa.Integer, default=10000),
        sa.Column("monthly_limit", sa.Integer, default=300000),
        sa.Column("daily_cost_limit", sa.Float, default=10.0),
        sa.Column("monthly_cost_limit", sa.Float, default=300.0),
        sa.Column("alert_threshold", sa.Float, default=0.8),
        sa.Column("is_active", sa.Integer, default=1),
        _dt_col("created_at"),
        _dt_col("updated_at"),
    )
    op.create_index("ix_ai_quotas_user_id", "ai_quotas", ["user_id"])


def _create_optimization_history():
    op.create_table(
        "optimization_history",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("content_id", sa.Integer, nullable=True),
        _text_col("before_content"),
        _text_col("after_content"),
        sa.Column("optimization_type", sa.String(50), nullable=False),
        sa.Column("before_score", sa.Integer, default=0),
        sa.Column("before_seo_score", sa.Integer, default=0),
        sa.Column("before_readability_score", sa.Integer, default=0),
        sa.Column("after_score", sa.Integer, default=0),
        sa.Column("after_seo_score", sa.Integer, default=0),
        sa.Column("after_readability_score", sa.Integer, default=0),
        sa.Column("improvement_score", sa.Integer, default=0),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("tokens_used", sa.Integer, default=0),
        sa.Column("cost", sa.Float, default=0.0),
        _dt_col("created_at"),
    )
    op.create_index("ix_optimization_history_user_id", "optimization_history", ["user_id"])


def _create_seo_quota():
    op.create_table(
        "seo_quota",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, nullable=False, unique=True),
        sa.Column("plan", sa.String(32), nullable=False, default="free"),
        sa.Column("daily_optimize_limit", sa.Integer, nullable=False, default=1),
        sa.Column("daily_optimize_used", sa.Integer, nullable=False, default=0),
        sa.Column("monthly_optimize_limit", sa.Integer, nullable=False, default=1),
        sa.Column("monthly_optimize_used", sa.Integer, nullable=False, default=0),
        _dt_col("created_at"),
        _dt_col("updated_at"),
        _bool_col("is_active", default=True),
        _dt_col("last_reset_at"),
        _dt_col("monthly_reset_at"),
    )
    op.create_index("ix_seo_quota_user_id", "seo_quota", ["user_id"])


# ---------------------------------------------------------------------------
# 7. SQL-only tables (created via op.execute for idempotency)
# ---------------------------------------------------------------------------

def _create_sql_only_tables():
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS data_collection_api_configs (
            id {_pk_sql()},
            user_id INTEGER NOT NULL,
            service_name VARCHAR(50) NOT NULL,
            api_key TEXT,
            api_secret TEXT,
            agent_id VARCHAR(200),
            base_url VARCHAR(500),
            enabled BOOLEAN DEFAULT true,
            rate_limit INTEGER DEFAULT 60,
            monthly_quota INTEGER DEFAULT 10000,
            cost_per_call REAL DEFAULT 0.0,
            total_calls INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0.0,
            last_call_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, service_name),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_data_collection_api_configs_user_id "
        "ON data_collection_api_configs(user_id)"
    )

    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS user_collection_preferences (
            id {_pk_sql()},
            user_id INTEGER NOT NULL UNIQUE,
            default_method VARCHAR(20) DEFAULT 'auto',
            remember_choice BOOLEAN DEFAULT true,
            cost_warning_threshold REAL DEFAULT 10.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_user_collection_preferences_user_id "
        "ON user_collection_preferences(user_id)"
    )

    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS temp_collection_results (
            id {_pk_sql()},
            session_id VARCHAR(36) NOT NULL,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            source VARCHAR(50),
            source_url TEXT,
            author VARCHAR(100),
            images TEXT,
            featured_image TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_temp_collection_results_session_id "
        "ON temp_collection_results(session_id)"
    )


# ---------------------------------------------------------------------------
# upgrade / downgrade
# ---------------------------------------------------------------------------

def upgrade():
    _create_users()
    _create_user_config()
    _create_notifications()
    _create_collected_data()
    _create_generated_content()
    _create_document_versions()
    _create_publish_records()
    _create_system_settings()
    _create_platform_settings()
    _create_security_settings()
    _create_database_settings()
    _create_backup_records()
    _create_workflows()
    _create_workflow_runs()
    _create_ai_providers()
    _create_ai_provider_models()
    _create_ai_model_configs()
    _create_api_keys()
    _create_ai_usage_records()
    _create_ai_quotas()
    _create_optimization_history()
    _create_seo_quota()
    _create_sql_only_tables()


def downgrade():
    op.execute("DROP TABLE IF EXISTS temp_collection_results")
    op.execute("DROP TABLE IF EXISTS user_collection_preferences")
    op.execute("DROP TABLE IF EXISTS data_collection_api_configs")
    op.execute("DROP TABLE IF EXISTS seo_quota")
    op.execute("DROP TABLE IF EXISTS optimization_history")
    op.execute("DROP TABLE IF EXISTS ai_quotas")
    op.execute("DROP TABLE IF EXISTS ai_usage_records")
    op.execute("DROP TABLE IF EXISTS api_keys")
    op.execute("DROP TABLE IF EXISTS ai_model_configs")
    op.execute("DROP TABLE IF EXISTS ai_provider_models")
    op.execute("DROP TABLE IF EXISTS ai_providers")
    op.execute("DROP TABLE IF EXISTS workflow_runs")
    op.execute("DROP TABLE IF EXISTS workflows")
    op.execute("DROP TABLE IF EXISTS backup_records")
    op.execute("DROP TABLE IF EXISTS database_settings")
    op.execute("DROP TABLE IF EXISTS security_settings")
    op.execute("DROP TABLE IF EXISTS platform_settings")
    op.execute("DROP TABLE IF EXISTS system_settings")
    op.execute("DROP TABLE IF EXISTS publish_records")
    op.execute("DROP TABLE IF EXISTS document_versions")
    op.execute("DROP TABLE IF EXISTS generated_content")
    op.execute("DROP TABLE IF EXISTS collected_data")
    op.execute("DROP TABLE IF EXISTS notifications")
    op.execute("DROP TABLE IF EXISTS user_config")
    op.execute("DROP TABLE IF EXISTS users")
