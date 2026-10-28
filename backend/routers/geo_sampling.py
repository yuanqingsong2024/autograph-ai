"""
GEO AI 搜索采样 API 路由

使用 AI 模型执行搜索查询，检测品牌在 AI 回答中的提及情况。
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/geo-sampling", tags=["GEO 采样"])


class SearchRequest(BaseModel):
    query: str
    brand_name: str
    context: Optional[dict] = None


class BatchSearchRequest(BaseModel):
    queries: list[str]
    brand_name: str
    context: Optional[dict] = None


class SearchResult(BaseModel):
    query: str
    answer: str
    brand_mentioned: bool
    brand_rank: Optional[int]
    has_citation: bool
    sources: list[str]
    model: str


@router.post("/search")
async def search(
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    执行单次 AI 搜索查询
    
    - query: 搜索查询
    - brand_name: 品牌名称
    - context: 额外上下文（竞争品牌、产品列表等）
    """
    try:
        adapter = __import__(
            "backend.services.geo_search_adapter", fromlist=["get_geo_search_adapter"]
        ).get_geo_search_adapter()
        
        result = await adapter.search(
            query=request.query,
            brand_name=request.brand_name,
            context=request.context
        )
        
        return {
            "success": True,
            "data": SearchResult(
                query=result.query,
                answer=result.answer,
                brand_mentioned=result.brand_mentioned,
                brand_rank=result.brand_rank,
                has_citation=result.has_citation,
                sources=result.sources,
                model=result.model
            ).model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/search/batch")
async def batch_search(
    request: BatchSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量执行 AI 搜索查询
    
    - queries: 搜索查询列表
    - brand_name: 品牌名称
    - context: 额外上下文
    """
    try:
        adapter = __import__(
            "backend.services.geo_search_adapter", fromlist=["get_geo_search_adapter"]
        ).get_geo_search_adapter()
        
        results = await adapter.batch_search(
            queries=request.queries,
            brand_name=request.brand_name,
            context=request.context
        )
        
        return {
            "success": True,
            "data": {
                "results": [
                    SearchResult(
                        query=r.query,
                        answer=r.answer,
                        brand_mentioned=r.brand_mentioned,
                        brand_rank=r.brand_rank,
                        has_citation=r.has_citation,
                        sources=r.sources,
                        model=r.model
                    ).model_dump()
                    for r in results
                ],
                "total": len(results),
                "brand_mentioned_count": sum(1 for r in results if r.brand_mentioned)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量搜索失败: {str(e)}")


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "service": "geo-sampling"}
