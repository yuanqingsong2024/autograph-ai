"""
BE-7 · B-S5 / A-S5 / C-S1 后端侧回归

覆盖：
- B-S5  /website-audit/start 失败分支返回可读、结构化原因（error_code + message + 建议）
- A-S5  /workspace/upload 响应契约可回读（content + filename + size + char_count）
- C-S1  /geo/dashboard/check-brand 失败分支返回可读 reason + suggestion（不返回 [object Object]）

变异规则：
- 把 website_audit.validate_url 退回「detail=str」形态 ⇒ test_website_audit_start_invalid_url_returns_readable_reason 打红
- 把 geo_dashboard.check_brand_mention 的 detail.message 删掉 ⇒ test_check_brand_returns_readable_reason 打红
- 把 workspace.upload 响应 data.filename 删掉 ⇒ test_workspace_upload_returns_read_back_contract 打红
"""
import io

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def authed_client(client: TestClient):
    # conftest.setup_test_user autouse fixture 已 override get_current_user
    return client


# ---------------------------------------------------------------------------
# B-S5 · website-audit/start 参数校验失败必须返回结构化可读原因
# ---------------------------------------------------------------------------

def test_website_audit_start_invalid_url_returns_readable_reason(authed_client):
    """变异：validate_url 退回 detail=str ⇒ error_code 缺失 ⇒ 打红"""
    resp = authed_client.post(
        "/api/v1/website-audit/start",
        json={"url": "not-a-url", "max_pages": 5},
    )
    assert resp.status_code == 400, resp.text
    body = resp.json()
    # 全局 handler 把 dict.detail 展开：顶层 message 可读、error_code 保留
    assert body.get("error_code") == "INVALID_WEBSITE_URL"
    msg = body.get("message", "")
    assert isinstance(msg, str) and msg, "message 必须是可读字符串"
    assert "https://" in msg or "http://" in msg, f"应包含示例网址，实际：{msg!r}"


def test_website_audit_start_unsupported_scheme(authed_client):
    resp = authed_client.post(
        "/api/v1/website-audit/start",
        json={"url": "ftp://example.com", "max_pages": 5},
    )
    assert resp.status_code == 400
    body = resp.json()
    assert body.get("error_code") == "INVALID_WEBSITE_URL"
    assert "HTTP" in body.get("message", "").upper()


# ---------------------------------------------------------------------------
# A-S5 · workspace/upload 响应必须支持回读（content + 元数据）
# ---------------------------------------------------------------------------

def _upload(client: TestClient, filename: str, content: bytes,
            content_type: str = "text/plain"):
    return client.post(
        "/api/v1/workspace/upload",
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def test_workspace_upload_returns_read_back_contract(authed_client):
    """变异：删除 data.filename / data.char_count ⇒ 打红"""
    body_text = "Autograph.ai 是一款 AI 写作助手。支持中文按字符计数。"
    resp = _upload(authed_client, "qa-be7.txt", body_text.encode("utf-8"))
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload.get("success") is True
    data = payload.get("data") or {}
    # 正文回读：内容原样返回
    assert data.get("content") == body_text
    # 元数据：FE-2 用来做「文件名可点、显示大小、显示字符数」
    assert data.get("filename") == "qa-be7.txt"
    assert data.get("size") == len(body_text.encode("utf-8"))
    assert data.get("content_type") == "text/plain"
    # 中文字数按字符计（不是按空格分词）
    assert data.get("char_count") == len(body_text)


def test_workspace_upload_empty_body_rejected(authed_client):
    resp = _upload(authed_client, "empty.txt", b"")
    assert resp.status_code == 400
    assert "空" in resp.json().get("message", "")


def test_workspace_upload_whitespace_only_rejected(authed_client):
    resp = _upload(authed_client, "blank.txt", b"   \n\n  ")
    assert resp.status_code == 400
    assert "空" in resp.json().get("message", "")


# ---------------------------------------------------------------------------
# C-S1 · /geo/dashboard/check-brand 失败分支必须返回可读 reason + 建议
# ---------------------------------------------------------------------------

def test_check_brand_returns_readable_reason(authed_client):
    """变异：删除 detail.message ⇒ message 回退为通用文案 ⇒ 打红"""
    resp = authed_client.post(
        "/api/v1/geo/dashboard/check-brand",
        params={"brand_name": "Autograph", "platform": "all"},
    )
    assert resp.status_code == 501
    body = resp.json()
    # 全局 HTTPException handler 展开后的顶层形态
    assert body.get("error_code") == "FEATURE_NOT_AVAILABLE"
    msg = body.get("message", "")
    assert isinstance(msg, str) and "开发" in msg, f"应说明功能开发中，实际：{msg!r}"
    # reason + suggestion 让前端可直接展示可操作建议
    detail = body.get("detail") or {}
    assert detail.get("reason"), "必须返回业务根因"
    assert "citation-tracker" in (detail.get("suggestion", "") + detail.get("alternative_route", "")), (
        "必须给出替代路径"
    )
