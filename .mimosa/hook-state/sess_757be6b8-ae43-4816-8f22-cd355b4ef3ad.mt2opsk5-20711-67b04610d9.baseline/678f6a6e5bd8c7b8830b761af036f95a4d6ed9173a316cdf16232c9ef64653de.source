"""可信 GEO 采样运行、结果、证据和适配器路由。"""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import JSONResponse

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import (
    check_if_match,
    error,
    not_found,
    payload_hash,
    remember_response,
    replay_or_conflict,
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
from backend.services.geo_promotion_stub import store


router = APIRouter()


def run_response(run: dict[str, Any]) -> SamplingRunResponse:
    """将采样运行存储记录转换为 DTO。"""
    return SamplingRunResponse(
        id=run["id"],
        campaign_id=run["campaign_id"],
        question_set_id=run["question_set_id"],
        source_type=run["source_type"],
        status=run["status"],
        purpose=run["purpose"],
        total_count=run["total_count"],
        succeeded_count=run["succeeded_count"],
        failed_count=run["failed_count"],
        created_at=run["created_at"],
    )


def run_detail(run: dict[str, Any]) -> SamplingRunDetail:
    """将采样运行存储记录转换为详情 DTO。"""
    return SamplingRunDetail(
        id=run["id"],
        campaign_id=run["campaign_id"],
        question_set_id=run["question_set_id"],
        question_set_version=run["question_set_version"],
        set_hash=run["set_hash"],
        source_type=run["source_type"],
        provider=run.get("provider"),
        platform=run.get("platform"),
        model=run.get("model"),
        sample_label=run["sample_label"],
        purpose=run["purpose"],
        status=run["status"],
        window_start=run["window_start"],
        window_end=run["window_end"],
        total_count=run["total_count"],
        succeeded_count=run["succeeded_count"],
        failed_count=run["failed_count"],
        error_code=run.get("error_code"),
        error_summary=run.get("error_summary"),
        started_at=run.get("started_at"),
        completed_at=run.get("completed_at"),
        created_at=run["created_at"],
    )


def get_owned_run(run_id: int, current_user: dict[str, Any]) -> dict[str, Any] | None:
    """获取当前用户的采样运行。"""
    return store.get("run", run_id, user_id(current_user))


@router.post("/sampling/runs", response_model=BaseResponse, status_code=202)
async def create_sampling_run(
    payload: SamplingRunCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | JSONResponse:
    """持久化一条等待 worker 执行的采样运行。"""
    owner_id = user_id(current_user)
    question_set = store.get("question_set", payload.question_set_id, owner_id)
    if question_set is None or question_set["campaign_id"] != payload.campaign_id:
        return not_found("问题集不存在")
    if question_set["status"] != "frozen":
        return error(409, "只有冻结问题集可以采样", GEOErrorCode.SAMPLING_INVALID_STATE)
    request_hash = payload_hash(payload)
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    now = datetime.now(timezone.utc)
    window_start = payload.window_start or now
    window_end = payload.window_end or (window_start + timedelta(hours=1))
    if window_end <= window_start:
        return error(400, "采样窗口无效", GEOErrorCode.SAMPLING_INVALID_STATE)
    questions, _ = store.list("question", owner_id, limit=10000, offset=0, question_set_id=payload.question_set_id, is_active=True)
    run = store.create(
        "run",
        owner_id,
        campaign_id=payload.campaign_id,
        question_set_id=payload.question_set_id,
        question_set_version=question_set["set_version"],
        set_hash=question_set["set_hash"],
        source_type=payload.source_type,
        provider=None,
        platform=None,
        model=None,
        sample_label=payload.source_type,
        purpose=payload.purpose,
        status="queued",
        window_start=window_start,
        window_end=window_end,
        adapter_config_ref=payload.adapter_config_ref,
        total_count=len(questions),
        succeeded_count=0,
        failed_count=0,
        error_code=None,
        error_summary=None,
        started_at=None,
        completed_at=None,
    )
    body = response("采样任务已创建", run_response(run).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 202, body)
    return body


@router.get("/sampling/runs/{run_id}", response_model=BaseResponse)
async def get_sampling_run(run_id: int, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse | Any:
    """获取采样运行状态。"""
    run = get_owned_run(run_id, current_user)
    if run is None:
        return not_found("采样运行不存在")
    return response("采样运行详情获取成功", run_detail(run).model_dump(mode="json"))


@router.post("/sampling/runs/{run_id}/cancel", response_model=BaseResponse)
async def cancel_sampling_run(
    run_id: int,
    payload: RunCancel,
    current_user: dict[str, Any] = Depends(get_current_user),
    if_match: str | None = Header(default=None, alias="If-Match"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | Any:
    """按 If-Match 取消等待或执行中的采样运行。"""
    owner_id = user_id(current_user)
    run = get_owned_run(run_id, current_user)
    if run is None:
        return not_found("采样运行不存在")
    if run["status"] not in {"queued", "running"}:
        return error(409, "当前采样状态不允许取消", GEOErrorCode.SAMPLING_INVALID_STATE)
    request_hash = payload_hash({"run_id": run_id, "payload": payload.model_dump(mode="json")})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    precondition = check_if_match(run, if_match)
    if precondition is not None:
        return precondition
    updated = store.update("run", run_id, owner_id, status="cancelled", error_summary=payload.reason)
    if updated is None:
        return not_found("采样运行不存在")
    body = response("采样运行已取消", run_response(updated).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 200, body)
    return body


@router.get("/sampling/runs/{run_id}/results", response_model=BaseResponse)
async def list_sampling_results(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    status: str | None = Query(default=None),
    question_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BaseResponse | Any:
    """分页列出采样结果。"""
    if get_owned_run(run_id, current_user) is None:
        return not_found("采样运行不存在")
    results, total = store.list(
        "result",
        user_id(current_user),
        limit=limit,
        offset=offset,
        run_id=run_id,
        status=status,
        question_id=question_id,
    )
    data = SamplingResultList(
        items=results,
        total=total,
        limit=limit,
        offset=offset,
    ).model_dump(mode="json")
    return response("采样结果列表获取成功", data)


@router.get("/sampling/results/{result_id}", response_model=BaseResponse)
async def get_sampling_result(result_id: int, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse | Any:
    """获取单条采样结果详情。"""
    result = store.get("result", result_id, user_id(current_user))
    if result is None:
        return not_found("采样结果不存在")
    return response("采样结果详情获取成功", SamplingResultDetail(**result).model_dump(mode="json"))


@router.get("/sampling/evidence/{evidence_id}/download", response_model=BaseResponse)
async def download_evidence(evidence_id: int, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse | Any:
    """返回当前用户证据的短期下载地址。"""
    evidence = store.get("evidence", evidence_id, user_id(current_user))
    if evidence is None:
        return not_found("证据不存在")
    return response(
        "证据下载地址获取成功",
        {"download_url": f"/api/v1/geo-promotion/sampling/evidence/{evidence_id}/content", "expires_in": 300},
    )


@router.get("/sampling/adapters/{source_type}/health", response_model=BaseResponse)
async def adapter_health(source_type: str, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse:
    """返回适配器当前可用状态，不返回凭据内容。"""
    return response(
        "适配器状态获取成功",
        AdapterHealth(configured=False, enabled=False, last_verified=None, health="unavailable").model_dump(mode="json"),
    )
