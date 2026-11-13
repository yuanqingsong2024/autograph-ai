"""AI 可见度追踪调度 worker（F-07）。

仿 geo_monitoring_worker 领取模式，独立进程/线程运行，不混入现有 worker：
- 领取过滤（架构方案 §8）：enabled == True AND next_run_at <= now；
  **enabled=false 的追踪器不被领取**
- 领取后：
  1. 配额预检（QuotaFeature.AI_VISIBILITY_SAMPLE）：不足 →
     last_skip_reason=INSUFFICIENT_CREDITS + 按 interval 推进 next_run_at + 不创建 run；
  2. 创建 GEOSamplingRun：purpose=baseline（无 last_run）或 retest（有 last_run）；
     config_snapshot 带 ai_visibility.tracker_id；预建 pending observations；
  3. 记录 last_run_id、推进 next_run_at。
创建的 run 入队 queued，由现有 geo_sampling_worker 领取执行（其新分支见
geo_sampling_worker._process_run 的 ai_visibility 判断）。
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from backend.core.database import SessionLocal
from backend.repositories.geo_ai_visibility_repository import GeoAIVisibilityRepository
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService, GeoAIVisibilityError

logger = logging.getLogger(__name__)

WORKER_ID_PREFIX = "ai-visibility-worker"
LEASE_SECONDS = 300
POLL_INTERVAL_SECONDS = 5

_INTERVAL_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}


def _advance_next_run(schedule_interval: str, now: datetime) -> datetime:
    """按 schedule_interval 推进下一次运行时间（UTC）。"""
    days = _INTERVAL_DAYS.get((schedule_interval or "weekly").lower(), 7)
    return now + timedelta(days=days)


def _quota_available(user_id: int) -> bool:
    """配额预检（QuotaFeature.AI_VISIBILITY_SAMPLE）。

    返回 False 表示额度不足（或主体额度为 0 禁用）；异常时按「不可用」处理，
    由上层记录 INSUFFICIENT_CREDITS 并推进（对齐 OpenSEO Q-02 语义）。
    """
    try:
        from backend.middleware.quota_middleware import check_quota
        from backend.services.quota_engine import QuotaFeature

        import asyncio

        async def _check() -> dict:
            return await check_quota({"id": user_id}, QuotaFeature.AI_VISIBILITY_SAMPLE)

        usage = asyncio.run(_check())
        limit = int(usage.get("limit") or 0)
        used = int(usage.get("used") or 0)
        if limit == 0:
            return False
        if limit < 0:
            return True
        return used < limit
    except Exception:  # noqa: BLE001 — 配额检查失败视为不可用（保守跳过）
        logger.exception("[ai-visibility-worker] 配额预检失败 user=%s", user_id)
        return False


def _dispatch_tracker_run(db: object, tracker) -> None:
    """为一个到期追踪器创建采样运行（配额预检 → create_run → 推进 next_run_at）。"""
    service = GeoAIVisibilityService(db)
    now = datetime.now(timezone.utc)
    if not _quota_available(getattr(tracker, "user_id")):
        tracker.last_skip_reason = "INSUFFICIENT_CREDITS"
        tracker.next_run_at = _advance_next_run(getattr(tracker, "schedule_interval", "weekly"), now)
        tracker.updated_at = now
        db.commit()
        logger.info(
            "[ai-visibility-worker] 追踪器 %s 配额不足，跳过并推进 next_run_at（last_skip_reason=INSUFFICIENT_CREDITS）",
            tracker.id,
        )
        return
    purpose = "retest" if getattr(tracker, "last_run_id", None) is not None else "baseline"
    try:
        run = service.create_run(
            getattr(tracker, "user_id"),
            tracker.id,
            purpose=purpose,
            now=now,
        )
        tracker.last_run_id = run.id
        tracker.last_skip_reason = None
        tracker.next_run_at = _advance_next_run(getattr(tracker, "schedule_interval", "weekly"), now)
        tracker.updated_at = now
        db.commit()
        logger.info(
            "[ai-visibility-worker] 追踪器 %s 到期，创建 %s run %s，next_run_at 推进至 %s",
            tracker.id, purpose, run.id, tracker.next_run_at,
        )
    except GeoAIVisibilityError as exc:
        # 状态机冲突（如已有进行中 run）—— 记录跳过原因并推进，避免死循环
        tracker.last_skip_reason = (exc.error_code or "SKIP")[:64]
        tracker.next_run_at = _advance_next_run(getattr(tracker, "schedule_interval", "weekly"), now)
        tracker.updated_at = now
        db.commit()
        logger.warning("[ai-visibility-worker] 追踪器 %s 调度创建 run 失败: %s", tracker.id, exc.message)
    except Exception:  # noqa: BLE001 — 单追踪器失败不阻塞循环
        logger.exception("[ai-visibility-worker] 追踪器 %s 调度创建 run 异常", tracker.id)


def run_ai_visibility_worker(max_iterations: Optional[int] = None) -> int:
    """运行 AI Visibility 调度领取循环，返回处理数。"""
    repo: Optional[GeoAIVisibilityRepository] = None
    worker_id = f"{WORKER_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
    processed = 0
    while max_iterations is None or processed < max_iterations:
        db = SessionLocal()
        try:
            repo = GeoAIVisibilityRepository(db)
            tracker = repo.claim_due_tracker(worker_id, lease_seconds=LEASE_SECONDS)
            if tracker is None:
                if max_iterations is not None:
                    break
                time.sleep(POLL_INTERVAL_SECONDS)
                continue
            _dispatch_tracker_run(db, tracker)
            processed += 1
        except Exception:  # noqa: BLE001 — worker 顶层兜底
            logger.exception("[ai-visibility-worker] 处理追踪器异常，继续下一轮")
        finally:
            db.close()
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_ai_visibility_worker()
    logger.info("[ai-visibility-worker] 共处理 %d 个追踪器", count)