"""
pytest 共享 fixtures

提供测试中常用的 fixtures，如测试客户端、数据库会话等。
"""

import pytest
import sys
import os

# =============================================================================
# Mock limiter - 必须在导入使用 limiter 的模块之前执行
# =============================================================================

class MockLimiter:
    """Mock 限流器，始终返回成功"""
    def limit(self, *args, **kwargs):
        def decorator(func):
            return func
        return decorator

sys.modules['backend.core.limiter'] = type(sys)('backend.core.limiter')
sys.modules['backend.core.limiter'].limiter = MockLimiter()


# 添加项目根目录与 backend 目录到 Python 路径
# - BACKEND_DIR：使 `from core.xxx` / `from services.xxx` 可解析
# - PROJECT_ROOT：使 `from backend.xxx` 命名空间包可解析（backend/ 无 __init__.py）
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
for _p in (_BACKEND_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def app():
    """创建 FastAPI 应用实例"""
    from backend.main import app as fastapi_app
    return fastapi_app


@pytest.fixture(scope="session")
def client(app):
    """
    创建测试客户端
    
    使用 session scope 以提高测试效率
    """
    return TestClient(app)


@pytest.fixture
def mock_user():
    """默认 mock 用户数据（可被各测试覆盖）"""
    return {"id": 1, "role": "admin", "tenant_id": 1, "username": "test_user"}


@pytest.fixture(autouse=True)
def reset_quota_engine():
    """每个测试后重置配额引擎，避免测试间状态污染"""
    from backend.services.quota_engine import reset_quota_engine_for_tests
    reset_quota_engine_for_tests()
    yield
    reset_quota_engine_for_tests()


@pytest.fixture(autouse=True)
def setup_test_user(app, mock_user):
    """
    自动为每个测试设置 mock 用户认证
    
    使用 autouse=True 确保每个测试都自动设置 mock 用户。
    """
    from backend.middleware.auth_middleware import get_current_user
    
    async def default_override():
        return mock_user
    
    app.dependency_overrides[get_current_user] = default_override
    yield


@pytest.fixture(scope="function")
def db_session():
    """
    创建独立的数据库会话
    
    每个测试函数使用独立的会话，测试结束后回滚
    """
    from backend.core.database import SessionLocal
    
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def sample_user_data():
    """示例用户数据"""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpassword123"
    }


@pytest.fixture
def sample_collection_data():
    """示例数据采集请求"""
    return {
        "platforms": ["weibo"],
        "keywords": ["测试关键词"],
        "max_count": 10,
        "source_type": "auto"
    }


@pytest.fixture
def auth_headers(client, sample_user_data):
    """
    获取认证头

    注意：这是一个简化的实现，实际测试中可能需要模拟登录
    """
    # 返回带有测试 token 的 headers
    # 实际实现中应该通过登录获取真实 token
    return {"Authorization": "Bearer test_token"}


@pytest.fixture
def test_user_token():
    """测试用户 token（用户1）"""
    return "test_token_user_1"


@pytest.fixture
def second_user_token():
    """第二个测试用户 token（用户2，用于跨用户测试）"""
    return "test_token_user_2"


@pytest.fixture
def sample_track_id(client, test_user_token):
    """
    创建示例追踪记录并返回其 ID

    用于 verify 接口测试。需要手动创建因为没有现成 fixture。
    """
    resp = client.post(
        "/api/v1/citation/track",
        json={
            "content_title": "Test Content",
            "content": "Test content for verify",
            "keywords": ["test"],
            "platforms": ["doubao"],
        },
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    # 如果成功创建，返回第一个 track 的 id
    if resp.status_code == 200:
        data = resp.json()
        if data.get("success") and data.get("data", {}).get("tracks"):
            return data["data"]["tracks"][0]["id"]
    # 降级：返回 1（假设测试数据库有数据）
    return 1
