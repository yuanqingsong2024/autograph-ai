"""
AI 搜索结果模拟 API 路由

提供内容在 AI 搜索引擎中的展示效果模拟功能。
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from backend.middleware.auth_middleware import get_current_user
from backend.services.ai_search_simulator_service import AISearchSimulator, AI_SEARCH_PLATFORMS

router = APIRouter(prefix="/api/v1/ai-search", tags=["AI 搜索模拟"])


# =============================================================================
# 请求/响应模型
# =============================================================================


class AIResponseRequest(BaseModel):
    """AI 响应模拟请求"""
    content: str
    title: Optional[str] = ""
    query: Optional[str] = ""
    platform: Optional[str] = None  # 指定平台，不指定则模拟所有


class SERPRequest(BaseModel):
    """SERP 模拟请求"""
    content: str
    title: Optional[str] = ""
    url: Optional[str] = ""
    keyword: Optional[str] = ""


class BaseResponse(BaseModel):
    """基础响应"""
    success: bool
    message: str = ""
    data: Optional[dict] = None


# =============================================================================
# API 端点
# =============================================================================


@router.get("/platforms", response_model=BaseResponse)
async def get_platforms():
    """获取支持的 AI 搜索平台列表"""
    simulator = AISearchSimulator()
    platforms = simulator.get_supported_platforms()
    
    return BaseResponse(
        success=True,
        message="获取成功",
        data={"platforms": platforms}
    )


@router.post("/simulate", response_model=BaseResponse)
async def simulate_ai_search(
    request: AIResponseRequest,
    current_user = Depends(get_current_user)
):
    """
    模拟内容在 AI 搜索响应中的展示
    
    - 分析内容与查询的相关性
    - 模拟内容是否会被 AI 引用
    - 生成 AI 响应摘要
    """
    simulator = AISearchSimulator()
    
    if request.platform:
        # 单平台模拟
        result = simulator.simulate_ai_search(
            content=request.content,
            title=request.title,
            query=request.query,
            platform=request.platform,
        )
        
        return BaseResponse(
            success=True,
            message=f"{result.platform_name} 模拟完成",
            data={
                "platform": result.platform,
                "platform_name": result.platform_name,
                "content_in_response": result.content_in_response,
                "relevance_score": result.relevance_score,
                "mentioned_entities": result.mentioned_entities,
                "quoted_texts": result.quoted_texts,
                "response_excerpt": result.response_excerpt,
                "citation_probability": result.citation_probability,
            }
        )
    else:
        # 全平台模拟
        results = simulator.simulate_all_platforms(
            content=request.content,
            title=request.title,
            query=request.query,
        )
        
        return BaseResponse(
            success=True,
            message="全平台模拟完成",
            data=results
        )


@router.post("/serp", response_model=BaseResponse)
async def simulate_serp(
    request: SERPRequest,
    current_user = Depends(get_current_user)
):
    """
    模拟 SERP（搜索引擎结果页）展示效果
    
    - 模拟内容在各平台的排名位置
    - 计算点击概率和展示概率
    - 生成标题标签和摘要
    """
    simulator = AISearchSimulator()
    
    serp_results = simulator.simulate_serp(
        content=request.content,
        title=request.title,
        url=request.url,
        keyword=request.keyword,
    )
    
    return BaseResponse(
        success=True,
        message="SERP 模拟完成",
        data={
            "results": [
                {
                    "platform": r.platform,
                    "platform_name": r.platform_name,
                    "position": r.position,
                    "click_probability": r.click_probability,
                    "impression_probability": r.impression_probability,
                    "content_preview": r.content_preview,
                    "snippet": r.snippet,
                    "meta_description": r.meta_description,
                    "title_tag": r.title_tag,
                    "url_display": r.url_display,
                    "rich_snippet": r.rich_snippet,
                }
                for r in serp_results
            ],
            "summary": {
                "total_results": len(serp_results),
                "avg_position": sum(r.position for r in serp_results) / len(serp_results) if serp_results else 0,
                "avg_click_probability": sum(r.click_probability for r in serp_results) / len(serp_results) if serp_results else 0,
                "best_position": min((r.position for r in serp_results), default=0),
                "best_platform": next((r.platform_name for r in serp_results if r.position == min(r.position for r in serp_results)), None) if serp_results else None,
            }
        }
    )


@router.post("/compare", response_model=BaseResponse)
async def compare_platforms(
    content: str,
    title: str = "",
    query: str = "",
    platforms: Optional[List[str]] = None,
    current_user = Depends(get_current_user)
):
    """
    对比多个平台的模拟效果
    
    - 对比不同 AI 搜索平台的内容展示效果
    - 生成对比分析报告
    """
    simulator = AISearchSimulator()
    
    # 默认对比所有平台
    target_platforms = platforms or list(AI_SEARCH_PLATFORMS.keys())
    
    comparison = {
        "platforms": {},
        "ranking": [],
    }
    
    for platform_id in target_platforms:
        if platform_id not in AI_SEARCH_PLATFORMS:
            continue
            
        # AI 响应模拟
        ai_result = simulator.simulate_ai_search(
            content=content,
            title=title,
            query=query,
            platform=platform_id,
        )
        
        comparison["platforms"][platform_id] = {
            "platform_name": ai_result.platform_name,
            "relevance_score": ai_result.relevance_score,
            "content_in_response": ai_result.content_in_response,
            "citation_probability": ai_result.citation_probability,
            "mentioned_entities": ai_result.mentioned_entities,
        }
    
    # 按相关性排序
    comparison["ranking"] = sorted(
        [
            {
                "platform": pid,
                "platform_name": data["platform_name"],
                "relevance_score": data["relevance_score"],
                "citation_probability": data["citation_probability"],
            }
            for pid, data in comparison["platforms"].items()
        ],
        key=lambda x: x["relevance_score"],
        reverse=True
    )
    
    return BaseResponse(
        success=True,
        message="对比分析完成",
        data=comparison
    )
