"""可信 GEO 采样运行、结果、证据和适配器路由。

已从内存 stub 切换到真实 GEOSamplingService / GEOSamplingRepository，
保证 API 创建的 Run/Result/Evidence 落入真实数据库，供 worker 领取消费。
"""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, Query

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import (
    error,
    not_found,
    response,
    user_id,
)
from backend.schemas.geo_trusted import (
    AdapterHealth,
    BaseResponse,
    GEOErrorCode,
    RunCancel,
    SamplingResultDetail,
    SamplingResultList,
    SamplingRunCreate,
    SamplingRunDetail,
    SamplingRunResponse,
)
from backend.repositories.geo_sampling_repository import (
    RunNotDeletableError,
    RunReferencedError,
)
from backend.services.geo_sampling_service import (
    GEOSamplingService,
    GEOStateError,
    InvalidRunTransitionError,
    get_geo_sampling_service,
)
from backend.services.sampling.bootstrap import register_sampling_adapters
from backend.services.sampling.registry import registry


router = APIRouter()


def run_response(run: Any) -> SamplingRunResponse:
    return SamplingRunResponse(
        id=run.id,
        campaign_id=run.campaign_id,
        question_set_id=run.question_set_id,
        source_type=run.source_type,
        status=run.status,
        purpose=run.purpose,
        total_count=run.total_count,
        succeeded_count=run.succeeded_count,
        failed_count=run.failed_count,
        # BE-R1-4（C-S4）：创建/取消响应同样带失败原因，避免「失败 0/1」无原因
        error_code=getattr(run, "error_code", None),
        error_summary=getattr(run, "error_summary", None),
        created_at=run.created_at,
    )


def run_detail(run: Any) -> SamplingRunDetail:
    return SamplingRunDetail(
        baseline_run_id=(run.config_snapshot or {}).get("baseline_run_id"),
        id=run.id,
        campaign_id=run.campaign_id,
        question_set_id=run.question_set_id,
        question_set_version=run.question_set_version,
        set_hash=run.set_hash,
        source_type=run.source_type,
        provider=run.provider,
        platform=run.platform,
        model=run.model,
        sample_label=run.sample_label,
        purpose=run.purpose,
        status=run.status,
        window_start=run.window_start,
        window_end=run.window_end,
        total_count=run.total_count,
        succeeded_count=run.succeeded_count,
        failed_count=run.failed_count,
        error_code=run.error_code,
        error_summary=run.error_summary,
        started_at=run.started_at,
        completed_at=run.completed_at,
        created_at=run.created_at,
    )


def result_detail(result: Any) -> dict[str, Any]:
    evidence = [
        {
            "id": e.id,
            "evidence_type": e.evidence_type,
            "content_hash": e.content_hash,
            "size_bytes": e.size_bytes,
            "mime_type": e.mime_type,
            "retention_until": e.retention_until,
        }
        for e in result.evidence
    ]
    return SamplingResultDetail(
        id=result.id,
        run_id=result.run_id,
        question_id=result.question_id,
        source_type=result.source_type,
        provider=result.provider,
        platform=result.platform,
        model=result.model,
        status=result.status,
        answer_text=result.answer_text,
        answer_hash=result.answer_hash,
        brand_mentioned=result.brand_mentioned,
        brand_rank=result.brand_rank,
        has_parseable_citation=result.has_parseable_citation,
        verified_fact_correct=result.verified_fact_correct,
        verified_fact_total=result.verified_fact_total,
        error_code=result.error_code,
        error_summary=result.error_summary,
        sampled_at=result.sampled_at,
        created_at=result.created_at,
        evidence=evidence,
    ).model_dump(mode="json")


@router.post("/sampling/runs", response_model=BaseResponse, status_code=202)
async def create_sampling_run(
    payload: SamplingRunCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """持久化一条等待 worker 执行的采样运行（真实 DB）。"""
    owner_id = user_id(current_user)
    try:
        run = service.create_run(owner_id, payload)
    except InvalidRunTransitionError as exc:
        return error(409, str(exc), GEOErrorCode.SAMPLING_INVALID_STATE)
    except GEOStateError as exc:
        return error(409, str(exc), GEOErrorCode.SAMPLING_INVALID_STATE)
    return response("采样任务已创建", run_response(run).model_dump(mode="json"))


@router.get("/sampling/runs", response_model=BaseResponse)
async def list_sampling_runs(
    current_user: dict[str, Any] = Depends(get_current_user),
    campaign_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    purpose: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """分页列出当前用户的采样运行。"""
    owner_id = user_id(current_user)
    runs, total = service.repository.list_runs(
        owner_id, status=status, campaign_id=campaign_id, source_type=source_type,
        purpose=purpose, limit=limit, offset=offset,
    )
    items = [run_detail(r).model_dump(mode="json") for r in runs]
    return response(
        "采样运行列表获取成功",
        {"items": items, "total": total, "limit": limit, "offset": offset},
    )


@router.get("/sampling/runs/{run_id}", response_model=BaseResponse)
async def get_sampling_run(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """获取采样运行状态。"""
    owner_id = user_id(current_user)
    run = service.repository.get_run(owner_id, run_id)
    if run is None:
        return not_found("采样运行不存在")
    return response("采样运行详情获取成功", run_detail(run).model_dump(mode="json"))


@router.get("/sampling/runs/{run_id}/delivery", response_model=BaseResponse)
def sampling_delivery(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
):
    from backend.services.geo_delivery_usage import delivery_summary

    run = service.repository.get_run(user_id(current_user), run_id)
    if run is None:
        return not_found("采样运行不存在")
    return response("采样交付计量", delivery_summary(service.db, run))


@router.post("/sampling/runs/{run_id}/cancel", response_model=BaseResponse)
async def cancel_sampling_run(
    run_id: int,
    payload: RunCancel,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """取消排队或执行中的采样运行（N13：幂等语义）。

    走查现象：列表里显示「排队中」，点取消却报 409「当前采样状态不允许取消」。
    真实根因是 worker 5s 轮询已把该运行推进到终态（多为 failed），而前端列表
    不自动刷新 ⇒ 用户对着陈旧 UI 点取消必然命中状态检查。

    因此取消改为幂等：可取消态（queued/running）真取消；已取消返回 200 说明
    已是该状态；其它终态返回 200 + 当前真实状态与可读原因（前端据此刷新列表），
    ⛔ 不再对失败态回 409，也不对可取消态误报。
    """
    owner_id = user_id(current_user)
    run = service.repository.get_run(owner_id, run_id)
    if run is None:
        return not_found("采样运行不存在")

    if run.status == "cancelled":
        return response("采样运行已是取消状态", run_response(run).model_dump(mode="json"))

    if run.status in {"queued", "running"}:
        updated = service.cancel_run(owner_id, run_id, payload.reason)
        if updated is None:
            # 读取与更新之间 worker 已推进到终态：回读真实状态，不报 409
            current = service.repository.get_run(owner_id, run_id)
            if current is None:
                return not_found("采样运行不存在")
            return response(
                f"采样运行已结束（当前状态 {current.status}），无需取消",
                run_response(current).model_dump(mode="json"),
            )
        return response("采样运行已取消", run_response(updated).model_dump(mode="json"))

    return response(
        f"采样运行已结束（当前状态 {run.status}），无需取消",
        run_response(run).model_dump(mode="json"),
    )


@router.delete("/sampling/runs/{run_id}", response_model=BaseResponse)
async def delete_sampling_run(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """删除终态采样运行（N13）。

    走查现象：失败态运行点「删除」报 405 Method Not Allowed —— 前端
    `deleteSamplingRun` 调的是 `DELETE /geo-promotion/sampling/runs/{id}`，
    而后端此前只有 GET/POST ⇒ Starlette 直接回 405。本端点补齐该契约。

    语义与前端按钮一致（DiagnosisWorkspace.deleteRun）：仅终态可删；
    排队中/执行中 409（状态确实不允许）；被监测计划/追踪器引用 409 + 可读原因。
    """
    owner_id = user_id(current_user)
    try:
        deleted = service.delete_run(owner_id, run_id)
    except RunNotDeletableError as exc:
        return error(409, str(exc), GEOErrorCode.SAMPLING_INVALID_STATE)
    except RunReferencedError as exc:
        return error(409, str(exc), GEOErrorCode.SAMPLING_INVALID_STATE)
    if not deleted:
        return not_found("采样运行不存在")
    return response("采样运行已删除", {"id": run_id})


@router.get("/sampling/runs/{run_id}/results", response_model=BaseResponse)
async def list_sampling_results(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    question_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """分页列出采样结果。"""
    owner_id = user_id(current_user)
    if service.repository.get_run(owner_id, run_id) is None:
        return not_found("采样运行不存在")
    results, total = service.repository.list_results(
        owner_id, run_id, status=status, limit=limit, offset=offset
    )
    if question_id is not None:
        results = [r for r in results if r.question_id == question_id]
        total = len(results)
    data = SamplingResultList(
        items=[result_detail(r) for r in results],
        total=total,
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("采样结果列表获取成功", data)


@router.get("/sampling/results/{result_id}", response_model=BaseResponse)
async def get_sampling_result(
    result_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """获取单条采样结果详情。"""
    owner_id = user_id(current_user)
    result = service.repository.get_result(owner_id, result_id)
    if result is None:
        return not_found("采样结果不存在")
    return response("采样结果详情获取成功", result_detail(result))


@router.get("/sampling/evidence/{evidence_id}/download", response_model=BaseResponse)
async def download_evidence(
    evidence_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """返回当前用户证据的短期下载地址。"""
    owner_id = user_id(current_user)
    evidence = service.repository.get_evidence(owner_id, evidence_id)
    if evidence is None:
        return not_found("证据不存在")
    return response(
        "证据下载地址获取成功",
        {"download_url": f"/api/v1/geo-promotion/sampling/evidence/{evidence_id}/content", "expires_in": 300},
    )


@router.get("/sampling/adapters/{source_type}/health", response_model=BaseResponse)
async def adapter_health(source_type: str, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse:
    """返回适配器当前可用状态，不返回凭据内容。"""
    register_sampling_adapters()
    adapter = registry.get(source_type)
    if adapter is None:
        return response(
            "适配器状态获取成功",
            AdapterHealth(configured=False, enabled=False, last_verified=None, health="unavailable").model_dump(mode="json"),
        )
    caps = adapter.capabilities()
    return response(
        "适配器状态获取成功",
        AdapterHealth(
            configured=True,
            enabled=True,
            last_verified=datetime.now(timezone.utc),
            health="healthy",
            diagnostics=[caps.source_type],
        ).model_dump(mode="json"),
    )
