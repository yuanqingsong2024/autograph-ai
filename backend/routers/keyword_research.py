"""
关键词研究 API 路由

提供关键词挖掘、竞争度分析、分组等功能。
"""
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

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

# F10 规则分类器（与本模块 fanout 使用同一套 7 簇分类法）
from backend.services.question_clusters import classify_question

# AI 生成薄壳（SDK → sdk_bridge → AIModelManager），与 routers/ai_generation.py 同一调用链
from backend.services.content_generator import get_content_generator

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


# F10 意图簇定义（与 services/question_clusters.py 的分类法同构）
FANOUT_CLUSTER_LABELS: Dict[str, str] = {
    "howto": "怎么做/步骤",
    "definition": "是什么/定义",
    "comparison": "对比/选型",
    "reason": "原因/为什么",
    "cost": "成本/价格",
    "level": "入门/进阶",
    "other": "其他",
}

# 模型输出的行首格式：`<簇ID>|<问题>` 或 `<簇ID>：<问题>`
_FANOUT_LINE_RE = re.compile(
    r"^\s*(?:\d+[.、)]\s*)?"
    r"(?P<cluster>[a-z]+)\s*[|｜:：]\s*"
    r"(?P<text>.+?)\s*$",
    re.IGNORECASE,
)

# 问题形状校验：长度区间 + 问号/疑问词
_FANOUT_QUESTION_WORDS = (
    "吗", "呢", "怎么", "如何", "什么", "哪些", "哪个", "为什么", "为何",
    "多少", "几", "是否", "能否", "会不会", "哪种", "何时", "哪里", "谁",
)


def _looks_like_question(text: str) -> bool:
    """判断文本是否为问句（保留原 F10 校验语义并扩充疑问词覆盖）。"""
    if not (4 <= len(text) <= 60):
        return False
    if "？" in text or "?" in text:
        return True
    return any(word in text for word in _FANOUT_QUESTION_WORDS)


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
    # 验证簇
    invalid_clusters = [c for c in request.clusters if c not in FANOUT_CLUSTER_LABELS]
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

    # 无模型可用时提前失败：与 routers/ai_generation.py 的 503 契约保持一致。
    # 抛在 try 之外，交由 require_quota 依赖统一退还配额。
    generator = get_content_generator()
    if not generator.has_available_model():
        raise HTTPException(
            status_code=503,
            detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
        )

    try:
        prompt = _build_fanout_prompt(request)

        # 调用真实模型（复用 backend/services/content_generator.py 薄壳）
        raw = await generator.generate_text(
            prompt=prompt,
            max_tokens=1200,
            temperature=0.7,
            user_id=current_user.get("id"),
        )
        generated_text = str((raw or {}).get("content", ""))

        items = _parse_fanout_items(
            generated_text,
            request.clusters,
            request.existing_questions,
            request.max_per_cluster,
        )

        return {
            "success": True,
            "data": {
                "items": [i.model_dump() for i in items],
                "disclaimer": "由模型推测生成，未经搜索数据验证"
            }
        }

    except HTTPException:
        # 配额退还由 require_quota 依赖在 yield 退出时统一处理（避免与端点内
        # 手动 refund 叠加造成双重退款）。
        raise
    except Exception as e:
        logger.error(f"F10 fanout 模型调用失败: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"MODEL_OUTPUT_INVALID: {str(e)}"
        )


def _build_fanout_prompt(request: FanoutRequest) -> str:
    """构建提示词：要求模型按 `<簇ID>|<问题>` 逐行输出，便于解析真实簇归属。"""
    cluster_list = ", ".join(
        f"{c}（{FANOUT_CLUSTER_LABELS.get(c, c)}）" for c in request.clusters
    )
    existing = "、".join(request.existing_questions) if request.existing_questions else "（无）"

    return f"""你是一个 SEO 问题生成助手。基于种子关键词「{request.seed_keyword}」，为下列每个意图簇各生成最多 {request.max_per_cluster} 个用户可能会搜索的问题。

意图簇：{cluster_list}

要求：
1. 每行一个问题，格式必须是：<簇ID>|<问题文本>（簇ID 只能取自上面列表）
2. 问题必须以问句形式（包含？或疑问词）
3. 问题长度 4-60 字
4. 不要重复已有问题：{existing}
5. 只输出问题行，不要编号，不要解释

输出示例：
howto|如何从零开始做SEO优化？
cost|SEO优化一般需要多少钱？
"""


def _parse_fanout_items(
    generated_text: str,
    requested_clusters: List[str],
    existing_questions: List[str],
    max_per_cluster: int,
) -> List[FanoutItem]:
    """
    解析模型输出为推测项。

    簇归属优先级：
      1. 模型显式标注的 `<簇ID>|<问题>`（模型知道自己写的是哪一簇）
      2. 行内无法解析出簇 ID 时，回退到 F10 规则分类器 classify_question
         （与 question_clusters.py 同一套 7 簇分类法）

    仅保留请求中指定的簇；每簇最多 max_per_cluster 条。
    """
    requested = set(requested_clusters)
    existing_set = {q.strip() for q in existing_questions if q and q.strip()}
    seen: Set[str] = set()
    per_cluster: Dict[str, int] = {}
    items: List[FanoutItem] = []

    for raw_line in (generated_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        cluster: Optional[str] = None
        text = line

        match = _FANOUT_LINE_RE.match(line)
        if match:
            candidate = match.group("cluster").lower()
            if candidate in requested:
                cluster = candidate
                text = match.group("text").strip()

        if cluster is None:
            # 模型未按格式标注簇 ID：回退到规则分类器判定意图簇
            cluster = classify_question(text)
            if cluster not in requested:
                continue

        if not _looks_like_question(text):
            continue
        if text in existing_set or text in seen:
            continue
        if per_cluster.get(cluster, 0) >= max_per_cluster:
            continue

        seen.add(text)
        per_cluster[cluster] = per_cluster.get(cluster, 0) + 1
        items.append(FanoutItem(
            cluster=cluster,
            text=text,
            source="ai_inferred",
            verified=False,
        ))

    return items
