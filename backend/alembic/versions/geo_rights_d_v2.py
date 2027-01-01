"""GEO client delivery: report identities, scoped keys and draft manifests."""
import sqlalchemy as sa
from alembic import op

revision = "geo_rights_d_v2"
down_revision = "geo_pilot_d_v1"
branch_labels = None
depends_on = None


def scope():
    return [
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("campaign_id", sa.Integer(), nullable=False, index=True),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
    ]


def upgrade():
    for table in ("geo_campaigns", "geo_report_jobs"):
        op.add_column(table, sa.Column("report_branding", sa.JSON()))
    op.create_table(
        "geo_client_keys", *scope(),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False, unique=True),
        sa.Column("can_generate", sa.Boolean(), nullable=False),
        sa.Column("expires", sa.BigInteger(), nullable=False),
        sa.Column("revoked", sa.BigInteger()), sa.Column("last_used", sa.BigInteger()),
        sa.Column("window", sa.BigInteger(), nullable=False),
        sa.Column("calls", sa.Integer(), nullable=False),
    )
    op.create_table(
        "geo_draft_batches", *scope(),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("job_ids", sa.JSON(), nullable=False),
        sa.Column("created", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("campaign_id", "request_id", name="uq_geo_draft_request"),
    )


def downgrade():
    op.drop_table("geo_draft_batches")
    op.drop_table("geo_client_keys")
    for table in ("geo_campaigns", "geo_report_jobs"):
        op.drop_column(table, "report_branding")
