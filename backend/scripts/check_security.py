#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
安全配置检查脚本

检查 Autograph.ai 后端的安全配置是否符合最佳实践。
"""

import os
import sys
import warnings
from pathlib import Path
from typing import List, Tuple

from pydantic import ValidationError

# 添加项目根目录到路径
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

try:
    from backend.core.settings import Settings, get_settings
except ImportError:
    try:
        from core.settings import Settings, get_settings
    except ImportError:
        print("Error: Cannot import settings module. Please run this script from the backend directory.")
        sys.exit(1)


# =============================================================================
# 弱密钥判定：唯一事实源 = backend/core/settings.py 的 validate_jwt_secret_key
#
# ⛔ 本脚本【不得】再手抄一份弱密钥清单：历史上这里抄了一份 insecure_secrets
#    （5 条），与 settings.py validator 的清单（3 条）口径不一致 ⇒ 两份副本已漂移。
#    现在改为直接让 settings 侧 validator 做判定，清单只有一份，不可能再漂移。
# =============================================================================


def _read_jwt_secret_key(settings_obj) -> str:
    """显式读取应用主密钥（`Settings.jwt_secret_key`）。

    ⛔ 禁止 `getattr(settings, 'secret_key', '')` 这种「字段不存在就静默返回空」的写法：
    `Settings` 从未声明 `secret_key`（实际字段名是 `jwt_secret_key`，见
    `backend/core/settings.py:139`），且 model_config `extra="ignore"`
    ⇒ getattr 恒返回 `''` ⇒ `''` 永不在弱密钥清单中 ⇒
    「生产环境使用默认密钥！」这条 CRITICAL 永不触发（第二道防线静默失效）。

    读取字段必须**显式**：字段未声明、或对象上没有该属性时**直接报错**（fail-closed），
    不得静默降级为空串。
    """
    if "jwt_secret_key" not in Settings.model_fields:
        raise RuntimeError(
            "Settings 未声明 jwt_secret_key 字段 ⇒ 弱密钥自检无法进行（fail-closed）。"
            "请检查 backend/core/settings.py 的字段声明是否被误删。"
        )
    # 显式属性访问：对象上不存在时抛 AttributeError（而非静默返回 ''）
    return settings_obj.jwt_secret_key


def _is_insecure_secret(value: str) -> bool:
    """判定密钥是否为「默认/弱」密钥 —— 复用 settings 侧 validator，不复制清单。

    原理：构造一个「除密钥外全部合法」的**生产环境** `Settings` 探针；
    `settings.py` 的 `validate_jwt_secret_key` 在生产环境会拒绝
    （a）已登记的默认弱密钥（`settings.py:218-222`）
    （b）空值 / 少于 32 字符（`settings.py:254-256`）。
    仅当 ValidationError 落在 `jwt_secret_key` 字段上时才判为弱密钥
    ⇒ 其他字段（如 LOG_LEVEL）的校验失败不会造成误判。

    注：本函数是「第二道防线」自检的判据；第一道防线是 `Settings` 构造时的同一个
    validator（弱密钥根本进不了生产运行态）。
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # 探针构造会触发 pydantic 的告警，这里静音
        try:
            Settings(
                _env_file=None,
                environment="production",
                jwt_secret_key=value or "",
                allowed_origins="",
                cors_origins="",
            )
        except ValidationError as exc:
            return any(
                err.get("loc") and err["loc"][0] == "jwt_secret_key"
                for err in exc.errors()
            )
    return False



class SecurityChecker:
    """安全配置检查器"""
    
    def __init__(self):
        self.issues: List[Tuple[str, str, str]] = []  # (级别, 项目, 描述)
        self.warnings: List[Tuple[str, str]] = []  # (项目, 描述)
        self.passed: List[str] = []  # 通过的检查项
        
    def check_all(self) -> bool:
        """运行所有检查"""
        settings = get_settings()
        
        print("[*] 开始安全配置检查...\n")
        
        # 检查环境类型
        self._check_environment(settings)
        
        # 检查 JWT 配置
        self._check_jwt_config(settings)
        
        # 检查密钥配置
        self._check_secret_keys(settings)
        
        # 检查数据库配置
        self._check_database_config(settings)
        
        # 检查 Redis 配置
        self._check_redis_config(settings)
        
        # 检查 CORS 配置
        self._check_cors_config(settings)
        
        # 检查调试模式
        self._check_debug_mode(settings)
        
        # 打印结果
        self._print_results()
        
        return len(self.issues) == 0
    
    def _check_environment(self, settings):
        """检查环境配置"""
        env = settings.environment.lower()
        
        if env == 'production':
            self.passed.append("环境类型: 生产环境")
        elif env == 'development':
            self.warnings.append(("环境类型", "当前为开发环境，确保不在生产部署"))
        else:
            self.passed.append(f"环境类型: {env}")
    
    def _check_jwt_config(self, settings):
        """检查 JWT 配置"""
        # 默认不安全的密钥列表
        insecure_keys = [
            "dev-only-insecure-key-change-me",
            "change-me",
            "secret",
            "your-secret-key-here",
            "your_production_jwt_secret_key_here",
        ]
        
        jwt_key = settings.jwt_secret_key
        
        # 检查是否使用默认密钥
        if jwt_key in insecure_keys:
            if settings.is_production:
                self.issues.append((
                    "[CRITICAL]",
                    "JWT_SECRET_KEY",
                    "生产环境使用默认密钥！这会导致严重安全风险"
                ))
            else:
                self.warnings.append((
                    "JWT_SECRET_KEY",
                    "使用默认密钥，生产部署前必须更换"
                ))
        elif len(jwt_key) < 32:
            self.warnings.append((
                "JWT_SECRET_KEY",
                f"密钥长度仅 {len(jwt_key)} 字符，建议至少 32 字符"
            ))
        else:
            self.passed.append("JWT_SECRET_KEY: 密钥强度符合要求")
        
        # 检查 JWT 算法
        if settings.jwt_algorithm != "HS256":
            self.warnings.append((
                "JWT_ALGORITHM",
                f"使用 {settings.jwt_algorithm} 算法，建议使用 HS256"
            ))
        else:
            self.passed.append("JWT_ALGORITHM: HS256")
        
        # 检查过期时间
        if settings.jwt_access_token_expire_minutes > 1440:
            self.warnings.append((
                "JWT 过期时间",
                f"{settings.jwt_access_token_expire_minutes} 分钟（>{24}小时），建议不超过 24 小时"
            ))
        else:
            self.passed.append(f"JWT 过期时间: {settings.jwt_access_token_expire_minutes} 分钟")
    
    def _check_secret_keys(self, settings):
        """检查应用密钥（应用主密钥 + 加密密钥）。

        ⛔ 应用主密钥就是 `Settings.jwt_secret_key`：`Settings` 没有独立的
        `secret_key` 字段（`extra="ignore"` ⇒ 环境变量 `SECRET_KEY` 也不会成为属性）。
        历史实现读 `getattr(settings, 'secret_key', '')` ⇒ 恒得 `''` ⇒ 自检永不触发；
        现在显式读真实字段（`_read_jwt_secret_key`，字段缺失即报错）。
        """
        # 应用主密钥：显式读取（⛔ 不得静默回落空串）
        secret_key = _read_jwt_secret_key(settings)

        # 弱密钥判据复用 settings 侧 validator（同一份清单，不再维护第二份）
        if _is_insecure_secret(secret_key):
            if settings.is_production:
                self.issues.append((
                    "[CRITICAL]",
                    "SECRET_KEY",
                    "生产环境使用默认密钥！"
                ))
            else:
                self.warnings.append((
                    "SECRET_KEY",
                    "使用默认密钥，生产部署前必须更换"
                ))
        elif len(secret_key) < 32:
            self.warnings.append((
                "SECRET_KEY",
                f"密钥长度仅 {len(secret_key)} 字符，建议至少 32 字符"
            ))
        else:
            self.passed.append("SECRET_KEY: 密钥强度符合要求")

        # 检查 ENCRYPTION_MASTER_KEY
        encryption_key = settings.encryption_key
        if encryption_key:
            if _is_insecure_secret(encryption_key):
                self.warnings.append((
                    "ENCRYPTION_MASTER_KEY",
                    "加密密钥强度不足或使用默认值"
                ))
            else:
                self.passed.append("ENCRYPTION_MASTER_KEY: 已配置")
        else:
            self.warnings.append((
                "ENCRYPTION_MASTER_KEY",
                "未配置加密密钥，无法安全存储 API 密钥"
            ))
    
    def _check_database_config(self, settings):
        """检查数据库配置"""
        db_type = settings.database_type.lower()
        
        if settings.is_production:
            if db_type == 'sqlite':
                self.warnings.append((
                    "数据库类型",
                    "生产环境使用 SQLite，建议使用 PostgreSQL"
                ))
            else:
                self.passed.append(f"数据库类型: {db_type.upper()}")
            
            # 检查数据库 URL 是否包含明显的默认值
            if hasattr(settings, 'database_url'):
                db_url = settings.database_url
                if 'username:password' in db_url or 'localhost' in db_url:
                    self.warnings.append((
                        "数据库连接",
                        "数据库 URL 可能包含默认配置"
                    ))
        else:
            self.passed.append(f"数据库类型: {db_type.upper()} (开发环境)")
    
    def _check_redis_config(self, settings):
        """检查 Redis 配置"""
        redis_enabled = getattr(settings, 'redis_enabled', False)
        
        if settings.is_production and not redis_enabled:
            self.warnings.append((
                "Redis",
                "生产环境未启用 Redis，限流和缓存功能将不可用"
            ))
        elif redis_enabled:
            self.passed.append("Redis: 已启用")
            
            # 检查 Redis 密码
            redis_password = getattr(settings, 'redis_password', None)
            if not redis_password:
                self.warnings.append((
                    "Redis 密码",
                    "未设置 Redis 密码，建议生产环境配置密码"
                ))
        else:
            self.passed.append("Redis: 未启用 (开发环境可选)")
    
    def _check_cors_config(self, settings):
        """检查 CORS 配置"""
        cors_origins = settings.cors_origins_list
        
        if settings.is_production:
            if "*" in cors_origins:
                self.issues.append((
                    "[WARNING]",
                    "CORS 配置",
                    "生产环境允许所有来源（*），存在安全风险"
                ))
            elif not cors_origins:
                self.warnings.append((
                    "CORS 配置",
                    "未配置允许的来源"
                ))
            else:
                self.passed.append(f"CORS 配置: {len(cors_origins)} 个允许的来源")
        else:
            self.passed.append("CORS 配置: 开发环境")
    
    def _check_debug_mode(self, settings):
        """检查调试模式"""
        if hasattr(settings, 'debug'):
            if settings.is_production and settings.debug:
                self.issues.append((
                    "[WARNING]",
                    "调试模式",
                    "生产环境启用了调试模式，会暴露敏感信息"
                ))
            elif settings.debug:
                self.passed.append("调试模式: 已启用 (开发环境)")
            else:
                self.passed.append("调试模式: 已禁用")
    
    def _print_results(self):
        """打印检查结果"""
        print("\n" + "=" * 70)
        print("[REPORT] 安全配置检查报告")
        print("=" * 70 + "\n")
        
        # 打印严重问题
        if self.issues:
            print("[X] 严重问题：")
            for level, item, desc in self.issues:
                print(f"  {level} {item}")
                print(f"      {desc}\n")
        
        # 打印警告
        if self.warnings:
            print("[!] 警告项：")
            for item, desc in self.warnings:
                print(f"  - {item}")
                print(f"      {desc}\n")
        
        # 打印通过项
        if self.passed:
            print("[OK] 通过检查：")
            for item in self.passed:
                print(f"  + {item}")
            print()
        
        # 总结
        print("=" * 70)
        total = len(self.issues) + len(self.warnings) + len(self.passed)
        print(f"总计检查项: {total}")
        print(f"[OK] 通过: {len(self.passed)}")
        print(f"[!] 警告: {len(self.warnings)}")
        print(f"[X] 问题: {len(self.issues)}")
        print("=" * 70 + "\n")
        
        # 给出建议
        if self.issues:
            print("[CRITICAL] 发现严重安全问题！请立即修复后再部署到生产环境。\n")
            print("修复建议：")
            print("1. 生成强密钥：python -c \"import secrets; print(secrets.token_urlsafe(32))\"")
            print("2. 设置环境变量或更新 .env 文件")
            print("3. 重新运行此检查脚本验证\n")
        elif self.warnings:
            print("[!] 发现一些需要注意的配置项，建议在生产部署前修复。\n")
        else:
            print("[SUCCESS] 所有安全检查通过！配置符合最佳实践。\n")


def main():
    """主函数"""
    try:
        checker = SecurityChecker()
        success = checker.check_all()
        
        # 返回退出码
        sys.exit(0 if success else 1)
        
    except Exception as e:
        print(f"\n[ERROR] 检查过程中出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(2)


if __name__ == "__main__":
    main()
