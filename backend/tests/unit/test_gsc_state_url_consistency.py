#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC-STATE-01 回归：auth_url 的 state 必须与 Redis key / cookie HMAC 输入是同值。

缺陷（2026-11-29 线上实测 SAME: False）：
    google_auth_oauthlib.flow.Flow.authorization_url() 在未显式传 state 时，
    会把 state=None 透传给 requests_oauthlib.OAuth2Session.authorization_url()，
    后者 `state = state or self.new_state()` 自造一个随机 state 塞进 URL。
    ⇒ URL 里的 state ≠ 我们存的 Redis key ≠ gsc_state_fp cookie 的 HMAC 输入
    ⇒ 用户授权回调必然在 A 层（HMAC 不符）与 B 层（Redis 无此 key）双双 400。

本文件与既有 test_gsc_a_layer.py 的差别（鉴别力所在）：
    test_gsc_a_layer.py 把 flow.authorization_url 打桩成返回固定 URL，
    因此【感知不到】真实库对 state 的覆盖行为；
    这里用**真实 google_auth_oauthlib Flow**（临时假 client config，不联网）
    走真实解析器，才能对「未传 state=state」这一缺陷产生红例。
"""

import hashlib
import hmac as hmac_mod
import json
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------

@pytest.fixture
def env(monkeypatch, tmp_path):
    """真实 Flow 所需配置：真实凭据形状的假文件 + api_base_url + HMAC 密钥。"""
    from backend.core.settings import get_settings

    creds = {
        "installed": {
            "client_id": "test-client-id.apps.googleusercontent.com",
            "project_id": "test-project",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": "test-client-secret-not-a-real-credential",
            "redirect_uris": ["https://gsc-state01.test/api/v1/gsc/callback"],
        }
    }
    creds_path = tmp_path / "client_secret_test.json"
    creds_path.write_text(json.dumps(creds), encoding="utf-8")

    s = get_settings()
    monkeypatch.setattr(s, "api_base_url", "https://gsc-state01.test")
    monkeypatch.setattr(s, "gsc_state_hmac_secret", "test-only-gsc-hmac-secret-0123456789abcdef")
    monkeypatch.setattr(s, "gsc_token_path", str(tmp_path))
    monkeypatch.setattr(s, "gsc_credentials_path", str(creds_path))
    return s


class _FakeRedis:
    """记录 setex 的假 Redis：用于断言 B 层 key 与 URL state 同值。"""

    def __init__(self):
        self.keys: list[str] = []

    async def setex(self, key, ttl, value):
        self.keys.append(key)
        return True


@pytest.fixture
def fake_redis(monkeypatch):
    from backend.core import redis_config

    inst = _FakeRedis()

    async def _get_redis():
        return inst

    monkeypatch.setattr(redis_config, "get_redis", _get_redis)
    return inst


@pytest.fixture
def app(env):
    a = FastAPI()
    a.include_router(gsc_auth.router)
    a.dependency_overrides[get_current_user] = lambda: {
        "id": 9,
        "role": "user",
        "username": "u9",
    }
    return a


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False, follow_redirects=False)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def _url_state(auth_url: str) -> str:
    qs = parse_qs(urlparse(auth_url).query)
    assert qs.get("state"), f"auth_url 缺 state 参数: {auth_url}"
    return qs["state"][0]


def _fp(secret: str, state: str) -> str:
    return hmac_mod.new(secret.encode(), state.encode(), hashlib.sha256).hexdigest()


# ---------------------------------------------------------------------------
# B-1 / A-2：三处同值（URL state == 返回体 state == B 层 Redis key）
# ---------------------------------------------------------------------------

def test_connect_auth_url_state_matches_returned_state(client, env, fake_redis):
    """真实 Flow 下：auth_url 的 state == 返回体 state == Redis key 里的那个。"""
    r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 200, f"connect 应 200，实际 {r.status_code}: {r.text[:200]}"

    body = r.json()
    url_state = _url_state(body["auth_url"])

    # A-2 第一段：URL 里的 state 必须等于返回体顶层 state
    assert url_state == body["state"], (
        "auth_url 的 state 与返回体 state 不一致（GSC-STATE-01 缺陷复现）："
        f"url={url_state!r} body={body['state']!r}"
    )

    # A-2 第二段：B 层 Redis key 必须是同一个 state
    assert fake_redis.keys == [f"gsc:oauth:state:{url_state}"], (
        f"Redis 存储的 key 与 URL state 不一致：{fake_redis.keys}"
    )


def test_connect_cookie_hmac_matches_url_state(client, env):
    """C-3：gsc_state_fp cookie 的 HMAC 输入 == URL 中的 state。"""
    r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 200
    url_state = _url_state(r.json()["auth_url"])

    fp = client.cookies.get("gsc_state_fp")
    assert fp, "connect 必须种 gsc_state_fp cookie（A 层）"
    assert fp == _fp(env.gsc_state_hmac_secret, url_state), (
        "cookie 的 HMAC 输入不是 URL 里的 state ⇒ 回调 A 层必然 400"
    )


def test_connect_keeps_pkce_code_challenge(client):
    """A-4：显式传 state 后 PKCE 仍必须生效（S256 code_challenge 不丢）。"""
    r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 200
    qs = parse_qs(urlparse(r.json()["auth_url"]).query)
    assert qs.get("code_challenge_method") == ["S256"], qs
    assert qs.get("code_challenge"), "显式传 state 后 code_challenge 丢失"
    assert qs.get("access_type") == ["offline"], qs
    assert qs.get("scope") == ["https://www.googleapis.com/auth/webmasters.readonly"], qs


def test_connect_state_is_still_cryptographically_strong(client):
    """A-3：state 仍必须是长随机串（secrets.token_urlsafe(32) ⇒ 43 字符）。"""
    r = client.get("/api/v1/gsc/connect")
    state = r.json()["state"]
    assert len(state) >= 43, f"state 长度被削弱: {len(state)}"
    # 两次生成必须不同（不是固定值/弱随机）
    state2 = client.get("/api/v1/gsc/connect").json()["state"]
    assert state != state2


# ---------------------------------------------------------------------------
# C-2：回调不再立刻 400（只 mock token 交换，不真调 Google）
# ---------------------------------------------------------------------------

def test_callback_accepts_state_from_auth_url(client, env, monkeypatch):
    """带 auth_url 里的 state + 正确 cookie ⇒ 不再 400（A/B 双层通过）。

    仅把 fetch_token 打桩（禁真实调用 Google）；state/Redis/cookie 全走真实实现。
    """
    from unittest.mock import MagicMock

    from google_auth_oauthlib.flow import Flow as RealFlow

    monkeypatch.setattr(
        RealFlow, "fetch_token", lambda self, **kw: None, raising=True
    )

    class _Creds:
        token = "t"
        refresh_token = "rt"
        token_uri = "https://oauth2.googleapis.com/token"
        client_id = "cid"
        client_secret = "cs"
        scopes = ["x"]

    monkeypatch.setattr(RealFlow, "credentials", property(lambda self: _Creds()))

    class _GscClient:
        async def list_sites(self):
            return []

    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _GscClient(),
    )

    r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 200
    url_state = _url_state(r.json()["auth_url"])  # 用 URL 里的 state 回调（真实用户路径）

    fp = _fp(env.gsc_state_hmac_secret, url_state)
    r2 = client.get(
        "/api/v1/gsc/callback",
        params={"code": "code-x", "state": url_state},
        headers={"Cookie": f"gsc_state_fp={fp}"},
    )
    assert r2.status_code == 302, (
        f"带 auth_url state 回调应 302，实际 {r2.status_code}: {r2.text[:200]}"
    )
    location = r2.headers.get("location", "")
    assert url_state not in location, "302 Location 不得回显 state（泄露缓解）"
    assert "state=" not in location, f"302 Location 不得携带 state 查询参数: {location}"


def test_callback_rejects_replayed_state(client, env, monkeypatch):
    """A-3：B 层原子消费不变——同一 state 第二次回调必须 400（防重放）。"""
    from google_auth_oauthlib.flow import Flow as RealFlow

    monkeypatch.setattr(RealFlow, "fetch_token", lambda self, **kw: None)

    class _Creds:
        token = "t"
        refresh_token = "rt"
        token_uri = "https://oauth2.googleapis.com/token"
        client_id = "cid"
        client_secret = "cs"
        scopes = ["x"]

    monkeypatch.setattr(RealFlow, "credentials", property(lambda self: _Creds()))

    class _GscClient:
        async def list_sites(self):
            return []

    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _GscClient(),
    )

    r = client.get("/api/v1/gsc/connect")
    state = _url_state(r.json()["auth_url"])
    fp = _fp(env.gsc_state_hmac_secret, state)
    cookie = {"Cookie": f"gsc_state_fp={fp}"}

    first = client.get(
        "/api/v1/gsc/callback", params={"code": "c", "state": state}, headers=cookie
    )
    second = client.get(
        "/api/v1/gsc/callback", params={"code": "c", "state": state}, headers=cookie
    )
    assert first.status_code == 302, first.text[:200]
    assert second.status_code == 400, (
        f"重放同一 state 应 400（B 层原子消费），实际 {second.status_code}"
    )
