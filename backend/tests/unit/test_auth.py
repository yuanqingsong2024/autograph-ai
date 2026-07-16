"""
JWT 认证单元测试

测试 JWT Token 的生成、验证、过期处理和认证流程

NOTE: 本文件为 stale 测试，针对一套从未落地的旧认证 API 编写
（CurrentUser / decode_token / get_current_admin_user / get_user_id / backend.core.security
均不存在）。当前真实认证 API 见 backend/middleware/auth_middleware.py
（get_current_user / get_current_user_optional / require_admin）与 backend/routers/auth.py。
TODO(M3): 按真实 API 重写本测试。
"""
import pytest

# 模块级跳过：旧测试整体失效，待 M3 按真实认证 API 重写
pytest.skip(
    "stale 测试：针对未落地的旧认证 API，待 M3 按真实 API 重写",
    allow_module_level=True,
)
from unittest.mock import MagicMock, patch, AsyncMock
from datetime import datetime, timedelta
import jwt
from fastapi import HTTPException

# 导入认证相关模块
from backend.core.auth_middleware import (
    CurrentUser,
    decode_token,
    get_current_user,
    get_current_user_optional,
    get_current_admin_user,
    get_user_id
)
from backend.core.security import verify_token
from backend.routers.auth import (
    create_access_token,
    hash_password,
    verify_password
)


# ==================== CurrentUser 类测试 ====================

class TestCurrentUser:
    """测试 CurrentUser 类"""
    
    def test_init(self):
        """测试初始化"""
        user = CurrentUser(
            user_id=1,
            username="testuser",
            email="test@example.com",
            role="user",
            permissions=["read", "write"]
        )
        
        assert user.id == 1
        assert user.user_id == 1  # 兼容性别名
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.role == "user"
        assert user.permissions == ["read", "write"]
    
    def test_init_default_permissions(self):
        """测试默认权限"""
        user = CurrentUser(
            user_id=1,
            username="testuser",
            email="test@example.com"
        )
        
        assert user.permissions == ["read", "write"]
    
    def test_is_admin_true(self):
        """测试管理员判断 - 是管理员"""
        user = CurrentUser(
            user_id=1,
            username="admin",
            email="admin@example.com",
            role="admin"
        )
        
        assert user.is_admin() is True
    
    def test_is_admin_false(self):
        """测试管理员判断 - 不是管理员"""
        user = CurrentUser(
            user_id=2,
            username="user",
            email="user@example.com",
            role="user"
        )
        
        assert user.is_admin() is False
    
    def test_has_permission_true(self):
        """测试权限检查 - 有权限"""
        user = CurrentUser(
            user_id=1,
            username="testuser",
            email="test@example.com",
            permissions=["read", "write", "delete"]
        )
        
        assert user.has_permission("read") is True
        assert user.has_permission("write") is True
        assert user.has_permission("delete") is True
    
    def test_has_permission_false(self):
        """测试权限检查 - 无权限"""
        user = CurrentUser(
            user_id=1,
            username="testuser",
            email="test@example.com",
            permissions=["read"]
        )
        
        assert user.has_permission("write") is False
        assert user.has_permission("admin") is False
    
    def test_to_dict(self):
        """测试转换为字典"""
        user = CurrentUser(
            user_id=1,
            username="testuser",
            email="test@example.com",
            role="user",
            permissions=["read", "write"]
        )
        
        user_dict = user.to_dict()
        
        assert user_dict["id"] == 1
        assert user_dict["username"] == "testuser"
        assert user_dict["email"] == "test@example.com"
        assert user_dict["role"] == "user"
        assert user_dict["permissions"] == ["read", "write"]


# ==================== Token 创建测试 ====================

class TestCreateAccessToken:
    """测试 Token 创建功能"""
    
    def test_create_token_basic(self):
        """测试基本 Token 创建"""
        data = {"sub": "123", "username": "testuser"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_create_token_with_expiration(self):
        """测试带过期时间的 Token"""
        data = {"sub": "123", "username": "testuser"}
        expires_delta = timedelta(minutes=30)
        token = create_access_token(data, expires_delta)
        
        # 解码验证
        from backend.core.settings import settings
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        
        assert payload["sub"] == "123"
        assert payload["username"] == "testuser"
        assert "exp" in payload
    
    def test_create_token_default_expiration(self):
        """测试默认过期时间"""
        data = {"sub": "123"}
        token = create_access_token(data)
        
        from backend.core.settings import settings
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        
        # 验证包含过期时间字段
        assert "exp" in payload
        
        # 验证过期时间是未来的时间
        exp_time = datetime.fromtimestamp(payload["exp"])
        now = datetime.utcnow()
        
        assert exp_time > now  # 过期时间应该在未来


# ==================== Token 解码测试 ====================

class TestDecodeToken:
    """测试 Token 解码功能"""
    
    def test_decode_valid_token(self):
        """测试解码有效 Token"""
        # 创建 Token
        data = {"sub": "123", "username": "testuser"}
        token = create_access_token(data)
        
        # 解码
        payload = decode_token(token)
        
        assert payload["sub"] == "123"
        assert payload["username"] == "testuser"
    
    def test_decode_expired_token(self):
        """测试解码过期 Token"""
        # 创建已过期的 Token
        data = {"sub": "123", "username": "testuser"}
        expires_delta = timedelta(seconds=-1)  # 已过期
        token = create_access_token(data, expires_delta)
        
        # 解码应该抛出异常
        with pytest.raises(HTTPException) as exc_info:
            decode_token(token)
        
        assert exc_info.value.status_code == 401
        assert "过期" in exc_info.value.detail
    
    def test_decode_invalid_token(self):
        """测试解码无效 Token"""
        invalid_token = "invalid.token.string"
        
        with pytest.raises(HTTPException) as exc_info:
            decode_token(invalid_token)
        
        assert exc_info.value.status_code == 401
        assert "无效" in exc_info.value.detail


# ==================== Token 验证测试 ====================

class TestVerifyToken:
    """测试 security 模块的 Token 验证"""
    
    def test_verify_valid_token(self):
        """测试验证有效 Token"""
        data = {"sub": "123", "username": "testuser"}
        token = create_access_token(data)
        
        payload = verify_token(token)
        
        assert payload["sub"] == "123"
        assert payload["username"] == "testuser"
    
    def test_verify_expired_token(self):
        """测试验证过期 Token"""
        data = {"sub": "123"}
        expires_delta = timedelta(seconds=-1)
        token = create_access_token(data, expires_delta)
        
        with pytest.raises(ValueError, match="Invalid or expired token"):
            verify_token(token)
    
    def test_verify_invalid_token(self):
        """测试验证无效 Token"""
        with pytest.raises(ValueError, match="Invalid or expired token"):
            verify_token("invalid_token")


# ==================== 密码哈希测试 ====================

class TestPasswordHashing:
    """测试密码哈希功能"""
    
    def test_hash_password(self):
        """测试密码哈希"""
        password = "SecurePassword123"
        hashed = hash_password(password)
        
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert hashed != password  # 哈希后应该不同
    
    def test_hash_password_different_each_time(self):
        """测试每次哈希结果不同（因为 salt）"""
        password = "SecurePassword123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        # 由于 salt 不同，每次哈希结果应该不同
        assert hash1 != hash2
    
    def test_verify_password_correct(self):
        """测试验证正确密码"""
        password = "SecurePassword123"
        hashed = hash_password(password)
        
        result = verify_password(password, hashed)
        assert result is True
    
    def test_verify_password_incorrect(self):
        """测试验证错误密码"""
        password = "SecurePassword123"
        wrong_password = "WrongPassword456"
        hashed = hash_password(password)
        
        result = verify_password(wrong_password, hashed)
        assert result is False
    
    def test_verify_password_empty(self):
        """测试验证空密码"""
        password = "SecurePassword123"
        hashed = hash_password(password)
        
        result = verify_password("", hashed)
        assert result is False


# ==================== 认证依赖注入测试 ====================

class TestAuthDependencies:
    """测试认证依赖注入函数"""
    
    @pytest.mark.asyncio
    async def test_get_current_user_no_credentials(self):
        """测试无凭证的情况"""
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(None)
        
        assert exc_info.value.status_code == 401
        assert "未提供认证凭证" in exc_info.value.detail
    
    @pytest.mark.asyncio
    async def test_get_current_user_optional_no_credentials(self):
        """测试可选认证无凭证"""
        result = await get_current_user_optional(None)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_current_admin_user_not_admin(self):
        """测试非管理员访问管理员接口"""
        regular_user = CurrentUser(
            user_id=1,
            username="user",
            email="user@example.com",
            role="user"
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_admin_user(regular_user)
        
        assert exc_info.value.status_code == 403
        assert "管理员权限" in exc_info.value.detail
    
    @pytest.mark.asyncio
    async def test_get_current_admin_user_is_admin(self):
        """测试管理员访问管理员接口"""
        admin_user = CurrentUser(
            user_id=1,
            username="admin",
            email="admin@example.com",
            role="admin"
        )
        
        result = await get_current_admin_user(admin_user)
        assert result == admin_user
        assert result.is_admin() is True
    
    def test_get_user_id(self):
        """测试获取用户 ID"""
        user = CurrentUser(
            user_id=123,
            username="testuser",
            email="test@example.com"
        )
        
        user_id = get_user_id(user)
        assert user_id == 123


# ==================== Token 边界测试 ====================

class TestTokenEdgeCases:
    """测试 Token 的边界情况"""
    
    def test_token_with_special_characters(self):
        """测试包含特殊字符的数据"""
        data = {
            "sub": "123",
            "username": "user@example.com",
            "special": "特殊字符测试"
        }
        token = create_access_token(data)
        
        payload = decode_token(token)
        assert payload["sub"] == "123"
        assert payload["special"] == "特殊字符测试"
    
    def test_token_with_large_payload(self):
        """测试大数据载荷"""
        data = {
            "sub": "123",
            "username": "testuser",
            "data": "x" * 1000  # 1000 个字符
        }
        token = create_access_token(data)
        
        payload = decode_token(token)
        assert len(payload["data"]) == 1000
    
    def test_token_with_none_values(self):
        """测试包含 None 值"""
        data = {
            "sub": "123",
            "username": "testuser",
            "optional_field": None
        }
        token = create_access_token(data)
        
        payload = decode_token(token)
        assert payload["optional_field"] is None


# ==================== 密码验证边界测试 ====================

class TestPasswordEdgeCases:
    """测试密码验证的边界情况"""
    
    def test_password_with_unicode(self):
        """测试 Unicode 字符密码"""
        password = "密码123!@#"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
        assert verify_password("错误密码", hashed) is False
    
    def test_password_very_long(self):
        """测试超长密码"""
        password = "a" * 200
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
    
    def test_password_with_spaces(self):
        """测试包含空格的密码"""
        password = "password with spaces"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
        assert verify_password("passwordwithspaces", hashed) is False
