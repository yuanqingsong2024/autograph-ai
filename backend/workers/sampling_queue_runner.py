"""采样队列后台运行器（应用内嵌 worker）。

**根因背景（BE-3 / C-S4）**：`run_sampling_worker` 此前只在 `__main__` 被调用，
FastAPI 应用启动时从不拉起它 ⇒ 用户新建的采样/追踪器运行永远停在 `queued`（幽灵运行），
而 `_any_active_run` 又把 queued 计入「进行中」⇒ 追踪器「运行一次」永远报
「已有进行中的运行」。三种调度失效假设中，**真实根因是「任务没被拾取」**
（无 worker 进程轮询），而非调度器未注册任务、也不是状态机缺陷。

本模块把 worker 循环嵌入应用生命周期：
- 启动一个 asyncio 任务轮询 queued 运行，用 `asyncio.to_thread` 跑同步处理，
  避免阻塞事件循环；
- 每轮先做**幽灵运行超时回收**：queued 超过阈值标记 `failed`（终态），
  running 租约过期的同样终结，杜绝永久「排队中」；
- 受 `SAMPLING_WORKER_ENABLED` 环境开关控制（默认开启；测试/CI 可关闭）。
"""

from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import GEOSamplingRun

logger = logging.getLogger(__name__)

# queued 运行在此时长后仍未被拾取/完成 ⇒ 判为幽灵，终结为 failed。
# 正常情况下 worker 5 秒内就会拾取 queued；只有进程重启残留的才会触到阈值。
QUEUED_STALE_TIMEOUT = timedelta(minutes=30)
# running 运行租约过期后的额外宽限，超过即终结（正常由 reclaim 接管）。
RUNNING_STALE_TIMEOUT = timedelta(hours=2)
POLL_INTERVAL_SECONDS = 5


def expire_stale_runs(db, *, now: datetime | None = None) -> int:
    """把超时的 queued / running 采样运行终结为 failed（幽灵回收）。

    返回终结的运行数量。这是「不得永久停在排队中」的兜底闸门：
    即使 worker 因故漏拾取，超过阈值的运行也会进入可读的失败终态，
    且不再阻塞 `_any_active_run` 判定（用户可重新发起运行）。
    """
    now = now or datetime.now(timezone.utc)
    queued_cutoff = now - QUEUED_STALE_TIMEOUT
    running_cutoff = now - RUNNING_STALE_TIMEOUT

    stale = (
        db.query(GEOSamplingRun)
        .filter(
            GEOSamplingRun.status.in_(("queued", "running")),
        )
        .all()
    )
    expired = 0
    for run in stale:
        created = run.created_at
        started = run.started_at
        # created_at / started_at 可能是 naive（SQLite），统一按 UTC 比较
        created_utc = _ensure_utc(created) if created else None
        started_utc = _ensure_utc(started) if started else None

        should_expire = False
        if run.status == "queued":
            # queued 幽灵：创建时间超过阈值，或缺失创建时间（极端脏数据）时按 started/now 兜底
            if created_utc is None:
                should_expire = started_utc is None or started_utc <= queued_cutoff
            else:
                should_expire = created_utc <= queued_cutoff
        else:  # running
            # running 幽灵：优先看租约是否已过期，其次看开始时间
            lease_expired = run.lease_expires_at is not None and _ensure_utc(run.lease_expires_at) <= now
            if lease_expired:
                should_expire = True
            elif started_utc is not None:
                should_expire = started_utc <= running_cutoff
            elif created_utc is not None:
                should_expire = created_utc <= running_cutoff

        if should_expire:
            run.status = "failed"
            run.error_code = "RUN_EXPIRED"
            # BE-R1-4（C-S4）：幽灵运行被回收后必须留下可读原因，否则列表只显示
            # 「失败」而无任何指引，用户无法判断该去启用问题集还是等超时重试。
            run.error_summary = (
                "运行长时间无进展，已自动过期（排队超时或执行租约失效）。"
                "请确认采样 worker 是否在运行，然后重新发起运行"
            )[:200]
            run.completed_at = now
            run.lease_owner = None
            run.lease_expires_at = None
            expired += 1

    if expired:
        db.commit()
        logger.warning("[sampling-queue] 已回收 %d 个幽灵运行（超时终结为 failed）", expired)
    return expired


def _ensure_utc(dt: datetime) -> datetime:
    """把可能 naive 的 datetime 统一为 UTC-aware，便于跨库比较。"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _process_one(db) -> bool:
    """拾取并处理一个 queued 运行（同步，跑在线程池）。返回是否处理了任务。"""
    from backend.services.geo_sampling_service import GEOSamplingService
    from backend.services.sampling.bootstrap import register_sampling_adapters
    from backend.workers.geo_sampling_worker import _next_queued_run, _process_run
    import uuid

    # 与 run_sampling_worker 对齐：处理前确保适配器已注册。
    # 此前遗漏导致内嵌 worker 拾取 queued 运行后因 registry 空
    # 立即标 failed「无适配器」，运行看似推进实则全失败。
    register_sampling_adapters()

    run = _next_queued_run(db)
    if run is None:
        return False
    service = GEOSamplingService(db)
    worker_id = f"sampling-queue-{uuid.uuid4().hex[:8]}"
    _process_run(db, service, run, worker_id)
    return True


async def sampling_queue_loop(stop_event: asyncio.Event) -> None:
    """应用内采样队列主循环。

    每轮：① 回收幽灵运行；② 拾取一个 queued 运行并在线程池处理（同步 DB/适配器
    调用不阻塞事件循环）；③ 无任务时等待轮询间隔或停止信号。
    """
    logger.info("[sampling-queue] 采样队列后台运行器启动")
    while not stop_event.is_set():
        try:
            db = SessionLocal()
            try:
                expire_stale_runs(db)
                processed = await asyncio.to_thread(_process_one, db)
            finally:
                db.close()
            if not processed:
                await _wait(stop_event, POLL_INTERVAL_SECONDS)
            else:
                # 立刻看看还有没有下一个 queued，尽量排空积压
                await asyncio.sleep(0)
        except asyncio.CancelledError:
            break
        except Exception:  # noqa: BLE001 — 顶层兜底，单轮异常不终止循环
            logger.exception("[sampling-queue] 处理任务异常，继续下一轮")
            await _wait(stop_event, POLL_INTERVAL_SECONDS)
    logger.info("[sampling-queue] 采样队列后台运行器停止")


async def _wait(stop_event: asyncio.Event, timeout: float) -> None:
    """等待停止信号或超时。"""
    try:
        await asyncio.wait_for(stop_event.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        pass


def is_worker_enabled() -> bool:
    """是否启用应用内采样 worker（默认开启，可用 SAMPLING_WORKER_ENABLED=0 关闭）。"""
    raw = os.getenv("SAMPLING_WORKER_ENABLED", "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}
