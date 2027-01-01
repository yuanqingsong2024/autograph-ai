#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容优化路由集成测试

覆盖真实认证、SEO 按次配额、历史列表/详情/删除、quota 查询与健康检查。
验证 ContentOptimizer 薄壳化后路由在引入认证与配额后契约保持稳定。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import content_optimization


class TestContentOptimizationRoutesIntegration:
    """内容优化路由集成测试"""

    @pytest.fixture
    def test_client(self, monkeypatch):
        """创建隔离测试客户端并 mock 内容优化器/认证/配额/usage tracker"""
        app = FastAPI()
        app.include_router(content_optimization.router)

        analyze_result = {
            "overall_score": 88,
            "overall_grade": "B",
            "seo": {"score": 90, "suggestions": []},
            "readability": {"score": 86, "issues": []},
            "sentiment": {"sentiment": "positive", "score": 0.8},
            "sensitive": {"has_sensitive": False, "count": 0},
            "suggestions": [{"type": "seo", "priority": "high", "message": "建议", "action": "动作"}],
            "summary": "内容质量良好（88分）",
        }

        optimize_result = {
            "success": True,
            "optimized_content": "[优化后]原文",
            "original_content": "原文",
            "optimization_type": "comprehensive",
            "tokens_used": 120,
            "model_used": "qwen-turbo",
            "cost": 0.01,
            "before_score": 70,
            "after_score": 88,
            "improvement": 18,
            "history_id": 7,
        }

        class MockOptimizer:
            async def analyze_content(self, content, title="", keywords=None):
                return analyze_result

            async def optimize_content(self, content, optimization_type="comprehensive",
                                       user_id=1, save_history=True):
                return optimize_result

            async def count_history(self, user_id):
                return 1

            async def get_history(self, user_id, limit=20, offset=0):
                return [
                    {
                        "id": 7,
                        "optimization_type": "comprehensive",
                        "before_score": 70,
                        "after_score": 88,
                        "improvement": 18,
                        "model_used": "qwen-turbo",
                        "tokens_used": 120,
                        "cost": 0.01,
                        "created_at": "2026-07-08T10:00:00",
                    }
                ]

            async def get_history_detail(self, user_id, history_id):
                if history_id == 7:
                    return {
                        "id": 7,
                        "original_content": "原文",
                        "optimized_content": "[优化后]原文",
                        "optimization_type": "comprehensive",
                        "before_score": 70,
                        "before_seo_score": 72,
                        "before_readability_score": 68,
                        "after_score": 88,
                        "after_seo_score": 90,
                        "after_readability_score": 86,
                        "improvement": 18,
                        "model_used": "qwen-turbo",
                        "tokens_used": 120,
                        "cost": 0.01,
                        "created_at": "2026-07-08T10:00:00",
                    }
                return None

            async def delete_history(self, user_id, history_id):
                return history_id == 7

        class MockQuotaManager:
            def __init__(self, allowed=True):
                self.allowed = allowed

            def check_and_consume_optimize(self, user_id):
                return self.allowed, {
                    "plan": "free",
                    "is_active": True,
                    "within_limit": self.allowed,
                    "daily": {"used": 1, "limit": 1, "remaining": 0},
                    "monthly": {"used": 1, "limit": 1, "remaining": 0},
                }

            def get_quota_status(self, user_id):
                return {
                    "plan": "free",
                    "is_active": True,
                    "within_limit": True,
                    "daily": {"used": 0, "limit": 1, "remaining": 1},
                    "monthly": {"used": 0, "limit": 1, "remaining": 1},
                }

        class MockUsageTracker:
            async def record_usage(self, **kwargs):
                return {
                    "id": 1,
                    "total_tokens": kwargs.get("prompt_tokens", 0) + kwargs.get("completion_tokens", 0),
                    "cost": kwargs.get("cost", 0.0),
                }

            async def check_quota(self, user_id):
                return {
                    "quota_enabled": False,
                    "within_limit": True,
                }

        async def mock_current_user():
            return {
                "id": 7,
                "username": "testuser",
                "email": "test@example.com",
                "role": "user",
                "permissions": ["read", "write"],
            }

        monkeypatch.setattr(content_optimization, "get_content_optimizer", lambda: MockOptimizer())
        monkeypatch.setattr(content_optimization, "get_quota_manager", lambda: MockQuotaManager())
        monkeypatch.setattr(content_optimization, "get_usage_tracker", lambda: MockUsageTracker())
        app.dependency_overrides[content_optimization.get_current_user] = mock_current_user

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.mark.asyncio
    async def test_analyze_success(self, test_client):
        """测试分析内容成功"""
        response = await test_client.post(
            "/api/v1/content-optimization/analyze",
            json={"content": "一段正文", "title": "标题", "keywords": ["关键词"]},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "内容分析成功"
        assert data["data"]["overall_score"] == 88
        assert data["data"]["overall_grade"] == "B"
        assert "seo" in data["data"]
        assert "readability" in data["data"]
        assert "sensitive" in data["data"]

    @pytest.mark.asyncio
    async def test_optimize_success(self, test_client):
        """测试优化内容成功，并返回 quota 快照"""
        response = await test_client.post(
            "/api/v1/content-optimization/optimize",
            json={"content": "原文", "optimization_type": "comprehensive"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "内容优化成功"
        assert data["data"]["optimized_content"] == "[优化后]原文"
        assert data["data"]["improvement"] == 18
        assert data["data"]["history_id"] == 7
        assert data["data"]["quota"]["plan"] == "free"

    @pytest.mark.asyncio
    async def test_optimize_quota_exhausted_returns_403(self, monkeypatch):
        """测试配额不足返回 403（生产 app 路径，契约口径）

        ⚠️ §46.8 纪律（@orchestrator 实跑定位）：原自建 FastAPI() 无 main.py handler
        注册 → PlanLimitExceededError（@backend AC-25 契约化后）落到 Exception 兜底 500。
        → 改为走**生产 app**（TestClient(m.app)），验证：路由抛契约异常 → 生产 handler
        （rfc7807_exception_handler 经 RFC7807ProblemDetails.from_error 读 AppException
        的 code/status_code/details）→ 403 PLAN_LIMIT_EXCEEDED + 7 键基线（403 档含 contact_sales）。

        注意：路由 `from services.seo_quota import get_quota_manager`（非 backend.services），
        → 需同时 patch services.seo_quota 与 content_optimization 两个名字。
        """
        from fastapi.testclient import TestClient

        import backend.main as m
        import backend.routers.content_optimization as co
        import services.seo_quota as sq

        async def mock_current_user():
            return {
                "id": 7,
                "username": "testuser",
                "email": "test@example.com",
                "role": "user",
                "permissions": ["read", "write"],
            }

        class MockQuotaManager:
            def check_and_consume_optimize(self, user_id):
                return False, {
                    "plan": "free",
                    "within_limit": False,
                    "daily": {"used": 1, "limit": 1, "remaining": 0},
                    "monthly": {"used": 1, "limit": 1, "remaining": 0},
                }

        # 双名 patch（路由 from services.seo_quota import get_quota_manager）
        monkeypatch.setattr(sq, "get_quota_manager", lambda: MockQuotaManager())
        monkeypatch.setattr(co, "get_quota_manager", lambda: MockQuotaManager())
        monkeypatch.setattr(co, "get_content_optimizer", lambda: object())
        m.app.dependency_overrides[co.get_current_user] = mock_current_user
        try:
            with TestClient(m.app, raise_server_exceptions=False) as client:
                response = client.post(
                    "/api/v1/content-optimization/optimize",
                    json={"content": "原文", "optimization_type": "comprehensive"},
                )
        finally:
            m.app.dependency_overrides.pop(co.get_current_user, None)

        # —— 契约口径断言（§46/AC-25）——
        assert response.status_code == 403, (
            f"配额不足应 403，实际 {response.status_code}"
        )
        body = response.json()
        # ⚠️ §62.8：禁 or 放宽——403 资源总量型 = RFC7807 形态，顶层 error_code 即契约
        # key（keys 里没有嵌套的 code；error.code 嵌套形态会被 or 放行 → 抓不到响应体形态缺陷）
        assert body.get("error_code") == "PLAN_LIMIT_EXCEEDED", (
            f"顶层 error_code 应为 PLAN_LIMIT_EXCEEDED：{body}"
        )
        #  形态分流断言（§66/§62.8）：403 = RFC7807 形态（有 detail + details + 顶层 data）；
        # 429 频次型 = 扁平（只有顶层 data、无 detail）——两形态并存是合法契约
        assert "detail" in body and "details" in body, (
            f"403 资源总量型应为 RFC7807 形态（含 detail+details）：{sorted(body.keys())}"
        )
        data = body.get("data", {})
        for field in ("quota_type", "limit", "current", "plan", "plan_id", "upgrade_url"):
            assert field in data, f"data 缺字段 {field}：{body}"
        assert data["plan"] == "免费版", f"data.plan 应为中文名（免费版）：{data}"
        assert data["plan_id"] == "free", f"data.plan_id 应为机器码（free）：{data}"
        assert data["upgrade_url"] == "/pricing"
        # message 不含英文 feature 标识符（契约：文案全中文）
        msg = body.get("message", "")
        assert "content_optimize" not in msg, f"message 不得含英文 feature 名：{msg}"

    @pytest.mark.asyncio
    async def test_get_history_success(self, test_client):
        """测试获取历史列表成功"""
        response = await test_client.get("/api/v1/content-optimization/history?limit=10&offset=0")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "获取优化历史成功"
        assert data["data"]["total"] == 1
        assert data["data"]["histories"][0]["id"] == 7

    @pytest.mark.asyncio
    async def test_get_history_detail_success(self, test_client):
        """测试获取历史详情成功"""
        response = await test_client.get("/api/v1/content-optimization/history/7")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == 7
        assert data["data"]["optimized_content"] == "[优化后]原文"

    @pytest.mark.asyncio
    async def test_get_history_detail_not_found(self, test_client):
        """测试获取不存在的历史详情返回 404"""
        response = await test_client.get("/api/v1/content-optimization/history/999")
        assert response.status_code == 404
        assert "历史记录不存在" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_history_success(self, test_client):
        """测试删除历史成功"""
        response = await test_client.delete("/api/v1/content-optimization/history/7")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "删除优化历史成功"
        assert data["data"]["deleted"] is True
        assert data["data"]["history_id"] == 7

    @pytest.mark.asyncio
    async def test_delete_history_not_found(self, test_client):
        """测试删除不存在的历史返回 404"""
        response = await test_client.delete("/api/v1/content-optimization/history/999")
        assert response.status_code == 404
        assert "历史记录不存在" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_quota_success(self, test_client):
        """测试获取 SEO 按次配额与 usage quota 快照成功"""
        response = await test_client.get("/api/v1/content-optimization/quota")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["message"] == "获取 SEO 配额成功"
        assert data["data"]["seo_quota"]["plan"] == "free"
        assert data["data"]["usage_quota"]["within_limit"] is True

    @pytest.mark.asyncio
    async def test_health_check(self, test_client):
        """测试健康检查"""
        response = await test_client.get("/api/v1/content-optimization/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "content-optimization"


class TestSEOQuotaAdminRoutesIntegration:
    """管理员 SEO 套餐管理端点测试"""

    @pytest.fixture
    def admin_client(self, monkeypatch):
        """管理员视角客户端：require_admin 放行，db_manager + quota_manager mock"""
        app = FastAPI()
        app.include_router(content_optimization.router)

        # mock db_manager.execute_query 返回用户列表 + count
        users_rows = [
            {
                "id": 1,
                "username": "alice",
                "email": "alice@example.com",
                "is_admin": "true",
                "is_active": "true",
                "created_at": __import__("datetime").datetime(2026, 1, 1),
            },
            {
                "id": 2,
                "username": "bob",
                "email": "bob@example.com",
                "is_admin": "false",
                "is_active": "true",
                "created_at": __import__("datetime").datetime(2026, 1, 2),
            },
        ]

        class MockDBManager:
            def execute_query(self, query, params=None):
                q_lower = query.lower()
                if "count(*)" in q_lower:
                    return [{"cnt": 2}]
                if "limit" in q_lower and "offset" in q_lower:
                    return users_rows[params[1]:params[1] + params[0]] if params else users_rows
                if "where id" in q_lower and "users" in q_lower:
                    # admin_set_user_plan 校验目标用户存在
                    return [{"id": params[0]}] if params and params[0] in (1, 2) else []
                return users_rows

        class MockQuotaManager:
            def list_all_quota_status(self):
                return [
                    {
                        "user_id": 1,
                        "plan": "agency",
                        "is_active": True,
                        "within_limit": True,
                        "daily": {"used": 5, "limit": 100, "remaining": 95},
                        "monthly": {"used": 20, "limit": 300, "remaining": 280},
                        "last_daily_reset_at": None,
                        "last_monthly_reset_at": None,
                    },
                    {
                        "user_id": 2,
                        "plan": "free",
                        "is_active": True,
                        "within_limit": True,
                        "daily": {"used": 0, "limit": 1, "remaining": 1},
                        "monthly": {"used": 0, "limit": 1, "remaining": 1},
                        "last_daily_reset_at": None,
                        "last_monthly_reset_at": None,
                    },
                ]

            def set_plan(self, user_id, plan, is_active=True):
                return {
                    "plan": plan,
                    "is_active": is_active,
                    "within_limit": True,
                    "daily": {"used": 0, "limit": 100, "remaining": 100} if plan != "free" else {"used": 0, "limit": 1, "remaining": 1},
                    "monthly": {"used": 0, "limit": 300, "remaining": 300} if plan != "free" else {"used": 0, "limit": 1, "remaining": 1},
                    "last_daily_reset_at": None,
                    "last_monthly_reset_at": None,
                }

        # 管理员视角：require_admin 直接放行（返回 admin 用户）
        async def mock_admin_user():
            return {
                "id": 1,
                "username": "alice",
                "email": "alice@example.com",
                "role": "admin",
                "permissions": ["read", "write", "admin"],
            }

        monkeypatch.setattr(content_optimization, "db_manager", MockDBManager())
        monkeypatch.setattr(content_optimization, "get_quota_manager", lambda: MockQuotaManager())
        app.dependency_overrides[content_optimization.require_admin] = mock_admin_user

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.fixture
    def non_admin_client(self, monkeypatch):
        """非管理员视角：require_admin 抛 403"""
        app = FastAPI()
        app.include_router(content_optimization.router)

        from fastapi import HTTPException

        async def mock_require_admin_denied():
            raise HTTPException(status_code=403, detail="需要管理员权限")

        monkeypatch.setattr(content_optimization, "get_quota_manager", lambda: type("Q", (), {"list_all_quota_status": lambda self: []})())
        app.dependency_overrides[content_optimization.require_admin] = mock_require_admin_denied

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.mark.asyncio
    async def test_admin_list_users_success(self, admin_client):
        """管理员可获取用户配额列表"""
        async with admin_client as client:
            response = await client.get("/api/v1/content-optimization/admin/users?limit=10&offset=0")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["total"] == 2
        users = data["data"]["users"]
        assert len(users) == 2
        assert users[0]["username"] == "alice"
        assert users[0]["seo_quota"]["plan"] == "agency"
        assert users[1]["username"] == "bob"
        assert users[1]["seo_quota"]["plan"] == "free"

    @pytest.mark.asyncio
    async def test_admin_list_users_forbidden(self, non_admin_client):
        """非管理员访问 admin 列表返回 403"""
        async with non_admin_client as client:
            response = await client.get("/api/v1/content-optimization/admin/users")
        assert response.status_code == 403
        assert "需要管理员权限" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_admin_set_plan_success(self, admin_client):
        """管理员成功设置用户套餐"""
        async with admin_client as client:
            response = await client.put(
                "/api/v1/content-optimization/admin/users/2/plan",
                json={"plan": "pro", "is_active": True},
            )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "套餐更新成功"
        assert data["data"]["user_id"] == 2
        assert data["data"]["seo_quota"]["plan"] == "pro"

    @pytest.mark.asyncio
    async def test_admin_set_plan_invalid_plan(self, admin_client):
        """非法 plan 值返回 400"""
        async with admin_client as client:
            response = await client.put(
                "/api/v1/content-optimization/admin/users/2/plan",
                json={"plan": "unknown_plan", "is_active": True},
            )
        assert response.status_code == 400
        assert "非法套餐" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_admin_set_plan_forbidden(self, non_admin_client):
        """非管理员设置套餐返回 403"""
        async with non_admin_client as client:
            response = await client.put(
                "/api/v1/content-optimization/admin/users/2/plan",
                json={"plan": "pro", "is_active": True},
            )
        assert response.status_code == 403
        assert "需要管理员权限" in response.json()["detail"]
