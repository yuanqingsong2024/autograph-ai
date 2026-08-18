"""
推荐系统 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from core.database_config import db_manager
from services.recommendation_service import RecommendationService
from services.trending_crawler import TrendingCrawler

router = APIRouter(tags=["recommendations"])


# Pydantic 模型
class FeedbackRequest(BaseModel):
    recommendation_id: int
    action: str  # click, use, dismiss
    feedback: Optional[str] = None  # like, dislike, neutral
    comment: Optional[str] = None


class TopicUsageRequest(BaseModel):
    topic_id: int
    content_id: Optional[int] = None
    usage_type: str = "direct"  # direct, template, ai_generation
    success: bool = True


# 依赖注入
def get_recommendation_service():
    return RecommendationService(db_manager)


def get_current_user_id() -> int:
    # 临时返回固定用户ID（实际应该从JWT token获取）
    return 1


@router.get("/topics")
async def get_recommended_topics(
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    category: Optional[str] = Query(None, description="分类筛选"),
    refresh: bool = Query(False, description="是否刷新推荐"),
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    获取个性化推荐主题
    
    - **limit**: 返回数量 (1-50)
    - **category**: 分类筛选
    - **refresh**: 是否刷新推荐
    """
    try:
        recommendations = await service.get_recommendations(
            user_id=user_id,
            limit=limit,
            category=category,
            refresh=refresh
        )
        
        return {
            "success": True,
            "data": {
                "topics": recommendations,
                "total": len(recommendations),
                "user_id": user_id
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取推荐失败: {str(e)}")


@router.get("/trending")
async def get_trending_topics(
    limit: int = Query(10, ge=1, le=50),
    source: Optional[str] = Query(None, description="来源筛选"),
    category: Optional[str] = Query(None, description="分类筛选"),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    获取热点话题
    
    - **limit**: 返回数量
    - **source**: 来源 (weibo, baidu, zhihu, custom)
    - **category**: 分类筛选
    """
    try:
        topics = await service.get_trending_topics(
            limit=limit,
            source=source,
            category=category
        )
        
        return {
            "success": True,
            "data": {
                "topics": topics,
                "total": len(topics)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取热点话题失败: {str(e)}")


@router.get("/profile")
async def get_user_profile(
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    获取用户画像
    """
    try:
        profile = await service.get_user_profile(user_id)
        
        return {
            "success": True,
            "data": profile
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户画像失败: {str(e)}")


@router.post("/profile/update")
async def update_user_profile(
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    更新用户画像
    基于用户历史行为重新分析
    """
    try:
        await service.update_user_profile(user_id)
        
        return {
            "success": True,
            "message": "用户画像更新成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新用户画像失败: {str(e)}")


@router.post("/feedback")
async def record_feedback(
    request: FeedbackRequest,
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    记录推荐反馈
    
    - **recommendation_id**: 推荐记录ID
    - **action**: 操作类型 (click, use, dismiss)
    - **feedback**: 反馈 (like, dislike, neutral)
    - **comment**: 反馈评论
    """
    try:
        await service.record_feedback(
            recommendation_id=request.recommendation_id,
            action=request.action,
            feedback=request.feedback,
            comment=request.comment
        )
        
        return {
            "success": True,
            "message": "反馈记录成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"记录反馈失败: {str(e)}")


@router.post("/topic/usage")
async def record_topic_usage(
    request: TopicUsageRequest,
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    记录话题使用
    
    - **topic_id**: 话题ID
    - **content_id**: 生成的内容ID
    - **usage_type**: 使用类型 (direct, template, ai_generation)
    - **success**: 是否成功
    """
    try:
        await service.record_topic_usage(
            user_id=user_id,
            topic_id=request.topic_id,
            content_id=request.content_id,
            usage_type=request.usage_type,
            success=request.success
        )
        
        return {
            "success": True,
            "message": "使用记录成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"记录使用失败: {str(e)}")


@router.get("/categories")
async def get_topic_categories():
    """
    获取话题分类列表
    """
    categories = [
        {"value": "科技", "label": "科技"},
        {"value": "娱乐", "label": "娱乐"},
        {"value": "社会", "label": "社会"},
        {"value": "财经", "label": "财经"},
        {"value": "体育", "label": "体育"},
        {"value": "教育", "label": "教育"},
        {"value": "健康", "label": "健康"},
        {"value": "职场", "label": "职场"},
        {"value": "营销", "label": "营销"},
        {"value": "运营", "label": "运营"},
        {"value": "汽车", "label": "汽车"},
        {"value": "其他", "label": "其他"}
    ]
    
    return {
        "success": True,
        "data": categories
    }


@router.get("/suggestions")
async def get_topic_suggestions(
    keyword: str = Query(..., description="搜索关键词"),
    limit: int = Query(5, ge=1, le=20),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    根据关键词获取话题建议
    """
    try:
        async with TrendingCrawler(db_manager) as crawler:
            suggestions = await crawler.get_topic_suggestions(keyword, limit)
        
        return {
            "success": True,
            "data": {
                "suggestions": suggestions,
                "keyword": keyword
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")


@router.post("/trending/update")
async def update_trending_topics(
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    手动更新热点话题
    （管理员功能）
    """
    try:
        async with TrendingCrawler(db_manager) as crawler:
            results = await crawler.update_all_trending()
        
        return {
            "success": True,
            "data": results,
            "message": "热点话题更新成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新热点话题失败: {str(e)}")


@router.get("/statistics")
async def get_recommendation_statistics(
    user_id: int = Depends(get_current_user_id),
    service: RecommendationService = Depends(get_recommendation_service)
):
    """
    获取推荐统计信息
    """
    try:
        # 推荐总数
        total_query = """
            SELECT COUNT(*) as total
            FROM recommendation_logs
            WHERE user_id = ?
        """
        total_result = db_manager.execute_query(total_query, [user_id])
        total = total_result[0]['total'] if total_result else 0
        
        # 点击率
        click_query = """
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_clicked = 1 THEN 1 ELSE 0 END) as clicked
            FROM recommendation_logs
            WHERE user_id = ?
        """
        click_result = db_manager.execute_query(click_query, [user_id])
        click_rate = 0.0
        if click_result and click_result[0]['total'] > 0:
            click_rate = click_result[0]['clicked'] / click_result[0]['total']
        
        # 使用率
        use_query = """
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_used = 1 THEN 1 ELSE 0 END) as used
            FROM recommendation_logs
            WHERE user_id = ?
        """
        use_result = db_manager.execute_query(use_query, [user_id])
        use_rate = 0.0
        if use_result and use_result[0]['total'] > 0:
            use_rate = use_result[0]['used'] / use_result[0]['total']
        
        # 最近使用的话题
        recent_query = """
            SELECT topic_title, used_at
            FROM topic_usage_logs
            WHERE user_id = ?
            ORDER BY used_at DESC
            LIMIT 5
        """
        recent_topics = db_manager.execute_query(recent_query, [user_id])
        
        return {
            "success": True,
            "data": {
                "total_recommendations": total,
                "click_rate": round(click_rate * 100, 2),
                "use_rate": round(use_rate * 100, 2),
                "recent_topics": recent_topics or []
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "recommendation-system",
        "timestamp": datetime.now().isoformat()
    }
