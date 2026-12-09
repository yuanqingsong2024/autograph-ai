"""BE-3 补强：SKIP_SCHEDULER / TRENDING_SCHEDULER_ENABLED 关闭时，
**采样队列 worker 不得被一并停掉**（否则测试版线上 C-S4 依然不修复）。

缺陷原状（编排方评审发现）：
`backend/main.py` 的 lifespan 在 `SKIP_SCHEDULER` 与 `TRENDING_SCHEDULER_ENABLED`
两个 early-return 分支里都调用了 `await _stop_sampling_queue()`。
而线上测试版 `deploy/docker/docker-compose.test.yml` 明确设了 `SKIP_SCHEDULER: "true"`
⇒ 净效果 = 采样 worker 启动后立刻被 cancel ⇒ **C-S4「运行永久排队中」在线上原样存在**。

BE-3 原有用例 `test_lifespan_starts_sampling_worker` 只断言「sampling_queue_loop
被调用过」（记录点在 create_task 求值实参时，同步发生），**测不出 task 被 cancel**
⇒ 这就是原用例对该缺陷无鉴别力的原因。

本文件锁「lifespan 退出后 worker task 仍存活（未 done / 未 cancelled）」。

鉴别力：
- 变异 G：在 `SKIP_SCHEDULER` 分支里加回 `await _stop_sampling_queue()`
  → `test_skip_scheduler_does_not_stop_sampling_worker` 打红。
- 变异 H：在 `TRENDING_SCHEDULER_ENABLED` 分支里加回 `await _stop_sampling_queue()`
  → `test_trending_disabled_does_not_stop_sampling_worker` 打红。
- 还原 → 全绿。
"""
from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool


async def _run_lifespan_and_capture_worker(monkeypatch, env: dict) -> tuple[str, bool]:
    """驱动 lifespan，返回 (loop_called, worker_task_survived)。

    worker_task_survived：lifespan 退出（async with 结束）后，采样 worker task
    是否**仍未结束**（既非 done 也非 cancelled）。若被 _stop_sampling_queue 停掉，
    task 会变成 cancelled ⇒ 返回 False。
    """
    import backend.main as main_module
    import backend.core.database as core_db
    import backend.core.schema_bootstrap as schema_bs
    import backend.core.settings as settings_mod
    import backend.services.billing.pricing_service as pricing_mod
    import backend.services.quota_engine as quota_mod
    from backend.workers import sampling_queue_runner as sqr

    calls: list[str] = []
    created: list[asyncio.Task] = []

    def fake_loop(stop_event: asyncio.Event):
        calls.append("loop_called")

        async def _coro() -> None:
            try:
                await stop_event.wait()
            except asyncio.CancelledError:
                raise

        return _coro()

    monkeypatch.setattr(sqr, "sampling_queue_loop", fake_loop)
    monkeypatch.setattr(sqr, "is_worker_enabled", lambda: True)

    for k, v in env.items():
        monkeypatch.setenv(k, v)

    class _StubDBManager:
        def __init__(self):
            self.engine = create_engine(
                "sqlite://",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )

        def test_connection(self) -> bool:
            return True

    monkeypatch.setattr(main_module, "db_manager", _StubDBManager())

    class _Pricing:
        def get_plans(self):
            return []

    monkeypatch.setattr(pricing_mod, "get_pricing_service", lambda: _Pricing())
    monkeypatch.setattr(schema_bs, "ensure_schema", lambda conn: "")

    class _QuotaEngine:
        async def rebuild_cache_from_db(self):
            return 0

    monkeypatch.setattr(quota_mod, "get_quota_engine", lambda: _QuotaEngine())
    monkeypatch.setattr(
        settings_mod, "settings", type("S", (), {"environment": "testing"})()
    )
    monkeypatch.setattr(core_db, "init_database", lambda: None)

    # 捕获 lifespan 创建的采样 worker task（create_task 的结果是 task 对象）
    real_create_task = asyncio.create_task

    def _tracking_create_task(coro, *a, **k):
        task = real_create_task(coro, *a, **k)
        created.append(task)
        return task

    monkeypatch.setattr(main_module.asyncio, "create_task", _tracking_create_task)

    async with main_module.lifespan(main_module.app):
        await asyncio.sleep(0)

    # lifespan 已退出（走 teardown）。worker task 若被 stop 掉则应已结束。
    await asyncio.sleep(0)  # 让 cancel/异常有机会 settle
    worker_tasks = [t for t in created if t is not None]
    survived = False
    if worker_tasks:
        # 取最后一个创建的 task 作为采样 worker（lifespan 里它在 scheduler 之前创建）
        worker = worker_tasks[-1]
        if worker.cancelled() or worker.done():
            survived = False
        else:
            survived = True
            worker.cancel()
            try:
                await worker
            except (asyncio.CancelledError, Exception):
                pass
    return (",".join(calls), survived)


@pytest.mark.asyncio
async def test_skip_scheduler_does_not_stop_sampling_worker(monkeypatch):
    """SKIP_SCHEDULER=1（线上测试版实况）时，采样 worker 不得被 stop。

    变异 G ⇒ 打红。
    """
    called, survived = await _run_lifespan_and_capture_worker(
        monkeypatch, {"SKIP_SCHEDULER": "1"}
    )
    assert called == "loop_called", "采样 worker 应被拉起"
    assert survived is True, (
        "变异 G：在 SKIP_SCHEDULER 分支加回 await _stop_sampling_queue() "
        "⇒ lifespan 退出时 worker 已被 cancel ⇒ 本用例打红"
    )


@pytest.mark.asyncio
async def test_trending_disabled_does_not_stop_sampling_worker(monkeypatch):
    """热门话题调度器关闭（TRENDING_SCHEDULER_ENABLED 未开）时，采样 worker 不得被 stop。

    变异 H ⇒ 打红。
    """
    monkeypatch.delenv("SKIP_SCHEDULER", raising=False)
    called, survived = await _run_lifespan_and_capture_worker(
        monkeypatch, {"TRENDING_SCHEDULER_ENABLED": "0"}
    )
    assert called == "loop_called", "采样 worker 应被拉起"
    assert survived is True, (
        "变异 H：在 TRENDING_SCHEDULER_ENABLED 分支加回 await _stop_sampling_queue() "
        "⇒ lifespan 退出时 worker 已被 cancel ⇒ 本用例打红"
    )
