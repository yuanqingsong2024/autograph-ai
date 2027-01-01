"""
采样 worker — 持久任务领取循环

处理 queued 状态的采样 Run：领取租约、逐问题采样、结果与证据立即落库。
进程重启不会丢失任务：租约过期后其他 worker 可以重领。
"""

from __future__ import annotations

import logging
from sqlalchemy import and_, or_
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from backend.core.database import SessionLocal
from backend.models.geo_trusted_models import GEOQuestion, GEOSamplingRun, GEOSamplingResult
from backend.schemas.geo_trusted import EvidenceAttachmentCreate, SamplingResultCreate
from backend.services.geo_model_errors import ERROR_MESSAGES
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
            or_(GEOSamplingRun.status == "queued",
                and_(GEOSamplingRun.status == "running", GEOSamplingRun.lease_expires_at <= now)),
        )
        .order_by(GEOSamplingRun.created_at.asc())
        .first()
    )


def _fail_run(
    service: GEOSamplingService,
    run: GEOSamplingRun,
    *,
    code: str,
    summary: str,
) -> None:
    """把运行终结为 failed，并**同时**写入可读失败原因（C-S4）。

    ⛔ 修复前失败分支只迁移状态、不写 error_code/error_summary ⇒ 运行列表显示
    「失败 0/1」却没有任何原因可读，用户无法自助判断该去配什么。
    error_summary 一律为可读中文；调用方传空串时兜底成通用可读文案。
    """
    reason = (summary or "").strip() or "采样执行失败，但未产生可读原因（请检查后端服务日志）"
    service.update_run_status(
        run.user_id,
        run.id,
        "failed",
        now=datetime.now(timezone.utc),
        error_code=code,
        error_summary=reason,
    )
    logger.error("[sampling-worker] Run %s 终结为 failed：%s (%s)", run.id, reason, code)


def _process_run(db: object, service: GEOSamplingService, run: GEOSamplingRun, worker_id: str) -> None:
    """领取并处理一个采样运行。"""
    claim = service.lease_recovery if getattr(run, "status", None) == "running" else service.claim_run
    claimed = claim(run.user_id, run.id, worker_id, LEASE_DURATION)
    if claimed is None:
        return
    logger.info("[sampling-worker] 领取 Run %s (source_type=%s)", run.id, run.source_type)

    if isinstance(run, GEOSamplingRun) and "delivery_org_id" not in (run.config_snapshot or {}):
        from backend.services.org_context import get_user_org_by_db

        org = get_user_org_by_db(db, run.user_id)
        run.config_snapshot = {**(run.config_snapshot or {}), "delivery_org_id": (org or {}).get("id")}
        db.commit()

    adapter = registry.get(run.source_type)
    if adapter is None:
        # BE-R1-4：失败必须带可读原因。修复前这里只迁移状态不写 error_summary，
        # 运行列表显示「失败 0/1」却无任何原因（C-S4）。
        _fail_run(
            service,
            run,
            code="ADAPTER_NOT_CONFIGURED",
            summary=(
                f"未配置 {run.source_type} 采样适配器，无法执行本次采样。"
                "请在部署配置中启用对应适配器后重试"
            ),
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
        # BE-R1-4：无活跃问题同样必须带可读原因（此前只迁移状态、无原因）
        _fail_run(
            service,
            run,
            code="NO_ACTIVE_QUESTIONS",
            summary=(
                "该采样运行对应的问题集中没有启用中的问题，无法执行采样。"
                "请在问题集中启用至少一个问题后重新发起运行"
            ),
        )
        logger.error("[sampling-worker] Run %s 无活跃问题", run.id)
        return

    from backend.services.geo_budget import LIMIT_REASON, reserve, settle
    succeeded = 0
    failed = 0
    first_error_code: str | None = None
    first_error_summary: str | None = None
    now = datetime.now(timezone.utc)
    campaign = getattr(run, "campaign", None) if run.source_type == "model_api" else None
    brand = campaign.brand_profile if campaign else None
    locked = snapshot.get("monthly") or {}
    aliases = locked.get("aliases", brand.aliases if brand else None)
    if isinstance(aliases, dict):
        aliases = aliases.get("aliases")
    previous = {}
    if getattr(run, "attempt_count", 1) > 1:
        previous = {r.question_id: r for r in db.query(GEOSamplingResult).filter_by(
            run_id=run.id, user_id=run.user_id).all()}
    for question in questions:
        if question.id in previous:
            row = previous[question.id]
            if row.status == "succeeded" and row.evidence:
                succeeded += 1
            else:
                failed += 1
                first_error_code = first_error_code or row.error_code or "INCOMPLETE_RESULT"
                first_error_summary = first_error_summary or row.error_summary or "恢复时发现缺失证据，请重新采样"
            continue
        if isinstance(run, GEOSamplingRun):
            alive = db.query(GEOSamplingRun).filter_by(
                id=run.id, status="running", lease_owner=worker_id,
            ).update({"lease_expires_at": datetime.now(timezone.utc) + LEASE_DURATION}, synchronize_session=False)
            db.commit()
            if not alive:
                return
        request = type(
            "Request",
            (),
            {
                "run_id": run.id,
                "campaign_id": getattr(run, "campaign_id", None),
                "organization_id": snapshot.get("delivery_org_id"),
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
                "locked_model": (snapshot.get("monthly") or {}).get("model"),
                "brand_name": locked.get("brand") or (brand.canonical_name if brand else None),
                "brand_aliases": tuple(aliases or ()),
            },
        )()
        reservation = None
        if isinstance(run, GEOSamplingRun) and run.source_type == "model_api":
            reservation = reserve(db, run, question.id)
            if reservation is None:
                failed = len(questions) - succeeded
                first_error_code, first_error_summary = "BUDGET_EXHAUSTED", LIMIT_REASON
                break
        envelope = None
        try:
            envelope = collect_first_envelope(adapter, request)
        except Exception:  # noqa: BLE001 — 适配器外部异常统一降级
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
                    "error_summary": "采样执行异常，请检查模型配置后重试",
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

        if reservation is not None:
            metadata = envelope.raw_metadata or {}
            settle(db, reservation, metadata.get("delivery"), metadata.get("model"), envelope.status == "succeeded")
        reason = (envelope.error_summary or "").strip() or ERROR_MESSAGES.get(envelope.error_code)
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
                error_summary=reason,
                sampled_at=datetime.now(timezone.utc),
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
                    content=getattr(evidence, "content", None) or evidence.storage_key.encode("utf-8"),
                    mime_type=evidence.mime_type,
                    retention_until=now + timedelta(days=90),
                ),
            )
        if envelope.status == "succeeded":
            succeeded += 1
        else:
            failed += 1
            # BE-R1-4：记住首个失败的可读原因，供运行终态落库（C-S4 要求失败有原因）
            if first_error_summary is None:
                first_error_code = getattr(envelope, "error_code", None) or "SAMPLING_FAILED"
                first_error_summary = (
                    reason or f"第 {failed} 个问题采样失败，适配器未返回可读原因"
                )

    final_status = "succeeded" if failed == 0 else "partial_failed"
    if succeeded == 0:
        final_status = "failed"
    error_code = None
    error_summary = None
    if final_status != "succeeded":
        # 失败/部分失败都必须让用户看到「为什么」：汇总计数 + 首个可读原因
        error_code = first_error_code or "SAMPLING_FAILED"
        error_summary = (
            f"共 {len(questions)} 个问题，成功 {succeeded} 个、失败 {failed} 个；"
            f"首个失败原因：{first_error_summary or '未知'}"
        )
    service.update_run_status(
        run.user_id,
        run.id,
        final_status,
        now=datetime.now(timezone.utc),
        error_code=error_code,
        error_summary=error_summary,
        # 成功终结必须显式清空旧原因，避免「成功」却带着上一次的失败原因
        clear_errors=(final_status == "succeeded"),
    )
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