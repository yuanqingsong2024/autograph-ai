"""
报告 worker — 持久报告任务领取循环

领取 queued 状态的报告任务，调用 GEOReportService 生成 CSV/JSON 内容
并回写数据库（content + download_token + 状态）。重启不丢失任务。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Optional

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import GEOReportJob
from backend.services.geo_report_service import GEOReportService

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 5


def _next_queued_report(db: object) -> Optional[GEOReportJob]:
    """找出最早入队且尚未生成的报告任务。"""
    return (
        db.query(GEOReportJob)
        .filter(GEOReportJob.status == "queued")
        .order_by(GEOReportJob.created_at.asc())
        .first()
    )


def _process_report(db: object, service: GEOReportService, job: GEOReportJob) -> None:
    """生成一个报告任务的内容并回写数据库。"""
    try:
        service.generate_report(job.user_id, job.id, job.format)
        logger.info("[report-worker] 报告 %s 生成完成 (format=%s)", job.id, job.format)
    except Exception as exc:  # noqa: BLE001 — 单任务失败标记错误并继续
        logger.exception("[report-worker] 报告 %s 生成失败", job.id)
        job.status = "failed"
        job.error_code = "REPORT_GENERATION_FAILED"
        job.error_summary = str(exc)[:200]
        job.updated_at = datetime.now(timezone.utc)
        db.commit()


def run_report_worker(max_iterations: Optional[int] = None) -> int:
    """运行报告领取循环，返回处理的报告数。"""
    processed = 0
    while max_iterations is None or processed < max_iterations:
        db = SessionLocal()
        try:
            job = _next_queued_report(db)
            if job is None:
                if max_iterations is not None:
                    break
                time.sleep(POLL_INTERVAL_SECONDS)
                continue
            service = GEOReportService(db)
            _process_report(db, service, job)
            processed += 1
        except Exception:  # noqa: BLE001 — worker 顶层兜底
            logger.exception("[report-worker] 处理报告异常，继续下一轮")
        finally:
            db.close()
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_report_worker()
    logger.info("[report-worker] 共处理 %d 个报告", count)