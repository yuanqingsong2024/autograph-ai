"""Singleton aggregate diagnosis booking admission counters."""
from alembic import op
import sqlalchemy as sa

revision = "diagnosis_booking_guard_v1"
down_revision = "geo_review_o_v1"
branch_labels = None
depends_on = None


def upgrade():
    guard = op.create_table(
        "diagnosis_booking_guard",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("minute_window", sa.BigInteger, nullable=False),
        sa.Column("minute_count", sa.Integer, nullable=False),
        sa.Column("day_window", sa.BigInteger, nullable=False),
        sa.Column("day_count", sa.Integer, nullable=False),
        sa.CheckConstraint("id = 1", name="ck_diagnosis_guard_singleton"),
        sa.CheckConstraint(
            "minute_window >= 0 AND minute_count >= 0 AND day_window >= 0 AND day_count >= 0",
            name="ck_diagnosis_guard_nonnegative",
        ),
    )
    op.bulk_insert(guard, [{
        "id": 1, "minute_window": 0, "minute_count": 0,
        "day_window": 0, "day_count": 0,
    }])


def downgrade():
    op.drop_table("diagnosis_booking_guard")
