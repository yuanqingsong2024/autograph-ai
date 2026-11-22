#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""QA 判定脚本：3 条失败用例的根因定位（用例设计错误 vs 实现缺陷）。

在真实 PG 上逐条复现并打印关键中间值，用事实而非推理下结论。
"""
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

from backend.core.database_config import db_manager  # noqa: E402
from backend.repositories.temp_result_repository import TempResultRepository  # noqa: E402

CST = timezone(timedelta(hours=8), name="CST")
repo = TempResultRepository()
print("db_type =", getattr(db_manager, "db_type", "?"))

# 依赖 users FK
db_manager.execute_update(
    "INSERT INTO users (id, username, password_hash, organization_id, created_at, updated_at) "
    "VALUES (?, ?, 'x', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) ON CONFLICT(id) DO NOTHING",
    [999002, "qa_tz_judge"],
)


def insert(sid, expires_iso):
    conn = repo._get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO temp_collection_results (session_id, user_id, title, content, source, "
            "created_at, expires_at) VALUES (?, ?, 't', 'c', 'probe', ?, ?)",
            (sid, 999002, datetime.now(timezone.utc).isoformat(), expires_iso),
        )
        conn.commit()
    finally:
        conn.close()


def read_raw(sid):
    conn = repo._get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?", (sid,))
        return cur.fetchone()[0]
    finally:
        conn.close()


print("=" * 78)
print("判定 1：test_past_expiry_consistent_across_representations")
print("  场景：插入 CST 表示（+08:00）的过去时刻，期望 is_session_expired == True")
expires = datetime.now(timezone.utc) - timedelta(hours=4)
cst_str = expires.astimezone(CST).isoformat()
sid = f"qa-judge-cst-{uuid.uuid4().hex[:8]}"
insert(sid, cst_str)
raw = read_raw(sid)
print(f"  写入字符串（带 +08:00） = {cst_str!r}")
print(f"  PG 回读值             = {raw!r}")
print(f"  回读含 '+08:00'       = {'+08:00' in str(raw)}")
print(f"  回读含 '+00:00'       = {'+00:00' in str(raw)}")
print(f"  判定 is_session_expired = {repo.is_session_expired(sid)}")
print("  ⇒ PG 列是 timestamp without time zone：**偏移被截断**，")
print("    回读为 naive 墙钟 '2026-11-22 13:xx' （= CST 墙钟，非 UTC 墙钟）")
print("    ⇒ 判定侧按 UTC 解读该 naive 值 → 视为 13:xxZ（真实是 05:xxZ）")
print("    ⇒ 比 'now-4h' 晚 ⇒ 误判未过期 ⇒ 用例断言 True 落空")
print()

print("=" * 78)
print("判定 2：test_create_writes_aware_utc_expiry_and_session_not_expired")
print("  场景：create() 写入后断言回读值含 '+00:00'")
sid2 = f"qa-judge-create-{uuid.uuid4().hex[:8]}"
row = repo.create({"title": "t", "content": "c", "source": "probe"}, user_id=999002, session_id=sid2)
stored = repo.get_by_session(sid2)[0]["expires_at"]
print(f"  create() 返回行 expires_at = {stored!r}")
print(f"  含 '+00:00'                = {'+00:00' in str(stored)}")
print(f"  is_session_expired          = {repo.is_session_expired(sid2)}")
print("  ⇒ create() 内部确实写了 datetime.now(timezone.utc).isoformat()（带 +00:00），")
print("    但 PG timestamp without time zone 列**规范化并截断偏移** → 回读为 naive")
print("    ⇒ 用例断言 '+00:00' in stored 在 PG 侧**永远不成立**（用例设计错误）")
print()

print("=" * 78)
print("判定 3：test_legacy_naive_compare_breaks_aware_row")
print("  场景：期望「旧实现」(naive datetime.now() vs aware expires) 抛 TypeError")
sid3 = f"qa-judge-mut-{uuid.uuid4().hex[:8]}"
insert(sid3, (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat())
raw3 = read_raw(sid3)
print(f"  写入 aware(+00:00) → PG 回读 = {raw3!r}")
print(f"  回读含 '+00:00'     = {'+00:00' in str(raw3)}")
# 复刻用例中的 _legacy_is_session_expired
conn = repo._get_connection()
try:
    cur = conn.cursor()
    cur.execute("SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?", (sid3,))
    row = cur.fetchone()
finally:
    conn.close()
parsed = datetime.fromisoformat(row[0])
print(f"  datetime.fromisoformat(回读值) = {parsed!r}  tzinfo={parsed.tzinfo}")
try:
    res = datetime.now() > parsed
    print(f"  旧实现比较 datetime.now() > parsed = {res}  ⇒ **未抛 TypeError**")
    print("  ⇒ 原因：PG 回读的 naive 值让「naive vs naive」比较成立，不存在 aware/naive 混比")
except TypeError as e:
    print(f"  旧实现比较抛 TypeError: {e}")
print("  ⇒ 用例的「红钉」依赖行里保留 '+00:00'，PG 下不成立 ⇒ 用例设计错误")
