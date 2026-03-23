#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 供应商配置服务

负责 ai_providers 和 ai_provider_models 两张新表的 CRUD 操作。
API Key 在供应商层统一管理，模型层只存储元数据。
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, text

from backend.core.database import Base
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey
from sqlalchemy.orm import relationship

from backend.services.config_manager import ConfigManager
from backend.services.ai_adapters.adapter_factory import AdapterFactory

logger = logging.getLogger(__name__)


# =============================================================================
# ORM 模型
# =============================================================================

class AIProvider(Base):
    """AI 供应商表"""
    __tablename__ = "ai_providers"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    provider_key = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)

    # API 配置（供应商级别统一存储，加密）
    api_key      = Column(Text, nullable=False, default="")
    secret_key   = Column(Text, nullable=True)
    base_url     = Column(String(500), nullable=True)

    # 元数据
    icon_url     = Column(String(500), nullable=True)
    website      = Column(String(500), nullable=True)
    docs_url     = Column(String(500), nullable=True)

    # 状态
    is_enabled   = Column(Boolean, nullable=False, default=True)
    is_builtin   = Column(Boolean, nullable=False, default=True)
    sort_order   = Column(Integer, nullable=False, default=0)

    created_at   = Column(DateTime, default=datetime.utcnow)
    updated_at   = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    models       = relationship(
        "AIProviderModel",
        back_populates="provider",
        cascade="all, delete-orphan",
        order_by="AIProviderModel.sort_order"
    )


class AIProviderModel(Base):
    """AI 供应商模型表"""
    __tablename__ = "ai_provider_models"

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    provider_id         = Column(Integer, ForeignKey("ai_providers.id", ondelete="CASCADE"), nullable=False, index=True)

    # 模型标识
    model_id            = Column(String(100), nullable=False)
    display_name        = Column(String(200), nullable=False)
    group_name          = Column(String(50), nullable=True)

    # 能力与参数
    capabilities        = Column(Text, default='["chat"]')
    context_length      = Column(Integer, default=4096)
    max_output          = Column(Integer, default=2048)
    input_price         = Column(Float, default=0.0)   # USD/1M tokens
    output_price        = Column(Float, default=0.0)
    default_temperature = Column(Float, default=0.7)

    # 状态
    is_enabled          = Column(Boolean, nullable=False, default=True)
    is_default          = Column(Boolean, nullable=False, default=False)
    is_builtin          = Column(Boolean, nullable=False, default=True)
    sort_order          = Column(Integer, nullable=False, default=0)

    created_at          = Column(DateTime, default=datetime.utcnow)
    updated_at          = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    provider            = relationship("AIProvider", back_populates="models")


# =============================================================================
# Service
# =============================================================================

class AIProviderService:
    """AI 供应商配置服务"""

    def __init__(self, db: AsyncSession, config_manager: ConfigManager):
        self.db = db
        self.config_manager = config_manager

    # ------------------------------------------------------------------
    # 供应商 CRUD
    # ------------------------------------------------------------------

    async def list_providers(self, include_api_key: bool = False) -> List[Dict[str, Any]]:
        """获取所有供应商（含模型列表）"""
        result = await self.db.execute(
            select(AIProvider).order_by(AIProvider.sort_order, AIProvider.id)
        )
        providers = result.scalars().all()

        output = []
        for p in providers:
            # 预加载关联模型
            model_result = await self.db.execute(
                select(AIProviderModel)
                .where(AIProviderModel.provider_id == p.id)
                .order_by(AIProviderModel.sort_order, AIProviderModel.id)
            )
            models = model_result.scalars().all()

            provider_dict = self._provider_to_dict(p, include_api_key=include_api_key)
            provider_dict["models"] = [self._model_to_dict(m) for m in models]
            provider_dict["enabled_model_count"] = sum(1 for m in models if m.is_enabled)
            output.append(provider_dict)

        return output

    async def get_provider(self, provider_id: int, include_api_key: bool = False) -> Dict[str, Any]:
        """获取单个供应商详情"""
        provider = await self._get_provider_or_raise(provider_id)
        model_result = await self.db.execute(
            select(AIProviderModel)
            .where(AIProviderModel.provider_id == provider_id)
            .order_by(AIProviderModel.sort_order)
        )
        models = model_result.scalars().all()

        result = self._provider_to_dict(provider, include_api_key=include_api_key)
        result["models"] = [self._model_to_dict(m) for m in models]
        return result

    async def create_provider(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """创建自定义供应商"""
        required = ["provider_key", "display_name"]
        for field in required:
            if not data.get(field):
                raise ValueError(f"缺少必填字段: {field}")

        # 检查 key 唯一性
        existing = await self.db.execute(
            select(AIProvider).where(AIProvider.provider_key == data["provider_key"])
        )
        if existing.scalar_one_or_none():
            raise ValueError(f"供应商 key 已存在: {data['provider_key']}")

        encrypted_key = self.config_manager.encrypt_api_key(data.get("api_key", ""))
        encrypted_secret = None
        if data.get("secret_key"):
            encrypted_secret = self.config_manager.encrypt_api_key(data["secret_key"])

        provider = AIProvider(
            provider_key=data["provider_key"],
            display_name=data["display_name"],
            api_key=encrypted_key,
            secret_key=encrypted_secret,
            base_url=data.get("base_url"),
            icon_url=data.get("icon_url"),
            website=data.get("website"),
            docs_url=data.get("docs_url"),
            is_enabled=data.get("is_enabled", True),
            is_builtin=False,  # 用户创建的全部为非内置
            sort_order=data.get("sort_order", 500),
        )
        self.db.add(provider)
        await self.db.commit()
        await self.db.refresh(provider)

        logger.info("创建自定义供应商: %s", provider.provider_key)
        return self._provider_to_dict(provider)

    async def update_provider(self, provider_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """更新供应商配置（api_key / base_url / is_enabled 等）"""
        provider = await self._get_provider_or_raise(provider_id)

        updatable = ["display_name", "base_url", "icon_url", "website", "docs_url", "is_enabled", "sort_order"]
        for field in updatable:
            if field in data:
                setattr(provider, field, data[field])

        # 更新 api_key（有值才更新）
        if data.get("api_key"):
            provider.api_key = self.config_manager.encrypt_api_key(data["api_key"])
        if "secret_key" in data:
            provider.secret_key = (
                self.config_manager.encrypt_api_key(data["secret_key"])
                if data["secret_key"] else None
            )

        provider.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(provider)

        logger.info("更新供应商: %s", provider.provider_key)
        return self._provider_to_dict(provider)

    async def delete_provider(self, provider_id: int) -> bool:
        """删除自定义供应商（内置供应商不可删除）"""
        provider = await self._get_provider_or_raise(provider_id)
        if provider.is_builtin:
            raise ValueError("内置供应商不可删除，可以通过禁用来隐藏")

        await self.db.delete(provider)
        await self.db.commit()
        logger.info("删除供应商: %s", provider.provider_key)
        return True

    async def toggle_provider(self, provider_id: int, is_enabled: bool) -> Dict[str, Any]:
        """启用/禁用供应商"""
        provider = await self._get_provider_or_raise(provider_id)
        provider.is_enabled = is_enabled
        provider.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(provider)
        return self._provider_to_dict(provider)

    async def test_provider_connection(self, provider_id: int) -> Dict[str, Any]:
        """测试供应商连接（使用该供应商下第一个启用的模型）"""
        from datetime import datetime as dt

        provider = await self._get_provider_or_raise(provider_id)
        if not provider.api_key:
            return {"success": False, "message": "供应商未配置 API Key", "response_time": 0}

        # 找一个可测试的模型
        model_result = await self.db.execute(
            select(AIProviderModel)
            .where(
                AIProviderModel.provider_id == provider_id,
                AIProviderModel.is_enabled == True
            )
            .limit(1)
        )
        test_model = model_result.scalar_one_or_none()
        if not test_model:
            return {"success": False, "message": "供应商下无可用模型", "response_time": 0}

        try:
            api_key = self.config_manager.decrypt_api_key(provider.api_key)
            secret_key = (
                self.config_manager.decrypt_api_key(provider.secret_key)
                if provider.secret_key else None
            )
            adapter = AdapterFactory.create(
                provider_key=provider.provider_key,
                api_key=api_key,
                model_id=test_model.model_id,
                base_url=provider.base_url,
                secret_key=secret_key,
            )
            start = dt.utcnow()
            ok = await adapter.test_connection()
            elapsed = (dt.utcnow() - start).total_seconds()
            return {
                "success": ok,
                "message": "连接成功" if ok else "连接失败，请检查 API Key 和网络",
                "response_time": round(elapsed, 3),
                "tested_model": test_model.model_id,
            }
        except Exception as e:
            logger.error("供应商连接测试失败 [%s]: %s", provider.provider_key, e)
            return {"success": False, "message": str(e), "response_time": 0}

    # ------------------------------------------------------------------
    # 模型 CRUD
    # ------------------------------------------------------------------

    async def list_models(self, provider_id: int) -> List[Dict[str, Any]]:
        """获取供应商下的模型列表"""
        await self._get_provider_or_raise(provider_id)
        result = await self.db.execute(
            select(AIProviderModel)
            .where(AIProviderModel.provider_id == provider_id)
            .order_by(AIProviderModel.sort_order, AIProviderModel.id)
        )
        return [self._model_to_dict(m) for m in result.scalars().all()]

    async def add_model(self, provider_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """在供应商下新增模型"""
        await self._get_provider_or_raise(provider_id)

        if not data.get("model_id"):
            raise ValueError("缺少必填字段: model_id")
        if not data.get("display_name"):
            data["display_name"] = data["model_id"]

        # 检查唯一性
        existing = await self.db.execute(
            select(AIProviderModel).where(
                AIProviderModel.provider_id == provider_id,
                AIProviderModel.model_id == data["model_id"]
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError(f"模型 ID 已存在: {data['model_id']}")

        model = AIProviderModel(
            provider_id=provider_id,
            model_id=data["model_id"],
            display_name=data["display_name"],
            group_name=data.get("group_name"),
            context_length=data.get("context_length", 4096),
            max_output=data.get("max_output", 2048),
            input_price=data.get("input_price", 0.0),
            output_price=data.get("output_price", 0.0),
            default_temperature=data.get("default_temperature", 0.7),
            is_enabled=data.get("is_enabled", True),
            is_builtin=False,
            sort_order=data.get("sort_order", 0),
        )
        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        logger.info("新增模型: %s / %s", provider_id, model.model_id)
        return self._model_to_dict(model)

    async def update_model(self, provider_id: int, model_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """更新模型配置"""
        model = await self._get_model_or_raise(provider_id, model_id)

        updatable = [
            "display_name", "group_name", "context_length", "max_output",
            "input_price", "output_price", "default_temperature", "is_enabled", "sort_order"
        ]
        for field in updatable:
            if field in data:
                setattr(model, field, data[field])

        model.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(model)
        return self._model_to_dict(model)

    async def delete_model(self, provider_id: int, model_id: int) -> bool:
        """删除模型（内置模型不可删除）"""
        model = await self._get_model_or_raise(provider_id, model_id)
        if model.is_builtin:
            raise ValueError("内置预设模型不可删除，可以通过禁用来隐藏")
        if model.is_default:
            raise ValueError("默认模型不可直接删除，请先设置其他模型为默认")

        await self.db.delete(model)
        await self.db.commit()
        return True

    async def toggle_model(self, provider_id: int, model_id: int, is_enabled: bool) -> Dict[str, Any]:
        """启用/禁用模型"""
        model = await self._get_model_or_raise(provider_id, model_id)
        model.is_enabled = is_enabled
        model.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(model)
        return self._model_to_dict(model)

    async def set_default_model(self, provider_id: int, model_id: int) -> Dict[str, Any]:
        """设置供应商的默认模型"""
        model = await self._get_model_or_raise(provider_id, model_id)
        if not model.is_enabled:
            raise ValueError("不能将禁用的模型设为默认")

        # 清除该供应商下其他模型的默认标记
        await self.db.execute(
            update(AIProviderModel)
            .where(
                AIProviderModel.provider_id == provider_id,
                AIProviderModel.is_default == True
            )
            .values(is_default=False)
        )
        model.is_default = True
        model.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(model)
        return self._model_to_dict(model)

    # ------------------------------------------------------------------
    # 供应商管理器加载接口（供 ai_model_manager 调用）
    # ------------------------------------------------------------------

    async def get_enabled_providers_with_models(self) -> List[Dict[str, Any]]:
        """
        返回所有已启用供应商及其已启用模型（含解密后的 api_key）。
        专为 AIModelManager._load_from_database 设计。
        """
        result = await self.db.execute(
            select(AIProvider)
            .where(AIProvider.is_enabled == True, AIProvider.api_key != "")
            .order_by(AIProvider.sort_order)
        )
        providers = result.scalars().all()

        output = []
        for p in providers:
            try:
                api_key = self.config_manager.decrypt_api_key(p.api_key)
                secret_key = (
                    self.config_manager.decrypt_api_key(p.secret_key)
                    if p.secret_key else None
                )
            except Exception:
                logger.warning("供应商 %s 的 API Key 解密失败，跳过", p.provider_key)
                continue

            model_result = await self.db.execute(
                select(AIProviderModel)
                .where(
                    AIProviderModel.provider_id == p.id,
                    AIProviderModel.is_enabled == True,
                )
                .order_by(AIProviderModel.is_default.desc(), AIProviderModel.sort_order)
            )
            models = model_result.scalars().all()

            output.append({
                "provider_key": p.provider_key,
                "display_name": p.display_name,
                "api_key": api_key,
                "secret_key": secret_key,
                "base_url": p.base_url,
                "models": [
                    {
                        "model_id": m.model_id,
                        "display_name": m.display_name,
                        "is_default": m.is_default,
                        "default_temperature": m.default_temperature,
                    }
                    for m in models
                ],
            })

        return output

    # ------------------------------------------------------------------
    # 私有辅助方法
    # ------------------------------------------------------------------

    async def _get_provider_or_raise(self, provider_id: int) -> AIProvider:
        result = await self.db.execute(
            select(AIProvider).where(AIProvider.id == provider_id)
        )
        provider = result.scalar_one_or_none()
        if not provider:
            raise ValueError(f"供应商不存在: id={provider_id}")
        return provider

    async def _get_model_or_raise(self, provider_id: int, model_id: int) -> AIProviderModel:
        result = await self.db.execute(
            select(AIProviderModel).where(
                AIProviderModel.provider_id == provider_id,
                AIProviderModel.id == model_id,
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"模型不存在: provider_id={provider_id}, model_id={model_id}")
        return model

    def _provider_to_dict(self, p: AIProvider, include_api_key: bool = False) -> Dict[str, Any]:
        d = {
            "id": p.id,
            "provider_key": p.provider_key,
            "display_name": p.display_name,
            "base_url": p.base_url,
            "icon_url": p.icon_url,
            "website": p.website,
            "docs_url": p.docs_url,
            "is_enabled": p.is_enabled,
            "is_builtin": p.is_builtin,
            "sort_order": p.sort_order,
            "has_api_key": bool(p.api_key),           # 前端判断是否已配置
            "needs_secret_key": AdapterFactory.is_dual_key_provider(p.provider_key),
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        }
        if include_api_key and p.api_key:
            try:
                d["api_key"] = self.config_manager.decrypt_api_key(p.api_key)
                if p.secret_key:
                    d["secret_key"] = self.config_manager.decrypt_api_key(p.secret_key)
            except Exception:
                pass
        return d

    def _model_to_dict(self, m: AIProviderModel) -> Dict[str, Any]:
        return {
            "id": m.id,
            "provider_id": m.provider_id,
            "model_id": m.model_id,
            "display_name": m.display_name,
            "group_name": m.group_name,
            "capabilities": m.capabilities,
            "context_length": m.context_length,
            "max_output": m.max_output,
            "input_price": m.input_price,
            "output_price": m.output_price,
            "default_temperature": m.default_temperature,
            "is_enabled": m.is_enabled,
            "is_default": m.is_default,
            "is_builtin": m.is_builtin,
            "sort_order": m.sort_order,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "updated_at": m.updated_at.isoformat() if m.updated_at else None,
        }
