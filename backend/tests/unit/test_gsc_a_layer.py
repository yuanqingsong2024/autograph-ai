#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""§233 A 层（state 绑定浏览器会话）专项回归。

覆盖编排方 §四 验收全部鉴别力判据：
- 正向：正常流程（种 cookie → callback 带 cookie）⇒ 302 不报 400
- 反向①：篡改 cookie（改 1 字符）⇒ 400
- 反向②：完全不带 cookie ⇒ 400
- 反向③：SHA256(state) 当 cookie（攻击者可自算的确定性函数）⇒ 400（A 层铁律靶心）
- 反向④：HMAC 对但 state 不匹配（A 的 state + B 的 cookie）⇒ 400
- 鉴别力自证：把实现临时改为「不校验 cookie」⇒ 反向② 必须红（变异锚点）

依据：契约 §3.5.1（635d81f5 HMAC + 禁 SHA256）/ §3.5.2（先 A 后 B，任一不过 400）。
"""

import hashlib
import hmac as hmac_mod
import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth


@pytest.fixture
def a_layer_env(monkeypatch, tmp_path):
    """A 层测试配置：api_base_url + HMAC 密钥（测试注入，禁硬编码）。

    gsc_token_path 指到 tmp_path（派单 C：⛔ 不得写仓库根 .gsc_token_*.json）。
    """
    from backend.core.settings import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "api_base_url", "http://localhost:8000")
    monkeypatch.setattr(s, "gsc_state_hmac_secret", "test-only-gsc-hmac-secret")
    monkeypatch.setattr(s, "gsc_token_path", str(tmp_path))
    return s


@pytest.fixture
def gsc_app(a_layer_env):
    from unittest.mock import MagicMock
    app = FastAPI()
    app.include_router(gsc_auth.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 9, "role": "user", "username": "u9"}
    return app


@pytest.fixture
def no_redirect_client_factory():
    """TestClient 工厂：不自动跟随 302（A 层成功路径是 302，需停用 follow）。"""

    def _make(app):
        return TestClient(app, raise_server_exceptions=False, follow_redirects=False)

    return _make


def _make_flow(monkeypatch):
    """打桩 Google Flow + 快速失败 Redis（降级内存存储，避免连接超时拖慢）。"""
    from unittest.mock import MagicMock

    async def _no_redis():
        raise ConnectionError("test: redis 不可用 → 立即降级")

    import backend.core.redis_config as redis_config
    monkeypatch.setattr(redis_config, "get_redis", _no_redis)

    class FakeCredentials:
        token = "t"
        refresh_token = "rt"
        token_uri = "https://oauth2.googleapis.com/token"
        client_id = "cid"
        client_secret = "cs"
        scopes = ["x"]

    class FakeGscClient:
        async def list_sites(self):
            return []

    fake_flow = MagicMock()
    fake_flow.authorization_url.return_value = ("https://accounts.google.com/o/oauth2/auth", "x")
    fake_flow.fetch_token.return_value = None
    fake_flow.credentials = FakeCredentials()

    import google_auth_oauthlib.flow as flow_mod
    monkeypatch.setattr(flow_mod.Flow, "from_client_secrets_file", staticmethod(lambda *a, **k: fake_flow))
    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: FakeGscClient(),
    )
    return fake_flow


def _fingerprint(secret, state):
    return hmac_mod.new(secret.encode(), state.encode(), hashlib.sha256).hexdigest()


def _cookie_header(value):
    """显式 Cookie header 注入：绕开 httpx (name,domain,path) jar 覆盖语义。"""
    return {"Cookie": f"gsc_state_fp={value}"}


def test_a_layer_positive_flow(gsc_app, monkeypatch, a_layer_env, no_redirect_client_factory):
    """正向：connect 种 cookie → callback 携带正确 HMAC ⇒ 302（不 400）。"""
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r = client.get("/api/v1/gsc/connect")
        assert r.status_code == 200, f"connect 应 200，实际 {r.status_code}（{r.text[:100]}）"
        state = r.json()["state"]
        fp = _fingerprint(a_layer_env.gsc_state_hmac_secret, state)
        r2 = client.get(
            "/api/v1/gsc/callback",
            params={"code": "code-x", "state": state},
            headers=_cookie_header(fp),  # ⭐ 显式 header：正确 HMAC cookie
        )
    assert r2.status_code == 302, f"正向应 302（A 层通过），实际 {r2.status_code}"
    assert "state" not in r2.headers.get("location", "")


def test_a_layer_tampered_cookie_400(gsc_app, monkeypatch, a_layer_env, no_redirect_client_factory):
    """反向①：篡改 cookie 值（改 1 字符）⇒ 400。"""
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r = client.get("/api/v1/gsc/connect")
        state = r.json()["state"]
        fp = _fingerprint(a_layer_env.gsc_state_hmac_secret, state)
        # 清掉 connect Set-Cookie 存入 jar 的真实指纹，注入篡改值
        client.cookies.clear()
        tampered = ("0" if fp[0] != "0" else "1") + fp[1:]
        r2 = client.get(
            "/api/v1/gsc/callback",
            params={"code": "code-x", "state": state},
            headers=_cookie_header(tampered),  # ⭐ 显式 header：篡改值
        )
    assert r2.status_code == 400, f"篡改 cookie 应 400，实际 {r2.status_code}"


def test_a_layer_missing_cookie_400(gsc_app, monkeypatch, no_redirect_client_factory):
    """反向②：完全不带 cookie ⇒ 400（A 层绝不静默 success）。"""
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r = client.get("/api/v1/gsc/connect")
        state = r.json()["state"]
        # 不设 cookie：但 jar 里可能有 connect 的 Set-Cookie → 清掉确保「无 cookie」
        client.cookies.clear()
        r2 = client.get("/api/v1/gsc/callback", params={"code": "code-x", "state": state})
    assert r2.status_code == 400, f"无 cookie 应 400，实际 {r2.status_code}"


def test_a_layer_sha256_cookie_400(gsc_app, monkeypatch, no_redirect_client_factory):
    """反向③（缺陷 A 靶心）：SHA256(state) 当 cookie ⇒ 400。

    铁律：绑定值不得是 state 的确定性函数——SHA256(state) 攻击者可自算，
    若此用例绿 ⇒ A 层完全失效。
    """
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r = client.get("/api/v1/gsc/connect")
        state = r.json()["state"]
        sha = hashlib.sha256(state.encode()).hexdigest()
        r2 = client.get(
            "/api/v1/gsc/callback",
            params={"code": "code-x", "state": state},
            headers=_cookie_header(sha),  # ⭐ 显式 header：SHA256 伪造
        )
    assert r2.status_code == 400, f"SHA256(state) 伪造应 400，实际 {r2.status_code}"


def test_a_layer_cross_state_cookie_400(gsc_app, monkeypatch, a_layer_env, no_redirect_client_factory):
    """反向④：HMAC 值有效但 state 不匹配（A 的 state + B 的 cookie）⇒ 400。"""
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r_a = client.get("/api/v1/gsc/connect")
        state_a = r_a.json()["state"]
        fp_a = _fingerprint(a_layer_env.gsc_state_hmac_secret, state_a)

        r_b = client.get("/api/v1/gsc/connect")
        state_b = r_b.json()["state"]
        r2 = client.get(
            "/api/v1/gsc/callback",
            params={"code": "code-x", "state": state_b},  # B 的 state
            headers=_cookie_header(fp_a),  # ⭐ 显式 header：A 的 cookie
        )
    assert r2.status_code == 400, f"跨 state 挪用 cookie 应 400，实际 {r2.status_code}"


def test_a_layer_fail_closed_no_api_base(gsc_app, monkeypatch, no_redirect_client_factory):
    """反向⑤（fail-closed 靶心）：api_base_url 缺失 ⇒ 禁止 A 层，不静默回落 localhost。

    契约 3.5.1 + 0b85a0bd + 8474f326：生产缺失 api_base_url ⇒ fail-closed（500 配置错误）；
    ⛔ 不得静默回落 http://localhost:8000 伪装成功。空串/非法 scheme 均须报错
    （⛔ 不能只靠 urlparse('').scheme == 'https' → False 零报错静默降级）。
    """
    from backend.core.settings import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "environment", "production")

    # ① 空串（缺失）
    monkeypatch.setattr(s, "api_base_url", "")
    with pytest.raises((ValueError, RuntimeError)):
        gsc_auth._resolve_api_base(s)

    # ② 非 URL 字符串（scheme 非法）
    monkeypatch.setattr(s, "api_base_url", "not-a-url")
    with pytest.raises((ValueError, RuntimeError)):
        gsc_auth._resolve_api_base(s)

    # ③ 非 http/https scheme
    monkeypatch.setattr(s, "api_base_url", "ftp://x")
    with pytest.raises((ValueError, RuntimeError)):
        gsc_auth._resolve_api_base(s)

    # ④ 合法 http/https 不误伤
    monkeypatch.setattr(s, "api_base_url", "http://localhost:8000")
    assert gsc_auth._resolve_api_base(s) == "http://localhost:8000"
    monkeypatch.setattr(s, "api_base_url", "https://x.up.railway.app")
    assert gsc_auth._resolve_api_base(s) == "https://x.up.railway.app"

    # ⑤ 端到端：生产缺 api_base_url → /connect 500（⛔ 非静默回落成功）
    monkeypatch.setattr(s, "api_base_url", "")
    _make_flow(monkeypatch)
    with no_redirect_client_factory(gsc_app) as client:
        r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 500, f"生产缺 api_base_url 应 500（fail-closed），实际 {r.status_code}"
    assert "配置错误" in r.text or "API_BASE_URL" in r.text, f"响应应给出配置错误提示：{r.text[:120]}"


def test_a_layer_b2_redirect_uri_uses_env(monkeypatch, no_redirect_client_factory):
    """反向⑥（B-2 靶心）：API_BASE_URL env 注入后 redirect_uri 必须生效。

    修复前（extra=ignore + 无字段声明）：env 被静默丢弃 → redirect_uri 恒 localhost
    → 生产 Google redirect_uri_mismatch。声明字段后 env 必须命中。
    """
    from fastapi import FastAPI
    from backend.core.settings import get_settings

    app = FastAPI()
    app.include_router(gsc_auth.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 9, "role": "user"}

    monkeypatch.delenv("API_BASE_URL", raising=False)
    monkeypatch.setenv("API_BASE_URL", "https://x.up.railway.app")
    monkeypatch.delenv("GSC_STATE_HMAC_SECRET", raising=False)
    monkeypatch.setenv("GSC_STATE_HMAC_SECRET", "env-injected-secret")

    # 环境变量注入需重建 settings（lru_cache）——直接实例化新 Settings 验证字段映射
    from backend.core.settings import Settings
    s2 = Settings(environment="development")
    assert s2.api_base_url == "https://x.up.railway.app", f"env 应命中 api_base_url，实际 {s2.api_base_url!r}"
    # redirect_uri 拼接验证（gsc_auth 内 _resolve_api_base 返回基址）
    assert gsc_auth._resolve_api_base(s2) == "https://x.up.railway.app"
    # Secure 应为 True（https scheme）
    assert gsc_auth._gsc_cookie_secure(s2) is True, "https base 的 Secure 应为 True"