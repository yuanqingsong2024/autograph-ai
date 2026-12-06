#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
集中配置管理模块

使用 pydantic-settings 管理所有环境变量和应用配置，
避免配置分散在多个文件中。

使用方法:
    from core.settings import settings
    logger.info(settings.database_type)
"""

import os
from functools import lru_cache
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator, AliasChoices

import logging
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """应用配置类"""
    
    # =========================================================================
    # 应用基础配置
    # =========================================================================
    
    app_name: str = Field(default="Autograph AI", description="应用名称")
    app_version: str = Field(default="1.0.0", description="应用版本")
    environment: str = Field(default="development", description="运行环境")
    debug: bool = Field(default=False, description="调试模式")
    
    # =========================================================================
    # 服务器配置
    # =========================================================================
    
    host: str = Field(default="0.0.0.0", description="服务器主机")
    port: int = Field(default=8888, description="服务器端口")

    # =========================================================================
    # 对外基址配置（§233 契约 3.5.1 裁定：显示声明，redirect_uri/Secure 共用）
    # =========================================================================

    # 真实对外基址（生产必须 https://...；本地 http://localhost:8000）。
    # ⛔ extra=ignore 下未声明字段会静默丢弃环境变量 → 这里必须显式声明。
    # 缺失/非法时 GSC A 层 fail-closed（禁止启用，不静默回落 localhost）。
    api_base_url: str = Field(default="", description="对外 API 基址（GSC OAuth redirect_uri 与 cookie Secure 共用）")

    # GSC OAuth A 层 HMAC 密钥（§233 契约 3.5.1 选甲）。
    # ⛔ 禁硬编码进仓库/前端 bundle；生产经环境变量注入。
    gsc_state_hmac_secret: str = Field(default="", description="GSC OAuth state 绑定 HMAC 密钥（A 层）")

    # GSC 凭据目录（默认仓库外，避免 refresh_token 被 git add 意外提交）。
    # 可由 GSC_TOKEN_PATH 环境变量覆盖；字段显式声明以免 extra=ignore 静默丢弃。
    gsc_token_path: str = Field(
        default="~/.autograph/gsc_tokens",
        description="GSC per-user OAuth token 存储目录（默认仓库外）",
    )

    # GSC OAuth 客户端凭据文件路径（Google Cloud Console 下载的 client_secret JSON）。
    # ⛔ 过去此字段【未声明】⇒ extra="ignore" 下 getattr(settings, "gsc_credentials_path", ...)
    #    恒回落到相对路径 "credentials.json"（相对进程 cwd /app）⇒ 凭据文件放在哪都找不到，
    #    且 GET /connect 报的是通用 500「GSC 连接配置失败」而非「文件未找到」。
    #    显式声明后环境变量才不会被静默丢弃；路径含 ~ 时调用方需 expanduser。
    gsc_credentials_path: str = Field(
        default="~/.autograph/gsc_credentials.json",
        description="GSC OAuth 客户端凭据 JSON 路径（仓库外，禁入库）",
    )

    # GSC OAuth 授权成功后 302 的前端基址（env: GSC_FRONTEND_BASE，仅 http/https）。
    # ⛔ 必须显式声明：model_config 里 extra="ignore"，未声明的 env 会被静默丢弃，
    #    `os.getenv()` 与 `getattr(settings, ...)` 会变成两套互不相认的口径
    #    （gsc_auth.py 历史上正是用 os.getenv 读取，导致「配置了却读不到」的隐患）。
    # 语义（GSC-CONFIG-01 裁定）：
    #   · 显式设置且合法 ⇒ 授权完成后的落点，代码按声明执行（同域部署也请显式
    #     写成 API 基址，声明即视为「运维确认该域承载前端」，不再误报 error）；
    #   · 未声明 ⇒ 代码回退 api_base_url 且无法判断该域是否承载前端（分离部署
    #     会 404）⇒ 记 error 要求部署侧显式声明（分不清时 fail-loud）。
    gsc_frontend_base: str = Field(
        default="",
        description="GSC OAuth 成功后 302 的前端基址（空=未声明，回退 api_base_url 并告警）",
    )

    # =========================================================================
    # 日志配置
    # =========================================================================
    
    log_level: str = Field(default="INFO", description="日志级别")
    log_file_path: str = Field(default="./logs/autograph.log", description="日志文件路径")
    log_file_enabled: bool = Field(default=True, description="是否启用文件日志")
    log_json_format: bool = Field(default=False, description="是否使用JSON格式")
    log_file_max_size: int = Field(default=100, description="日志文件最大大小(MB)")
    log_file_backup_count: int = Field(default=10, description="日志备份数量")
    
    # =========================================================================
    # 数据库配置
    # =========================================================================
    
    database_type: str = Field(default="sqlite", description="数据库类型: sqlite/postgresql")
    database_url: str = Field(
        default="postgresql://postgres:password@localhost:5432/autograph",
        description="PostgreSQL数据库URL"
    )
    sqlite_database_path: str = Field(default="./autograph.db", description="SQLite数据库路径")
    
    # =========================================================================
    # Redis配置
    # =========================================================================
    
    # REDIS_ENABLE / REDIS_ENABLED 均可；默认 false（开发可内存配额回退）
    # 生产强制配额请设 true，并由 docker-compose redis 或外部 Redis 提供服务
    redis_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices("REDIS_ENABLE", "REDIS_ENABLED", "redis_enabled"),
        description="是否启用 Redis（配额引擎生产推荐 true）",
    )
    redis_host: str = Field(default="localhost", description="Redis主机（REDIS_URL 未设时用于组装连接串）")
    redis_port: int = Field(
        default=8480,
        description=(
            "Redis宿主机端口（仅作配置记录；连接串统一由 core.redis_config 解析，"
            "优先 REDIS_URL）。默认 8480 对齐线上测试版部署栈"
            "（deploy/docker/docker-compose.test.yml 的 8480:6379 宿主映射）；"
            "本地依赖栈（根 docker-compose.yml）映射 8479 ⇒ 宿主机直跑请显式设 REDIS_PORT"
        ),
    )
    redis_password: Optional[str] = Field(default=None, description="Redis密码")
    redis_db: int = Field(default=0, description="Redis数据库编号")
    
    # =========================================================================
    # CORS配置
    # =========================================================================
    
    allowed_origins: str = Field(default="", description="允许的跨域来源，逗号分隔")
    cors_origins: str = Field(default="", description="CORS来源（备用配置名）")
    
    # =========================================================================
    # 热门话题配置
    # =========================================================================
    
    trending_refresh_interval: int = Field(default=1800, description="热门话题刷新间隔(秒)")
    skip_scheduler: bool = Field(default=False, description="跳过调度器初始化")
    
    # =========================================================================
    # MinIO配置
    # =========================================================================
    
    minio_endpoint: str = Field(default="localhost:9000", description="MinIO服务端点")
    minio_access_key: str = Field(default="", description="MinIO访问密钥")
    minio_secret_key: str = Field(default="", description="MinIO密钥")
    minio_bucket: str = Field(default="autograph", description="MinIO存储桶")
    minio_secure: bool = Field(default=False, description="是否使用HTTPS")
    
    # =========================================================================
    # JWT 认证配置
    # =========================================================================
    
    jwt_secret_key: str = Field(
        default="dev-only-insecure-key-change-me",
        description="JWT 签名密钥，生产环境必须通过 JWT_SECRET_KEY 环境变量配置"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT 签名算法")
    jwt_access_token_expire_minutes: int = Field(
        default=1440, description="JWT 访问令牌过期时间（分钟），默认 24 小时"
    )
    
    # =========================================================================
    # 加密配置
    # =========================================================================
    
    encryption_key: str = Field(default="", description="数据加密密钥")

    # =========================================================================
    # 密码重置邮件配置（OBS-1）
    # ⚠️ 必须显式声明：model_config 中 extra="ignore"，未声明的 env 会被静默丢弃。
    # 未配置（SMTP_HOST 为空）时邮件层必须明确报错/降级，⛔ 不得静默假成功。
    # =========================================================================
    smtp_host: str = Field(default="", description="SMTP 主机（空=邮件服务未配置）")
    smtp_port: int = Field(default=587, description="SMTP 端口")
    smtp_username: str = Field(default="", description="SMTP 用户名")
    smtp_password: str = Field(default="", description="SMTP 密码/授权码")
    smtp_from: str = Field(default="", description="发件人地址（重置邮件 From）")
    smtp_use_tls: bool = Field(default=True, description="是否使用 STARTTLS")
    # 是否使用隐式 SSL（465 端口，smtplib.SMTP_SSL）。默认 False ⇒ 行为与改动前完全一致
    # （SMTP() + 可选 STARTTLS）。设为 True 时走 SMTP_SSL，适用于 163 / 腾讯企业邮 / 阿里云 /
    # SendCloud / Resend / Brevo 等的 465 默认端口。SSL 路径下 smtp_use_tls 被忽略（已加密）。
    smtp_use_ssl: bool = Field(default=False, description="是否使用隐式 SSL（465 端口，SMTP_SSL）")
    # 重置链接前端基址（拼接 /reset-password?token=...）。空则回退 api_base_url。
    password_reset_frontend_base: str = Field(default="", description="密码重置链接的前端基址")
    password_reset_token_expire_minutes: int = Field(
        default=60, description="重置 token 有效期（分钟）"
    )
    # ⛔ 安全开关（默认关闭）：是否把重置链接（内含明文 token）打印到 stdout 供排障。
    # 仅在显式 DEBUG 排障时临时开启，生产环境必须保持 False —— 明文 token 是唯一凭证，
    # 持有即可接管账号，绝不允许进日志/上报通道。SEC-1。
    password_reset_debug_log_token: bool = Field(
        default=False, description="SEC-1 排障开关：把重置链接（明文 token）打印到 stdout。默认关闭。"
    )
    
    # =========================================================================
    # 引用观察 / 数据采集服务配置
    # =========================================================================
    
    # Jina Reader/Search API Key。
    # ⚠️ 必须显式声明：model_config 中 extra="ignore"（见本类 Config），
    # 未声明的 .env 变量不会成为 settings 属性，getattr(settings, ..., None) 恒为 None。
    # 大写属性名与既有引用端点（citation_tracker.py getattr(settings, "JINA_READER_API_KEY")）保持一致。
    JINA_READER_API_KEY: Optional[str] = Field(
        default=None,
        description="Jina Reader API Key（引用观察端点 / Jina Reader 抓取）",
    )
    
    # =========================================================================
    # 验证器
    # =========================================================================
    
    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """验证环境配置"""
        valid_envs = ['development', 'production', 'testing']
        v = v.lower()
        if v not in valid_envs:
            raise ValueError(f"环境必须是 {valid_envs} 之一")
        return v

    @field_validator('allowed_origins', 'cors_origins')
    @classmethod
    def validate_cors_origins(cls, v: str, info) -> str:
        """生产环境禁止使用通配符 CORS 来源。"""
        environment = info.data.get('environment', 'development') if info and hasattr(info, 'data') else 'development'
        if environment == 'production' and any(origin.strip() == '*' for origin in (v or '').split(',')):
            raise ValueError("生产环境禁止使用通配符 CORS 来源")
        return v

    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """验证日志级别"""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        v = v.upper()
        if v not in valid_levels:
            raise ValueError(f"日志级别必须是 {valid_levels} 之一")
        return v
    
    @field_validator('database_type')
    @classmethod
    def validate_database_type(cls, v: str) -> str:
        """验证数据库类型"""
        valid_types = ['sqlite', 'postgresql']
        v = v.lower()
        if v not in valid_types:
            raise ValueError(f"数据库类型必须是 {valid_types} 之一")
        return v
    
    @field_validator('jwt_secret_key')
    @classmethod
    def validate_jwt_secret_key(cls, v: str, info) -> str:
        """校验 JWT 密钥安全性
        
        开发环境: 发出警告但允许使用默认值
        生产环境: 强制要求设置强密钥，否则抛出异常
        """
        insecure_defaults = [
            'dev-only-insecure-key-change-me',
            'your-secret-key-here',
            'your_production_jwt_secret_key_here',
        ]
        
        # 检查是否使用了不安全的默认值
        if v in insecure_defaults:
            # 获取环境配置（如果可用）
            environment = info.data.get('environment', 'development') if info and hasattr(info, 'data') else 'development'
            
            if environment == 'production':
                # 生产环境强制要求设置强密钥
                raise ValueError(
                    "🚨 生产环境禁止使用默认 JWT_SECRET_KEY！\n"
                    "请通过环境变量设置强密钥:\n"
                    "  export JWT_SECRET_KEY='your-strong-random-key-here'\n"
                    "生成强密钥示例:\n"
                    "  python -c 'import secrets; print(secrets.token_urlsafe(32))'"
                )
            else:
                # 开发环境仅发出警告
                import warnings
                warnings.warn(
                    "⚠️ JWT_SECRET_KEY 使用了不安全的默认值！\n"
                    "生产环境部署前请务必通过环境变量设置强密钥:\n"
                    "  export JWT_SECRET_KEY='your-strong-random-key-here'\n"
                    "生成强密钥: python -c 'import secrets; print(secrets.token_urlsafe(32))'",
                    stacklevel=2,
                )
        
        # 生产环境必须使用非空、非占位且至少 32 字符的密钥。
        # 该校验必须失败而不是降级为警告，避免服务以可伪造令牌启动。
        environment = info.data.get('environment', 'development') if info and hasattr(info, 'data') else 'development'
        if environment == 'production':
            if not v or not v.strip():
                raise ValueError("生产环境必须设置 JWT_SECRET_KEY，且不能为空")
            if len(v) < 32:
                raise ValueError("生产环境 JWT_SECRET_KEY 长度必须至少为 32 个字符")

        return v
    
    # =========================================================================
    # 计算属性
    # =========================================================================
    
    @property
    def is_production(self) -> bool:
        """是否是生产环境"""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """是否是开发环境"""
        return self.environment == "development"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """获取CORS来源列表"""
        origins_str = self.allowed_origins or self.cors_origins
        if not origins_str:
            return ["*"] if not self.is_production else []
        return [origin.strip() for origin in origins_str.split(",") if origin.strip()]
    
    @property
    def redis_url(self) -> str:
        """获取Redis连接URL（唯一事实源：core.redis_config._resolve_redis_url）。

        为什么不再自行拼装：历史上本属性只由 redis_host/redis_port/redis_db/redis_password
        拼装且默认端口 8479，与 RedisManager / QuotaEngine 的口径不一致（仓库内第三套口径）——
        「只设 REDIS_URL」的部署下本属性会忽略 REDIS_URL，宿主机直跑时还会连到别的实例/别的库。
        现在统一委托 `_resolve_redis_url()`：REDIS_URL 优先，否则按 REDIS_HOST/PORT/DB/PASSWORD 组装。

        ⚠️ 惰性导入的两个理由：
        1) redis_config 顶层 `import redis.asyncio`，模块级导入会让每个导入 core.settings 的
           离线工具/迁移脚本被迫加载 redis 依赖；
        2) 预留 settings ⇄ redis_config 将来互引的空间，避免循环 import。
        若 `backend` 包不可导入（如 backend 目录本身在 sys.path 首位），退回 `core.redis_config`。
        """
        try:
            from backend.core.redis_config import _resolve_redis_url
        except ImportError:
            from core.redis_config import _resolve_redis_url
        return _resolve_redis_url()
    
    # =========================================================================
    # 配置类
    # =========================================================================
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # 忽略未知的环境变量


@lru_cache()
def get_settings() -> Settings:
    """
    获取配置实例（单例模式）
    
    使用 lru_cache 确保只创建一个配置实例
    
    Returns:
        Settings: 配置实例
    """
    return Settings()


# 全局配置实例
settings = get_settings()


if __name__ == "__main__":
    # 测试配置
    logger.info("🧪 测试配置管理模块...")
    logger.info(f"  应用名称: {settings.app_name}")
    logger.info(f"  环境: {settings.environment}")
    logger.info(f"  数据库类型: {settings.database_type}")
    logger.info(f"  日志级别: {settings.log_level}")
    logger.info(f"  Redis启用: {settings.redis_enabled}")
    logger.info(f"  CORS来源: {settings.cors_origins_list}")
    logger.info("✅ 配置加载成功")
