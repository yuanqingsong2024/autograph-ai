"""
FeatureFlag - P1 写动作功能开关

- agent.actions.enabled: 总开关（默认 False，首批灰度开启）
- agent.content.publish.enabled: publish 工具单独开关（默认 False，最后开放）
- agent.confirmations.ttl_seconds: 确认 token 有效期（默认 300 秒 = 5 分钟）
- agent.actions.max_per_user_per_day: 单日写动作上限（默认 50）
"""
from __future__ import annotations

import os
import logging
from typing import Dict

logger = logging.getLogger(__name__)


class FeatureFlag:
    """P1 功能开关（按用户/角色级别）"""

    # 总开关
    ACTIONS_ENABLED = "agent.actions.enabled"

    # 写工具子开关
    PUBLISH_ENABLED = "agent.content.publish.enabled"
    SAVE_DRAFT_ENABLED = "agent.content.save_draft.enabled"
    CITATION_TRACKING_ENABLED = "agent.citation.start_tracking.enabled"
    BRAND_CREATE_ENABLED = "agent.brand.create.enabled"
    SCHEMA_GENERATE_ENABLED = "agent.schema.generate_and_save.enabled"

    # 配置项
    CONFIRMATION_TTL = "agent.confirmations.ttl_seconds"
    ACTIONS_MAX_PER_DAY = "agent.actions.max_per_user_per_day"

    _cache: Dict[str, bool] = {}

    @classmethod
    def _parse_bool(cls, value: str) -> bool:
        return str(value).lower() in ("1", "true", "yes", "on")

    @classmethod
    def is_enabled(cls, flag_name: str, default: bool = False) -> bool:
        """
        检查功能开关是否启用

        Args:
            flag_name: 开关名
            default: 默认值

        Returns:
            是否启用
        """
        if flag_name in cls._cache:
            return cls._cache[flag_name]

        # 优先从环境变量读取
        env_value = os.getenv(flag_name.upper().replace(".", "_"))
        if env_value is not None:
            result = cls._parse_bool(env_value)
            cls._cache[flag_name] = result
            return result

        # 默认值
        cls._cache[flag_name] = default
        return default

    @classmethod
    def get_int(cls, flag_name: str, default: int) -> int:
        """
        读取整数值

        Args:
            flag_name: 配置名
            default: 默认值
        """
        env_value = os.getenv(flag_name.upper().replace(".", "_"))
        if env_value is not None:
            try:
                return int(env_value)
            except ValueError:
                logger.warning(f"无法解析 {flag_name}={env_value} 为整数，使用默认值 {default}")
        return default

    @classmethod
    def reset_cache(cls):
        """清空缓存（用于测试）"""
        cls._cache.clear()

    # 便捷方法
    @classmethod
    def actions_enabled(cls) -> bool:
        """P1 写动作总开关"""
        return cls.is_enabled(cls.ACTIONS_ENABLED, default=False)

    @classmethod
    def publish_enabled(cls) -> bool:
        """发布工具开关（critical）"""
        # 必须两个开关都开启
        return cls.actions_enabled() and cls.is_enabled(cls.PUBLISH_ENABLED, default=False)

    @classmethod
    def save_draft_enabled(cls) -> bool:
        """保存草稿开关"""
        return cls.actions_enabled() and cls.is_enabled(cls.SAVE_DRAFT_ENABLED, default=False)

    @classmethod
    def citation_tracking_enabled(cls) -> bool:
        """引用追踪开关"""
        return cls.actions_enabled() and cls.is_enabled(cls.CITATION_TRACKING_ENABLED, default=False)

    @classmethod
    def brand_create_enabled(cls) -> bool:
        """创建品牌档案开关"""
        return cls.actions_enabled() and cls.is_enabled(cls.BRAND_CREATE_ENABLED, default=False)

    @classmethod
    def schema_generate_enabled(cls) -> bool:
        """生成保存 Schema 开关"""
        return cls.actions_enabled() and cls.is_enabled(cls.SCHEMA_GENERATE_ENABLED, default=False)

    @classmethod
    def confirmation_ttl_seconds(cls) -> int:
        """确认 token 有效期（秒）"""
        return cls.get_int(cls.CONFIRMATION_TTL, default=300)

    @classmethod
    def max_actions_per_user_per_day(cls) -> int:
        """单日写动作上限"""
        return cls.get_int(cls.ACTIONS_MAX_PER_DAY, default=50)
