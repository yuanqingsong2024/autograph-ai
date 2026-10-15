"""
AI 引用追踪 API 路由

提供内容引用检测和追踪功能。
"""
from datetime import datetime
from typing import List, Optional
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, case

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import CitationTrack, CitationHistory
from backend.models.schemas import BaseResponse
from backend.core.database import get_db

# 引用追踪服务
from backend.services.citation_tracker_service import CitationTracker, AI_PLATFORMS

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
    platform: Optional[str] = None  # 指定平台，不指定则扫描所有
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
# 引用检测端点
# =============================================================================


@router.post("/check", response_model=BaseResponse)
async def check_citation(
    request: CitationCheckRequest,
    current_user = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.CITATION_CHECK)),
):
    """
    检测内容是否被 AI 平台引用
    
    - 提取内容关键词进行搜索
    - 检查搜索结果中是否包含原内容
    - 返回引用检测结果
    """
    tracker = CitationTracker()
    
    if request.platform:
        # 单平台检测
        result = await tracker.check_citation(
            content=request.content,
            title=request.title,
            platform=request.platform,
            keywords=request.keywords,
        )
        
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
                    "supports_citation_check": AI_PLATFORMS.get(request.platform, {}).get("supports_citation_check", False)
                },
                # 其他字段
                "citation_url": result.citation_url,
                "citation_snippet": result.citation_snippet,
                "citation_position": result.citation_position,
                "citation_relevance": result.citation_relevance,
                "search_query": result.search_query,
                "scanned_at": result.scanned_at,
                "error_message": result.error_message,
            }
        )
    else:
        # 全平台扫描
        results = await tracker.scan_all_platforms(
            content=request.content,
            title=request.title,
            keywords=request.keywords,
        )
        
        summary = tracker.summarize_citations(results)

        return BaseResponse(
            success=True,
            message=f"全平台扫描完成，发现 {summary.total_citations} 处引用",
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
            }
        )


@router.get("/platforms", response_model=BaseResponse)
async def get_platforms(current_user = Depends(get_current_user)):
    """获取支持的 AI 平台列表"""
    tracker = CitationTracker()
    platforms = tracker.get_supported_platforms()
    
    return BaseResponse(
        success=True,
        message="获取成功",
        data={"platforms": platforms}
    )


# =============================================================================
# 追踪任务管理端点
# =============================================================================


@router.post("/track", response_model=BaseResponse)
async def create_tracking_task(
    request: CitationTrackRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建引用追踪任务
    
    - 创建追踪任务记录
    - 立即执行首次扫描
    """
    tracker = CitationTracker()
    
    # 为每个平台创建追踪任务
    created_tracks = []
    
    for platform in request.platforms:
        if platform not in AI_PLATFORMS:
            continue
        
        # 创建追踪记录
        import hashlib
        content_hash = hashlib.sha256(request.content.encode('utf-8')).hexdigest()
        
        track = CitationTrack(
            user_id=current_user["id"],
            content_title=request.content_title,
            content_url=request.content_url,
            content_hash=content_hash,
            tracking_keywords=json.dumps(request.keywords),
            platform=platform,
            platform_name=AI_PLATFORMS[platform]["name"],
            citation_status="pending",
        )
        
        db.add(track)
        db.flush()  # 获取 ID
        
        # 执行首次检测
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
        })
    
    db.commit()
    
    return BaseResponse(
        success=True,
        message=f"创建了 {len(created_tracks)} 个追踪任务",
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
    db: Session = Depends(get_db)
):
    """重新扫描追踪任务"""
    track = db.query(CitationTrack).filter(
        CitationTrack.id == track_id,
        CitationTrack.user_id == current_user["id"]
    ).first()
    
    if not track:
        raise HTTPException(status_code=404, detail="追踪任务不存在")
    
    tracker = CitationTracker()
    
    # 解析追踪关键词
    keywords = json.loads(track.tracking_keywords) if track.tracking_keywords else []
    
    # 执行检测
    result = await tracker.check_citation(
        content=f"{track.content_title}",  # 简化，实际应该存储完整内容
        title=track.content_title,
        platform=track.platform,
        keywords=keywords,
    )
    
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

    # 检查 Jina key 配置
    jina_key = getattr(settings, "JINA_READER_API_KEY", None) if 'settings' in dir() else None
    if not jina_key:
        # F8: 未配置 key 返回 503，不扣费
        raise HTTPException(
            status_code=503,
            detail="OBSERVATION_PROVIDER_UNAVAILABLE: 检索服务未配置"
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
            detail="OBSERVATION_PROVIDER_ERROR: 上游请求超时"
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"OBSERVATION_PROVIDER_ERROR: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"OBSERVATION_FAILED: {str(e)}"
        )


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


@router.get("/platforms", response_model=BaseResponse)
async def get_observation_platforms(
    current_user = Depends(get_current_user),
):
    """
    获取引用观察平台信息（F8）

    - 不再返回各平台检测能力
    - 只返回验证时可用的标签列表
    """
    return BaseResponse(
        success=True,
        message="获取成功",
        data={
            "observation_method": "web_search_observation",
            "provider_configured": True,  # TODO: 检查实际配置
            "verification_platform_labels": [
                "doubao", "kimi", "wenxin", "deepseek",
                "tongyi", "yuanbao", "perplexity", "chatgpt", "other"
            ]
        }
    )
