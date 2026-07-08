#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容优化路由集成测试

覆盖分析、优化、历史列表、历史详情、健康检查五个端点。
验证 ContentOptimizer 薄壳化（分析委托 autograph_content_sdk，持久化留在后端）
后路由契约与返回结构不变。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import content_optimization


class TestContentOptimizationRoutesIntegration:
    """内容优化路由集成测试"""

    @pytest.fixture
    def test_client(self, monkeypatch):
        """创建隔离测试客户端并 mock 内容优化器"""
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

        monkeypatch.setattr(
            content_optimization, "get_content_optimizer", lambda: MockOptimizer()
        )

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
        assert data["data"]["overall_score"] == 88
        assert data["data"]["overall_grade"] == "B"
        assert "seo" in data["data"]
        assert "readability" in data["data"]
        assert "sensitive" in data["data"]

    @pytest.mark.asyncio
    async def test_optimize_success(self, test_client):
        """测试优化内容成功"""
        response = await test_client.post(
            "/api/v1/content-optimization/optimize",
            json={"content": "原文", "optimization_type": "comprehensive"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["data"]["optimized_content"] == "[优化后]原文"
        assert data["data"]["improvement"] == 18
        assert data["data"]["history_id"] == 7

    @pytest.mark.asyncio
    async def test_get_history_success(self, test_client):
        """测试获取历史列表成功"""
        response = await test_client.get("/api/v1/content-optimization/history?limit=10&offset=0")
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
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
    async def test_health_check(self, test_client):
        """测试健康检查"""
        response = await test_client.get("/api/v1/content-optimization/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "content-optimization"
