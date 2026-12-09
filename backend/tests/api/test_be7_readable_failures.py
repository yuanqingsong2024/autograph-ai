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

def test_check_brand_empty_brand_returns_readable_reason(authed_client):
    """C-S1：空品牌必须给可读原因，不得静默、不得回传对象。

    变异：把 brand_name 的 min_length=1 去掉（或把 400 分支的 detail 改成 dict）
    ⇒ 本用例打红。
    """
    # 用全空白：能通过 Query 的 min_length=1，但进函数后 strip() 为空 ⇒ 走函数内 400 分支。
    # （用空字符串会先被 FastAPI 的 min_length 拦成 422，测不到函数体分支。）
    resp = authed_client.post(
        "/api/v1/geo/dashboard/check-brand",
        params={"brand_name": "   ", "platform": "all"},
    )
    assert resp.status_code == 400, resp.text
    body = resp.json()
    msg = body.get("message", "")
    assert isinstance(msg, str) and msg, f"message 必须是可读字符串，实际：{body!r}"
    assert "brand_name" in msg or "品牌" in msg, f"应说明缺失的是品牌名称，实际：{msg!r}"
    # 绝不能是对象形态（前端会渲染成 [object Object]）
    assert not isinstance(body.get("detail"), (dict, list)), (
        f"detail 不得回传 dict/list，否则前端渲染成 [object Object]，实际：{body.get('detail')!r}"
    )
    assert not isinstance(body.get("message"), (dict, list)), (
        f"message 不得是 dict/list，否则前端渲染成 [object Object]，实际：{body.get('message')!r}"
    )


def test_check_brand_failure_detail_is_readable_string(authed_client, monkeypatch):
    """C-S1：后端调用失败时 detail 必须是可读字符串，不得回传对象。

    变异：把 502 分支的 detail 改回 dict ⇒ 本用例打红。
    """
    # 注意：geo_dashboard 是在函数体内 `from backend.services.geo_search_adapter import
    # get_geo_search_adapter`，因此必须 patch **源模块**的属性，patch 路由模块无效。
    import backend.services.geo_search_adapter as gsa

    class _Boom:
        async def search(self, **kwargs):
            raise RuntimeError("adapter down")

    monkeypatch.setattr(gsa, "get_geo_search_adapter", lambda: _Boom(), raising=True)

    resp = authed_client.post(
        "/api/v1/geo/dashboard/check-brand",
        params={"brand_name": "Autograph", "platform": "all"},
    )
    # 无论成功还是失败，都不允许把对象直接抛给前端
    body = resp.json()
    # 确认真的走进了失败分支（否则本用例只是空转）
    assert resp.status_code != 200, (
        f"monkeypatch 未生效，本用例空转；实际响应：{resp.status_code} {body!r}"
    )
    assert not isinstance(body.get("detail"), (dict, list)), (
        f"detail 不得回传 dict/list，实际：{body.get('detail')!r}"
    )
    if resp.status_code != 200:
        msg = body.get("message", "")
        assert isinstance(msg, str) and msg, f"失败时 message 必须可读，实际：{body!r}"
        # 必须是本端点自己的可读文案，而不是通用兜底或原始异常
        assert "检查引用失败" in msg, f"应说明是引用检查失败，实际：{msg!r}"
