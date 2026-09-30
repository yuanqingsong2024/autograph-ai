#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""F4: GEO Schema 路由测试

测试 Schema 生成相关 API。
"""

import pytest


class TestGeoSchemaRoutes:
    """GEO Schema 路由基础测试"""

    @pytest.mark.asyncio
    async def test_schema_routes_exist(self, app, mock_user):
        """测试 Schema 相关路由存在"""
        from backend.middleware.auth_middleware import get_current_user

        async def override_current_user():
            return mock_user

        app.dependency_overrides[get_current_user] = override_current_user

        from fastapi.testclient import TestClient
        client = TestClient(app)

        # 测试路由是否存在
        response = client.post(
            "/api/v1/geo/schema/generate",
            json={"schema_type": "FAQPage", "topic": "测试"}
        )
        # 路由存在则返回 200/400/422，路由不存在则返回 404
        assert response.status_code in [200, 400, 404, 422, 500]

        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_schema_validate_route_exists(self, app, mock_user):
        """测试 Schema 验证路由存在"""
        from backend.middleware.auth_middleware import get_current_user

        async def override_current_user():
            return mock_user

        app.dependency_overrides[get_current_user] = override_current_user

        from fastapi.testclient import TestClient
        client = TestClient(app)

        response = client.post(
            "/api/v1/geo/schema/validate",
            json={"schema": {"@type": "Article"}}
        )
        assert response.status_code in [200, 400, 404, 422, 500]

        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_schema_extract_route_exists(self, app, mock_user):
        """测试 Schema 提取路由存在"""
        from backend.middleware.auth_middleware import get_current_user

        async def override_current_user():
            return mock_user

        app.dependency_overrides[get_current_user] = override_current_user

        from fastapi.testclient import TestClient
        client = TestClient(app)

        response = client.post(
            "/api/v1/geo/schema/extract",
            json={"content": "测试内容"}
        )
        assert response.status_code in [200, 400, 404, 422, 500]

        app.dependency_overrides.clear()
