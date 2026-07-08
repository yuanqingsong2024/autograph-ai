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

    @pytest.fixture
    def test_client(self, monkeypatch):
        """创建隔离测试客户端并 mock 内容改写器"""
        app = FastAPI()
        app.include_router(content_rewriting.router)

        class MockRewriter:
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

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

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
