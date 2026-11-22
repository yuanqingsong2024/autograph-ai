#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BUG-COLLECT-TZ-01 缺陷 B 回归测试：temp_result_repository 过期判定必须时区无关。

缺陷根因（backend/repositories/temp_result_repository.py 旧代码）：
- 写入 `expires_at = datetime.now() + timedelta(hours=24)`（**进程本地 naive 墙钟**，
  isoformat 无偏移）⇒ 存进库里的数字**依赖写入进程的 TZ**。
- 判定 `datetime.now() > datetime.fromisoformat(row[0])`（**进程本地 naive** 比较）
  ⇒ 判定结果依赖**读取进程**的 TZ。
- ⇒ 写入进程与读取进程 TZ 不一致（或跨 TZ 部署）时，绝对过期时刻被错算最多 8 小时。

修复（develop HEAD）：
- 写入统一 `datetime.now(timezone.utc)` ⇒ 存进库里的数字恒为 **UTC 墙钟**，与进程 TZ 无关。
- 判定统一 UTC：读侧 naive → `replace(tzinfo=timezone.utc)`（PG 无时区列回读必需），
  比较基准 `datetime.now(timezone.utc)`。

================================================================================
【方言事实 —— 本文件设计的核心依据，QA 实测（真实 PG 16 + SQLite）】
================================================================================
1. PG 列 `temp_collection_results.expires_at` 的类型是 **`timestamp without time zone`**。
   PG 在写入时**截断偏移、保留字面量墙钟数字**：
       写 '2026-11-22T17:32:28.179800+08:00'  →  回读 '2026-11-22 17:32:28.179800'
       写 '2026-11-22T09:32:28.179800+00:00'  →  回读 '2026-11-22 09:32:28.179800'
   ⇒ **PG 里 "+08:00" 的绝对时刻信息被彻底销毁**，回读永远是 naive。
   ⇒ 任何「插入非 UTC 偏移表示 ⇒ 期望判定与 UTC 表示一致」的断言，
      在 PG 上**物理上不可能成立** —— 那不是用例写得不好，是列类型承载不了这个语义。
   ⇒ 因此本文件的契约改写为：**系统只写 UTC 墙钟**（写入侧与进程 TZ 无关），
      判定侧把 naive 一律解读为 UTC（与写入侧契约配套）。
2. SQLite 的 `expires_at` 是 TEXT ⇒ **完整保留** `+00:00` ⇒ 回读是 aware。
   ⇒ 同一份代码在两侧回读形态不同（naive vs aware）⇒ 判定必须两侧都能正确处理。
3. compat_db 的 `?` → 命名占位符转换是**引号感知**的（跳过引号内字面量），
   ⇒ 本文件的 `_insert_expiry` 用 `?` 占位符在 **PG 与 SQLite 两侧都可用**，
   ⇒ 该文件**确实在真实 PG 上运行**（不是只在 SQLite 上跑），对 PG 路径有鉴别力。

鉴别力（变异）自证 —— 修好的用例必须仍能对旧实现变红：
- test_legacy_naive_judge_misjudges_soon_expiring_session
    ：把判定侧换回「naive now() 比 naive 值」（旧实现）⇒ 判定结果与修复实现**不同**
      （CST 进程下提前 8 小时误判过期 / SQLite 下 aware-vs-naive 直接 TypeError）。
- test_legacy_no_tzinfo_fallback_breaks_naive_row
    ：判定侧只把 now 改 UTC、但去掉 `tzinfo is None` 兜底 ⇒ naive vs aware TypeError
      （钉住「PG timestamp without time zone 回读截断 +00:00 ⇒ 兜底分支必需」）。
- test_legacy_local_write_breaks_absolute_expiry_contract
    ：写入侧换回 `datetime.now()`（旧实现）⇒ 存进库的数字随进程 TZ 漂移 8 小时
      ⇒ 「绝对过期时刻 == UTC now + 24h」的契约被打破。
- 主用例（UTC 墙钟 / aware-UTC / naive-UTC 三形态）⇒ 同一断言下判定一致（绿）。
"""
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest

from backend.core.database_config import db_manager
from backend.repositories.temp_result_repository import TempResultRepository

CST = timezone(timedelta(hours=8), name="CST")
UTC = timezone.utc


# =============================================================================
# 进程时区切换（用于证明判定与写入与进程 TZ 无关）
# =============================================================================

@contextmanager
def process_tz(name: str):
    """在 with 块内把**进程**时区切到 name（并 tzset），退出时恢复。

    datetime.now()（naive）返回的是「进程本地墙钟」⇒ 切换 TZ 即改变它的取值，
    这是复现旧缺陷（写入/判定依赖进程 TZ）的最小手段。
    """
    old = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old
        time.tzset()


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
    """直插一条仅含过期时间的临时记录（user_id 用 1，FK 放行；测试库有 users 表）。

    ⚠️ `?` 占位符在 PG 与 SQLite 两侧都可用：compat_db 的转换是引号感知的。
    """
    conn = repo._get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO temp_collection_results
                (session_id, user_id, title, content, source, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (sid, 1, "tz-probe", "probe", "probe", datetime.now(UTC).isoformat(), expires_iso),
        )
        conn.commit()
    finally:
        conn.close()


def _raw_expiry(repo, sid: str) -> str:
    """读回**库里的原始字符串**（不做任何归一化），用于观测各方言的存储形态。"""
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
    return row[0] if row and row[0] is not None else None


def _as_utc(raw: str) -> datetime:
    """把库内 expires_at 归一化为 **aware UTC**。

    归一化规则 = 修复后实现的契约：
      · 带偏移（SQLite TEXT 保留 '+00:00'）→ 直接转 UTC
      · naive（PG timestamp without time zone 回读）→ 按 UTC 解读
    """
    parsed = datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _legacy_is_session_expired(repo, sid: str) -> bool:
    """精确复刻旧实现的判定（naive 进程本地 now() vs naive 解析值）。

    与修复实现的唯一差别：now() 用 naive 进程本地墙钟，且**不做 tzinfo 兜底**。
    """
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
# 主用例：同一断言下，UTC 墙钟 / aware-UTC / naive-UTC 三形态判定一致
# =============================================================================

class TestTimeZoneAgnosticExpiry:
    def test_future_expiry_consistent_across_representations(self, repo):
        """未来 4h 过期的会话：UTC 墙钟 / aware-UTC(+00:00) / naive-UTC → 全部判定未过期。

        ① naive-UTC = PG 回读形态（timestamp without time zone 截断偏移后的样子）
        ② aware-UTC = SQLite TEXT 回读形态（完整保留 '+00:00'）
        ⇒ 同一断言（is False）在 PG 与 SQLite 两侧都必须成立。
        """
        now_utc = datetime.now(UTC)
        expires = now_utc + timedelta(hours=4)  # 绝对时刻：未来 4 小时

        sid_utc = _fresh_sid(repo, "future-utc")
        sid_aware = _fresh_sid(repo, "future-aware")
        sid_naive = _fresh_sid(repo, "future-naive")

        _insert_expiry(repo, sid_utc, expires.replace(tzinfo=None).isoformat())  # naive UTC 墙钟
        _insert_expiry(repo, sid_aware, expires.isoformat())                    # aware +00:00
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())  # naive（PG 回读形态）

        assert repo.is_session_expired(sid_utc) is False
        assert repo.is_session_expired(sid_aware) is False
        assert repo.is_session_expired(sid_naive) is False

    def test_past_expiry_consistent_across_representations(self, repo):
        """过去 4h 已过期：UTC 墙钟 / aware-UTC(+00:00) / naive-UTC → 全部判定已过期。"""
        now_utc = datetime.now(UTC)
        expires = now_utc - timedelta(hours=4)  # 绝对时刻：过去 4 小时

        sid_utc = _fresh_sid(repo, "past-utc")
        sid_aware = _fresh_sid(repo, "past-aware")
        sid_naive = _fresh_sid(repo, "past-naive")

        _insert_expiry(repo, sid_utc, expires.replace(tzinfo=None).isoformat())
        _insert_expiry(repo, sid_aware, expires.isoformat())
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())

        assert repo.is_session_expired(sid_utc) is True
        assert repo.is_session_expired(sid_aware) is True
        assert repo.is_session_expired(sid_naive) is True

    def test_create_stores_utc_absolute_expiry_independent_of_process_tz(self, repo):
        """create() 写入的过期时刻必须是 **UTC now + 24h**，且与写入进程的 TZ 无关。

        这是修复的核心契约（写入侧把「进程本地墙钟」换成「UTC 墙钟」）。
        断言用**绝对时刻**（而不是字符串形态）⇒ 方言中立：
          · SQLite 回读 '....+00:00'（aware）→ 归一化后 == UTC now+24h
          · PG 回读 '....'（naive UTC 墙钟）→ 按 UTC 解读后 == UTC now+24h
        旧实现（写入侧 datetime.now()）在 CST 进程下会存 CST 墙钟 ⇒ 绝对时刻偏 8 小时 ⇒ 必红。
        """
        before = datetime.now(UTC)

        with process_tz("Asia/Shanghai"):
            sid = _fresh_sid(repo, "create-tz")
            row = repo.create({
                "title": "t", "content": "c", "source": "probe",
            }, user_id=1, session_id=sid)
            assert row is not None
            raw = _raw_expiry(repo, sid)

        after = datetime.now(UTC)
        stored_abs = _as_utc(raw)
        assert before + timedelta(hours=24) <= stored_abs <= after + timedelta(hours=24), (
            f"create() 写入的绝对过期时刻应落在 [UTC now+24h, UTC now+24h] 区间内"
            f"（与写入进程 TZ 无关）；实际 raw={raw!r} 归一化={stored_abs.isoformat()!r}"
        )
        # 新会话必然未过期
        assert repo.is_session_expired(sid) is False

    def test_session_expiring_soon_not_misjudged_under_cst_process(self, repo):
        """1 小时后过期（绝对时刻）的会话，在 **CST 进程**下也必须判定为「未过期」。

        旧实现的判定侧（naive now() 比 naive 值）在 CST 进程下：
            now() = UTC+8h 的墙钟  vs  库内 UTC 墙钟（now+1h）
            ⇒ UTC+8h > now+1h  ⇒ 误判「已过期」（提前 8 小时）
        本用例在 CST 进程下跑 ⇒ 旧实现必红，修复实现必绿。
        """
        expires = datetime.now(UTC) + timedelta(hours=1)
        sid = _fresh_sid(repo, "soon")
        _insert_expiry(repo, sid, expires.replace(tzinfo=None).isoformat())

        with process_tz("Asia/Shanghai"):
            assert repo.is_session_expired(sid) is False, (
                "1 小时后过期的会话在 CST 进程下被误判为已过期（旧实现提前 8 小时误判）"
            )

    def test_extend_expiry_refreshes_to_future(self, repo):
        """extend_expiry 后会话从已过期恢复为未过期（UTC 基准生效）。"""
        sid = _fresh_sid(repo, "extend")
        past = (datetime.now(UTC) - timedelta(hours=1)).replace(tzinfo=None).isoformat()
        _insert_expiry(repo, sid, past)
        assert repo.is_session_expired(sid) is True

        assert repo.extend_expiry(sid, hours=24, user_id=1) is True
        assert repo.is_session_expired(sid) is False


# =============================================================================
# 变异鉴别：旧实现 / 半修复实现必须红
# =============================================================================

class TestMutationDiscrimination:
    def test_legacy_naive_judge_misjudges_soon_expiring_session(self, repo):
        """红钉：判定侧换回旧实现（naive now()）⇒ 与修复实现判定**不同**。

        旧判定在 CST 进程下把「1 小时后过期」误判为已过期（提前 8 小时）；
        在 SQLite 下因为回读保留 '+00:00'（aware）而直接 naive-vs-aware TypeError。
        两种表现都证明：修复后的判定与旧判定**可区分** ⇒ 本文件用例有鉴别力。
        """
        expires = datetime.now(UTC) + timedelta(hours=1)
        sid = _fresh_sid(repo, "mut-judge")
        _insert_expiry(repo, sid, expires.replace(tzinfo=None).isoformat())

        with process_tz("Asia/Shanghai"):
            fixed = repo.is_session_expired(sid)
            assert fixed is False, "修复实现：1 小时后过期 ⇒ 未过期"

            try:
                legacy = _legacy_is_session_expired(repo, sid)
            except TypeError:
                # SQLite 侧：回读保留 '+00:00' ⇒ naive now() 比 aware ⇒ TypeError
                # 这同样是「旧实现会崩」的可区分证据。
                return
            assert legacy != fixed, (
                f"旧判定与修复判定结果相同（均为 {fixed}）⇒ 本用例失去鉴别力；"
                "旧实现应给出不同的（错误的）判定"
            )

    def test_legacy_no_tzinfo_fallback_breaks_naive_row(self, repo):
        """变异：判定侧只把 now 改 UTC、但去掉 tzinfo is None 兜底 → naive vs aware TypeError。

        钉住编排方取证点：「PG timestamp without time zone 回读截断 +00:00（naive）⇒
        tzinfo is None 兜底分支必需」。
        """
        sid = _fresh_sid(repo, "mut-naive")
        now_utc = datetime.now(UTC)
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
            return datetime.now(UTC) > expires_at  # aware vs naive → TypeError

        assert repo.is_session_expired(sid) is False  # 修复实现（带兜底）：绿
        with pytest.raises(TypeError):
            half_fixed(repo, sid)  # 无兜底：红

    def test_legacy_local_write_would_break_absolute_expiry_contract(self, repo):
        """事实钉（对照用例）：旧写入语义（naive 进程本地 now()）会把绝对时刻推偏 8 小时。

        本用例**不修改被测实现**，而是直接把「旧写入语义」的数值写进库，
        断言它**不满足**修复后的绝对时刻契约 ⇒ 记录旧缺陷的量化表现（+8h）。

        ⚠️ 写入侧的**红钉**由 test_create_stores_utc_absolute_expiry_independent_of_process_tz
        提供：把实现的写入侧改回 `datetime.now()`（旧实现）后，该用例必红。
        """
        before = datetime.now(UTC)
        with process_tz("Asia/Shanghai"):
            sid = _fresh_sid(repo, "mut-write")
            # 复刻旧写入侧：datetime.now()（进程本地 naive）
            legacy_expires = (datetime.now() + timedelta(hours=24)).replace(tzinfo=None).isoformat()
            _insert_expiry(repo, sid, legacy_expires)
        after = datetime.now(UTC)

        stored_abs = _as_utc(_raw_expiry(repo, sid))
        contract_lo = before + timedelta(hours=24)
        contract_hi = after + timedelta(hours=24)
        # 旧写入违反契约：绝对时刻比 UTC 契约偏后（本地墙钟比 UTC 快 8 小时）
        assert stored_abs > contract_hi, (
            f"旧写入的绝对时刻应晚于 UTC 契约（本地墙钟快 8h）；"
            f"raw={_raw_expiry(repo, sid)!r} 归一化={stored_abs.isoformat()!r}"
        )
        skew = stored_abs - contract_hi
        assert skew >= timedelta(hours=7, minutes=55), (
            f"旧写入与 UTC 契约的偏差应约 8 小时，实测 {skew}"
        )

    def test_process_timezone_independence_cst_vs_utc_representation(self, repo):
        """同一行记录在不同进程时区下判定一致：模拟 8 小时时区差的两种表示，
        不依赖真实 TZ 环境 —— 判定只由绝对时刻决定。"""
        now_utc = datetime.now(UTC)
        expires = now_utc + timedelta(hours=4)

        # CST 进程视角：datetime.now() 若为 CST 墙钟，读 UTC 墙钟 naive 行会提前 8h 误判
        # —— 这正是旧缺陷。修复后判定基于绝对时刻，与进程 TZ 无关。
        sid_naive = _fresh_sid(repo, "tz-indep")
        _insert_expiry(repo, sid_naive, expires.replace(tzinfo=None).isoformat())

        # 直接断言语义：绝对时刻 4h 后过期 → 未过期（无论从哪个时区看）
        utc_now = datetime.now(UTC)
        assert utc_now < expires
        assert repo.is_session_expired(sid_naive) is False
        # 对照 aware 表示
        assert expires.isoformat() != expires.astimezone(CST).isoformat()  # 两种表示不同字符串
        assert datetime.fromisoformat(expires.isoformat()) == datetime.fromisoformat(
            expires.astimezone(CST).isoformat()
        )
