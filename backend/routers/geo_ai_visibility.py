"""AI 可见度追踪（AI Visibility Tracking）P0 路由（V-01～V-10 + L2 人工核实）。

挂接：/api/v1/geo-promotion（geo_promotion.py include）。
鉴权与隔离：全部端点 Depends(get_current_user)；跨用户访问一律 404
（not_found 防存在性泄露，不返回 403）。
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.middleware.quota_middleware import require_quota
from backend.routers.geo_promotion_support import error, not_found, response, user_id
from backend.schemas.geo_ai_visibility import (
    AITrackerCreate,
    AITrackerPatch,
    AITrackerRunCreate,
    ObservationVerifyRequest,
)
from backend.schemas.geo_trusted import BaseResponse, GEOErrorCode
from backend.services.geo_ai_visibility_service import GeoAIVisibilityService, GeoAIVisibilityError
from backend.services.quota_engine import QuotaFeature
from sqlalchemy.orm import Session

router = APIRouter()


def _service(db: Session) -> GeoAIVisibilityService:
    return GeoAIVisibilityService(db)


def _translate(exc: GeoAIVisibilityError):
    """业务错误 → 统一响应（状态码与错误码按异常携带）。"""
    return error(exc.status_code, exc.message, exc.error_code)


def _tracker_out(tracker) -> dict[str, Any]:
    engines = (tracker.engines or {}).get("engines", []) if isinstance(tracker.engines, dict) else list(tracker.engines or [])
    return {
        "id": tracker.id,
        "campaign_id": tracker.campaign_id,
        "brand_profile_id": tracker.brand_profile_id,
        "name": tracker.name,
        "engines": engines,
        "location_code": tracker.location_code,
        "language_code": tracker.language_code,
        "schedule_interval": tracker.schedule_interval,
        "enabled": tracker.enabled,
        "next_run_at": tracker.next_run_at,
        "last_run_id": tracker.last_run_id,
        "last_skip_reason": tracker.last_skip_reason,
        "created_at": tracker.created_at,
        "updated_at": tracker.updated_at,
    }


def _prompt_out(db: Session, prompt, user: int) -> dict[str, Any]:
    from backend.models.geo_trusted_models import GEOQuestion

    question = (
        db.query(GEOQuestion)
        .filter(GEOQuestion.id == prompt.question_id, GEOQuestion.user_id == user)
        .first()
    )
    return {
        "id": prompt.id,
        "question_id": prompt.question_id,
        "text": question.question_text if question else "",
        "topic": prompt.topic,
        "branded": prompt.branded,
        "paused": prompt.paused,
        "archived": prompt.archived,
    }


def _brand_out(brand) -> dict[str, Any]:
    from backend.services.geo_ai_visibility_service import _brand_domain

    aliases = brand.aliases.get("aliases") if isinstance(brand.aliases, dict) else brand.aliases
    return {
        "name": brand.canonical_name,
        "domain": _brand_domain(brand.website_url),
        "own": True,
        "aliases": list(aliases or []),
        "website_url": brand.website_url,
    }


# =============================================================================
# V-01 创建追踪器
# =============================================================================


@router.post("/ai-trackers", response_model=BaseResponse, status_code=201)
async def create_ai_tracker(
    payload: AITrackerCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """创建追踪器（V-01）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        if payload.engines is not None and any(e not in ("own_model_api",) for e in payload.engines):
            return error(
                422,
                "P0 仅支持 own_model_api 引擎",
                GEOErrorCode.AI_VISIBILITY_UNSUPPORTED,
            )
        tracker, created = service.create_tracker(
            owner_id,
            campaign_id=payload.campaign_id,
            brand_profile_id=payload.brand_profile_id,
            name=payload.name,
            question_set_id=payload.question_set_id,
            engines=payload.engines,
            schedule_interval=payload.schedule_interval,
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response(
        "追踪器已创建",
        {
            "tracker": _tracker_out(tracker),
            "created": created,
        },
    )


# =============================================================================
# V-02 追踪器列表
# =============================================================================


@router.get("/ai-trackers", response_model=BaseResponse)
async def list_ai_trackers(
    current_user: dict[str, Any] = Depends(get_current_user),
    campaign_id: Optional[int] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """追踪器列表（V-02）。"""
    owner_id = user_id(current_user)
    trackers, total = _service(db).list_trackers(
        owner_id, campaign_id=campaign_id, limit=limit, offset=offset
    )
    return response(
        "追踪器列表获取成功",
        {
            "trackers": [_tracker_out(t) for t in trackers],
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    )


# =============================================================================
# V-03 追踪器详情
# =============================================================================


@router.get("/ai-trackers/{tracker_id}", response_model=BaseResponse)
async def get_ai_tracker(
    tracker_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """追踪器详情（V-03）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    tracker = service.get_tracker(owner_id, tracker_id)
    if tracker is None:
        return not_found("追踪器不存在")

    from backend.models.geo_trusted_models import GEOBrandProfile

    brand = (
        db.query(GEOBrandProfile)
        .filter(GEOBrandProfile.id == tracker.brand_profile_id, GEOBrandProfile.user_id == owner_id)
        .first()
    )
    prompts = service.repository.list_prompts(owner_id, tracker_id, include_inactive=True)
    engines = (tracker.engines or {}).get("engines", []) if isinstance(tracker.engines, dict) else list(tracker.engines or [])
    active_prompts = [p for p in prompts if not p.paused and not p.archived]

    runs = service.list_runs(owner_id, tracker_id, limit=5, offset=0)[0]
    recent_runs = [
        {
            "id": r["id"],
            "status": r["status"],
            "trigger": r["trigger"],
            "provider": r.get("provider"),
            "model": r.get("model"),
            "engine": r.get("engine"),
            "engine_label": r.get("engine_label", ""),
            "expected": r["expected"],
            "completed": r["completed"],
            "failed": r["failed"],
            "pending": r["pending"],
            "created_at": r["created_at"],
        }
        for r in runs
    ]
    return response(
        "追踪器详情获取成功",
        {
            "configured": bool(active_prompts) and bool(engines),
            "tracker": _tracker_out(tracker),
            "topics": sorted({p.topic for p in active_prompts}),
            "prompts": [_prompt_out(db, p, owner_id) for p in prompts],
            "brands": [_brand_out(brand)] if brand else [],
            "engines": engines,
            "recent_runs": recent_runs,
        },
    )


# =============================================================================
# V-04 更新追踪器
# =============================================================================


@router.patch("/ai-trackers/{tracker_id}", response_model=BaseResponse)
async def patch_ai_tracker(
    tracker_id: int,
    payload: AITrackerPatch,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """更新追踪器（V-04）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        if payload.engines is not None and any(e not in ("own_model_api",) for e in payload.engines):
            return error(
                422,
                "P0 仅支持 own_model_api 引擎",
                GEOErrorCode.AI_VISIBILITY_UNSUPPORTED,
            )
        tracker, updated, skipped = service.patch_tracker(
            owner_id,
            tracker_id,
            enabled=payload.enabled,
            engines=payload.engines,
            schedule_interval=payload.schedule_interval,
            prompt_patches=(
                [p.model_dump() for p in payload.prompt_patches] if payload.prompt_patches else None
            ),
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response(
        "追踪器已更新",
        {"tracker": _tracker_out(tracker), "updated": updated, "skipped": skipped},
    )


# =============================================================================
# V-05 发起手动运行（配额：AI_VISIBILITY_SAMPLE）
# =============================================================================


@router.post("/ai-trackers/{tracker_id}/runs", response_model=BaseResponse, status_code=202)
async def create_ai_tracker_run(
    tracker_id: int,
    payload: AITrackerRunCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    quota: Any = Depends(require_quota(QuotaFeature.AI_VISIBILITY_SAMPLE)),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """发起一次手动采样运行（V-05）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        run = service.create_run(
            owner_id,
            tracker_id,
            purpose=payload.purpose,
            max_cost=payload.max_cost,
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response(
        "采样任务已创建",
        {
            "run": {
                "id": run.id,
                "status": run.status,
                "purpose": run.purpose,
                "total_count": run.total_count,
                "created_at": run.created_at,
            }
        },
    )


# =============================================================================
# V-06 运行列表
# =============================================================================


@router.get("/ai-trackers/{tracker_id}/runs", response_model=BaseResponse)
async def list_ai_tracker_runs(
    tracker_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """运行列表（V-06）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    if service.get_tracker(owner_id, tracker_id) is None:
        return not_found("追踪器不存在")
    runs, total = service.list_runs(owner_id, tracker_id, limit=limit, offset=offset)
    return response(
        "运行列表获取成功",
        {"runs": runs, "total": total, "limit": limit, "offset": offset},
    )


@router.get("/ai-trackers/{tracker_id}/runs/{run_id}", response_model=BaseResponse)
async def get_ai_tracker_run(
    tracker_id: int,
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """运行详情与进度（F-03：GET .../runs/{run_id}）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        data = service.get_run_detail(owner_id, tracker_id, run_id)
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("运行详情获取成功", data)


# =============================================================================
# V-07 结果查询
# =============================================================================


@router.get("/ai-trackers/{tracker_id}/runs/{run_id}/results", response_model=BaseResponse)
async def get_ai_tracker_results(
    tracker_id: int,
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    engine: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    brand_scope: str = Query(default="all"),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """结果查询（V-07）。"""
    owner_id = user_id(current_user)
    if brand_scope not in ("neutral", "branded", "all"):
        return error(422, "brand_scope 取值必须为 neutral/branded/all", GEOErrorCode.INVALID_FILTER)
    service = _service(db)
    try:
        data = service.list_results(
            owner_id, tracker_id, run_id, engine=engine, topic=topic, brand_scope=brand_scope
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("结果查询成功", data)


# =============================================================================
# V-08 答案回看
# =============================================================================


@router.get("/ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}", response_model=BaseResponse)
async def get_ai_tracker_answer(
    tracker_id: int,
    run_id: int,
    observation_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """答案回看（V-08）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        data = service.get_answer(owner_id, tracker_id, run_id, observation_id)
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("答案详情获取成功", data)


# =============================================================================
# V-09 来源查询
# =============================================================================


@router.get("/ai-trackers/{tracker_id}/runs/{run_id}/sources", response_model=BaseResponse)
async def get_ai_tracker_sources(
    tracker_id: int,
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    group_by: str = Query(default="url"),
    ownership: str = Query(default="all"),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """来源查询（V-09）。"""
    owner_id = user_id(current_user)
    if group_by not in ("url", "domain"):
        return error(422, "group_by 取值必须为 url/domain", GEOErrorCode.INVALID_FILTER)
    if ownership not in ("all", "own", "competitor", "other"):
        return error(422, "ownership 取值必须为 all/own/competitor/other", GEOErrorCode.INVALID_FILTER)
    service = _service(db)
    try:
        data = service.list_sources(
            owner_id, tracker_id, run_id, group_by=group_by, ownership=ownership
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("来源列表获取成功", data)


# =============================================================================
# V-10 趋势
# =============================================================================


@router.get("/ai-trackers/{tracker_id}/trend", response_model=BaseResponse)
async def get_ai_tracker_trend(
    tracker_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    days: int = Query(default=7),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """趋势（V-10）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        data = service.compute_trend(owner_id, tracker_id, days=days)
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("趋势获取成功", data)


# =============================================================================
# L2 人工核实（§7）
# =============================================================================


@router.post("/ai-trackers/observations/{observation_id}/verify", response_model=BaseResponse)
async def verify_ai_observation(
    observation_id: int,
    payload: ObservationVerifyRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaseResponse | Any:
    """L2 人工核实标注（三态：unverified/user_verified/rejected）。"""
    owner_id = user_id(current_user)
    service = _service(db)
    try:
        data = service.verify_observation(
            owner_id,
            observation_id,
            status=payload.status,
            evidence_url=payload.evidence_url,
            evidence_note=payload.evidence_note,
            platform_label=payload.platform_label,
        )
    except GeoAIVisibilityError as exc:
        return _translate(exc)
    return response("标注已更新", data)