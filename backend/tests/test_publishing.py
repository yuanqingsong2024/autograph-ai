#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""发布功能单元测试

测试 publish_content 路由的各种场景。
使用 pytest-asyncio 直接调用路由协函数，无需真实数据库。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class FakeDbManager:
    """用于测试的假数据库管理器"""

    def __init__(self):
        self.queries = []
        self.update_records = []

    def execute_query(self, query: str, params=None):
        self.queries.append((query, params))
        return [{"title": "t", "content": "c"}]

    def execute_update(self, query: str, params=None):
        self.update_records.append((query, params))
        return MagicMock(lastrowid=1)


@pytest.fixture
def fake_db():
    """提供假数据库管理器（每个测试函数独立）"""
    return FakeDbManager()


@pytest.fixture
def mock_content_filter():
    """创建假内容过滤器，确保内容通过检查"""
    fake_filter = MagicMock()
    fake_filter.check_content.return_value = (True, [])
    return fake_filter


@pytest.fixture
def fake_platform_service_unconfigured():
    """返回未配置平台的假服务"""
    fake = MagicMock()
    fake.get_user_platform_configs.return_value = {
        "platforms": {
            "weibo": {
                "configured": False,
                "enabled": False,
                "platform_info": {"name": "微博"},
            }
        }
    }
    return fake


@pytest.fixture
def fake_platform_service_configured():
    """返回已配置平台的假服务"""
    fake = MagicMock()
    fake.get_user_platform_configs.return_value = {
        "platforms": {
            "weibo": {
                "configured": True,
                "enabled": True,
                "platform_info": {"name": "微博"},
                "auth_config": {"token": "test_token"},
            }
        }
    }
    return fake


class TestPublishContent:
    """测试 publish_content 路由函数"""

    async def test_unconfigured_platform_returns_failed(
        self,
        fake_db,
        fake_platform_service_unconfigured,
        mock_content_filter,
    ):
        """测试未配置平台时返回 failed 状态"""
        from backend.routers.publishing import publish_content

        # Patch at source modules where the function imports from
        with patch(
            "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
            return_value=fake_platform_service_unconfigured,
        ):
            with patch(
                "backend.services.publishers.publisher_factory.PublisherFactory.get_publisher",
                return_value=None,
            ):
                with patch(
                    "backend.services.content_filter.get_content_filter",
                    return_value=mock_content_filter,
                ):
                    with patch.object(
                        __import__(
                            "backend.routers.publishing", fromlist=["db_manager"]
                        ),
                        "db_manager",
                        fake_db,
                    ):
                        response = await publish_content(
                            {"content_id": 1, "platform": "weibo"},
                            current_user={"id": 1},
                        )

        assert response.data["status"] == "failed"
        assert "not configured" in response.data["error"]
        assert "发布成功" not in response.message

        assert len(fake_db.update_records) == 1
        query, params = fake_db.update_records[0]
        assert params[5] == "platform not configured or not enabled"
        assert params[4] == "failed"

    async def test_configured_but_no_adapter_returns_failed(
        self,
        fake_db,
        fake_platform_service_configured,
        mock_content_filter,
    ):
        """测试配置了但无适配器的平台返回 failed 状态"""
        from backend.routers.publishing import publish_content

        with patch(
            "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
            return_value=fake_platform_service_configured,
        ):
            with patch(
                "backend.services.publishers.publisher_factory.PublisherFactory.get_publisher",
                return_value=None,
            ):
                with patch(
                    "backend.services.content_filter.get_content_filter",
                    return_value=mock_content_filter,
                ):
                    with patch.object(
                        __import__(
                            "backend.routers.publishing", fromlist=["db_manager"]
                        ),
                        "db_manager",
                        fake_db,
                    ):
                        response = await publish_content(
                            {"content_id": 1, "platform": "weibo"},
                            current_user={"id": 1},
                        )

        assert response.data["status"] == "failed"
        assert "no publish adapter" in response.data["error"]
        assert "发布成功" not in response.message

        assert len(fake_db.update_records) == 1
        query, params = fake_db.update_records[0]
        assert "no publish adapter" in params[5]
        assert params[4] == "failed"

    async def test_adapter_returns_success(
        self,
        fake_db,
        fake_platform_service_configured,
        mock_content_filter,
    ):
        """测试适配器返回成功时的响应"""
        from backend.routers.publishing import publish_content

        fake_publisher = MagicMock()
        fake_publisher.publish = AsyncMock(
            return_value={
                "success": True,
                "post_id": "test_post_123",
                "url": "https://weibo.com/test/123",
            }
        )

        with patch(
            "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
            return_value=fake_platform_service_configured,
        ):
            with patch(
                "backend.services.publishers.publisher_factory.PublisherFactory.get_publisher",
                return_value=fake_publisher,
            ):
                with patch(
                    "backend.services.content_filter.get_content_filter",
                    return_value=mock_content_filter,
                ):
                    with patch.object(
                        __import__(
                            "backend.routers.publishing", fromlist=["db_manager"]
                        ),
                        "db_manager",
                        fake_db,
                    ):
                        response = await publish_content(
                            {"content_id": 1, "platform": "weibo"},
                            current_user={"id": 1},
                        )

        assert response.data["status"] == "success"
        assert response.data["post_id"] == "test_post_123"
        assert response.data["url"] == "https://weibo.com/test/123"
        assert "发布成功" in response.message

        assert len(fake_db.update_records) == 1
        query, params = fake_db.update_records[0]
        assert params[4] == "success"

    async def test_adapter_returns_failure(
        self,
        fake_db,
        fake_platform_service_configured,
        mock_content_filter,
    ):
        """测试适配器返回失败时的响应"""
        from backend.routers.publishing import publish_content

        fake_publisher = MagicMock()
        fake_publisher.publish = AsyncMock(
            return_value={"success": False, "error": "认证失败"}
        )

        with patch(
            "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
            return_value=fake_platform_service_configured,
        ):
            with patch(
                "backend.services.publishers.publisher_factory.PublisherFactory.get_publisher",
                return_value=fake_publisher,
            ):
                with patch(
                    "backend.services.content_filter.get_content_filter",
                    return_value=mock_content_filter,
                ):
                    with patch.object(
                        __import__(
                            "backend.routers.publishing", fromlist=["db_manager"]
                        ),
                        "db_manager",
                        fake_db,
                    ):
                        response = await publish_content(
                            {"content_id": 1, "platform": "weibo"},
                            current_user={"id": 1},
                        )

        assert response.data["status"] == "failed"
        assert "认证失败" in response.data["error"]
        assert "发布成功" not in response.message

        assert len(fake_db.update_records) == 1
        query, params = fake_db.update_records[0]
        assert "认证失败" in params[5]
        assert params[4] == "failed"

    async def test_missing_content_id_raises_400(self):
        """测试缺少 content_id 时抛出 400 错误"""
        from fastapi import HTTPException
        from backend.routers.publishing import publish_content

        with pytest.raises(HTTPException) as exc_info:
            await publish_content({"platform": "weibo"}, current_user={"id": 1})

        assert exc_info.value.status_code == 400

    async def test_missing_platform_raises_400(self):
        """测试缺少 platform 时抛出 400 错误"""
        from fastapi import HTTPException
        from backend.routers.publishing import publish_content

        with pytest.raises(HTTPException) as exc_info:
            await publish_content({"content_id": 1}, current_user={"id": 1})

        assert exc_info.value.status_code == 400

    async def test_missing_both_params_raises_400(self):
        """测试同时缺少两个参数时抛出 400 错误"""
        from fastapi import HTTPException
        from backend.routers.publishing import publish_content

        with pytest.raises(HTTPException) as exc_info:
            await publish_content({}, current_user={"id": 1})

        assert exc_info.value.status_code == 400
