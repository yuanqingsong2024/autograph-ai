#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：is_session_expired 的**读写不对称**与进程 TZ 无关性。

验收项要求：
- 分别在真实 PG 与 SQLite 各构造一条记录，验证：
  ① PG 回读值形态；② SQLite 回读值形态；
  ③ 两者在**同一断言**下都判定为「未过期」/「已过期」；
  ④ 进程 TZ 设为 Asia/Shanghai 与 UTC 两次，判定结果必须一致。

用法：
  python probe_tz_rw_asymmetry.py pg
  python probe_tz_rw_asymmetry.py sqlite
"""
import os
import sqlite3
import sys
import tempfile
import uuid
from datetime import datetime, timedelta, timezone

MODE = sys.argv[1] if len(sys.argv) > 1 else "pg"

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

CST = timezone(timedelta(hours=8), name="CST")
import time  # noqa: E402

print(f"### MODE={MODE}  进程 TZ 环境变量={os.environ.get('TZ')!r}  time.tzname={time.tzname}")


def now_utc():
    return datetime.now(timezone.utc)


def run_sqlite():
    """在临时 SQLite 库上构造记录并判定（走应用真实 compat_db 路径）。"""
    from backend.core import compat_db
    from backend.repositories.temp_result_repository import TempResultRepository

    tmpdir = tempfile.mkdtemp(prefix="qa_tz_sqlite_")
    db_path = os.path.join(tmpdir, "tz_probe.db")
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE temp_collection_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            content TEXT,
            source TEXT,
            source_url TEXT,
            author TEXT,
            images TEXT,
            featured_image TEXT,
            metadata TEXT,
            created_at DATETIME,
            expires_at DATETIME
        );
        """
    )
    conn.commit()
    conn.close()

    repo = TempResultRepository(db_path=db_path)

    def _get_connection():
        return compat_db.connect(db_path)

    def insert(sid, expires_iso):
        c = _get_connection()
        try:
            cur = c.cursor()
            cur.execute(
                "INSERT INTO temp_collection_results (session_id, user_id, title, content, source, "
                "created_at, expires_at) VALUES (?, ?, 't', 'c', 'probe', ?, ?)",
                (sid, 1, now_utc().isoformat(), expires_iso),
            )
            c.commit()
        finally:
            c.close()

    def read_raw(sid):
        c = _get_connection()
        try:
            cur = c.cursor()
            cur.execute(
                "SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?", (sid,)
            )
            return cur.fetchone()[0]
        finally:
            c.close()

    # ① 写入侧（修复后的 create() 用的就是 isoformat() 字符串）
    sid = f"qa-tz-sqlite-{uuid.uuid4().hex[:8]}"
    expires = now_utc() + timedelta(hours=4)
    insert(sid, expires.isoformat())
    raw = read_raw(sid)
    print(f"[SQLite] 写入 isoformat 字符串 = {expires.isoformat()!r}")
    print(f"[SQLite] 回读 expires_at      = {raw!r}  (类型 {type(raw).__name__})")
    print(f"[SQLite] 含 '+00:00'         = {'+00:00' in str(raw)}")
    print(f"[SQLite] is_session_expired(未来4h) = {repo.is_session_expired(sid)}  (期望 False)")

    # 已过期的一条
    sid2 = f"qa-tz-sqlite-past-{uuid.uuid4().hex[:8]}"
    insert(sid2, (now_utc() - timedelta(hours=4)).isoformat())
    print(f"[SQLite] is_session_expired(过去4h) = {repo.is_session_expired(sid2)}  (期望 True)")

    # naive-UTC 形态（PG 回读形态）
    sid3 = f"qa-tz-sqlite-naive-{uuid.uuid4().hex[:8]}"
    insert(sid3, (now_utc() + timedelta(hours=4)).replace(tzinfo=None).isoformat())
    print(f"[SQLite] is_session_expired(naive-UTC 未来4h) = {repo.is_session_expired(sid3)}  (期望 False)")


def run_pg():
    """真实 PG：走应用的 TempResultRepository（compat_db → SQLAlchemy → PG）。"""
    from backend.repositories.temp_result_repository import TempResultRepository
    from backend.core.database_config import db_manager

    print(f"[PG] db_manager.db_type = {getattr(db_manager, 'db_type', '?')}")
    repo = TempResultRepository()

    # 依赖 users 行（FK）
    try:
        db_manager.execute_update(
            "INSERT INTO users (id, username, password_hash, organization_id, created_at, updated_at) "
            "VALUES (?, ?, 'x', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
            "ON CONFLICT(id) DO NOTHING",
            [999001, "qa_tz_probe"],
        )
    except Exception as e:  # noqa: BLE001
        print("[PG] ensure user failed:", e)

    def insert(sid, expires_iso):
        conn = repo._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO temp_collection_results (session_id, user_id, title, content, source, "
                "created_at, expires_at) VALUES (?, ?, 't', 'c', 'probe', ?, ?)",
                (sid, 999001, now_utc().isoformat(), expires_iso),
            )
            conn.commit()
        finally:
            conn.close()

    def read_raw(sid):
        conn = repo._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?", (sid,)
            )
            return cur.fetchone()[0]
        finally:
            conn.close()

    # ① 用仓库自身的 create() 写入（修复后的写入路径）
    sid_create = f"qa-tz-pg-create-{uuid.uuid4().hex[:8]}"
    repo.create({"title": "t", "content": "c", "source": "probe"}, user_id=999001, session_id=sid_create)
    raw_create = read_raw(sid_create)
    print(f"[PG] create() 写入后回读 expires_at = {raw_create!r}  (类型 {type(raw_create).__name__})")
    print(f"[PG] 含 '+00:00' = {'+00:00' in str(raw_create)}")
    print(f"[PG] is_session_expired(create 未来24h) = {repo.is_session_expired(sid_create)}  (期望 False)")

    # ② 未来 4h
    sid_f = f"qa-tz-pg-fut-{uuid.uuid4().hex[:8]}"
    insert(sid_f, (now_utc() + timedelta(hours=4)).isoformat())
    raw_f = read_raw(sid_f)
    print(f"[PG] 写入 aware(+00:00) 回读 = {raw_f!r}  含'+00:00'={'+00:00' in str(raw_f)}")
    print(f"[PG] is_session_expired(未来4h) = {repo.is_session_expired(sid_f)}  (期望 False)")

    # ③ 过去 4h
    sid_p = f"qa-tz-pg-past-{uuid.uuid4().hex[:8]}"
    insert(sid_p, (now_utc() - timedelta(hours=4)).isoformat())
    raw_p = read_raw(sid_p)
    print(f"[PG] 写入 aware(+00:00) 回读 = {raw_p!r}  含'+00:00'={'+00:00' in str(raw_p)}")
    print(f"[PG] is_session_expired(过去4h) = {repo.is_session_expired(sid_p)}  (期望 True)")

    # ④ naive-UTC 形态（PG 回读形态）
    sid_n = f"qa-tz-pg-naive-{uuid.uuid4().hex[:8]}"
    insert(sid_n, (now_utc() + timedelta(hours=4)).replace(tzinfo=None).isoformat())
    raw_n = read_raw(sid_n)
    print(f"[PG] 写入 naive 回读 = {raw_n!r}  含'+00:00'={'+00:00' in str(raw_n)}")
    print(f"[PG] is_session_expired(naive 未来4h) = {repo.is_session_expired(sid_n)}  (期望 False)")

    # ⑤ 存量行（旧实现写的 CST 本地墙钟）
    sid_legacy = f"qa-tz-pg-legacy-{uuid.uuid4().hex[:8]}"
    legacy_cst_wall = (now_utc() + timedelta(hours=2)).astimezone(CST).replace(tzinfo=None)
    insert(sid_legacy, legacy_cst_wall.isoformat())
    raw_l = read_raw(sid_legacy)
    print(f"[PG] 存量行（旧实现 CST 墙钟，真实时刻 = 未来2h）写入 {legacy_cst_wall.isoformat()!r}")
    print(f"[PG]   回读 = {raw_l!r}")
    print(f"[PG]   is_session_expired = {repo.is_session_expired(sid_legacy)}  "
          f"(若为 False ⇒ 存量行被误判未过期，窗口 = CST墙钟与UTC墙钟之差 8h)")


if MODE == "pg":
    run_pg()
else:
    run_sqlite()
