"""Version-bound client decisions, revision tickets and reminders."""
from alembic import op
import sqlalchemy as sa

revision = "geo_handoff_h_v1"
down_revision = "geo_workspace_g_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "geo_handoffs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), index=True, nullable=False),
        sa.Column("digest", sa.String(64), unique=True, nullable=False),
        sa.Column("versions", sa.JSON, nullable=False),
        sa.Column("label", sa.String(100), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("rating", sa.Integer),
        sa.Column("note", sa.String(1000)),
        sa.Column("item", sa.Integer),
        sa.Column("created", sa.BigInteger, nullable=False),
        sa.Column("expires", sa.BigInteger, nullable=False),
        sa.Column("decided", sa.BigInteger),
        sa.Column("started", sa.BigInteger),
        sa.Column("closed", sa.BigInteger),
        sa.Column("reminder", sa.BigInteger),
        sa.CheckConstraint("state IN ('pending','accepted','changes','revising','resubmitted','withdrawn','expired')", name="ck_geo_handoff_state"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_geo_handoff_rating"),
    )
    # All legacy release links have the same seven-day lifetime.
    op.execute("""
        INSERT INTO geo_handoffs (batch_id, digest, versions, label, state, created, expires)
        SELECT batch_id, digest, versions, label, 'pending', expires - 604800, expires
        FROM geo_client_releases
    """)


def downgrade():
    op.drop_table("geo_handoffs")
