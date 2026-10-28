#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容改写路由集成测试

覆盖改写、扩写、缩写、翻译四个 AI 端点，以及静态的写作风格 / 支持语言列表。
验证 ContentRewriter 薄壳化（委托 autograph_content_sdk）后路由契约与返回结构不变。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import content_rewriting


class TestContentRewritingRoutesIntegration:
    """内容改写路由集成测试"""

    def _make_client(self, monkeypatch, *, authenticated: bool, auth_override=None):
        """构造隔离测试客户端（照抄仓库既有鉴权测试形态：test_geo_eeat.py）。

        P2 批次3 零鉴权改造：content_rewriting 全部路由已加
        `Depends(get_current_user)`（@backend 落地，正确安全改动）——
        authenticated=True 时 override 提供合法身份（业务 happy-path）；
        authenticated=False 时不 override → 未提供身份 → 必须 401
        （「鉴权生效」的可回归契约断言，⛔ 禁止测试环境跳过后门）。

        auth_override 接受 conftest 的 auth_user_override fixture 返回的
        (get_current_user, override_lambda) —— P2 批 2/3 还有 ~40 条路由
        要加鉴权，统一走共享 fixture（形态甲，避免每文件重复贴 9 行）。
        返回 (client, app)：app 显式暴露给 fixture 做 override 清理，
        ⛔ 不摸 ASGITransport 的私有 `_transport` 属性（v2 文件 ⚠️3）。
        """
        app = FastAPI()
        app.include_router(content_rewriting.router)

        if authenticated and auth_override is not None:
            get_current_user, override = auth_override
            app.dependency_overrides[get_current_user] = override

        class MockRewriter:  # noqa: F811
            async def rewrite(self, content, style="professional", preserve_meaning=True):
                return {
                    "success": True,
                    "rewritten_content": f"[改写]{content}",
                    "original_content": content,
                    "style": style,
                    "tokens_used": 12,
                }

            async def expand(self, content, target_length=None, expansion_type="detailed"):
                return {
                    "success": True,
                    "expanded_content": f"[扩写]{content}",
                    "original_content": content,
                    "expansion_type": expansion_type,
                    "tokens_used": 34,
                }

            async def summarize(self, content, target_length=None, summary_type="concise"):
                return {
                    "success": True,
                    "summarized_content": f"[摘要]{content}",
                    "original_content": content,
                    "summary_type": summary_type,
                    "tokens_used": 56,
                }

            async def translate(self, content, target_language, source_language="auto"):
                return {
                    "success": True,
                    "translated_content": f"[译为{target_language}]{content}",
                    "original_content": content,
                    "source_language": source_language,
                    "target_language": target_language,
                    "tokens_used": 78,
                }

        monkeypatch.setattr(
            content_rewriting, "get_content_rewriter", lambda: MockRewriter()
        )

        client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )
        # ⭐ 显式返回 (client, app)：app 供 fixture 做 override 清理，⛔ 不摸私有 _transport
        return client, app

    @pytest.fixture
    def test_client(self, monkeypatch, auth_user_override):
        """已鉴权客户端：override get_current_user 提供合法身份（共享 fixture 形态甲）。

        auth_override 来自 conftest 的 auth_user_override（P2 零鉴权批 1+ 范式，
        批 2/3 ~40 条路由复用同一 fixture）。app 由 _make_client 显式返回，
        ⛔ 不摸 ASGITransport 私有属性；yield 后清理 override 防污染。
        """
        client, app = self._make_client(
            monkeypatch, authenticated=True, auth_override=auth_user_override
        )
        yield client
        # 清理 override，防污染其他测试（照抄 test_geo_eeat.py 形态）
        get_current_user, _ = auth_user_override
        app.dependency_overrides.pop(get_current_user, None)

    @pytest.fixture
    def unauth_client(self, monkeypatch):
        """未鉴权客户端：不 override → Depends(get_current_user) 真实生效。"""
        client, _app = self._make_client(monkeypatch, authenticated=False)
        return client

    @pytest.mark.asyncio
    async def test_rewrite_success(self, test_client):
        """测试改写成功"""
        response = await test_client.post(
            "/api/v1/content-rewriting/rewrite",
            json={"content": "原文内容", "style": "casual", "preserve_meaning": False},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["style"] == "casual"
        assert data["data"]["rewritten_content"] == "[改写]原文内容"
        assert data["data"]["tokens_used"] == 12

    @pytest.mark.asyncio
    async def test_expand_success(self, test_client):
        """测试扩写成功"""
        response = await test_client.post(
            "/api/v1/content-rewriting/expand",
            json={"content": "原文", "target_length": 500, "expansion_type": "examples"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["expansion_type"] == "examples"
        assert data["data"]["expanded_content"] == "[扩写]原文"

    @pytest.mark.asyncio
    async def test_summarize_success(self, test_client):
        """测试摘要成功"""
        response = await test_client.post(
            "/api/v1/content-rewriting/summarize",
            json={"content": "长文", "summary_type": "key_points"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["summary_type"] == "key_points"
        assert data["data"]["summarized_content"] == "[摘要]长文"

    @pytest.mark.asyncio
    async def test_translate_success(self, test_client):
        """测试翻译成功"""
        response = await test_client.post(
            "/api/v1/content-rewriting/translate",
            json={"content": "你好", "target_language": "en", "source_language": "zh"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["target_language"] == "en"
        assert data["data"]["source_language"] == "zh"
        assert data["data"]["translated_content"] == "[译为en]你好"

    @pytest.mark.asyncio
    async def test_get_styles(self, test_client):
        """写作风格为静态返回，不经过改写器"""
        response = await test_client.get("/api/v1/content-rewriting/styles")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        values = {s["value"] for s in data["data"]["styles"]}
        assert {"professional", "casual", "formal", "creative"} <= values

    @pytest.mark.asyncio
    async def test_get_languages(self, test_client):
        """支持语言为静态返回"""
        response = await test_client.get("/api/v1/content-rewriting/languages")
        assert response.status_code == 200

        data = response.json()
        codes = [lang["code"] for lang in data["data"]["languages"]]
        assert "zh" in codes and "en" in codes

    # ⭐ P2 批次3 零鉴权改造：未提供身份 → 401（「鉴权生效」的可回归契约断言，
    #   未来谁删了 Depends(get_current_user) 这条立刻红）——代表性 POST + GET。
    @pytest.mark.asyncio
    async def test_rewrite_unauthenticated_returns_401(self, unauth_client):
        """未提供身份 → 改写路由 401（证明加鉴权真实生效，非测试后门）。"""
        response = await unauth_client.post(
            "/api/v1/content-rewriting/rewrite",
            json={"content": "原文内容", "style": "casual"},
        )
        assert response.status_code == 401, (
            f"未提供身份应 401（Depends(get_current_user) 生效），实际 {response.status_code}"
        )

    @pytest.mark.asyncio
    async def test_get_styles_unauthenticated_returns_401(self, unauth_client):
        """未提供身份 → styles 路由 401（GET 静态端点同样受鉴权保护）。"""
        response = await unauth_client.get("/api/v1/content-rewriting/styles")
        assert response.status_code == 401, (
            f"未提供身份应 401，实际 {response.status_code}"
        )
