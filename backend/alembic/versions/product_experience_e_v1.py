"""Persist signed-in feedback independently from customer content."""
import sqlalchemy as sa
from alembic import op

revision = "product_experience_e_v1"
down_revision = "geo_rights_d_v2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "product_feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("rating", sa.Integer()),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "request_id", name="uq_product_feedback_request"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_product_feedback_rating"),
    )


def downgrade():
    op.drop_table("product_feedback")
