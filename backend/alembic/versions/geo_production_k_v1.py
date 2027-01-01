"""Bound the dashboard cursor scan to the current tenant and owner."""

from alembic import op

revision = "geo_production_k_v1"
down_revision = "geo_studio_i_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_geo_batch_owner_page", "geo_draft_batches", ["user_id", "org_id", "id"]
    )


def downgrade():
    op.drop_index("ix_geo_batch_owner_page", table_name="geo_draft_batches")
