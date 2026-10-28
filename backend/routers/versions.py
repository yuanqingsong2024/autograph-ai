"""
内容版本控制 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from backend.middleware.auth_middleware import get_current_user
from pydantic import BaseModel, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime

from backend.core.database_config import db_manager
from backend.services.version_service import VersionService

router = APIRouter(prefix="/api/v1/versions", tags=["versions"])


# Pydantic 模型
class CreateVersionRequest(BaseModel):
    content_id: int
    title: str
    content: str
    summary: Optional[str] = None
    change_summary: Optional[str] = None
    change_type: str = "edited"
    content_type: Optional[str] = None
    target_platform: Optional[str] = None
    writing_style: Optional[str] = None


class RestoreVersionRequest(BaseModel):
    content_id: int
    version: int


class VersionResponse(BaseModel):
    content_id: int
    version: int
    title: str
    change_summary: Optional[str]
    change_type: str
    created_at: str


class VersionDetailResponse(BaseModel):
    id: int
    content_id: int
    version: int
    title: str
    content: str
    summary: Optional[str]
    content_type: Optional[str]
    target_platform: Optional[str]
    writing_style: Optional[str]
    word_count: int
    change_summary: Optional[str]
    change_type: str
    changed_fields: List[str]
    is_current: bool = False
    is_published: bool = False
    created_by: Optional[int] = None
    created_at: str

    # QA R7 BUG-037: 列可为 NULL（历史数据 / 迁移补列），NULL 视为默认值，避免响应校验 500
    @field_validator("is_current", "is_published", mode="before")
    @classmethod
    def _null_bool(cls, v):
        return False if v is None else bool(int(v)) if isinstance(v, (int, str)) and str(v).isdigit() else v

    @field_validator("word_count", mode="before")
    @classmethod
    def _null_int(cls, v):
        return 0 if v is None else v

    @field_validator("change_type", mode="before")
    @classmethod
    def _null_change_type(cls, v):
        return v or "edited"

    @field_validator("changed_fields", mode="before")
    @classmethod
    def _null_list(cls, v):
        return v or []


# 依赖注入
def get_version_service():
    return VersionService(db_manager)


@router.post("/create", response_model=VersionResponse)
async def create_version(
    request: CreateVersionRequest,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    创建新版本
    
    - **content_id**: 内容ID
    - **title**: 标题
    - **content**: 内容
    - **summary**: 摘要（可选）
    - **change_summary**: 变更说明（可选）
    - **change_type**: 变更类型（created, edited, auto_saved, restored）
    """
    try:
        result = await service.create_version(
            content_id=request.content_id,
            title=request.title,
            content=request.content,
            summary=request.summary,
            change_summary=request.change_summary,
            change_type=request.change_type,
            content_type=request.content_type,
            target_platform=request.target_platform,
            writing_style=request.writing_style
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建版本失败: {str(e)}")


@router.get("/history/{content_id}")
async def get_version_history(
    content_id: int,
    limit: int = 50,
    offset: int = 0,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    获取版本历史列表
    
    - **content_id**: 内容ID
    - **limit**: 返回数量限制（默认50）
    - **offset**: 偏移量（默认0）
    """
    try:
        versions = await service.get_version_history(content_id, limit, offset)
        total = await service.get_version_count(content_id)
        
        return {
            "success": True,
            "data": {
                "versions": versions,
                "total": total,
                "limit": limit,
                "offset": offset
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取版本历史失败: {str(e)}")


@router.get("/detail/{content_id}/{version}", response_model=VersionDetailResponse)
async def get_version_detail(
    content_id: int,
    version: int,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    获取特定版本的详细信息
    
    - **content_id**: 内容ID
    - **version**: 版本号
    """
    try:
        version_data = await service.get_version_detail(content_id, version)
        
        if not version_data:
            raise HTTPException(status_code=404, detail="版本不存在")
        
        return version_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取版本详情失败: {str(e)}")


@router.get("/compare/{content_id}")
async def compare_versions(
    content_id: int,
    version_from: int,
    version_to: int,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    对比两个版本
    
    - **content_id**: 内容ID
    - **version_from**: 起始版本号
    - **version_to**: 目标版本号
    """
    try:
        diff_result = await service.compare_versions(content_id, version_from, version_to)
        
        if "error" in diff_result:
            raise HTTPException(status_code=404, detail=diff_result["error"])
        
        return {
            "success": True,
            "data": diff_result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"版本对比失败: {str(e)}")


@router.post("/restore", response_model=VersionResponse)
async def restore_version(
    request: RestoreVersionRequest,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    回滚到指定版本
    
    - **content_id**: 内容ID
    - **version**: 要回滚到的版本号
    """
    try:
        result = await service.restore_version(
            content_id=request.content_id,
            version=request.version
        )
        
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"版本回滚失败: {str(e)}")


@router.delete("/cleanup/{content_id}")
async def cleanup_old_versions(
    content_id: int,
    keep_count: int = 10,
    service: VersionService = Depends(get_version_service),
    current_user: dict = Depends(get_current_user),
):
    """
    清理旧版本，保留最近的 N 个版本
    
    - **content_id**: 内容ID
    - **keep_count**: 保留的版本数量（默认10）
    """
    try:
        deleted_count = await service.delete_old_versions(content_id, keep_count)
        
        return {
            "success": True,
            "data": {
                "deleted_count": deleted_count,
                "message": f"已删除 {deleted_count} 个旧版本"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理版本失败: {str(e)}")


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {
        "status": "healthy",
        "service": "version-control",
        "timestamp": datetime.now().isoformat()
    }
