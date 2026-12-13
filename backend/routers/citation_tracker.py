"""
AI 引用追踪 API 路由

提供内容引用检测和追踪功能。
"""
from datetime import datetime
from typing import Any, List, Optional
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, case

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import CitationTrack, CitationHistory
from backend.models.schemas import BaseResponse
from backend.core.database import get_db
from backend.services.org_context import resolve_quota_subject

logger = logging.getLogger(__name__)

# 引用追踪服务
from backend.services.citation_tracker_service import (
    CitationTracker,
    JinaAuthError,
    AI_PLATFORMS,
    FREE_TIER_PLATFORMS,
    FREE_TIER_DEFAULT_PLATFORM,
    UnknownCitationPlatformError,
)

# F8: 引用匹配服务
from backend.services.citation_matching import normalize_url, match_content

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

# F8: 配置
try:
    from backend.core.settings import get_settings
    settings = get_settings()
except ImportError:
    settings = None

router = APIRouter(prefix="/api/v1/citation", tags=["AI 引用追踪"])


# =============================================================================
# 请求/响应模型
# =============================================================================


class CitationCheckRequest(BaseModel):
    """引用检测请求"""
    content: str
    title: Optional[str] = ""
    content_url: Optional[str] = None  # 已发布内容链接（前端「去观察引用」带入，用于追踪任务落库）
    platform: Optional[str] = None  # 指定平台（兼容字段，不指定则扫描所有）
    platforms: Optional[List[str]] = None  # 平台列表（优先于 platform；空列表等同 None）
    keywords: Optional[List[str]] = None  # 自定义关键词


class CitationTrackRequest(BaseModel):
    """创建追踪任务请求"""
    content_title: str
    content_url: Optional[str] = None
    content: str
    keywords: List[str]
    platforms: List[str]  # 要追踪的平台列表


# F8: 引用观察新请求模型
class CitationObserveRequest(BaseModel):
    """引用观察请求（网页检索观察模式）"""
    content_title: str
    content_url: Optional[str] = None
    tracking_keywords: List[str] = Field(..., min_length=1, max_length=5)


class CitationTrackResponse(BaseModel):
    """追踪任务响应"""
    id: int
    content_title: str
    platform: str
    platform_name: str
    citation_status: str
    citation_count: int
    first_cited_at: Optional[str] = None
    last_cited_at: Optional[str] = None
    created_at: str


# F8: 引用观察响应模型
class ObservationResponse(BaseModel):
    """观察结果"""
    method: str = "web_search_observation"
    provider: str = "jina_search"
    status: str  # observed / not_observed / error
    matched_by: Optional[str] = None  # url / title_ngram
    confidence: Optional[str] = None  # high / low
    matched_url: Optional[str] = None
    snippet: Optional[str] = None
    observed_at: Optional[str] = None


# F14: 引用验证请求模型
class CitationVerifyRequest(BaseModel):
    """引用验证请求（F14 方案 A - JSON body）"""
    status: str
    platform_label: Optional[str] = None
    evidence_url: Optional[str] = None
    evidence_note: Optional[str] = None


class VerificationResponse(BaseModel):
    """验证结果"""
    status: str  # unverified / user_verified / rejected
    platform_label: Optional[str] = None
    evidence_url: Optional[str] = None
    evidence_note: Optional[str] = None
    verified_at: Optional[str] = None


class CitationObserveData(BaseModel):
    """引用观察数据"""
    track_id: int
    observation: ObservationResponse
    verification: VerificationResponse
    disclaimer: str = "网页检索观察结果，不代表任何 AI 产品已引用该内容"


# =============================================================================
# 档位 → 有效平台集解析（免费档单平台强制的唯一入口）
# =============================================================================

def _dedupe_preserve_order(platform_ids: List[str]) -> List[str]:
    """去重并保持原顺序（同一平台重复传不重复打 Jina、不重复计平台数）。"""
    seen = set()
    result = []
    for pid in platform_ids:
        if pid in seen:
            continue
        seen.add(pid)
        result.append(pid)
    return result


def _normalize_requested_platforms(
    platforms: Optional[List[str]],
    platform: Optional[str],
) -> Optional[List[str]]:
    """归一化请求中的平台字段。

    规则（设计文档 §4.1）：
    - platforms 优先于单值 platform
    - platforms 为空列表等同 None（否则空列表会绕过「免费档 ≥2 平台」判断落到 0 平台）
    - 结果做去重保序
    """
    if platforms is not None:
        requested = [p for p in platforms if p]
    elif platform:
        requested = [platform]
    else:
        return None

    if not requested:
        return None
    return _dedupe_preserve_order(requested)


def _resolve_effective_platforms(
    plan: str,
    requested: Optional[List[str]],
) -> tuple:
    """按档位解析本次实际扫描的平台列表。

    Args:
        plan: QuotaInfo.subject.plan（已由 _normalize_plan 归一；未知值降级为 free）
        requested: 请求平台列表（已去重），None 表示未指定

    Returns:
        (effective_platforms, tier_applied)；tier_applied ∈ {"free", "paid"}

    Raises:
        HTTPException 400: 免费档传 ≥2 个平台，或平台 id 不在该档允许集合内

    设计依据：ADR-001/003/004（免费档强制单平台、plan 只读配额主体、多平台直接 400
    而由配额中间件对 4xx 退款，保证净扣 0）。
    """
    is_free = (plan == "free")
    tier = "free" if is_free else "paid"

    if is_free:
        if not requested:
            return [FREE_TIER_DEFAULT_PLATFORM], tier
        if len(requested) > 1:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "FREE_TIER_SINGLE_PLATFORM",
                    "message": "免费档仅支持单平台检测，请只选择一个平台",
                },
            )
        pid = requested[0]
        if pid not in FREE_TIER_PLATFORMS:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_PLATFORM",
                    "message": f"免费档不支持的平台: {pid}",
                },
            )
        return [pid], tier

    # 付费档：不传 ⇒ 全平台（与现状一致，仍为 AI_PLATFORMS 全集）
    if not requested:
        return list(AI_PLATFORMS.keys()), tier
    invalid = [p for p in requested if p not in AI_PLATFORMS]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_PLATFORM",
                "message": f"不支持的平台: {', '.join(invalid)}",
            },
        )
    return requested, tier


# =============================================================================
# BE-R1-3：Jina key 接线 + 三态可读错误（唯一取键点）
# =============================================================================


def _jina_api_key() -> Optional[str]:
    """从 settings 取 Jina Reader key（唯一取键点，禁止在服务层与路由各取一份）。

    缺失时返回 None（不抛）——由调用方决定是「预检 503」还是「服务层抛
    JinaAuthError」，两种路径的文案由 JINA_UNCONFIGURED_MESSAGE 统一。

    ⚠️ 必须把「空白串」归一成 None：`docker-compose.test.yml` 的透传写法是
    `${JINA_READER_API_KEY:-}`，变量未设置时注入的是**空串**而不是 None。
    若原样返回空串，下游一旦写成 `is None` 判断（而非假值判断）就会把它当成
    「已配置」⇒ 带着 `Authorization: Bearer ` 打出去 ⇒ Jina 401 ⇒ 用户看到
    「鉴权失败」而真相是「根本没配」，三态口径即被破坏。
    """
    if not settings:
        return None
    raw = getattr(settings, "JINA_READER_API_KEY", None)
    if raw is None:
        return None
    key = str(raw).strip()
    return key or None


JINA_UNCONFIGURED_MESSAGE = (
    "未配置 Jina 检索服务，无法进行引用检测。"
    "请在部署配置中提供 Jina Reader API Key（JINA_READER_API_KEY）后重试"
)
JINA_AUTH_FAILED_MESSAGE = "Jina 鉴权失败，请检查 API Key 是否有效"
JINA_UPSTREAM_FAILED_MESSAGE = "检索服务暂时不可用，请稍后重试"


def _build_tracker() -> CitationTracker:
    """构造已接线 Jina key 的 CitationTracker。

    ⛔ 修复前的根因：调用点写 `CitationTracker()` 不传 key ⇒ 服务内
    `self.jina_api_key` 恒为 None ⇒ 请求不带 Authorization 头 ⇒ Jina 恒返回
    401，配了 key 也没用。此函数是唯一构造点，避免口径分裂。
    """
    return CitationTracker(jina_api_key=_jina_api_key())


def _raise_readable_jina_error(exc: BaseException) -> None:
    """把 Jina 三类失败映射为可读 HTTP 错误（未配置 / 鉴权 / 上游）。

    ⛔ 任何一类都不得静默降级成「检测完成」（C-S5 红线）。
    三态按异常上的机读 `state` 判定，⛔ 不嗅探中文文案。
    """
    if isinstance(exc, UnknownCitationPlatformError):
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_PLATFORM", "message": str(exc)},
        ) from exc
    _raise_by_state(getattr(exc, "state", None), exc)


def _raise_by_state(state: Optional[str], exc: BaseException) -> None:
    """按三态标识抛可读 HTTPException（`state` 缺失一律归为上游故障）。"""
    if state == "unconfigured":
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "CITATION_PROVIDER_UNAVAILABLE",
                "message": JINA_UNCONFIGURED_MESSAGE,
            },
        ) from exc
    if state == "invalid_key":
        raise HTTPException(
            status_code=502,
            detail={
                "error_code": "CITATION_PROVIDER_AUTH_FAILED",
                "message": JINA_AUTH_FAILED_MESSAGE,
            },
        ) from exc
    raise HTTPException(
        status_code=502,
        detail={
            "error_code": "CITATION_PROVIDER_ERROR",
            "message": JINA_UPSTREAM_FAILED_MESSAGE,
        },
    ) from exc


# =============================================================================
# N14：检测结果持久化（每次检测成功**或**失败都落库）
# =============================================================================


def _citation_content_hash(content: str) -> str:
    """内容指纹（与 /track 同算法，保证同内容重复检测复用同一条追踪任务）。"""
    import hashlib

    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _status_for_result(result) -> tuple[str, Optional[str]]:
    """把检测结果映射成 (citation_status, scan_error)。

    N14 验收要求「每次检测（成功或失败）都写入追踪任务与平台统计」，
    因此失败必须落成可读的 `error` 状态而不是直接丢弃：
    - 有 error_message（Jina 401 / 未配置 / 上游异常）⇒ error + 原因
    - 否则按是否命中引用落 cited / not_cited
    """
    error_message = getattr(result, "error_message", None)
    if error_message:
        return "error", str(error_message)[:2000]
    return ("cited" if getattr(result, "was_cited", False) else "not_cited"), None


def _persist_check_results(
    db: Session,
    *,
    user_id: int,
    content: str,
    title: str,
    content_url: Optional[str],
    keywords: List[str],
    results: List[Any],
    content_hash: Optional[str] = None,
) -> List[dict]:
    """把一次检测的各平台结果写入「追踪任务」与「扫描历史」。

    N14 根因：`POST /citation/check` 此前**全程不写库**——只 return BaseResponse，
    既没有 db 依赖也没有 CitationTrack/CitationHistory 写入（只有 /track 与
    /rescan 写库）⇒ 检测做完，「追踪任务」仍是「暂无数据 共 0 条」。

    本函数按 (user_id, platform, content_hash) 幂等 upsert 追踪任务，
    每次检测都追加一条 CitationHistory；失败结果同样落库（citation_status=error）。

    返回各平台的持久化摘要，供响应 data.persisted_tracks 回传。
    """
    import hashlib

    content_hash = content_hash or hashlib.sha256(content.encode("utf-8")).hexdigest()
    now = datetime.now()
    persisted: List[dict] = []

    for result in results:
        platform = result.platform
        status_value, scan_error = _status_for_result(result)

        track = (
            db.query(CitationTrack)
            .filter(
                CitationTrack.user_id == user_id,
                CitationTrack.platform == platform,
                CitationTrack.content_hash == content_hash,
            )
            .first()
        )
        if track is None:
            track = CitationTrack(
                user_id=user_id,
                content_title=(title or (content.strip().splitlines() or ["未命名内容"])[0])[:500],
                content_url=content_url,
                content_hash=content_hash,
                tracking_keywords=json.dumps(keywords or [], ensure_ascii=False),
                platform=platform,
                platform_name=result.platform_name,
                citation_status=status_value,
                citation_count=0,
            )
            db.add(track)
            db.flush()
        else:
            track.citation_status = status_value
            if content_url and not track.content_url:
                track.content_url = content_url
            if title:
                track.content_title = title[:500]
            if result.platform_name:
                track.platform_name = result.platform_name

        track.last_scan_at = now
        track.citation_url = result.citation_url
        track.citation_snippet = result.citation_snippet
        track.citation_position = result.citation_position
        track.citation_relevance = result.citation_relevance
        track.scan_error = scan_error

        if status_value == "cited":
            track.citation_count = (track.citation_count or 0) + 1
            if track.first_cited_at is None:
                track.first_cited_at = now
            track.last_cited_at = now

        db.add(
            CitationHistory(
                citation_track_id=track.id,
                was_cited=bool(result.was_cited),
                citation_url=result.citation_url,
                citation_snippet=result.citation_snippet,
                citation_position=result.citation_position,
                citation_relevance=result.citation_relevance,
                search_query=result.search_query,
                platform=platform,
                error_message=scan_error,
            )
        )
        persisted.append(
            {
                "id": track.id,
                "platform": platform,
                "platform_name": track.platform_name,
                "citation_status": track.citation_status,
                "was_cited": bool(result.was_cited),
                "scan_error": scan_error,
            }
        )

    db.commit()
    return persisted


def _persist_check_results_safely(
    db: Session,
    **kwargs: Any,
) -> tuple[List[dict], Optional[str]]:
    """落库失败不得把「检测已完成」变成 500：回滚 + 记录，并把可读原因带出。

    返回 (persisted_tracks, persist_error)；persist_error 非 None 时响应里
    会带 `persist_error` 字段（⛔ 不静默吞掉异常）。
    """
    try:
        return _persist_check_results(db, **kwargs), None
    except Exception as exc:  # noqa: BLE001 — 落库是副作用，不能反过来毁掉检测结果
        db.rollback()
        logger.exception("引用检测结果落库失败（检测结果仍返回）")
        return [], f"检测结果已返回但写入追踪任务失败：{type(exc).__name__}"


# =============================================================================
# 引用检测端点
# =============================================================================


@router.post("/check", response_model=BaseResponse)
async def check_citation(
    request: CitationCheckRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK)),
):
    """
    检测内容是否被 AI 平台引用

    - 提取内容关键词进行搜索
    - 检查搜索结果中是否包含原内容
    - 返回引用检测结果
    - 免费档：强制单平台（默认 perplexity，可 5 选 1；传 ≥2 个返回 400）
    - 付费档：不传平台 ⇒ 全平台（AI_PLATFORMS 全集），也可勾选子集
    - N14：每次检测（成功**或**失败）都写入「追踪任务」与「扫描历史」，
      落库摘要见响应 data.persisted_tracks；落库失败给 data.persist_error
      （⛔ 不静默吞掉，也不把检测结果变成 500）
    - C-S5：检索服务失败（未配置 / key 无效 / 上游故障）⇒ 503/502 + 可读
      error_code，⛔ 绝不降级成「检测完成」
    """
    # ADR-003：档位只读配额主体（resolve_quota_subject → _normalize_plan 归一后），
    # 请求体里的任何字段都不参与判档。
    requested = _normalize_requested_platforms(request.platforms, request.platform)
    effective_platforms, tier_applied = _resolve_effective_platforms(
        quota.subject.plan, requested
    )

    tracker = _build_tracker()
    # 落库用关键词：优先用调用方传入的，否则退回本次检索实际用的 search_query，
    # 避免追踪任务的 tracking_keywords 为空壳。
    persist_keywords = list(request.keywords or [])

    if len(effective_platforms) == 1:
        # 单平台检测
        platform_id = effective_platforms[0]
        try:
            # ⛔ 不在服务层抛：失败结果也要落库（BE-R1-5/N14「成功或失败都写」）。
            # 三态错误由下面的 _raise_by_state 统一映射成可读 HTTP 错误，
            # 因此「检测完成」永远不会与「错误」并存（BE-R1-3 红线）。
            result = await tracker.check_citation(
                content=request.content,
                title=request.title,
                platform=platform_id,
                keywords=request.keywords,
                raise_on_error=False,
            )
        except UnknownCitationPlatformError as exc:
            raise HTTPException(
                status_code=400,
                detail={"error_code": "INVALID_PLATFORM", "message": str(exc)},
            ) from exc

        # N14：无论成功还是失败（Jina 401 / 未配置 / 上游异常）都落库。
        # 落库用 _persist_check_results_safely：落库失败不得把「检测已完成」变成 500。
        persisted, persist_error = _persist_check_results_safely(
            db,
            user_id=current_user["id"],
            content=request.content,
            title=request.title or "",
            content_url=request.content_url,
            keywords=persist_keywords or ([result.search_query] if result.search_query else []),
            results=[result],
        )

        if result.error_message:
            # BE-R1-3 红线：失败不得降级成「检测完成」，按三态抛可读 HTTP 错误。
            # 落库已在上面完成 ⇒ 追踪任务列表不会因失败而留空。
            _raise_by_state(result.error_state, Exception(result.error_message))

        return BaseResponse(
            success=True,
            message=f"在 {result.platform_name} 的检测完成",
            data={
                # 基础结果
                "platform": result.platform,
                "platform_name": result.platform_name,
                "was_cited": result.was_cited,
                # 诚实引用字段
                "source_type": "generic_web_search",
                "verification_status": "observed" if result.was_cited else "unsupported",
                "methodology": {
                    "method": "jina_web_search",
                    "source": "s.jina.ai",
                    "confidence": "low",
                    "note": "非官方 AI 平台引用 API"
                },
                "claim_level": "web_search_signal_only",
                "platform_capability": {
                    "supports_citation_check": (
                        AI_PLATFORMS.get(platform_id)
                        or FREE_TIER_PLATFORMS.get(platform_id)
                        or {}
                    ).get("supports_citation_check", False)
                },
                # 其他字段
                "citation_url": result.citation_url,
                "citation_snippet": result.citation_snippet,
                "citation_position": result.citation_position,
                "citation_relevance": result.citation_relevance,
                "search_query": result.search_query,
                "scanned_at": result.scanned_at,
                "error_message": result.error_message,
                # 档位与平台集（新增契约字段）
                "total_platforms_checked": 1,
                "effective_platforms": list(effective_platforms),
                "tier_applied": tier_applied,
                # N14：本次检测写入追踪任务的摘要（成功与失败都写）
                "persisted_tracks": persisted,
                "persist_error": persist_error,
            }
        )

    # 多平台扫描（付费档全平台或子集）
    try:
        # ⛔ 同上：逐平台收集结果（含失败），先落库再统一抛可读错误，
        # 这样「检测失败」也不会让追踪任务列表留空（BE-R1-5/N14）。
        results = await tracker.scan_platforms(
            content=request.content,
            title=request.title,
            keywords=request.keywords,
            platform_ids=effective_platforms,
            raise_on_error=False,
        )
    except UnknownCitationPlatformError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_PLATFORM", "message": str(exc)},
        ) from exc

    # N14：多平台同样逐平台落库（成功与失败都写）
    persisted, persist_error = _persist_check_results_safely(
        db,
        user_id=current_user["id"],
        content=request.content,
        title=request.title or "",
        content_url=request.content_url,
        keywords=persist_keywords,
        results=results,
    )

    failed = [r for r in results if r.error_message]
    if failed:
        # BE-R1-3 红线：有平台失败就不返回「检测完成」，按首条失败的三态抛错
        # （落库已在上面完成 ⇒ 失败也会留下追踪任务与历史）
        _raise_by_state(failed[0].error_state, Exception(failed[0].error_message))

    summary = tracker.summarize_citations(results)
    if len(effective_platforms) == len(AI_PLATFORMS):
        message = f"全平台扫描完成，发现 {summary.total_citations} 处引用"
    else:
        message = f"已检测 {len(results)} 个平台，发现 {summary.total_citations} 处引用"

    return BaseResponse(
        success=True,
        message=message,
        data={
            # 诚实引用说明
            "honesty_notice": {
                "source_type": "generic_web_search",
                "verification_status": "observed",
                "methodology": {
                    "method": "jina_web_search",
                    "source": "s.jina.ai",
                    "confidence": "low",
                    "note": "非官方 AI 平台引用 API，仅供参考"
                },
                "claim_level": "web_search_signal_only"
            },
            "summary": {
                "total_tracked": summary.total_tracked,
                "platforms_cited": summary.platforms_cited,
                "total_citations": summary.total_citations,
                "citation_rate": round(summary.citation_rate * 100, 1),
            },
            "results": [
                {
                    "platform": r.platform,
                    "platform_name": r.platform_name,
                    "was_cited": r.was_cited,
                    "source_type": "generic_web_search",
                    "verification_status": "observed" if r.was_cited else "unsupported",
                    "citation_url": r.citation_url,
                    "citation_snippet": r.citation_snippet[:300] if r.citation_snippet else None,
                    "citation_position": r.citation_position,
                    "citation_relevance": r.citation_relevance,
                    "scanned_at": r.scanned_at,
                    "error_message": r.error_message,
                }
                for r in results
            ],
            # 档位与平台集（新增契约字段）
            "total_platforms_checked": len(results),
            "effective_platforms": list(effective_platforms),
            "tier_applied": tier_applied,
            # N14：本次检测写入追踪任务的摘要（成功与失败都写）
            "persisted_tracks": persisted,
            "persist_error": persist_error,
        }
    )


@router.get("/platforms", response_model=BaseResponse)
async def get_platforms(current_user = Depends(get_current_user)):
    """获取支持的 AI 平台列表（含当前档位允许的平台集）

    免费档：tier.allowed_platforms = FREE_TIER_PLATFORMS（5 选 1）
    付费档：tier.allowed_platforms = AI_PLATFORMS（全平台）

    设计依据 P-05：平台选项与档位由后端下发，避免前端用用户级 seo_quota 的 plan
    作鉴权依据（组织级 plan 与用户级 plan 可能不同源）。
    """
    tracker = _build_tracker()
    platforms = tracker.get_supported_platforms()

    plan = "free"
    try:
        subject = resolve_quota_subject(current_user["id"], current_user)
        plan = subject.plan
    except Exception as exc:  # noqa: BLE001 - 只读端点按最严档兜底，不影响检测主链路
        logger.warning("解析档位失败，平台列表按 free 兜底: %s", exc)
        plan = "free"

    if plan == "free":
        allowed = [
            {"id": pid, "name": cfg["name"], "search_url": cfg["search_url"]}
            for pid, cfg in FREE_TIER_PLATFORMS.items()
        ]
    else:
        allowed = platforms

    return BaseResponse(
        success=True,
        message="获取成功",
        data={
            "platforms": platforms,
            "tier": {
                "plan": plan,
                "allowed_platforms": allowed,
                "default_platform": FREE_TIER_DEFAULT_PLATFORM if plan == "free" else None,
                "max_platforms_per_request": 1 if plan == "free" else len(platforms),
            },
        }
    )


# =============================================================================
# 追踪任务管理端点
# =============================================================================


@router.post("/track", response_model=BaseResponse)
async def create_tracking_task(
    request: CitationTrackRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
    # F6: 配额闸（P-02：免费档不得绕过 check 的单平台限制）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK)),
):
    """
    创建引用追踪任务
    
    - 创建追踪任务记录
    - 立即执行首次扫描
    - 免费档：强制单平台（与 /check 同一解析，传 ≥2 个返回 400）
    """
    # P-02：与 /check 复用同一档位解析，封堵免费用户绕开单平台限制
    requested = _normalize_requested_platforms(request.platforms, None)
    effective_platforms, _tier = _resolve_effective_platforms(quota.subject.plan, requested)

    tracker = _build_tracker()
    
    # 为每个平台创建追踪任务
    created_tracks = []
    
    try:
        for platform in effective_platforms:
            platform_config = tracker.resolve_platform_config(platform)

            # 创建追踪记录
            import hashlib
            content_hash = hashlib.sha256(request.content.encode('utf-8')).hexdigest()
            
            track = CitationTrack(
                user_id=current_user["id"],
                content_title=request.content_title,
                content_url=request.content_url,
                content_hash=content_hash,
                tracking_keywords=json.dumps(request.keywords, ensure_ascii=False),
                platform=platform,
                platform_name=platform_config["name"],
                citation_status="pending",
            )
            
            db.add(track)
            db.flush()  # 获取 ID
            
            # 执行首次检测（不抛：失败也要落库并带可读原因，见 BE-R1-5/N14）
            result = await tracker.check_citation(
                content=request.content,
                title=request.content_title,
                platform=platform,
                keywords=request.keywords,
            )
            
            # 更新追踪记录
            track.citation_status = "cited" if result.was_cited else "not_cited"
            track.citation_url = result.citation_url
            track.citation_snippet = result.citation_snippet
            track.citation_position = result.citation_position
            track.citation_relevance = result.citation_relevance
            track.last_scan_at = datetime.now()
            
            if result.was_cited:
                track.citation_count = 1
                track.first_cited_at = datetime.now()
                track.last_cited_at = datetime.now()
            
            if result.error_message:
                track.scan_error = result.error_message
                track.citation_status = "error"
            
            # 保存历史记录
            history = CitationHistory(
                citation_track_id=track.id,
                was_cited=result.was_cited,
                citation_url=result.citation_url,
                citation_snippet=result.citation_snippet,
                citation_position=result.citation_position,
                citation_relevance=result.citation_relevance,
                search_query=result.search_query,
                platform=platform,
                error_message=result.error_message,
            )
            db.add(history)
            
            created_tracks.append({
                "id": track.id,
                "platform": platform,
                "platform_name": track.platform_name,
                "citation_status": track.citation_status,
                "was_cited": result.was_cited,
                # C-S5：失败原因必须可读（前端可直接展示，不再是「错误」却无原因）
                "error_message": result.error_message,
            })
    except UnknownCitationPlatformError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_PLATFORM", "message": str(exc)},
        ) from exc
    
    db.commit()

    failed = [t for t in created_tracks if t["citation_status"] == "error"]
    if failed and len(failed) == len(created_tracks):
        # 全部失败：如实告知原因，不谎称「创建成功、检测完成」
        message = f"追踪任务已创建，但首次检测全部失败：{failed[0]['error_message']}"
    elif failed:
        message = f"创建了 {len(created_tracks)} 个追踪任务，其中 {len(failed)} 个首次检测失败"
    else:
        message = f"创建了 {len(created_tracks)} 个追踪任务"

    return BaseResponse(
        success=True,
        message=message,
        data={"tracks": created_tracks}
    )


@router.get("/tracks", response_model=BaseResponse)
async def get_tracking_tasks(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    platform: Optional[str] = None,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的追踪任务列表"""
    query = db.query(CitationTrack).filter(CitationTrack.user_id == current_user["id"])
    
    if status:
        query = query.filter(CitationTrack.citation_status == status)
    if platform:
        query = query.filter(CitationTrack.platform == platform)
    
    # 总数
    total = query.count()
    
    # 分页
    offset = (page - 1) * page_size
    tracks = query.order_by(desc(CitationTrack.created_at)).offset(offset).limit(page_size).all()
    
    return BaseResponse(
        success=True,
        message="获取成功",
        data={
            "total": total,
            "page": page,
            "page_size": page_size,
            "tracks": [
                {
                    "id": t.id,
                    "content_title": t.content_title,
                    "content_url": t.content_url,
                    "platform": t.platform,
                    "platform_name": t.platform_name,
                    "citation_status": t.citation_status,
                    "citation_count": t.citation_count,
                    # C-S5：状态为「错误」时必须带可读原因（此前只给状态不给原因）
                    "scan_error": t.scan_error,
                    "first_cited_at": t.first_cited_at.isoformat() if t.first_cited_at else None,
                    "last_cited_at": t.last_cited_at.isoformat() if t.last_cited_at else None,
                    "last_scan_at": t.last_scan_at.isoformat() if t.last_scan_at else None,
                    "created_at": t.created_at.isoformat(),
                }
                for t in tracks
            ]
        }
    )


@router.get("/tracks/{track_id}", response_model=BaseResponse)
async def get_tracking_task_detail(
    track_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取追踪任务详情和历史记录"""
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()
    
    if not track:
        raise HTTPException(status_code=404, detail="追踪任务不存在")
    
    # 获取历史记录
    history = db.query(CitationHistory).filter(
        CitationHistory.citation_track_id == track_id
    ).order_by(desc(CitationHistory.scanned_at)).limit(30).all()
    
    return BaseResponse(
        success=True,
        message="获取成功",
        data={
            "track": {
                "id": track.id,
                "content_title": track.content_title,
                "content_url": track.content_url,
                "platform": track.platform,
                "platform_name": track.platform_name,
                "citation_status": track.citation_status,
                "citation_count": track.citation_count,
                "scan_error": track.scan_error,
                "citation_url": track.citation_url,
                "citation_snippet": track.citation_snippet,
                "citation_position": track.citation_position,
                "citation_relevance": track.citation_relevance,
                "first_cited_at": track.first_cited_at.isoformat() if track.first_cited_at else None,
                "last_cited_at": track.last_cited_at.isoformat() if track.last_cited_at else None,
                "last_scan_at": track.last_scan_at.isoformat() if track.last_scan_at else None,
                "created_at": track.created_at.isoformat(),
            },
            "history": [
                {
                    "id": h.id,
                    "was_cited": h.was_cited,
                    "citation_url": h.citation_url,
                    "citation_snippet": h.citation_snippet,
                    "citation_position": h.citation_position,
                    "citation_relevance": h.citation_relevance,
                    "scanned_at": h.scanned_at.isoformat(),
                    "search_query": h.search_query,
                    "error_message": h.error_message,
                }
                for h in history
            ]
        }
    )


@router.post("/tracks/{track_id}/rescan", response_model=BaseResponse)
async def rescan_tracking_task(
    track_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
    # F6: 配额闸（P-02：免费档不得无限 rescan 消耗上游）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK)),
):
    """重新扫描追踪任务"""
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()
    
    if not track:
        raise HTTPException(status_code=404, detail="追踪任务不存在")
    
    # P-02：复用 /check 同一档位解析（平台由任务固定，单次仅 1 次 Jina；
    # 免费档对白名单外平台返回 400，见实现报告「已知限制」）
    effective_platforms, _tier = _resolve_effective_platforms(
        quota.subject.plan, [track.platform]
    )
    rescan_platform = effective_platforms[0]
    
    tracker = _build_tracker()
    
    # 解析追踪关键词
    keywords = json.loads(track.tracking_keywords) if track.tracking_keywords else []
    
    # 执行检测
    try:
        result = await tracker.check_citation(
            content=f"{track.content_title}",  # 简化，实际应该存储完整内容
            title=track.content_title,
            platform=rescan_platform,
            keywords=keywords,
        )
    except UnknownCitationPlatformError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_PLATFORM", "message": str(exc)},
        ) from exc
    
    # 更新追踪记录
    was_previously_cited = track.citation_status == "cited"
    
    track.citation_status = "cited" if result.was_cited else "not_cited"
    track.last_scan_at = datetime.now()
    track.citation_url = result.citation_url
    track.citation_snippet = result.citation_snippet
    track.citation_position = result.citation_position
    track.citation_relevance = result.citation_relevance
    
    if result.error_message:
        track.scan_error = result.error_message
        track.citation_status = "error"
    
    # 更新引用计数
    if result.was_cited and not was_previously_cited:
        track.citation_count = 1
        track.first_cited_at = datetime.now()
        track.last_cited_at = datetime.now()
    elif result.was_cited:
        track.citation_count += 1
        track.last_cited_at = datetime.now()
    
    # 保存历史记录
    history = CitationHistory(
        citation_track_id=track.id,
        was_cited=result.was_cited,
        citation_url=result.citation_url,
        citation_snippet=result.citation_snippet,
        citation_position=result.citation_position,
        citation_relevance=result.citation_relevance,
        search_query=result.search_query,
        platform=track.platform,
        error_message=result.error_message,
    )
    db.add(history)
    db.commit()
    
    # C-S5 红线：「错误」与「已完成」不得并存 ⇒ 失败时如实返回原因
    if result.error_message:
        return BaseResponse(
            success=False,
            message=f"重新扫描失败：{result.error_message}",
            data={
                "track_id": track.id,
                "was_cited": False,
                "citation_status": track.citation_status,
                "error_message": result.error_message,
                "citation_count": track.citation_count,
            },
        )

    return BaseResponse(
        success=True,
        message=f"重新扫描完成: {'发现引用' if result.was_cited else '未发现引用'}",
        data={
            "track_id": track.id,
            "was_cited": result.was_cited,
            "citation_position": result.citation_position,
            "citation_count": track.citation_count,
        }
    )


@router.delete("/tracks/{track_id}", response_model=BaseResponse)
async def delete_tracking_task(
    track_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除追踪任务"""
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()
    
    if not track:
        raise HTTPException(status_code=404, detail="追踪任务不存在")
    
    db.delete(track)
    db.commit()
    
    return BaseResponse(
        success=True,
        message="删除成功"
    )


@router.get("/stats", response_model=BaseResponse)
async def get_citation_stats(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取引用统计信息"""
    # 基础统计
    total_tracks = db.query(CitationTrack).filter(
        CitationTrack.user_id == current_user["id"]
    ).count()
    
    cited_tracks = db.query(CitationTrack).filter(
        CitationTrack.user_id == current_user["id"],
        CitationTrack.citation_status == "cited"
    ).count()
    
    # 各平台统计
    platform_stats = db.query(
        CitationTrack.platform,
        CitationTrack.platform_name,
        func.count(CitationTrack.id).label("total"),
        func.sum(case((CitationTrack.citation_status == "cited", 1), else_=0)).label("cited")
    ).filter(
        CitationTrack.user_id == current_user["id"]
    ).group_by(
        CitationTrack.platform,
        CitationTrack.platform_name
    ).all()
    
    # 最近引用
    recent_citations = db.query(CitationTrack).filter(
        CitationTrack.user_id == current_user["id"],
        CitationTrack.citation_status == "cited"
    ).order_by(desc(CitationTrack.last_cited_at)).limit(10).all()
    
    return BaseResponse(
        success=True,
        message="获取成功",
        data={
            "total_tracks": total_tracks,
            "cited_tracks": cited_tracks,
            "citation_rate": round(cited_tracks / total_tracks * 100, 1) if total_tracks > 0 else 0,
            "platform_stats": [
                {
                    "platform": p.platform,
                    "platform_name": p.platform_name,
                    "total": p.total,
                    "cited": p.cited or 0,
                    "rate": round((p.cited or 0) / p.total * 100, 1) if p.total > 0 else 0,
                }
                for p in platform_stats
            ],
            "recent_citations": [
                {
                    "id": t.id,
                    "content_title": t.content_title,
                    "platform": t.platform,
                    "platform_name": t.platform_name,
                    "last_cited_at": t.last_cited_at.isoformat() if t.last_cited_at else None,
                }
                for t in recent_citations
            ]
        }
    )


# =============================================================================
# F8: 引用观察端点
# =============================================================================

@router.post("/observe", response_model=BaseResponse)
async def observe_citation(
    request: CitationObserveRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
    # F8: 挂配额（按关键词数计费）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK, mode="auto")),
):
    """
    网页检索观察（F8 新接口）

    - 使用网页检索（Jina）做一次观察
    - 不声称检测到 AI 引用，只报告是否在检索结果中观察到
    - 按关键词数计费
    """
    user_id = current_user["id"]

    # 检查 Jina key 配置（BE-R1-3：与 /check 共用唯一取键点 _jina_api_key，
    # 未配置 key 返回 503 + 可读文案，不扣费、不发请求）
    jina_key = _jina_api_key()
    if not jina_key:
        # F8: 未配置 key 返回 503，不扣费
        raise HTTPException(
            status_code=503,
            detail={"error_code": "OBSERVATION_PROVIDER_UNAVAILABLE", "message": JINA_UNCONFIGURED_MESSAGE},
        )

    try:
        import httpx

        # 取第一个关键词做一次检索（不再按平台循环）
        keyword = request.tracking_keywords[0]
        search_url = f"https://s.jina.ai/{keyword}"

        headers = {
            "Authorization": f"Bearer {jina_key}",
            "Accept": "application/json"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(search_url, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        # 提取检索结果内容
        results = data.get("results", [])
        content_parts = []
        for item in results:
            content_parts.append(item.get("content", ""))
        search_content = " ".join(content_parts)

        # 匹配检测
        matched = False
        matched_by = None
        confidence = None

        # 1. URL 精确匹配
        if request.content_url:
            normalized_url = normalize_url(request.content_url)
            if normalized_url and normalize_url(search_content).find(normalized_url) >= 0:
                matched = True
                matched_by = "url"
                confidence = "high"

        # 2. 标题 bigram 相似度
        if not matched and request.content_title:
            result = match_content(search_content, request.content_url or "", request.content_title)
            matched = result["matched"]
            matched_by = result["matched_by"]
            confidence = result["confidence"]

        # 构建观察结果
        observation_status = "observed" if matched else "not_observed"

        return BaseResponse(
            success=True,
            message="观察完成",
            data={
                "track_id": None,  # F8: 简化为直接返回观察结果
                "observation": {
                    "method": "web_search_observation",
                    "provider": "jina_search",
                    "status": observation_status,
                    "matched_by": matched_by,
                    "confidence": confidence,
                    "observed_at": datetime.now().isoformat()
                },
                "verification": {
                    "status": "unverified"
                },
                "disclaimer": "网页检索观察结果，不代表任何 AI 产品已引用该内容"
            }
        )

    except httpx.TimeoutException:
        # F8: 超时返回 502
        raise HTTPException(
            status_code=502,
            detail={"error_code": "OBSERVATION_PROVIDER_ERROR", "message": JINA_UPSTREAM_FAILED_MESSAGE},
        )
    except httpx.HTTPStatusError as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        if status in (401, 403):
            # BE-R1-3 三态②：key 已配置但被拒 ⇒ 鉴权失败，与上游故障区分
            raise HTTPException(
                status_code=502,
                detail={"error_code": "OBSERVATION_PROVIDER_AUTH_FAILED", "message": JINA_AUTH_FAILED_MESSAGE},
            ) from e
        raise HTTPException(
            status_code=502,
            detail={"error_code": "OBSERVATION_PROVIDER_ERROR", "message": JINA_UPSTREAM_FAILED_MESSAGE},
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail={"error_code": "OBSERVATION_FAILED", "message": f"观察失败：{JINA_UPSTREAM_FAILED_MESSAGE}"},
        ) from e


@router.post("/verify/{track_id}", response_model=BaseResponse)
async def verify_citation(
    track_id: int,
    request: CitationVerifyRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    人工验证引用（F14 方案 A - JSON body 落库）

    - 用户在真实 AI 产品中看到引用后自行标记
    - 不计费
    - 非本人 404
    - 缺证据 422
    """
    # 获取追踪记录（校验用户权限）
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()

    if not track:
        raise HTTPException(status_code=404, detail="追踪记录不存在")

    # 校验状态值
    allowed_statuses = {"unverified", "user_verified", "rejected"}
    if request.status not in allowed_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"status 必须是 {allowed_statuses} 之一"
        )

    # user_verified 时，evidence_url 或 evidence_note 至少填一个
    if request.status == "user_verified" and not request.evidence_url and not request.evidence_note:
        raise HTTPException(
            status_code=422,
            detail="user_verified 时，evidence_url 或 evidence_note 至少填一个"
        )

    # 更新验证状态（落库）
    track.verification_status = request.status
    if request.platform_label:
        track.verification_platform = request.platform_label
    if request.evidence_url:
        track.verification_evidence_url = request.evidence_url
    if request.evidence_note:
        track.verification_evidence_note = request.evidence_note
    track.verified_at = datetime.now()

    db.commit()
    db.refresh(track)

    return BaseResponse(
        success=True,
        message="验证状态已更新",
        data={
            "track_id": track.id,
            "verification_status": track.verification_status,
            "verification_platform": track.verification_platform,
            "verification_evidence_url": track.verification_evidence_url,
            "verification_evidence_note": track.verification_evidence_note,
            "verified_at": track.verified_at.isoformat() if track.verified_at else None,
        }
    )


@router.post("/verify/{track_id}/update", response_model=BaseResponse)
async def update_verification(
    track_id: int,
    status: str = Query(..., description="验证状态: unverified/user_verified/rejected"),
    platform_label: Optional[str] = Query(None, description="验证平台标签"),
    evidence_url: Optional[str] = Query(None, description="证据 URL"),
    evidence_note: Optional[str] = Query(None, description="证据备注"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    更新引用验证状态（F8）

    - PATCH 更新逻辑
    - user_verified 时，evidence_url 或 evidence_note 至少填一个
    - 只能更新自己的追踪记录
    """
    from datetime import datetime

    # 校验状态值
    allowed_statuses = {"unverified", "user_verified", "rejected"}
    if status not in allowed_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"status 必须是 {allowed_statuses} 之一"
        )

    # user_verified 时，evidence_url 或 evidence_note 至少填一个
    if status == "user_verified" and not evidence_url and not evidence_note:
        raise HTTPException(
            status_code=422,
            detail="user_verified 时，evidence_url 或 evidence_note 至少填一个"
        )

    # 获取追踪记录（校验用户权限）
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()

    if not track:
        raise HTTPException(status_code=404, detail="追踪记录不存在")

    # 更新验证状态
    track.verification_status = status
    if platform_label:
        track.verification_platform = platform_label
    if evidence_url:
        track.verification_evidence_url = evidence_url
    if evidence_note:
        track.verification_evidence_note = evidence_note
    track.verified_at = datetime.now()

    db.commit()
    db.refresh(track)

    # 返回更新后的信息
    return BaseResponse(
        success=True,
        message="验证状态已更新",
        data={
            "track_id": track.id,
            "verification_status": track.verification_status,
            "verification_platform": track.verification_platform,
            "verification_evidence_url": track.verification_evidence_url,
            "verification_evidence_note": track.verification_evidence_note,
            "verified_at": track.verified_at.isoformat() if track.verified_at else None,
        }
    )
