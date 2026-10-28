"""
报告分享链接 API 路由

提供报告分享功能，支持密码保护和过期时间。
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.share_link_service import ShareLinkService
except ImportError:
    from backend.services.share_link_service import ShareLinkService

router = APIRouter(prefix="/api/v1/share", tags=["报告分享"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateShareLinkRequest(BaseModel):
    """创建分享链接请求"""
    report_id: int = Field(..., description="报告 ID")
    title: Optional[str] = Field(None, description="分享标题")
    description: Optional[str] = Field(None, description="分享描述")
    password: Optional[str] = Field(None, description="访问密码")
    expires_in_days: Optional[int] = Field(None, ge=1, le=365, description="过期天数（0 表示不过期）")
    allow_download: bool = Field(default=False, description="是否允许下载")


class UpdateShareLinkRequest(BaseModel):
    """更新分享链接请求"""
    title: Optional[str] = None
    description: Optional[str] = None
    password: Optional[str] = None  # 空字符串表示清除密码
    expires_at: Optional[str] = None  # ISO 格式时间字符串
    allow_download: Optional[bool] = None
    is_active: Optional[bool] = None


# =============================================================================
# API 端点
# =============================================================================

@router.post("/", response_model=dict)
async def create_share_link(
    request: CreateShareLinkRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    创建报告分享链接

    - **report_id**: 报告 ID
    - **title**: 分享标题（可选，默认使用报告域名）
    - **description**: 分享描述（可选）
    - **password**: 访问密码（可选）
    - **expires_in_days**: 过期天数（默认 30 天，0 表示不过期）
    - **allow_download**: 是否允许下载（默认否）
    """
    try:
        service = ShareLinkService()
        share_link = service.create_share_link(
            report_id=request.report_id,
            user_id=current_user["id"],
            title=request.title,
            description=request.description,
            password=request.password,
            expires_in_days=request.expires_in_days,
            allow_download=request.allow_download
        )

        if not share_link:
            raise HTTPException(status_code=404, detail="报告不存在或无权限")

        return {
            "success": True,
            "data": {
                "token": share_link.share_token,
                "share_url": f"/share/{share_link.share_token}",
                "title": share_link.title,
                "expires_at": share_link.expires_at.isoformat() if share_link.expires_at else None,
                "has_password": share_link.password is not None,
                "allow_download": share_link.allow_download,
                "view_count": share_link.view_count,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建分享链接失败: {str(e)}")


@router.get("/", response_model=dict)
async def list_share_links(
    report_id: Optional[int] = Query(None, description="报告 ID 筛选"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户的分享链接列表
    """
    try:
        service = ShareLinkService()
        links = service.list_user_share_links(
            user_id=current_user["id"],
            report_id=report_id
        )

        return {
            "success": True,
            "data": {
                "links": [
                    {
                        "token": link.share_token,
                        "share_url": f"/share/{link.share_token}",
                        "report_id": link.report_id,
                        "title": link.title,
                        "has_password": link.password is not None,
                        "expires_at": link.expires_at.isoformat() if link.expires_at else None,
                        "allow_download": link.allow_download,
                        "view_count": link.view_count,
                        "is_active": link.is_active,
                        "created_at": link.created_at.isoformat() if link.created_at else None,
                    }
                    for link in links
                ],
                "total": len(links)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分享链接列表失败: {str(e)}")


@router.get("/{token}", response_model=dict)
async def get_share_link_info(
    token: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取分享链接详情（仅所有者可见）
    """
    try:
        service = ShareLinkService()
        info = service.get_share_link_info(token, current_user["id"])

        if not info:
            raise HTTPException(status_code=404, detail="分享链接不存在")

        return {
            "success": True,
            "data": info
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分享链接详情失败: {str(e)}")


@router.put("/{token}", response_model=dict)
async def update_share_link(
    token: str,
    request: UpdateShareLinkRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新分享链接设置
    """
    try:
        service = ShareLinkService()

        # 处理过期时间
        expires_at = None
        if request.expires_at:
            try:
                expires_at = datetime.fromisoformat(request.expires_at.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="无效的过期时间格式")

        share_link = service.update_share_link(
            token=token,
            user_id=current_user["id"],
            title=request.title,
            description=request.description,
            password=request.password,
            expires_at=expires_at,
            allow_download=request.allow_download,
            is_active=request.is_active
        )

        if not share_link:
            raise HTTPException(status_code=404, detail="分享链接不存在")

        return {
            "success": True,
            "data": {
                "token": share_link.share_token,
                "share_url": f"/share/{share_link.share_token}",
                "title": share_link.title,
                "has_password": share_link.password is not None,
                "expires_at": share_link.expires_at.isoformat() if share_link.expires_at else None,
                "allow_download": share_link.allow_download,
                "is_active": share_link.is_active,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新分享链接失败: {str(e)}")


@router.delete("/{token}", response_model=dict)
async def delete_share_link(
    token: str,
    current_user: dict = Depends(get_current_user)
):
    """
    删除分享链接
    """
    try:
        service = ShareLinkService()
        success = service.delete_share_link(token, current_user["id"])

        if not success:
            raise HTTPException(status_code=404, detail="分享链接不存在")

        return {
            "success": True,
            "message": "分享链接已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除分享链接失败: {str(e)}")


# =============================================================================
# 公开访问端点（无需认证）
# =============================================================================

@router.get("/public/{token}", response_model=dict)
async def access_shared_report(
    token: str,
    password: Optional[str] = Query(None, description="访问密码")
):
    """
    访问分享的报告（公开端点）

    返回报告的只读数据。
    """
    try:
        service = ShareLinkService()
        result = service.access_share_link(token, password)

        if not result:
            raise HTTPException(status_code=404, detail="分享链接不存在")

        if isinstance(result, dict) and not result.get("valid"):
            if result.get("requires_password"):
                raise HTTPException(status_code=401, detail=result.get("error", "需要密码"))
            raise HTTPException(status_code=403, detail=result.get("error", "无法访问"))

        return {
            "success": True,
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"访问分享报告失败: {str(e)}")


@router.post("/public/{token}/verify", response_model=dict)
async def verify_share_access(
    token: str,
    password: Optional[str] = Query(None, description="访问密码")
):
    """
    验证分享链接访问权限（公开端点）
    """
    try:
        service = ShareLinkService()
        result = service.verify_share_link(token, password)

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"验证失败: {str(e)}")
