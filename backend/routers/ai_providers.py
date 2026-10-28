#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 供应商配置 API 路由

提供供应商（Provider）和模型（Model）两个维度的 RESTful 接口。
新架构：API Key 在供应商层统一管理，模型层只存元数据。
"""
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from backend.core.database import AsyncSessionLocal
from backend.services.ai_provider_service import AIProviderService
from backend.services.config_manager import config_manager
from backend.middleware.auth_middleware import get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ai/providers", tags=["AI 供应商配置"])


# ── 辅助函数 ───────────────────────────────────────────────────────────────────

async def _get_db():
    """异步数据库会话依赖"""
    async with AsyncSessionLocal() as session:
        yield session


def _get_provider_service(db: AsyncSession = Depends(_get_db)) -> AIProviderService:
    return AIProviderService(db=db, config_manager=config_manager)


def ok(data=None, message: str = "success") -> Dict:
    """统一成功响应格式"""
    return {"status": "success", "data": data, "message": message}


# =============================================================================
# 供应商接口
# =============================================================================

@router.get("", summary="获取所有供应商列表（含模型树）")
async def list_providers(
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        providers = await service.list_providers(include_api_key=False)
        return ok(data=providers, message="获取供应商列表成功")
    except Exception as e:
        logger.error("获取供应商列表失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{provider_id}", summary="获取单个供应商详情")
async def get_provider(
    provider_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        provider = await service.get_provider(provider_id, include_api_key=True)
        return ok(data=provider)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("获取供应商失败 [%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("", summary="创建自定义供应商", status_code=status.HTTP_201_CREATED)
async def create_provider(
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        provider = await service.create_provider(data)
        return ok(data=provider, message="供应商创建成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("创建供应商失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{provider_id}", summary="更新供应商配置（API Key / base_url 等）")
async def update_provider(
    provider_id: int,
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        provider = await service.update_provider(provider_id, data)
        return ok(data=provider, message="供应商更新成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("更新供应商失败 [%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{provider_id}", summary="删除自定义供应商")
async def delete_provider(
    provider_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        await service.delete_provider(provider_id)
        return ok(message="供应商已删除")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("删除供应商失败 [%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{provider_id}/toggle", summary="启用/禁用供应商")
async def toggle_provider(
    provider_id: int,
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        is_enabled = data.get("is_enabled")
        if is_enabled is None:
            raise HTTPException(status_code=400, detail="缺少 is_enabled 字段")
        provider = await service.toggle_provider(provider_id, bool(is_enabled))
        return ok(data=provider, message=f"供应商已{'启用' if is_enabled else '禁用'}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("切换供应商状态失败 [%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{provider_id}/test", summary="测试供应商连接")
async def test_provider(
    provider_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        result = await service.test_provider_connection(provider_id)
        return ok(data=result, message=result["message"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("测试供应商连接失败 [%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 模型接口
# =============================================================================

@router.get("/{provider_id}/models", summary="获取供应商下的模型列表")
async def list_models(
    provider_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        models = await service.list_models(provider_id)
        return ok(data=models)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("获取模型列表失败 [provider=%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{provider_id}/models", summary="在供应商下添加模型", status_code=status.HTTP_201_CREATED)
async def add_model(
    provider_id: int,
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        model = await service.add_model(provider_id, data)
        return ok(data=model, message="模型已添加")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("添加模型失败 [provider=%s]: %s", provider_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{provider_id}/models/{model_id}", summary="更新模型配置")
async def update_model(
    provider_id: int,
    model_id: int,
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        model = await service.update_model(provider_id, model_id, data)
        return ok(data=model, message="模型已更新")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("更新模型失败 [provider=%s, model=%s]: %s", provider_id, model_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{provider_id}/models/{model_id}", summary="删除模型")
async def delete_model(
    provider_id: int,
    model_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        await service.delete_model(provider_id, model_id)
        return ok(message="模型已删除")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("删除模型失败 [provider=%s, model=%s]: %s", provider_id, model_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{provider_id}/models/{model_id}/toggle", summary="启用/禁用模型")
async def toggle_model(
    provider_id: int,
    model_id: int,
    data: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        is_enabled = data.get("is_enabled")
        if is_enabled is None:
            raise HTTPException(status_code=400, detail="缺少 is_enabled 字段")
        model = await service.toggle_model(provider_id, model_id, bool(is_enabled))
        return ok(data=model, message=f"模型已{'启用' if is_enabled else '禁用'}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("切换模型状态失败 [provider=%s, model=%s]: %s", provider_id, model_id, e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{provider_id}/models/{model_id}/set-default", summary="设置为供应商默认模型")
async def set_default_model(
    provider_id: int,
    model_id: int,
    current_user: Any = Depends(get_current_user_optional),
    service: AIProviderService = Depends(_get_provider_service),
):
    try:
        model = await service.set_default_model(provider_id, model_id)
        return ok(data=model, message="已设为默认模型")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("设置默认模型失败 [provider=%s, model=%s]: %s", provider_id, model_id, e)
        raise HTTPException(status_code=500, detail=str(e))
