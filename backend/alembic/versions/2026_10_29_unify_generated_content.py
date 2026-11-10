"""统一 generated_content → generated_contents（BUG-040）

按 docs/design/content-table-unification-2026-10-17.md 方案 A：
1. generated_contents 增加 legacy_content_id（幂等键）
2. 把单数表行复制进复数表（按 legacy_content_id 去重）
3. 用临时映射表重映射 publish_records / content_tag_relations 的 content_id
4. publish_records.content_id FK 改指 generated_contents.id
5. 单数表改名为 generated_content_legacy_20261017（只读备份，不删数据）

幂等：已改名 / 已有 legacy 列 / 已 remap 均可再跑。
downgrade 为 no-op（避免误删用户数据；回滚需按设计文档手动恢复）。

Revision ID: unify_generated_content_v1
Revises: p1b_saved_keywords_org_v1

合并语义（裁决 bug040-merge-裁决-2026-11-10 §1/§5）：
- down_revision 指向 develop 链唯一 head p1b_saved_keywords_org_v1（原 geo_mentions_sentiment_v1），
  避免派生第二个 head；revision id 与文件名不变。
- P1a 决策18 组织归属落统一表：generated_contents.organization_id 加列 + 导入时从单数表带过 +
  organization_members(最早 joined_at) 权威口径回填 NULL + ix_generated_contents_organization_id。
"""
from alembic import op
import sqlalchemy as sa

revision = "unify_generated_content_v1"
down_revision = "p1b_saved_keywords_org_v1"
branch_labels = None
depends_on = None

LEGACY = "generated_content_legacy_20261017"
NEW_FK = "fk_publish_records_content_id_generated_contents"
MAP = "_content_id_map_unify_v1"
ORG_INDEX = "ix_generated_contents_organization_id"


def _has(insp, name):
    return insp.has_table(name)


def _cols(insp, table):
    return {c["name"] for c in insp.get_columns(table)} if _has(insp, table) else set()


def _content_fks(insp, table="publish_records"):
    return [fk for fk in insp.get_foreign_keys(table) if fk.get("constrained_columns") == ["content_id"]]


def _ensure_org_column(bind):
    """加 organization_id 列（幂等；表不存在则跳过）。"""
    insp = sa.inspect(bind)
    if _has(insp, "generated_contents") and "organization_id" not in _cols(insp, "generated_contents"):
        op.add_column("generated_contents", sa.Column("organization_id", sa.Integer(), nullable=True))


def _backfill_org(bind, src):
    """存量 organization_id 回填（幂等：仅 NULL 行）+ 索引。

    两段口径：
    1. 按 legacy_content_id 从源表（单数表/备份表）带过 —— 覆盖「导入时源表无 org 列」的旧库；
    2. 权威口径 = organization_members 最早 joined_at（与 p1a_org_ownership_v1 完全一致），
       解析不出（已离开/从未入会）保持 NULL，不猜测、不回退用户级。
    """
    insp = sa.inspect(bind)
    if not _has(insp, "generated_contents"):
        return
    if src and _has(insp, src) and "organization_id" in _cols(insp, src):
        bind.execute(sa.text(f"""
            UPDATE generated_contents
            SET organization_id = (
                SELECT gc.organization_id FROM {src} gc
                WHERE gc.id = generated_contents.legacy_content_id
            )
            WHERE organization_id IS NULL
              AND legacy_content_id IS NOT NULL
              AND EXISTS (
                  SELECT 1 FROM {src} gc
                  WHERE gc.id = generated_contents.legacy_content_id
                    AND gc.organization_id IS NOT NULL
              )
        """))
    if _has(insp, "organization_members"):
        bind.execute(sa.text("""
            UPDATE generated_contents
            SET organization_id = (
                SELECT om.organization_id
                FROM organization_members om
                WHERE om.user_id = generated_contents.user_id
                ORDER BY om.joined_at ASC
                LIMIT 1
            )
            WHERE organization_id IS NULL
        """))
    insp = sa.inspect(bind)
    if ORG_INDEX not in {ix["name"] for ix in insp.get_indexes("generated_contents")}:
        op.create_index(ORG_INDEX, "generated_contents", ["organization_id"])


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    dialect = bind.dialect.name

    # 若单数表已改名且复数表存在，视为已完成（幂等）；仍补一次 org 列/回填（旧版迁移跑过的库）
    if _has(insp, LEGACY) and _has(insp, "generated_contents") and not _has(insp, "generated_content"):
        _ensure_org_column(bind)
        _backfill_org(bind, LEGACY)
        return
    if not _has(insp, "generated_contents"):
        return
    # 单数表不存在则无可合并
    if not _has(insp, "generated_content") and not _has(insp, LEGACY):
        return

    src = "generated_content" if _has(insp, "generated_content") else LEGACY

    # 1) legacy_content_id
    cols = _cols(insp, "generated_contents")
    if "legacy_content_id" not in cols:
        op.add_column("generated_contents", sa.Column("legacy_content_id", sa.Integer(), nullable=True))
        # 唯一索引（允许 NULL）
        try:
            op.create_index("ix_generated_contents_legacy_content_id", "generated_contents",
                            ["legacy_content_id"], unique=True)
        except Exception:
            pass

    # 1b) P1a 决策18：organization_id 落统一表（导入前先有列）
    _ensure_org_column(bind)
    src_org = "gc.organization_id" if "organization_id" in _cols(sa.inspect(bind), src) else "NULL"

    # 2) 复制数据（幂等：按 legacy_content_id）；组织归属随行带过
    bind.execute(sa.text(f"""
        INSERT INTO generated_contents (
            user_id, title, content, summary, tags, platform, content_type, style,
            status, source_data_ids, word_count, created_at, updated_at, is_deleted,
            legacy_content_id, organization_id
        )
        SELECT user_id, title, content, summary, tags, platform, content_type, style,
               status, source_data_ids, word_count, created_at, updated_at, 0, id, {src_org}
        FROM {src} gc
        WHERE NOT EXISTS (
            SELECT 1 FROM generated_contents x WHERE x.legacy_content_id = gc.id
        )
    """))

    # 3) 映射表（old_id = 单数表 id, new_id = 复数表 id）
    if not _has(sa.inspect(bind), MAP):
        op.create_table(
            MAP,
            sa.Column("old_id", sa.Integer(), primary_key=True),
            sa.Column("new_id", sa.Integer(), nullable=False),
            sa.Column("remapped", sa.Integer(), nullable=False, server_default="0"),
        )
    bind.execute(sa.text(f"""
        INSERT INTO {MAP} (old_id, new_id, remapped)
        SELECT legacy_content_id, id, 0 FROM generated_contents
        WHERE legacy_content_id IS NOT NULL
          AND legacy_content_id NOT IN (SELECT old_id FROM {MAP})
    """))

    # 3b) 重映射引用表：仅对仍等于 old_id 且 remapped=0 的行
    for table in ("publish_records", "content_tag_relations"):
        if not _has(sa.inspect(bind), table):
            continue
        tcols = _cols(sa.inspect(bind), table)
        if "content_id" not in tcols:
            continue
        # 先 drop FK（PG）以便更新 content_id
        if table == "publish_records" and dialect == "postgresql":
            for fk in _content_fks(sa.inspect(bind), table):
                if fk.get("name") and fk.get("referred_table") in ("generated_content", LEGACY):
                    op.execute(f'ALTER TABLE {table} DROP CONSTRAINT "{fk["name"]}"')
        bind.execute(sa.text(f"""
            UPDATE {table}
            SET content_id = (
                SELECT new_id FROM {MAP} m WHERE m.old_id = {table}.content_id
            )
            WHERE content_id IN (SELECT old_id FROM {MAP} WHERE remapped = 0)
              AND EXISTS (SELECT 1 FROM {MAP} m WHERE m.old_id = {table}.content_id)
        """))

    bind.execute(sa.text(f"UPDATE {MAP} SET remapped = 1 WHERE remapped = 0"))

    # 4) publish_records FK → generated_contents
    insp = sa.inspect(bind)
    if _has(insp, "publish_records"):
        fks = _content_fks(insp, "publish_records")
        already = any(fk.get("referred_table") == "generated_contents" for fk in fks)
        if dialect == "postgresql":
            for fk in fks:
                if fk.get("referred_table") != "generated_contents" and fk.get("name"):
                    op.execute(f'ALTER TABLE publish_records DROP CONSTRAINT "{fk["name"]}"')
            if not already:
                # 清掉无法映射的孤儿 content_id，再加 FK NOT VALID
                bind.execute(sa.text("""
                    UPDATE publish_records SET content_id = NULL
                    WHERE content_id IS NOT NULL
                      AND content_id NOT IN (SELECT id FROM generated_contents)
                """))
                op.execute(
                    f'ALTER TABLE publish_records ADD CONSTRAINT "{NEW_FK}" '
                    "FOREIGN KEY (content_id) REFERENCES generated_contents (id) NOT VALID"
                )
        elif dialect == "sqlite" and not already:
            indexes = insp.get_indexes("publish_records")
            meta = sa.MetaData()
            old = sa.Table("publish_records", meta, autoload_with=bind)
            cols = [c.copy() for c in old.columns]
            other_fks = [
                sa.ForeignKeyConstraint(
                    fk["constrained_columns"],
                    [f'{fk["referred_table"]}.{r}' for r in fk["referred_columns"]],
                )
                for fk in insp.get_foreign_keys("publish_records")
                if fk.get("constrained_columns") != ["content_id"]
            ]
            new_table = sa.Table(
                "publish_records", sa.MetaData(), *cols, *other_fks,
                sa.ForeignKeyConstraint(["content_id"], ["generated_contents.id"], name=NEW_FK),
            )
            with op.batch_alter_table("publish_records", copy_from=new_table, recreate="always"):
                pass
            existing = {i["name"] for i in sa.inspect(bind).get_indexes("publish_records")}
            for idx in indexes:
                if idx["name"] and idx["name"] not in existing:
                    op.create_index(idx["name"], "publish_records", idx["column_names"],
                                    unique=bool(idx.get("unique")))

    # 5) 改名单数表为备份名
    insp = sa.inspect(bind)
    if _has(insp, "generated_content") and not _has(insp, LEGACY):
        # PG：先 drop 仍指向它的 FK（publish_records 已处理；document_versions 已指向复数）
        if dialect == "postgresql":
            rows = bind.execute(sa.text("""
                SELECT conrelid::regclass::text AS tbl, conname
                FROM pg_constraint
                WHERE contype = 'f' AND confrelid = 'generated_content'::regclass
            """)).fetchall()
            for tbl, conname in rows:
                op.execute(f'ALTER TABLE {tbl} DROP CONSTRAINT "{conname}"')
        op.rename_table("generated_content", LEGACY)

    # 6) P1a 决策18 收尾：NULL 行回填（members 最早 joined_at 权威口径）+ 组织索引
    _backfill_org(bind, LEGACY)


def downgrade() -> None:
    # 有意 no-op：回滚需按设计文档手动把备份表改回并按映射表还原 content_id
    pass
