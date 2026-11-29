"""REDIS-HYGIENE-01 回归测试：日志凭据脱敏 + Redis URL 口径统一。

覆盖两个缺陷：
- P2：`RedisManager` 连上后把【含密码的完整 URL】写进 INFO 日志 ⇒ 密码进日志文件/采集系统。
- P3：`Settings.redis_url` 不读 `REDIS_URL`、默认端口 8479 与部署映射 8480 矛盾（第三套口径）。

⚠️ 环境隔离：本仓库根存在 .env，且 `core.database_config` 等模块会 `load_dotenv()` 向上搜索命中它
⇒ 每个用例都显式 `delenv` 清理 REDIS_* 再按需 setenv，避免被宿主环境串味。
⚠️ 本文件里的密码串全部是【假的 canary】，用于断言"日志里不得出现它"，不是任何真实凭据。
"""

import asyncio
import logging

import pytest

from core.settings import Settings

# canary：故意长得像密码但没有对应任何真实凭据；断言它不得出现在日志里
CANARY_PASSWORD = "canary-fake-pw-do-not-use"


# =========================================================================
# 公共夹具
# =========================================================================

@pytest.fixture(autouse=True)
def _isolate_redis_env(monkeypatch):
    """每个用例前后都清空 REDIS_* 与单例，保证不受宿主 .env / 前序用例影响。"""
    from backend.core import redis_config

    for key in ("REDIS_URL", "REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    monkeypatch.setattr(redis_config.RedisManager, "_instance", None)
    yield
    redis_config.RedisManager._instance = None


class _FakeRedis:
    """替身：只提供 `ping()`，让真实 `logger.info` 分支得以执行。

    打桩 `from_url` 而非打桩 `get_instance`，是为了让被测的那行日志语句
    与线上真实路径完全一致（打桩范围越窄，测试越有鉴别力）。
    """

    def __init__(self):
        self.ping_called = False

    async def ping(self):
        self.ping_called = True
        return True


def _captured_log_text(caplog) -> str:
    return "\n".join(record.getMessage() for record in caplog.records)


# =========================================================================
# A · 缺陷 1：成功连接的日志不得含密码（但必须保留 host:port/db）
# =========================================================================

@pytest.mark.parametrize(
    "env_setup",
    [
        # 形态 1：显式 REDIS_URL 自带密码
        {"REDIS_URL": f"redis://:{CANARY_PASSWORD}@canary-host:6381/3"},
        # 形态 2：分项变量组装出带密码 URL（本次修复扩大的触发面）
        {
            "REDIS_HOST": "canary-host",
            "REDIS_PORT": "6381",
            "REDIS_DB": "3",
            "REDIS_PASSWORD": CANARY_PASSWORD,
        },
    ],
    ids=["from_redis_url", "from_redis_password_parts"],
)
def test_connect_log_does_not_leak_password(monkeypatch, caplog, env_setup):
    """判据：连上 Redis 的 INFO 日志【不含密码】，但【仍含 host:port/db】。"""
    from backend.core import redis_config

    for key, value in env_setup.items():
        monkeypatch.setenv(key, value)

    fake = _FakeRedis()
    monkeypatch.setattr(redis_config.redis, "from_url", lambda *a, **kw: fake)

    with caplog.at_level(logging.INFO, logger=redis_config.logger.name):
        asyncio.run(redis_config.RedisManager.get_instance())

    assert fake.ping_called, "连接判定路径未执行（ping 未被调用），本用例失去鉴别力"

    text = _captured_log_text(caplog)
    assert text, "未捕获到任何日志，用例失去鉴别力"
    assert CANARY_PASSWORD not in text, f"密码明文进了日志: {text}"
    # 可排查性不许丢：host:port/db 必须仍可见
    assert "canary-host:6381/3" in text, f"日志丢了 host:port/db 定位信息: {text}"


def test_connect_failure_log_does_not_leak_password(monkeypatch, caplog):
    """判据：连接失败的 ERROR 日志同样不得含密码（泄露点不得从 info 挪到 error）。"""
    from backend.core import redis_config

    monkeypatch.setenv("REDIS_URL", f"redis://:{CANARY_PASSWORD}@canary-host:6381/3")

    def _boom(*args, **kwargs):
        raise ConnectionError(f"Error connecting to redis://:{CANARY_PASSWORD}@canary-host:6381/3")

    monkeypatch.setattr(redis_config.redis, "from_url", _boom)

    with caplog.at_level(logging.ERROR, logger=redis_config.logger.name):
        with pytest.raises(ConnectionError):
            asyncio.run(redis_config.RedisManager.get_instance())

    text = _captured_log_text(caplog)
    assert text, "未捕获到任何日志，用例失去鉴别力"
    assert CANARY_PASSWORD not in text, f"异常日志泄露了密码: {text}"
    assert "canary-host:6381/3" in text, f"异常日志丢了 host:port/db 定位信息: {text}"


def test_redact_redis_url_keeps_shape():
    """判据：脱敏函数保留 scheme/host/port/db，只抹 userinfo。"""
    from backend.core.redis_config import redact_redis_url

    assert (
        redact_redis_url(f"redis://:{CANARY_PASSWORD}@h:6379/2") == "redis://***@h:6379/2"
    )
    # 无密码场景不该凭空长出 ***@
    assert redact_redis_url("redis://h:6379/2") == "redis://h:6379/2"
    # rediss（TLS）同样处理
    assert (
        redact_redis_url(f"rediss://:{CANARY_PASSWORD}@h:6380/0") == "rediss://***@h:6380/0"
    )
    # 畸形串（缺端口、括号不闭合）也必须抹掉 userinfo，不得回退打印原串
    for malformed in (
        f"redis://:{CANARY_PASSWORD}@[bad",
        f"redis://:{CANARY_PASSWORD}@h",  # 缺 /db
        f"redis://user:{CANARY_PASSWORD}@h:6379/0",  # 带用户名
    ):
        assert CANARY_PASSWORD not in redact_redis_url(malformed)


# =========================================================================
# B · 缺陷 2：Settings.redis_url 与 _resolve_redis_url 口径统一
# =========================================================================

def test_settings_redis_url_prefers_redis_url_env(monkeypatch):
    """判据：只设 REDIS_URL（不设 REDIS_HOST/PORT）时，settings.redis_url == 该 REDIS_URL。"""
    monkeypatch.setenv("REDIS_URL", "redis://url-only-host:6390/5")

    settings = Settings(_env_file=None)

    assert settings.redis_url == "redis://url-only-host:6390/5"


def test_settings_redis_url_equals_resolver_when_only_parts_set(monkeypatch):
    """判据：只有分项变量时与 _resolve_redis_url() 完全一致（不再是第三套口径）。"""
    from backend.core.redis_config import _resolve_redis_url

    monkeypatch.setenv("REDIS_HOST", "parts-host")
    monkeypatch.setenv("REDIS_PORT", "6391")
    monkeypatch.setenv("REDIS_DB", "7")

    settings = Settings(_env_file=None)

    assert settings.redis_url == _resolve_redis_url()
    assert settings.redis_url == "redis://parts-host:6391/7"


def test_settings_redis_url_includes_password_like_resolver(monkeypatch):
    """判据：分项密码场景下仍组装带密码 URL（行为与 _resolve_redis_url 一致）。"""
    monkeypatch.setenv("REDIS_HOST", "pw-host")
    monkeypatch.setenv("REDIS_PORT", "6392")
    monkeypatch.setenv("REDIS_PASSWORD", CANARY_PASSWORD)

    settings = Settings(_env_file=None)

    # 注意：URL 本身必须带密码（否则连不上），脱敏只发生在日志边界
    assert settings.redis_url == f"redis://:{CANARY_PASSWORD}@pw-host:6392/0"


def test_redis_port_default_matches_deployed_mapping():
    """判据：redis_port 默认值必须与线上测试版部署栈的宿主映射 8480 一致（不再 8479）。"""
    from backend.core.settings import Settings as SettingsCls

    default_port = SettingsCls.model_fields["redis_port"].default
    assert default_port == 8480, f"redis_port 默认值 {default_port} 与部署映射 8480 不一致"


# =========================================================================
# B-4 · 两个活调用点仍能拿到 URL
# =========================================================================

def test_quota_engine_gets_settings_redis_url(monkeypatch):
    """判据：quota_engine.get_quota_engine() 传给 QuotaEngine 的是统一口径的 URL。"""
    from backend.core import settings as settings_module
    from backend.services import quota_engine as qe

    monkeypatch.setenv("REDIS_URL", "redis://qe-host:6393/9")
    # 单例与 settings 全局实例都会被 env 影响：redis_url 是运行时求值的 property
    monkeypatch.setattr(qe, "_quota_engine", None)

    engine = qe.get_quota_engine()
    try:
        assert engine.redis_url == "redis://qe-host:6393/9"
    finally:
        monkeypatch.setattr(qe, "_quota_engine", None)


def test_action_limiter_uses_settings_redis_url(monkeypatch):
    """判据：ActionLimiter._get_redis() 从 settings.redis_url 取到统一口径的 URL。"""
    from backend.services.agent import action_limiter as al

    monkeypatch.setenv("REDIS_URL", "redis://al-host:6394/1")

    received = {}

    class _FakeRedisLib:
        @staticmethod
        def from_url(url, **kwargs):
            received["url"] = url
            return object()

    monkeypatch.setattr("redis.asyncio.from_url", _FakeRedisLib.from_url, raising=False)

    limiter = al.ActionLimiter()
    limiter._redis = None
    asyncio.run(limiter._get_redis())

    assert received["url"] == "redis://al-host:6394/1"
