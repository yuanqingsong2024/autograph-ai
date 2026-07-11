"""
内容优化 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from services.content_optimizer import get_content_optimizer
from services.seo_quota import get_quota_manager
from services.usage_tracker import get_usage_tracker

router = APIRouter(prefix="/api/v1/content-optimization", tags=["content-optimization"])


# Pydantic 模型
class AnalyzeContentRequest(BaseModel):
    content: str
    title: Optional[str] = ""
    keywords: Optional[List[str]] = None


class OptimizeContentRequest(BaseModel):
    content: str
    optimization_type: str = "comprehensive"  # seo, readability, comprehensive


@router.post("/analyze", response_model=BaseResponse)
async def analyze_content(
    request: AnalyzeContentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    分析内容质量

    - **content**: 内容文本
    - **title**: 标题（可选）
    - **keywords**: 关键词列表（可选）
    """
    try:
        optimizer = get_content_optimizer()

        result = await optimizer.analyze_content(
            content=request.content,
            title=request.title or "",
            keywords=request.keywords or []
        )

        return BaseResponse(
            message="内容分析成功",
            data=result,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/optimize", response_model=BaseResponse)
async def optimize_content(
    request: OptimizeContentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    优化内容

    - **content**: 原始内容
    - **optimization_type**: 优化类型（seo, readability, comprehensive）
    """
    try:
        quota_manager = get_quota_manager()
        allowed, quota_status = quota_manager.check_and_consume_optimize(current_user["id"])
        if not allowed:
            raise HTTPException(status_code=403, detail="SEO 优化配额不足，请升级套餐或等待重置")

        optimizer = get_content_optimizer()
        result = await optimizer.optimize_content(
            content=request.content,
            optimization_type=request.optimization_type,
            user_id=current_user["id"],
            save_history=True
        )

        if result.get("success"):
            try:
                await get_usage_tracker().record_usage(
                    user_id=current_user["id"],
                    provider="seo_optimizer",
                    model=result.get("model_used", "unknown"),
                    request_type="seo_optimize",
                    prompt_tokens=result.get("tokens_used", 0) // 2,
                    completion_tokens=result.get("tokens_used", 0) // 2,
                    cost=result.get("cost", 0.0),
                )
            except Exception:
                # SEO 配额成功后，UsageTracker 统计失败不影响主流程
                pass

        return BaseResponse(
            message="内容优化成功" if result.get("success") else "内容优化失败",
            data={
                **result,
                "quota": quota_status,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.get("/history", response_model=BaseResponse)
async def get_optimization_history(
    limit: int = 20,
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """
    获取优化历史记录列表

    - **limit**: 返回数量限制
    - **offset**: 偏移量
    """
    try:
        optimizer = get_content_optimizer()

        histories = await optimizer.get_history(
            user_id=current_user["id"],
            limit=limit,
            offset=offset
        )

        return BaseResponse(
            message="获取优化历史成功",
            data={
                "histories": histories,
                "total": len(histories)
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史失败: {str(e)}")


@router.get("/history/{history_id}", response_model=BaseResponse)
async def get_history_detail(
    history_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    获取优化历史详情

    - **history_id**: 历史记录ID
    """
    try:
        optimizer = get_content_optimizer()

        detail = await optimizer.get_history_detail(
            user_id=current_user["id"],
            history_id=history_id
        )

        if not detail:
            raise HTTPException(status_code=404, detail="历史记录不存在")

        return BaseResponse(
            message="获取优化历史详情成功",
            data=detail,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.delete("/history/{history_id}", response_model=BaseResponse)
async def delete_history(
    history_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除当前用户自己的优化历史记录"""
    try:
        optimizer = get_content_optimizer()
        deleted = await optimizer.delete_history(
            user_id=current_user["id"],
            history_id=history_id,
        )

        if not deleted:
            raise HTTPException(status_code=404, detail="历史记录不存在")

        return BaseResponse(
            message="删除优化历史成功",
            data={"deleted": True, "history_id": history_id},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除历史失败: {str(e)}")


@router.get("/quota", response_model=BaseResponse)
async def get_quota(
    current_user: dict = Depends(get_current_user)
):
    """获取当前用户 SEO 优化按次配额，以及 AI token/cost 配额快照"""
    try:
        quota_status = get_quota_manager().get_quota_status(current_user["id"])
        usage_quota = await get_usage_tracker().check_quota(current_user["id"])
        return BaseResponse(
            message="获取 SEO 配额成功",
            data={
                "seo_quota": quota_status,
                "usage_quota": usage_quota,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配额失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "content-optimization"
    }
