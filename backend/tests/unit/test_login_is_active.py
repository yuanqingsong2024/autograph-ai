"""AUTH-DEFECTS-01 · D-1 回归：登录必须校验 `is_active`（禁用账号拒绝登录）。

覆盖验收点：

* A-1  启用账号可登录；禁用账号被拒（401，不签发 JWT）。
* A-2  禁用态按**字符串语义**判定，不用 Python truthiness：
       'false' / 'False' / ' FALSE ' / '0' / '' / None / 未知取值 一律禁用（fail-closed）；
       'true' / 'TRUE' / ' True ' / '1' / 't' / 'yes' / 'on' 为启用。
* A-3  禁用账号的响应与「密码错误」「账号不存在」**完全一致**（状态码 + 响应体）。
* A-5  上述各条均为回归用例（禁用账号用例在去掉 is_active 校验时会转红，见 A-6 变异检验）。

⚠️ 本文件只用 mock 的 `db_manager`（不依赖任何真实用户/线上库），密码口令为一次性测试串。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import auth

# 一次性测试口令（非任何真实凭据）
_TEST_PASSPHRASE = "unit-test-passphrase-901"


def _make_client() -> TestClient:
    """最小应用：只挂 auth 路由，避免拉起主应用的重启动逻辑。"""
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/auth")
    return TestClient(app)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return _make_client()


@pytest.fixture(scope="module")
def password_hash() -> str:
    return auth.hash_password(_TEST_PASSPHRASE)


def _patch_login_lookup(monkeypatch, password_hash: str, is_active, user_id: int = 4242):
    """把 db_manager 的查询/更新替换为 mock，返回记录 execute_update 调用的哨兵。"""
    row = {
        "id": user_id,
        "username": "flag_user",
        "email": "flag@example.com",
        "password_hash": password_hash,
        "is_admin": "false",
        "is_active": is_active,
        "last_login": None,
    }
    side_effects = {"update_calls": 0}

    monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p=None: [row])

    def _update(query, params=None):
        side_effects["update_calls"] += 1
        return 1

    monkeypatch.setattr(auth.db_manager, "execute_update", _update)
    return side_effects


# =============================================================================
# A-2 · 禁用态集合的判据（纯函数，唯一事实源 auth.is_active_flag）
# =============================================================================

ENABLED_VALUES = ["true", "TRUE", " True ", "true\t", "1", "t", "yes", "y", "on", True, 1]
DISABLED_VALUES = [
    "false",
    "False",
    " FALSE ",
    "False\n",
    "0",
    "",
    "   ",
    "no",
    "n",
    "off",
    "unknown",  # 未知取值 fail-closed
    None,       # SQL NULL
    False,
    0,
    2,
]


class TestActiveFlagSemantics:
    """`is_active` 取值的启用/禁用判据。"""

    @pytest.mark.parametrize("value", ENABLED_VALUES)
    def test_enabled_values_are_true(self, value):
        assert auth.is_active_flag(value) is True

    @pytest.mark.parametrize("value", DISABLED_VALUES)
    def test_disabled_values_are_false(self, value):
        assert auth.is_active_flag(value) is False

    def test_disabled_set_documented_constants(self):
        """启用态集合是白名单，且禁用态判断不依赖 Python truthiness。"""
        assert auth.ACTIVE_FLAG_TRUTHY_VALUES == frozenset(
            {"true", "1", "t", "yes", "y", "on"}
        )
        # 关键反例：'false' 是非空字符串（truthy），必须被判为禁用
        assert bool("false") is True
        assert auth.is_active_flag("false") is False


# =============================================================================
# A-1 / A-5 · 登录链路
# =============================================================================

class TestLoginIsActive:
    """登录端点必须按 `is_active` 放行/拒绝。"""

    def test_enabled_account_can_login(self, client, monkeypatch, password_hash):
        _patch_login_lookup(monkeypatch, password_hash, "true")

        resp = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": _TEST_PASSPHRASE},
        )

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["access_token"]
        assert body["user"]["id"] == 4242

    @pytest.mark.parametrize("is_active", ["false", "False", " FALSE ", "0", "", None, "unknown"])
    def test_disabled_account_is_rejected(self, client, monkeypatch, password_hash, is_active):
        side_effects = _patch_login_lookup(monkeypatch, password_hash, is_active)

        resp = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": _TEST_PASSPHRASE},
        )

        assert resp.status_code == 401, resp.text
        assert "access_token" not in resp.json()
        assert resp.json()["detail"] == auth.LOGIN_FAILED_DETAIL
        # 禁用账号被拒时不得留下「更新最后登录时间」副作用
        assert side_effects["update_calls"] == 0

    def test_disabled_response_matches_wrong_password(self, client, monkeypatch, password_hash):
        """A-3：禁用账号 与 密码错误 的响应不可区分。"""
        _patch_login_lookup(monkeypatch, password_hash, "false")
        disabled = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": _TEST_PASSPHRASE},
        )

        # 同一账号，用错误口令
        _patch_login_lookup(monkeypatch, password_hash, "true")
        wrong_password = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": "definitely-wrong-passphrase"},
        )

        assert disabled.status_code == wrong_password.status_code == 401
        assert disabled.json() == wrong_password.json()

    def test_disabled_response_matches_missing_account(self, client, monkeypatch, password_hash):
        """A-3：禁用账号 与 账号不存在 的响应不可区分。"""
        _patch_login_lookup(monkeypatch, password_hash, "false")
        disabled = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": _TEST_PASSPHRASE},
        )

        monkeypatch.setattr(auth.db_manager, "execute_query", lambda q, p=None: [])
        missing = client.post(
            "/api/auth/login",
            json={"username": "nobody_here", "password": _TEST_PASSPHRASE},
        )

        assert disabled.status_code == missing.status_code == 401
        assert disabled.json() == missing.json()

    def test_disabled_with_wrong_password_still_indistinguishable(self, client, monkeypatch, password_hash):
        """禁用账号 + 错误口令 也不能与「密码错误」区分（不泄露禁用状态）。"""
        _patch_login_lookup(monkeypatch, password_hash, "false")
        resp = client.post(
            "/api/auth/login",
            json={"username": "flag_user", "password": "definitely-wrong-passphrase"},
        )

        assert resp.status_code == 401
        assert resp.json() == {"detail": auth.LOGIN_FAILED_DETAIL}


# =============================================================================
# OBS-2 · 可观测性回归：禁用拒登必须留下服务端日志（对外文案仍不变）
# =============================================================================

class TestDisabledLoginObservability:
    """12-04 两次拒登的根因盲区：禁用账号对外与「密码错误」不可区分（A-3 保持），
    但服务端必须留下可定位日志，否则事后无法区分「禁用/数据异常」与「密码错误」。"""

    def test_disabled_rejection_emits_warning_log(self, client, monkeypatch, password_hash, caplog):
        """禁用账号被拒 ⇒ 401 文案不变，但留下含 username 与原始 is_active 的 warning。"""
        import logging

        _patch_login_lookup(monkeypatch, password_hash, "false")
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            resp = client.post(
                "/api/auth/login",
                json={"username": "flag_user", "password": _TEST_PASSPHRASE},
            )

        assert resp.status_code == 401
        assert resp.json() == {"detail": auth.LOGIN_FAILED_DETAIL}

        warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert warnings, "禁用账号被拒时必须留下可观测 warning 日志（OBS-2 根因盲区）"
        joined = " ".join(r.getMessage() for r in warnings)
        assert "flag_user" in joined          # 能定位到账号
        assert "'false'" in joined            # 能看到原始取值（便于判断数据异常）

    def test_disabled_rejection_log_never_leaks_secret(self, client, monkeypatch, password_hash, caplog):
        """可观测日志绝不能落口令或 password_hash（红线）。"""
        import logging

        _patch_login_lookup(monkeypatch, password_hash, "false")
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post(
                "/api/auth/login",
                json={"username": "flag_user", "password": _TEST_PASSPHRASE},
            )

        all_text = " ".join(r.getMessage() for r in caplog.records)
        assert _TEST_PASSPHRASE not in all_text
        assert password_hash not in all_text

    def test_enabled_login_emits_no_warning(self, client, monkeypatch, password_hash, caplog):
        """成功登录不得误报 warning（避免日志噪音掩盖真实异常）。"""
        import logging

        _patch_login_lookup(monkeypatch, password_hash, "true")
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            resp = client.post(
                "/api/auth/login",
                json={"username": "flag_user", "password": _TEST_PASSPHRASE},
            )

        assert resp.status_code == 200
        assert [r for r in caplog.records if r.levelno == logging.WARNING] == []
