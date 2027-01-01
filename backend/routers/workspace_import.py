"""
SEO/GEO 分析结果导入 API
用于将 SEO/GEO 分析结果导入到内容工作台
"""
from fastapi import APIRouter, HTTPException, Depends, Path, Query
from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Any
from datetime import datetime
import json
import logging

try:
    from backend.core.database_config import db_manager
except ImportError:
    from backend.core.database_config import db_manager

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/workspace/import", tags=["工作台导入"])


def save_analysis_snapshot(
    user_id: int,
    analysis_type: str,
    payload: dict,
    source_content: str = None,
) -> int:
    """保存分析结果快照，供工作台导入面板读取。返回快照 ID。

    BE-R2b / B-S7：建表时 created_at 可空且无默认值，而本 INSERT 原先没写该列
    ⇒ 存量行时间戳全为 NULL，仪表盘无法按日期归集趋势。此处显式写入本地时间
    （与 optimization_history.created_at 同为 datetime.now()，口径一致）。
    """
    try:
        query = """
            INSERT INTO workspace_analysis_snapshots (user_id, analysis_type, payload, source_content, created_at)
            VALUES (?, ?, ?, ?, ?) RETURNING id
        """
        result = db_manager.execute_query(
            query,
            [user_id, analysis_type, json.dumps(payload, ensure_ascii=False), source_content, datetime.now()],
        )
        return result[0]["id"] if result and result[0].get("id") is not None else 0
    except Exception as e:
        logger.error(f"保存分析快照失败: {e}")
        return 0


def _snapshot_to_seo_contract(payload: dict) -> dict:
    """将 SDK 分析结果映射为前端 ImportSelector 期望的 SEO 契约。"""
    suggestions = payload.get("suggestions") or []
    if suggestions and isinstance(suggestions[0], dict):
        suggestions = [s.get("message") or s.get("action") or "" for s in suggestions]
    return {
        "snapshot_id": payload.get("snapshot_id"),
        "seo_score": payload.get("overall_score") if payload.get("overall_score") is not None else payload.get("score"),
        "keywords": payload.get("keywords") or [],
        "suggestions": [s for s in suggestions if s or ""],
        "title_tag": payload.get("title"),
        "optimized_content": payload.get("optimized_content"),
        "meta_description": payload.get("meta_description"),
        "created_at": payload.get("created_at"),
    }


def _snapshot_to_geo_contract(payload: dict) -> dict:
    """将 SDK 分析结果映射为前端 ImportSelector 期望的 GEO 契约。"""
    entity_score = payload.get("entity_score") or {}
    citation_score = payload.get("citation_score") or {}
    eeat = payload.get("eeat_score")
    entities = entity_score.get("entities") or []
    # SDK 实体字段是 text/type，统一为标准 name/type，便于 merge 提取关键词
    for entity in entities:
        if isinstance(entity, dict) and "name" not in entity and entity.get("text"):
            entity["name"] = entity["text"]
    return {
        "score": payload.get("score") or payload.get("total_score"),
        "entities": entities,
        "citation_suggestions": citation_score.get("issues") or citation_score.get("suggestions") or [],
        "eeat_score": eeat,
        "suggestions": payload.get("suggestions") or [],
        "created_at": payload.get("created_at"),
    }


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

@router.get("/seo/latest", response_model=BaseResponse)
async def get_latest_seo_analysis(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户最新的 SEO 分析结果

    Returns:
        最新的 SEO 分析数据，包含关键词、评分、优化建议等
    """
    try:
        query = """
            SELECT id, payload, created_at
            FROM workspace_analysis_snapshots
            WHERE user_id = ? AND analysis_type = 'seo'
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """
        result = db_manager.execute_query(query, [current_user["id"]])
        if not result:
            return BaseResponse(message="暂无 SEO 分析数据", data=None)

        payload = json.loads(result[0]["payload"])
        payload["snapshot_id"] = result[0]["id"]
        payload["created_at"] = result[0]["created_at"]
        return BaseResponse(message="获取成功", data=_snapshot_to_seo_contract(payload))
    except Exception as e:
        logger.error(f"获取最新 SEO 分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取最新 SEO 分析失败: {str(e)}")


@router.get("/seo/{analysis_id}", response_model=BaseResponse)
async def get_seo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取指定 SEO 分析结果"""
    try:
        query = """
            SELECT payload, created_at
            FROM workspace_analysis_snapshots
            WHERE id = ? AND user_id = ? AND analysis_type = 'seo'
        """
        result = db_manager.execute_query(query, [analysis_id, current_user["id"]])
        if not result:
            raise HTTPException(status_code=404, detail="SEO 分析记录不存在")

        payload = json.loads(result[0]["payload"])
        payload["snapshot_id"] = analysis_id
        payload["created_at"] = result[0]["created_at"]
        return BaseResponse(message="获取成功", data=_snapshot_to_seo_contract(payload))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 SEO 分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取 SEO 分析失败: {str(e)}")


@router.get("/geo/latest", response_model=BaseResponse)
async def get_latest_geo_analysis(
    current_user: dict = Depends(get_current_user)
):
    """获取用户最新的 GEO 分析结果"""
    try:
        query = """
            SELECT id, payload, created_at
            FROM workspace_analysis_snapshots
            WHERE user_id = ? AND analysis_type = 'geo'
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """
        result = db_manager.execute_query(query, [current_user["id"]])
        if not result:
            return BaseResponse(message="暂无 GEO 分析数据", data=None)

        payload = json.loads(result[0]["payload"])
        payload["created_at"] = result[0]["created_at"]
        return BaseResponse(message="获取成功", data=_snapshot_to_geo_contract(payload))
    except Exception as e:
        logger.error(f"获取最新 GEO 分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取最新 GEO 分析失败: {str(e)}")


@router.get("/geo/{analysis_id}", response_model=BaseResponse)
async def get_geo_analysis_by_id(
    analysis_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取指定 GEO 分析结果"""
    try:
        query = """
            SELECT payload, created_at
            FROM workspace_analysis_snapshots
            WHERE id = ? AND user_id = ? AND analysis_type = 'geo'
        """
        result = db_manager.execute_query(query, [analysis_id, current_user["id"]])
        if not result:
            raise HTTPException(status_code=404, detail="GEO 分析记录不存在")

        payload = json.loads(result[0]["payload"])
        payload["created_at"] = result[0]["created_at"]
        return BaseResponse(message="获取成功", data=_snapshot_to_geo_contract(payload))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 GEO 分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取 GEO 分析失败: {str(e)}")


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
    """获取最近的分析快照历史"""
    try:
        query = """
            SELECT id, analysis_type, created_at
            FROM workspace_analysis_snapshots
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
        """
        result = db_manager.execute_query(query, [current_user["id"], limit])
        items = [
            {
                "id": row["id"],
                "type": row["analysis_type"],
                "created_at": row["created_at"],
            }
            for row in result
        ]
        return BaseResponse(message="获取成功", data={"items": items, "total": len(items)})
    except Exception as e:
        logger.error(f"获取导入历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取导入历史失败: {str(e)}")
