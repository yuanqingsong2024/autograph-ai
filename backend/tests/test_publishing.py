#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""发布功能单元测试

测试 publish_content 路由的各种场景。
使用 pytest-asyncio 直接调用路由协函数，无需真实数据库。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class FakeDbManager:
    """用于测试的假数据库管理器

    方案 A（2026-10-27 @orchestrator 协调）：4 个发布流程用例原本用 free 档账号，
    `free.max_publish_per_month = 0`（Daniel 定稿）会被 P1a 发布额度预检拦下。
    测试意图是「发布流程分支」（未配置/无适配器/成功/失败），不是「额度拦截」——
    额度拦截由 test_p1a_* 系列单独覆盖。故本 fake_db 预置一个 **pro 套餐组织**
    （用户 1 → 组织 1 → plan='pro'），并让 COUNT 查询返回 0（本月未发布），
    使预检放行。其余查询保持原默认行为。
    """

    def __init__(self, org_id=1, org_plan="pro"):
        self.queries = []
        self.update_records = []
        # 方案 A：预置 pro 套餐组织（用户 1 属于组织 1）；free 变体传 (None, None) 回落免费档
        self._org_id = org_id
        self._org_plan = org_plan

    def execute_query(self, query: str, params=None):
        self.queries.append((query, params))
        lower = (query or "").lower()
        # quota_usage 权威读取（B 形态：memory/redis 均走 DB 权威判定）
        if "from quota_usage" in lower:
            return [{"usage_count": 0}]
        # 用户→组织归属查询（get_user_org_id）
        if "from users" in lower and "organization_id" in lower:
            return [{"organization_id": self._org_id}] if self._org_id else []
        # 组织→套餐查询（get_org_plan）
        if "from organizations" in lower and "plan" in lower:
            return [{"plan": self._org_plan}] if self._org_plan else []
        # COUNT 聚合查询（count_*：brand_profiles / publish_records）
        if lower.lstrip().startswith("select count("):
            return [{"c": 0}]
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
        assert params[6] == "platform not configured or not enabled"
        assert params[5] == "failed"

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
        assert "no publish adapter" in params[6]
        assert params[5] == "failed"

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
        assert params[5] == "success"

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
        assert "认证失败" in params[6]
        assert params[5] == "failed"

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

    async def test_free_plan_publish_rejected_with_quota_error(self):
        """指挥官口径（2026-10-27）：free 档发布 → 明确额度拒绝（429 PLAN_QUOTA_EXCEEDED，非 500）

        free.max_publish_per_month = 0（Daniel 定稿）：免费版不能发布。
        发布月度超限属**频次型**（429），不是资源总量型（403）。
        本用例断言 free 档发布必须抛"明确的配额拒绝"（带 status_code 的异常类），
        绝不是 500 系统错误 —— 防住「商业限制被报成系统故障」的回归。
        """
        from backend.routers.publishing import publish_content

        # PM 决策 14 方案 A：发布额度只按组织计数，org_id 解析不出 → 显式 403 PLAN_NO_ORG
        # （不再回落 free）→ 造 free 档必须「有组织 + free 套餐」
        fake_db = FakeDbManager(org_id=1, org_plan="free")
        fake_filter = MagicMock()
        fake_filter.check_content.return_value = (True, [])
        fake_platform = MagicMock()
        fake_platform.get_user_platform_configs.return_value = {
            "platforms": {
                "weibo": {
                    "configured": True,
                    "enabled": True,
                    "platform_info": {"name": "微博"},
                }
            }
        }

        with patch(
            "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
            return_value=fake_platform,
        ):
            with patch(
                "backend.services.content_filter.get_content_filter",
                return_value=fake_filter,
            ):
                with patch.object(
                    __import__(
                        "backend.routers.publishing", fromlist=["db_manager"]
                    ),
                    "db_manager",
                    fake_db,
                ):
                    with pytest.raises(Exception) as exc_info:
                        await publish_content(
                            {"content_id": 1, "platform": "weibo"},
                            current_user={"id": 1},
                        )

        exc = exc_info.value
        # 必须是明确的额度拒绝（带 status_code 的异常类），不是 500 系统错误
        status = getattr(exc, "status_code", None)
        assert status is not None, (
            f"free 档发布应抛带 status_code 的配额异常（非 500），实际 {type(exc).__name__}"
        )
        # 指挥官口径：发布月度超限属频次型 → 429（不是 403 资源型）
        assert status == 429, (
            f"发布月度超限属频次型 → 应 429，实际 {status}"
        )
        assert getattr(exc, "code", None) == "PLAN_QUOTA_EXCEEDED", (
            f"error_code 应为 PLAN_QUOTA_EXCEEDED，实际 {getattr(exc, 'code', None)}"
        )
        # 套餐额度拦截生效（@orchestrator 2026-10-27 派单 §五；§24 订正版两层语义）：
        # **异常对象层** details.plan = 机器码（free/pro/...，exceptions.py 产出）——
        # 响应体 data.plan 中文名由 main.py handler 转换（两者各管一段）
        details = getattr(exc, "details", None) or {}
        assert details.get("plan") == "free", (
            f"异常层 details.plan 应为机器码 free（§24，非中文名），实际 {details.get('plan')!r}"
        )
        assert details.get("quota_type") in ("publish", "website", "seat"), (
            f"data.quota_type 应为英文 machine code，实际 {details.get('quota_type')!r}"
        )
        assert "limit" in details and "current" in details, (
            f"data 应含 limit/current 结构化字段，实际 keys={list(details.keys())}"
        )
        # 中文文案用正则（不写死旧文案；涵盖 free 无组织时的「无法按组织额度发布」契约文案）
        import re as _re
        msg = str(getattr(exc, "message", "") or "")
        assert _re.search(r"不包含|最多支持|额度已用完|无法按组织额度发布", msg), (
            f"message 应为中文额度/组织拒绝文案（正则匹配），实际 {msg!r}"
        )
