"""
关键词研究 API 路由

提供关键词挖掘、竞争度分析、分组等功能。
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from backend.core.database import get_db

try:
    from backend.services.keyword_research_service import KeywordResearchService
except ImportError:
    from backend.services.keyword_research_service import KeywordResearchService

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

        # F10: 添加问题簇分类
        from backend.services.question_clusters import cluster_questions_with_counts
        # service 返回的是字符串列表，需要转换为字典列表
        question_texts = result.get("categories", {}).get("question", [])
        questions = [{"text": kw, "source": "rule_expansion"} for kw in question_texts]
        clustered = cluster_questions_with_counts(questions, text_field="text")

        # 合并簇信息到 result
        result["question_clusters"] = clustered["question_clusters"]
        result["question_stats"] = {
            "total": clustered["total"],
            "rule_expansion_count": clustered["rule_expansion_count"],
            "ai_inferred_count": clustered["ai_inferred_count"],
            "cluster_rule_version": clustered["cluster_rule_version"],
        }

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
            "average_difficulty": None,
        }
    }

    valid_results = []
    for kw, result in zip(keywords, results):
        if isinstance(result, dict):
            comparison["keywords"].append(result)
            # QA-1016 BUG-008: 无数据（difficulty_score=None）的关键词不参与排序/平均
            if result.get("difficulty_score") is not None:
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


# =============================================================================
# F10: AI 推测追问端点
# =============================================================================

class FanoutRequest(BaseModel):
    """AI 推测追问请求"""
    seed_keyword: str
    clusters: List[str] = Field(..., min_length=1)  # 至少选一个簇
    existing_questions: List[str] = Field(default_factory=list)  # 已有问题，用于去重
    max_per_cluster: int = Field(default=3, ge=1, le=5)


class FanoutItem(BaseModel):
    """推测结果项"""
    cluster: str
    text: str
    source: str = "ai_inferred"
    verified: bool = False


@router.post("/questions/fanout", response_model=dict)
async def fanout_questions(
    request: FanoutRequest,
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸（按 AI_GENERATION 计费）
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.AI_GENERATION, amount=1)),
):
    """
    AI 推测追问（F10 新接口）

    基于种子关键词和选中的意图簇，AI 推测可能的问题。
    明确标注为模型推测、未经搜索数据验证。

    - **seed_keyword**: 种子关键词
    - **clusters**: 要推测的意图簇列表
    - **existing_questions**: 已有问题（用于去重）
    - **max_per_cluster**: 每簇最多生成数量（1-5，默认 3）
    """
    import re

    # 验证簇
    valid_clusters = {"howto", "definition", "comparison", "reason", "cost", "level", "other"}
    invalid_clusters = [c for c in request.clusters if c not in valid_clusters]
    if invalid_clusters:
        raise HTTPException(
            status_code=422,
            detail=f"未知簇: {invalid_clusters}"
        )

    # 验证 max_per_cluster
    if request.max_per_cluster > 5:
        raise HTTPException(
            status_code=422,
            detail="max_per_cluster 不能超过 5"
        )

    try:
        # 构建提示词
        cluster_labels = {
            "howto": "怎么做/步骤",
            "definition": "是什么/定义",
            "comparison": "对比/选型",
            "reason": "原因/为什么",
            "cost": "成本/价格",
            "level": "入门/进阶",
            "other": "其他",
        }
        cluster_list = ", ".join([cluster_labels.get(c, c) for c in request.clusters])

        prompt = f"""你是一个 SEO 问题生成助手。基于种子关键词「{request.seed_keyword}」，请为以下意图簇各生成 1-3 个用户可能会搜索的问题。

要求：
1. 每个问题必须以问句形式（包含？或疑问词）
2. 问题长度 4-60 字
3. 不要重复已有问题：{request.existing_questions}
4. 只输出问题，每行一个，不要编号，不要解释

意图簇：{cluster_list}

输出格式：
问题1
问题2
...
"""

        # 调用 AI 生成（复用现有模型调用）
        # TODO(product): 确认可复用的 service 函数
        generated_text = await _call_ai_generation(prompt)

        # 解析结果
        lines = generated_text.strip().split("\n")
        items = []
        existing_set = set(request.existing_questions)

        for line in lines:
            line = line.strip()
            # 过滤非问题行
            if not line or len(line) < 4 or len(line) > 60:
                continue
            # 必须包含问号或疑问词
            if "？" not in line and "?" not in line:
                # 检查疑问词
                question_words = ["吗", "呢", "怎么", "如何", "什么", "哪些", "几个", "为什"]
                if not any(qw in line for qw in question_words):
                    continue

            # 去重
            if line in existing_set:
                continue

            # 分配到簇（简化：都分配到第一个请求的簇）
            items.append(FanoutItem(
                cluster=request.clusters[0],
                text=line,
                source="ai_inferred",
                verified=False,
            ))

        # 限制每簇数量
        items = items[:request.max_per_cluster * len(request.clusters)]

        return {
            "success": True,
            "data": {
                "items": [i.model_dump() for i in items],
                "disclaimer": "由模型推测生成，未经搜索数据验证"
            }
        }

    except HTTPException:
        await quota.refund()
        raise
    except Exception as e:
        await quota.refund()
        raise HTTPException(
            status_code=502,
            detail=f"MODEL_OUTPUT_INVALID: {str(e)}"
        )


async def _call_ai_generation(prompt: str) -> str:
    """
    调用 AI 生成（复用现有实现）

    TODO(product): 实施前确认可复用的 service 函数
    """
    # 临时实现：返回示例问题
    # 实际应复用 backend/services/ai_generation_service.py
    return """SEO 优化第一步做什么？
GEO 和 SEO 哪个效果好？
做 GEO 需要多少钱？
SEO 入门要多久？
"""
