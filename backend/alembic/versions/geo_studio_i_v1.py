"""Brand preferences, handoff permissions, improvements and bounded production plans."""
from alembic import op
import sqlalchemy as sa

revision = "geo_studio_i_v1"
down_revision = "geo_handoff_h_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("geo_handoffs", sa.Column("named_only", sa.Integer, nullable=False, server_default="0"))
    op.create_table(
        "geo_studio_profiles",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("campaign_id", sa.Integer, sa.ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("org_id", sa.Integer, nullable=False),
        sa.Column("voice", sa.JSON, nullable=False),
        sa.UniqueConstraint("campaign_id", "org_id", name="uq_studio_brand"),
    )
    op.create_table(
        "geo_client_seats",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("handoff_id", sa.Integer, sa.ForeignKey("geo_handoffs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("role", sa.String(12), nullable=False),
        sa.Column("revoked", sa.BigInteger),
        sa.Column("signed", sa.BigInteger),
        sa.Column("summary", sa.JSON),
        sa.UniqueConstraint("handoff_id", "client_id", name="uq_geo_client_access"),
        sa.CheckConstraint("role IN ('reader','approver')", name="ck_geo_client_role"),
    )
    op.create_table(
        "geo_improvements",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("campaign_id", sa.Integer, sa.ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("org_id", sa.Integer, nullable=False),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("geo_monthly_issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("metric", sa.String(32), nullable=False),
        sa.Column("baseline", sa.JSON, nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("note", sa.String(500)),
        sa.Column("review", sa.JSON),
        sa.Column("created", sa.BigInteger, nullable=False),
        sa.Column("completed", sa.BigInteger),
        sa.UniqueConstraint("issue_id", "org_id", "metric", name="uq_geo_improvement"),
    )
    op.create_table(
        "geo_production_plans",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("campaign_id", sa.Integer, sa.ForeignKey("geo_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("org_id", sa.Integer, nullable=False),
        sa.Column("recipe", sa.JSON, nullable=False),
        sa.Column("interval_days", sa.Integer, nullable=False),
        sa.Column("due", sa.BigInteger, nullable=False, index=True),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("remaining", sa.Integer, nullable=False),
        sa.Column("last_batch", sa.Integer),
        sa.Column("error", sa.String(200)),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.CheckConstraint("state IN ('active','paused','blocked','finished')", name="ck_geo_plan_state"),
    )


def downgrade():
    # Never reopen an anonymous link when rolling back named delivery.
    op.execute("DELETE FROM geo_client_releases WHERE digest IN (SELECT digest FROM geo_handoffs WHERE named_only = 1)")
    op.drop_column("geo_handoffs", "named_only")
    op.drop_table("geo_production_plans")
    op.drop_table("geo_improvements")
    op.drop_table("geo_client_seats")
    op.drop_table("geo_studio_profiles")
