#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""OBS-1b · docker-compose SMTP 透传机器门禁。

背景（本卡真正的部署缺口）：`deploy/docker/docker-compose.test.yml` 的 backend 服务
此前**完全没有** SMTP 变量透传 ⇒ 即便用户在 `deploy/docker/.env.test` 配了
`SMTP_HOST/SMTP_FROM` 等，容器内 `settings.smtp_host` 仍恒为 `""`
⇒ forgot-password 100% 走「邮件服务未配置」分支，重置邮件一封都投不出去。
根因与 `backend/core/settings.py` 的 `model_config` 中 `extra="ignore"` 一致：
**未声明的 env 会被静默丢弃**。

本门禁的目的：防止将来有人删掉 compose 里这些透传行，导致投递**再次静默失效**
（不报错、只丢功能，最阴险）。判据是**解析 YAML 后** backend 服务的 `environment`
里必须真实存在 7 个键——不是字符串包含匹配（那样注释掉也会假绿）。

鉴别力：`test_missing_smtp_host_line_fails`（变异验证）——把 compose 里
`SMTP_HOST` 那行删掉，本门禁**必须变红**。实测见
`workspace/t_r8_residual/OBS-1b-report.md`。

用法（默认解析仓库内真实 compose）：
    pytest backend/tests/unit/test_obs1b_compose_smtp_passthrough.py -q
也支持 CLI 指定 compose 路径做变异验证（供脚本调用，不走 conftest 的 DB 守卫）：
    python backend/tests/unit/test_obs1b_compose_smtp_passthrough.py <compose.yml> [--expect-pass|--expect-fail]
"""

import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# ⛔ 独立脚本模式：`python 本文件 <path>` 直接运行时，绝不 import pytest/conftest，
#   也不触碰任何数据库——只做纯 YAML 解析断言。这样可在**临时 compose 副本**上做
#   变异验证，而不会因 conftest 的「非 sqlite 测试库 fail-fast」守卫被拒。
# ---------------------------------------------------------------------------
if __name__ == "__main__" and len(sys.argv) >= 2:
    import yaml as _yaml

    target = Path(sys.argv[1]).resolve()
    expect = sys.argv[2] if len(sys.argv) >= 3 else "--expect-pass"
    required = [
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_USERNAME",
        "SMTP_PASSWORD",
        "SMTP_FROM",
        "SMTP_USE_TLS",
        "SMTP_USE_SSL",
        "PASSWORD_RESET_FRONTEND_BASE",
    ]
    data = _yaml.safe_load(target.read_text(encoding="utf-8"))
    env = (data.get("services") or {}).get("backend", {}).get("environment") or {}
    missing = [k for k in required if k not in env]
    ok = not missing
    print(f"[gate] compose={target}")
    print(f"[gate] backend.environment 含 SMTP 相关键: {sorted(k for k in env if 'SMTP' in k or 'PASSWORD_RESET' in k)}")
    if ok:
        print("[gate] 结果: PASS —— 7 个透传键全部存在")
    else:
        print(f"[gate] 结果: FAIL —— 缺失透传键: {missing}")
    if expect == "--expect-fail":
        sys.exit(0 if not ok else 1)  # 期望它红：真红了才算门禁有鉴别力
    sys.exit(0 if ok else 1)


import pytest  # noqa: E402  （仅 pytest 模式才导入）

_REPO_ROOT = Path(__file__).resolve().parents[3]
_COMPOSE_PATH = _REPO_ROOT / "deploy" / "docker" / "docker-compose.test.yml"

# compose backend 服务里**必须**存在的 7 个透传键（缺任一 ⇒ 投递静默失效）
REQUIRED_SMTP_KEYS = [
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
    "SMTP_FROM",
    "SMTP_USE_TLS",
    "SMTP_USE_SSL",
    "PASSWORD_RESET_FRONTEND_BASE",
]


def _load_backend_env(compose_path: Path | None = None) -> dict:
    """解析 compose YAML，返回 backend 服务的 environment 字典。

    ⛔ 刻意用 YAML 解析而非文本 grep：注释掉的 `# SMTP_HOST: ...` 行会被 grep
    匹配到而假绿；YAML 解析后注释行根本不进 dict，才能真实反映容器拿到的 env。
    """
    import yaml

    path = compose_path or _COMPOSE_PATH
    assert path.exists(), f"compose 文件不存在: {path}"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    services = data.get("services") or {}
    assert "backend" in services, f"compose 缺 backend 服务: {list(services)}"
    env = services["backend"].get("environment") or {}
    assert isinstance(env, dict), f"backend.environment 应为映射，实为 {type(env)}"
    return env


def _compose_text() -> str:
    return _COMPOSE_PATH.read_text(encoding="utf-8")


class TestComposeSmtpPassthrough:
    """门禁主体：compose backend 服务的 SMTP 透传键必须齐全。"""

    def test_backend_environment_defines_all_seven_smtp_keys(self):
        """7 个透传键全部存在于 backend.environment（YAML 解析口径，注释行不算）。"""
        env = _load_backend_env()
        missing = [k for k in REQUIRED_SMTP_KEYS if k not in env]
        assert not missing, (
            f"compose backend 服务缺少 SMTP 透传键 {missing} ⇒ .env.test 配了也不生效，"
            f"forgot-password 会静默走「邮件未配置」分支（本卡修复的缺口会回归）。"
            f"现有关键: {sorted(k for k in env if 'SMTP' in k or 'PASSWORD_RESET' in k)}"
        )

    def test_keys_are_real_mapping_entries_not_comments(self):
        """键必须是真实 YAML 映射条目（非注释/非空）：值字段可被 `${VAR:-默认}` 形式解析。"""
        env = _load_backend_env()
        for k in REQUIRED_SMTP_KEYS:
            v = env[k]
            assert isinstance(v, str) and v.strip(), f"{k} 的值应非空字符串，实为 {v!r}"
            # 值应是 ${...:-...} 透传表达式（保证从 .env.test / 宿主 env 透传而非写死）
            assert v.startswith("${") and "}" in v, (
                f"{k} 应为 ${{VAR:-default}} 透传表达式以便外部注入，实为 {v!r}（写死会绕过 .env.test）"
            )

    def test_defaults_keep_unconfigured_behavior_unchanged(self):
        """默认值保持「未配置」语义不变：SMTP_HOST/SMTP_FROM 默认空 ⇒ 行为与改动前一致。"""
        env = _load_backend_env()
        # HOST/USERNAME/PASSWORD/FROM/FRONTEND_BASE 默认空 = 未配置 = 行为不变
        for k in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM", "PASSWORD_RESET_FRONTEND_BASE"):
            assert env[k] == "${%s:-}" % k, f"{k} 默认应为空（保持未配置语义），实为 {env[k]!r}"
        # PORT 默认 587、USE_TLS 默认 true（与 settings.py 默认一致）
        assert env["SMTP_PORT"] == "${SMTP_PORT:-587}", env["SMTP_PORT"]
        assert env["SMTP_USE_TLS"] == "${SMTP_USE_TLS:-true}", env["SMTP_USE_TLS"]
        # SMTP_USE_SSL 默认 false ⇒ 走原有 STARTTLS 路径，行为不变（OBS-1c）
        assert env["SMTP_USE_SSL"] == "${SMTP_USE_SSL:-false}", env["SMTP_USE_SSL"]

    def test_smtp_lines_are_active_not_commented(self):
        """回归保护：SMTP 透传行未被注释掉（防止「看起来在、实际被注释」的假绿）。"""
        text = _compose_text()
        for key in ("SMTP_HOST", "SMTP_FROM"):
            active_lines = [
                ln for ln in text.splitlines()
                if ln.strip().startswith(f"{key}:") and not ln.strip().startswith("#")
            ]
            assert active_lines, f"compose 中没有生效的 {key} 行（可能被注释）"


class TestGateDiscriminatingPower:
    """门禁鉴别力：变异验证——删掉 SMTP_HOST 行，门禁必须变红。"""

    def test_missing_smtp_host_line_fails(self, tmp_path):
        """把 compose 里 SMTP_HOST 那行删掉 ⇒ _load_backend_env 校验必须失败。"""
        import shutil

        mutated = tmp_path / "docker-compose.test.mutated.yml"
        shutil.copy(_COMPOSE_PATH, mutated)
        lines = mutated.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [
            ln for ln in lines
            if not (ln.strip().startswith("SMTP_HOST:") and not ln.strip().startswith("#"))
        ]
        assert len(kept) == len(lines) - 1, "变异未生效：未找到/未删掉 SMTP_HOST 行"
        mutated.write_text("".join(kept), encoding="utf-8")

        env = _load_backend_env(mutated)
        assert "SMTP_HOST" not in env, "变异后 SMTP_HOST 仍在 environment（变异无效）"
        # 门禁判据本身要能抓住这个变异：
        missing = [k for k in REQUIRED_SMTP_KEYS if k not in env]
        assert "SMTP_HOST" in missing, "门禁未抓住 SMTP_HOST 缺失（无鉴别力）"

    def test_commented_out_smtp_host_is_caught(self, tmp_path):
        """把 SMTP_HOST 行注释掉 ⇒ YAML 解析口径下同样变红（防「注释掉」式假绿）。"""
        import shutil

        mutated = tmp_path / "docker-compose.test.comment.yml"
        shutil.copy(_COMPOSE_PATH, mutated)
        lines = mutated.read_text(encoding="utf-8").splitlines(keepends=True)
        out = []
        for ln in lines:
            if ln.strip().startswith("SMTP_HOST:") and not ln.strip().startswith("#"):
                indent = ln[: len(ln) - len(ln.lstrip())]
                out.append(f"{indent}# SMTP_HOST: commented-out-for-mutation\n")
            else:
                out.append(ln)
        mutated.write_text("".join(out), encoding="utf-8")

        env = _load_backend_env(mutated)
        assert "SMTP_HOST" not in env
        assert "SMTP_HOST" in [k for k in REQUIRED_SMTP_KEYS if k not in env]
