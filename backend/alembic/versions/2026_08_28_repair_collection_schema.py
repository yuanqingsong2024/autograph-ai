"""Repair collection-related tables omitted from the stamped schema.

Revision ID: repair_collection_schema
Revises: bd5a042d4d5c
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "repair_collection_schema"
down_revision = "bd5a042d4d5c"
branch_labels = None
depends_on = None


def _create_if_missing(table_name, columns, indexes):
    bind = op.get_bind()
    inspector = inspect(bind)
    if table_name not in inspector.get_table_names():
        op.create_table(table_name, *columns)
    inspector = inspect(bind)
    existing = {index["name"] for index in inspector.get_indexes(table_name)} if table_name in inspector.get_table_names() else set()
    columns_present = {column["name"] for column in inspector.get_columns(table_name)}
    for name, column_names in indexes:
        # Existing legacy tables may have a reduced schema; never fail the
        # repair or alter such tables merely because an optional index column
        # is absent.
        if name not in existing and set(column_names).issubset(columns_present):
            op.create_index(name, table_name, list(column_names))


def upgrade():
    _create_if_missing(
        "user_configs",
        [
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer, nullable=True),
            sa.Column("config_key", sa.String(100), nullable=False),
            sa.Column("config_value", sa.Text),
            sa.Column("config_type", sa.String(50), server_default="string"),
            sa.Column("category", sa.String(50)),
            sa.Column("description", sa.Text),
            sa.Column("is_sensitive", sa.Boolean, server_default=sa.false()),
            sa.Column("is_system", sa.Boolean, server_default=sa.false()),
            sa.Column("validation_rules", sa.JSON),
            sa.Column("default_value", sa.Text),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        ],
        [("idx_user_configs_user_id", ("user_id",)), ("idx_user_configs_category", ("category",)),
         ("idx_user_configs_config_key", ("config_key",)), ("idx_user_configs_updated_at", ("updated_at",))],
    )
    _create_if_missing(
        "data_collection_api_configs",
        [
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer, nullable=False),
            sa.Column("service_name", sa.String(50), nullable=False),
            sa.Column("api_key", sa.Text), sa.Column("api_secret", sa.Text),
            sa.Column("agent_id", sa.String(200)), sa.Column("base_url", sa.String(500)),
            sa.Column("enabled", sa.Boolean, server_default=sa.true()),
            sa.Column("rate_limit", sa.Integer, server_default="60"),
            sa.Column("monthly_quota", sa.Integer, server_default="10000"),
            sa.Column("cost_per_call", sa.Float, server_default="0.0"),
            sa.Column("total_calls", sa.Integer, server_default="0"),
            sa.Column("total_cost", sa.Float, server_default="0.0"),
            sa.Column("last_call_at", sa.DateTime),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("user_id", "service_name", name="uq_data_collection_api_configs_user_service"),
        ],
        [("idx_data_collection_api_configs_user_id", ("user_id",)),
         ("idx_data_collection_api_configs_service_name", ("service_name",)),
         ("idx_data_collection_api_configs_enabled", ("enabled",))],
    )
    _create_if_missing(
        "temp_collection_results",
        [
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("session_id", sa.String(36), nullable=False), sa.Column("user_id", sa.Integer, nullable=False),
            sa.Column("title", sa.Text, nullable=False), sa.Column("content", sa.Text),
            sa.Column("source", sa.String(50)), sa.Column("source_url", sa.Text), sa.Column("author", sa.String(100)),
            sa.Column("images", sa.Text), sa.Column("featured_image", sa.Text), sa.Column("metadata", sa.Text),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")), sa.Column("expires_at", sa.DateTime),
        ],
        [("idx_temp_collection_results_session_id", ("session_id",)), ("idx_temp_collection_results_user_id", ("user_id",)),
         ("idx_temp_collection_results_expires_at", ("expires_at",)), ("idx_temp_collection_results_session_user", ("session_id", "user_id"))],
    )


def downgrade():
    """Keep repaired tables and data intact during rollback.

    This revision may run against legacy tables that predate the migration, so
    it cannot safely determine ownership of a table or its indexes. Removing
    them during downgrade would risk deleting existing user data.
    """
    return None
