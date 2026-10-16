"""document_versions.content_id 外键改指 generated_contents.id（QA R5 BUG-033）

保存草稿版本的接口校验的是 generated_contents，但外键指向 generated_content，导致插入失败。
- PostgreSQL：删除指向 generated_content 的外键，新建指向 generated_contents 的外键（NOT VALID，
  不因历史脏数据失败，只约束新写入）；
- SQLite：batch 重建表替换外键（SQLite 默认不强制外键，数据原样保留）。
幂等；downgrade 为 no-op（避免重新引入错误外键）。

Revision ID: document_versions_fk_v1
Revises: raw_sql_schema_sweep_v1
"""
from alembic import op
import sqlalchemy as sa

revision = "document_versions_fk_v1"
down_revision = "raw_sql_schema_sweep_v1"
branch_labels = None
depends_on = None

NEW_FK = "fk_document_versions_content_id_generated_contents"


def _content_fks(insp):
    return [fk for fk in insp.get_foreign_keys("document_versions") if fk.get("constrained_columns") == ["content_id"]]


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("document_versions") or not insp.has_table("generated_contents"):
        return
    fks = _content_fks(insp)
    if any(fk.get("referred_table") == "generated_contents" for fk in fks) and \
            not any(fk.get("referred_table") == "generated_content" for fk in fks):
        return
    if bind.dialect.name == "postgresql":
        for fk in fks:
            if fk.get("referred_table") != "generated_contents" and fk.get("name"):
                op.execute(f'ALTER TABLE document_versions DROP CONSTRAINT "{fk["name"]}"')
        if not any(fk.get("referred_table") == "generated_contents" for fk in fks):
            op.execute(
                f'ALTER TABLE document_versions ADD CONSTRAINT "{NEW_FK}" '
                "FOREIGN KEY (content_id) REFERENCES generated_contents (id) NOT VALID"
            )
        return
    # SQLite：反射后以新外键重建表（未命名外键无法 drop，用 reflect + 覆盖 table_args）
    indexes = insp.get_indexes("document_versions")
    meta = sa.MetaData()
    old = sa.Table("document_versions", meta, autoload_with=bind)
    cols = [c.copy() for c in old.columns]
    other_fks = [
        sa.ForeignKeyConstraint(fk["constrained_columns"], [f'{fk["referred_table"]}.{r}' for r in fk["referred_columns"]])
        for fk in insp.get_foreign_keys("document_versions") if fk.get("constrained_columns") != ["content_id"]
    ]
    new_table = sa.Table(
        "document_versions", sa.MetaData(), *cols, *other_fks,
        sa.ForeignKeyConstraint(["content_id"], ["generated_contents.id"], name=NEW_FK),
    )
    with op.batch_alter_table("document_versions", copy_from=new_table, recreate="always"):
        pass
    existing = {i["name"] for i in sa.inspect(bind).get_indexes("document_versions")}
    for idx in indexes:
        if idx["name"] not in existing:
            op.create_index(idx["name"], "document_versions", idx["column_names"], unique=bool(idx.get("unique")))


def downgrade() -> None:
    pass
