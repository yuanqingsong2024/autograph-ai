"""
采样 worker — 持久任务领取循环

处理 queued 状态的采样 Run：领取租约、逐问题采样、结果与证据立即落库。
进程重启不会丢失任务：租约过期后其他 worker 可以重领。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import GEOQuestion, GEOSamplingRun
from backend.schemas.geo_trusted import EvidenceAttachmentCreate, SamplingResultCreate
from backend.services.geo_sampling_service import GEOSamplingService
from backend.services.sampling.bootstrap import register_sampling_adapters
from backend.services.sampling.registry import registry

logger = logging.getLogger(__name__)

WORKER_ID_PREFIX = "sampling-worker"
LEASE_DURATION = timedelta(minutes=15)
POLL_INTERVAL_SECONDS = 5


def collect_first_envelope(adapter: Any, request: Any) -> Any | None:
    """同步收集 async 采样适配器的首个结果包。

    adapter.sample 是 async generator；worker 主循环为同步，这里用
    asyncio.run 迭代一次并关闭生成器，返回首个 SamplingEnvelope。
    """
    import asyncio

    async def _collect() -> Any | None:
        async_gen = adapter.sample(request)
        try:
            try:
                return await async_gen.__anext__()
            except StopAsyncIteration:
                return None
        finally:
            await async_gen.aclose()

    return asyncio.run(_collect())


def _next_queued_run(db: object) -> Optional[GEOSamplingRun]:
    """找出最早入队且未领取（或租约过期）的采样运行。"""
    now = datetime.now(timezone.utc)
    return (
        db.query(GEOSamplingRun)
        .filter(
            GEOSamplingRun.status == "queued",
        )
        .order_by(GEOSamplingRun.created_at.asc())
        .first()
    )


def _process_run(db: object, service: GEOSamplingService, run: GEOSamplingRun, worker_id: str) -> None:
    """领取并处理一个采样运行。"""
    claimed = service.claim_run(run.user_id, run.id, worker_id, LEASE_DURATION)
    if claimed is None:
        return
    logger.info("[sampling-worker] 领取 Run %s (source_type=%s)", run.id, run.source_type)

    adapter = registry.get(run.source_type)
    if adapter is None:
        service.update_run_status(
            run.user_id, run.id, "failed",
            now=datetime.now(timezone.utc),
        )
        logger.error("[sampling-worker] Run %s 无适配器 source_type=%s", run.id, run.source_type)
        return

    # AI 可见度追踪分支（架构方案 §4.3）：config_snapshot.ai_visibility 标记的 run
    # 走 GeoAIVisibilityService.process_ai_visibility_run —— 复用 GEOAISearchAdapter
    # 提示词模式解析品牌提及/引用并落观测/来源；普通采样 run 行为不变。
    snapshot = run.config_snapshot or {}
    if snapshot.get("ai_visibility"):
        from backend.services.geo_ai_visibility_service import GeoAIVisibilityService

        logger.info("[sampling-worker] Run %s 为 AI Visibility 追踪 run，走新分支", run.id)
        ai_service = GeoAIVisibilityService(db)
        ai_service.process_ai_visibility_run(service, run)
        return

    questions = (
        db.query(GEOQuestion)
        .filter(
            GEOQuestion.user_id == run.user_id,
            GEOQuestion.question_set_id == run.question_set_id,
            GEOQuestion.is_active.is_(True),
        )
        .order_by(GEOQuestion.position.asc())
        .all()
    )
    if not questions:
        service.update_run_status(run.user_id, run.id, "failed", now=datetime.now(timezone.utc))
        logger.error("[sampling-worker] Run %s 无活跃问题", run.id)
        return

    succeeded = 0
    failed = 0
    now = datetime.now(timezone.utc)
    for question in questions:
        request = type(
            "Request",
            (),
            {
                "run_id": run.id,
                "user_id": run.user_id,
                "question": type(
                    "Q", (), {
                        "id": question.id,
                        "question_text": question.question_text,
                        "locale": question.locale,
                        "intent": question.intent,
                        "target_entity": question.target_entity,
                    }
                )(),
                "config_hash": run.config_hash,
                "window_start": run.window_start,
                "window_end": run.window_end,
                "provider": run.provider,
                "platform": run.platform,
                "model": run.model,
            },
        )()
        envelope = None
        try:
            envelope = collect_first_envelope(adapter, request)
        except Exception as exc:  # noqa: BLE001 — 适配器外部异常统一降级
            logger.exception("[sampling-worker] Run %s 采样异常", run.id)
            envelope = type(
                "Env", (),
                {
                    "status": "failed",
                    "answer_text": None,
                    "brand_mentioned": None,
                    "brand_rank": None,
                    "has_parseable_citation": None,
                    "verified_fact_correct": 0,
                    "verified_fact_total": 0,
                    "parser_version": "1.0",
                    "evidence": [],
                    "error_code": "SAMPLING_EXCEPTION",
                    "error_summary": str(exc)[:200],
                    "raw_metadata": {},
                },
            )()

        if envelope is None:
            envelope = type(
                "Env", (),
                {
                    "status": "unparseable",
                    "answer_text": None,
                    "brand_mentioned": None,
                    "brand_rank": None,
                    "has_parseable_citation": None,
                    "verified_fact_correct": 0,
                    "verified_fact_total": 0,
                    "parser_version": "1.0",
                    "evidence": [],
                    "error_code": "EMPTY_RESPONSE",
                    "error_summary": "适配器未返回任何结果",
                    "raw_metadata": {},
                },
            )()

        result = service.add_result(
            run.user_id,
            run.id,
            SamplingResultCreate(
                question_id=question.id,
                status=envelope.status,
                answer_text=envelope.answer_text,
                brand_mentioned=envelope.brand_mentioned,
                brand_rank=envelope.brand_rank,
                has_parseable_citation=envelope.has_parseable_citation,
                verified_fact_correct=envelope.verified_fact_correct,
                verified_fact_total=envelope.verified_fact_total,
                parser_version=envelope.parser_version,
                raw_metadata=envelope.raw_metadata,
                error_code=envelope.error_code,
                error_summary=envelope.error_summary,
                sampled_at=now,
            ),
        )
        for evidence in envelope.evidence:
            service.add_evidence(
                run.user_id,
                EvidenceAttachmentCreate(
                    run_id=run.id,
                    result_id=result.id,
                    evidence_type=evidence.evidence_type,
                    storage_key=evidence.storage_key,
                    content=evidence.storage_key.encode("utf-8"),
                    mime_type=evidence.mime_type,
                    retention_until=now + timedelta(days=90),
                ),
            )
        if envelope.status == "succeeded":
            succeeded += 1
        else:
            failed += 1

    final_status = "succeeded" if failed == 0 else "partial_failed"
    if succeeded == 0:
        final_status = "failed"
    service.update_run_status(run.user_id, run.id, final_status, now=datetime.now(timezone.utc))
    logger.info(
        "[sampling-worker] Run %s 完成: %s (成功=%d 失败=%d)",
        run.id, final_status, succeeded, failed,
    )


def run_sampling_worker(max_iterations: Optional[int] = None) -> int:
    """运行采样领取循环，返回处理的任务数。

    max_iterations 用于测试环境单次执行；生产环境传入 None 无限循环。
    """
    import uuid

    register_sampling_adapters()
    worker_id = f"{WORKER_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
    processed = 0
    while max_iterations is None or processed < max_iterations:
        db = SessionLocal()
        try:
            run = _next_queued_run(db)
            if run is None:
                if max_iterations is not None:
                    break
                time.sleep(POLL_INTERVAL_SECONDS)
                continue
            service = GEOSamplingService(db)
            _process_run(db, service, run, worker_id)
            processed += 1
        except Exception:  # noqa: BLE001 — worker 顶层兜底，防止单任务崩溃整个循环
            logger.exception("[sampling-worker] 处理任务异常，继续下一轮")
        finally:
            db.close()
    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run_sampling_worker()
    logger.info("[sampling-worker] 共处理 %d 个任务", count)