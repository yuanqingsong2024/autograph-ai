"""
内容优化 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional

from services.content_optimizer import get_content_optimizer

router = APIRouter(prefix="/api/v1/content-optimization", tags=["content-optimization"])


# Pydantic 模型
class AnalyzeContentRequest(BaseModel):
    content: str
    title: Optional[str] = ""
    keywords: Optional[List[str]] = None


class OptimizeContentRequest(BaseModel):
    content: str
    optimization_type: str = "comprehensive"  # seo, readability, comprehensive


# 依赖注入
def get_current_user_id() -> int:
    return 1


@router.post("/analyze")
async def analyze_content(
    request: AnalyzeContentRequest,
    user_id: int = Depends(get_current_user_id)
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
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/optimize")
async def optimize_content(
    request: OptimizeContentRequest,
    user_id: int = Depends(get_current_user_id)
):
    """
    优化内容
    
    - **content**: 原始内容
    - **optimization_type**: 优化类型（seo, readability, comprehensive）
    """
    try:
        optimizer = get_content_optimizer()
        
        result = await optimizer.optimize_content(
            content=request.content,
            optimization_type=request.optimization_type,
            user_id=user_id,
            save_history=True
        )
        
        return {
            "success": result['success'],
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.get("/history")
async def get_optimization_history(
    limit: int = 20,
    offset: int = 0,
    user_id: int = Depends(get_current_user_id)
):
    """
    获取优化历史记录列表
    
    - **limit**: 返回数量限制
    - **offset**: 偏移量
    """
    try:
        optimizer = get_content_optimizer()
        
        histories = await optimizer.get_history(
            user_id=user_id,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "data": {
                "histories": histories,
                "total": len(histories)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史失败: {str(e)}")


@router.get("/history/{history_id}")
async def get_history_detail(
    history_id: int,
    user_id: int = Depends(get_current_user_id)
):
    """
    获取优化历史详情
    
    - **history_id**: 历史记录ID
    """
    try:
        optimizer = get_content_optimizer()
        
        detail = await optimizer.get_history_detail(
            user_id=user_id,
            history_id=history_id
        )
        
        if not detail:
            raise HTTPException(status_code=404, detail="历史记录不存在")
        
        return {
            "success": True,
            "data": detail
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "content-optimization"
    }
