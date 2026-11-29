#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC-TOKEN-SEC-01 回归：GSC 用户 token 明文落盘缺陷。

缺陷原形态（backend/routers/gsc_auth.py 回调端点）：
    token_data = {"token": ..., "refresh_token": ..., "client_secret": ...}
    with open(token_path, 'w') as f: json.dump(token_data, f)
⇒ 长期有效的 refresh_token 与服务器端 OAuth client_secret 以明文落盘，
  且默认 umask 下文件是 644（同机其他用户可读）。

本文件断言（验收 A-1/A-2/A-4/A-5/A-7/A-8）：
- 落盘文件字节里【不含】明文 refresh_token / access token / client_secret
- 落盘文件权限 = 600
- get_gsc_client_for_user(user_id) 仍能读回可用凭据（client_secret 从服务器端
  凭据文件注入，不再逐用户重复存）
- 旧明文格式文件可读 + 自动就地迁移，不静默丢弃已授权连接
- 密钥缺失时 fail-closed（⛔ 绝不退回明文落盘）
- 日志里不出现任何凭据明文

⚠️ 断言里出现的 canary 都是本用例自造的假值（D-3：不得写入真实凭据）。
"""

import json
import os
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# canary：一旦出现在落盘文件/日志里即判定泄露
ACCESS_CANARY = "ACCESS-CANARY-ya29.do-not-persist-plain"
REFRESH_CANARY = "REFRESH-CANARY-1//do-not-persist-plain"
CLIENT_SECRET_CANARY = "CLIENT-SECRET-CANARY-do-not-persist-plain"
CLIENT_ID = "canary-client-id.apps.googleusercontent.com"


class _FakeCredentials:
    """打桩的 google.oauth2.credentials.Credentials（回调里 flow.credentials 的形态）"""

    token = ACCESS_CANARY
    refresh_token = REFRESH_CANARY
    token_uri = "https://oauth2.googleapis.com/token"
    client_id = CLIENT_ID
    client_secret = CLIENT_SECRET_CANARY
    scopes = ["https://www.googleapis.com/auth/webmasters.readonly"]


class _FakeGscClient:
    def __init__(self, user_id=None):
        self.user_id = user_id

    async def list_sites(self):
        return []


@pytest.fixture
def gsc_token_store_env(monkeypatch, tmp_path):
    """GSC token 存储测试环境：token 目录/凭据文件/密钥全部指到临时区。

    D-5：显式清掉 REDIS_PASSWORD / GSC_TOKEN_ENCRYPTION_KEY 等外部环境，
    避免命中主仓 .env 造成行为不确定。
    """
    from backend.core.settings import get_settings

    s = get_settings()
    creds_file = tmp_path / "gsc_credentials.json"
    creds_file.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET_CANARY,
                    "redirect_uris": ["http://localhost:8000/api/v1/gsc/callback"],
                }
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(s, "gsc_token_path", str(tmp_path / "gsc_tokens"))
    monkeypatch.setattr(s, "gsc_credentials_path", str(creds_file))
    monkeypatch.setattr(s, "gsc_state_hmac_secret", "test-only-token-store-secret")
    monkeypatch.setattr(s, "api_base_url", "http://localhost:8000")
    monkeypatch.delenv("GSC_TOKEN_ENCRYPTION_KEY", raising=False)
    monkeypatch.delenv("REDIS_PASSWORD", raising=False)
    return s


def _token_path(user_id: int = 7) -> str:
    from backend.services.google_search_console import resolve_gsc_token_path

    return resolve_gsc_token_path(user_id)


def _file_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_saved_token_file_has_no_plaintext_credentials(gsc_token_store_env):
    """A-1/A-5：落盘文件里不含明文 refresh_token / access token / client_secret。"""
    from backend.services.google_search_console import save_gsc_user_credentials

    save_gsc_user_credentials(7, _FakeCredentials())
    path = _token_path(7)
    assert os.path.exists(path), "回调凭证必须落盘（不得丢弃用户授权）"

    text = _file_text(path)
    assert REFRESH_CANARY not in text, "⛔ 明文 refresh_token 不得落盘"
    assert CLIENT_SECRET_CANARY not in text, "⛔ 明文 client_secret 不得落盘"
    assert ACCESS_CANARY not in text, "⛔ 明文 access token 不得落盘"

    envelope = json.loads(text)
    assert envelope.get("v") == 2, "应为加密信封格式（v=2）"
    assert envelope.get("ciphertext"), "信封应含密文"
    assert "refresh_token" not in envelope, "信封顶层不得出现明文字段"
    assert "client_secret" not in envelope, "⛔ 不得逐用户重复存 client_secret"


def test_saved_token_file_mode_is_600(gsc_token_store_env):
    """A-2：token 文件权限收紧到 600（同机其他用户不可读）。"""
    from backend.services.google_search_console import save_gsc_user_credentials

    save_gsc_user_credentials(7, _FakeCredentials())
    mode = os.stat(_token_path(7)).st_mode & 0o777
    assert oct(mode) == oct(0o600), f"token 文件权限应为 600，实际 {oct(mode)}"


def test_get_gsc_client_for_user_reads_back_encrypted_token(
    gsc_token_store_env, monkeypatch
):
    """A-7：get_gsc_client_for_user 仍能读回（解密）可用凭据；client_secret 由
    服务器端凭据文件注入，refresh_token 可再次换取 access token。"""
    from google.oauth2.credentials import Credentials

    from backend.services.google_search_console import (
        SCOPES,
        get_gsc_client_for_user,
        save_gsc_user_credentials,
    )

    save_gsc_user_credentials(7, _FakeCredentials())

    # 读回路径 1：客户端内部解析（get_credentials 用它构造 Credentials）
    client = get_gsc_client_for_user(7)
    info = client._load_token_info()
    assert info.get("refresh_token") == REFRESH_CANARY, "refresh_token 必须能读回"
    assert info.get("client_secret") == CLIENT_SECRET_CANARY, (
        "client_secret 应从服务器端凭据文件注入（不是从 token 文件读出的明文）"
    )
    assert info.get("client_id") == CLIENT_ID
    assert info.get("scopes") == _FakeCredentials.scopes

    creds = Credentials.from_authorized_user_info(info, scopes=SCOPES)
    assert creds.refresh_token == REFRESH_CANARY
    assert creds.client_secret == CLIENT_SECRET_CANARY

    # 读回路径 2：get_credentials()（打桩 refresh，⛔ 不触网）
    monkeypatch.setattr(Credentials, "refresh", lambda self, request: None)
    creds2 = get_gsc_client_for_user(7).get_credentials()
    assert creds2 is not None, "加密 token 必须能被 get_gsc_client_for_user 读回"
    assert creds2.refresh_token == REFRESH_CANARY

    # 刷新后重写落盘仍是密文
    text = _file_text(_token_path(7))
    assert REFRESH_CANARY not in text, "刷新路径重写 token 文件后仍不得出现明文"


def test_legacy_plaintext_token_is_read_and_migrated(gsc_token_store_env):
    """A-8：旧明文 token 文件 —— 可正常读回，并就地迁移为加密格式（连接不丢）。"""
    from backend.services.google_search_console import load_gsc_user_token_info

    path = _token_path(7)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    legacy = {
        "token": ACCESS_CANARY,
        "refresh_token": REFRESH_CANARY,
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": CLIENT_ID,
        "client_secret": "LEGACY-CLIENT-SECRET-CANARY",
        "scopes": _FakeCredentials.scopes,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(legacy, f)  # 旧格式：明文

    info = load_gsc_user_token_info(7)
    assert info is not None, "旧明文格式必须仍可读回（⛔ 不得静默丢弃已授权连接）"
    assert info["refresh_token"] == REFRESH_CANARY

    text = _file_text(path)
    assert REFRESH_CANARY not in text, "读取后应已就地迁移为密文"
    assert "LEGACY-CLIENT-SECRET-CANARY" not in text
    assert json.loads(text).get("v") == 2
    assert oct(os.stat(path).st_mode & 0o777) == oct(0o600)

    # 迁移后可再次正常读回
    assert load_gsc_user_token_info(7)["refresh_token"] == REFRESH_CANARY


def test_decrypt_failure_is_loud_and_returns_none(gsc_token_store_env, caplog):
    """A-8：密文不可解（密钥轮换/文件损坏）⇒ 明确报错并返回未连接，⛔ 不静默当成功。"""
    from backend.services.google_search_console import load_gsc_user_token_info

    path = _token_path(7)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"v": 2, "alg": "fernet-hkdf-sha256-v2", "ciphertext": "not-a-valid-token"}, f)

    with caplog.at_level("DEBUG"):
        assert load_gsc_user_token_info(7) is None
    assert any("解密失败" in r.message for r in caplog.records), "⛔ 解密失败必须留 ERROR"


def test_save_fails_closed_when_no_key(gsc_token_store_env, monkeypatch):
    """A-1 兜底：加密密钥缺失 ⇒ 拒绝落盘（⛔ 绝不退回明文），且异常不含密钥值。"""
    from backend.services.google_search_console import save_gsc_user_credentials

    s = gsc_token_store_env
    monkeypatch.setattr(s, "gsc_state_hmac_secret", "")
    monkeypatch.setattr(s, "encryption_key", "")
    monkeypatch.delenv("GSC_TOKEN_ENCRYPTION_KEY", raising=False)

    with pytest.raises(RuntimeError) as exc:
        save_gsc_user_credentials(7, _FakeCredentials())
    assert not os.path.exists(_token_path(7)), "⛔ 密钥缺失时不得落盘（宁可不写）"
    for canary in (REFRESH_CANARY, CLIENT_SECRET_CANARY, ACCESS_CANARY):
        assert canary not in str(exc.value), "异常消息不得携带凭据值"


def test_no_credentials_in_logs(gsc_token_store_env, caplog):
    """A-4/B-2 同源要求：保存 + 读取全过程日志里不出现任何凭据明文。"""
    from backend.services.google_search_console import (
        load_gsc_user_token_info,
        save_gsc_user_credentials,
    )

    with caplog.at_level("DEBUG"):
        save_gsc_user_credentials(7, _FakeCredentials())
        load_gsc_user_token_info(7)

    blob = "\n".join(r.getMessage() for r in caplog.records)
    for canary in (REFRESH_CANARY, CLIENT_SECRET_CANARY, ACCESS_CANARY):
        assert canary not in blob, f"⛔ 日志泄露凭据：{canary[:12]}..."


def test_callback_persists_encrypted_token(gsc_token_store_env, monkeypatch):
    """回调端点端到端：302 成功 + 落盘文件无明文凭据 + 权限 600。"""
    import google_auth_oauthlib.flow as flow_mod

    from backend.routers import gsc_auth

    fake_flow = MagicMock()
    fake_flow.fetch_token.return_value = None
    fake_flow.credentials = _FakeCredentials()
    monkeypatch.setattr(
        flow_mod.Flow, "from_client_secrets_file",
        staticmethod(lambda *a, **k: fake_flow),
    )

    async def _fake_consume(state):
        return {"user_id": 7}

    # 只替换 state 的校验/消费结果以隔离被测段（⛔ 不改 state 逻辑本身）
    monkeypatch.setattr(gsc_auth, "_consume_oauth_state", _fake_consume)
    monkeypatch.setattr(gsc_auth, "_gsc_state_fingerprint", lambda state, settings: "fp-fixed")
    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_for_user",
        lambda user_id: _FakeGscClient(user_id=user_id),
    )

    app = FastAPI()
    app.include_router(gsc_auth.router)
    with TestClient(app, raise_server_exceptions=False, follow_redirects=False) as client:
        client.cookies.set("gsc_state_fp", "fp-fixed")
        r = client.get("/api/v1/gsc/callback", params={"code": "auth-code", "state": "s"})
        assert r.status_code == 302, f"回调成功应 302，实际 {r.status_code}"

    path = _token_path(7)
    assert os.path.exists(path), "回调后必须落盘用户 token 文件"
    text = _file_text(path)
    assert REFRESH_CANARY not in text
    assert CLIENT_SECRET_CANARY not in text
    assert oct(os.stat(path).st_mode & 0o777) == oct(0o600)
