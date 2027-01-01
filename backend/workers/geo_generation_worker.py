"""
生成 worker — 持久生成任务领取循环

领取 queued 生成 Job：加载快照与问题 -> 调用生成服务产出内容 ->
运行四类质量门 -> 同一事务创建资产与版本。
进程重启不会丢失任务，租约过期仅允许人工重试。
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import case, func

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import (
    GEOGenerationJob,
    GEOQuestion,
)
from backend.repositories.geo_generation_repository import ready_at
from backend.services import geo_depth
from backend.services.geo_generation_job_service import (
    GeneratedAssetData,
    GEOGenerationJobService,
)
from backend.services.geo_generation_service import GEOGenerationService
from backend.services.geo_generation_snapshot import (
    UnavailableFacts,
    generation_snapshot,
)
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import make_generation_adapter
from backend.services.sampling.adapters.local_draft import LocalInputTooLarge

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


def _queue(db):
    """过期任务标记待人工重试，避免不明状态下自动重复请求模型。"""
    now = datetime.now(UTC)
    expired = (
        db.query(GEOGenerationJob)
        .filter(
            GEOGenerationJob.status == "running",
            GEOGenerationJob.lease_expires_at <= now,
        )
        .update(
            {
                "status": "failed",
                "error_code": "LEASE_EXPIRED",
                "completed_at": now,
                "error_summary": "执行超时，请核对后单独重试",
                "lease_owner": None,
                "lease_expires_at": None,
            },
            synchronize_session=False,
        )
    )
    db.commit()
    if expired:
        db.expire_all()
    return (
        db.query(GEOGenerationJob)
        .filter(
            GEOGenerationJob.status == "queued",
            ready_at(now),
        )
        .order_by(
            case(
                (GEOGenerationJob.created_at < now - timedelta(minutes=30), 2),
                else_=func.coalesce(
                    GEOGenerationJob.input_params["_priority"].as_integer(), 0
                ),
            ).desc(),
            GEOGenerationJob.created_at.asc(),
            GEOGenerationJob.id.asc(),
        )
    )


def _next_queued_job(db: object) -> GEOGenerationJob | None:
    return _queue(db).first()


def _options(job):
    return {
        **(job.input_params or {}),
        "_resume_model": ((job.quality_report or {}).get("_resume") or {}).get("model"),
    }


def _forecast(job):
    options = _options(job)
    depth = options.get("depth")
    if not depth:
        return None
    if not (options.get("_rules") or {}).get("auto_route"):
        return geo_depth.limits()[0]
    small, large = geo_depth.local.MODELS[1:]
    if options["_resume_model"] in (small, large):
        return options["_resume_model"]
    heavy = geo_depth.complex_route(
        depth, options.get("_evidence_count", 0), options.get("_voice") or {}
    )
    return large if heavy else small


@contextmanager
def _dispatch(db, recent=None):
    """Bounded same-priority backfill, before taking any lease."""
    if os.getenv("GEO_GENERATION_MODE") != "ollama":
        yield _next_queued_job(db)
        return
    adaptive = os.getenv("GEO_LOCAL_ADAPTIVE") == "1" and geo_depth.limits()[1] > 1
    slots=geo_depth.limits()[1]
    rows = _queue(db).limit(2*slots if adaptive else 1).all()
    if not rows:
        yield None
        return
    head = rows[0]
    created = head.created_at
    age = datetime.now(UTC) - (created if created.tzinfo else created.replace(tzinfo=UTC))
    priority = (head.input_params or {}).get("_priority", 0)
    if age >= timedelta(minutes=2):
        rows = [head]
    else:
        rows = [j for j in rows if (j.input_params or {}).get("_priority", 0) == priority]
        # Drain small tasks when the head is young; keep model affinity, and
        # never reorder work across priority classes or starve the oldest job.
        if adaptive and age < timedelta(seconds=30):
            rows.sort(key=lambda j:(bool(recent and _forecast(j)!=recent),
                      geo_depth.execution_weight(_options(j),slots)))
    for job in rows:
        with geo_depth.capacity(_options(job)) as free:
            if free:
                yield job
                return
    yield None


def transient(exc):
    # Only local connection failures and timeouts, never validation/lease errors.
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, (httpx.TransportError, TimeoutError)):
            return True
        exc = exc.__cause__
    return False


def _process_job(
    db: object,
    job_service: GEOGenerationJobService,
    job: GEOGenerationJob,
    worker_id: str,
    *,
    adapter=None,
) -> None:
    """领取并处理一个生成任务。"""
    claimed = job_service.claim_job(
        job.user_id,
        job.id,
        worker_id,
        1200 if (job.input_params or {}).get("depth") else LEASE_SECONDS,
    )
    if claimed is None:
        return
    owner, job_id = job.user_id, job.id

    def fail(code, summary, meter=None, *, retry=False):
        db.rollback()
        extra = {}
        params = job.input_params or {}
        retry = (retry and os.getenv("GEO_GENERATION_MODE") == "ollama"
                 and params.get("_delivery_batch") and params.get("_auto_retry") is True
                 and job.attempt_count == 1)
        if retry:
            extra["input_params"] = {**params, "_not_before": int(time.time())+60}
            code, summary = "AUTO_RETRY", "本机模型暂时不可用，一分钟后自动重试一次"
        if isinstance(meter, dict):
            from backend.services.geo_usage_history import combine
            report = job.quality_report or {}
            cost = combine(report.get("_failed_usage"), meter)
            extra["quality_report"] = {
                **report, "_failed_usage": cost, "generation_metadata": {"cost_summary": cost}
            }
        db.query(GEOGenerationJob).filter_by(
            user_id=owner,
            id=job_id,
            status="running",
            lease_owner=worker_id,
        ).update(
            {
                **extra,
                "status": "queued" if retry else "failed",
                "error_code": code,
                "error_summary": summary,
                "completed_at": None if retry else datetime.now(UTC),
                "lease_owner": None,
                "lease_expires_at": None,
            },
            synchronize_session=False,
        )
        db.commit()
        db.expire_all()

    logger.info(
        "[generation-worker] 领取 Job %s (type=%s)", job.id, job.generation_type
    )

    try:
        snapshot = generation_snapshot(
            db, owner, job.campaign_id, job.knowledge_snapshot_id
        )
    except UnavailableFacts as exc:
        fail("SNAPSHOT_NOT_FOUND", str(exc))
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
        fail("QUESTION_NOT_FOUND", "问题不属于该问题集")
        return

    dispatch = GENERATION_DISPATCH.get(job.generation_type)
    if dispatch is None:
        fail("INVALID_GENERATION_TYPE", "不支持的生成类型")
        return

    def current_claim():
        return db.query(GEOGenerationJob).filter(
            GEOGenerationJob.id == job_id,
            GEOGenerationJob.user_id == owner,
            GEOGenerationJob.status == "running",
            GEOGenerationJob.lease_owner == worker_id,
            GEOGenerationJob.lease_expires_at > datetime.now(UTC),
        )

    def check_lease():
        if not current_claim().with_entities(GEOGenerationJob.id).first():
            raise RuntimeError("任务租约已失效")

    def save_progress(state):
        # Recheck in the write itself: cancellation can race with an in-flight call.
        updated = (
            current_claim()
            .update(
                {
                    "quality_report": {
                        **history,
                        "_resume": dict(state, snapshot=snapshot.snapshot_hash)
                    }
                },
                synchronize_session=False,
            )
        )
        if updated != 1:
            db.rollback()
            raise RuntimeError("任务租约已失效")
        db.commit()
        db.expire_all()

    save_progress.check_lease = check_lease
    history = {k: v for k, v in (job.quality_report or {}).items() if k == "_failed_usage"}
    input_params = dict(job.input_params or {})
    if input_params.get("depth"):
        state = (job.quality_report or {}).get("_resume", {})
        if state.get("snapshot") != snapshot.snapshot_hash:
            state = {}
        input_params["_checkpoint"] = (state, save_progress, job.attempt_count)
    input_params["questions"] = [q.question_text for q in questions]
    try:
        if job.generation_type == "article" and input_params.get("_delivery_batch"):
            input_params["_history"] = geo_depth.corpus(db, job)
        generation_service = GEOGenerationService(
            adapter=adapter or make_generation_adapter()
        )
        generated = getattr(generation_service, dispatch)(
            snapshot, question_ids, input_params
        )
    except LocalInputTooLarge as exc:
        fail("LOCAL_INPUT_TOO_LARGE", str(exc))
        return
    except Exception as exc:  # noqa: BLE001 - adapter boundary; finalize the lease without exposing input
        logger.error("[generation-worker] Job %s 生成异常: %s", job_id, type(exc).__name__)
        fail("GENERATION_FAILED", "生成失败，请检查模型配置或重试", getattr(exc, "local_usage", None), retry=transient(exc))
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
        "knowledge_snapshot_hash": generated.get(
            "knowledge_snapshot_hash", snapshot.snapshot_hash
        ),
        "question_ids": generated.get("question_ids", question_ids),
        "metadata": generated.get("metadata", {}),
    }
    try:
        job_service.complete_success(
            owner, job_id, generated_data, lease_owner=worker_id
        )
        logger.info(
            "[generation-worker] Job %s 完成 (quality=%s)",
            job.id,
            "passed" if report.get("overall_passed") else "failed",
        )
    except Exception:
        logger.exception("[generation-worker] Job %s 落库异常", job_id)
        fail("ASSET_CREATION_FAILED", "保存草稿失败，请核对任务状态")


def run_generation_worker(max_iterations: int | None = None) -> int:
    """运行生成领取循环，返回处理的任务数。"""
    # Keep the async provider client and its connections on one loop across jobs.
    with asyncio.Runner() as runner:
        return _consume(make_generation_adapter(runner=runner), max_iterations)


def _consume(adapter, max_iterations):
    worker_id = f"{WORKER_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
    processed = 0
    recent = None
    while max_iterations is None or processed < max_iterations:
        db = SessionLocal()
        try:
            with _dispatch(db,recent) as job:
                if job is None:
                    db.rollback()
                    if max_iterations is not None:
                        break
                    time.sleep(POLL_INTERVAL_SECONDS)
                    continue
                job_service = GEOGenerationJobService(db)
                _process_job(db, job_service, job, worker_id, adapter=adapter)
                if os.getenv("GEO_LOCAL_ADAPTIVE") == "1":
                    recent = ((job.quality_report or {}).get("generation_metadata") or {}).get("model_version")
                processed += 1
        except Exception:
            logger.exception("[generation-worker] 处理任务异常，继续下一轮")
            if max_iterations is not None:
                raise
            time.sleep(POLL_INTERVAL_SECONDS)
        finally:
            db.close()
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_generation_worker()
    logger.info("[generation-worker] 共处理 %d 个任务", count)
