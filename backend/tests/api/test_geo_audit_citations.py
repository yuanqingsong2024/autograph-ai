"""
F8/F9: GEO 审计引用检测测试

测试 /geo-audit/citations 返回 410 Gone。
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch


def test_citations_endpoint_returns_410(client: TestClient, auth_headers: dict):
    """citations 端点返回 410 Gone"""
    response = client.post(
        "/api/v1/geo-audit/citations",
        json={"content": "测试内容"},
        headers=auth_headers
    )
    # F8: 返回 410 Gone
    assert response.status_code == 410


def test_citations_endpoint_rejects_platforms(client: TestClient, auth_headers: dict):
    """citations 端点不再处理平台参数"""
    response = client.post(
        "/api/v1/geo-audit/citations",
        json={
            "content": "测试内容",
            "platforms": ["doubao", "kimi"]
        },
        headers=auth_headers
    )
    # 应该返回 410，而不是处理请求
    assert response.status_code == 410
