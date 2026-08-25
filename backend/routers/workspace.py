"""
内容审核和变形 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from backend.services.content_audit import (
    audit_content,
    AuditMode,
    ContentAuditRequest,
    get_mode_description,
)
from backend.services.content_adaptation import (
    adapt_for_platform,
    AdaptationMode,
)


router = APIRouter(prefix="/workspace", tags=["内容工作台"])


# 请求/响应模型
class AuditRequest(BaseModel):
    content: str
    mode: str = "standard"  # strict, standard, lenient
    brand_id: Optional[int] = None
    forbidden_words: Optional[list[str]] = None


class AdaptationRequest(BaseModel):
    content: str
    platforms: list[str]  # ["weibo", "zhihu", "xiaohongshu"]
    brand_id: Optional[int] = None


class ProcessRequest(BaseModel):
    content: str
    title: Optional[str] = None
    brand_id: Optional[int] = None
    platforms: list[str] = []
    audit_mode: str = "standard"
    forbidden_words: Optional[list[str]] = None


class AuditResponse(BaseModel):
    mode: str
    score: int
    issues: list[dict]
    keywords: list[str]
    statistics: dict


class AdaptationResponse(BaseModel):
    adapted: dict[str, str]
    fingerprints: dict[str, str]


class ProcessResponse(BaseModel):
    audit: AuditResponse
    adapted: Optional[dict[str, str]] = None


@router.get("/audit-modes")
async def get_audit_modes():
    """获取审核模式列表"""
    return {
        "modes": [
            {"value": "strict", "label": "严格模式", "description": get_mode_description(AuditMode.STRICT)},
            {"value": "standard", "label": "标准模式", "description": get_mode_description(AuditMode.STANDARD)},
            {"value": "lenient", "label": "宽松模式", "description": get_mode_description(AuditMode.LENIENT)},
        ]
    }


@router.get("/platforms")
async def get_platforms():
    """获取支持的平台列表"""
    return {
        "platforms": [
            {"value": "weibo", "label": "微博", "max_length": 2000, "emoji_allowed": True},
            {"value": "zhihu", "label": "知乎", "max_length": 5000, "emoji_allowed": False},
            {"value": "xiaohongshu", "label": "小红书", "max_length": 1000, "emoji_allowed": True},
            {"value": "douyin", "label": "抖音", "max_length": 150, "emoji_allowed": True},
            {"value": "wechat", "label": "微信公众号", "max_length": 60000, "emoji_allowed": True},
        ]
    }


@router.post("/audit", response_model=AuditResponse)
async def audit_content_api(request: AuditRequest):
    """审核内容"""
    try:
        mode = AuditMode(request.mode)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"无效的审核模式: {request.mode}")
    
    audit_request = ContentAuditRequest(
        content=request.content,
        mode=mode,
        brand_id=request.brand_id,
        forbidden_words=request.forbidden_words,
    )
    
    result = audit_content(audit_request)
    
    return AuditResponse(
        mode=result.mode.value,
        score=result.score,
        issues=[issue.model_dump() for issue in result.issues],
        keywords=result.keywords,
        statistics=result.statistics,
    )


@router.post("/adapt", response_model=AdaptationResponse)
async def adapt_content_api(request: AdaptationRequest):
    """适配内容到多个平台"""
    # 验证平台
    valid_platforms = set(p.value for p in AdaptationMode)
    for p in request.platforms:
        if p not in valid_platforms:
            raise HTTPException(status_code=400, detail=f"不支持的平台: {p}")
    
    adapted = adapt_for_platform(request.content, AdaptationMode.WEIBO)
    
    # 只返回请求的平台
    filtered = {k: v for k, v in adapted.items() if k in request.platforms}
    
    return AdaptationResponse(
        adapted=filtered,
        fingerprints={p: adapted[p][:32] for p in filtered},
    )


@router.post("/process", response_model=ProcessResponse)
async def process_content(request: ProcessRequest):
    """一键处理：审核 + 适配"""
    # 1. 审核内容
    try:
        mode = AuditMode(request.audit_mode)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"无效的审核模式")
    
    audit_request = ContentAuditRequest(
        content=request.content,
        mode=mode,
        brand_id=request.brand_id,
        forbidden_words=request.forbidden_words,
    )
    audit_result = audit_content(audit_request)
    
    # 2. 适配内容
    adapted = None
    if request.platforms:
        valid_platforms = set(p.value for p in AdaptationMode)
        platforms = [p for p in request.platforms if p in valid_platforms]
        if platforms:
            all_adapted = adapt_for_platform(request.content, AdaptationMode.WEIBO)
            adapted = {k: v for k, v in all_adapted.items() if k in platforms}
    
    return ProcessResponse(
        audit=AuditResponse(
            mode=audit_result.mode.value,
            score=audit_result.score,
            issues=[issue.model_dump() for issue in audit_result.issues],
            keywords=audit_result.keywords,
            statistics=audit_result.statistics,
        ),
        adapted=adapted,
    )
