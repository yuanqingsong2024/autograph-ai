#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC-PKCE-01 回归：/connect 生成的 PKCE `code_verifier` 必须原样出现在
/callback 的 token 交换请求体里，且其 S256 摘要 == 授权 URL 里的 code_challenge。

缺陷（父任务 GSC-STATE-01 实测复现）：
    /connect 的授权 URL 含 code_challenge_method=S256 + code_challenge，
    但 gsc_callback 用【全新 Flow】构造（code_verifier=None）⇒
    flow.py:288 kwargs.setdefault("code_verifier", None) ⇒ oauthlib 请求体
    只有 code/grant_type/redirect_uri ⇒ Google 会以 invalid_grant 拒绝。

本文件与既有 test_gsc_state_url_consistency.py 的差别（鉴别力所在）：
    那个文件只断言 URL 里有 code_challenge（PKCE 已生效），并把 fetch_token 打桩；
    这里【真的起一个本地 HTTP 假 token 端点】，让**真实 google_auth_oauthlib Flow**
    真发一次 POST，断言 body 里的 code_verifier == S256 逆算 == /connect 的
    code_challenge。⛔ 不调 Google：token_uri 指向 127.0.0.1 随机端口。
"""

import hashlib
import hmac as hmac_mod
import json
import threading
from base64 import urlsafe_b64encode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth

SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


# ---------------------------------------------------------------------------
# 本地假 token 端点（真实 HTTP，真实 Flow 会真的 POST 过来）
# ---------------------------------------------------------------------------

class _TokenEndpoint:
    """记录 fetch_token 的 POST 请求体，返回一份合法 token JSON。"""

    def __init__(self):
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_POST(self):  # noqa: N802 - http.server 约定
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length).decode("utf-8")
                outer.requests.append(
                    {"path": self.path, "body": body, "headers": dict(self.headers)}
                )
                payload = json.dumps(
                    {
                        "access_token": "fake-access-token",
                        "expires_in": 3600,
                        "token_type": "Bearer",
                        "refresh_token": "fake-refresh-token",
                        "scope": SCOPE,
                    }
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, fmt, *args):  # 静默：不污染 pytest 输出
                return

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/token"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def forms(self) -> list[dict]:
        """把捕获到的请求体解析成 dict（oauthlib 用 application/x-www-form-urlencoded）。"""
        return [parse_qs(r["body"]) for r in self.requests]


@pytest.fixture
def token_endpoint():
    ep = _TokenEndpoint().start()
    try:
        yield ep
    finally:
        ep.stop()


@pytest.fixture(autouse=True)
def _local_test_env(monkeypatch):
    """确保 127.0.0.1 的 token 请求不被宿主 HTTP_PROXY 劫持；并允许 oauthlib 走
    本地 http 假端点（生产真端点恒为 https，此开关仅测试内生效）。"""
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("OAUTHLIB_INSECURE_TRANSPORT", "1")


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------

@pytest.fixture
def env(monkeypatch, tmp_path, token_endpoint):
    """真实 Flow 所需配置：真实形状的假凭据（token_uri → 本地假端点）+ 密钥 + 基址。"""
    from backend.core.settings import get_settings

    creds = {
        "installed": {
            "client_id": "test-client-id.apps.googleusercontent.com",
            "project_id": "test-project",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": token_endpoint.url,  # ⛔ 不指向 Google
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": "test-client-secret-not-a-real-credential",
            "redirect_uris": ["https://gsc-pkce01.test/api/v1/gsc/callback"],
        }
    }
    creds_path = tmp_path / "client_secret_test.json"
    creds_path.write_text(json.dumps(creds), encoding="utf-8")

    s = get_settings()
    monkeypatch.setattr(s, "api_base_url", "https://gsc-pkce01.test")
    monkeypatch.setattr(
        s, "gsc_state_hmac_secret", "test-only-gsc-hmac-secret-0123456789abcdef"
    )
    monkeypatch.setattr(s, "gsc_token_path", str(tmp_path))
    monkeypatch.setattr(s, "gsc_credentials_path", str(creds_path))

    # 隔离进程内降级存储：避免用例间串扰
    gsc_auth._oauth_states.clear()
    yield s
    gsc_auth._oauth_states.clear()


class _FakeRedis:
    """忠实记录 setex / 原子 eval（GET+DEL）的假 Redis。"""

    def __init__(self):
        self.data: dict[str, str] = {}
        self.setex_calls: list[tuple] = []

    async def setex(self, key, ttl, value):
        self.setex_calls.append((key, ttl, value))
        self.data[key] = value
        return True

    async def eval(self, script, numkeys, key, *args):
        value = self.data.get(key)
        if value is not None:
            self.data.pop(key, None)
        return value


@pytest.fixture
def fake_redis(monkeypatch):
    from backend.core import redis_config

    inst = _FakeRedis()

    async def _get_redis():
        return inst

    monkeypatch.setattr(redis_config, "get_redis", _get_redis)
    return inst


@pytest.fixture
def redis_down(monkeypatch):
    """Redis 不可用 ⇒ 走进程内存降级路径。"""
    from backend.core import redis_config

    async def _no_redis():
        raise ConnectionError("test: redis 不可用 → 立即降级")

    monkeypatch.setattr(redis_config, "get_redis", _no_redis)
    return None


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


@pytest.fixture(autouse=True)
def _stub_gsc_client(monkeypatch):
    """回调成功后的 list_sites 探活属既有逻辑，这里只隔离外网（不测该层）。"""

    class _GscClient:
        async def list_sites(self):
            return []

    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _GscClient(),
    )


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def _s256(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return urlsafe_b64encode(digest).decode().rstrip("=")


def _fp(secret: str, state: str) -> str:
    return hmac_mod.new(secret.encode(), state.encode(), hashlib.sha256).hexdigest()


def _qs(auth_url: str) -> dict:
    return parse_qs(urlparse(auth_url).query)


def _cookie(env, state: str) -> dict:
    return {"Cookie": f"gsc_state_fp={_fp(env.gsc_state_hmac_secret, state)}"}


def _connect(client):
    r = client.get("/api/v1/gsc/connect")
    assert r.status_code == 200, f"connect 应 200，实际 {r.status_code}: {r.text[:200]}"
    body = r.json()
    return body, _qs(body["auth_url"])


# ---------------------------------------------------------------------------
# B-1：code_challenge == S256(回调实际发送的 code_verifier)
# ---------------------------------------------------------------------------

def test_callback_token_request_carries_verifier_matching_code_challenge(
    client, env, fake_redis, token_endpoint
):
    """Redis 路径：真实 Flow 真发 POST，body 含 code_verifier 且 == S256 逆算。"""
    body, auth_qs = _connect(client)

    # ① /connect 的授权 URL 仍声明 PKCE（A-2：不削弱 PKCE）
    assert auth_qs["code_challenge_method"] == ["S256"], auth_qs
    challenge = auth_qs["code_challenge"][0]

    # ② verifier 与 state 同 payload 落库（A-1），TTL 与 state 一致
    state = body["state"]
    assert len(fake_redis.setex_calls) == 1, "state 只允许写一次（B 层原子消费语义）"
    key, ttl, raw = fake_redis.setex_calls[0]
    assert key == f"gsc:oauth:state:{state}"
    assert ttl == 600, f"verifier 的 TTL 必须与 state 一致（600s），实际 {ttl}"
    stored = json.loads(raw)
    verifier = stored.get("code_verifier")
    assert verifier, f"state payload 缺 code_verifier：{sorted(stored)}"
    assert _s256(verifier) == challenge, (
        "授权 URL 的 code_challenge != S256(落库的 code_verifier)"
    )

    # ③ 回调：真实 Flow 真的把 code_verifier POST 到 token 端点
    r2 = client.get(
        "/api/v1/gsc/callback",
        params={"code": "auth-code-x", "state": state},
        headers=_cookie(env, state),
    )
    assert r2.status_code == 302, f"回调应 302，实际 {r2.status_code}: {r2.text[:200]}"
    assert len(token_endpoint.requests) == 1, "应恰好一次 token 交换请求"
    form = token_endpoint.forms()[0]

    assert "code_verifier" in form, (
        f"token 请求体缺 code_verifier（GSC-PKCE-01 缺陷复现）：{sorted(form)}"
    )
    assert form["code_verifier"][0] == verifier, "回调发送的 verifier 与 connect 生成的不一致"
    assert _s256(form["code_verifier"][0]) == challenge, (
        "回调发送的 verifier 的 S256 != 授权 URL 的 code_challenge"
    )
    assert form["code"] == ["auth-code-x"]
    assert form["grant_type"] == ["authorization_code"]
    assert form["redirect_uri"] == [f"{env.api_base_url}/api/v1/gsc/callback"]


# ---------------------------------------------------------------------------
# A-1：内存降级路径同样携带 verifier
# ---------------------------------------------------------------------------

def test_memory_fallback_carries_verifier(client, env, redis_down, token_endpoint):
    """Redis 不可用 ⇒ 进程内存降级也必须存 verifier 并在回调发送。"""
    body, auth_qs = _connect(client)
    state = body["state"]
    challenge = auth_qs["code_challenge"][0]

    payload = gsc_auth._oauth_states.get(state)
    assert payload is not None, "Redis 不可用时应降级写入进程内存"
    verifier = payload.get("code_verifier")
    assert verifier, f"降级 payload 缺 code_verifier：{sorted(payload)}"
    assert _s256(verifier) == challenge

    r2 = client.get(
        "/api/v1/gsc/callback",
        params={"code": "auth-code-mem", "state": state},
        headers=_cookie(env, state),
    )
    assert r2.status_code == 302, r2.text[:200]
    form = token_endpoint.forms()[0]
    assert form.get("code_verifier", [None])[0] == verifier
    assert _s256(form["code_verifier"][0]) == challenge


# ---------------------------------------------------------------------------
# A-3：原子消费语义不变（verifier 随 payload 一起取出，二次消费 None）
# ---------------------------------------------------------------------------

def test_verifier_consumed_atomically_with_state(monkeypatch, fake_redis):
    """_consume_oauth_state 一次取出 payload（含 verifier），二次消费必须 None。"""
    import asyncio

    async def _run():
        await gsc_auth._store_oauth_state("S_PKCE", 7, "v" * 128)
        first = await gsc_auth._consume_oauth_state("S_PKCE")
        second = await gsc_auth._consume_oauth_state("S_PKCE")
        return first, second

    first, second = asyncio.run(_run())
    assert first is not None and first["code_verifier"] == "v" * 128
    assert second is None, "二次消费必须 None（防重放）"


def test_callback_replay_does_not_repost_token(client, env, fake_redis, token_endpoint):
    """重放同一 state：第二次 400 且不再向 token 端点发请求。"""
    body, _ = _connect(client)
    state = body["state"]
    params = {"code": "auth-code-replay", "state": state}

    first = client.get("/api/v1/gsc/callback", params=params, headers=_cookie(env, state))
    second = client.get("/api/v1/gsc/callback", params=params, headers=_cookie(env, state))
    assert first.status_code == 302
    assert second.status_code == 400
    assert len(token_endpoint.requests) == 1, "重放不得再兑换 token"


# ---------------------------------------------------------------------------
# A-2：不削弱 PKCE / 不泄露 verifier
# ---------------------------------------------------------------------------

def test_verifier_never_logged(client, env, fake_redis, token_endpoint, caplog):
    """verifier 不得进【本模块】日志（它是短生命周期秘密）。

    判据范围说明：只看 `backend.routers.gsc_auth`（我们自己写的代码）。
    `requests_oauthlib` 在 **DEBUG** 级会把 token 请求体整行打出来（含
    code_verifier），这是库行为、生产默认 INFO 不触发——作为残留风险在交接
    报告里显式登记，⛔ 不在本卡范围内改第三方日志级别。
    """
    import logging

    caplog.set_level(logging.DEBUG)
    body, _ = _connect(client)
    state = body["state"]
    verifier = json.loads(fake_redis.data[f"gsc:oauth:state:{state}"])["code_verifier"]

    client.get(
        "/api/v1/gsc/callback",
        params={"code": "auth-code-log", "state": state},
        headers=_cookie(env, state),
    )
    our_records = [r for r in caplog.records if r.name == gsc_auth.__name__]
    our_text = "\n".join(r.getMessage() for r in our_records)
    assert verifier, "verifier 应已生成"
    assert verifier not in our_text, "backend.routers.gsc_auth 把 code_verifier 写进了日志"


def test_pkce_not_disabled_in_source():
    """A-2 静态判据：⛔ 不得用 autogenerate_code_verifier=False 关掉 PKCE。"""
    import inspect

    src = inspect.getsource(gsc_auth)
    assert "autogenerate_code_verifier=False" not in src
    assert "autogenerate_code_verifier =False" not in src


def test_consistent_guard_is_fail_closed():
    """fail-closed：URL 有 code_challenge 却拿不到 verifier ⇒ 立刻拒绝（不静默放行）。"""
    url = "https://accounts.google.com/o/oauth2/auth?code_challenge=abc123&code_challenge_method=S256"

    with pytest.raises(RuntimeError):
        gsc_auth._assert_pkce_verifier_consistent(url, None)

    # 无 code_challenge（如测试替身的固定 URL）⇒ 不误伤
    gsc_auth._assert_pkce_verifier_consistent("https://accounts.google.com/o/oauth2/auth", None)
    # 有 challenge 且有 verifier ⇒ 通过
    gsc_auth._assert_pkce_verifier_consistent(url, "v" * 128)
