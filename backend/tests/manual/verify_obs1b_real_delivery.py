#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""OBS-1b · 密码重置邮件**本地真实投递**验证脚本（可复现，无外部依赖）。

本脚本用「进程内最小 SMTP sink + 隔离 SQLite + 真实 forgot/reset 端点」跑通真实
投递全链路，证明：compose 补齐 SMTP 透传后，只要 .env.test 配了 SMTP_*，
重置邮件**确实会经真实 SMTP 会话发出**、正文含一次性重置链接、且该链接**真能改密**。

⛔⛔⛔ 红线教训（必须写进脚本与报告，2026-12-06 orchestrator 踩坑）：
  绝对不得用 `autograph-qa-20261129` / `autograph-qa-20261125` /
  `qa-r2-verify-1796527356` / `QA复验-` 前缀等**红线账号**做验证——
  reset-password 会真的改掉它们的密码！orchestrator 曾误用红线账号的真实 token
  改了 autograph-qa-20261129 的密码，靠 12-04 备份的原始 bcrypt 哈希逐字符还原。
  ⇒ 本脚本**只在隔离的临时 SQLite**（tmp 目录，脚本退出即弃）里**自建临时账号**
    `obs1b-verify-<ns>@example.com`，全程不触碰任何真实/红线账号、不碰仓库内的
    database/autograph_ai.db。

用法（主仓 venv，⛔ 主仓 venv 但工作树代码；用 env 清掉 PYTHONPATH/VIRTUAL_ENV）：
    cd /Volumes/software/new-code/autograph.ai/.worktrees/t_2e4c4e9a
    env -u PYTHONPATH -u VIRTUAL_ENV \\
      /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \\
      backend/tests/manual/verify_obs1b_real_delivery.py

覆盖场景（对应验收标准）：
  S1  SMTP_USE_TLS=false + 本地 sink（无 TLS）⇒ 明文投递成功，邮件被收到、正文含链接
  S2  reset-password 用 sink 收到的真实 token ⇒ 200 改密成功，token 一次性作废
  S3  SMTP_USE_TLS=true 但 sink 不宣告 STARTTLS ⇒ 降级 + warning，不崩溃，仍投递成功
  S4  PASSWORD_RESET_FRONTEND_BASE 生效 ⇒ 邮件链接用该基址；未设置时回落 API_BASE_URL
  S5  SMTP 投递失败（连接被拒）⇒ 对外仍统一成功（防枚举）+ 日志记失败原因且不含明文 token
  S6  SMTP 未配置 ⇒ EmailNotConfiguredError + 日志记录 + 对外统一成功
  S7  SEC-1 未回退 ⇒ 所有日志中不出现明文 token / reset_link（受控 DEBUG 开关默认关）
"""

import asyncio
import hashlib
import os
import re
import socket
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# 0. 隔离测试库：必须在导入任何 backend.* 之前设置环境变量
#    （与 backend/tests/conftest.py 同口径：临时 SQLite + alembic 建全表）
# ---------------------------------------------------------------------------
_TMP_DIR = tempfile.mkdtemp(prefix="obs1b-verify-")
os.environ["DATABASE_TYPE"] = "sqlite"
os.environ["SQLITE_DATABASE_FILE"] = os.path.join(_TMP_DIR, "obs1b_verify.db")

_REPO_ROOT = Path(__file__).resolve().parents[3]   # .../autograph.ai/.worktrees/t_2e4c4e9a
_BACKEND_DIR = _REPO_ROOT / "backend"
for _p in (str(_BACKEND_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# conftest 会把 backend.core.limiter 换成 MockLimiter；脚本独立运行需自己等价替换，
# 否则 auth 路由的限流装饰器在裸导入下可能触发真实限流。
_limiter_mod = type(sys)("backend.core.limiter")
class _MockLimiter:
    def limit(self, *a, **k):
        def deco(fn):
            return fn
        return deco
_limiter_mod.limiter = _MockLimiter()
sys.modules["backend.core.limiter"] = _limiter_mod

# ---------------------------------------------------------------------------
# 建库：跑完整 alembic 链 + 按 ORM 模型补表（确保 password_reset_tokens 表存在）
# ---------------------------------------------------------------------------
from alembic import command as _alembic_command          # noqa: E402
from alembic.config import Config as _AlembicConfig      # noqa: E402
_cfg = _AlembicConfig(str(_BACKEND_DIR / "alembic.ini"))
_cfg.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
_alembic_command.upgrade(_cfg, "head")
import sqlalchemy as _sa                                  # noqa: E402
from backend.models.db_models import Base as _Base        # noqa: E402
_eng = _sa.create_engine(f"sqlite:///{os.environ['SQLITE_DATABASE_FILE']}")
_Base.metadata.create_all(_eng)
_eng.dispose()

# ---------------------------------------------------------------------------
# 导入被测代码（真实实现，不 mock 业务逻辑）
# ---------------------------------------------------------------------------
import logging                                            # noqa: E402
import bcrypt                                             # noqa: E402
from fastapi import FastAPI                               # noqa: E402
import httpx                                              # noqa: E402

from backend.core.settings import settings                # noqa: E402
from backend.core import database_config as _dbc          # noqa: E402
from backend.routers import auth                          # noqa: E402
from backend.services import password_reset_mailer        # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


# ===========================================================================
# 最小 SMTP sink（纯 socket，无第三方依赖）
# ===========================================================================
class _SinkHandler(threading.Thread):
    """单个 SMTP 会话的处理线程：收下 DATA 即存入 sink.messages。"""

    def __init__(self, conn, sink):
        super().__init__(daemon=True)
        self.conn = conn
        self.sink = sink

    def _send(self, line: str) -> None:
        self.conn.sendall((line + "\r\n").encode("utf-8"))

    def run(self) -> None:
        buf = b""
        self._send("220 sink.local OBS1b-Sink")
        try:
            while True:
                while b"\r\n" not in buf:
                    chunk = self.conn.recv(4096)
                    if not chunk:
                        return
                    buf += chunk
                line, buf = buf.split(b"\r\n", 1)
                cmd = line.decode("utf-8", "replace").strip()
                u = cmd.upper()
                if u.startswith("EHLO") or u.startswith("HELO"):
                    # ⛔ 故意不宣告 STARTTLS 能力（多行 250 只有首行 + 末行 250）
                    self._send("250-sink.local")
                    self._send("250 8BITMIME")
                elif u.startswith("MAIL") or u.startswith("RCPT"):
                    self._send("250 OK")
                elif u.startswith("DATA"):
                    self._send("354 End data with <CR><LF>.<CR><LF>")
                    data = b""
                    while b"\r\n.\r\n" not in data:
                        more = self.conn.recv(4096)
                        if not more:
                            break
                        data += more
                    raw = data.split(b"\r\n.\r\n", 1)[0].decode("utf-8", "replace")
                    self.sink.messages.append(raw)
                    self._send("250 OK queued")
                elif u.startswith("QUIT"):
                    self._send("221 Bye")
                    return
                elif u.startswith("STARTTLS"):
                    self._send("454 TLS not available")   # 不支持 → 客户端应降级
                elif u.startswith("RSET") or u.startswith("NOOP"):
                    self._send("250 OK")
                else:
                    self._send("250 OK")
        except Exception:
            pass
        finally:
            try:
                self.conn.close()
            except Exception:
                pass


class SmtpSink:
    """进程内 SMTP sink：监听 127.0.0.1:<port>，收到的邮件存 self.messages。"""

    def __init__(self):
        self.messages = []
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", 0))
        self._srv.listen(16)
        self.port = self._srv.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()

    def _accept_loop(self) -> None:
        self._srv.settimeout(0.5)
        while not self._stop.is_set():
            try:
                conn, _ = self._srv.accept()
                _SinkHandler(conn, self).start()
            except socket.timeout:
                continue
            except OSError:
                break

    def close(self) -> None:
        self._stop.set()
        try:
            self._srv.close()
        except Exception:
            pass


# ===========================================================================
# 测试装配：隔离库 + 临时账号 + 挂真实 auth 路由的客户端
# ===========================================================================
def _make_client() -> httpx.AsyncClient:
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/v1/auth")
    # ⚠️ 与 conftest 口径一致：把 auth 用到的 db_manager 单例指到本脚本初始化的测试库
    auth.db_manager = _dbc.db_manager
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


def _hash_token(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def _seed_user(email: str) -> None:
    """在隔离测试库自建临时账号（⛔ 绝不用红线账号）。"""
    pw = "SeedPass123!"
    h = bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    _dbc.db_manager.execute_insert(
        "INSERT INTO users (username, email, password_hash, is_admin, is_active, created_at, updated_at) "
        "VALUES (?, ?, ?, 'false', 'true', ?, ?)",
        [email.split("@")[0], email, h, now, now],
        id_column="id",
    )


async def _forgot(client, email):
    return await client.post("/api/v1/auth/forgot-password", json={"email": email})


async def _reset(client, token, pw="NewPass123!"):
    return await client.post("/api/v1/auth/reset-password", json={
        "token": token, "new_password": pw, "confirm_password": pw,
    })


def _extract_link(raw_email: str) -> str:
    """从 sink 收到的原始邮件里提取重置链接。

    ⚠️ EmailMessage.set_content 默认对含非 ASCII 的正文用 base64
    `Content-Transfer-Encoding`，链接会被折行 ⇒ 必须先解码正文再匹配。
    """
    body = raw_email
    if "Content-Transfer-Encoding: base64" in raw_email:
        b64 = raw_email.split("\r\n\r\n", 1)[-1]
        import base64
        body = base64.b64decode(re.sub(r"\s+", "", b64)).decode("utf-8", "replace")
    m = re.search(r"https?://\S*?/reset-password\?token=\S+", body)
    assert m, f"sink 收到的邮件正文里没有重置链接:\n{body[:500]}"
    return m.group(0).strip()


def _logs(recs) -> str:
    return "\n".join(r.getMessage() for r in recs)


# ===========================================================================
# 场景
# ===========================================================================
async def s1_s2_plaintext_delivery_and_reset():
    """S1+S2：明文投递到本地 sink + 用真实 token 改密成功。"""
    print("\n" + "=" * 70)
    print("S1+S2  SMTP_USE_TLS=false → 本地 sink 明文投递 + 真实 token 改密")
    print("=" * 70)
    sink = SmtpSink()
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)

    # 配置：TLS 关闭（本地 sink 无 TLS），基址走 API_BASE_URL
    setattr(settings, "smtp_host", "127.0.0.1")
    setattr(settings, "smtp_port", sink.port)
    setattr(settings, "smtp_from", "no-reply@example.com")
    setattr(settings, "smtp_username", "")
    setattr(settings, "smtp_password", "")
    setattr(settings, "smtp_use_tls", False)
    setattr(settings, "password_reset_frontend_base", "")
    setattr(settings, "api_base_url", "http://127.0.0.1:8488")

    async with _make_client() as client:
        resp = await _forgot(client, email)
        assert resp.status_code == 200, resp.text
        assert "重置链接已发送" in resp.json()["message"], resp.text
        print(f"[S1] forgot-password → 200 统一成功 ✓")

        # 等 sink 收到（真实 SMTP 会话）
        for _ in range(50):
            if sink.messages:
                break
            await asyncio.sleep(0.1)
        assert sink.messages, "sink 未收到任何邮件！"
        raw = sink.messages[-1]
        assert "重置你的登录密码" in raw or "=?utf-8?" in raw, "邮件主题缺失"
        link = _extract_link(raw)
        token = link.split("token=")[1]
        assert token, "链接里没有 token"
        print(f"[S1] sink 收到邮件 ✓  From={re.search(r'From: (.+)', raw).group(1)}")
        print(f"[S1] 正文含重置链接 ✓  base={link.split('/reset-password')[0]}")
        print(f"[S1] 链接为一次性 token（sha256 前12位）={_hash_token(token)[:12]}…")

        # 库里只存哈希，不存明文（OBS-1 既有契约，回归确认）
        rows = _dbc.db_manager.execute_query(
            "SELECT token_hash FROM password_reset_tokens ORDER BY id DESC LIMIT 1", []
        )
        assert rows and rows[0]["token_hash"] == _hash_token(token), "库中 token 哈希与明文不符"
        assert token not in str(rows), "明文 token 泄进数据库！"
        print(f"[S1] 库中只存 sha256 哈希、无明文 ✓")

        # S2：用真实 token 改密
        resp2 = await _reset(client, token)
        assert resp2.status_code == 200, resp2.text
        assert "密码重置成功" in resp2.json()["message"], resp2.text
        print(f"[S2] reset-password 用真实 token → 200 改密成功 ✓")

        # token 一次性：再用应失效
        resp3 = await _reset(client, token, "Another123!")
        assert resp3.status_code == 400 and "已使用" in resp3.json()["detail"], resp3.text
        print(f"[S2] 同一 token 复用 → 400 已使用（一次性作废）✓")

        # 新密码真能登录（verify_password 对新哈希）
        urow = _dbc.db_manager.execute_query(
            "SELECT password_hash FROM users WHERE email = ?", [email]
        )
        assert auth.verify_password("NewPass123!", urow[0]["password_hash"]), "新密码未生效"
        print(f"[S2] 新密码 verify_password 校验通过 ✓")

    sink.close()
    print(f"[S1+S2] 通过（隔离临时账号 {email}，库 {os.environ['SQLITE_DATABASE_FILE']} 已弃）")


async def s3_starttls_downgrade():
    """S3：smtp_use_tls=true 但 sink 不宣告 STARTTLS ⇒ 降级 + warning，不崩溃。"""
    print("\n" + "=" * 70)
    print("S3  SMTP_USE_TLS=true 但 sink 不宣告 STARTTLS ⇒ 降级 + warning 不崩溃")
    print("=" * 70)
    sink = SmtpSink()
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)
    setattr(settings, "smtp_host", "127.0.0.1")
    setattr(settings, "smtp_port", sink.port)
    setattr(settings, "smtp_from", "no-reply@example.com")
    setattr(settings, "smtp_use_tls", True)     # ← 关键：要 STARTTLS
    setattr(settings, "password_reset_frontend_base", "")

    logger = logging.getLogger("backend.services.password_reset_mailer")
    records = []
    h = logging.Handler()
    h.emit = lambda r: records.append(r)
    logger.addHandler(h)
    logger.setLevel(logging.WARNING)

    async with _make_client() as client:
        resp = await _forgot(client, email)
        assert resp.status_code == 200, resp.text
        for _ in range(50):
            if sink.messages:
                break
            await asyncio.sleep(0.1)
        assert sink.messages, "降级场景 sink 未收到邮件（不应崩溃）"
        assert _extract_link(sink.messages[-1])  # 邮件内容完好
        logs = _logs(records)
        assert "STARTTLS" in logs and "降级" in logs or "明文" in logs, f"未记录降级 warning: {logs}"
        assert resp.json()["message"].startswith("如果该邮箱已注册")
        print(f"[S3] TLS=true + sink 不支持 STARTTLS ⇒ 降级投递成功、记录 warning ✓")
        print(f"[S3] warning 日志: {logs.strip()}")
    logger.removeHandler(h)
    sink.close()


async def s4_frontend_base():
    """S4：PASSWORD_RESET_FRONTEND_BASE 生效；未设置时回落 API_BASE_URL。"""
    print("\n" + "=" * 70)
    print("S4  PASSWORD_RESET_FRONTEND_BASE 覆盖链接基址；空则回落 API_BASE_URL")
    print("=" * 70)
    sink = SmtpSink()
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)
    setattr(settings, "smtp_host", "127.0.0.1")
    setattr(settings, "smtp_port", sink.port)
    setattr(settings, "smtp_from", "no-reply@example.com")
    setattr(settings, "smtp_use_tls", False)
    setattr(settings, "api_base_url", "https://api-default.example.com")

    # 4a 未设置 → 回落 API_BASE_URL
    setattr(settings, "password_reset_frontend_base", "")
    async with _make_client() as client:
        await _forgot(client, email)
        for _ in range(50):
            if sink.messages:
                break
            await asyncio.sleep(0.1)
        link = _extract_link(sink.messages[-1])
        assert link.startswith("https://api-default.example.com/reset-password"), link
        print(f"[S4a] 未设置 FRONTEND_BASE ⇒ 回落 API_BASE_URL ✓  {link}")

    # 4b 设置后 → 用该基址
    sink.messages.clear()
    ns2 = uuid.uuid4().hex[:8]
    email2 = f"obs1b-verify-{ns2}@example.com"
    _seed_user(email2)
    setattr(settings, "password_reset_frontend_base", "https://front.example.com/")
    async with _make_client() as client:
        await _forgot(client, email2)
        for _ in range(50):
            if sink.messages:
                break
            await asyncio.sleep(0.1)
        link2 = _extract_link(sink.messages[-1])
        assert link2.startswith("https://front.example.com/reset-password"), link2
        # 末尾多余 "/" 被正确 rstrip，不出现 //reset-password
        assert "//reset-password" not in link2, link2
        print(f"[S4b] 设置 FRONTEND_BASE ⇒ 链接用该基址（尾斜杠已 rstrip）✓  {link2}")
    sink.close()
    # 还原 FRONTEND_BASE（api_base_url 由 main 统一管理，不在此重置）
    setattr(settings, "password_reset_frontend_base", "")


async def s5_delivery_failure():
    """S5：SMTP 投递失败（连接被拒）⇒ 对外统一成功 + 日志记失败原因且无明文 token。"""
    print("\n" + "=" * 70)
    print("S5  SMTP 投递失败（连接被拒）⇒ 对外统一成功 + 日志记原因、不记明文 token")
    print("=" * 70)
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)
    # 指向一个几乎肯定没人监听的端口 → 连接被拒
    setattr(settings, "smtp_host", "127.0.0.1")
    setattr(settings, "smtp_port", 1)
    setattr(settings, "smtp_from", "no-reply@example.com")
    setattr(settings, "smtp_use_tls", False)
    setattr(settings, "password_reset_frontend_base", "")

    logger = logging.getLogger("backend.routers.auth")
    records = []
    h = logging.Handler()
    h.emit = lambda r: records.append(r)
    logger.addHandler(h)
    logger.setLevel(logging.DEBUG)

    async with _make_client() as client:
        resp = await _forgot(client, email)
        assert resp.status_code == 200, resp.text                       # 防枚举：对外仍成功
        assert "重置链接已发送" in resp.json()["message"]
        logs = _logs(records)
        assert "投递失败" in logs, f"日志未记录投递失败: {logs}"
        assert email in logs, f"日志未记录目标邮箱: {logs}"
        assert "token_hash_prefix=" in logs, "日志缺 token 哈希前缀（排障关联）"
        # SEC-1：绝不出现明文 token / reset_link
        assert "token=" not in logs.replace("token_hash_prefix=", ""), f"日志出现 token= : {logs}"
        assert "reset-password?token=" not in logs, "日志泄 reset_link！"
        print(f"[S5] 对外 200 统一成功（防枚举）✓")
        print(f"[S5] 日志记投递失败原因 + to + token_hash_prefix，无明文 token ✓")
        print(f"[S5] 日志片段: {logs.strip()[:200]}…")
    logger.removeHandler(h)


async def s6_unconfigured():
    """S6：SMTP 未配置 ⇒ EmailNotConfiguredError + 日志记录 + 对外统一成功。"""
    print("\n" + "=" * 70)
    print("S6  SMTP 未配置 ⇒ EmailNotConfiguredError + 日志 + 对外统一成功")
    print("=" * 70)
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)
    setattr(settings, "smtp_host", "")     # ← 未配置
    setattr(settings, "smtp_from", "")

    assert password_reset_mailer.is_email_configured() is False
    logger = logging.getLogger("backend.routers.auth")
    records = []
    h = logging.Handler()
    h.emit = lambda r: records.append(r)
    logger.addHandler(h)
    logger.setLevel(logging.DEBUG)

    async with _make_client() as client:
        resp = await _forgot(client, email)
        assert resp.status_code == 200
        assert "重置链接已发送" in resp.json()["message"]
        logs = _logs(records)
        assert "未投递" in logs and "未配置" in logs, f"日志未记录未配置: {logs}"
        assert "token_hash_prefix=" in logs
        assert "token=" not in logs.replace("token_hash_prefix=", "")
        assert "reset-password?token=" not in logs
        print(f"[S6] is_email_configured()=False ⇒ EmailNotConfiguredError ✓")
        print(f"[S6] 对外 200 统一成功（防枚举）+ 日志记未投递原因 ✓")
        print(f"[S6] 日志片段: {logs.strip()[:200]}…")
    logger.removeHandler(h)


async def s7_sec1_no_token_in_logs():
    """S7：SEC-1 未回退——成功投递路径下，默认 DEBUG 关闭，日志无明文 token。"""
    print("\n" + "=" * 70)
    print("S7  SEC-1 未回退：成功投递下日志无明文 token / reset_link（DEBUG 默认关）")
    print("=" * 70)
    assert settings.password_reset_debug_log_token is False, "DEBUG 开关应默认关闭"
    sink = SmtpSink()
    ns = uuid.uuid4().hex[:8]
    email = f"obs1b-verify-{ns}@example.com"
    _seed_user(email)
    setattr(settings, "smtp_host", "127.0.0.1")
    setattr(settings, "smtp_port", sink.port)
    setattr(settings, "smtp_from", "no-reply@example.com")
    setattr(settings, "smtp_use_tls", False)
    setattr(settings, "password_reset_frontend_base", "")

    root = logging.getLogger()
    records = []
    h = logging.Handler()
    h.emit = lambda r: records.append(r)
    root.addHandler(h)
    root.setLevel(logging.DEBUG)

    async with _make_client() as client:
        resp = await _forgot(client, email)
        assert resp.status_code == 200
        for _ in range(50):
            if sink.messages:
                break
            await asyncio.sleep(0.1)
        token = _extract_link(sink.messages[-1]).split("token=")[1]
        logs = _logs(records)
        assert token not in logs, "明文 token 泄进日志（SEC-1 回退）！"
        assert "reset-password?token=" not in logs, "reset_link 泄进日志（SEC-1 回退）！"
        print(f"[S7] 全部日志中无明文 token、无 reset_link ✓（SEC-1 未回退）")
    root.removeHandler(h)
    sink.close()


async def main():
    print("=" * 70)
    print("OBS-1b 本地真实投递验证")
    print(f"隔离临时库: {os.environ['SQLITE_DATABASE_FILE']}")
    print("⛔ 全程自建临时账号，不触碰 autograph-qa-* 等红线账号")
    print("=" * 70)
    # 全局默认 API 基址（链接回落用）；S4 会覆盖验证回落与 FRONTEND_BASE 两种取值
    setattr(settings, "api_base_url", "http://127.0.0.1:8488")
    await s1_s2_plaintext_delivery_and_reset()
    await s3_starttls_downgrade()
    await s4_frontend_base()
    await s5_delivery_failure()
    await s6_unconfigured()
    await s7_sec1_no_token_in_logs()
    print("\n" + "=" * 70)
    print("✅ 全部 7 个场景通过：真实投递链路 + 失败/未配置/SEC-1 行为均符合验收")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
