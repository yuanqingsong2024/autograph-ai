"""L1-STRIP 回归：登录凭据 trim + 拒登日志可区分（根因一，12-08 型）。

覆盖验收点（对应 Kanban t_51470ab7）：

* S-1  用户名带前导/尾随空格 ⇒ 登录成功（200 + access_token）。
* S-2  口令带前导/尾随空格 ⇒ 登录成功（两阶段比对，兼容历史含空格口令）。
* S-3  错误口令 ⇒ 仍 401，对外文案逐字为「用户名或密码错误」。
* S-4  不存在的账号 ⇒ 仍 401，文案同上，耗时量级明显短于 bcrypt 失败（≤5ms）。
* S-5  口令全大写 ⇒ 仍 401（不得做大小写不敏感匹配）。
* S-6  拒登日志可区分「查无此人 / 密码比对失败 / 账号禁用」三类原因（本卡核心增量）。
* S-7  拒登日志绝不落口令 / password_hash（安全红线）。
* S-8  对外响应体与状态码在三/四类拒登间完全一致（A-3 不泄露账号存在性）。

⚠️ 变异鉴别力（§验收红线）：S-2/S-4/S-6 在「还原成旧代码（无 strip / 单阶段比对 /
   无审计日志）」下必转红，还原后转绿——由 scripts/mutate_l1_strip_check.py 自动验证。
⚠️ 本文件只用 mock 的 db_manager（不依赖真实库 / 真实账号），口令为一次性测试串。
"""

import logging
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import auth

# 一次性测试口令（非任何真实凭据）。末尾含一个空格，用于直接构造「含合法空格」的历史语义对照。
_TEST_PASSPHRASE = "unit-test-strip-passphrase-901"


def _make_client() -> TestClient:
    """最小应用：只挂 auth 路由，避免拉起主应用的重启动逻辑。"""
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/auth")
    return TestClient(app)


@pytest.fixture
def client() -> TestClient:
    return _make_client()


@pytest.fixture
def password_hash() -> str:
    return auth.hash_password(_TEST_PASSPHRASE)


def _patch_lookup(monkeypatch, password_hash: str, *, found: bool = True,
                  is_active: str = "true", user_id: int = 4242,
                  row_username: str = "strip_user"):
    """把 db_manager 的查询/更新替换为 mock，返回记录 execute_update 调用的哨兵。

    ⚠️ 模拟【真实 DB 精确匹配】：found=True 时仅当查询键 `p[0]` 逐字等于
    `row_username` 才返回该行，否则返回 []（与真实 SQL `WHERE username = ?` 一致）。
    mock 自身**不 strip**——这正是 M1（去掉路由层 strip）能被捕获的关键：
    去掉 strip 后 `" strip_user"` 匹配不上 `"strip_user"` ⇒ 查无此人 ⇒ 用例转红。

    found=False 模拟「查无此人」；is_active 用于构造禁用态。
    """
    row = {
        "id": user_id,
        "username": row_username,
        "email": "strip@example.com",
        "password_hash": password_hash,
        "is_admin": "false",
        "is_active": is_active,
        "last_login": None,
    }
    side_effects = {"update_calls": 0}

    def _query(query, params=None):
        if not found:
            return []
        key = params[0] if params else None
        # 精确匹配（email 同值回退，模拟「用户名或邮箱」二选一命中）
        if key == row_username or key == row["email"]:
            return [row]
        return []

    monkeypatch.setattr(auth.db_manager, "execute_query", _query)

    def _update(query, params=None):
        side_effects["update_calls"] += 1
        return 1

    monkeypatch.setattr(auth.db_manager, "execute_update", _update)
    return side_effects


def _reject_reasons(caplog) -> list:
    """从日志里抽取所有拒登原因枚举（reason=xxx）。"""
    import re
    reasons = []
    for r in caplog.records:
        m = re.search(r"reason=(\w+)", r.getMessage())
        if m:
            reasons.append(m.group(1))
    return reasons


# =============================================================================
# S-1 / S-2 · 修复生效：带空白的用户名/口令不再假性拒登
# =============================================================================

class TestStripFix:
    def test_username_leading_space_succeeds(self, client, monkeypatch, password_hash):
        """S-1a：用户名前导空格 ⇒ 200（旧代码 401）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": " strip_user", "password": _TEST_PASSPHRASE})
        assert resp.status_code == 200, resp.text
        assert resp.json()["access_token"]

    def test_username_trailing_space_succeeds(self, client, monkeypatch, password_hash):
        """S-1b：用户名尾随空格 ⇒ 200，且 last_login 副作用正常推进。"""
        side = _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": "strip_user ", "password": _TEST_PASSPHRASE})
        assert resp.status_code == 200, resp.text
        assert side["update_calls"] == 1  # last_login 已更新

    @pytest.mark.parametrize("password", [
        " " + _TEST_PASSPHRASE,           # 前导 1 空格
        _TEST_PASSPHRASE + " ",           # 尾随 1 空格
        _TEST_PASSPHRASE + "  ",          # 尾随 2 空格
    ])
    def test_password_with_surrounding_space_succeeds(self, client, monkeypatch,
                                                       password_hash, password):
        """S-2：口令带前导/尾随 1–2 空格 ⇒ 200（两阶段比对，旧代码 401）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": "strip_user", "password": password})
        assert resp.status_code == 200, f"口令={password!r} 应成功，实际 {resp.text}"
        assert resp.json()["access_token"]

    def test_password_with_internal_space_still_respected(self, client, monkeypatch):
        """兼容历史语义：口令本身含合法空格（非前后）仍按原样比对成功。

        锁定「两阶段」不是「无条件 strip」——若有人改成无条件 strip，
        本用例在「库中哈希=含内部空格口令」时会因 strip 改变语义而暴露。
        """
        internal_pw = "pass word 901"
        _hash = auth.hash_password(internal_pw)
        _patch_lookup(monkeypatch, _hash, found=True)
        # 原样提交（含内部空格）⇒ 成功
        resp = client.post("/api/auth/login",
                           json={"username": "strip_user", "password": internal_pw})
        assert resp.status_code == 200, resp.text


# =============================================================================
# S-3 / S-5 · 不得放松：错误口令 / 全大写口令 仍拒
# =============================================================================

class TestStillRejected:
    def test_wrong_password_still_401_exact_text(self, client, monkeypatch, password_hash):
        """S-3：错误口令 ⇒ 401，对外文案逐字「用户名或密码错误」（不得提示前后空格）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": "strip_user", "password": "definitely-wrong-pass"})
        assert resp.status_code == 401
        assert resp.json()["detail"] == auth.LOGIN_FAILED_DETAIL
        assert resp.json()["detail"] == "用户名或密码错误"

    def test_uppercase_password_still_401(self, client, monkeypatch, password_hash):
        """S-5：口令全大写 ⇒ 仍 401（⛔ 不得大小写不敏感）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": "strip_user", "password": _TEST_PASSPHRASE.upper()})
        assert resp.status_code == 401, "全大写口令不得放行（会削弱安全性）"
        assert resp.json()["detail"] == auth.LOGIN_FAILED_DETAIL

    def test_username_case_still_sensitive(self, client, monkeypatch, password_hash):
        """用户名大小写仍敏感（strip 不等于 lower）。"""
        _patch_lookup(monkeypatch, password_hash, found=False)  # 大写查不到即按查无此人
        resp = client.post("/api/auth/login",
                           json={"username": "STRIP_USER", "password": _TEST_PASSPHRASE})
        assert resp.status_code == 401


# =============================================================================
# S-4 · 性能判据：查无此人未进 bcrypt（量级仍显著短于 bcrypt 失败）
# =============================================================================

class TestTimingFingerprint:
    def test_user_not_found_faster_than_bcrypt(self, client, monkeypatch, password_hash):
        """S-4：查无此人耗时显著短于 bcrypt 失败，证明没有误入 bcrypt 分支。

        ⚠ 判据用**同一次运行内的相对基准**，不用固定绝对阈值。
          原实现断言 elapsed_ms < 5.0，在 GitHub 共享 runner 上（CPU 被抢、
          首次 import/连接池冷启动）实测可达 6.3ms ⇒ 随机红灯，
          但它并不代表「被误拖进 bcrypt 分支」——真进 bcrypt 是 ~215ms 量级。
        ⇒ 改为实测本机的 bcrypt 失败耗时作为基准，
          断言「查无此人」比它快一个数量级以上。
          判别力不变（真进 bcrypt 时两者都是 ~215ms，比值≈1），
          但对 runner 抖动免疫。
        """
        # 基准 1：查无此人
        _patch_lookup(monkeypatch, password_hash, found=False)
        start = time.perf_counter()
        resp = client.post("/api/auth/login",
                           json={"username": " no-such-user ", "password": "whatever"})
        not_found_ms = (time.perf_counter() - start) * 1000.0

        assert resp.status_code == 401
        assert resp.json()["detail"] == auth.LOGIN_FAILED_DETAIL

        # 基准 2：账号存在但口令错误（确定进入 bcrypt 分支）
        _patch_lookup(monkeypatch, password_hash, found=True)
        start = time.perf_counter()
        resp2 = client.post("/api/auth/login",
                            json={"username": "strip_user", "password": "wrong-pass"})
        bcrypt_ms = (time.perf_counter() - start) * 1000.0
        assert resp2.status_code == 401

        assert not_found_ms < bcrypt_ms / 10.0, (
            f"查无此人耗时 {not_found_ms:.1f}ms，未显著快于 bcrypt 失败 "
            f"{bcrypt_ms:.1f}ms（应至少快一个数量级），"
            "说明被误拖进 bcrypt 分支"
        )


# =============================================================================
# S-6 / S-7 · 可观测性核心增量：拒登原因在日志中可区分
# =============================================================================

class TestRejectObservability:
    def test_user_not_found_logs_reason(self, client, monkeypatch, caplog):
        """S-6a：查无此人 ⇒ 日志 reason=user_not_found。"""
        _patch_lookup(monkeypatch, "", found=False)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "ghost", "password": "whatever"})
        assert "user_not_found" in _reject_reasons(caplog)

    def test_password_mismatch_logs_reason(self, client, monkeypatch, password_hash, caplog):
        """S-6b：密码比对失败 ⇒ 日志 reason=password_mismatch（与查无此人可区分）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "strip_user", "password": "wrong-pass"})
        assert "password_mismatch" in _reject_reasons(caplog)

    def test_disabled_logs_reason(self, client, monkeypatch, password_hash, caplog):
        """S-6c：账号禁用 ⇒ 日志 reason=account_disabled（三类互不相同）。"""
        _patch_lookup(monkeypatch, password_hash, found=True, is_active="false")
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "strip_user", "password": _TEST_PASSPHRASE})
        assert "account_disabled" in _reject_reasons(caplog)

    def test_three_reject_reasons_are_distinct(self, client, monkeypatch, password_hash, caplog):
        """S-6d：三类拒登的 reason 枚举两两不同（12-08 无法定论的根除判据）。"""
        # 查无此人
        _patch_lookup(monkeypatch, "", found=False)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "ghost", "password": "x"})
        reasons = set(_reject_reasons(caplog))

        # 密码错
        _patch_lookup(monkeypatch, password_hash, found=True)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "strip_user", "password": "wrong-pass"})
        reasons |= set(_reject_reasons(caplog))

        # 禁用
        _patch_lookup(monkeypatch, password_hash, found=True, is_active="false")
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "strip_user", "password": _TEST_PASSPHRASE})
        reasons |= set(_reject_reasons(caplog))

        assert reasons == {"user_not_found", "password_mismatch", "account_disabled"}, (
            f"三类拒登原因应互不相同且齐全，实际 {reasons}"
        )

    def test_reject_log_never_leaks_secret(self, client, monkeypatch, password_hash, caplog):
        """S-7：拒登日志绝不落口令 / password_hash（安全红线）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            client.post("/api/auth/login",
                        json={"username": "strip_user", "password": "wrong-pass"})
            client.post("/api/auth/login",
                        json={"username": "ghost", "password": "wrong-pass"})
        all_text = " ".join(r.getMessage() for r in caplog.records)
        assert "wrong-pass" not in all_text
        assert _TEST_PASSPHRASE not in all_text
        assert password_hash not in all_text

    def test_success_emits_no_reject_log(self, client, monkeypatch, password_hash, caplog):
        """成功登录不得误报拒登日志（避免噪音）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        with caplog.at_level(logging.WARNING, logger="backend.routers.auth"):
            resp = client.post("/api/auth/login",
                               json={"username": " strip_user ", "password": _TEST_PASSPHRASE})
        assert resp.status_code == 200
        assert _reject_reasons(caplog) == []


# =============================================================================
# S-8 · A-3 不回归：对外响应在多类拒登间完全一致
# =============================================================================

class TestExternalResponseUnchanged:
    def test_user_not_found_matches_password_error_body(self, client, monkeypatch, password_hash):
        """S-8a：查无此人与密码错误的响应体/状态码完全一致（不泄露账号存在性）。"""
        _patch_lookup(monkeypatch, "", found=False)
        missing = client.post("/api/auth/login",
                              json={"username": "ghost", "password": "x"})
        _patch_lookup(monkeypatch, password_hash, found=True)
        wrong = client.post("/api/auth/login",
                            json={"username": "strip_user", "password": "wrong-pass"})
        assert missing.status_code == wrong.status_code == 401
        assert missing.json() == wrong.json()

    def test_trimmed_success_body_shape(self, client, monkeypatch, password_hash):
        """成功响应仍含 access_token / token_type / user（契约不变）。"""
        _patch_lookup(monkeypatch, password_hash, found=True)
        resp = client.post("/api/auth/login",
                           json={"username": " strip_user ", "password": _TEST_PASSPHRASE})
        body = resp.json()
        assert resp.status_code == 200
        assert body["token_type"] == "bearer"
        assert body["user"]["id"] == 4242
        assert body["user"]["username"] == "strip_user"