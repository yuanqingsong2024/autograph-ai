#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1-9-BE 单测：发布记录真实 URL 列 + has_publish_url 统一判定

覆盖验收标准：
- 微博成功 ⇒ has_publish_url=true
- 头条/小红书成功（返回管理页 URL）⇒ false
- 微信失败（url=None）⇒ false
- publish_url 与 platform_post_id 各自独立（列表返回不拿 post_id 冒充 URL）
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class FakeDbManager:
    """假 db_manager：记录 INSERT 参数；list 接口返回可注入的行。"""

    def __init__(self, list_rows=None):
        self.queries = []
        self.update_records = []
        self._list_rows = list_rows or []

    def execute_query(self, query: str, params=None):
        self.queries.append((query, params))
        lower = (query or "").lower()
        if "from quota_usage" in lower:
            return [{"usage_count": 0}]
        if "from users" in lower and "organization_id" in lower:
            return [{"organization_id": 1}]
        if "from organizations" in lower and "plan" in lower:
            return [{"plan": "pro"}]
        if lower.lstrip().startswith("select count("):
            # 兼容两种计数键：quota 用 c，列表用 count
            return [{"c": 0, "count": len(self._list_rows)}]
        # 内容正文查询（generated_contents）——发布前读取 title/content
        if "from generated_contents" in lower:
            return [{"title": "t", "content": "c"}]
        # 列表 SELECT
        return self._list_rows

    def execute_update(self, query: str, params=None):
        self.update_records.append((query, params))
        return MagicMock(lastrowid=1)


def _configured(platform: str):
    fake = MagicMock()
    fake.get_user_platform_configs.return_value = {
        "platforms": {
            platform: {
                "configured": True,
                "enabled": True,
                "platform_info": {"name": platform},
                "auth_config": {"token": "t"},
            }
        }
    }
    return fake


async def _do_publish(platform, publisher_result, fake_db):
    from backend.routers.publishing import publish_content

    fake_publisher = MagicMock()
    fake_publisher.publish = AsyncMock(return_value=publisher_result)
    with patch(
        "backend.services.sqlite_platform_config_service.SQLitePlatformConfigService",
        return_value=_configured(platform),
    ):
        with patch(
            "backend.services.publishers.publisher_factory.PublisherFactory.get_publisher",
            return_value=fake_publisher,
        ):
            with patch(
                "backend.services.content_filter.get_content_filter",
                return_value=MagicMock(check_content=MagicMock(return_value=(True, []))),
            ):
                with patch.object(
                    __import__("backend.routers.publishing", fromlist=["db_manager"]),
                    "db_manager",
                    fake_db,
                ):
                    return await publish_content(
                        {"content_id": 1, "platform": platform},
                        current_user={"id": 1},
                    )


def _inserted_params(fake_db):
    assert len(fake_db.update_records) == 1
    query, params = fake_db.update_records[0]
    # 新列序：...error_message(6), response_data(7), publish_url(8)
    assert "publish_url" in query
    return params


class TestPublishUrlWritePath:
    async def test_weibo_success_persists_url_to_dedicated_column(self):
        fake_db = FakeDbManager()
        resp = await _do_publish(
            "weibo",
            {"success": True, "post_id": "mid123", "url": "https://weibo.com/u1/mid123", "error": None},
            fake_db,
        )
        assert resp.data["status"] == "success"
        params = _inserted_params(fake_db)
        assert params[5] == "success"          # status
        assert params[7] is None               # response_data：不再错位写 URL
        assert params[8] == "https://weibo.com/u1/mid123"  # publish_url 独立列

    async def test_toutiao_success_persists_admin_url_but_response_data_none(self):
        fake_db = FakeDbManager()
        await _do_publish(
            "toutiao",
            {"success": True, "post_id": "auto_published",
             "url": "https://mp.toutiao.com/profile_v4/graphic/articles", "error": None},
            fake_db,
        )
        params = _inserted_params(fake_db)
        assert params[7] is None
        # 管理页 URL 原样入库（可追溯），但列表 has_publish_url 判 False（见下）
        assert params[8] == "https://mp.toutiao.com/profile_v4/graphic/articles"

    async def test_wechat_failure_persists_null_url(self):
        fake_db = FakeDbManager()
        resp = await _do_publish(
            "wechat",
            {"success": False, "post_id": None, "url": None, "error": "wechat err"},
            fake_db,
        )
        assert resp.data["status"] == "failed"
        params = _inserted_params(fake_db)
        assert params[5] == "failed"
        assert params[7] is None
        assert params[8] is None


class TestHasPublishUrlJudgment:
    """列表接口 has_publish_url 判定：平台白名单 + URL 非空 + http(s) 前缀。"""

    async def _list(self, rows):
        from backend.routers.publishing import get_publish_list

        fake_db = FakeDbManager(list_rows=rows)
        with patch.object(
            __import__("backend.routers.publishing", fromlist=["db_manager"]),
            "db_manager",
            fake_db,
        ):
            resp = await get_publish_list(page=1, size=20, current_user={"id": 1})
        return resp.data["items"]

    async def test_weibo_true(self):
        rows = [{
            "id": 1, "content_id": 1, "title": "t", "platform": "weibo",
            "status": "success", "publish_time": None, "platform_post_id": "mid123",
            "error_message": None, "created_at": "2026-12-09",
            "publish_url": "https://weibo.com/u1/mid123",
        }]
        items = await self._list(rows)
        assert items[0]["publish_url"] == "https://weibo.com/u1/mid123"
        assert items[0]["has_publish_url"] is True
        assert items[0]["platform_post_id"] == "mid123"  # 语义不变，独立返回

    async def test_toutiao_admin_url_false(self):
        rows = [{
            "id": 2, "content_id": 1, "title": "t", "platform": "toutiao",
            "status": "success", "publish_time": None, "platform_post_id": "auto_published",
            "error_message": None, "created_at": "2026-12-09",
            "publish_url": "https://mp.toutiao.com/profile_v4/graphic/articles",
        }]
        items = await self._list(rows)
        # 形态上是 https://，但平台不在白名单 ⇒ 必须判 False（不能只看形态）
        assert items[0]["has_publish_url"] is False
        assert items[0]["publish_url"] == "https://mp.toutiao.com/profile_v4/graphic/articles"

    async def test_xiaohongshu_admin_url_false(self):
        rows = [{
            "id": 3, "content_id": 1, "title": "t", "platform": "xiaohongshu",
            "status": "success", "publish_time": None, "platform_post_id": "auto_published",
            "error_message": None, "created_at": "2026-12-09",
            "publish_url": "https://creator.xiaohongshu.com/creator/notes",
        }]
        items = await self._list(rows)
        assert items[0]["has_publish_url"] is False

    async def test_wechat_null_false(self):
        rows = [{
            "id": 4, "content_id": 1, "title": "t", "platform": "wechat",
            "status": "failed", "publish_time": None, "platform_post_id": None,
            "error_message": "err", "created_at": "2026-12-09", "publish_url": None,
        }]
        items = await self._list(rows)
        assert items[0]["has_publish_url"] is False
        assert items[0]["publish_url"] is None

    async def test_post_id_never_substitutes_for_url(self):
        """platform_post_id 非空但 publish_url 为 NULL ⇒ 不冒充 URL，has_publish_url=False。"""
        rows = [{
            "id": 5, "content_id": 1, "title": "t", "platform": "weibo",
            "status": "success", "publish_time": None, "platform_post_id": "mid_only",
            "error_message": None, "created_at": "2026-12-09", "publish_url": None,
        }]
        items = await self._list(rows)
        assert items[0]["publish_url"] is None
        assert items[0]["has_publish_url"] is False
        assert items[0]["platform_post_id"] == "mid_only"

    async def test_weibo_non_http_scheme_false(self):
        rows = [{
            "id": 6, "content_id": 1, "title": "t", "platform": "weibo",
            "status": "success", "publish_time": None, "platform_post_id": "mid",
            "error_message": None, "created_at": "2026-12-09", "publish_url": "weibo.com/x",
        }]
        items = await self._list(rows)
        assert items[0]["has_publish_url"] is False


class TestMutationNonEmptyIsTrue:
    """变异守卫：若把判定改成「URL 非空即真」，下列用例必须变红。"""

    def test_toutiao_admin_url_not_treated_real(self):
        from backend.routers.publishing import _has_real_publish_url
        assert _has_real_publish_url(
            "toutiao", "https://mp.toutiao.com/profile_v4/graphic/articles"
        ) is False

    def test_xiaohongshu_admin_url_not_treated_real(self):
        from backend.routers.publishing import _has_real_publish_url
        assert _has_real_publish_url(
            "xiaohongshu", "https://creator.xiaohongshu.com/creator/notes"
        ) is False
