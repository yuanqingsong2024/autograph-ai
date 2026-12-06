#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SEC-2：注册接口服务端空值 + 密码强度校验测试。

判据来源（口径唯一基准）：frontend/src/utils/auth-feedback.ts 的 REGISTER_RULES
—— 前端只要求「四字段必填 + 邮箱格式 + 密码长度 >= 6」。
本套件证明：绕过前端直调 POST /api/auth/register 也无法创建
空用户名 / 空邮箱 / 空密码 / 弱密码账号，且**不新增 users 行**。

两类客户端：
- `minimal_client`：仅挂载 auth 路由、**不连真实库**，专测「校验先于 DB」的
  纯拦截语义（弱口令请求应在触碰 DB 之前就被 400 拒绝）。
- `client`（conftest，session 级真实临时库）：用于「DB 不新增行」的计数证据、
  成功注册回归、重复用户名/邮箱与两次密码不一致（A2 不回退）。

所有探测账号使用 `sec2-` 前缀并在测试内自行清理。
"""

import uuid

import httpx
import pytest
from fastapi import FastAPI

from backend.routers import auth
from backend.routers.auth import (
    PASSWORD_MIN_LENGTH,
    validate_registration_payload,
)

# ⚠️ 路径必须带 /v1：main.py 以 prefix=f"{API_PREFIX}/auth"（=/api/v1/auth）挂载，
# 且 UserRegister 字段是裸 str，显式传 None 会被 Pydantic 拦成 422（同样满足验收）。
ROUTE = "/api/v1/auth/register"

# 空值校验：显式 None → Pydantic 422（裸 str 字段）；其余空形态 → 我们主动 400。
BLANK_REJECT_CODES = (400, 422)

# 合法基准账号：仅用于验证「只弱密码不合格」时错误信息**只**指向密码字段。
_VALID_USERNAME = "sec2_validuser"
_VALID_EMAIL = "sec2_validuser@example.com"


# ── 极简客户端：不连真实库 ─────────────────────────────────────────────────
@pytest.fixture
async def minimal_client():
    """仅挂载 auth 路由的客户端（拒绝类用例无需真实 DB）。"""
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/v1/auth")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c


def _payload(**overrides):
    """构造合法注册 payload，允许按字段覆盖。"""
    base = {
        "username": "sec2_user",
        "email": "sec2_user@example.com",
        "password": "Abc123xyz",
        "confirm_password": "Abc123xyz",
    }
    base.update(overrides)
    return base


async def _post(minimal_client, **overrides):
    return await minimal_client.post(ROUTE, json=_payload(**overrides))


def _assert_rejected(response, expect_keyword, codes=(400,)):
    """统一断言：拒绝状态码 + 明确中文原因，且原因指向指定字段关键词。

    ⚠️ 全局 HTTPException handler（main.py）把 detail 转成 {"message": ...}，
    而极简客户端无该 handler 直接返回 {"detail": ...}——两种形态都读。
    """
    assert response.status_code in codes, response.text
    body = response.json()
    detail = body.get("detail") if isinstance(body.get("detail"), str) else body.get("message", "")
    assert expect_keyword in detail, f"缺少 {expect_keyword!r}：{detail}"


# ── 1. 空值类 ─────────────────────────────────────────────────────────────
@pytest.mark.asyncio
class TestSec2BlankValues:
    @pytest.mark.parametrize("username", ["", "   ", "\u3000"])
    async def test_blank_username_rejected(self, minimal_client, username):
        r = await _post(minimal_client, username=username)
        _assert_rejected(r, "用户名不能为空")

    @pytest.mark.parametrize("username", [None])
    async def test_null_username_rejected(self, minimal_client, username):
        """显式 None → Pydantic 422（裸 str 字段），同样满足验收『400/422』。"""
        r = await _post(minimal_client, username=username)
        assert r.status_code == 422, r.text

    @pytest.mark.parametrize("email", ["", "   "])
    async def test_blank_email_rejected(self, minimal_client, email):
        r = await _post(minimal_client, email=email)
        _assert_rejected(r, "邮箱不能为空")

    @pytest.mark.parametrize("email", [None])
    async def test_null_email_rejected(self, minimal_client, email):
        r = await _post(minimal_client, email=email)
        assert r.status_code == 422, r.text

    @pytest.mark.parametrize("field", ["password", "confirm_password"])
    @pytest.mark.parametrize("value", ["", "   "])
    async def test_blank_password_fields_rejected(self, minimal_client, field, value):
        r = await _post(minimal_client, **{field: value})
        _assert_rejected(r, "不能为空")

    @pytest.mark.parametrize("field", ["password", "confirm_password"])
    @pytest.mark.parametrize("value", [None])
    async def test_null_password_fields_rejected(self, minimal_client, field, value):
        r = await _post(minimal_client, **{field: value})
        assert r.status_code == 422, r.text

    async def test_email_format_rejected(self, minimal_client):
        """与前端 type:'email' 同口径：缺 @ 或缺顶级域一律拒绝。"""
        for bad in ["plainaddress", "a@b", "a b@example.com"]:
            r = await _post(minimal_client, email=bad)
            _assert_rejected(r, "邮箱格式不正确")


# ── 2. 弱密码类（覆盖 ≥3 种弱形态） ───────────────────────────────────────
@pytest.mark.asyncio
class TestSec2WeakPasswords:
    @pytest.mark.parametrize(
        "weak_password",
        [
            "123",  # 纯数字且过短
            "abc",  # 纯字母且过短
            "123456",  # 纯数字，长度已达标 ⇒ 仍应因「弱形态」被拒
            "000000",  # 纯数字重复
            "1111111111",  # 长纯数字
        ],
    )
    async def test_weak_password_rejected(self, minimal_client, weak_password):
        r = await _post(
            minimal_client, password=weak_password, confirm_password=weak_password
        )
        assert r.status_code == 400, r.text
        detail = r.json()["detail"]
        assert "密码" in detail, detail

    async def test_short_password_rejected_with_frontend_message(self, minimal_client):
        """错误文案必须与前端一致：'密码至少 6 个字符'。"""
        r = await _post(minimal_client, password="123", confirm_password="123")
        _assert_rejected(r, f"密码至少 {PASSWORD_MIN_LENGTH} 个字符")

    async def test_weak_password_error_points_only_to_password(self, minimal_client):
        """合法用户名/邮箱 + 仅弱密码 ⇒ 错误**只**指向密码，不误报用户名/邮箱。"""
        r = await _post(
            minimal_client,
            username=_VALID_USERNAME,
            email=_VALID_EMAIL,
            password="123",
            confirm_password="123",
        )
        detail = r.json()["detail"]
        assert r.status_code == 400, r.text
        assert "密码" in detail
        assert "用户名" not in detail
        assert "邮箱" not in detail


# ── 3. 校验先于 DB（真实库计数：非法请求不新增行） ─────────────────────────
class TestSec2NoRowCreated:
    def _count_users(self):
        from backend.core.database_config import db_manager

        rows = db_manager.execute_query("SELECT COUNT(*) AS n FROM users")
        return int(rows[0]["n"])

    def _run(self, client, payload):
        return client.post(ROUTE, json=payload)

    def test_blank_username_creates_no_row(self, client):
        before = self._count_users()
        r = self._run(client, _payload(username="   "))
        assert r.status_code == 400
        assert self._count_users() == before, "空用户名请求不应新增 users 行"

    def test_blank_email_creates_no_row(self, client):
        before = self._count_users()
        r = self._run(client, _payload(email=""))
        assert r.status_code == 400
        assert self._count_users() == before, "空邮箱请求不应新增 users 行"

    def test_weak_password_creates_no_row(self, client):
        for weak in ("123", "123456"):
            before = self._count_users()
            r = self._run(
                client, _payload(password=weak, confirm_password=weak)
            )
            assert r.status_code == 400, r.text
            assert self._count_users() == before, f"弱密码 {weak!r} 不应新增 users 行"


# ── 4. 正常链路与 A2 回归（不得被新校验误伤） ─────────────────────────────
class TestSec2Regression:
    def test_valid_registration_still_succeeds(self, client):
        suffix = uuid.uuid4().hex[:8]
        name = f"sec2_ok_{suffix}"
        email = f"{name}@example.com"
        try:
            r = client.post(
                ROUTE,
                json=_payload(username=name, email=email),
            )
            assert r.status_code == 200, r.text
            data = r.json()
            assert data["token_type"] == "bearer"
            assert data["user"]["username"] == name
            assert data["access_token"]
        finally:
            self._cleanup(name, email)

    def test_duplicate_username_still_rejected(self, client):
        name = f"sec2_dupuser_{uuid.uuid4().hex[:8]}"
        email = f"{name}@example.com"
        try:
            first = client.post(
                ROUTE,
                json=_payload(username=name, email=email),
            )
            assert first.status_code == 200, first.text
            r = client.post(
                ROUTE,
                json=_payload(username=name, email=f"{name}_other@example.com"),
            )
            assert r.status_code == 400
            assert r.json()["message"] == "用户名已存在"
        finally:
            self._cleanup(name, email)

    def test_duplicate_email_still_rejected(self, client):
        name = f"sec2_dupemail_{uuid.uuid4().hex[:8]}"
        email = f"{name}@example.com"
        try:
            first = client.post(
                ROUTE,
                json=_payload(username=name, email=email),
            )
            assert first.status_code == 200, first.text
            r = client.post(
                ROUTE,
                json=_payload(username=f"{name}_x", email=email),
            )
            assert r.status_code == 400
            assert r.json()["message"] == "邮箱已被注册"
        finally:
            self._cleanup(name, email)

    def test_password_mismatch_still_same_message(self, client):
        before = client.post  # 仅避免 lint 未使用告警；不触库
        r = client.post(
            ROUTE,
            json=_payload(password="Abc123xyz", confirm_password="Abc123xyz!"),
        )
        assert r.status_code == 400
        assert r.json()["message"] == "两次输入的密码不一致"

    def _cleanup(self, username, email):
        """清理本用例创建的探测账号（仅 sec2- 前缀，绝不动 QA 数据）。"""
        from backend.core.database_config import db_manager

        if not str(username).startswith("sec2_"):
            return
        db_manager.execute_update(
            "DELETE FROM users WHERE username = ? OR email = ?", [username, email]
        )


# ── 5. 纯函数级单测（不依赖 HTTP） ────────────────────────────────────────
class TestSec2ValidatorUnit:
    """直接调用校验函数，锁定各分支与判据，便于变异验证时精确定位。"""

    @staticmethod
    def _assert_http400(exc, keyword):
        assert exc.value.status_code == 400
        assert keyword in exc.value.detail

    def test_valid_passes(self):
        assert validate_registration_payload("u", "u@example.com", "Abc123xyz", "Abc123xyz") is None

    def test_blank_username(self):
        with pytest.raises(Exception) as e:
            validate_registration_payload("", "u@example.com", "Abc123xyz", "Abc123xyz")
        self._assert_http400(e, "用户名不能为空")

    def test_bad_email_format(self):
        with pytest.raises(Exception) as e:
            validate_registration_payload("u", "not-an-email", "Abc123xyz", "Abc123xyz")
        self._assert_http400(e, "邮箱格式不正确")

    def test_too_short(self):
        with pytest.raises(Exception) as e:
            validate_registration_payload("u", "u@example.com", "123", "123")
        self._assert_http400(e, f"密码至少 {PASSWORD_MIN_LENGTH} 个字符")

    def test_pure_digit_long(self):
        with pytest.raises(Exception) as e:
            validate_registration_payload("u", "u@example.com", "123456", "123456")
        self._assert_http400(e, "纯数字")

    def test_mismatch(self):
        with pytest.raises(Exception) as e:
            validate_registration_payload("u", "u@example.com", "Abc123xyz", "Abc123xyz!")
        self._assert_http400(e, "两次输入的密码不一致")

    def test_boundary_exact_min_length_ok(self):
        """边界：恰好 6 位且非纯数字 ⇒ 放行（不得比前端更严苛）。"""
        assert validate_registration_payload("u", "u@example.com", "abc123", "abc123") is None
