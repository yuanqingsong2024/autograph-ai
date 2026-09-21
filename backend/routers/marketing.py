"""
营销生成路由

标题公式矩阵 / Hook 矩阵 / 三拍叙事营销文章 三个生成端点。
生成前自动注入用户品牌档案上下文（无档案时跳过）。
"""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

from backend.models.schemas import BaseResponse
from backend.services import brand_profile_service, marketing_service
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/marketing", tags=["营销生成"])
logger = logging.getLogger(__name__)


class HeadlinesRequest(BaseModel):
    """标题矩阵生成请求"""
    topic: str
    audience: str = ""
    formula_ids: Optional[List[str]] = None
    n_per_formula: int = 1


class HooksRequest(BaseModel):
    """Hook 矩阵生成请求"""
    topic: str
    segment: str = ""
    motivation: str = ""
    format: str = ""
    n: int = 8


class MarketingArticleRequest(BaseModel):
    """三拍叙事文章生成请求"""
    topic: str
    title_hint: str = ""
    narrative: str = "human-action"
    psychology_tags: Optional[List[str]] = None


class QualityCheckRequest(BaseModel):
    """营销转化质检请求"""
    content: str
    title: str = ""
    use_llm: bool = False


def _customer_language(user_id: int) -> List[str]:
    """取当前 active 品牌档案的顾客原话（无档案返回空）。"""
    try:
        return brand_profile_service.get_active_customer_language(user_id)
    except Exception:  # noqa: BLE001 — 档案不可用降级为空列表
        return []


def _require_service() -> marketing_service.MarketingService:
    service = marketing_service.get_marketing_service()
    if not service.has_available_model():
        raise HTTPException(
            status_code=503,
            detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥",
        )
    return service


def _brand_context(user_id: int) -> str:
    """取用户品牌档案上下文；获取失败不阻断生成。"""
    try:
        return brand_profile_service.get_active_context(user_id)
    except Exception as exc:  # noqa: BLE001 — 上下文注入失败应降级为空串
        logger.warning(f"获取品牌上下文失败: {exc}")
        return ""


@router.post("/headlines", response_model=BaseResponse)
async def generate_headlines(
    request: HeadlinesRequest,
    current_user: dict = Depends(get_current_user),
):
    """按 12 个标题公式矩阵生成标题（每条附决策注解）。"""
    service = _require_service()
    result = await service.generate_headlines(
        topic=request.topic,
        audience=request.audience,
        formula_ids=request.formula_ids,
        n_per_formula=request.n_per_formula,
        brand_context=_brand_context(int(current_user["id"])),
        user_id=int(current_user["id"]),
    )
    return BaseResponse(message="标题生成成功", data=result)


@router.post("/hooks", response_model=BaseResponse)
async def generate_hooks(
    request: HooksRequest,
    current_user: dict = Depends(get_current_user),
):
    """按 8 种 Hook 招式生成 标题/首句/摘要金句 三组件矩阵。"""
    service = _require_service()
    result = await service.generate_hooks(
        topic=request.topic,
        segment=request.segment,
        motivation=request.motivation,
        format=request.format,
        n=request.n,
        user_id=int(current_user["id"]),
    )
    return BaseResponse(message="Hook 生成成功", data=result)


@router.post("/articles", response_model=BaseResponse)
async def generate_marketing_article(
    request: MarketingArticleRequest,
    current_user: dict = Depends(get_current_user),
):
    """按三拍叙事结构生成营销文章（附结构注解，生成后自动质检）。"""
    service = _require_service()
    user_id = int(current_user["id"])
    result = await service.generate_marketing_article(
        topic=request.topic,
        title_hint=request.title_hint,
        narrative=request.narrative,
        psychology_tags=request.psychology_tags,
        brand_context=_brand_context(user_id),
        user_id=user_id,
    )
    # 生成后自动质检（纯规则引擎，零 LLM 成本），形成"生成→质检"闭环
    if result.get("success"):
        result["conversion"] = service.quality_check(
            content=result.get("content", ""),
            title=result.get("title", ""),
            customer_language=_customer_language(user_id),
        )
    return BaseResponse(message="营销文章生成成功", data=result)


@router.post("/quality-check", response_model=BaseResponse)
async def quality_check(
    request: QualityCheckRequest,
    current_user: dict = Depends(get_current_user),
):
    """营销转化质检：确定性规则引擎 + 可选 "Now you can" LLM 判别。"""
    user_id = int(current_user["id"])
    if request.use_llm:
        service = _require_service()
        result = await service.quality_check_with_llm(
            content=request.content,
            title=request.title,
            customer_language=_customer_language(user_id),
        )
    else:
        service = marketing_service.get_marketing_service()
        result = service.quality_check(
            content=request.content,
            title=request.title,
            customer_language=_customer_language(user_id),
        )
    return BaseResponse(message="质检完成", data=result)
