#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC 配置链路回归（域名前置缺陷修复专项）。

覆盖本次定位并修复的三个缺陷，每个用例都必须对目标缺陷有鉴别力：

1. `settings.gsc_credentials_path` 从未声明 ⇒ extra="ignore" 下环境变量被静默丢弃，
   getattr 恒回落相对路径 "credentials.json" ⇒ 凭据文件放哪都找不到。
   判据：字段必须存在于 Settings 字段集中；环境变量必须能覆盖它。

2. 凭据路径含 "~" 时未 expanduser ⇒ 解析到 "/~/<path>"（不存在）。
   判据：设 "~/<name>" 且文件真实存在于 HOME 下时，解析结果必须指向该真实文件。

3. `backend/core/redis_config.py` 只读 REDIS_URL，缺失时回落 localhost:6379
   ⇒ 线上 compose（只设 REDIS_HOST/REDIS_PORT）GSC OAuth 实际连容器自己，必然失败。
   判据：只有 REDIS_HOST/PORT 时必须组装出该 host:port，不得回落 localhost。

鉴别力自证：
- 变异①：把 Settings.gsc_credentials_path 删掉 ⇒ 用例 1/2 必须红。
- 变异②：把 _resolve_redis_url 改回只读 REDIS_URL ⇒ 用例 3 必须红。
"""

import os

import pytest

from backend.core.settings import Settings, get_settings


# =========================================================================
# 缺陷 1：gsc_credentials_path 字段缺失（extra=ignore 静默丢弃）
# =========================================================================

def test_gsc_credentials_path_field_is_declared():
    """判据：字段必须显式声明在 Settings 上（否则 extra=ignore 会静默丢环境变量）。"""
    assert "gsc_credentials_path" in Settings.model_fields, (
        "Settings 未声明 gsc_credentials_path ⇒ extra='ignore' 下 GSC_CREDENTIALS_PATH "
        "会被静默丢弃，getattr 恒回落相对路径"
    )


def test_gsc_credentials_path_env_var_is_honored(monkeypatch):
    """判据：环境变量必须能覆盖默认值（不被 extra=ignore 丢弃）。"""
    monkeypatch.setenv("GSC_CREDENTIALS_PATH", "/tmp/custom-creds.json")
    s = Settings(_env_file=None)
    assert s.gsc_credentials_path == "/tmp/custom-creds.json"


def test_gsc_state_hmac_secret_env_var_is_honored(monkeypatch):
    """判据：HMAC 密钥同样必须能经环境变量注入（⛔ 禁硬编码）。"""
    monkeypatch.setenv("GSC_STATE_HMAC_SECRET", "x" * 64)
    s = Settings(_env_file=None)
    assert s.gsc_state_hmac_secret == "x" * 64


# =========================================================================
# 缺陷 2：凭据路径 ~ 未展开
# =========================================================================

def test_resolve_credentials_path_expands_user(monkeypatch, tmp_path):
    """判据：路径写成 "~/<name>" 时必须解析到 HOME 下的真实文件。"""
    from backend.routers import gsc_auth

    home = tmp_path / "home"
    (home / ".autograph").mkdir(parents=True)
    creds = home / ".autograph" / "gsc_credentials.json"
    creds.write_text("{}")

    monkeypatch.setenv("HOME", str(home))
    s = get_settings()
    monkeypatch.setattr(s, "gsc_credentials_path", "~/.autograph/gsc_credentials.json")

    resolved = gsc_auth._resolve_credentials_path(s)
    assert resolved == str(creds), f"~ 未展开：解析到 {resolved}"
    assert os.path.isfile(resolved)
    # 存在性校验单独由 _assert_credentials_file_exists 负责
    gsc_auth._assert_credentials_file_exists(resolved)


def test_assert_credentials_file_exists_raises_when_missing(monkeypatch, tmp_path):
    """判据：文件不存在时必须抛 FileNotFoundError（可被上层转成明确提示），
    而非静默回落相对路径或退化成通用 500。

    ⛔ 路径解析与存在性校验是两个职责：解析是纯函数（便于测试与复用），
    校验只在真正要读文件前调用（否则会误伤 mock 掉 Flow 的单元测试场景）。
    """
    from backend.routers import gsc_auth

    missing = str(tmp_path / "nope.json")
    with pytest.raises(FileNotFoundError) as ei:
        gsc_auth._assert_credentials_file_exists(missing)
    assert "nope.json" in str(ei.value)
    assert "GSC_CREDENTIALS_PATH" in str(ei.value)


def test_resolve_credentials_path_is_pure_and_does_not_require_file(monkeypatch, tmp_path):
    """判据：解析函数本身【不得】因文件不存在而抛错——
    既有单元测试 mock 掉 Flow.from_client_secrets_file，故意不提供真实凭据文件；
    若解析函数强制校验存在性会把这些测试全部打红（曾真实发生）。"""
    from backend.routers import gsc_auth

    s = get_settings()
    monkeypatch.setattr(s, "gsc_credentials_path", str(tmp_path / "definitely-missing.json"))

    resolved = gsc_auth._resolve_credentials_path(s)
    assert resolved.endswith("definitely-missing.json")
    assert not os.path.isfile(resolved)  # 确认文件确实不存在


def test_resolve_credentials_path_default_is_repo_external(monkeypatch):
    """判据：默认路径必须在仓库外（⛔ 凭据绝不进仓库）。"""
    s = Settings(_env_file=None)
    assert s.gsc_credentials_path.startswith("~"), "默认凭据路径应指向用户目录"
    assert "/repo/" not in s.gsc_credentials_path


# =========================================================================
# 缺陷 3：redis_config 只读 REDIS_URL ⇒ 回落 localhost:6379
# =========================================================================

def test_resolve_redis_url_uses_host_port_when_no_url(monkeypatch):
    """判据：只设 REDIS_HOST/REDIS_PORT（线上 compose 的实际情况）时，
    必须组装出该 host:port，不得回落 localhost。

    ⚠️ 必须显式清掉 REDIS_PASSWORD：宿主仓库根存在 .env，且某些 load_dotenv()
    会【向上搜索】找到它（worktree 位于主仓目录下时必然命中）⇒ 密码被注入环境，
    URL 会变成 redis://:xxx@redis:6379/0。此处测的是"无密码"场景，必须隔离。
    """
    from backend.core.redis_config import _resolve_redis_url

    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("REDIS_PASSWORD", raising=False)
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("REDIS_PORT", "6379")

    url = _resolve_redis_url()
    assert url == "redis://redis:6379/0", f"回落到了错误的 host：{url}"
    assert "localhost" not in url
    assert "@" not in url, "无密码场景不应带密码段"


def test_resolve_redis_url_prefers_explicit_url(monkeypatch):
    """判据：REDIS_URL 显式给出时优先（不破坏既有用法）。"""
    from backend.core.redis_config import _resolve_redis_url

    monkeypatch.setenv("REDIS_URL", "redis://explicit:6380/3")
    monkeypatch.setenv("REDIS_HOST", "redis")

    assert _resolve_redis_url() == "redis://explicit:6380/3"


def test_resolve_redis_url_includes_password(monkeypatch):
    """判据：有密码时必须组装带密码的 URL（对齐 quota_engine 口径）。"""
    from backend.core.redis_config import _resolve_redis_url

    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("REDIS_PORT", "6379")
    monkeypatch.setenv("REDIS_PASSWORD", "s3cr3t")

    url = _resolve_redis_url()
    assert url == "redis://:s3cr3t@redis:6379/0"


def test_resolve_redis_url_defaults_when_nothing_set(monkeypatch):
    """判据：什么都没设时回落 localhost（本地开发默认行为不变）。"""
    from backend.core.redis_config import _resolve_redis_url

    for k in ("REDIS_URL", "REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD"):
        monkeypatch.delenv(k, raising=False)

    assert _resolve_redis_url() == "redis://localhost:6379/0"
