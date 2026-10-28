"""
Quick-Win 关键词检测 API 路由

提供 Quick-Win SEO 机会的 HTTP API 接口。
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.quick_win_detector import QuickWinDetector, quick_win_summary_to_dict
except ImportError:
    from backend.services.quick_win_detector import QuickWinDetector, quick_win_summary_to_dict

router = APIRouter(prefix="/api/v1/keywords/quick-wins", tags=["Quick-Win 关键词"])


# =============================================================================
# API 端点
# =============================================================================

@router.get("/analyze", response_model=dict)
async def analyze_quick_wins(
    property_url: str = Query(..., description="GSC 属性 URL"),
    days: int = Query(90, ge=7, le=365, description="分析天数"),
    limit: int = Query(50, ge=1, le=200, description="返回数量上限"),
    min_impressions: int = Query(100, ge=10, description="最低月展示量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取 Quick-Win SEO 机会

    识别排名在 4-20 位、有展示量但未进入首页的关键词，
    这些是"快速见效"的机会——只需小幅优化即可获得显著点击增长。
    """
    try:
        detector = QuickWinDetector()

        result = detector.analyze(
            property_url=property_url,
            days=days,
            limit=limit,
            min_impressions=min_impressions
        )

        return {
            "success": True,
            "data": quick_win_summary_to_dict(result)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/keyword/{keyword}", response_model=dict)
async def get_keyword_details(
    keyword: str,
    property_url: str = Query(..., description="GSC 属性 URL"),
    days: int = Query(90, ge=7, le=365, description="分析天数"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取单个关键词的详细分析

    包括当前位置、展示量、CTR 和优化建议。
    """
    from urllib.parse import unquote

    try:
        # URL 解码关键词
        keyword = unquote(keyword)

        detector = QuickWinDetector()

        details = detector.get_keyword_details(
            property_url=property_url,
            keyword=keyword,
            days=days
        )

        return {
            "success": True,
            "data": details
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.get("/top-opportunities", response_model=dict)
async def get_top_opportunities(
    property_url: str = Query(..., description="GSC 属性 URL"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取 Top Quick-Win 机会

    只返回潜在点击增量最大的关键词，按价值排序。
    """
    try:
        detector = QuickWinDetector()

        result = detector.analyze(
            property_url=property_url,
            days=90,
            limit=limit,
            min_impressions=100
        )

        # 只返回 Top N
        top_opportunities = [
            {
                "keyword": o.keyword,
                "position": round(o.current_position, 1),
                "impressions": o.impressions,
                "ctr": o.ctr,
                "potential_clicks": o.potential_clicks,
                "difficulty": o.difficulty,
                "suggested_action": o.suggested_action
            }
            for o in result.opportunities[:limit]
        ]

        return {
            "success": True,
            "data": {
                "property": property_url,
                "top_opportunities": top_opportunities,
                "total_potential_clicks": sum(o.potential_clicks for o in result.opportunities)
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/by-difficulty", response_model=dict)
async def get_opportunities_by_difficulty(
    property_url: str = Query(..., description="GSC 属性 URL"),
    difficulty: str = Query(..., regex="^(easy|medium|hard)$", description="难度级别"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    current_user: dict = Depends(get_current_user)
):
    """
    按难度级别获取机会

    分为 easy/medium/hard 三个级别。
    """
    try:
        detector = QuickWinDetector()

        result = detector.analyze(
            property_url=property_url,
            days=90,
            limit=200,  # 获取更多用于过滤
            min_impressions=50
        )

        # 按难度过滤
        filtered = [
            o for o in result.opportunities
            if o.difficulty == difficulty
        ][:limit]

        return {
            "success": True,
            "data": {
                "property": property_url,
                "difficulty": difficulty,
                "count": len(filtered),
                "opportunities": [
                    {
                        "keyword": o.keyword,
                        "position": round(o.current_position, 1),
                        "impressions": o.impressions,
                        "potential_clicks": o.potential_clicks,
                        "suggested_action": o.suggested_action
                    }
                    for o in filtered
                ]
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")
