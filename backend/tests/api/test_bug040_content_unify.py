"""BUG-040：generated_content → generated_contents 合并迁移 + 端点使用统一表。

在临时库上：升级到合并前 revision → 两表灌数据 → upgrade head → 校验数据/外键/端点。
SQLite 与 PG（AG_TEST_DATABASE_URL）均覆盖。
"""
from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[2]
PRE_HEAD = "geo_mentions_sentiment_v1"
LEGACY = "generated_content_legacy_20261017"
PG_URL = os.environ.get("AG_TEST_DATABASE_URL", "").strip()


def _alembic(url: str, db_type: str):
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    return cfg


class _Env:
    """临时改 alembic/env.py 读取的环境变量，退出时恢复，避免污染会话级测试库。"""
    def __init__(self, **kw):
        self.kw = kw
        self.old = {}
    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = os.environ.get(k)
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return self
    def __exit__(self, *a):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _engine(url: str):
    return sa.create_engine(url)


def _seed_both_tables(eng):
    """在合并前 revision 的库里灌单数+复数表数据。"""
    with eng.begin() as c:
        # user
        c.execute(sa.text(
            "INSERT INTO users (id, username, email, password_hash, created_at, updated_at) "
            "VALUES (1, 'unify1', 'u1@example.com', 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        if eng.dialect.name == "postgresql":
            c.execute(sa.text("SELECT setval(pg_get_serial_sequence('users','id'), 1)"))
        # singular row (content management / publish world)
        c.execute(sa.text(
            "INSERT INTO generated_content (id, user_id, title, content, platform, status, word_count, created_at, updated_at) "
            "VALUES (101, 1, 'legacy-title', 'legacy-body', 'zhihu', 'published', 11, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        # plural row (AI generation world) — different id space
        c.execute(sa.text(
            "INSERT INTO generated_contents (id, user_id, title, content, status, word_count, is_deleted, created_at, updated_at) "
            "VALUES (201, 1, 'ai-title', 'ai-body', 'completed', 22, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        if eng.dialect.name == "postgresql":
            c.execute(sa.text("SELECT setval(pg_get_serial_sequence('generated_contents','id'), 300)"))
            c.execute(sa.text("SELECT setval(pg_get_serial_sequence('generated_content','id'), 200)"))
        # publish + tag pointing at singular id 101
        c.execute(sa.text(
            "INSERT INTO publish_records (user_id, content_id, platform, status, created_at) "
            "VALUES (1, 101, 'zhihu', 'success', CURRENT_TIMESTAMP)"
        ))
        c.execute(sa.text(
            "INSERT INTO content_tags (id, user_id, name, color, created_at) "
            "VALUES (1, 1, 't-unify', '#000', CURRENT_TIMESTAMP)"
        ))
        c.execute(sa.text(
            "INSERT INTO content_tag_relations (content_id, tag_id, created_at) "
            "VALUES (101, 1, CURRENT_TIMESTAMP)"
        ))


def _run_merge(url: str, db_type: str):
    cfg = _alembic(url, db_type)
    if db_type == "postgresql":
        env = _Env(DATABASE_TYPE="postgresql", DATABASE_URL=url, SQLITE_DATABASE_FILE=None)
    else:
        env = _Env(DATABASE_TYPE="sqlite", SQLITE_DATABASE_FILE=url.replace("sqlite:///", ""), DATABASE_URL=None)
    with env:
        command.upgrade(cfg, PRE_HEAD)
        eng = _engine(url)
        _seed_both_tables(eng)
        command.upgrade(cfg, "head")
    return eng


def test_migration_merges_and_remaps_sqlite():
    d = tempfile.mkdtemp(prefix="unify-")
    path = f"{d}/u.db"
    url = f"sqlite:///{path}"
    eng = _run_merge(url, "sqlite")
    insp = sa.inspect(eng)
    assert not insp.has_table("generated_content")
    assert insp.has_table(LEGACY)
    assert insp.has_table("generated_contents")
    cols = {c["name"] for c in insp.get_columns("generated_contents")}
    assert "legacy_content_id" in cols
    with eng.connect() as c:
        n = c.execute(sa.text("SELECT COUNT(*) FROM generated_contents")).scalar()
        assert n == 2  # 201 + copied 101
        row = c.execute(sa.text(
            "SELECT id, title, legacy_content_id FROM generated_contents WHERE legacy_content_id = 101"
        )).mappings().first()
        assert row and row["title"] == "legacy-title"
        new_id = row["id"]
        pr = c.execute(sa.text("SELECT content_id FROM publish_records")).scalar()
        assert pr == new_id
        tag = c.execute(sa.text("SELECT content_id FROM content_tag_relations")).scalar()
        assert tag == new_id
        # legacy backup still has original row
        assert c.execute(sa.text(f"SELECT title FROM {LEGACY} WHERE id = 101")).scalar() == "legacy-title"
    eng.dispose()


@pytest.mark.skipif(not PG_URL, reason="AG_TEST_DATABASE_URL not set")
def test_migration_merges_and_remaps_pg():
    # Use a dedicated DB so we don't fight the session-scoped test DB
    admin = sa.create_engine(PG_URL.rsplit("/", 1)[0] + "/postgres", isolation_level="AUTOCOMMIT")
    db = f"ag_unify_{uuid.uuid4().hex[:8]}"
    with admin.connect() as c:
        c.execute(sa.text(f'DROP DATABASE IF EXISTS "{db}"'))
        c.execute(sa.text(f'CREATE DATABASE "{db}"'))
    admin.dispose()
    url = PG_URL.rsplit("/", 1)[0] + f"/{db}"
    try:
        eng = _run_merge(url, "postgresql")
        insp = sa.inspect(eng)
        assert not insp.has_table("generated_content")
        assert insp.has_table(LEGACY)
        with eng.connect() as c:
            assert c.execute(sa.text("SELECT COUNT(*) FROM generated_contents")).scalar() == 2
            new_id = c.execute(sa.text(
                "SELECT id FROM generated_contents WHERE legacy_content_id = 101"
            )).scalar()
            assert c.execute(sa.text("SELECT content_id FROM publish_records")).scalar() == new_id
            # FK points at generated_contents
            fk = c.execute(sa.text(
                "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                "WHERE conrelid = 'publish_records'::regclass AND contype = 'f' "
                "AND conname LIKE '%content_id%'"
            )).scalar()
            assert fk and "generated_contents" in fk
        eng.dispose()
    finally:
        admin = sa.create_engine(PG_URL.rsplit("/", 1)[0] + "/postgres", isolation_level="AUTOCOMMIT")
        with admin.connect() as c:
            c.execute(sa.text(f'DROP DATABASE IF EXISTS "{db}"'))
        admin.dispose()


def test_endpoints_use_unified_table(client, app):
    """合并后：内容列表 / AI 列表 / 标签 / 发布读统计 都走 generated_contents。"""
    from backend.core.database_config import db_manager
    from backend.middleware.auth_middleware import get_current_user
    from ._seed import ensure_user

    uid = ensure_user(1)

    async def _u():
        return {"id": uid, "role": "admin", "tenant_id": 1, "username": "unify"}
    app.dependency_overrides[get_current_user] = _u

    a = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, platform, status, word_count, is_deleted, created_at, updated_at) "
        "VALUES (?, 'ua', 'ca', 'zhihu', 'published', 5, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])
    b = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, content_type, status, word_count, is_deleted, created_at, updated_at) "
        "VALUES (?, 'ub', 'cb', 'article', 'completed', 7, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])
    db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, word_count, is_deleted, created_at, updated_at) "
        "VALUES (?, 'gone', 'x', 'draft', 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])

    r = client.get("/api/v1/content/list", params={"keyword": "ua"})
    assert r.status_code == 200, r.text
    ids = {i["id"] for i in r.json()["data"]["items"]}
    assert a in ids and b not in ids  # keyword filter

    r = client.get("/api/v1/ai-generation/getList")
    assert r.status_code == 200
    ai_ids = {i["id"] for i in r.json()["data"]["items"]}
    assert {a, b} <= ai_ids and "gone" not in [i["title"] for i in r.json()["data"]["items"]]

    st = client.get("/api/v1/ai-generation/stats").json()["data"]
    assert st["total"] == r.json()["data"]["total"]

    tag = client.post("/api/v1/content/tags", params={"name": f"tu-{uuid.uuid4().hex[:6]}"}).json()["data"]["id"]
    assert client.put(f"/api/v1/content/contents/{a}/tags", params={"tag_ids": [tag]}).status_code == 200

    db_manager.execute_update(
        "INSERT INTO publish_records (user_id, content_id, platform, status, created_at) "
        "VALUES (?, ?, 'zhihu', 'success', CURRENT_TIMESTAMP)", [uid, a])
    ov = client.get("/api/v1/statistics/overview").json()["data"]
    assert ov["content_generation"]["total"] >= 2
    assert ov["publishing"]["successful"] >= 1
    ct = client.get("/api/v1/statistics/content").json()["data"]
    assert ct["by_platform"].get("zhihu", 0) >= 1
