"""
SEO/GEO 分析结果导入 API
用于将 SEO/GEO 分析结果导入到内容工作台
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse


router = APIRouter(prefix="/api/v1/workspace/import", tags=["工作台导入"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class SEOImportData(BaseModel):
    """SEO 导入数据"""
    keywords: List[str] = []
    seo_score: Optional[int] = None
    suggestions: List[str] = []
    optimized_content: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[List[str]] = None
    title_tag: Optional[str] = None
    headings: Optional[dict] = None


class GEOImportData(BaseModel):
    """GEO 导入数据"""
    entities: List[dict] = []
    score: Optional[int] = None
    citation_suggestions: List[str] = []
    eeat_score: Optional[dict] = None
    structure_score: Optional[dict] = None
    platform_recommendations: Optional[dict] = None


class ImportSource(BaseModel):
    """导入来源信息"""
    type: str  # "seo" | "geo"
    source_id: Optional[int] = None  # 原始分析记录 ID
    analysis_date: Optional[str] = None
    data: Any


class MergeRequest(BaseModel):
    """合并请求"""
    seo_data: Optional[SEOImportData] = None
    geo_data: Optional[GEOImportData] = None
    original_content: Optional[str] = None


class MergeResponse(BaseModel):
    """合并后的内容数据"""
    merged_content: str
    title: str
    keywords: List[str]
    suggestions: List[str]
    metadata: dict


# =============================================================================
# 导入端点
# =============================================================================

@router.post("/seo/latest", response_model=BaseResponse)
async def get_latest_seo_analysis(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户最新的 SEO 分析结果
    
    Returns:
        最新的 SEO 分析数据，包含关键词、评分、优化建议等
    """
    try:
        # TODO: 从数据库获取用户最新的 SEO 分析结果
        # 临时返回示例数据
        return BaseResponse(
            message="获取成功",
            data={
                "keywords": ["SEO优化", "内容营销", "搜索引擎"],
                "seo_score": 78,
                "suggestions": [
                    "建议增加关键词密度",
                    "添加更多内部链接",
                    "优化标题标签"
                ],
                "optimized_content": None,
                "meta_description": "这是一段 SEO 优化的描述",
                "meta_keywords": ["SEO", "优化", "营销"],
                "title_tag": "SEO 优化指南",
                "analysis_date": datetime.now().isoformat()
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/seo/{analysis_id}", response_model=BaseResponse)
async def get_seo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    根据 ID 获取指定的 SEO 分析结果
    
    Args:
        analysis_id: SEO 分析记录 ID
    """
    try:
        # TODO: 从数据库获取指定 ID 的 SEO 分析结果
        return BaseResponse(
            message="获取成功",
            data={
                "analysis_id": analysis_id,
                "keywords": ["SEO优化", "内容营销"],
                "seo_score": 75,
                "suggestions": ["建议增加关键词密度"],
                "analysis_date": datetime.now().isoformat()
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/geo/latest", response_model=BaseResponse)
async def get_latest_geo_analysis(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户最新的 GEO 分析结果
    
    Returns:
        最新的 GEO 分析数据，包含实体、引用评分、E-E-A-T 等
    """
    try:
        # TODO: 从数据库获取用户最新的 GEO 分析结果
        return BaseResponse(
            message="获取成功",
            data={
                "entities": [
                    {"name": "ChatGPT", "type": "AI产品", "mentions": 5},
                    {"name": "OpenAI", "type": "公司", "mentions": 3}
                ],
                "score": 82,
                "citation_suggestions": [
                    "添加更多权威来源引用",
                    "增加实体提及次数"
                ],
                "eeat_score": {
                    "experience": 80,
                    "expertise": 85,
                    "authoritativeness": 78,
                    "trustworthiness": 82
                },
                "structure_score": {
                    "headings": 90,
                    "lists": 85,
                    "paragraphs": 88
                },
                "platform_recommendations": {
                    "doubao": {"score": 85, "suggestions": ["增加emoji"]},
                    "chatgpt": {"score": 82, "suggestions": ["添加引用"]}
                },
                "analysis_date": datetime.now().isoformat()
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/geo/{analysis_id}", response_model=BaseResponse)
async def get_geo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    根据 ID 获取指定的 GEO 分析结果
    
    Args:
        analysis_id: GEO 分析记录 ID
    """
    try:
        # TODO: 从数据库获取指定 ID 的 GEO 分析结果
        return BaseResponse(
            message="获取成功",
            data={
                "analysis_id": analysis_id,
                "entities": [{"name": "AI", "type": "技术", "mentions": 3}],
                "score": 80,
                "analysis_date": datetime.now().isoformat()
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/merge", response_model=BaseResponse)
async def merge_seo_geo_content(
    request: MergeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    合并 SEO 和 GEO 分析结果生成优化内容
    
    将 SEO 关键词和 GEO 实体信息合并，生成适合多平台发布的内容
    
    Args:
        request: 包含 SEO 和 GEO 数据以及原始内容的请求
    """
    try:
        merged_keywords = []
        suggestions = []
        title = ""
        metadata = {}

        # 合并 SEO 数据
        if request.seo_data:
            merged_keywords.extend(request.seo_data.keywords)
            suggestions.extend(request.seo_data.suggestions)
            if request.seo_data.title_tag:
                title = request.seo_data.title_tag
            metadata["seo"] = {
                "score": request.seo_data.seo_score,
                "meta_description": request.seo_data.meta_description
            }

        # 合并 GEO 数据
        if request.geo_data:
            # 从实体中提取关键词
            entity_keywords = [e.get("name", "") for e in request.geo_data.entities]
            merged_keywords.extend(entity_keywords)
            suggestions.extend(request.geo_data.citation_suggestions)
            if request.geo_data.score and not title:
                title = "基于 GEO 分析的内容"
            metadata["geo"] = {
                "score": request.geo_data.score,
                "entities_count": len(request.geo_data.entities)
            }

        # 去重关键词
        merged_keywords = list(set(merged_keywords))

        # 生成合并内容
        merged_content = request.original_content or ""
        
        if request.seo_data and request.seo_data.optimized_content:
            merged_content = request.seo_data.optimized_content

        return BaseResponse(
            message="合并成功",
            data=MergeResponse(
                merged_content=merged_content,
                title=title or "未命名内容",
                keywords=merged_keywords,
                suggestions=suggestions,
                metadata=metadata
            ).model_dump()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合并失败: {str(e)}")


@router.get("/history", response_model=BaseResponse)
async def get_import_history(
    limit: int = 10,
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户的导入历史记录
    
    Returns:
        最近的导入历史列表
    """
    try:
        # TODO: 从数据库获取用户的导入历史
        return BaseResponse(
            message="获取成功",
            data={
                "history": [
                    {
                        "id": 1,
                        "type": "seo",
                        "title": "SEO 优化分析",
                        "date": datetime.now().isoformat(),
                        "keywords_count": 5
                    },
                    {
                        "id": 2,
                        "type": "geo",
                        "title": "GEO 实体分析",
                        "date": datetime.now().isoformat(),
                        "entities_count": 8
                    }
                ]
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")
