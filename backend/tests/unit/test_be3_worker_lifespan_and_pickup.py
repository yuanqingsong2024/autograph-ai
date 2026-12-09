#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-3 补强回归（评审返工）：锁住「应用 lifespan 拉起采样 worker」与
「queued 会被 sampling_queue_loop 真实拾取并推进到终态」。

**为什么单独建文件**：评审指出原 8 条用例只覆盖了 expire_stale_runs 与 GEO
对话持久化，没有任何一条锁住主根因（应用启动从不拾取 queued）。本文件补两条
可重复执行的用例，且**变异掉 `asyncio.create_task(sampling_queue_loop(...))`
这一行 ⇒ 用例打红**。

变异鉴别力（写清「变异了什么 → 哪条用例打红 → 还原转绿」）：
- 变异 E：`backend/main.py` 里 `_sampling_queue_task = asyncio.create_task(
  sampling_queue_loop(...))` 改为 `_sampling_queue_task = None`
  → `test_lifespan_starts_sampling_worker` 打红（sampling_queue_loop 从未被调用）
  → 还原转绿。
- 变异 F：`sampling_queue_loop` 里 `processed = await asyncio.to_thread(
  _process_one, db)` 改为 `processed = False`（循环空转、永不拾取）
  → `test_queue_loop_advances_queued_run_to_terminal` 打红（queued 仍永久停留）
  → 还原转绿。
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOQuestion, GEOSamplingRun
from backend.workers import sampling_queue_runner

_ID = 997_801_000


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def engine():
    """SQLite 内存库，建采样运行 + GEOQuestion 表（拾取路径会查活跃问题）。"""
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # _process_run 在拾取成功后查 GEOQuestion（活跃问题）——缺表会抛错回滚到 queued
    Base.metadata.create_all(
        eng, tables=[GEOSamplingRun.__table__, GEOQuestion.__table__]
    )
    yield eng
    eng.dispose()


def _make_run(engine, *, status="queued", created_at=None, source_type="model_api"):
    """造一个 queued 运行。source_type=model_api（真实合法值），但测试库内
    没有任何活跃问题 ⇒ 真实拾取路径 _process_run 查无活跃问题 → 标 failed（终态）。
    不触发任何网络调用，纯验证「拾取即推进到终态、不永久排队」。
    （不用非法 source_type，因为表有 CHECK 约束 ck_sampling_run_source_type。）"""
    created_at = created_at or datetime.now(timezone.utc)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    s = Session()
    run = GEOSamplingRun(
        id=_next_id(), user_id=1, campaign_id=1, question_set_id=1,
        question_set_version=1, set_hash="h" * 64, source_type=source_type,
        sample_label=source_type, purpose="ad_hoc", status=status,
        window_start=created_at, window_end=created_at + timedelta(hours=1),
        config_hash="c" * 64, request_hash=uuid.uuid4().hex * 2,
        config_snapshot=None, created_at=created_at, updated_at=created_at,
    )
    s.add(run)
    s.commit()
    run_id = run.id
    s.close()
    return run_id


# ==================== 变异 E：lifespan 必须拉起 worker ====================

async def test_lifespan_starts_sampling_worker(monkeypatch):
    """应用启动（lifespan）后，sampling_queue_loop 已被 create_task 拉起。

    变异 E（还原 C-S4 原缺陷：启动不 create_task）⇒ loop 从未被调用 ⇒ 打红。

    **记录点必须在「被调用」时（普通函数），不能在协程体内**：
    lifespan 里 create_task 后走到 SKIP_SCHEDULER 分支，会在任何 await 让出循环之前
    就 cancel 新建 task；被 cancel 于首次调度前的 task 协程体永不运行。
    若把证据记录放协程体内 ⇒ 永不产生 ⇒ 误报超时（那是用例缺陷，非被测代码缺陷）。
    故 fake_loop 为普通函数：lifespan 求值 `create_task(sampling_queue_loop(...))`
    实参时即同步记录并返回一个阻塞协程（供 cancel 回收），证据稳落。
    """
    import backend.main as main_module
    import backend.core.database as core_db
    import backend.core.schema_bootstrap as schema_bs
    import backend.core.settings as settings_mod
    import backend.services.billing.pricing_service as pricing_mod
    import backend.services.quota_engine as quota_mod
    from backend.workers import sampling_queue_runner as sqr

    calls: list[str] = []

    def fake_loop(stop_event: asyncio.Event):
        # 「被调用」即证据：create_task(sampling_queue_loop(...)) 求值实参时触发
        calls.append("loop_called")

        async def _coro() -> None:
            # 真实 loop 常驻轮询；本桩阻塞到被 cancel（teardown 走 task.cancel()）
            try:
                await stop_event.wait()
            except asyncio.CancelledError:
                pass

        return _coro()

    monkeypatch.setattr(sqr, "sampling_queue_loop", fake_loop)
    monkeypatch.setattr(sqr, "is_worker_enabled", lambda: True)
    monkeypatch.setenv("SKIP_SCHEDULER", "1")  # 跳过热门话题调度器 early-return

    # ---- 屏蔽 lifespan 里其余重依赖，让启动干净走到采样 worker 那一段 ----
    class _StubDBManager:
        """仅提供 lifespan 用到的 engine.begin() / test_connection()。"""

        def __init__(self):
            self.engine = create_engine(
                "sqlite://",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )

        def test_connection(self) -> bool:
            return True

    monkeypatch.setattr(main_module, "db_manager", _StubDBManager())

    # 定价配置（fail-fast，必须给个能 get_plans 的对象）
    class _Pricing:
        def get_plans(self):
            return []

    monkeypatch.setattr(pricing_mod, "get_pricing_service", lambda: _Pricing())

    # schema 自愈：直接通过（返回空 DDL）
    monkeypatch.setattr(schema_bs, "ensure_schema", lambda conn: "")

    # quota 缓存重建：async 返回 0
    class _QuotaEngine:
        async def rebuild_cache_from_db(self):
            return 0

    monkeypatch.setattr(quota_mod, "get_quota_engine", lambda: _QuotaEngine())

    # 环境判定为 testing ⇒ 走 init_database 分支（stub 掉建表）
    monkeypatch.setattr(settings_mod, "settings", type("S", (), {"environment": "testing"})())
    monkeypatch.setattr(core_db, "init_database", lambda: None)

    # ---- 驱动 lifespan ----
    # create_task 后 lifespan 走 SKIP_SCHEDULER 分支并在任何 await 让出前 cancel task，
    # 但 fake_loop 的记录发生在 create_task 求值实参时（同步），故退出后 calls 必有值。
    async with main_module.lifespan(main_module.app):
        await asyncio.sleep(0)  # 让事件循环跑一轮 teardown 准备

    assert calls == ["loop_called"], (
        "变异 E（启动不 create_task，改回 _sampling_queue_task=None）"
        "会让 sampling_queue_loop 从未被调用 ⇒ 本用例打红"
    )


# ============ 变异 F：queued 会被 sampling_queue_loop 真实拾取并推进 ============

async def test_queue_loop_advances_queued_run_to_terminal(engine, monkeypatch):
    """queued 运行经 sampling_queue_loop 的真实拾取路径推进到终态（不永久排队）。

    变异 F（循环空转、永不调 _process_one）⇒ queued 仍停 ⇒ 打红。
    """
    from backend.workers import sampling_queue_runner as sqr

    run_id = _make_run(engine)  # source_type=__no_adapter__ ⇒ 拾取后标 failed

    # 把 runner 的 SessionLocal 换成绑到本测试内存库的会话工厂
    monkeypatch.setattr(
        sqr, "SessionLocal", sessionmaker(bind=engine, autoflush=False, autocommit=False)
    )

    stop = asyncio.Event()

    async def _drive():
        # 跑真实循环（非直接调 expire_stale_runs / _process_one）
        task = asyncio.create_task(sampling_queue_runner.sampling_queue_loop(stop))
        try:
            # 轮询等待 queued 被拾取并推进到终态（最多 ~10s）
            deadline = asyncio.get_event_loop().time() + 10.0
            while True:
                Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
                s = Session()
                try:
                    cur = s.query(GEOSamplingRun).get(run_id).status
                finally:
                    s.close()
                if cur != "queued":
                    return cur
                if asyncio.get_event_loop().time() > deadline:
                    return cur  # 超时仍是 queued ⇒ 缺陷
                await asyncio.sleep(0.05)
        finally:
            stop.set()
            await task

    final_status = await _drive()

    assert final_status != "queued", (
        "变异 F（循环空转不拾取）会让 queued 永久停留 ⇒ 本用例打红"
    )
    # 终态：无适配器 ⇒ failed（可读失败，而非幽灵排队）
    assert final_status == "failed"


async def test_mutation_loop_skips_process_one(engine, monkeypatch):
    """变异 F 显式验证：循环内空转（processed 恒 False）⇒ queued 永久停留（打红）。"""
    from backend.workers import sampling_queue_runner as sqr

    run_id = _make_run(engine)
    monkeypatch.setattr(
        sqr, "SessionLocal", sessionmaker(bind=engine, autoflush=False, autocommit=False)
    )
    # 变异：把拾取调用替换成空转（永不拾取）
    async def _noop_to_thread(_fn, _db):
        return False

    monkeypatch.setattr(asyncio, "to_thread", _noop_to_thread)

    stop = asyncio.Event()
    task = asyncio.create_task(sampling_queue_runner.sampling_queue_loop(stop))
    await asyncio.sleep(0.3)  # 给循环几轮空转的机会
    stop.set()
    await task

    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    s = Session()
    try:
        assert s.query(GEOSamplingRun).get(run_id).status == "queued"  # 仍排队 = 缺陷态
    finally:
        s.close()
