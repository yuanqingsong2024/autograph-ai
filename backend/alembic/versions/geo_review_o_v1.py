"""Scope library items and store comments per named client grant."""

import sqlalchemy as sa
from alembic import op

revision = "geo_review_o_v1"
down_revision = "geo_editor_n_v1"
branch_labels = None
depends_on = None


def upgrade():
    # Existing shared entries were explicitly organization-wide. Zero preserves that contract.
    with op.batch_alter_table("geo_shared_items") as table:
        table.add_column(
            sa.Column("project_id", sa.Integer, nullable=False, server_default="0")
        )
        table.drop_constraint("uq_geo_library_label", type_="unique")
        table.create_unique_constraint(
            "uq_geo_scoped_label", ["org_id", "project_id", "kind", "label"]
        )
    op.create_table(
        "geo_client_annotations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "seat_id",
            sa.Integer,
            sa.ForeignKey("geo_client_seats.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("item", sa.Integer, nullable=False),
        sa.Column("line", sa.Integer, nullable=False),
        sa.Column("quote", sa.String(180), nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("created", sa.BigInteger, nullable=False),
        sa.Column("answer", sa.String(500)),
        sa.Column("answered", sa.BigInteger),
    )
    op.create_index(
        "ix_geo_client_annotations_seat_id", "geo_client_annotations", ["seat_id"]
    )


def downgrade():
    if (
        op.get_bind()
        .execute(
            sa.text("SELECT 1 FROM geo_shared_items WHERE project_id <> 0 LIMIT 1")
        )
        .first()
        or op.get_bind()
        .execute(sa.text("SELECT 1 FROM geo_client_annotations LIMIT 1"))
        .first()
    ):
        raise RuntimeError("存在项目私有素材或客户批注，请使用升级前备份在新库恢复")
    op.drop_table("geo_client_annotations")
    with op.batch_alter_table("geo_shared_items") as table:
        table.drop_constraint("uq_geo_scoped_label", type_="unique")
        table.drop_column("project_id")
        table.create_unique_constraint(
            "uq_geo_library_label", ["org_id", "kind", "label"]
        )
