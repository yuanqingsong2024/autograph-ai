"""可信 GEO 闭环生成、资产、发布、监测、指标与报告路由。

补齐设计文档 9.3 端点表中 W3-05/W4-01~W4-05 的 HTTP 端点，
这些端点对应的服务层已实现（geo_generation_* / geo_asset_* /
geo_publication_* / geo_monitoring_* / geo_metrics_* / geo_report_*）。
"""

from __future__ import annotations

import asyncio
from backend.services.geo_ballot import public as public_job_report
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

error_logger = logging.getLogger(__name__)

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.middleware.quota_middleware import QuotaInfo, require_quota
from backend.routers.geo_promotion_support import (
    error,
    not_found,
    response,
    user_id,
)
from backend.services.quota_engine import QuotaFeature
from backend.schemas.geo_trusted import (
    AssetDetail,
    AssetReview,
    AssetReviewSubmit,
    BaseResponse,
    CoreEeaTAuditRequest,
    GenerationJobCreate,
    GenerationJobDetail,
    GenerationJobResponse,
    GEOErrorCode,
    ManualPublicationConfirm,
    MonitoringRunCreate,
    MonitoringScheduleCreate,
    MonitoringScheduleList,
    MonitoringScheduleResponse,
    PublicationCreate,
    PublicationExecutionDetail,
    PublicationExecutionResponse,
    ReportCreate,
    ReportDetail,
    ReportJobResponse,
)
from backend.services.core_eeat_audit_service import (
    CoreEeaTAuditService,
    CoreEeaTRuntimeUnavailable,
    runtime_unavailable_core_eeat,
)
from backend.services.core_eeat_observation import make_core_eeat_observation_adapter
from backend.services.geo_asset_review_service import (
    AssetReviewError,
    GEOAssetReviewService,
)
from backend.services.geo_generation_job_service import (
    GEOGenerationJobService,
    GenerationJobValidationError,
)
from backend.services.geo_metrics_service import (
    GEOMetricsService,
    GEOComparisonIncompatible,
)
from backend.services.geo_monitoring_service import (
    GEOMonitoringError,
    GEOMonitoringService,
)
from backend.services.geo_publication_service import (
    GEOPublicationError,
    GEOPublicationService,
)
from backend.services.geo_report_service import GEOReportService, ReportScopeError


router = APIRouter()


# =============================================================================
# 依赖注入工厂
# =============================================================================

def get_generation_service(db: Session = Depends(get_db)) -> GEOGenerationJobService:
    return GEOGenerationJobService(db)


def get_asset_review_service(db: Session = Depends(get_db)) -> GEOAssetReviewService:
    return GEOAssetReviewService(db)


def get_publication_service(db: Session = Depends(get_db)) -> GEOPublicationService:
    return GEOPublicationService(db)


def get_monitoring_service(db: Session = Depends(get_db)) -> GEOMonitoringService:
    return GEOMonitoringService(db)


def get_metrics_service(db: Session = Depends(get_db)) -> GEOMetricsService:
    return GEOMetricsService(db)


def get_report_service(db: Session = Depends(get_db)) -> GEOReportService:
    return GEOReportService(db)


def get_core_eeat_audit_service(db: Session = Depends(get_db)) -> CoreEeaTAuditService:
    """CORE-EEAT 审计服务：生产观察层 = 模型判定适配器（80 项观察）。"""
    return CoreEeaTAuditService(db, observation_provider=make_core_eeat_observation_adapter())


# =============================================================================
# 生成任务
# =============================================================================


def job_response(job: Any) -> GenerationJobResponse:
    return GenerationJobResponse(
        id=job.id,
        campaign_id=job.campaign_id,
        generation_type=job.generation_type,
        status=job.status,
        created_at=job.created_at,
    )


@router.post("/generation/jobs", response_model=BaseResponse, status_code=202)
async def create_generation_job(
    payload: GenerationJobCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOGenerationJobService = Depends(get_generation_service),
) -> BaseResponse | Any:
    """持久化一条等待 worker 执行的生成任务。"""
    owner_id = user_id(current_user)
    try:
        job = service.create_job(owner_id, payload)
    except GenerationJobValidationError as exc:
        return error(409, str(exc), GEOErrorCode.INVALID_GENERATION_TYPE)
    return response("生成任务已创建", job_response(job).model_dump(mode="json"))


@router.get("/generation/jobs", response_model=BaseResponse)
async def list_generation_jobs(
    current_user: dict[str, Any] = Depends(get_current_user),
    campaign_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOGenerationJobService = Depends(get_generation_service),
) -> BaseResponse | Any:
    """分页列出当前用户的生成任务。"""
    owner_id = user_id(current_user)
    jobs = service.repository.list_jobs(owner_id, campaign_id=campaign_id, status=status, offset=offset, limit=limit)
    items = [
        GenerationJobDetail(
            id=j.id,
            campaign_id=j.campaign_id,
            knowledge_snapshot_id=j.knowledge_snapshot_id,
            question_set_id=j.question_set_id,
            question_ids=list(j.question_ids or []),
            generation_type=j.generation_type,
            status=j.status,
            quality_report=public_job_report(j.quality_report),
            asset_id=j.asset_id,
            asset_version_id=j.asset_version_id,
            error_code=j.error_code,
            error_summary=j.error_summary,
            started_at=j.started_at,
            completed_at=j.completed_at,
            created_at=j.created_at,
        ).model_dump(mode="json")
        for j in jobs
    ]
    return response(
        "生成任务列表获取成功",
        {"items": items, "total": len(items), "limit": limit, "offset": offset},
    )


@router.get("/generation/jobs/{job_id}", response_model=BaseResponse)
async def get_generation_job(
    job_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOGenerationJobService = Depends(get_generation_service),
) -> BaseResponse | Any:
    """获取生成任务状态，202 仅表示已持久化。"""
    owner_id = user_id(current_user)
    job = service.repository.get_job(owner_id, job_id)
    if job is None:
        return not_found("生成任务不存在")
    data = GenerationJobDetail(
        id=job.id,
        campaign_id=job.campaign_id,
        knowledge_snapshot_id=job.knowledge_snapshot_id,
        question_set_id=job.question_set_id,
        question_ids=list(job.question_ids or []),
        generation_type=job.generation_type,
        status=job.status,
        quality_report=public_job_report(job.quality_report),
        asset_id=job.asset_id,
        asset_version_id=job.asset_version_id,
        error_code=job.error_code,
        error_summary=job.error_summary,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
    ).model_dump(mode="json")
    return response("生成任务详情获取成功", data)


# =============================================================================
# 资产审核
# =============================================================================


@router.post("/assets/{asset_id}/review-submissions", response_model=BaseResponse)
async def submit_asset_for_review(
    asset_id: int,
    payload: AssetReviewSubmit,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOAssetReviewService = Depends(get_asset_review_service),
) -> BaseResponse | Any:
    """质量门通过后提交资产版本进入审核。"""
    owner_id = user_id(current_user)
    try:
        asset = service.submit_for_review(asset_id, payload.version_id, owner_id)
    except AssetReviewError as exc:
        # GEO_NOT_FOUND 表示不存在/跨用户，返回 404 防资源枚举；其余为状态冲突 409
        status = 404 if exc.error_code == GEOErrorCode.NOT_FOUND else 409
        return error(status, exc.message, exc.error_code)
    data = AssetDetail(
        id=asset.id,
        campaign_id=asset.campaign_id,
        title=asset.title,
        status=asset.status,
        current_version_id=asset.current_version_id,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
    ).model_dump(mode="json")
    return response("已提交审核", data)


@router.post("/assets/{asset_id}/versions/{version_id}/core-eeat-audit", response_model=BaseResponse)
async def run_core_eeat_audit(
    asset_id: int,
    version_id: int,
    payload: CoreEeaTAuditRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    review_service: GEOAssetReviewService = Depends(get_asset_review_service),
    service: CoreEeaTAuditService = Depends(get_core_eeat_audit_service),
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CORE_EEAT_AUDIT, mode="manual")),
) -> BaseResponse | Any:
    """对指定资产版本执行 CORE-EEAT 80 项发布审计（独立配额 core_eeat_audit）。

    CORE-EEAT 审计为**内容质量质检摘要，不保证排名或 AI 引用**；本审计不构成
    对搜索结果、引用或流量的任何承诺。审计结论只写入 `quality_report.core_eeat`，
    **不写入已发布正文**，也不自动批准/发布（人审仍必需）。

    配额：扣 `core_eeat_audit` × 1（manual 模式）；runtime/scorer/观察层不可用时
    **不扣费**，只返回 `NOT_SCORED`（无分数、无门禁结论，`runtime_error` 说明原因）。
    """
    owner_id = user_id(current_user)
    asset = review_service.repository.get_asset(owner_id, asset_id)
    version = review_service.repository.get_version(owner_id, version_id)
    if asset is None or version is None or version.asset_id != asset_id:
        return not_found("资产或版本不存在")

    observed_at = payload.observed_at.isoformat() if payload.observed_at else None
    runtime_error = service.check_runtime()
    if runtime_error:
        # 情形 #3：审计根本没执行 → 不扣配额、只产出 NOT_SCORED（无分数、无门禁结论）
        core = runtime_unavailable_core_eeat(runtime_error)
        service.persist(version, core)
        return response("CORE-EEAT 审计暂不可用（未出分）", {"core_eeat": core})

    # 先扣后执行：manual 模式显式扣费（依赖入口不扣）
    await quota.consume()
    try:
        core = await asyncio.to_thread(
            service.audit,
            version,
            profile=payload.profile,
            content_type=payload.content_type,
            market=payload.market,
            observed_at=observed_at,
            items=payload.items,
            skip_confirmations=payload.skip_confirmations,
        )
    except CoreEeaTRuntimeUnavailable as exc:
        # 观察层/scorer 执行失败 = 未成功提供服务 → 退配额 + NOT_SCORED（绝不编造分数）
        await quota.refund()
        core = runtime_unavailable_core_eeat(str(exc))
        service.persist(version, core)
        return response("CORE-EEAT 审计暂不可用（未出分）", {"core_eeat": core})

    service.persist(version, core)
    return response(
        "CORE-EEAT 审计完成（质检摘要，不保证排名或 AI 引用）",
        {"core_eeat": core},
    )


@router.post("/asset-versions/{version_id}/reviews", response_model=BaseResponse)
async def review_asset_version(
    version_id: int,
    payload: AssetReview,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOAssetReviewService = Depends(get_asset_review_service),
) -> BaseResponse | Any:
    """审批或驳回资产版本，批准后版本冻结。"""
    owner_id = user_id(current_user)
    try:
        version = service.review_version(version_id, owner_id, payload.decision, payload.reason)
    except AssetReviewError as exc:
        return error(409, exc.message, exc.error_code)
    from backend.schemas.geo_trusted import AssetVersionDetail
    data = AssetVersionDetail(
        id=version.id,
        asset_id=version.asset_id,
        version=version.version,
        title=version.title,
        content_hash=version.content_hash,
        approval_status=version.approval_status,
        knowledge_snapshot_hash=version.knowledge_snapshot_hash,
        quality_report=version.quality_report,
        approved_by=version.approved_by,
        approved_at=version.approved_at,
        review_reason=version.review_reason,
        created_at=version.created_at,
    ).model_dump(mode="json")
    return response("版本审核完成", data)


@router.get("/assets", response_model=BaseResponse)
async def list_assets(
    current_user: dict[str, Any] = Depends(get_current_user),
    campaign_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOAssetReviewService = Depends(get_asset_review_service),
) -> BaseResponse | Any:
    """分页列出当前用户的内容资产。"""
    owner_id = user_id(current_user)
    assets = service.repository.list_assets(owner_id, campaign_id=campaign_id, status=status, offset=offset, limit=limit)
    items = [
        AssetDetail(
            id=a.id,
            campaign_id=a.campaign_id,
            title=a.title,
            status=a.status,
            current_version_id=a.current_version_id,
            created_at=a.created_at,
            updated_at=a.updated_at,
        ).model_dump(mode="json")
        for a in assets
    ]
    return response(
        "资产列表获取成功",
        {"items": items, "total": len(items), "limit": limit, "offset": offset},
    )


@router.get("/assets/{asset_id}", response_model=BaseResponse)
async def get_asset_detail(
    asset_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    include: str | None = Query(default="versions"),
    service: GEOAssetReviewService = Depends(get_asset_review_service),
) -> BaseResponse | Any:
    """获取资产详情，含版本历史、发布执行与监测摘要。"""
    owner_id = user_id(current_user)
    asset = service.repository.get_asset(owner_id, asset_id)
    if asset is None:
        return not_found("资产不存在")
    versions = service.repository.list_versions(owner_id, asset_id)
    includes = set((include or "").split(","))
    data = AssetDetail(
        id=asset.id,
        campaign_id=asset.campaign_id,
        title=asset.title,
        status=asset.status,
        current_version_id=asset.current_version_id,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
        versions=[
            {
                "id": v.id,
                "asset_id": v.asset_id,
                "version": v.version,
                "title": v.title,
                "content_hash": v.content_hash,
                "approval_status": v.approval_status,
                "knowledge_snapshot_hash": v.knowledge_snapshot_hash,
                "quality_report": v.quality_report,
                "approved_by": v.approved_by,
                "approved_at": v.approved_at,
                "review_reason": v.review_reason,
                "created_at": v.created_at,
            }
            for v in versions
        ],
    ).model_dump(mode="json")
    return response("资产详情获取成功", data)


# =============================================================================
# 发布执行
# =============================================================================


def pub_response(pub: Any) -> PublicationExecutionResponse:
    return PublicationExecutionResponse(
        id=pub.id,
        asset_version_id=pub.asset_version_id,
        channel=pub.channel,
        status=pub.status,
        publish_url=pub.publish_url,
        created_at=pub.created_at,
    )


@router.post("/publication-executions", response_model=BaseResponse, status_code=202)
async def create_publication_execution(
    payload: PublicationCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOPublicationService = Depends(get_publication_service),
) -> BaseResponse | Any:
    """仅允许已批准资产版本创建发布执行。"""
    owner_id = user_id(current_user)
    try:
        execution = service.create_execution(owner_id, payload)
    except GEOPublicationError as exc:
        return error(409, exc.message, exc.error_code)
    return response("发布执行已创建", pub_response(execution).model_dump(mode="json"))


@router.get("/publication-executions/{execution_id}", response_model=BaseResponse)
async def get_publication_execution(
    execution_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOPublicationService = Depends(get_publication_service),
) -> BaseResponse | Any:
    """获取发布执行状态。"""
    owner_id = user_id(current_user)
    execution = service.repository.get_execution(owner_id, execution_id)
    if execution is None:
        return not_found("发布执行不存在")
    data = PublicationExecutionDetail(
        id=execution.id,
        asset_version_id=execution.asset_version_id,
        channel=execution.channel,
        status=execution.status,
        platform_post_id=execution.platform_post_id,
        publish_url=execution.publish_url,
        attempt_count=execution.attempt_count,
        next_attempt_at=execution.next_attempt_at,
        error_code=execution.error_code,
        error_summary=execution.error_summary,
        published_at=execution.published_at,
        created_at=execution.created_at,
    ).model_dump(mode="json")
    return response("发布执行详情获取成功", data)


@router.post("/publication-executions/{execution_id}/confirm", response_model=BaseResponse)
async def confirm_manual_publication(
    execution_id: int,
    payload: ManualPublicationConfirm,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOPublicationService = Depends(get_publication_service),
) -> BaseResponse | Any:
    """人工渠道发布确认：需要 URL 或证据。"""
    owner_id = user_id(current_user)
    if not payload.url and payload.evidence_id is None:
        return error(400, "请提供发布地址或证据 ID", GEOErrorCode.EVIDENCE_REQUIRED)
    try:
        execution = service.confirm_manual(owner_id, execution_id, payload)
    except GEOPublicationError as exc:
        return error(409, exc.message, exc.error_code)
    return response("发布已确认", pub_response(execution).model_dump(mode="json"))


# =============================================================================
# 监测计划
# =============================================================================


def schedule_response(schedule: Any) -> MonitoringScheduleResponse:
    return MonitoringScheduleResponse(
        id=schedule.id,
        interval_rule=schedule.interval_rule,
        monthly_scope=schedule.monthly_scope,
        asset_version_id=schedule.asset_version_id,
        baseline_run_id=schedule.baseline_run_id,
        status=schedule.status,
        next_run_at=schedule.next_run_at,
        created_at=schedule.created_at,
    )


@router.post("/monitoring/schedules", response_model=BaseResponse, status_code=201)
async def create_monitoring_schedule(
    payload: MonitoringScheduleCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOMonitoringService = Depends(get_monitoring_service),
) -> BaseResponse | Any:
    """创建绑定已发布版本与基线 Run 的监测计划。"""
    owner_id = user_id(current_user)
    try:
        schedule = service.create_schedule(owner_id, payload)
    except GEOMonitoringError as exc:
        return error(409, exc.message, exc.error_code)
    return response("监测计划已创建", schedule_response(schedule).model_dump(mode="json"))


@router.get("/monitoring/schedules", response_model=BaseResponse)
async def list_monitoring_schedules(
    current_user: dict[str, Any] = Depends(get_current_user),
    campaign_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOMonitoringService = Depends(get_monitoring_service),
) -> BaseResponse | Any:
    """分页列出当前用户的监测计划。

    C-S3：走查现象为切「效果监测」页签即 500「发生未知错误」，指标全 0。
    真实根因是仓储 `list_schedules` 只返回 list，而本路由按 (items, total) 解包
    ⇒ ValueError 未捕获 ⇒ 500。仓储已改为返回 (items, total)（正常路径根治）。

    兜底策略：查询若仍意外失败，**不返回 500**（否则前端必然又弹「服务器错误」），
    而是返回 200 + 空列表 + `degraded=true` + 可读 `degraded_reason`
    ⇒ 前端可渲染「暂不可用（原因）」而不是全 0 假数据；原始异常照常进日志，
    ⛔ 不静默吞掉。
    """
    owner_id = user_id(current_user)
    try:
        schedules, total = service.repository.list_schedules(
            owner_id, limit=limit, offset=offset, campaign_id=campaign_id, status=status
        )
    except Exception as exc:  # noqa: BLE001 — 见上方兜底策略
        error_logger.exception(
            "监测计划列表查询失败 user_id=%s campaign_id=%s", owner_id, campaign_id
        )
        return response(
            "监测计划暂不可用",
            {
                **MonitoringScheduleList(items=[], total=0, limit=limit, offset=offset).model_dump(mode="json"),
                "degraded": True,
                "degraded_reason": f"监测计划数据暂不可用（{type(exc).__name__}），请稍后重试或联系管理员",
            },
        )
    items = [schedule_response(s).model_dump(mode="json") for s in schedules]
    return response(
        "监测计划列表获取成功",
        {
            **MonitoringScheduleList(items=items, total=total, limit=limit, offset=offset).model_dump(mode="json"),
            "degraded": False,
            "degraded_reason": None,
        },
    )


@router.patch("/monitoring/schedules/{schedule_id}", response_model=BaseResponse)
async def update_monitoring_schedule(
    schedule_id: int,
    payload: dict[str, Any],
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOMonitoringService = Depends(get_monitoring_service),
) -> BaseResponse | Any:
    """更新监测计划状态或间隔规则。"""
    owner_id = user_id(current_user)
    status_val = payload.get("status")
    if status_val not in {"active", "paused", "completed"}:
        return error(400, "无效的计划状态", GEOErrorCode.INVALID_FILTER)
    schedule = service.repository.get_schedule(owner_id, schedule_id)
    if schedule is None:
        return not_found("监测计划不存在")
    rule = payload.get("interval_rule", schedule.interval_rule)
    if not isinstance(rule, str) or (
        rule != schedule.interval_rule and (rule.strip().lower() == "monthly" or schedule.monthly_scope)
    ):
        return error(409, "月报必须通过新建计划锁定范围，不能直接切换周期", GEOErrorCode.INVALID_FILTER)
    schedule = service.repository.update_schedule(
        owner_id, schedule_id, status=status_val,
        interval_rule=rule,
    )
    return response("监测计划已更新", schedule_response(schedule).model_dump(mode="json"))


@router.post("/monitoring/schedules/{schedule_id}/run", response_model=BaseResponse, status_code=202)
async def trigger_monitoring_retest(
    schedule_id: int,
    payload: MonitoringRunCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOMonitoringService = Depends(get_monitoring_service),
) -> BaseResponse | Any:
    """触发发布后同题集复测。"""
    owner_id = user_id(current_user)
    try:
        run = service.trigger_retest(owner_id, schedule_id, payload)
    except GEOMonitoringError as exc:
        return error(409, exc.message, exc.error_code)
    from backend.schemas.geo_trusted import SamplingRunResponse
    data = SamplingRunResponse(
        id=run.id,
        campaign_id=run.campaign_id,
        question_set_id=run.question_set_id,
        source_type=run.source_type,
        status=run.status,
        purpose=run.purpose,
        total_count=run.total_count,
        succeeded_count=run.succeeded_count,
        failed_count=run.failed_count,
        created_at=run.created_at,
    ).model_dump(mode="json")
    return response("复测已触发", data)


# =============================================================================
# 指标与报告
# =============================================================================


@router.get("/campaigns/{campaign_id}/metrics", response_model=BaseResponse)
async def get_campaign_metrics(
    campaign_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    baseline_run_id: int = Query(...),
    retest_run_id: int | None = Query(default=None),
    source_type: str | None = Query(default=None),
    provider: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    model: str | None = Query(default=None),
    service: GEOMetricsService = Depends(get_metrics_service),
) -> BaseResponse | Any:
    """按来源/供应商/平台/模型分层计算五指标。"""
    owner_id = user_id(current_user)
    filters: dict[str, Any] = {}
    if source_type:
        filters["source_type"] = source_type
    if provider:
        filters["provider"] = provider
    if platform:
        filters["platform"] = platform
    if model:
        filters["model"] = model
    try:
        result = service.calculate_metrics(
            owner_id, baseline_run_id, retest_run_id, filters or None
        )
    except GEOComparisonIncompatible as exc:
        # 已知业务不兼容：message 本就是可读中文，直接用
        return error(409, str(exc), GEOErrorCode.COMPARISON_INCOMPATIBLE)
    except Exception:
        # BE-2（C-S3）：不再把底层异常串（如 SQLAlchemy 原始 SQL）当文案回传。
        # 统一给可读提示；原始异常由全局日志记录。
        error_logger.exception(
            "campaign metrics 计算失败 campaign_id=%s baseline_run_id=%s",
            campaign_id,
            baseline_run_id,
        )
        return error(
            500,
            "效果监测指标计算失败：采样数据暂不可用，请稍后重试或联系管理员",
            GEOErrorCode.INTERNAL_ERROR,
        )
    if result.campaign_id != campaign_id:
        return not_found("该项目内不存在所选采样")
    return response("指标计算完成", result.model_dump(mode="json"))


@router.post("/campaigns/{campaign_id}/reports", response_model=BaseResponse, status_code=202)
async def create_campaign_report(
    campaign_id: int,
    payload: ReportCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOReportService = Depends(get_report_service),
) -> BaseResponse | Any:
    """创建持久报告任务（CSV/JSON）。"""
    owner_id = user_id(current_user)
    try:
        job = service.create_report(owner_id, campaign_id, payload)
    except ReportScopeError as exc:
        return error(400, exc.message, exc.error_code)
    data = ReportJobResponse(
        id=job.id,
        status=job.status,
        created_at=job.created_at,
    ).model_dump(mode="json")
    return response("报告任务已创建", data)


@router.get("/campaigns/{campaign_id}/reports", response_model=BaseResponse)
def report_history(campaign_id: int, current_user: dict = Depends(get_current_user),
                   service: GEOReportService = Depends(get_report_service)):
    from backend.models.geo_trusted_models import GEOReportJob

    rows = service.db.query(GEOReportJob.id, GEOReportJob.status, GEOReportJob.format,
                            GEOReportJob.created_at, GEOReportJob.expires_at).filter_by(
        user_id=user_id(current_user), campaign_id=campaign_id,
    ).order_by(GEOReportJob.updated_at.desc()).limit(50).all()
    from backend.models.geo_trusted_models import GEOProjectEvent
    events = set(service.db.query(GEOProjectEvent.report_id, GEOProjectEvent.kind).filter_by(
        user_id=user_id(current_user), campaign_id=campaign_id,
    ).filter(GEOProjectEvent.report_id.in_([row.id for row in rows])))
    return response("报告记录", [
        {**row._mapping, "status": service.effective_status(row),
         "downloaded": (row.id, "download") in events, "adopted": (row.id, "adopt") in events}
        for row in rows
    ])


@router.post("/reports/{report_id}/revoke", response_model=BaseResponse)
def revoke_report(report_id: int, current_user: dict = Depends(get_current_user),
                  service: GEOReportService = Depends(get_report_service)):
    try:
        service.revoke(user_id(current_user), report_id)
    except ReportScopeError as exc:
        return not_found(str(exc))
    return response("已撤销下载", {"id": report_id})


@router.get("/reports/{report_id}", response_model=BaseResponse)
async def get_report_detail(
    report_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOReportService = Depends(get_report_service),
) -> BaseResponse | Any:
    """获取报告任务状态与短期下载地址。"""
    owner_id = user_id(current_user)
    try:
        job = service.get_report(owner_id, report_id)
    except ReportScopeError as exc:
        return not_found(str(exc))
    download_url = None
    status = service.effective_status(job)
    if status == "succeeded" and job.download_token is not None:
        download_url = (
            f"/api/v1/geo-promotion/reports/{report_id}/download"
            f"?token={job.download_token}"
        )
    data = ReportDetail(
        id=job.id,
        status=status,
        format=job.format,
        download_url=download_url,
        error_code=job.error_code,
        error_summary=job.error_summary,
        created_at=job.created_at,
    ).model_dump(mode="json")
    return response("报告详情获取成功", data)


@router.get("/reports/{report_id}/download")
async def download_report_content(
    report_id: int,
    token: str,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOReportService = Depends(get_report_service),
) -> Any:
    """校验 token 后返回短 TTL 报告内容。"""
    owner_id = user_id(current_user)
    try:
        download = service.download(owner_id, report_id, token)
    except ReportScopeError as exc:
        return not_found(str(exc))
    from fastapi.responses import Response

    job = service.get_report(owner_id, report_id)
    if job.format == "html":
        from backend.services.geo_retention import record_event
        record_event(service.db, job, "download")
        service.db.commit()
    return Response(
        content=download.content,
        media_type=download.media_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": f'attachment; filename="{download.filename}"'},
    )
