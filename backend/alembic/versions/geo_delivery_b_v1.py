"""Billing ledger and diagnosis bookings."""
from alembic import op
from sqlalchemy import Column, String, Integer, BigInteger, Boolean, Text, DateTime

revision = "geo_delivery_b_v1"
down_revision = "be_r2b_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "billing_orders",
        Column("id", String(32), primary_key=True),
        Column("org_id", Integer, nullable=False, index=True),
        Column("open_org", Integer, unique=True),
        Column("customer", String(255), nullable=False),
        Column("subscription", String(255), unique=True),
        Column("checkout", String(255), unique=True),
        Column("plan", String(32), nullable=False),
        Column("price", String(255), nullable=False),
        Column("amount", Integer, nullable=False),
        Column("status", String(32), nullable=False),
        Column("created", BigInteger, nullable=False),
        Column("paid_until", BigInteger, nullable=False),
        Column("cancel_pending", Boolean, nullable=False),
        Column("changed", BigInteger, nullable=False),
        Column("failed_until", BigInteger, nullable=False),
    )
    op.create_table(
        "billing_events",
        Column("id", String(255), primary_key=True),
        Column("kind", String(80), nullable=False),
        Column("order_id", String(32), index=True),
        Column("invoice", String(255)),
        Column("receipt", String(255), unique=True),
        Column("amount", Integer),
        Column("currency", String(16)),
        Column("created", BigInteger, nullable=False),
        Column("outcome", String(64), nullable=False),
    )
    op.create_table(
        "diagnosis_bookings",
        Column("id", String(32), primary_key=True),
        Column("fingerprint", String(64), nullable=False, unique=True),
        Column("website", String(500), nullable=False),
        Column("brand", String(150), nullable=False),
        Column("question", Text, nullable=False),
        Column("email", String(254)),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("diagnosis_bookings")
    op.drop_table("billing_events")
    op.drop_table("billing_orders")
