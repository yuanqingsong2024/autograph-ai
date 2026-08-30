"""
生成 worker — 持久生成任务领取循环

领取 queued 生成 Job：加载快照与问题 -> 调用生成服务产出内容 ->
运行四类质量门 -> 同一事务创建资产与版本。
进程重启不会丢失任务，租约过期可重领。
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import (
    GEOGenerationJob,
    GEOKnowledgeSnapshot,
    GEOQuestion,
)
from backend.services.geo_generation_job_service import (
    GEOGenerationJobService,
    GeneratedAssetData,
)
from backend.services.geo_generation_service import GEOGenerationService
from backend.services.sampling.adapters.generation import make_generation_adapter
from backend.services.geo_quality_gate_service import GEOQualityGateService

logger = logging.getLogger(__name__)

WORKER_ID_PREFIX = "generation-worker"
LEASE_SECONDS = 300
POLL_INTERVAL_SECONDS = 5
GENERATION_DISPATCH = {
    "article": "generate_article",
    "faq": "generate_faq",
    "product_comparison": "generate_product_comparison",
    "video_script": "generate_video_script",
}


def _next_queued_job(db: object) -> Optional[GEOGenerationJob]:
    """找出最早入队且未领取（或租约过期）的生成任务。"""
    now = datetime.now(timezone.utc)
    return (
        db.query(GEOGenerationJob)
        .filter(
            GEOGenerationJob.status == "queued",
        )
        .order_by(GEOGenerationJob.created_at.asc())
        .first()
    )


def _process_job(
    db: object,
    job_service: GEOGenerationJobService,
    job: GEOGenerationJob,
    worker_id: str,
) -> None:
    """领取并处理一个生成任务。"""
    claimed = job_service.claim_job(job.user_id, job.id, worker_id, LEASE_SECONDS)
    if claimed is None:
        return
    logger.info("[generation-worker] 领取 Job %s (type=%s)", job.id, job.generation_type)

    snapshot = (
        db.query(GEOKnowledgeSnapshot)
        .filter(
            GEOKnowledgeSnapshot.id == job.knowledge_snapshot_id,
            GEOKnowledgeSnapshot.user_id == job.user_id,
        )
        .first()
    )
    if snapshot is None:
        job_service.fail_job(job.user_id, job.id, "SNAPSHOT_NOT_FOUND", "知识快照不存在")
        return

    question_ids = list(job.question_ids or [])
    questions = (
        db.query(GEOQuestion)
        .filter(
            GEOQuestion.id.in_(question_ids),
            GEOQuestion.user_id == job.user_id,
            GEOQuestion.question_set_id == job.question_set_id,
        )
        .order_by(GEOQuestion.position.asc())
        .all()
    )
    if len(questions) != len(question_ids):
        job_service.fail_job(job.user_id, job.id, "QUESTION_NOT_FOUND", "问题不属于该问题集")
        return

    dispatch = GENERATION_DISPATCH.get(job.generation_type)
    if dispatch is None:
        job_service.fail_job(job.user_id, job.id, "INVALID_GENERATION_TYPE", "不支持的生成类型")
        return

    input_params = dict(job.input_params or {})
    try:
        generation_service = GEOGenerationService(adapter=make_generation_adapter())
        generated = getattr(generation_service, dispatch)(snapshot, question_ids, input_params)
    except Exception as exc:  # noqa: BLE001 — 生成异常统一转为任务失败
        logger.exception("[generation-worker] Job %s 生成异常", job.id)
        job_service.fail_job(job.user_id, job.id, "GENERATION_FAILED", str(exc)[:200])
        return

    quality_service = GEOQualityGateService()
    report = quality_service.evaluate(
        snapshot,
        dict(generated),
        job.generation_type,
    )

    generated_data: GeneratedAssetData = {
        "title": generated["title"],
        "content": generated["content"],
        "structured_fields": generated.get("structured_fields", {}),
        "quality_report": dict(report),
        "knowledge_snapshot_hash": generated.get("knowledge_snapshot_hash", snapshot.snapshot_hash),
        "question_ids": generated.get("question_ids", question_ids),
        "metadata": generated.get("metadata", {}),
    }
    try:
        job_service.complete_success(job.user_id, job.id, generated_data)
        logger.info(
            "[generation-worker] Job %s 完成 (quality=%s)",
            job.id,
            "passed" if report.get("overall_passed") else "failed",
        )
    except Exception as exc:  # noqa: BLE001 — 落库异常统一转为任务失败
        logger.exception("[generation-worker] Job %s 落库异常", job.id)
        job_service.fail_job(job.user_id, job.id, "ASSET_CREATION_FAILED", str(exc)[:200])


def run_generation_worker(max_iterations: Optional[int] = None) -> int:
    """运行生成领取循环，返回处理的任务数。"""
    worker_id = f"{WORKER_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
    processed = 0
    while max_iterations is None or processed < max_iterations:
        db = SessionLocal()
        try:
            job = _next_queued_job(db)
            if job is None:
                if max_iterations is not None:
                    break
                time.sleep(POLL_INTERVAL_SECONDS)
                continue
            job_service = GEOGenerationJobService(db)
            _process_job(db, job_service, job, worker_id)
            processed += 1
        except Exception:  # noqa: BLE001 — worker 顶层兜底
            logger.exception("[generation-worker] 处理任务异常，继续下一轮")
        finally:
            db.close()
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_generation_worker()
    logger.info("[generation-worker] 共处理 %d 个任务", count)