"""
JWT 认证单元测试

测试真实认证 API：
- backend.middleware.auth_middleware: get_current_user / get_current_user_optional / require_admin
- backend.routers.auth: create_access_token / hash_password / verify_password
"""
import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from datetime import datetime, timedelta
import jwt

# 导入真实认证模块
from backend.routers.auth import create_access_token, hash_password, verify_password
from backend.core.settings import settings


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
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        assert payload["sub"] == "123"
        assert payload["username"] == "testuser"
        assert "exp" in payload

    def test_create_token_default_expiration(self):
        """测试默认过期时间"""
        data = {"sub": "123"}
        token = create_access_token(data)

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        # 验证包含过期时间字段
        assert "exp" in payload

        # 验证过期时间是未来的时间
        exp_time = datetime.utcfromtimestamp(payload["exp"])
        now = datetime.utcnow()

        assert exp_time > now  # 过期时间应该在未来

    def test_create_token_expired(self):
        """测试创建已过期的 Token"""
        data = {"sub": "123"}
        expires_delta = timedelta(seconds=-1)  # 已过期
        token = create_access_token(data, expires_delta)

        # 验证 Token 格式正确
        assert isinstance(token, str)

        # 解码应该抛出 ExpiredSignatureError
        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm]
            )

    def test_create_token_invalid_signature(self):
        """测试伪造签名的 Token"""
        data = {"sub": "123"}
        token = create_access_token(data)

        # 使用错误的密钥解码应该抛出 InvalidSignatureError
        with pytest.raises(jwt.InvalidSignatureError):
            jwt.decode(
                token,
                "wrong_secret_key",
                algorithms=[settings.jwt_algorithm]
            )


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

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )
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

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )
        assert len(payload["data"]) == 1000

    def test_token_with_none_values(self):
        """测试包含 None 值"""
        data = {
            "sub": "123",
            "username": "testuser",
            "optional_field": None
        }
        token = create_access_token(data)

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )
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
        """测试超长密码（bcrypt 限制 72 字节）"""
        password = "a" * 72  # bcrypt 最大支持 72 字节
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_password_near_limit(self):
        """测试接近 bcrypt 限制的密码"""
        password = "a" * 70  # 接近 72 字节限制
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_password_with_spaces(self):
        """测试包含空格的密码"""
        password = "password with spaces"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True
        assert verify_password("passwordwithspaces", hashed) is False

    def test_password_legacy_sha256(self):
        """测试向后兼容的简单哈希验证"""
        # 模拟旧系统的 SHA256 哈希
        import hashlib
        password = "legacy_password"
        legacy_hash = hashlib.sha256(password.encode()).hexdigest()

        # verify_password 应该能验证这种旧格式
        assert verify_password(password, legacy_hash) is True


# ==================== 认证中间件集成测试 ====================

class TestAuthMiddlewareIntegration:
    """测试认证中间件与 Token 的集成"""

    def test_full_auth_flow(self):
        """测试完整认证流程：注册 -> 登录 -> Token 验证"""
        # 1. 创建用户并哈希密码
        password = "test_password_123"
        hashed = hash_password(password)

        # 2. 验证密码
        assert verify_password(password, hashed) is True

        # 3. 创建 Token
        user_data = {"sub": "1", "username": "testuser"}
        token = create_access_token(user_data)

        # 4. 验证 Token
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )

        assert payload["sub"] == "1"
        assert payload["username"] == "testuser"
        assert "exp" in payload

    @pytest.mark.asyncio
    async def test_get_current_user_with_valid_token(self):
        """测试 get_current_user 对有效 Token 的处理"""
        from backend.middleware.auth_middleware import get_current_user
        from fastapi.security import HTTPAuthorizationCredentials

        # 创建有效 Token
        token = create_access_token({"sub": "1", "username": "testuser"})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        # Mock 数据库返回
        mock_user = {
            "id": 1,
            "username": "testuser",
            "email": "test@example.com",
            "is_admin": "false"
        }

        with patch.object(
            __import__("backend.core.database_config", fromlist=["db_manager"]).db_manager,
            "execute_query",
            return_value=[mock_user]
        ):
            user = await get_current_user(credentials)

            assert user["id"] == 1
            assert user["username"] == "testuser"
            assert user["role"] == "user"
            assert "read" in user["permissions"]

    @pytest.mark.asyncio
    async def test_require_admin_rejects_regular_user(self):
        """测试 require_admin 拒绝普通用户"""
        from backend.middleware.auth_middleware import require_admin
        from fastapi import HTTPException

        regular_user = {
            "id": 1,
            "username": "user",
            "email": "user@example.com",
            "role": "user",
            "permissions": ["read", "write"]
        }

        with pytest.raises(HTTPException) as exc_info:
            await require_admin(regular_user)

        assert exc_info.value.status_code == 403
        assert "管理员权限" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_admin_allows_admin(self):
        """测试 require_admin 允许管理员"""
        from backend.middleware.auth_middleware import require_admin

        admin_user = {
            "id": 1,
            "username": "admin",
            "email": "admin@example.com",
            "role": "admin",
            "permissions": ["read", "write", "admin"]
        }

        result = await require_admin(admin_user)
        assert result["role"] == "admin"


# =============================================================================
# C1 端到端回归（§198/§199 派单）：require_admin 依赖解析缺陷
# 旧单测直接 await require_admin(dict) 绕过 FastAPI 依赖解析 → 未发现
# class-body Depends(get_current_user) 返回 coroutine → AttributeError → 500。
# 修复（a7bba215 移出类体）后必须走 TestClient 打真实端点，断言状态码。
# =============================================================================

class TestRequireAdminE2E:
    """require_admin 端到端回归：匿名 401 / 普通 403 / admin 200（⛔ 非 500）

    ⚠️ 用最小端点（只挂 require_admin）而非真实 /admin/users——后者含业务
    DB 查询，全量环境 DB 状态不同会 500（与守卫无关）；目标是验证守卫依赖
    解析本身。

    ⚠️ 鉴别力边界（§228 判据订正）：下面三条状态码用例在「C1 缺陷形态」
    （require_admin 退回 class body 且 Depends 引用同类 staticmethod）下
    依然全绿（假绿）——①匿名用例在 get_current_user 抛 401 前就短路；
    ②③用例用 dependency_overrides 短路整条依赖链，守卫拿到的是 dict，
    永远走不到「依赖对象是 coroutine/描述符」路径 ⇒ 状态码断言对本缺陷
    零鉴别力。有鉴别力的断言 = test_require_admin_dependency_is_coroutine_function
    （直接检查最终装配点的依赖对象身份，缺陷形态下必红）。

    ⚠️ admin → 200 用例在【真实】/admin/users 端点实测是 500（业务序列化
    'str' object has no attribute 'isoformat'，dev DB 配额日期字段格式，
    与守卫无关）——本用例用最小端点 + override 隔离，断言的是「守卫放行
    admin」语义，非真实端点业务行为。
    """

    def _make_app(self):
        from fastapi import Depends, FastAPI
        from backend.middleware.auth_middleware import require_admin

        app = FastAPI()

        @app.get("/_test_admin_guard")
        async def _guard_only(current_user: dict = Depends(require_admin)):
            return {"ok": True, "user": current_user["id"]}

        return app

    def test_require_admin_dependency_is_coroutine_function(self):
        """判据 A（§228）：require_admin 的依赖对象必须是 coroutine 函数

        C1 根因 = class body 内 `Depends(get_current_user)` 取到 staticmethod
        描述符对象 → FastAPI 当同步 callable 调 → 不 await → coroutine 对象
        作为 current_user 入参 → `.get()` AttributeError → 500。修复
        （a7bba215 模块级化）后，require_admin 的 Depends 引用模块级
        get_current_user（AuthMiddleware.get_current_user 绑定函数）。

        判据直接检查【最终装配点】的依赖对象身份：真缺陷形态下
        dep.dependency 是 <staticmethod(...)> → iscoroutinefunction == False
        → 本断言报红。三变体对照已由编排方实测（§228）：A 描述符红 /
        B 模块引用绿 / C 修复形态绿。
        """
        import inspect
        from backend.middleware import auth_middleware as am

        dep = inspect.signature(am.require_admin).parameters["current_user"].default
        call = getattr(dep, "dependency", None)
        assert call is not None, "守卫没有依赖"
        assert inspect.iscoroutinefunction(call), (
            f"依赖对象不是 coroutine 函数：{call!r}"
        )

    def test_anon_gets_401_not_500(self):
        """匿名 → 401（守卫 fail-closed；修复前是 500: coroutine AttributeError）"""
        from fastapi.testclient import TestClient

        client = TestClient(self._make_app(), raise_server_exceptions=False)
        r = client.get("/_test_admin_guard")
        assert r.status_code == 401, f"匿名应 401，实际 {r.status_code}"

    def test_regular_user_gets_403(self):
        """普通用户 → 403（守卫语义：非 admin 拒绝）"""
        from fastapi.testclient import TestClient
        from backend.middleware.auth_middleware import get_current_user

        app = self._make_app()
        app.dependency_overrides[get_current_user] = lambda: {
            "id": 2, "username": "regular", "role": "user", "permissions": ["read"],
        }
        client = TestClient(app, raise_server_exceptions=False)
        r = client.get("/_test_admin_guard")
        assert r.status_code == 403, f"普通用户应 403，实际 {r.status_code}"

    def test_admin_gets_200(self):
        """admin → 200（守卫放行；不进业务代码，无 DB 依赖）"""
        from fastapi.testclient import TestClient
        from backend.middleware.auth_middleware import get_current_user

        app = self._make_app()
        app.dependency_overrides[get_current_user] = lambda: {
            "id": 1, "username": "admin", "role": "admin", "permissions": ["read", "admin"],
        }
        client = TestClient(app, raise_server_exceptions=False)
        r = client.get("/_test_admin_guard")
        assert r.status_code == 200, f"admin 应 200，实际 {r.status_code}"
