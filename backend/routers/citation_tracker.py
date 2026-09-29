"""
AI 引用追踪 API 路由

提供内容引用检测和追踪功能。
"""
from datetime import datetime
from typing import List, Optional
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, case

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import CitationTrack, CitationHistory
from backend.models.schemas import BaseResponse
from backend.core.database import get_db

# 引用追踪服务
from backend.services.citation_tracker_service import CitationTracker, AI_PLATFORMS

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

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
