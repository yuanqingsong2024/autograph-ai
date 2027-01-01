"""Sampling cost reservations, subscription reconciliation and direct costs."""
import sqlalchemy as sa
from alembic import op

revision = "geo_pilot_d_v1"
down_revision = "geo_retention_c_v1"
branch_labels = None
depends_on = None

FIELDS = {
    "payment_intent": sa.String(255), "refunded": sa.Integer(), "reviewed_at": sa.BigInteger(),
    "review_note": sa.String(255), "minutes": sa.Integer(), "hourly_cny_minor": sa.Integer(),
    "direct_cny_minor": sa.Integer(), "finance_ref": sa.String(120),
}


def upgrade():
    for name, kind in FIELDS.items():
        op.add_column("billing_events", sa.Column(name, kind))
    op.create_index("uq_billing_finance_ref", "billing_events", ["finance_ref"], unique=True)
    op.add_column("geo_campaigns", sa.Column("sampling_budget", sa.JSON()))
    op.create_table(
        "geo_cost_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("campaign_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(7), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("held", sa.BigInteger(), nullable=False),
        sa.Column("actual", sa.BigInteger()),
        sa.Column("engine", sa.String(128)),
        sa.Column("requests", sa.BigInteger()),
        sa.Column("retries", sa.BigInteger()),
        sa.Column("state", sa.String(16), nullable=False),
    )
    op.create_index("ix_geo_cost_period", "geo_cost_attempts", ["user_id", "campaign_id", "period"])


def downgrade():
    op.drop_table("geo_cost_attempts")
    op.drop_column("geo_campaigns", "sampling_budget")
    op.drop_index("uq_billing_finance_ref", table_name="billing_events")
    for name in reversed(FIELDS):
        op.drop_column("billing_events", name)
