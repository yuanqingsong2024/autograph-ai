#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b T1 —— quota_usage 表 + 双写（决策 24 + 指挥官约束，最危险一处）

被测契约（P1b-需求文档.md §2 + P1b-权威口径速查表.md §3 事项②）：
- 表结构：id / subject_type('org'|'user') / subject_id / feature / month('YYYY-MM')
          / usage_count / updated_at；UNIQUE(subject_type, subject_id, feature, month)
- ① 双写挂统一消耗逻辑 consume_or_raise（quota_engine.py:390）——与 backend 选择无关
- ② usage_count 原子自增（SET usage_count = usage_count + :delta，禁读-改-写）；
  唯一键冲突时自增（不是 INSERT 冲突忽略）
- ③ 消耗点全成功或全回滚（DB 写失败 → 本次消费也回滚，不留半截状态）
- ④ Redis 重建复用 _monthly_key 生成函数
- ⚠️ 头号防线：memory 模式（REDIS_ENABLE 默认 false）下也必须写 DB——
  否则权威源恒 0 → 额度永不超 = 静默失效

测试卫生：独占 id 段 997_500_xxx 起（全仓唯一，P1a 各文件已用 800/900/997_300/999 段）；
teardown 自证清理。@backend 实现未落地 → xfail(strict=False)，落地后转绿。
"""
import asyncio
import datetime
import itertools as _itertools
import os
from pathlib import Path

import pytest

from backend.core.database_config import db_manager

#: 仓库根（backend/tests/unit/xxx.py → parents[3]）。
#: alembic.ini 位于仓库根 backend/ 下，CI 的 cwd 是 backend/，不能依赖 "backend/..." 相对路径。
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: 独占段：997_500_001 起（P1b T1 专用；与 r2 的 999 段、bo 的 997_300 段、org 的 800/900 段均区隔）
_SUBJ_SEQ = _itertools.count(1)
_SUBJ_BASE = 997_500_000


def _next_subject_id():
    return _SUBJ_BASE + next(_SUBJ_SEQ)


def _current_month() -> str:
    """当前月度窗口的 'YYYY-MM'（g201 统一 UTC 契约：与 quota_engine 写入同源）。

    ⚠️ 适配说明（g201 派单授权）：实现侧月度窗口已统一 UTC（跨月边界缺陷修复）——
    月度 key / quota_usage.month 一律用 UTC 自然月。本帮助函数是「期望值生成器」，
    必须与实现同一时区口径，否则跨月窗口（本地 00:00–08:00 = UTC 前一日 16:00–24:00）
    会假红（测试期望本地 11-01、实现写入 UTC 10-31）。⛔ 不是改断言迁就缺陷：
    断言不变（仍验证「写入 month == 当前月」），只是「当前月」的时区口径与实现对齐。
    """
    from backend.core.month_window import utc_month_key
    return utc_month_key()


@pytest.fixture(autouse=True)
def _cleanup_quota_usage():
    """teardown 自证已删：清理本文件独占段的 quota_usage 行。"""
    yield
    db_manager.execute_update(
        "DELETE FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_SUBJ_BASE + 1, _SUBJ_BASE + 10_000],
    )
    rows = db_manager.execute_query(
        "SELECT COUNT(*) c FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_SUBJ_BASE + 1, _SUBJ_BASE + 10_000],
    )
    assert rows[0]["c"] == 0, "teardown 未清干净 quota_usage，会污染后续用例"


# ---------------------------------------------------------------------------
# 表结构与迁移
# ---------------------------------------------------------------------------

def _table_column_names(table: str) -> set:
    """跨方言取表列名（SQLite 用 PRAGMA / PG 用 information_schema），返回列名集合。

    测试夹具层方言适配：PRAGMA 是 SQLite 专有语法，PG 下必须换 information_schema
    （BUG-TESTDIALECT-01）。
    """
    if db_manager.db_type == "sqlite":
        rows = db_manager.execute_query(f"PRAGMA table_info({table})")
        return {r["name"] for r in rows} if rows else set()
    rows = db_manager.execute_query(
        "SELECT column_name AS name FROM information_schema.columns "
        "WHERE table_name = ?",
        [table],
    )
    return {r["name"] for r in rows} if rows else set()


def test_quota_usage_table_exists_with_required_columns():
    """quota_usage 表存在且字段齐全（subject_type/subject_id/feature/month/usage_count/updated_at）。"""
    cols = _table_column_names("quota_usage")
    assert cols, "quota_usage 表应存在"
    for required in ("subject_type", "subject_id", "feature", "month", "usage_count", "updated_at"):
        assert required in cols, f"quota_usage 缺列 {required}"


def test_quota_usage_unique_constraint_on_subject_feature_month():
    """唯一约束 (subject_type, subject_id, feature, month)：重复写同一组合 → 不新增行，usage_count 自增。"""
    sid = _next_subject_id()
    month = _current_month()
    db_manager.execute_update(
        "INSERT INTO quota_usage (subject_type, subject_id, feature, month, usage_count, updated_at) "
        "VALUES ('org', ?, 'ai_generation', ?, 1, CURRENT_TIMESTAMP)",
        [sid, month],
    )
    # 同一组合再写 → 必须自增（不新增行）
    db_manager.execute_update(
        "INSERT INTO quota_usage (subject_type, subject_id, feature, month, usage_count, updated_at) "
        "VALUES ('org', ?, 'ai_generation', ?, 1, CURRENT_TIMESTAMP) "
        "ON CONFLICT(subject_type, subject_id, feature, month) "
        # ⚠️ PG 的 ON CONFLICT DO UPDATE 中裸 usage_count 歧义（目标表 vs excluded），
        # SQLite 宽容；业务侧 quota_engine 已写 quota_usage. 前缀 —— 夹具对齐（BUG-TESTDIALECT-01）。
        "DO UPDATE SET usage_count = quota_usage.usage_count + excluded.usage_count",
        [sid, month],
    )
    rows = db_manager.execute_query(
        "SELECT COUNT(*) c FROM quota_usage WHERE subject_id = ?", [sid]
    )
    assert rows[0]["c"] == 1, "唯一键冲突应自增而非新增行"
    row = db_manager.execute_query(
        "SELECT usage_count FROM quota_usage WHERE subject_id = ?", [sid]
    )[0]
    assert row["usage_count"] == 2, "usage_count 应自增到 2"


def test_quota_usage_atomic_increment_accumulates():
    """原子自增累计：同 subject+feature 连续消耗 N 次 → usage_count == N。

    ⚠️ 走 **quota_engine.consume_or_raise 实现路径**（不是测试自写 SQL）——
    变异自测证明：改坏实现的 upsert（DO NOTHING / 覆盖为 1）时本用例必须红。
    ⚠️ 不做线程并发硬测——SQLite 单写者模型下并发写会被串行化，且锁行为 flaky
    （P1a 教训：不依赖 SQLite 锁的脆弱行为）。
    原子性由 SQL 形态保证（`usage_count = usage_count + delta` 单语句），
    门禁 [4] 段扫描该形态；运行时测「N 次消耗累计 == N」——足以抓出
    「INSERT 冲突忽略（漏计）」「每次覆盖为 1」「读-改-写丢更新」类 bug。
    """
    import asyncio

    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()
        month = _current_month()
        n = 20

        for _ in range(n):
            asyncio.run(engine.consume_or_raise(f"org:{sid}", "pro", "ai_generation", 1))

        row = db_manager.execute_query(
            "SELECT usage_count, month FROM quota_usage WHERE subject_id = ? AND feature = 'ai_generation'",
            [sid],
        )
        assert row and row[0]["usage_count"] == n, (
            f"N 次消耗应累计 {n}（实现路径原子自增），实际 {row}"
        )
        assert row[0]["month"] == month
    finally:
        reset_quota_engine_for_tests()


# ---------------------------------------------------------------------------
# memory 模式双写（头号防线）
# ---------------------------------------------------------------------------

def test_memory_mode_writes_quota_usage_db():
    """memory 模式（REDIS_ENABLE=0 默认）下消耗一次 → quota_usage 表确实有记录（防静默失效）。"""
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()
        month = _current_month()

        async def _consume():
            await engine.consume_or_raise(f"org:{sid}", "pro", "ai_generation", 1)

        asyncio.run(_consume())

        rows = db_manager.execute_query(
            "SELECT subject_type, subject_id, feature, month, usage_count "
            "FROM quota_usage WHERE subject_id = ? AND feature = 'ai_generation'",
            [sid],
        )
        assert rows, "memory 模式消耗后 quota_usage 必须有记录（权威源不得恒空）"
        assert rows[0]["subject_type"] == "org"
        assert rows[0]["month"] == month
        assert rows[0]["usage_count"] == 1
    finally:
        reset_quota_engine_for_tests()


def test_consume_or_raise_repeated_increments_db():
    """连续消耗同一组合 → quota_usage.usage_count 逐次自增（不是恒 1 / 不是新行）。"""
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()

        async def _consume(n):
            for _ in range(n):
                await engine.consume_or_raise(f"org:{sid}", "pro", "website_audit", 1)

        asyncio.run(_consume(3))
        rows = db_manager.execute_query(
            "SELECT usage_count FROM quota_usage WHERE subject_id = ? AND feature = 'website_audit'",
            [sid],
        )
        assert rows and rows[0]["usage_count"] == 3, f"连续消耗应累计 3，实际 {rows}"
    finally:
        reset_quota_engine_for_tests()


# ---------------------------------------------------------------------------
# 失败路径
# ---------------------------------------------------------------------------

def test_consume_failure_does_not_write_quota_usage():
    """消耗失败（超额抛错）→ 不写 quota_usage（失败的消耗不得计数）。"""
    from backend.core.exceptions import QuotaExceededError
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()
        limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]

        async def _consume_all():
            for _ in range(limit):
                await engine.consume_or_raise(f"org:{sid}", "free", "ai_generation", 1)
            with pytest.raises(QuotaExceededError):
                await engine.consume_or_raise(f"org:{sid}", "free", "ai_generation", 1)

        asyncio.run(_consume_all())
        rows = db_manager.execute_query(
            "SELECT usage_count FROM quota_usage WHERE subject_id = ? AND feature = 'ai_generation'",
            [sid],
        )
        assert rows and rows[0]["usage_count"] == limit, "失败的消耗不应写入 quota_usage"
    finally:
        reset_quota_engine_for_tests()


# ---------------------------------------------------------------------------
# 跨月
# ---------------------------------------------------------------------------

def test_month_rollover_creates_new_row():
    """month 跨月切换 → 新月份新行（不累加到上月）。"""
    sid = _next_subject_id()
    # g201 适配：月度窗口统一 UTC 契约，上月/本月期望值均来自单一事实源
    # （跨月窗口内本地推演会与实现撞月 → 假红；月窗口口径必须与实现同源）
    from backend.core.month_window import utc_month_key, utc_previous_month_key
    last_month = utc_previous_month_key()
    this_month = _current_month()
    assert last_month != this_month

    for month in (last_month, this_month):
        db_manager.execute_update(
            "INSERT INTO quota_usage (subject_type, subject_id, feature, month, usage_count, updated_at) "
            "VALUES ('org', ?, 'ai_generation', ?, 1, CURRENT_TIMESTAMP)",
            [sid, month],
        )
    rows = db_manager.execute_query(
        "SELECT month, usage_count FROM quota_usage WHERE subject_id = ? AND feature = 'ai_generation' ORDER BY month",
        [sid],
    )
    assert len(rows) == 2, "跨月应产生两个独立行"
    assert rows[0]["month"] == last_month and rows[1]["month"] == this_month


# ---------------------------------------------------------------------------
# alembic
# ---------------------------------------------------------------------------

def test_alembic_single_head_and_upgrade_isolated_db():
    """隔离库 alembic upgrade 成功，且 alembic heads 只有一个 head（接在 p1a_publish_batch_id_v1 之后）。

    方言分支（BUG-TESTDIALECT-01）：SQLite 用临时文件库（原口径）；PG 下 SQLITE_DATABASE_FILE
    会被 resolve_db_url 忽略（DATABASE_TYPE=postgresql 优先）→ 必须起一次性临时 PG 库，
    否则 alembic 会 upgrade 到当前测试库、sqlite3 查询空临时库 → 假红。
    """
    import tempfile
    from alembic.config import Config as _AlembicConfig
    from alembic.script import ScriptDirectory

    _cfg = _AlembicConfig(str(_REPO_ROOT / "backend" / "alembic.ini"))
    _cfg.set_main_option("script_location", str(_REPO_ROOT / "backend" / "alembic"))
    script = ScriptDirectory.from_config(_cfg)
    heads = script.get_heads()
    assert len(heads) == 1, f"alembic heads 必须单 head，实际 {heads}"

    from alembic import command as _alembic_command

    if db_manager.db_type == "sqlite":
        # 隔离库 upgrade（模拟 conftest 机制，但用独立 DB 文件）
        with tempfile.TemporaryDirectory() as tmp:
            db_file = os.path.join(tmp, "p1b_isolated.db")
            old = os.environ.get("SQLITE_DATABASE_FILE")
            os.environ["SQLITE_DATABASE_FILE"] = db_file
            try:
                _alembic_command.upgrade(_cfg, "head")
            finally:
                if old is None:
                    os.environ.pop("SQLITE_DATABASE_FILE", None)
                else:
                    os.environ["SQLITE_DATABASE_FILE"] = old

            import sqlite3
            conn = sqlite3.connect(db_file)
            cols = [r[1] for r in conn.execute("PRAGMA table_info(quota_usage)")]
            conn.close()
            assert cols, "隔离库 upgrade 后 quota_usage 应存在"
        return

    # PostgreSQL：一次性临时库 fresh upgrade（不 create_all），用完 DROP。
    import uuid

    import sqlalchemy as _sa
    from sqlalchemy.engine import make_url as _make_url

    base = _make_url(db_manager.config.postgresql_url)
    tmp_db = f"ag_fresh_{uuid.uuid4().hex[:10]}"

    def _admin_conn():
        eng = _sa.create_engine(base.set(database="postgres"))
        return eng, eng.connect().execution_options(isolation_level="AUTOCOMMIT")

    eng, conn = _admin_conn()
    try:
        conn.execute(_sa.text(f'CREATE DATABASE "{tmp_db}"'))
    finally:
        conn.close()
        eng.dispose()

    try:
        tmp_url = base.set(database=tmp_db)
        old_url = os.environ.get("DATABASE_URL")
        # ⚠️ SQLAlchemy 2.x 的 str(URL) 默认隐藏密码（渲染成 ***）→ alembic 解析后
        # PG 认证失败。必须显式 render_as_string(hide_password=False)（BUG-TESTDIALECT-01 踩坑）。
        os.environ["DATABASE_URL"] = tmp_url.render_as_string(hide_password=False)
        try:
            _alembic_command.upgrade(_cfg, "head")
        finally:
            if old_url is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = old_url

        rows = db_manager.execute_query(
            "SELECT column_name AS name FROM information_schema.columns "
            "WHERE table_name = 'quota_usage'"
        )
        assert rows, "PG 隔离库 upgrade 后 quota_usage 应存在"
    finally:
        eng, conn = _admin_conn()
        try:
            conn.execute(_sa.text(f'DROP DATABASE IF EXISTS "{tmp_db}"'))
        finally:
            conn.close()
            eng.dispose()


# ---------------------------------------------------------------------------
# 测试隔离前置债（PM 决策 32 §39.2/AC-43 —— @orchestrator 派单补）
# ---------------------------------------------------------------------------

def test_quota_usage_reset_clears_db_rows():
    """reset_quota_engine_for_tests() 必须清空 quota_usage 表（PM 决策 32 路径 A）。

    ⚠️ 测试隔离前置债：只重置单例（_quota_engine=None）不清 quota_usage 表 →
    DB 侧跨测试残留 → 一旦切 redis/DB 权威判定模式，共用低值 subject 的老测试
    必红（test_users_do_not_share_count 等「从 0 开始」用例）。
    本用例锁住「reset 必须清表」不回退。
    """
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        # 前置：写入几行 quota_usage（走真实实现路径 consume_or_raise）
        engine = QuotaEngine(redis_enabled=False, environment="development")
        if not engine._usage_table_available():
            pytest.skip("quota_usage 表不可用（测试库未建表）→ 本用例不适用")
        sid = _next_subject_id()
        async def _consume():
            await engine.consume_or_raise(f"org:{sid}", "free", "ai_generation", 1)
        asyncio.run(_consume())
        rows_before = db_manager.execute_query(
            "SELECT COUNT(*) c FROM quota_usage WHERE subject_id = ?", [sid]
        )
        assert rows_before[0]["c"] == 1, f"前置写入应存在 1 行，实际 {rows_before[0]['c']}"

        # 关键断言：reset 后 quota_usage 表必须清空
        reset_quota_engine_for_tests()
        rows_after = db_manager.execute_query(
            "SELECT COUNT(*) c FROM quota_usage WHERE subject_id = ?", [sid]
        )
        assert rows_after[0]["c"] == 0, (
            "reset_quota_engine_for_tests() 必须清空 quota_usage 表（PM 决策 32 路径 A），"
            f"实际残留 {rows_after[0]['c']} 行——测试隔离前置债未还，redis 模式切换会复现 P0 污染"
        )
    finally:
        reset_quota_engine_for_tests()


@pytest.mark.asyncio
async def test_ac40_rebuild_in_real_event_loop():
    """AC-40 启动重建必须在「真实事件循环」内生效（防表面实现）。

    ⚠️ @orchestrator 实跑抓到的 P0 缺陷：@backend 曾把启动重建放同步 get_quota_engine()
    里用 asyncio.run() → 在 FastAPI 运行中事件循环内调 → RuntimeError → 重建被跳过
    （used=1 应为 4 = AC-40 表面实现）。@backend 已改：main.py lifespan 在事件循环内
    await rebuild_cache_from_db()，get_quota_engine 不自行 asyncio.run。

    本用例模拟真实事件循环（pytest-asyncio async def，等价 FastAPI lifespan）：
    1) 写 DB 累计 N（真实 consume）
    2) 新建引擎 + 在**同一个 async def** 内 await rebuild_cache_from_db()
    3) await check_and_decrement → info['used'] >= N（重启后额度不丢）
    4) 断言重建真的发生：engine._memory 含该 subject key（防「断言碰巧对」）
    """
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        # 前置引擎：消费 N 次 → DB 累计 N（真实路径）
        engine0 = QuotaEngine(redis_enabled=False, environment="development")
        if not engine0._usage_table_available():
            pytest.skip("quota_usage 表不可用（测试库未建表）→ B 形态不生效，跳过")
        sid = _next_subject_id()
        subject = f"org:{sid}"
        key = engine0._monthly_key(subject, "ai_generation")
        n = 4
        for _ in range(n):
            await engine0.consume_or_raise(subject, "free", "ai_generation", 1)

        # 模拟「重启」：全新引擎（内存空，等价新进程）
        engine = QuotaEngine(redis_enabled=False, environment="development")

        #  在真实事件循环内 await 重建（非同步 asyncio.run —— 那会假绿/崩）
        n_back = await engine.rebuild_cache_from_db()
        assert n_back >= 1, f"重建应回填 key（AC-40），实际返回 {n_back}"
        # 防「断言碰巧对」：重建后 memory 缓存必须含该 subject 的 key
        assert key in engine._memory, "重建后 engine._memory 应含该 subject key（AC-40 真的发生）"
        assert engine._memory[key] == n, (
            f"重建后 memory 应 == DB 累计 {n}（AC-40 核心），实际 {engine._memory.get(key)}"
        )

        # 重启后继续消费：used 应 >= 重启前累计 n（额度不丢）
        ok, remaining, info = await engine.check_and_decrement(subject, "free", "ai_generation", 1)
        assert ok is True, "重启后首次消费应允许（额度未丢）"
        assert info["used"] >= n, (
            f"重启后 used 应 >= 重启前累计 {n}（AC-40），实际 {info['used']}"
        )
    finally:
        reset_quota_engine_for_tests()


@pytest.mark.asyncio
async def test_ac41_rebuild_idempotent_redis_mode():
    """AC-41 重建幂等（非 2N）—— redis 模式显式覆盖（AC-32 已覆盖 memory）。

    ⚠️ @orchestrator 要求分别覆盖 memory/redis 两模式。redis 模式用假 redis
    （AsyncMock 防 coroutine 泄漏）+ monkeypatch _get_redis：
    重建两次 → 计数**相同**（SET 覆盖，非 INCRBY 累加成 2N）。
    """
    import unittest.mock as mock

    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    class _FakeRedis:
        def __init__(self):
            self._store = {}

        async def incrby(self, key: str, amount: int) -> int:
            self._store[key] = self._store.get(key, 0) + amount
            return self._store[key]

        async def set(self, key: str, value: int) -> None:
            self._store[key] = value

    reset_quota_engine_for_tests()
    try:
        fake = _FakeRedis()
        # 前置引擎（memory 写 DB）
        engine0 = QuotaEngine(redis_enabled=False, environment="development")
        if not engine0._usage_table_available():
            pytest.skip("quota_usage 表不可用（测试库未建表）→ B 形态不生效，跳过")
        sid = _next_subject_id()
        subject = f"org:{sid}"
        key = engine0._monthly_key(subject, "ai_generation")
        n = 3
        for _ in range(n):
            await engine0.consume_or_raise(subject, "free", "ai_generation", 1)

        # redis 模式引擎（假 redis；rebuild 走 SET 覆盖）
        engine = QuotaEngine(redis_enabled=True, environment="development")
        with mock.patch.object(engine, "_get_redis", new=mock.AsyncMock(return_value=fake)):
            # 重建第一次
            n1 = await engine.rebuild_cache_from_db()
            assert n1 >= 1, f"redis 模式重建应回填 key，实际 {n1}"
            assert fake._store.get(key) == n, (
                f"重建后 redis 计数应 == DB 累计 {n}，实际 {fake._store.get(key)}"
            )
            # 重建第二次 → 相同（非 2N）
            await engine.rebuild_cache_from_db()
            assert fake._store.get(key) == n, (
                f"二次重建应保持 {n}（AC-41 幂等，非 2N），实际 {fake._store.get(key)}"
            )
    finally:
        reset_quota_engine_for_tests()

def test_ac32_rebuild_cache_idempotent():
    """AC-32 重建幂等：缓存清空 → 从 quota_usage 重建 == DB 累计；再重建仍相同（非 2N）。

    走真实实现路径：consume_or_raise（写 DB）→ 清空 memory（模拟缓存丢数）→
    rebuild_cache_from_db() → memory == DB 累计 → 再重建一次仍相同
    （SET 覆盖幂等，不得 INCRBY 累加成 2N）。
    """
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        sid = _next_subject_id()
        subject = f"org:{sid}"
        key = engine._monthly_key(subject, "ai_generation")
        n = 5

        async def _consume():
            for _ in range(n):
                await engine.consume_or_raise(subject, "free", "ai_generation", 1)

        asyncio.run(_consume())  # DB=n

        # 模拟缓存丢数（进程重启等）：清空 memory 缓存
        with engine._memory_lock:
            engine._memory.clear()

        n1 = asyncio.run(engine.rebuild_cache_from_db())
        assert n1 >= 1, f"重建应回填 key，实际返回 {n1}"
        assert engine._memory.get(key) == n, (
            f"重建后 memory 应 == DB 累计 {n}，实际 {engine._memory.get(key)}"
        )

        # 再重建一次 → 仍 == n（幂等 SET 覆盖，非 2N）
        asyncio.run(engine.rebuild_cache_from_db())
        assert engine._memory.get(key) == n, (
            f"二次重建应保持 {n}（幂等，不得累加成 2N），实际 {engine._memory.get(key)}"
        )
    finally:
        reset_quota_engine_for_tests()


def test_ac33_cache_loss_recovery_db_authority():
    """AC-33 丢数恢复：redis 缓存 < DB 累计 → 判定用 DB 权威值（宁严勿松，不得放行超 DB 累计）。

    ⚠️ 测 **redis 后端**（B 形态 DB 权威判定只对 redis 生效，quota_engine.py:438）：
    memory 后端是「内存判定 + write-through」（运行中内存单调不减，丢数只能靠重启→AC-32 重建），
    故 AC-33 的「缓存<DB」场景只适用于 redis（缓存只是影子，判定必须读 DB）。

    构造（fake redis）：redis 缓存值远小于 DB 累计（如 redis=1，DB=limit-1）→
    push 到 DB=limit（成功）→ 再消耗必须拒绝（尽管按 redis 缓存判据 1+1<=limit 会放行）。
    """
    from backend.core.exceptions import QuotaExceededError
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    class _FakeRedis:
        """最小 fake：只实现 B 形态 redis 分支用到的 incrby（缓存影子）。"""
        def __init__(self):
            self._store = {}

        async def incrby(self, key: str, amount: int) -> int:
            self._store[key] = self._store.get(key, 0) + amount
            return self._store[key]

    reset_quota_engine_for_tests()
    try:
        fake = _FakeRedis()
        engine = QuotaEngine(redis_enabled=True, environment="development")
        # 防止真连 redis：_get_redis 返回 fake（async 方法 → 用 AsyncMock，避免 coroutine 泄漏 warning）
        import unittest.mock as mock
        with mock.patch.object(
            engine, "_get_redis", new=mock.AsyncMock(return_value=fake)
        ):
            sid = _next_subject_id()
            subject = f"org:{sid}"
            key = engine._monthly_key(subject, "ai_generation")
            limit = QuotaEngine.PLAN_LIMITS["free"]["ai_generation"]
            assert limit > 1

            async def _setup():
                for _ in range(limit - 1):
                    await engine.consume_or_raise(subject, "free", "ai_generation", 1)

            asyncio.run(_setup())  # DB=limit-1

            # 模拟 redis 缓存丢数：把缓存值压到远小于 DB（redis=1，DB=limit-1）
            fake._store[key] = 1
            db_used_before = db_manager.execute_query(
                "SELECT usage_count FROM quota_usage WHERE subject_id = ? AND feature = 'ai_generation'",
                [sid],
            )[0]["usage_count"]
            assert db_used_before == limit - 1, f"DB 应为 {limit-1}，实际 {db_used_before}"

            # DB=limit-1：最后一格仍可消费（DB 权威判据允许；redis 影子被同步刷到 limit）
            async def _consume():
                return await engine.consume_or_raise(subject, "free", "ai_generation", 1)

            asyncio.run(_consume())  # DB → limit，成功

            # DB=limit：再消费必须拒绝（判定读 DB=limit，虽 redis 缓存=2 会误放行 → 正是要锁的）
            with pytest.raises(QuotaExceededError):
                asyncio.run(_consume())
    finally:
        reset_quota_engine_for_tests()


def test_ac34_db_write_failure_raises_not_success():
    """AC-34 DB 写失败不得返回成功：quota_usage 写失败 → 消费必须失败（B 形态硬语义 1）。

    制造 DB 写失败（monkeypatch execute_update 抛错）→ consume_or_raise 必须抛错，
    ❌ 不得返回成功（A 形态残留：'used':1,'remaining':29 = 静默成功）。

    ⚠️ 必须 mock **实例属性**（mock.patch.object(db_manager, ...)）而非类属性：
    其他 tests（如 integration/test_auth_routes）会用 monkeypatch.setattr 在 db_manager
    实例上设置 execute_update 实例属性 → 实例属性优先于类属性 → patch 类（
    UnifizedDatabaseManager.execute_update）会被实例残留属性掩盖 → 不生效（假护栏）。
    """
    import unittest.mock as mock

    from backend.core.exceptions import QuotaExceededError
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests

    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        if not engine._usage_table_available():
            pytest.skip("quota_usage 表不可用（测试库未建表）→ B 形态不生效，跳过")

        sid = _next_subject_id()
        subject = f"org:{sid}"

        async def _consume():
            return await engine.consume_or_raise(subject, "free", "ai_generation", 1)

        # 正常基线：一次成功（前置保证）
        base = asyncio.run(_consume())
        assert base.get("used", 0) >= 1

        # 制造 DB 写失败 → 消费必须失败（B 形态硬语义 1：DB 写失败 ≠ 消耗成功）
        # ⚠️ patch 实例属性（db_manager 实例），与 auth 测试的 monkeypatch 同层，
        #    不会被跨文件实例属性残留掩盖。
        with mock.patch.object(
            db_manager,
            "execute_update",
            side_effect=RuntimeError("simulated quota_usage write failure"),
        ):
            with pytest.raises(RuntimeError, match="simulated quota_usage write failure"):
                asyncio.run(_consume())
    finally:
        reset_quota_engine_for_tests()
