"""
监测 worker — 调度领取循环

定期领取到期监测计划：触发同题集复测，计算下一次 UTC 执行时间。
进程重启不会丢失任务，到期计划可被重新领取。
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.core.database import SessionLocal
from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository

logger = logging.getLogger(__name__)

WORKER_ID_PREFIX = "monitoring-worker"
LEASE_SECONDS = 300
POLL_INTERVAL_SECONDS = 5


def _advance_next_run(schedule: object, interval_rule: str, timezone_name: str) -> Optional[datetime]:
    """按 interval_rule 计算下一次执行时间（UTC）。"""
    try:
        local_now = datetime.now(timezone.utc).astimezone(ZoneInfo(timezone_name))
    except ZoneInfoNotFoundError:
        return None
    rule = interval_rule.strip().lower()
    intervals = {
        "hourly": timedelta(hours=1),
        "daily": timedelta(days=1),
        "weekly": timedelta(weeks=1),
        "monthly": timedelta(days=30),
    }
    interval = intervals.get(rule)
    if interval is None and rule.startswith("every:"):
        try:
            interval = timedelta(seconds=int(rule.removeprefix("every:")))
        except ValueError:
            return None
    if interval is None or interval.total_seconds() <= 0:
        return None
    return (local_now + interval).astimezone(timezone.utc)


def _trigger_retest_from_api(schedule_id: int, schedule: object) -> None:
    """调用监测服务触发复测（复用已有 trigger_retest 状态机）。"""
    from datetime import datetime as _dt
    from backend.schemas.geo_trusted import MonitoringRunCreate

    try:
        from backend.services.geo_monitoring_service import GEOMonitoringService

        with SessionLocal() as db:
            service = GEOMonitoringService(db)
            window_end = _dt.now(timezone.utc)
            window_start = window_end - timedelta(hours=1)
            service.trigger_retest(
                getattr(schedule, "user_id"),
                schedule_id,
                MonitoringRunCreate(window_start=window_start, window_end=window_end),
            )
            # advance next_run_at（避免同一窗口重复触发）
            next_run = _advance_next_run(
                schedule,
                getattr(schedule, "interval_rule", "daily"),
                getattr(schedule, "timezone", "Asia/Shanghai"),
            )
            if next_run is not None:
                from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository

                repo = GEOMonitoringRepository(db)
                repo.update_schedule(
                    getattr(schedule, "user_id"),
                    schedule_id,
                    next_run_at=next_run,
                )
            logger.info("[monitoring-worker] 计划 %s 复测已触发", schedule_id)
    except Exception as exc:  # noqa: BLE001 — 单体复测失败记录并继续
        logger.exception("[monitoring-worker] 计划 %s 触发复测失败: %s", schedule_id, exc)


def run_monitoring_worker(max_iterations: Optional[int] = None) -> int:
    """运行监测领取循环，返回处理的计划数。"""
    worker_id = f"{WORKER_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
    processed = 0
    while max_iterations is None or processed < max_iterations:
        with SessionLocal() as db:
            try:
                repo = GEOMonitoringRepository(db)
                schedule = repo.claim_due_schedule(worker_id, lease_seconds=LEASE_SECONDS)
                if schedule is None:
                    if max_iterations is not None:
                        break
                    time.sleep(POLL_INTERVAL_SECONDS)
                    continue
                _trigger_retest_from_api(getattr(schedule, "id"), schedule)
                processed += 1
            except Exception:  # noqa: BLE001 — worker 顶层兜底
                logger.exception("[monitoring-worker] 处理计划异常，继续下一轮")
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_monitoring_worker()
    logger.info("[monitoring-worker] 共处理 %d 个计划", count)