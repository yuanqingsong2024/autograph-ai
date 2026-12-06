#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
OBS-1 密码重置链路集成测试

覆盖：
- /forgot-password：存在邮箱真实投递（邮件层被调用 + 正文含链接/token）
- 不存在邮箱返回**同样成功响应**（不泄露账号存在性）
- SMTP 未配置（邮件层抛 EmailNotConfiguredError）⇒ 对外仍成功但不静默假投递（由邮件层负责）
- /reset-password：有效 token → 设新密码 → token 作废；过期/已用/无效 token 三种失败路径
- token 只存哈希（库中不出现明文）
- 回归：A3 错误密码仍 401；旧密码在重置前有效
"""

import hashlib
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
import httpx

from backend.routers import auth
from backend.core.settings import settings
from backend.services import password_reset_mailer
from backend.services.password_reset_mailer import EmailNotConfiguredError


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@pytest.fixture
async def client():
    """仅挂载认证路由的异步测试客户端（隔离真实 DB 与主应用启动）"""
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/auth")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c


@pytest.fixture
def mail_spy(monkeypatch):
    """替换邮件层为 AsyncMock，捕获 (to_email, reset_link) 调用"""
    spy = AsyncMock(return_value=None)
    monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", spy)
    return spy


class TestForgotPassword:
    @pytest.mark.asyncio
    async def test_existing_email_sends_mail_with_link_and_token(self, client, monkeypatch, mail_spy):
        """存在邮箱 ⇒ 邮件层被调用，正文含重置链接与 token；返回统一成功"""
        captured = {}

        def mock_insert(query, params, id_column="id"):
            captured["insert_params"] = params  # [user_id, token_hash, expires_at]
            return 1

        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda q, p: [{"id": 42, "email": p[0]}] if "FROM users WHERE email" in q else [],
        )
        monkeypatch.setattr(auth.db_manager, "execute_insert", mock_insert)

        resp = await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        assert resp.status_code == 200
        # 邮件层被调用且 to_email 正确
        mail_spy.assert_awaited_once()
        to_email, reset_link = mail_spy.await_args.args[0], mail_spy.await_args.args[1]
        assert to_email == "user@example.com"
        # 链接含 token（明文 token 与库存哈希一致 ⇒ 只存哈希）
        assert "/reset-password?token=" in reset_link
        plain_token = reset_link.split("token=")[1]
        assert captured["insert_params"][1] == _hash_token(plain_token)
        assert plain_token not in str(captured)  # 库里只出现哈希，不出现明文
        # 有效期写库
        assert captured["insert_params"][2]  # expires_at 非空
        # 统一成功响应
        assert "重置链接已发送" in resp.json()["message"]

    @pytest.mark.asyncio
    async def test_nonexistent_email_returns_same_success_no_send(self, client, monkeypatch, mail_spy):
        """不存在邮箱 ⇒ 返回与存在时**相同**的成功响应，且不投递（不泄露存在性）"""
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [])
        monkeypatch.setattr(auth.db_manager, "execute_insert", lambda q, p, id_column="id": 1)

        resp_missing = await client.post("/api/auth/forgot-password", json={"email": "ghost@x.com"})
        assert resp_missing.status_code == 200
        mail_spy.assert_not_awaited()
        # 与存在邮箱成功响应文本一致（存在路径用另一用例已断言同文案）
        assert resp_missing.json()["message"] == "如果该邮箱已注册，重置链接已发送，请查收邮件"

    @pytest.mark.asyncio
    async def test_smtp_unconfigured_does_not_fake_success(self, client, monkeypatch):
        """SMTP 未配置 ⇒ 邮件层抛 EmailNotConfiguredError，端点不崩溃、对外仍统一成功（不泄露存在性），
        但**不构成假投递**（真实投递由邮件层负责，此处仅验证端点降级不泄露）。"""
        async def unconfigured(*a, **k):
            raise EmailNotConfiguredError("邮件服务未配置")

        monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", unconfigured)
        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda q, p: [{"id": 1, "email": p[0]}] if "FROM users WHERE email" in q else [],
        )
        monkeypatch.setattr(auth.db_manager, "execute_insert", lambda q, p, id_column="id": 1)

        resp = await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        assert resp.status_code == 200  # 不泄露存在性
        assert "重置链接已发送" in resp.json()["message"]

    @pytest.mark.asyncio
    async def test_empty_email_400(self, client):
        resp = await client.post("/api/auth/forgot-password", json={"email": ""})
        assert resp.status_code == 400


class TestResetPassword:
    @pytest.mark.asyncio
    async def test_valid_token_resets_and_invalidates(self, client, monkeypatch):
        """有效 token ⇒ 设新密码成功 + token 立即作废"""
        plain = "tok_valid"
        state = {"updates": []}

        def mock_query(q, p):
            if "FROM password_reset_tokens" in q:
                return [{
                    "id": 9, "user_id": 42,
                    "expires_at": (datetime.utcnow() + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S"),
                    "used_at": None,
                }]
            return []

        def mock_update(q, p):
            state["updates"].append((q, p))
            return 1

        monkeypatch.setattr(auth.db_manager, "execute_query", mock_query)
        monkeypatch.setattr(auth.db_manager, "execute_update", mock_update)

        resp = await client.post("/api/auth/reset-password", json={
            "token": plain, "new_password": "NewPass123!", "confirm_password": "NewPass123!",
        })
        assert resp.status_code == 200
        assert "密码重置成功" in resp.json()["message"]
        # 两条 UPDATE：users 改密 + tokens 作废
        assert len(state["updates"]) == 2
        users_q = next(q for q, _ in state["updates"] if "UPDATE users" in q)
        new_hash = dict(state["updates"])[users_q][0]
        assert auth.verify_password("NewPass123!", new_hash)  # 复用既有 verify_password
        tokens_q = next(q for q, _ in state["updates"] if "password_reset_tokens" in q)
        assert "used_at" in tokens_q  # token 立即作废

    @pytest.mark.asyncio
    async def test_expired_token_rejected(self, client, monkeypatch):
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [{
            "id": 1, "user_id": 1,
            "expires_at": (datetime.utcnow() - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"),
            "used_at": None,
        }] if "FROM password_reset_tokens" in q else [])
        resp = await client.post("/api/auth/reset-password", json={
            "token": "t", "new_password": "NewPass123!", "confirm_password": "NewPass123!",
        })
        assert resp.status_code == 400
        assert "过期" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_used_token_rejected(self, client, monkeypatch):
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [{
            "id": 1, "user_id": 1, "expires_at": None,
            "used_at": "2026-12-01 00:00:00",
        }] if "FROM password_reset_tokens" in q else [])
        resp = await client.post("/api/auth/reset-password", json={
            "token": "t", "new_password": "NewPass123!", "confirm_password": "NewPass123!",
        })
        assert resp.status_code == 400
        assert "已使用" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_invalid_token_rejected(self, client, monkeypatch):
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [])
        resp = await client.post("/api/auth/reset-password", json={
            "token": "nope", "new_password": "NewPass123!", "confirm_password": "NewPass123!",
        })
        assert resp.status_code == 400
        assert "无效" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_password_mismatch_400(self, client):
        resp = await client.post("/api/auth/reset-password", json={
            "token": "t", "new_password": "NewPass123!", "confirm_password": "Other123!",
        })
        assert resp.status_code == 400
        assert "不一致" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_short_password_400(self, client, monkeypatch):
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [{
            "id": 1, "user_id": 1, "expires_at": None, "used_at": None,
        }] if "FROM password_reset_tokens" in q else [])
        resp = await client.post("/api/auth/reset-password", json={
            "token": "t", "new_password": "short", "confirm_password": "short",
        })
        assert resp.status_code == 400
        assert "8 位" in resp.json()["detail"]


class TestSEC1TokenLogLeak:
    """SEC-1：密码重置明文 token 绝不允许泄进日志/上报通道。

    明文 token 是唯一凭证（持有即可调 /reset-password 接管账号），
    只应出现在发给用户的邮件正文里。这里用 caplog 捕获端点日志，
    断言 reset_link 与明文 token 均不出现（token 哈希前缀可用于关联，不算凭证）。
    """

    @staticmethod
    def _stub_db(monkeypatch):
        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda q, p: [{"id": 42, "email": p[0]}] if "FROM users WHERE email" in q else [],
        )
        monkeypatch.setattr(auth.db_manager, "execute_insert", lambda q, p, id_column="id": 1)

    @pytest.mark.asyncio
    async def test_unconfigured_error_log_has_no_token(self, client, monkeypatch, caplog):
        """EmailNotConfiguredError 分支：日志不含 reset_link / 明文 token，但含排障关联信息。"""
        import logging

        captured = {}

        async def unconfigured(to_email, reset_link, expire_minutes=None):
            captured["reset_link"] = reset_link
            captured["plain_token"] = reset_link.split("token=")[1]
            raise EmailNotConfiguredError("邮件服务未配置（SMTP_HOST/SMTP_FROM 为空）")

        monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", unconfigured)
        self._stub_db(monkeypatch)

        with caplog.at_level(logging.ERROR, logger="backend.routers.auth"):
            resp = await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        assert resp.status_code == 200

        plain_token = captured["plain_token"]
        reset_link = captured["reset_link"]
        assert plain_token and reset_link  # 前置：确实生成过明文 token

        logs = "\n".join(r.getMessage() for r in caplog.records)
        # ⛔ 核心断言：明文 token 与 reset_link 均不得泄进日志
        assert plain_token not in logs, f"明文 token 泄进日志: {logs}"
        assert reset_link not in logs, f"reset_link 泄进日志: {logs}"
        assert "token=" not in logs
        # 排障信息仍可用：含邮箱、未投递原因、哈希前缀、有效期
        assert "user@example.com" in logs
        assert "未投递" in logs
        assert "token_hash_prefix=" in logs
        assert "有效期" in logs

    @pytest.mark.asyncio
    async def test_send_failure_log_has_no_token(self, client, monkeypatch, caplog):
        """通用 Exception 分支：日志不含 reset_link / 明文 token，但含哈希前缀与异常类型。"""
        import logging

        # 用真实 token：捕获端点生成的 reset_link 以取得明文，再断言其不泄进日志
        captured = {}

        async def failing_send(to_email, reset_link, expire_minutes=None):
            captured["reset_link"] = reset_link
            captured["plain_token"] = reset_link.split("token=")[1]
            raise RuntimeError("SMTP 连接超时")

        monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", failing_send)
        self._stub_db(monkeypatch)

        with caplog.at_level(logging.ERROR, logger="backend.routers.auth"):
            resp = await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        assert resp.status_code == 200

        plain_token = captured["plain_token"]
        reset_link = captured["reset_link"]
        assert plain_token and reset_link  # 前置：确实生成过明文 token

        logs = "\n".join(r.getMessage() for r in caplog.records)
        assert plain_token not in logs, f"明文 token 泄进日志: {logs}"
        assert reset_link not in logs, f"reset_link 泄进日志: {logs}"
        assert "token=" not in logs  # 不含任何 token= 形态
        # 排障信息仍可用
        assert "投递失败" in logs
        assert "RuntimeError" in logs  # 异常类型
        assert "user@example.com" in logs  # 邮箱
        assert "token_hash_prefix=" in logs  # 哈希前缀可关联
        assert "有效期" in logs  # 过期时间
        # 哈希前缀不是明文 token，不能用于接管
        prefix = logs.split("token_hash_prefix=")[1].split(";")[0]
        assert plain_token not in prefix

    @pytest.mark.asyncio
    async def test_debug_switch_default_off_no_stdout_token(self, client, monkeypatch, capsys):
        """DEBUG 开关默认关闭：即使成功投递也不打印明文链接到 stdout。"""
        assert settings.password_reset_debug_log_token is False  # 默认关闭

        async def ok_send(*a, **k):
            return None

        monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", ok_send)
        self._stub_db(monkeypatch)

        await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        out = capsys.readouterr().out
        assert "reset-password?token=" not in out

    @pytest.mark.asyncio
    async def test_debug_switch_on_prints_to_stdout(self, client, monkeypatch, capsys):
        """显式开启 DEBUG 开关时才把链接打印到 stdout（受控排障路径，默认关闭）。"""
        # 注意：Pydantic 模型字段不是普通类属性，monkeypatch 必须作用在实例上；
        # 路由读取的正是 backend.core.settings.settings 这个单例。
        monkeypatch.setattr(settings, "password_reset_debug_log_token", True)
        captured = {}

        async def ok_send(to_email, reset_link, expire_minutes=None):
            captured["reset_link"] = reset_link
            return None

        monkeypatch.setattr(password_reset_mailer, "send_password_reset_email", ok_send)
        self._stub_db(monkeypatch)

        await client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
        out = capsys.readouterr().out
        assert captured["reset_link"] in out  # 受控路径打印
        assert "[DEBUG]" in out


class TestRegression:
    @pytest.mark.asyncio
    async def test_wrong_password_still_401(self, client, monkeypatch):
        """A3 回归：错误密码仍 401，文案不变"""
        pw = "Right123!"
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p: [{
            "id": 1, "username": "u", "email": "u@x.com",
            "password_hash": auth.hash_password(pw),
            "is_admin": "false", "is_active": "true", "last_login": None,
        }] if "FROM users" in q else [])
        resp = await client.post("/api/auth/login", json={"username": "u", "password": "Wrong!"})
        assert resp.status_code == 401
        assert resp.json()["detail"] == "用户名或密码错误"

    @pytest.mark.asyncio
    async def test_old_password_valid_before_reset(self, client, monkeypatch):
        """旧密码在重置前有效（hash_password/verify_password 未被改动）"""
        old = "OldPass123!"
        h = auth.hash_password(old)
        assert auth.verify_password(old, h) is True
        assert auth.verify_password("Wrong!", h) is False
