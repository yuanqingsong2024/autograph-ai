#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-COLLECT-TZ-01 缺陷 B 回归测试：temp_result_repository 过期判定必须时区无关。

缺陷根因（backend/repositories/temp_result_repository.py 旧代码）：
- 写入 `expires_at = datetime.now() + timedelta(hours=24)`（进程本地 naive 墙钟，isoformat 无偏移）
- 判定 `datetime.now() > datetime.fromisoformat(row[0])`（进程本地 naive 比较）
- PG 列 `timestamp without time zone` 回读截断偏移（naive），墙钟为 UTC
  （PG 会话时区被 core/db_timezone.py 强制 UTC；SQLite CURRENT_TIMESTAMP 亦 UTC 语义）
⇒ 判定结果依赖进程时区：CST 进程读 UTC 墙钟 → **提前 8 小时误判过期**；
   UTC 进程读 CST 墙钟 → **晚 8 小时漏判过期**。SQLite 同进程写读自洽 → 开发不暴露。

修复：
- 写入统一 `datetime.now(timezone.utc)`（isoformat 带 +00:00）
- 判定统一 UTC：读侧 naive → `replace(tzinfo=timezone.utc)`（PG 无时区列回读必需），
  比较基准 `datetime.now(timezone.utc)`。

鉴别力（变异）自证：
- test_legacy_naive_compare_breaks_aware_row : 修复后写入行（带 +00:00）交给旧实现 →
  naive vs aware 比较 TypeError（红钉：修复改变了存储格式，旧逻辑必崩）
- test_legacy_no_tzinfo_fallback_breaks_naive_row : 读侧只改 now(UTC) 但不去掉 naive 兜底 →
  naive vs aware TypeError（红钉：tzinfo is None 兜底分支必需，编排方取证点）
- 主用例：UTC 表示 / CST 表示 / naive-UTC 表示 三形态对同一绝对时刻判定一致（绿）
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from backend.core import compat_db
from backend.repositories.temp_result_repository import TempResultRepository

CST = timezone(timedelta(hours=8), name="CST")


@pytest.fixture
def repo():
    """基于 conftest 临时库的 repository；每个用例独立 session 前缀便于清理。"""
    r = TempResultRepository()
    yield r
    # 清理本会话前缀（并发安全：仅删本用例前缀）
    prefix = getattr(r, "_test_prefix", None)
    if prefix:
        conn = r._get_connection()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM temp_collection_results WHERE session_id LIKE ?", (prefix + "%",))
            conn.commit()
        finally:
            conn.close()


def _fresh_sid(repo, label: str) -> str:
    sid = f"tztest-{label}-{uuid.uuid4().hex[:10]}"
    repo._test_prefix = sid.rsplit("-", 1)[0]
    return sid


def _insert_expiry(repo, sid: str, expires_iso: str):
    """直插一条仅含过期时间的临时记录（user_id 用 1，FK 放行；测试库有 users 表）。"""
    conn = repo._get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO temp_collection_results
                (session_id, user_id, title, content, source, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (sid, 1, "tz-probe", "probe", "probe", datetime.now(timezone.utc).isoformat(), expires_iso),
        )
        conn.commit()
    finally:
        conn.close()


def _legacy_is_session_expired(repo, sid: str) -> bool:
    """精确复刻旧实现：datetime.now()（naive 进程本地）与 naive 解析值比较。"""
    conn = repo._get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?",
            (sid,),
        )
        row = cur.fetchone()
    finally:
        conn.close()
    if not row or not row[0]:
        return True
    expires_at = datetime.fromisoformat(row[0])
    return datetime.now() > expires_at


# =============================================================================
# 主用例：同绝对时刻的不同表示，判定必须一致
# =============================================================================

class TestTimeZoneAgnosticExpiry:
    def test_future_expiry_consistent_across_representations(self, repo):
        """未来 4h 过期的会话：UTC 表示 / CST 表示 / naive-UTC 表示 → 全部判定未过期。"""
        now_utc = datetime.now(timezone.utc)
        expires = now_utc + timedelta(hours=4)  # 绝对时刻：未来 4 小时

        sid_utc = _fresh_sid(repo, "future-utc")
        sid_cst = _fresh_sid(repo, "future-cst")
        sid_naive = _fresh_sid(repo, "future-naive")

        _insert_expiry(repo, sid_utc, expires.isoformat())                    # ...+00:00（aware）
        _insert_expiry(repo, sid_cst, expires.astimezone(CST).isoformat())    # ...+08:00（aware，同刻）
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())  # naive（PG 回读形态）

        assert repo.is_session_expired(sid_utc) is False
        assert repo.is_session_expired(sid_cst) is False
        assert repo.is_session_expired(sid_naive) is False

    def test_past_expiry_consistent_across_representations(self, repo):
        """过去 4h 已过期：UTC 表示 / CST 表示 / naive-UTC 表示 → 全部判定已过期。"""
        now_utc = datetime.now(timezone.utc)
        expires = now_utc - timedelta(hours=4)  # 绝对时刻：过去 4 小时

        sid_utc = _fresh_sid(repo, "past-utc")
        sid_cst = _fresh_sid(repo, "past-cst")
        sid_naive = _fresh_sid(repo, "past-naive")

        _insert_expiry(repo, sid_utc, expires.isoformat())
        _insert_expiry(repo, sid_cst, expires.astimezone(CST).isoformat())
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())

        assert repo.is_session_expired(sid_utc) is True
        assert repo.is_session_expired(sid_cst) is True
        assert repo.is_session_expired(sid_naive) is True

    def test_create_writes_aware_utc_expiry_and_session_not_expired(self, repo):
        """修复后的 create() 写入带 +00:00 的 UTC 过期时间；新会话未过期。"""
        sid = _fresh_sid(repo, "create")
        row = repo.create({
            "title": "t", "content": "c", "source": "probe",
        }, user_id=1, session_id=sid)
        assert row is not None

        stored = repo.get_by_session(sid)[0]["expires_at"]
        assert "+00:00" in stored, f"写入的 expires_at 应带 UTC 偏移，实际: {stored!r}"
        assert repo.is_session_expired(sid) is False

    def test_extend_expiry_refreshes_to_future(self, repo):
        """extend_expiry 后会话从已过期恢复为未过期（UTC 基准生效）。"""
        sid = _fresh_sid(repo, "extend")
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).replace(tzinfo=None).isoformat()
        _insert_expiry(repo, sid, past)
        assert repo.is_session_expired(sid) is True

        assert repo.extend_expiry(sid, hours=24, user_id=1) is True
        assert repo.is_session_expired(sid) is False


# =============================================================================
# 变异鉴别：旧实现 / 半修复实现必须红
# =============================================================================

class TestMutationDiscrimination:
    def test_legacy_naive_compare_breaks_aware_row(self, repo):
        """修复后写入的行（带 +00:00）交给旧实现 → naive vs aware 比较 TypeError（红钉）。"""
        sid = _fresh_sid(repo, "mut-aware")
        now_utc = datetime.now(timezone.utc)
        _insert_expiry(repo, sid, (now_utc + timedelta(hours=4)).isoformat())

        # 修复实现：未过期（绿）
        assert repo.is_session_expired(sid) is False
        # 旧实现：naive datetime.now() 比 aware → TypeError（红）
        with pytest.raises(TypeError):
            _legacy_is_session_expired(repo, sid)

    def test_legacy_no_tzinfo_fallback_breaks_naive_row(self, repo):
        """变异：判定侧只把 now 改 UTC、但去掉 tzinfo is None 兜底 → naive vs aware TypeError。

        钉住编排方取证点：「PG timestamp without time zone 回读截断 +00:00（naive）⇒
        tzinfo is None 兜底分支必需」。"""
        sid = _fresh_sid(repo, "mut-naive")
        now_utc = datetime.now(timezone.utc)
        _insert_expiry(repo, sid, (now_utc + timedelta(hours=4)).replace(tzinfo=None).isoformat())

        # 变异半修复：fromisoformat 后不补 tzinfo，直接与 aware now 比较
        def half_fixed(repo_obj, s):
            conn = repo_obj._get_connection()
            try:
                cur = conn.cursor()
                cur.execute("SELECT MIN(expires_at) FROM temp_collection_results WHERE session_id = ?", (s,))
                row = cur.fetchone()
            finally:
                conn.close()
            if not row or not row[0]:
                return True
            expires_at = datetime.fromisoformat(row[0])  # naive，无兜底
            return datetime.now(timezone.utc) > expires_at  # aware vs naive → TypeError

        assert repo.is_session_expired(sid) is False  # 修复实现（带兜底）：绿
        with pytest.raises(TypeError):
            half_fixed(repo, sid)  # 无兜底：红

    def test_process_timezone_independence_cst_vs_utc_representation(self, repo):
        """同一行记录在不同进程时区下判定一致：模拟 8 小时时区差的两种表示，
        不依赖真实 TZ 环境 —— 判定只由绝对时刻决定。"""
        now_utc = datetime.now(timezone.utc)
        expires = now_utc + timedelta(hours=4)

        # CST 进程视角：datetime.now() 若为 CST 墙钟，读 UTC 墙钟 naive 行会提前 8h 误判
        # —— 这正是旧缺陷。修复后判定基于绝对时刻，与进程 TZ 无关。
        sid_naive = _fresh_sid(repo, "tz-indep")
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())

        # 直接断言语义：绝对时刻 4h 后过期 → 未过期（无论从哪个时区看）
        utc_now = datetime.now(timezone.utc)
        assert utc_now < expires
        assert repo.is_session_expired(sid_naive) is False
        # 对照 aware 表示
        assert expires.isoformat() != expires.astimezone(CST).isoformat()  # 两种表示不同字符串
        assert datetime.fromisoformat(expires.isoformat()) == datetime.fromisoformat(
            expires.astimezone(CST).isoformat()
        )