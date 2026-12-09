"""
文件存储API路由
提供基于MinIO的文件上传、下载、删除等功能
"""

import os
import io
import uuid
from typing import Dict, List, Optional, Tuple
from fastapi import HTTPException, UploadFile


DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".txt", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".csv", ".json", ".md"}
ALLOWED_MIME_TYPES = {
    "text/plain", "text/csv", "application/pdf", "application/json", "text/markdown",
    "image/png", "image/jpeg", "image/gif", "image/webp",
}
MIME_BY_EXTENSION = {
    ".txt": "text/plain", ".csv": "text/csv", ".json": "application/json", ".md": "text/markdown",
    ".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp",
}


def _user_prefix(current_user: dict) -> str:
    user_id = current_user.get("id") or current_user.get("user_id")
    if user_id is None:
        raise HTTPException(status_code=403, detail="用户身份无效")
    return f"users/{user_id}/uploads/"


def _owned_object(object_name: str, current_user: dict) -> str:
    prefix = _user_prefix(current_user)
    normalized = object_name.lstrip("/")
    if not normalized.startswith(prefix) or normalized == prefix:
        raise HTTPException(status_code=404, detail="文件不存在或无权访问")
    return normalized


def _upload_limit() -> int:
    try:
        return max(1, int(os.getenv("FILE_STORAGE_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES)))
    except ValueError:
        return DEFAULT_MAX_UPLOAD_BYTES


def _validate_upload(file: UploadFile, file_data: bytes) -> None:
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    if not file_data:
        raise HTTPException(status_code=400, detail="文件内容不能为空")
    if len(file_data) > _upload_limit():
        raise HTTPException(status_code=413, detail="文件大小超过限制")
    extension = os.path.splitext(file.filename)[1].lower()
    content_type = (file.content_type or "").lower().split(";")[0]
    if extension not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_MIME_TYPES or MIME_BY_EXTENSION.get(extension) != content_type:
        raise HTTPException(status_code=400, detail="不支持的文件类型")
from datetime import datetime
from fastapi import APIRouter, Depends, File, Form, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from backend.core.database import get_async_db
from backend.core.minio_client import minio_client
from models.schemas import BaseResponse
from middleware.auth_middleware import get_current_user

from backend.services.storage.size_utils import format_size  # noqa: F401  (复用统一实现)

router = APIRouter(prefix="/file", tags=["文件存储"])

@router.post("/upload", response_model=BaseResponse)
async def upload_file(
    file: UploadFile = File(...),
    folder: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    上传文件到MinIO
    
    Args:
        file: 上传的文件
        folder: 文件夹路径（可选）
        
    Returns:
        上传结果信息
    """
    try:
        # 读取并验证文件数据
        file_data = await file.read()
        _validate_upload(file, file_data)
        
        # 生成唯一的文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        
        # 构建对象路径
        object_name = f"{_user_prefix(current_user)}{unique_filename}"
        
        # 上传文件到MinIO
        upload_result = minio_client.upload_file(
            file_data=file_data,
            object_name=object_name,
            content_type=file.content_type or "application/octet-stream"
        )
        
        if not upload_result.get("success"):
            raise HTTPException(status_code=500, detail=f"文件上传失败: {upload_result.get('error')}")
        
        # 返回上传结果
        return BaseResponse(
            message="文件上传成功",
            data={
                "original_filename": file.filename,
                "object_name": upload_result["object_name"],
                "file_url": upload_result["file_url"],
                "file_size": upload_result["file_size"],
                "content_type": upload_result["content_type"],
                "upload_time": upload_result["upload_time"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@router.post("/upload-multiple", response_model=BaseResponse)
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    folder: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    批量上传文件到MinIO
    
    Args:
        files: 上传的文件列表
        folder: 文件夹路径（可选）
        
    Returns:
        批量上传结果信息
    """
    try:
        if not files:
            raise HTTPException(status_code=400, detail="请选择要上传的文件")
        
        upload_results = []
        failed_uploads = []
        
        for file in files:
            try:
                # 读取并验证文件数据
                file_data = await file.read()
                _validate_upload(file, file_data)
                
                # 生成唯一的文件名
                file_extension = os.path.splitext(file.filename)[1]
                unique_filename = f"{uuid.uuid4().hex}{file_extension}"
                
                # 构建对象路径
                object_name = f"{_user_prefix(current_user)}{unique_filename}"
                
                # 上传文件到MinIO
                upload_result = minio_client.upload_file(
                    file_data=file_data,
                    object_name=object_name,
                    content_type=file.content_type or "application/octet-stream"
                )
                
                if upload_result.get("success"):
                    upload_results.append({
                        "original_filename": file.filename,
                        "object_name": upload_result["object_name"],
                        "file_url": upload_result["file_url"],
                        "file_size": upload_result["file_size"],
                        "content_type": upload_result["content_type"],
                        "upload_time": upload_result["upload_time"]
                    })
                else:
                    failed_uploads.append({
                        "filename": file.filename,
                        "error": upload_result.get("error", "上传失败")
                    })
                    
            except Exception as e:
                failed_uploads.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        # 返回批量上传结果
        return BaseResponse(
            message=f"批量上传完成，成功: {len(upload_results)}，失败: {len(failed_uploads)}",
            data={
                "successful_uploads": upload_results,
                "failed_uploads": failed_uploads,
                "total_files": len(files),
                "success_count": len(upload_results),
                "failed_count": len(failed_uploads)
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量上传失败: {str(e)}")

@router.get("/download/{object_name:path}")
async def download_file(
    object_name: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    从MinIO下载文件
    
    Args:
        object_name: 对象名称（文件路径）
        
    Returns:
        文件流响应
    """
    try:
        object_name = _owned_object(object_name, current_user)
        # 从MinIO下载文件
        download_result = minio_client.download_file(object_name)
        
        if not download_result.get("success"):
            raise HTTPException(status_code=404, detail=f"文件不存在或下载失败: {download_result.get('error')}")
        
        # 获取文件名
        filename = os.path.basename(object_name)
        
        # 返回文件流
        return StreamingResponse(
            io.BytesIO(download_result["file_data"]),
            media_type=download_result.get("content_type", "application/octet-stream"),
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(download_result["file_size"])
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件下载失败: {str(e)}")

@router.delete("/delete/{object_name:path}", response_model=BaseResponse)
async def delete_file(
    object_name: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    删除MinIO中的文件
    
    Args:
        object_name: 对象名称（文件路径）
        
    Returns:
        删除结果
    """
    try:
        object_name = _owned_object(object_name, current_user)
        # 删除MinIO中的文件
        delete_result = minio_client.delete_file(object_name)
        
        if not delete_result.get("success"):
            raise HTTPException(status_code=404, detail=f"文件删除失败: {delete_result.get('error')}")
        
        return BaseResponse(
            message="文件删除成功",
            data={
                "object_name": delete_result["object_name"],
                "delete_time": delete_result["delete_time"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件删除失败: {str(e)}")

@router.get("/list", response_model=BaseResponse)
async def list_files(
    prefix: Optional[str] = Query(None, description="文件前缀过滤"),
    max_keys: int = Query(100, description="最大返回数量", ge=1, le=1000),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    列出MinIO中的文件
    
    Args:
        prefix: 文件前缀过滤
        max_keys: 最大返回数量
        
    Returns:
        文件列表
    """
    try:
        # 仅允许查看当前用户的对象
        user_prefix = _user_prefix(current_user)
        requested_prefix = (prefix or "").lstrip("/")
        list_result = minio_client.list_files(prefix=user_prefix + requested_prefix, max_keys=max_keys)
        
        if not list_result.get("success"):
            raise HTTPException(status_code=500, detail=f"获取文件列表失败: {list_result.get('error')}")
        
        return BaseResponse(
            message="获取文件列表成功",
            data=list_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")

@router.get("/info/{object_name:path}", response_model=BaseResponse)
async def get_file_info(
    object_name: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取文件信息
    
    Args:
        object_name: 对象名称（文件路径）
        
    Returns:
        文件信息
    """
    try:
        object_name = _owned_object(object_name, current_user)
        # 获取文件信息
        info_result = minio_client.get_file_info(object_name)
        
        if not info_result.get("success"):
            raise HTTPException(status_code=404, detail=f"文件不存在或获取信息失败: {info_result.get('error')}")
        
        return BaseResponse(
            message="获取文件信息成功",
            data=info_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件信息失败: {str(e)}")

@router.get("/presigned-url/{object_name:path}", response_model=BaseResponse)
async def generate_presigned_url(
    object_name: str,
    expires_hours: int = Query(1, description="过期时间（小时）", ge=1, le=168),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    生成文件的预签名URL
    
    Args:
        object_name: 对象名称（文件路径）
        expires_hours: 过期时间（小时）
        
    Returns:
        预签名URL信息
    """
    try:
        from datetime import timedelta
        
        object_name = _owned_object(object_name, current_user)
        # 生成预签名URL
        url_result = minio_client.generate_presigned_url(
            object_name=object_name,
            expires=timedelta(hours=expires_hours)
        )
        
        if not url_result.get("success"):
            raise HTTPException(status_code=404, detail=f"生成预签名URL失败: {url_result.get('error')}")
        
        return BaseResponse(
            message="生成预签名URL成功",
            data=url_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成预签名URL失败: {str(e)}")

@router.get("/stats", response_model=BaseResponse)
async def get_file_stats(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取文件统计信息

    聚合对象存储中的文件数量、总大小及按内容类型分组的统计。

    Returns:
        文件统计：total_count、total_size、type_stats
    """
    try:
        list_result = minio_client.list_files(prefix=_user_prefix(current_user), max_keys=10000)

        if not list_result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"获取文件统计失败: {list_result.get('error')}",
            )

        files = list_result.get("files", []) or []
        total_count = len(files)
        total_size = sum(int(f.get("size", 0) or 0) for f in files)

        # 按内容类型主类（text/image/...）分组统计
        type_stats: Dict[str, Dict[str, int]] = {}
        for f in files:
            ctype = (f.get("content_type") or "unknown").split("/")[0]
            bucket = type_stats.setdefault(ctype, {"count": 0, "size": 0})
            bucket["count"] += 1
            bucket["size"] += int(f.get("size", 0) or 0)

        return BaseResponse(
            message="获取文件统计成功",
            data={
                "total_count": total_count,
                "total_size": total_size,
                "type_stats": type_stats,
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件统计失败: {str(e)}")