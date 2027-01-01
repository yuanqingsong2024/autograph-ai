"""Shared topic/media library and private recovery copies."""

import sqlalchemy as sa
from alembic import op

revision = "geo_editor_n_v1"
down_revision = "geo_production_k_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "geo_shared_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("org_id", sa.Integer, nullable=False),
        sa.Column("user_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("label", sa.String(100), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.UniqueConstraint("org_id", "kind", "label", name="uq_geo_library_label"),
    )
    op.create_table(
        "geo_editor_buffers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "version_id",
            sa.Integer,
            sa.ForeignKey("geo_asset_versions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("serial", sa.Integer, nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
    )


def downgrade():
    op.drop_table("geo_editor_buffers")
    op.drop_table("geo_shared_items")
