"""Scoped editorial collaboration and approved releases."""
from alembic import op
import sqlalchemy as sa

revision = "geo_workspace_g_v1"
down_revision = "geo_operations_f_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "geo_review_tasks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("version_id", sa.Integer, sa.ForeignKey("geo_asset_versions.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL"), index=True),
        sa.Column("decided_by", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
    )
    op.create_table(
        "geo_review_comments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("task_id", sa.Integer, sa.ForeignKey("geo_review_tasks.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("author_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("created", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "geo_client_releases",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("batch_id", sa.Integer, sa.ForeignKey("geo_draft_batches.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("digest", sa.String(64), nullable=False, unique=True),
        sa.Column("versions", sa.JSON, nullable=False),
        sa.Column("label", sa.String(100), nullable=False),
        sa.Column("expires", sa.BigInteger, nullable=False),
    )


def downgrade():
    op.drop_table("geo_client_releases")
    op.drop_table("geo_review_comments")
    op.drop_table("geo_review_tasks")
