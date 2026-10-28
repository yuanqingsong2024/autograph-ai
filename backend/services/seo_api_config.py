#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SEO API 配置管理服务

提供 SEO 相关 API 的配置管理功能，包括：
- API 密钥管理
- API 状态检查
- 配额查询
"""
import os
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

try:
    from backend.core.database import get_db
    from backend.models.db_models import SystemSettings
except ImportError:
    from backend.core.database import get_db
    from models.db_models import SystemSettings

logger = logging.getLogger(__name__)


class ApiProvider(str, Enum):
    """API 提供商枚举"""
    DATAFORSEO = "dataforseo"
    SERPAPI = "serpapi"
    JINA = "jina"
    JUHE = "juhe"
    DIFY = "dify"


@dataclass
class ApiConfig:
    """API 配置信息"""
    provider: str
    name: str
    description: str
    api_key_set: bool
    is_enabled: bool
    monthly_quota: Optional[int] = None
    monthly_used: Optional[int] = None
    quota_remaining: Optional[int] = None


class SeoApiConfigService:
    """
    SEO API 配置管理服务
    
    统一管理所有 SEO 相关 API 的配置和状态。
    """
    
    # API 提供商配置
    PROVIDERS = {
        "dataforseo": {
            "name": "DataForSEO",
            "description": "专业的 SERP API，支持 Google、Bing、Baidu 等搜索引擎",
            "website": "https://dataforseo.com",
            "key_env": "DATAFORSEO_API_KEY",
            "pricing": "按调用量计费",
            "free_tier": "100 次/月免费"
        },
        "serpapi": {
            "name": "SerpAPI",
            "description": "简单易用的搜索结果 API",
            "website": "https://serpapi.com",
            "key_env": "SERPAPI_API_KEY",
            "pricing": "按调用量计费",
            "free_tier": "100 次/月免费"
        },
        "jina": {
            "name": "Jina Reader",
            "description": "AI 驱动的网页内容提取",
            "website": "https://jina.ai/reader",
            "key_env": "JINA_READER_API_KEY",
            "pricing": "免费额度用完后按 token 计费",
            "free_tier": "100 万字符/月免费"
        },
        "juhe": {
            "name": "聚合数据",
            "description": "国内数据 API 服务（微博热搜、知乎热榜等）",
            "website": "https://www.juhe.cn",
            "key_env": "JUHE_API_KEY",
            "pricing": "按调用量计费",
            "free_tier": "部分接口免费"
        },
        "dify": {
            "name": "Dify AI",
            "description": "AI 应用开发平台",
            "website": "https://dify.ai",
            "key_env": "DIFY_API_KEY",
            "pricing": "云端按用量计费，自部署免费",
            "free_tier": "云端有免费额度"
        }
    }
    
    def __init__(self):
        """初始化服务"""
        self.db = next(get_db())
    
    def get_all_configs(self) -> List[ApiConfig]:
        """
        获取所有 API 配置状态
        
        Returns:
            API 配置列表
        """
        configs = []
        
        for provider_id, provider_info in self.PROVIDERS.items():
            key_env = provider_info["key_env"]
            api_key = os.getenv(key_env)
            
            config = ApiConfig(
                provider=provider_id,
                name=provider_info["name"],
                description=provider_info["description"],
                api_key_set=bool(api_key and api_key != f"your_{provider_id}_api_key_here"),
                is_enabled=self._is_provider_enabled(provider_id),
                monthly_quota=self._get_quota(provider_id),
                monthly_used=self._get_usage(provider_id),
                quota_remaining=self._get_quota_remaining(provider_id)
            )
            configs.append(config)
        
        return configs
    
    def get_config(self, provider: str) -> Optional[ApiConfig]:
        """
        获取指定 API 提供商的配置
        
        Args:
            provider: 提供商 ID
            
        Returns:
            API 配置信息
        """
        provider_info = self.PROVIDERS.get(provider)
        if not provider_info:
            return None
        
        key_env = provider_info["key_env"]
        api_key = os.getenv(key_env)
        
        return ApiConfig(
            provider=provider,
            name=provider_info["name"],
            description=provider_info["description"],
            api_key_set=bool(api_key and api_key != f"your_{provider}_api_key_here"),
            is_enabled=self._is_provider_enabled(provider),
            monthly_quota=self._get_quota(provider),
            monthly_used=self._get_usage(provider),
            quota_remaining=self._get_quota_remaining(provider)
        )
    
    def check_api_status(self, provider: str) -> Dict[str, Any]:
        """
        检查 API 状态
        
        Args:
            provider: 提供商 ID
            
        Returns:
            API 状态信息
        """
        config = self.get_config(provider)
        if not config:
            return {"success": False, "error": "未知的提供商"}
        
        if not config.api_key_set:
            return {
                "success": False,
                "status": "not_configured",
                "message": f"API 密钥未配置，请设置 {self.PROVIDERS[provider]['key_env']} 环境变量"
            }
        
        # 检查 API 连通性
        is_healthy = self._check_api_health(provider)
        
        return {
            "success": is_healthy,
            "status": "healthy" if is_healthy else "error",
            "provider": provider,
            "name": config.name,
            "api_key_set": True,
            "is_enabled": config.is_enabled,
            "quota": {
                "monthly": config.monthly_quota,
                "used": config.monthly_used,
                "remaining": config.quota_remaining
            }
        }
    
    def _is_provider_enabled(self, provider: str) -> bool:
        """检查提供商是否启用"""
        enabled_var = f"{provider.upper()}_ENABLED"
        enabled = os.getenv(enabled_var)
        return enabled.lower() == "true" if enabled else True  # 默认启用
    
    def _get_quota(self, provider: str) -> Optional[int]:
        """获取月度配额"""
        # 可以从数据库或缓存获取
        # 这里返回估算值
        quotas = {
            "dataforseo": 10000,
            "serpapi": 5000,
            "jina": 1000000,
            "juhe": 1000,
            "dify": 10000
        }
        return quotas.get(provider)
    
    def _get_usage(self, provider: str) -> Optional[int]:
        """获取已使用量（当月调用次数）"""
        try:
            from sqlalchemy import func
            from models.event_models import APIUsageLog
            from backend.core.database import SessionLocal
            from datetime import datetime

            db = SessionLocal()
            try:
                month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                used = (
                    db.query(func.count(APIUsageLog.id))
                    .filter(
                        APIUsageLog.api_provider == provider,
                        APIUsageLog.timestamp >= month_start,
                    )
                    .scalar()
                )
                return used or 0
            finally:
                db.close()
        except Exception:
            return 0
    
    def _get_quota_remaining(self, provider: str) -> Optional[int]:
        """获取剩余配额"""
        quota = self._get_quota(provider)
        used = self._get_usage(provider)
        if quota is not None and used is not None:
            return max(0, quota - used)
        return None
    
    def _check_api_health(self, provider: str) -> bool:
        """检查 API 健康状态"""
        import httpx
        import asyncio
        
        try:
            if provider == "dataforseo":
                api_key = os.getenv("DATAFORSEO_API_KEY")
                if not api_key:
                    return False
                
                async def check():
                    async with httpx.AsyncClient() as client:
                        response = await client.get(
                            "https://api.dataforseo.com/v3",
                            headers={"Authorization": f"Basic {api_key}"},
                            timeout=10
                        )
                        return response.status_code == 200
                
                return asyncio.run(check())
            
            elif provider == "serpapi":
                api_key = os.getenv("SERPAPI_API_KEY")
                if not api_key:
                    return False
                
                async def check():
                    async with httpx.AsyncClient() as client:
                        response = await client.get(
                            "https://serpapi.com/account",
                            params={"api_key": api_key},
                            timeout=10
                        )
                        return response.status_code == 200
                
                return asyncio.run(check())
            
            return True
            
        except Exception as e:
            logger.error(f"API 健康检查失败 ({provider}): {e}")
            return False
    
    def get_setup_guide(self, provider: str) -> Dict[str, Any]:
        """
        获取 API 配置指南
        
        Args:
            provider: 提供商 ID
            
        Returns:
            配置指南
        """
        provider_info = self.PROVIDERS.get(provider)
        if not provider_info:
            return {"success": False, "error": "未知的提供商"}
        
        key_env = provider_info["key_env"]
        current_key = os.getenv(key_env)
        is_configured = bool(current_key and current_key != f"your_{provider}_api_key_here")
        
        guide = {
            "provider": provider,
            "name": provider_info["name"],
            "website": provider_info["website"],
            "description": provider_info["description"],
            "pricing": provider_info["pricing"],
            "free_tier": provider_info["free_tier"],
            "is_configured": is_configured,
            "steps": []
        }
        
        if provider == "dataforseo":
            guide["steps"] = [
                {"step": 1, "action": "注册账号", "url": "https://dataforseo.com/signup"},
                {"step": 2, "action": "登录控制台获取 API Key", "url": "https://app.dataforseo.com/api-keys"},
                {"step": 3, "action": "设置环境变量", "code": f"export {key_env}='your_api_key_here'"},
                {"step": 4, "action": "在 .env 文件中添加配置", "code": f"{key_env}=your_api_key_here"},
                {"step": 5, "action": "重启服务使配置生效"}
            ]
        elif provider == "serpapi":
            guide["steps"] = [
                {"step": 1, "action": "注册账号", "url": "https://serpapi.com/users/sign_in"},
                {"step": 2, "action": "获取 API Key", "url": "https://serpapi.com/dashboard"},
                {"step": 3, "action": "设置环境变量", "code": f"export {key_env}='your_api_key_here'"},
                {"step": 4, "action": "在 .env 文件中添加配置", "code": f"{key_env}=your_api_key_here"},
                {"step": 5, "action": "重启服务使配置生效"}
            ]
        elif provider == "jina":
            guide["steps"] = [
                {"step": 1, "action": "注册账号", "url": "https://jina.ai/reader"},
                {"step": 2, "action": "获取 API Key", "url": "https://jina.ai/reader/#api-key"},
                {"step": 3, "action": "设置环境变量", "code": f"export {key_env}='your_api_key_here'"},
                {"step": 4, "action": "在 .env 文件中添加配置", "code": f"{key_env}=your_api_key_here"},
                {"step": 5, "action": "重启服务使配置生效"}
            ]
        elif provider == "juhe":
            guide["steps"] = [
                {"step": 1, "action": "注册账号", "url": "https://www.juhe.cn/registers"},
                {"step": 2, "action": "申请 API Key", "url": "https://www.juhe.cn/console/api"},
                {"step": 3, "action": "设置环境变量", "code": f"export {key_env}='your_api_key_here'"},
                {"step": 4, "action": "在 .env 文件中添加配置", "code": f"{key_env}=your_api_key_here"},
                {"step": 5, "action": "重启服务使配置生效"}
            ]
        elif provider == "dify":
            guide["steps"] = [
                {"step": 1, "action": "注册账号", "url": "https://dify.ai"},
                {"step": 2, "action": "创建 API Key", "url": "https://cloud.dify.ai/settings/api-key"},
                {"step": 3, "action": "设置环境变量", "code": f"export {key_env}='your_api_key_here'"},
                {"step": 4, "action": "在 .env 文件中添加配置", "code": f"{key_env}=your_api_key_here"},
                {"step": 5, "action": "重启服务使配置生效"}
            ]
        
        return guide


__all__ = [
    "ApiProvider",
    "ApiConfig",
    "SeoApiConfigService"
]
