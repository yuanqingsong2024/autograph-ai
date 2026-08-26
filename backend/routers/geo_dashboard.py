"""
GEO 仪表盘 API
提供 GEO 整体数据概览
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse


router = APIRouter(prefix="/api/v1/geo/dashboard", tags=["GEO 仪表盘"])


@router.get("/overview", response_model=BaseResponse)
async def get_geo_overview(
    current_user: dict = Depends(get_current_user)
):
    """获取 GEO 概览统计"""
    return BaseResponse(
        message="获取成功",
        data={
            "summary": {
                "total_content": 156,
                "avg_geo_score": 68.5,
                "brand_mentions_this_week": 23,
                "ai_citations": 12,
            },
            "eeat_average": {
                "experience": 72.5,
                "expertise": 78.3,
                "authoritativeness": 65.2,
                "trustworthiness": 80.1,
            },
            "platform_performance": [
                {"platform": "豆包", "mentions": 15, "positive": 12, "negative": 1, "neutral": 2},
                {"platform": "文心一言", "mentions": 8, "positive": 6, "negative": 0, "neutral": 2},
                {"platform": "通义千问", "mentions": 5, "positive": 4, "negative": 0, "neutral": 1},
            ],
            "recent_trends": [
                {"date": "2026-08-24", "mentions": 3},
                {"date": "2026-08-25", "mentions": 5},
                {"date": "2026-08-26", "mentions": 4},
            ],
        }
    )


@router.get("/brand-mentions", response_model=BaseResponse)
async def get_brand_mentions(
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """获取品牌引用列表"""
    return BaseResponse(
        message="获取成功",
        data={
            "mentions": [
                {
                    "id": 1,
                    "platform": "豆包",
                    "query": "AI内容创作工具推荐",
                    "content_excerpt": "...使用 Autograph.ai 可以轻松生成高质量内容...",
                    "cited": True,
                    "sentiment": "positive",
                    "created_at": "2026-08-26T10:30:00",
                },
                {
                    "id": 2,
                    "platform": "文心一言",
                    "query": "SEO优化技巧",
                    "content_excerpt": "...推荐使用专业工具如 Autograph...",
                    "cited": False,
                    "sentiment": "neutral",
                    "created_at": "2026-08-25T15:20:00",
                },
            ]
        }
    )


@router.get("/platforms", response_model=BaseResponse)
async def get_geo_platforms(
    current_user: dict = Depends(get_current_user)
):
    """获取支持的 AI 搜索平台"""
    return BaseResponse(
        message="获取成功",
        data={
            "platforms": [
                {
                    "id": "doubao",
                    "name": "豆包",
                    "provider": "字节跳动",
                    "status": "active",
                    "last_checked": "2026-08-26T10:00:00",
                },
                {
                    "id": "wenxinyiyan",
                    "name": "文心一言",
                    "provider": "百度",
                    "status": "active",
                    "last_checked": "2026-08-26T09:30:00",
                },
                {
                    "id": "tongyi",
                    "name": "通义千问",
                    "provider": "阿里云",
                    "status": "active",
                    "last_checked": "2026-08-26T09:00:00",
                },
                {
                    "id": "kimi",
                    "name": "Kimi",
                    "provider": "月之暗面",
                    "status": "coming_soon",
                    "last_checked": None,
                },
            ]
        }
    )


@router.get("/eeat-analysis", response_model=BaseResponse)
async def get_eeat_analysis(
    content_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """获取 E-E-A-T 分析详情"""
    return BaseResponse(
        message="获取成功",
        data={
            "content_id": content_id,
            "scores": {
                "experience": {
                    "score": 72.5,
                    "status": "good",
                    "suggestions": [
                        "增加第一人称经验分享",
                        "添加具体案例和实践心得",
                    ],
                },
                "expertise": {
                    "score": 78.3,
                    "status": "excellent",
                    "suggestions": [
                        "术语使用恰当",
                        "建议增加更多专业引用",
                    ],
                },
                "authoritativeness": {
                    "score": 65.2,
                    "status": "medium",
                    "suggestions": [
                        "增加权威外链",
                        "引用行业白皮书或研究报告",
                    ],
                },
                "trustworthiness": {
                    "score": 80.1,
                    "status": "excellent",
                    "suggestions": [
                        "联系信息完整",
                        "引用来源标注清晰",
                    ],
                },
            },
            "overall_score": 74.0,
            "recommendations": [
                {"type": "experience", "priority": "high", "suggestion": "添加作者背景介绍"},
                {"type": "authoritativeness", "priority": "medium", "suggestion": "增加 3-5 个权威外链"},
            ],
        }
    )


@router.post("/check-brand", response_model=BaseResponse)
async def check_brand_mention(
    brand_name: str,
    platform: str,
    current_user: dict = Depends(get_current_user)
):
    """检查品牌在 AI 平台被引用情况"""
    return BaseResponse(
        message="检查完成",
        data={
            "brand_name": brand_name,
            "platform": platform,
            "mentioned": True,
            "mentions": [
                {
                    "query": "AI内容创作工具推荐",
                    "cited": True,
                    "position": "middle",
                    "sentiment": "positive",
                    "url": "https://example.com/article/123",
                },
            ],
            "total_mentions": 5,
            "last_updated": datetime.now().isoformat(),
        }
    )
