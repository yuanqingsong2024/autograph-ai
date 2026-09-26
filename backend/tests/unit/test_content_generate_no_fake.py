#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-006: /content/generate 不得返回模板假文。"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from backend.middleware.auth_middleware import get_current_user
from backend.routers import content as content_router


@pytest.fixture
def content_app():
    app = FastAPI()
    app.include_router(content_router.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "u",
        "role": "user",
    }
    yield app
    app.dependency_overrides.clear()


def test_generate_returns_503_when_no_model(content_app):
    mock_gen = MagicMock()
    mock_gen.has_available_model.return_value = False

    with patch.object(content_router, "db_manager", MagicMock()):
        with patch(
            "backend.services.content_generator.get_content_generator",
            return_value=mock_gen,
        ):
            client = TestClient(content_app)
            resp = client.post("/api/v1/content/generate", json={"keyword": "SEO"})

    assert resp.status_code == 503
    detail = resp.json()["detail"]
    assert detail["error_code"] == "AI_NOT_CONFIGURED"
    body = resp.text
    assert "这是一篇关于" not in body


def test_generate_delegates_to_real_generator(content_app):
    mock_gen = MagicMock()
    mock_gen.has_available_model.return_value = True
    mock_gen.generate = AsyncMock(
        return_value={
            "content": "# 真文\n来自真实生成器的正文",
            "title": "真标题",
            "model": "test-model",
        }
    )

    mock_db = MagicMock()
    mock_db.execute_update.return_value = MagicMock(lastrowid=99)

    with patch.object(content_router, "db_manager", mock_db):
        with patch(
            "backend.services.content_generator.get_content_generator",
            return_value=mock_gen,
        ):
            client = TestClient(content_app)
            resp = client.post("/api/v1/content/generate", json={"keyword": "GEO"})

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "这是一篇关于" not in data["content"]
    assert "真文" in data["content"]
    mock_gen.generate.assert_awaited()
