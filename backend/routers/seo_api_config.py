#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SEO API 配置路由

提供 SEO 相关 API 的配置管理接口。
"""
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from backend.middleware.auth_middleware import get_current_user
from pydantic import BaseModel

try:
    from backend.services.seo_api_config import SeoApiConfigService, ApiConfig
except ImportError:
    from backend.services.seo_api_config import SeoApiConfigService, ApiConfig

router = APIRouter(tags=["SEO API 配置"])


class ApiConfigResponse(BaseModel):
    """API 配置响应"""
    provider: str
    name: str
    description: str
    api_key_set: bool
    is_enabled: bool
    monthly_quota: int | None = None
    monthly_used: int | None = None
    quota_remaining: int | None = None


class ApiStatusResponse(BaseModel):
    """API 状态响应"""
    success: bool
    status: str
    message: str | None = None
    provider: str | None = None
    name: str | None = None
    api_key_set: bool | None = None
    is_enabled: bool | None = None
    quota: Dict[str, Any] | None = None


class SetupGuideResponse(BaseModel):
    """配置指南响应"""
    provider: str
    name: str
    website: str
    description: str
    pricing: str
    free_tier: str
    is_configured: bool
    steps: List[Dict[str, Any]]


@router.get("/", response_model=List[ApiConfigResponse])
async def get_all_api_configs(current_user: dict = Depends(get_current_user)) -> List[ApiConfigResponse]:
    """
    获取所有 SEO API 配置状态
    
    返回所有已配置的 SEO 相关 API 的状态信息。
    """
    service = SeoApiConfigService()
    configs = service.get_all_configs()
    
    return [
        ApiConfigResponse(
            provider=c.provider,
            name=c.name,
            description=c.description,
            api_key_set=c.api_key_set,
            is_enabled=c.is_enabled,
            monthly_quota=c.monthly_quota,
            monthly_used=c.monthly_used,
            quota_remaining=c.quota_remaining
        )
        for c in configs
    ]


@router.get("/{provider}", response_model=ApiConfigResponse)
async def get_api_config(provider: str, current_user: dict = Depends(get_current_user)) -> ApiConfigResponse:
    """
    获取指定 API 提供商的配置
    
    Args:
        provider: 提供商 ID (dataforseo/serpapi/jina/juhe/dify)
    """
    service = SeoApiConfigService()
    config = service.get_config(provider)
    
    if not config:
        raise HTTPException(status_code=404, detail="未知的 API 提供商")
    
    return ApiConfigResponse(
        provider=config.provider,
        name=config.name,
        description=config.description,
        api_key_set=config.api_key_set,
        is_enabled=config.is_enabled,
        monthly_quota=config.monthly_quota,
        monthly_used=config.monthly_used,
        quota_remaining=config.quota_remaining
    )


@router.get("/{provider}/status", response_model=ApiStatusResponse)
async def check_api_status(provider: str, current_user: dict = Depends(get_current_user)) -> ApiStatusResponse:
    """
    检查 API 状态
    
    Args:
        provider: 提供商 ID
    """
    service = SeoApiConfigService()
    status = service.check_api_status(provider)
    
    if "error" in status and not status.get("success", True):
        raise HTTPException(status_code=404, detail=status["error"])
    
    return ApiStatusResponse(**status)


@router.get("/{provider}/setup-guide", response_model=SetupGuideResponse)
async def get_setup_guide(provider: str, current_user: dict = Depends(get_current_user)) -> SetupGuideResponse:
    """
    获取 API 配置指南
    
    Args:
        provider: 提供商 ID
    """
    service = SeoApiConfigService()
    guide = service.get_setup_guide(provider)
    
    if "error" in guide and not guide.get("success", True):
        raise HTTPException(status_code=404, detail=guide["error"])
    
    return SetupGuideResponse(**guide)


@router.get("/providers/list")
async def list_providers(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    获取支持的 API 提供商列表
    
    返回所有支持的 SEO API 提供商信息。
    """
    service = SeoApiConfigService()
    configs = service.get_all_configs()
    
    return {
        "providers": [
            {
                "id": c.provider,
                "name": c.name,
                "description": c.description,
                "configured": c.api_key_set,
                "enabled": c.is_enabled
            }
            for c in configs
        ],
        "total": len(configs),
        "configured_count": sum(1 for c in configs if c.api_key_set)
    }


__all__ = ["router"]
