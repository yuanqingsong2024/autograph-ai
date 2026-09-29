"""
关键词研究 API 路由

提供关键词挖掘、竞争度分析、分组等功能。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from core.database import get_db

try:
    from backend.services.keyword_research_service import KeywordResearchService
except ImportError:
    from services.keyword_research_service import KeywordResearchService

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

router = APIRouter(prefix="/api/v1/keywords", tags=["关键词研究"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class KeywordExpandRequest(BaseModel):
    """关键词扩展请求"""
    seed_keyword: str = Field(..., description="种子关键词", min_length=1, max_length=100)
    max_results: int = Field(default=50, ge=1, le=200, description="最大结果数")
    language: str = Field(default="zh", pattern="^(zh|en)$", description="语言")


class KeywordDifficultyRequest(BaseModel):
    """关键词难度分析请求"""
    keyword: str = Field(..., description="要分析的关键词")
    target_url: Optional[str] = Field(default=None, description="竞争对手 URL")


class KeywordGroupRequest(BaseModel):
    """关键词分组请求"""
    keywords: List[str] = Field(..., description="关键词列表", max_length=500)
    strategy: str = Field(default="semantic", pattern="^(semantic|intent|topic)$", description="分组策略")


class KeywordReportRequest(BaseModel):
    """关键词报告生成请求"""
    seed_keyword: str = Field(..., description="种子关键词")
    max_keywords: int = Field(default=100, ge=10, le=500, description="最大关键词数")


class KeywordCompareRequest(BaseModel):
    """关键词对比请求"""
    keywords: List[str] = Field(..., description="要比较的关键词列表", max_length=10)


# =============================================================================
# API 端点
# =============================================================================

@router.post("/expand", response_model=dict)
async def expand_keywords(
    request: KeywordExpandRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.KEYWORD_EXPAND)),
):
    """
    关键词扩展

    输入种子关键词，自动扩展相关关键词、长尾词、问答词等。

    - **seed_keyword**: 种子关键词
    - **max_results**: 最大返回数量（默认 50）
    - **language**: 语言（zh/en）
    """
    try:
        service = KeywordResearchService()
        result = await service.expand_keywords(
            seed_keyword=request.seed_keyword,
            max_results=request.max_results,
            language=request.language,
            user_id=current_user.get("id")
        )
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        await quota.refund()
        raise


@router.post("/difficulty", response_model=dict)
async def analyze_keyword_difficulty(
    request: KeywordDifficultyRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    关键词竞争度分析

    分析关键词的搜索竞争难度，包括：
    - 搜索结果数量
    - 顶级域名权威度
    - 页面 SEO 得分
    - 广告数量

    - **keyword**: 要分析的关键词
    - **target_url**: 可选的竞争对手 URL
    """
    service = KeywordResearchService()
    result = await service.analyze_keyword_difficulty(
        keyword=request.keyword,
        target_url=request.target_url
    )

    return {
        "success": True,
        "data": result
    }


@router.post("/group", response_model=dict)
async def group_keywords(
    request: KeywordGroupRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    关键词分组

    按主题或搜索意图对关键词进行分组。

    - **keywords**: 关键词列表
    - **strategy**: 分组策略
        - semantic: 语义相似度
        - intent: 搜索意图
        - topic: 主题分类
    """
    service = KeywordResearchService()
    result = await service.group_keywords(
        keywords=request.keywords,
        strategy=request.strategy
    )

    return {
        "success": True,
        "data": result
    }


@router.post("/report", response_model=dict)
async def generate_keyword_report(
    request: KeywordReportRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成关键词研究报告

    生成完整的关键词研究报告，包括：
    - 关键词扩展
    - 竞争度分析
    - 意图分布
    - 分组结果

    - **seed_keyword**: 种子关键词
    - **max_keywords**: 最大关键词数量
    """
    service = KeywordResearchService()
    result = await service.generate_keyword_report(
        seed_keyword=request.seed_keyword,
        max_keywords=request.max_keywords,
        user_id=current_user.get("id")
    )

    return {
        "success": True,
        "data": result
    }


@router.get("/suggest", response_model=dict)
async def suggest_keywords(
    q: str = Query(..., description="搜索前缀", min_length=2),
    limit: int = Query(default=10, ge=1, le=20),
    current_user: dict = Depends(get_current_user)
):
    """
    关键词联想建议

    根据输入前缀返回关键词联想建议，用于搜索框自动补全。

    - **q**: 搜索前缀
    - **limit**: 返回数量
    """
    # 使用种子关键词扩展功能
    service = KeywordResearchService()
    result = await service.expand_keywords(
        seed_keyword=q,
        max_results=limit,
        language="zh"
    )

    # 过滤以输入开头的关键词
    suggestions = [
        kw for kw in result.get("keywords", [])
        if kw.lower().startswith(q.lower())
    ][:limit]

    return {
        "success": True,
        "data": {
            "suggestions": suggestions,
            "count": len(suggestions)
        }
    }


@router.post("/compare", response_model=dict)
async def compare_keywords(
    request: KeywordCompareRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    关键词对比分析

    对多个关键词进行对比分析，包括难度、搜索量估算、机会评估等。

    - **keywords**: 关键词列表（最多 10 个）
    """
    service = KeywordResearchService()
    keywords = request.keywords

    # 并行分析所有关键词
    import asyncio
    tasks = [
        service.analyze_keyword_difficulty(kw)
        for kw in keywords
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 整理结果
    comparison = {
        "keywords": [],
        "summary": {
            "easiest": None,
            "hardest": None,
            "average_difficulty": 0,
        }
    }

    valid_results = []
    for kw, result in zip(keywords, results):
        if isinstance(result, dict):
            comparison["keywords"].append(result)
            valid_results.append(result)

    if valid_results:
        # 找出最容易和最难的
        sorted_by_difficulty = sorted(valid_results, key=lambda x: x["difficulty_score"])
        comparison["summary"]["easiest"] = sorted_by_difficulty[0]["keyword"]
        comparison["summary"]["hardest"] = sorted_by_difficulty[-1]["keyword"]
        comparison["summary"]["average_difficulty"] = sum(
            r["difficulty_score"] for r in valid_results
        ) / len(valid_results)

    return {
        "success": True,
        "data": comparison
    }
