"""
SEO/GEO 分析结果导入 API
用于将 SEO/GEO 分析结果导入到内容工作台
"""
from fastapi import APIRouter, HTTPException, Depends, Path, Query
from pydantic import BaseModel, Field, model_validator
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
    keywords: List[str] = Field(default_factory=list)
    seo_score: Optional[int] = Field(default=None, ge=0, le=100)
    suggestions: List[str] = Field(default_factory=list)
    optimized_content: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[List[str]] = None
    title_tag: Optional[str] = None
    headings: Optional[dict] = None


class GEOImportData(BaseModel):
    """GEO 导入数据"""
    entities: List[dict] = Field(default_factory=list)
    score: Optional[int] = Field(default=None, ge=0, le=100)
    citation_suggestions: List[str] = Field(default_factory=list)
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

    @model_validator(mode="after")
    def require_analysis_data(self):
        if self.seo_data is None and self.geo_data is None:
            raise ValueError("seo_data 或 geo_data 至少提供一个")
        return self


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
    raise HTTPException(status_code=501, detail="SEO 分析持久化契约尚未提供")


@router.post("/seo/{analysis_id}", response_model=BaseResponse)
async def get_seo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    raise HTTPException(status_code=501, detail="SEO 分析持久化契约尚未提供")


@router.post("/geo/latest", response_model=BaseResponse)
async def get_latest_geo_analysis(
    current_user: dict = Depends(get_current_user)
):
    raise HTTPException(status_code=501, detail="GEO 分析持久化契约尚未提供")


@router.post("/geo/{analysis_id}", response_model=BaseResponse)
async def get_geo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    raise HTTPException(status_code=501, detail="GEO 分析持久化契约尚未提供")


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
            entity_keywords = [e.get("name", "") for e in request.geo_data.entities if isinstance(e, dict)]
            merged_keywords.extend(entity_keywords)
            suggestions.extend(request.geo_data.citation_suggestions)
            if request.geo_data.score and not title:
                title = "基于 GEO 分析的内容"
            metadata["geo"] = {
                "score": request.geo_data.score,
                "entities_count": len(request.geo_data.entities)
            }

        # 去重关键词，保持输入顺序并忽略空白值
        merged_keywords = list(dict.fromkeys(k.strip() for k in merged_keywords if isinstance(k, str) and k.strip()))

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
    limit: int = Query(10, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    raise HTTPException(status_code=501, detail="导入历史持久化契约尚未提供")
