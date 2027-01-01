"""
报告 worker — 持久报告任务领取循环

领取 queued 状态的报告任务，调用 GEOReportService 生成 CSV/JSON/HTML 内容
并回写数据库（content + download_token + 状态）。重启不丢失任务。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, or_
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
        .filter(or_(GEOReportJob.status == "queued",
                    and_(GEOReportJob.status == "running",
                         GEOReportJob.updated_at < datetime.now(timezone.utc) - timedelta(minutes=15))))
        .order_by(GEOReportJob.created_at.asc())
        .first()
    )


def _process_report(db: object, service: GEOReportService, job: GEOReportJob) -> None:
    """生成一个报告任务的内容并回写数据库。"""
    # 条件领取和完成处于同一事务，进程中断则回滚，旧版 running 可超时接管。
    job_id, old_status, stamp = job.id, job.status, job.updated_at
    if old_status not in ("queued", "running"):
        return
    try:
        claimed = db.query(GEOReportJob).filter_by(id=job_id, status=old_status, updated_at=stamp).update(
            {"status": "running", "updated_at": datetime.now(timezone.utc)}, synchronize_session=False)
        if not claimed:
            db.rollback()
            return
        service.generate_report(job.user_id, job.id, job.format)
        started = job.created_at
        if started.tzinfo is None:
            started = started.replace(tzinfo=timezone.utc)
        elapsed = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
        logger.info("[report-worker] report_id=%s campaign_id=%s run_ids=%s format=%s elapsed_ms=%s",
                    job.id, job.campaign_id, job.run_ids, job.format, max(0, elapsed))
    except Exception:  # noqa: BLE001 — 单任务失败标记错误并继续
        logger.exception("[report-worker] 报告 %s 生成失败", job_id)
        db.rollback()
        db.query(GEOReportJob).filter_by(id=job_id, status=old_status, updated_at=stamp).update({
            "status": "failed", "error_code": "REPORT_GENERATION_FAILED",
            "error_summary": "报告生成失败，请核对采样范围后重新导出", "updated_at": datetime.now(timezone.utc),
        }, synchronize_session=False)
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