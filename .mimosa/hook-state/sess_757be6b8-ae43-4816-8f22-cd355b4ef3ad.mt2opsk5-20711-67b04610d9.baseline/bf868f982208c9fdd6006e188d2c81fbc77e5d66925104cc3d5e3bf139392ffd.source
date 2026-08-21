#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 JWT 安全配置验证

验证 settings.py 中的 JWT 密钥安全策略
"""

import pytest
import os
import warnings
from pydantic import ValidationError


class TestJWTSecurityValidation:
    """测试 JWT 密钥安全验证"""
    
    def test_development_allows_default_key_with_warning(self, monkeypatch):
        """开发环境允许使用默认密钥（但有警告）"""
        # 设置环境为开发模式
        monkeypatch.setenv("ENVIRONMENT", "development")
        monkeypatch.setenv("JWT_SECRET_KEY", "dev-only-insecure-key-change-me")
        
        # 应该发出警告但不抛出异常
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            from core.settings import Settings
            settings = Settings()
            
            # 验证设置成功
            assert settings.jwt_secret_key == "dev-only-insecure-key-change-me"
            assert settings.environment == "development"
            
            # 验证发出了JWT相关的警告（检查关键字而非完整消息）
            assert len(w) > 0
            warning_messages = [str(warning.message) for warning in w]
            assert any("JWT" in msg or "secret" in msg.lower() for msg in warning_messages)
    
    def test_production_rejects_default_key(self, monkeypatch):
        """生产环境拒绝使用默认密钥"""
        # 设置环境为生产模式
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "dev-only-insecure-key-change-me")
        
        # 应该抛出 ValidationError
        with pytest.raises(ValidationError) as exc_info:
            from core.settings import Settings
            settings = Settings()
        
        # 验证错误信息
        error_msg = str(exc_info.value)
        assert "生产环境禁止使用默认" in error_msg or "JWT_SECRET_KEY" in error_msg
    
    def test_production_accepts_strong_key(self, monkeypatch):
        """生产环境接受强密钥"""
        # 设置环境为生产模式
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "very-strong-random-key-with-at-least-32-characters-12345")
        
        # 应该成功创建设置
        from core.settings import Settings
        settings = Settings()
        
        assert settings.environment == "production"
        assert settings.jwt_secret_key == "very-strong-random-key-with-at-least-32-characters-12345"
    
    def test_production_warns_about_short_key(self, monkeypatch):
        """生产环境对短密钥发出警告"""
        # 设置环境为生产模式
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", "short-key-only-20ch")  # 仅20字符
        
        # 应该发出警告但不抛出异常
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            from core.settings import Settings
            settings = Settings()
            
            # 验证设置成功
            assert settings.jwt_secret_key == "short-key-only-20ch"
            
            # 验证发出了长度警告
            assert len(w) > 0
            warning_messages = [str(warning.message) for warning in w]
            assert any("长度" in msg or "32 字符" in msg for msg in warning_messages)
    
    def test_testing_environment_allows_default_key(self, monkeypatch):
        """测试环境允许使用默认密钥"""
        # 设置环境为测试模式
        monkeypatch.setenv("ENVIRONMENT", "testing")
        monkeypatch.setenv("JWT_SECRET_KEY", "dev-only-insecure-key-change-me")
        
        # 应该成功创建设置（可能有警告）
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            from core.settings import Settings
            settings = Settings()
            
            assert settings.environment == "testing"
            assert settings.jwt_secret_key == "dev-only-insecure-key-change-me"
    
    def test_all_insecure_defaults_detected(self, monkeypatch):
        """验证所有不安全的默认值都被检测"""
        insecure_keys = [
            'dev-only-insecure-key-change-me',
            'your-secret-key-here',
            'your_production_jwt_secret_key_here',
        ]
        
        monkeypatch.setenv("ENVIRONMENT", "production")
        
        for key in insecure_keys:
            monkeypatch.setenv("JWT_SECRET_KEY", key)
            
            with pytest.raises(ValidationError) as exc_info:
                from core.settings import Settings
                # 需要重新导入以重置单例
                import importlib
                import core.settings
                importlib.reload(core.settings)
                settings = core.settings.Settings()
            
            error_msg = str(exc_info.value)
            assert "生产环境禁止使用默认" in error_msg or "JWT_SECRET_KEY" in error_msg
