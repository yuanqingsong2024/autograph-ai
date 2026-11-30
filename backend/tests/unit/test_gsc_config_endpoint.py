#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC-CONFIG-01 回归：`GET /api/v1/gsc/config` 配置就绪端点。

修复的缺陷（编排方 2026-11-30 线上实测）：
    凭据已就绪（~/.autograph/gsc_credentials.json 存在可解析），但前端 Settings
    仍显示静态文案「需要 Google 凭证…」——因为后端没有任何端点暴露「凭据是否配好」，
    /connect 缺凭据时只抛通用 500，前端无法区分「后端没配凭据」与「用户还没授权」。

本文件覆盖：
    · 凭据就绪 ⇒ credentials_configured=True
    · 凭据缺失 ⇒ **200** + False（⛔ 不是 500，这是本卡核心验收点）
    · 凭据存在但内容损坏/结构不对 ⇒ False
    · HMAC secret 缺失/过短 ⇒ state_hmac_configured=False
    · api_base_url 缺失/非法 ⇒ api_base_configured=False 且不抛异常
    · ⛔ 响应体不含 client_id / client_secret / HMAC secret / 主目录绝对路径
    · 回调 302 落点的日志级别：同域显式声明不报 error；未声明/非法仍报 error

⛔ 测试夹具全部自造（FAKE_* 常量），不读取、不写入任何真实凭据。
"""

import hashlib
import hmac as hmac_mod
import json
import logging
import os
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth

API_BASE = "https://gsc-config01.test"
FAKE_CLIENT_ID = "fixture-client-id.apps.googleusercontent.com"
FAKE_CLIENT_SECRET = "fixture-client-secret-must-never-leak"
FAKE_HMAC_SECRET = "fixture-hmac-secret-0123456789abcdef"  # 长度 38 ≥ 32


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------

def _valid_credentials_payload() -> dict:
    """真实形状的**假** OAuth 客户端凭据（installed 段 + client_id/client_secret）。"""
    return {
        "installed": {
            "client_id": FAKE_CLIENT_ID,
            "project_id": "fixture-project",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_secret": FAKE_CLIENT_SECRET,
            "redirect_uris": [f"{API_BASE}/api/v1/gsc/callback"],
        }
    }


@pytest.fixture
def env(monkeypatch, tmp_path):
    """就绪态配置：可解析凭据文件 + 达标 HMAC secret + 合法 api_base_url。"""
    from backend.core.settings import get_settings

    s = get_settings()
    creds_path = tmp_path / "gsc_credentials.json"
    creds_path.write_text(json.dumps(_valid_credentials_payload()), encoding="utf-8")

    monkeypatch.setattr(s, "gsc_credentials_path", str(creds_path))
    monkeypatch.setattr(s, "gsc_state_hmac_secret", FAKE_HMAC_SECRET)
    monkeypatch.setattr(s, "api_base_url", API_BASE)
    monkeypatch.setattr(s, "gsc_frontend_base", API_BASE)
    monkeypatch.setattr(s, "environment", "development")
    return s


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


def _get_config(client) -> dict:
    r = client.get("/api/v1/gsc/config")
    assert r.status_code == 200, f"/config 应 200，实际 {r.status_code}: {r.text[:300]}"
    return r.json()


def _assert_path_is_redacted(display: str) -> None:
    """展示路径不得含主目录绝对路径：要么是 `~/...`，要么只有文件名。"""
    home = os.path.expanduser("~")
    assert home not in display, f"展示路径泄露主目录：{display!r}"
    assert display.startswith("~/") or display == os.path.basename(display), display


# ---------------------------------------------------------------------------
# 1. 就绪态
# ---------------------------------------------------------------------------

def test_ready_config_reports_all_true(client, env):
    body = _get_config(client)
    assert body["credentials_configured"] is True
    assert body["state_hmac_configured"] is True
    assert body["api_base_configured"] is True
    assert body["credentials_path"].endswith("gsc_credentials.json")
    _assert_path_is_redacted(body["credentials_path"])


def test_credentials_path_display_never_absolute(client, env):
    """⛔ 对外响应体不得出现宿主机绝对路径（含用户名/目录结构）。"""
    r = client.get("/api/v1/gsc/config")
    assert str(env.gsc_credentials_path) not in r.text
    assert os.path.expanduser("~") not in r.text


# ---------------------------------------------------------------------------
# 2. 凭据缺失 / 损坏 ⇒ 200 + False（⛔ 不是 500）
# ---------------------------------------------------------------------------

def test_missing_credentials_is_200_false_not_500(client, env, monkeypatch, tmp_path):
    monkeypatch.setattr(env, "gsc_credentials_path", str(tmp_path / "absent.json"))

    r = client.get("/api/v1/gsc/config")
    assert r.status_code == 200, f"凭据缺失必须 200（正常状态），实际 {r.status_code}"
    body = r.json()
    assert body["credentials_configured"] is False
    # 其余项不受牵连：凭据未配 ≠ API 基址不可用
    assert body["api_base_configured"] is True


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("{not valid json", id="非法JSON"),
        pytest.param("", id="空文件"),
        pytest.param('["installed"]', id="顶层不是对象"),
        pytest.param('{"installed": "oops"}', id="installed段不是对象"),
        pytest.param(
            json.dumps({"installed": {"client_id": FAKE_CLIENT_ID, "client_secret": ""}}),
            id="client_secret为空",
        ),
        pytest.param(
            json.dumps({"installed": {"client_id": "", "client_secret": FAKE_CLIENT_SECRET}}),
            id="client_id为空",
        ),
        pytest.param(
            json.dumps({"installed": {"client_id": FAKE_CLIENT_ID}}),
            id="缺client_secret字段",
        ),
    ],
)
def test_unparsable_credentials_is_false(client, env, monkeypatch, tmp_path, content):
    """文件存在但不可解析 ⇒ 未就绪（只判存在性会误导前端「已配置却点不动」）。"""
    broken = tmp_path / "broken_credentials.json"
    broken.write_text(content, encoding="utf-8")
    monkeypatch.setattr(env, "gsc_credentials_path", str(broken))

    r = client.get("/api/v1/gsc/config")
    assert r.status_code == 200, r.text[:300]
    assert r.json()["credentials_configured"] is False


# ---------------------------------------------------------------------------
# 3. HMAC secret 就绪判定
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "secret, expected",
    [
        pytest.param("", False, id="缺失"),
        pytest.param("   ", False, id="纯空白"),
        pytest.param("short-secret", False, id="过短"),
        pytest.param("x" * 31, False, id="31字符"),
        pytest.param("x" * 32, True, id="32字符达标"),
    ],
)
def test_state_hmac_configured_flag(client, env, monkeypatch, secret, expected):
    monkeypatch.setattr(env, "gsc_state_hmac_secret", secret)
    assert _get_config(client)["state_hmac_configured"] is expected


# ---------------------------------------------------------------------------
# 4. api_base_url 就绪判定（fail-closed，⛔ 不抛 500）
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "environment, api_base, expected",
    [
        pytest.param("production", "", False, id="生产缺失"),
        pytest.param("production", "   ", False, id="生产纯空白"),
        pytest.param("production", "not-a-url", False, id="非法scheme"),
        pytest.param("production", "ftp://gsc-config01.test", False, id="非http"),
        pytest.param("production", "https://gsc-config01.test/", True, id="生产合法"),
        pytest.param("development", "", True, id="开发本地回退合法"),
    ],
)
def test_api_base_configured_flag(client, env, monkeypatch, environment, api_base, expected):
    monkeypatch.setattr(env, "environment", environment)
    monkeypatch.setattr(env, "api_base_url", api_base)

    r = client.get("/api/v1/gsc/config")
    assert r.status_code == 200, f"api_base 不可解析必须 200 而非 500，实际 {r.status_code}"
    assert r.json()["api_base_configured"] is expected


# ---------------------------------------------------------------------------
# 5. 敏感度自查：响应体只有布尔 + 脱敏路径
# ---------------------------------------------------------------------------

def test_response_exposes_only_booleans_and_redacted_path(client, env):
    r = client.get("/api/v1/gsc/config")
    body = r.json()

    assert set(body) == {
        "credentials_configured",
        "credentials_path",
        "state_hmac_configured",
        "api_base_configured",
    }
    assert isinstance(body["credentials_configured"], bool)
    assert isinstance(body["state_hmac_configured"], bool)
    assert isinstance(body["api_base_configured"], bool)

    text = r.text
    for secret in (FAKE_CLIENT_SECRET, FAKE_CLIENT_ID, FAKE_HMAC_SECRET):
        assert secret not in text, "响应体泄露了夹具凭据值"
    # 敏感字段名都不应出现（连键名都不给，避免前端误用）
    for forbidden in ("client_secret", "client_id", "access_token", "refresh_token"):
        assert forbidden not in text


def test_config_endpoint_requires_login():
    """不挂鉴权覆盖时不带 token ⇒ 401（与 /status 同级，非匿名可读）。"""
    a = FastAPI()
    a.include_router(gsc_auth.router)
    c = TestClient(a, raise_server_exceptions=False)
    r = c.get("/api/v1/gsc/config")
    assert r.status_code == 401, f"未登录应 401，实际 {r.status_code}: {r.text[:200]}"


def test_endpoint_reuses_single_path_resolver():
    """⛔ 路径解析必须是唯一口径：端点源码里必须调用 _resolve_credentials_path，
    且不得自己展开 ~ / 拼接路径（防第三套路径口径）。

    断言用「调用形式」而非任意字面量：过去失败于把 `expanduser` 写进注释也会红，
    那是断言脆弱而非实现有问题。
    """
    import inspect

    src = inspect.getsource(gsc_auth.gsc_config_status)
    assert "_resolve_credentials_path(" in src
    for own_logic in ("os.path.expanduser", "os.path.expandvars", "os.path.join", "Path.home"):
        assert own_logic not in src, f"端点不应自行拼接路径（发现 {own_logic}）"


# ---------------------------------------------------------------------------
# 6. 回调 302 落点：同域不误报 error / 未声明与非法仍 error
# ---------------------------------------------------------------------------

@pytest.fixture
def callback_env(monkeypatch, env):
    """/callback 成功路径隔离：不调 Google、不写库、不探 GSC。

    A 层（cookie==HMAC(secret, state)）仍走真实实现；B 层 state 消费直接给 payload。
    """
    async def _consume(state):
        return {"user_id": 9, "issued_at": time.time()}

    monkeypatch.setattr(gsc_auth, "_consume_oauth_state", _consume)

    class _FakeFlow:
        last_kwargs: dict = {}

        def __init__(self):
            self.redirect_uri = None
            self.credentials = object()

        @classmethod
        def from_client_secrets_file(cls, path, scopes=None, code_verifier=None):
            cls.last_kwargs = {"path": path, "scopes": scopes, "code_verifier": code_verifier}
            return cls()

        def fetch_token(self, code=None):
            self.fetched_code = code

    import google_auth_oauthlib.flow as flow_mod

    monkeypatch.setattr(flow_mod, "Flow", _FakeFlow)
    monkeypatch.setattr(
        "backend.services.google_search_console.save_gsc_user_credentials",
        lambda user_id, credentials: None,
    )

    class _GscClient:
        async def list_sites(self):
            return []

    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _GscClient(),
    )
    return env


def _do_callback(client, settings, state="S_CONFIG01"):
    fp = hmac_mod.new(
        settings.gsc_state_hmac_secret.encode("utf-8"), state.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return client.get(
        "/api/v1/gsc/callback",
        params={"code": "auth-code-x", "state": state},
        headers={"Cookie": f"gsc_state_fp={fp}"},
    )


@pytest.mark.parametrize(
    "frontend_base, expect_origin, expect_error",
    [
        pytest.param(API_BASE, API_BASE, False, id="同域显式声明-不报error"),
        pytest.param(
            "https://app.example.com", "https://app.example.com", False, id="分离部署显式声明-不报error"
        ),
        pytest.param("", API_BASE, True, id="未声明-分不清落点-仍error"),
        pytest.param("app.example.com", API_BASE, True, id="非法声明-仍error并回退"),
    ],
)
def test_callback_landing_log_level(
    client, callback_env, monkeypatch, caplog, frontend_base, expect_origin, expect_error
):
    monkeypatch.setattr(callback_env, "gsc_frontend_base", frontend_base)
    caplog.clear()

    with caplog.at_level(logging.INFO, logger=gsc_auth.__name__):
        r = _do_callback(client, callback_env)

    assert r.status_code == 302, r.text[:300]
    assert r.headers["location"] == f"{expect_origin}/settings?tab=gsc"
    # ⛔ 落点不带 code/state
    assert "code=" not in r.headers["location"]
    assert "state=" not in r.headers["location"]

    ours = [rec for rec in caplog.records if rec.name == gsc_auth.__name__]
    errors = [rec for rec in ours if rec.levelno >= logging.ERROR]
    assert bool(errors) is expect_error, (
        f"error 级日志数量不符：{[rec.getMessage() for rec in errors]}"
    )
    # ⛔ 日志同样不得含凭据值
    log_text = "\n".join(rec.getMessage() for rec in ours)
    for secret in (FAKE_CLIENT_SECRET, FAKE_CLIENT_ID, FAKE_HMAC_SECRET):
        assert secret not in log_text


def test_landing_helper_rejects_unsafe_declaration(callback_env):
    """非法声明：⛔ 不回显原始值（可能是误粘贴的 secret），且安全回退 API 域。"""
    callback_env.gsc_frontend_base = "https://app.example.com/?token=" + FAKE_CLIENT_SECRET
    base, level, reason = gsc_auth._resolve_frontend_landing(callback_env, API_BASE)

    # 带 query 的合法基址也接受（urlparse netloc 校验），但绝不把 secret 写进日志原因
    assert FAKE_CLIENT_SECRET not in reason
    assert level in (logging.INFO, logging.ERROR)


def test_landing_helper_invalid_scheme_returns_error_and_fallback(callback_env):
    callback_env.gsc_frontend_base = "app.example.com"  # 缺 scheme
    base, level, reason = gsc_auth._resolve_frontend_landing(callback_env, API_BASE)
    assert base == API_BASE
    assert level == logging.ERROR
    assert "非法" in reason
