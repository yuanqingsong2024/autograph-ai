"""Monthly delivery inbox and attributed project outcomes."""
from alembic import op
import sqlalchemy as sa

revision = "geo_retention_c_v1"
down_revision = "geo_delivery_b_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("billing_events", sa.Column("live_mode", sa.Boolean()))
    op.add_column("geo_monitoring_schedules", sa.Column("monthly_scope", sa.JSON()))
    op.create_table(
        "geo_monthly_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("campaign_id", sa.Integer(), nullable=False),
        sa.Column("schedule_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(7), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False, unique=True),
        sa.Column("report_id", sa.Integer(), unique=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("schedule_id", "period", name="uq_geo_issue_period"),
    )
    op.create_index("ix_geo_issue_owner", "geo_monthly_issues", ["user_id", "campaign_id"])
    op.create_index("ix_geo_issue_status", "geo_monthly_issues", ["status"])
    op.create_table(
        "geo_project_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("campaign_id", sa.Integer(), nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("receipt", sa.String(255), unique=True),
        sa.Column("amount_cny_minor", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("report_id", "kind", name="uq_geo_report_event"),
    )
    op.create_index("ix_geo_event_owner", "geo_project_events", ["user_id", "campaign_id", "created_at"])


def downgrade():
    op.drop_column("billing_events", "live_mode")
    op.drop_table("geo_project_events")
    op.drop_table("geo_monthly_issues")
    op.drop_column("geo_monitoring_schedules", "monthly_scope")
