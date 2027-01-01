"""Append-only operator follow-up history, separate from delivery status."""
import sqlalchemy as sa
from alembic import op

revision = "geo_operations_f_v1"
down_revision = "product_experience_e_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "operations_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("target", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("note", sa.String(500), nullable=False),
        sa.Column("operator", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("kind", "target", "revision", name="uq_ops_event_revision"),
        sa.CheckConstraint("state IN ('working','closed','open')", name="ck_ops_event_state"),
    )


def downgrade():
    op.drop_table("operations_events")
