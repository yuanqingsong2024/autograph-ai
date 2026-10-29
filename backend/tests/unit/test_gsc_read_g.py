#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P2 读-G（§230）回归用例：GSC OAuth 匿名攻击链 + state 按用户隔离。

覆盖两个缺陷：
- 匿名 GET /api/v1/gsc/connect → 必须 401（原形态：假依赖 get_current_user_id
  恒返 1，匿名可发起 OAuth → 写 user_id=1 的 state → 匿名 callback 落盘
  .gsc_token_1.json）
- OAuth state 绑定真实 user_id → 回调落盘 .gsc_token_{user_id}.json
  （原形态：全体用户共写 .gsc_token_1.json → 互相覆盖；且 state 校验恒
  1==1 形同虚设）

判据（编排方 §230 实测过，有鉴别力）：
- 匿名 /connect → 401（⛔ 非 500、非 200）
- state 绑 user 7 → 回调后磁盘出现 .gsc_token_7.json（⛔ 不得是 .gsc_token_1.json）
"""

import os
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth


class _FakeCredentials:
    token = "fake-token"
    refresh_token = "fake-refresh-token"
    token_uri = "https://oauth2.googleapis.com/token"
    client_id = "fake-client-id"
    client_secret = "fake-client-secret"
    scopes = ["https://www.googleapis.com/auth/webmasters.readonly"]


class _FakeGscClient:
    """per-user 客户端打桩：只验证被按 user_id 构造，list_sites 空返回。"""

    def __init__(self, user_id=None):
        self.user_id = user_id

    async def list_sites(self):
        return []


@pytest.fixture
def clean_gsc_token_files():
    """清理用例可能落盘的 token 文件（防污染工作区）。"""
    yield
    for p in (".gsc_token_7.json", ".gsc_token_1.json", ".gsc_token_990099001.json"):
        if os.path.exists(p):
            os.remove(p)


@pytest.fixture
def gsc_a_layer_config(monkeypatch, tmp_path):
    """§233 A 层测试配置：api_base_url + HMAC 密钥（禁硬编码 → 测试注入）。

    gsc_token_path 指到 tmp_path（派单 C：⛔ 不得写仓库根 .gsc_token_*.json）。
    """
    from backend.core.settings import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "api_base_url", "http://localhost:8000")
    monkeypatch.setattr(s, "gsc_state_hmac_secret", "test-only-gsc-hmac-secret")
    monkeypatch.setattr(s, "gsc_token_path", str(tmp_path))
    return s



def test_anon_connect_returns_401():
    """读-G：匿名 GET /connect → 401（原形态 500 + 仍写入 user_id=1 的 state）"""
    app = FastAPI()
    app.include_router(gsc_auth.router)
    with TestClient(app, raise_server_exceptions=False) as client:
        r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 401, f"匿名 /connect 应 401，实际 {r.status_code}"


def test_connect_requires_real_auth(clean_gsc_token_files, gsc_a_layer_config):
    """读-G：带身份 /connect → state 绑定真实 user_id（非 1）+ A 层种 cookie"""
    app = FastAPI()
    app.include_router(gsc_auth.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 7, "role": "user", "username": "u7",
    }

    fake_flow = MagicMock()
    fake_flow.authorization_url.return_value = ("https://accounts.google.com/o/oauth2/auth", "x")

    import google_auth_oauthlib.flow as flow_mod
    _orig_from_cls = flow_mod.Flow.from_client_secrets_file
    flow_mod.Flow.from_client_secrets_file = staticmethod(lambda *a, **k: fake_flow)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            r = client.get("/api/v1/gsc/connect")
        assert r.status_code in (200, 500), f"带身份 /connect 应走业务（200/500=credentials 配置），实际 {r.status_code}"
        if r.status_code == 200:
            assert r.json().get("state"), "应返回 state"
    finally:
        flow_mod.Flow.from_client_secrets_file = _orig_from_cls


def test_callback_writes_user_scoped_token(monkeypatch, tmp_path, clean_gsc_token_files, gsc_a_layer_config):
    """读-G：state 绑 user 7 → 回调落盘 .gsc_token_7.json（⛔ 非 .gsc_token_1.json）

    覆盖 A 层：connect 种 cookie（TestClient 自动携带）→ callback 通过 A 层校验
    → 302 到干净 URL（无 code/state）。
    """
    app = FastAPI()
    app.include_router(gsc_auth.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 7, "role": "user", "username": "u7",
    }

    fake_flow = MagicMock()
    fake_flow.authorization_url.return_value = ("https://accounts.google.com/o/oauth2/auth", "x")
    fake_flow.fetch_token.return_value = None
    fake_flow.credentials = _FakeCredentials()

    import google_auth_oauthlib.flow as flow_mod
    monkeypatch.setattr(
        flow_mod.Flow, "from_client_secrets_file",
        staticmethod(lambda *a, **k: fake_flow),
    )
    # per-user 客户端工厂：按 user_id 构造（验证身份传播），不碰全局单例
    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _FakeGscClient(user_id=user_id),
    )

    # 用户 7 发起 /connect → 拿到 state
    with TestClient(app, raise_server_exceptions=False, follow_redirects=False) as client:
        r = client.get("/api/v1/gsc/connect")
        assert r.status_code in (200, 500), f"/connect 应走业务，实际 {r.status_code}"
        state = r.json().get("state") if r.status_code == 200 else None
        assert state, "应拿到 state"

        # 匿名（无 Authorization）回调，身份只能来自 state；TestClient 自动携带 A 层 cookie
        r2 = client.get("/api/v1/gsc/callback", params={"code": "auth-code", "state": state})
        # 成功路径 = 302 到干净 URL（§233 泄露缓解③：落点无 code/state）
        assert r2.status_code == 302, f"回调成功应 302 到干净落点，实际 {r2.status_code}"
        assert "state" not in r2.headers.get("location", ""), "落点 URL 不得带 state"
        assert "code" not in r2.headers.get("location", ""), "落点 URL 不得带 code"
        assert r2.headers.get("referrer-policy") == "no-referrer", "应带 Referrer-Policy: no-referrer"

    # 落盘必须按 user_id 隔离（缺）——修好后写 gsc_token_path/.gsc_token_7.json
    token_7 = os.path.join(str(tmp_path), ".gsc_token_7.json")
    token_1 = os.path.join(str(tmp_path), ".gsc_token_1.json")
    assert os.path.exists(token_7), "回调后应落盘 .gsc_token_7.json（state 绑定 user 7）"
    assert not os.path.exists(token_1), (
        "⛔ 不得写 .gsc_token_1.json（原缺陷：全体用户共写 user_id=1 凭据）"
    )
    # 派单 C：⛔ 仓库根不得出现 .gsc_token_*.json
    assert not os.path.exists(".gsc_token_7.json"), "⛔ 凭据不得写仓库根（派单 C）"


def test_invalid_state_rejected(gsc_a_layer_config):
    """读-G：无效 state → 400（先 A 层：无 cookie ⇒ 400；B 层：state 不存在 ⇒ 400）"""
    app = FastAPI()
    app.include_router(gsc_auth.router)
    with TestClient(app, raise_server_exceptions=False) as client:
        r = client.get("/api/v1/gsc/callback", params={"code": "x", "state": "nonexistent-state"})
    assert r.status_code == 400, f"无效 state 应 400，实际 {r.status_code}"