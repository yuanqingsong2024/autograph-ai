"""
AI 模型管理 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.models.db_models import AIProvider, AIProviderModel, AIModelConfig, APIKeyModel
from backend.services.ai_model_manager import get_model_manager, initialize_model_manager
from backend.services.ai_adapters.base_adapter import AIModelError
from backend.services.usage_tracker import get_usage_tracker
from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ai", tags=["ai-models"])


# Pydantic 模型
class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="输入提示词")
    model: Optional[str] = Field(None, description="模型名称")
    max_tokens: int = Field(2000, ge=1, le=8000, description="最大生成token数")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]] = Field(..., description="对话消息列表")
    model: Optional[str] = Field(None, description="模型名称")
    max_tokens: int = Field(2000, ge=1, le=8000, description="最大生成token数")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


class ModelConfigRequest(BaseModel):
    provider: str = Field(..., description="模型提供商")
    model: str = Field(..., description="模型名称")
    api_key: str = Field(..., description="API密钥")
    secret_key: Optional[str] = Field(None, description="Secret密钥（文心一言需要）")
    is_default: bool = Field(False, description="是否设为默认")


# 依赖注入
async def get_initialized_manager():
    """获取已初始化的模型管理器"""
    manager = get_model_manager()
    if not manager._initialized:
        await manager.initialize()
    return manager


@router.post("/generate")
async def generate_text(
    request: GenerateRequest,
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    生成文本
    
    - **prompt**: 输入提示词
    - **model**: 模型名称（可选，不指定则使用默认模型）
    - **max_tokens**: 最大生成token数 (1-8000)
    - **temperature**: 温度参数 (0-2)
    """
    try:
        result = await manager.generate_text(
            prompt=request.prompt,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        return {
            "success": True,
            "data": result
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/chat")
async def chat(
    request: ChatRequest,
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    对话生成
    
    - **messages**: 对话消息列表 [{"role": "user", "content": "..."}]
    - **model**: 模型名称（可选）
    - **max_tokens**: 最大生成token数
    - **temperature**: 温度参数
    """
    try:
        result = await manager.chat(
            messages=request.messages,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        return {
            "success": True,
            "data": result
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


@router.get("/models")
async def get_available_models(
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    获取所有可用的AI模型列表
    
    返回所有已配置和可用的模型信息，包括：
    - 模型名称和显示名称
    - 提供商信息
    - 成本信息
    - 是否为默认模型
    """
    try:
        models = manager.get_available_models()
        
        return {
            "success": True,
            "data": {
                "models": models,
                "total": len(models),
                "default_model": manager.default_model
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")


@router.get("/models/{model}/info")
async def get_model_info(
    model: str,
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    获取指定模型的详细信息
    
    - **model**: 模型名称
    """
    try:
        info = manager.get_model_info(model)
        
        return {
            "success": True,
            "data": info
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型信息失败: {str(e)}")


@router.post("/models/{model}/test")
async def test_model(
    model: str,
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    测试模型连接
    
    - **model**: 模型名称
    """
    try:
        is_available = await manager.test_model(model)
        
        return {
            "success": True,
            "data": {
                "model": model,
                "is_available": is_available,
                "message": "连接成功" if is_available else "连接失败"
            }
        }
    
    except Exception as e:
        return {
            "success": False,
            "data": {
                "model": model,
                "is_available": False,
                "message": f"测试失败: {str(e)}"
            }
        }


@router.post("/models/default")
async def set_default_model(
    model: str = Body(..., embed=True),
    manager = Depends(get_initialized_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    设置默认模型
    
    - **model**: 模型名称
    """
    try:
        manager.set_default_model(model)
        
        return {
            "success": True,
            "data": {
                "default_model": model,
                "message": "默认模型设置成功"
            }
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置失败: {str(e)}")


@router.get("/usage/statistics")
async def get_usage_statistics(
    current_user: dict = Depends(get_current_user)
):
    """
    获取AI使用统计
    
    返回token使用量、成本统计等信息
    决策 43 Q-a 数据私有性：AI 使用统计是用户私有数据 → 强制鉴权（原 optional 匿名可得 user 1 统计）
    """
    try:
        user_id = int(current_user["id"])
        tracker = get_usage_tracker()
        
        # 获取最近30天统计
        stats = await tracker.get_user_stats(user_id=user_id)
        
        return {
            "success": True,
            "data": {
                "total_requests": stats['total']['requests'],
                "total_tokens": stats['total']['tokens'],
                "total_cost": stats['total']['cost'],
                "by_model": {item['model']: item['requests'] for item in stats['by_model']},
                "by_date": stats['daily']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.get("/config-readiness")
async def get_config_readiness(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """AI 生成链路的前置配置就绪度（A-S3 / FE-R1e 契约）。

    **为什么需要这个端点**：前端「配置统计」此前只能拿 `/models` 的 `total` 得出
    「AI模型 0/0 未设置默认模型」，但**缺什么、去哪配**无法结构化表达，用户只能
    看到一个 0/0。本端点把三块前置条件拆成结构化事实 + 可操作引导：

      ai:         {providers, models, enabled_models, has_default_model,
                   default_model, missing[], next_action}
      platforms:  {total, configured, enabled, missing[], next_action}
      api_services:{configured, types[], missing[], next_action}
      ready:      bool（三者是否都满足）
      missing:    [str] 汇总缺项（可读中文）

    ⛔ 线上三张表 0 行时如实返回 0 与 missing（不编造「已就绪」）。
    """
    user_id = int(current_user["id"])

    # ---- ① AI 模型：新表优先（ai_providers + ai_provider_models），回退旧表 ----
    providers_total = db.query(func.count(AIProvider.id)).scalar() or 0
    enabled_providers = (
        db.query(func.count(AIProvider.id))
        .filter(AIProvider.is_enabled == True)  # noqa: E712
        .scalar()
        or 0
    )
    models_total = (
        db.query(func.count(AIProviderModel.id))
        .join(AIProvider, AIProviderModel.provider_id == AIProvider.id)
        .filter(AIProvider.is_enabled == True)  # noqa: E712
        .scalar()
        or 0
    )
    enabled_models = (
        db.query(func.count(AIProviderModel.id))
        .join(AIProvider, AIProviderModel.provider_id == AIProvider.id)
        .filter(
            AIProvider.is_enabled == True,  # noqa: E712
            AIProviderModel.is_enabled == True,  # noqa: E712
        )
        .scalar()
        or 0
    )
    default_model_row = (
        db.query(AIProviderModel)
        .join(AIProvider, AIProviderModel.provider_id == AIProvider.id)
        .filter(
            AIProviderModel.is_default == True,  # noqa: E712
            AIProviderModel.is_enabled == True,  # noqa: E712
            AIProvider.is_enabled == True,  # noqa: E712
        )
        .first()
    )
    # 旧表兜底（兼容旧配置中心写入的数据）
    legacy_models = db.query(func.count(AIModelConfig.id)).scalar() or 0
    legacy_default = (
        db.query(AIModelConfig).filter(AIModelConfig.is_default == True).first()  # noqa: E712
        if legacy_models
        else None
    )

    manager = get_model_manager()
    manager_default = manager.default_model
    has_default_model = bool(default_model_row or legacy_default or manager_default)
    default_model_name = (
        (default_model_row.model_id if default_model_row else None)
        or (getattr(legacy_default, "model_name", None) if legacy_default else None)
        or manager_default
    )

    ai_missing: List[str] = []
    if providers_total == 0 and legacy_models == 0:
        ai_missing.append("未添加 AI 供应商（需填写 API Key）")
    elif models_total == 0 and legacy_models == 0:
        ai_missing.append("供应商下未添加任何模型")
    if not has_default_model and (models_total or legacy_models):
        ai_missing.append("未设置默认模型")

    # ---- ② 发布平台（与 /publishing/platforms 同源，避免口径分裂）----
    platforms_total = platforms_configured = platforms_enabled = 0
    try:
        from backend.services.sqlite_platform_config_service import (
            SQLitePlatformConfigService,
        )

        cfg = SQLitePlatformConfigService().get_user_platform_configs(user_id)
        for _key, item in (cfg.get("platforms") or {}).items():
            platforms_total += 1
            if item.get("configured"):
                platforms_configured += 1
            if item.get("configured") and item.get("enabled"):
                platforms_enabled += 1
    except Exception as exc:  # noqa: BLE001 — 配置源不可用不应让整个端点 500
        logger.warning("配置就绪度：发布平台读取失败: %s", exc)

    # ---- ③ 数据/API 服务（用户级 api_keys，代表已配的外部数据源凭据）----
    api_keys = (
        db.query(APIKeyModel)
        .filter(APIKeyModel.user_id == user_id, APIKeyModel.is_active == True)  # noqa: E712
        .all()
    )
    api_types = sorted({(k.provider or "").strip().lower() for k in api_keys if k.provider})
    api_configured = len(api_types)

    ready = bool(has_default_model and platforms_configured > 0)

    def _section_missing(*parts: tuple[bool, str]) -> List[str]:
        return [msg for ok, msg in parts if not ok]

    return {
        "success": True,
        "data": {
            "ai": {
                "providers": providers_total,
                "enabled_providers": enabled_providers,
                "models": models_total or legacy_models,
                "enabled_models": enabled_models or legacy_models,
                "has_default_model": has_default_model,
                "default_model": default_model_name,
                "missing": ai_missing,
                "next_action": "" if not ai_missing else "设置 → AI 模型：添加供应商（填 API Key）→ 添加模型 → 设为默认",
            },
            "platforms": {
                "total": platforms_total,
                "configured": platforms_configured,
                "enabled": platforms_enabled,
                "missing": _section_missing(
                    (platforms_configured > 0, "未配置任何发布平台"),
                ),
                "next_action": "" if platforms_configured else "设置 → 发布平台：连接至少一个平台账号",
            },
            "api_services": {
                "configured": api_configured,
                "types": api_types,
                "missing": _section_missing(
                    (api_configured > 0, "未配置任何 API 服务（如 DataForSEO / Jina）"),
                ),
                "next_action": "" if api_configured else "设置 → API 服务：配置所需的数据源 API Key",
            },
            "ready": ready,
            "missing": (
                ai_missing
                + _section_missing((platforms_configured > 0, "未配置任何发布平台"))
                + _section_missing((api_configured > 0, "未配置任何 API 服务"))
            ),
        },
    }


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    try:
        manager = get_model_manager()
        is_initialized = manager._initialized
        available_models = len(manager.adapters) if is_initialized else 0
        
        return {
            "status": "healthy",
            "service": "ai-models",
            "initialized": is_initialized,
            "available_models": available_models,
            "default_model": manager.default_model if is_initialized else None,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "ai-models",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
