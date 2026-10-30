#!/usr/bin/env python3
"""第 ⑮ 道（部署前置）：GSC 三注入值上线前预检（g195-deploy-preflight）。

核验生产部署必需的三个环境变量（判据口径来自 DEPLOY.md:96-98 与
backend/routers/gsc_auth.py 的真实 fail-closed 行为，⛔ 不得自造）：

| 变量 | 缺失后果（已实跑取证） | 判红条件 |
|---|---|---|
| API_BASE_URL | gsc_auth.py _resolve_api_base：缺失/非法 scheme → ValueError（A 层 fail-closed 拒绝启用） | 存在 + scheme ∈ {http, https} |
| GSC_STATE_HMAC_SECRET | gsc_auth.py _gsc_state_fingerprint：缺失 → RuntimeError（HMAC 绑定值算不出） | 存在 + 长度 ≥ 32（与 DEPLOY.md:97 token_urlsafe(32) 一致） |
| GSC_FRONTEND_BASE | gsc_auth.py:401-411：缺失 → 302 落点回退后端域 → 前端路由 404（不报错，最阴） | 存在 + host ≠ API_BASE_URL 的 host |

设计约定：
- ⛔ 零硬编码域名/密钥值——判据全部来自输入值本身。
- ⛔ 严禁在缺变量时静默通过：缺任一 ⇒ 判红（RC=1）+ 逐项打印「变量名 / 缺失原因 / 期望形态 / 注册位置 DEPLOY.md:96-98」。
- ⛔ 严禁 print 任何密钥明文：GSC_STATE_HMAC_SECRET 只允许打印「是否存在 / 长度」。
- 两种取值来源：① 环境变量（Railway 部署）；② --env-file <path> 读 .env 风格文件（本地/CI）。
  合并规则：os.environ 优先，env-file 只补充环境中缺失的键。
- 门禁接入（A9）：门禁只应调 --self-test（不读真实 env ⇒ 缺变量不假红）；
  真实校验走独立入口（手动/部署前脚本调 --env-file 或直接读 env）。

用法：
    python scripts/p1a_deploy_preflight_check.py                    # 从环境变量核验
    python scripts/p1a_deploy_preflight_check.py --env-file .env    # 从 .env 风格文件核验
    python scripts/p1a_deploy_preflight_check.py --self-test        # 自测（含变异鉴别力）
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

# 注册位置（判红信息可操作项，A10）
_DEPLOY_REGISTRATION = "DEPLOY.md:96-98"
_MIN_SECRET_LEN = 32  # 与 DEPLOY.md:97 `secrets.token_urlsafe(32)` 口径一致
_VALID_SCHEMES = ("http", "https")

_REQUIRED_VARS = ("API_BASE_URL", "GSC_STATE_HMAC_SECRET", "GSC_FRONTEND_BASE")


# ============================================================================
# 判据纯函数（返回「红项」文本列表；空列表 = 该判据通过）
# ============================================================================

def judge_api_base_url(vals: dict[str, str]) -> list[str]:
    """A6: API_BASE_URL 存在 + scheme ∈ {http, https}（gsc_auth.py _resolve_api_base 同口径）。"""
    v = (vals.get("API_BASE_URL") or "").strip()
    if not v:
        return [
            f"API_BASE_URL 缺失（gsc_auth.py 将 raise ValueError，A 层 fail-closed 拒绝启用）\n"
            f"    期望形态：https://autograph-backend.<yourname>.up.railway.app（注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    scheme = (urlparse(v).scheme or "").lower()
    if scheme not in _VALID_SCHEMES:
        return [
            f"API_BASE_URL scheme 非法: {scheme!r}（仅 http/https；'not-a-url' 的 scheme 为空也算非法）\n"
            f"    期望形态：https://autograph-backend.<yourname>.up.railway.app（注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    return []


def judge_gsc_state_hmac_secret(vals: dict[str, str]) -> list[str]:
    """A7: GSC_STATE_HMAC_SECRET 存在 + 长度 ≥ 32（DEPLOY.md:97 token_urlsafe(32)）。

    ⛔ 只报「是否存在 / 长度」，严禁打印密钥明文（A4）。
    """
    v = vals.get("GSC_STATE_HMAC_SECRET") or ""
    if not v:
        return [
            "GSC_STATE_HMAC_SECRET 缺失（gsc_auth.py _gsc_state_fingerprint 将 raise RuntimeError，A 层 HMAC 算不出）\n"
            f"    期望形态：python -c \"import secrets; print(secrets.token_urlsafe(32))\"" 
            f" 生成（长度 ≥ {_MIN_SECRET_LEN}，注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    if len(v) < _MIN_SECRET_LEN:
        return [
            f"GSC_STATE_HMAC_SECRET 长度不足（当前长度 {len(v)} < {_MIN_SECRET_LEN}；"
            f"⛔ 实际值不在本输出中显示）\n"
            f"    期望形态：token_urlsafe(32) 生成，长度 ≥ {_MIN_SECRET_LEN}"
            f"（注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    return []


def judge_gsc_frontend_base(vals: dict[str, str]) -> list[str]:
    """A5: GSC_FRONTEND_BASE 存在 + host ≠ API_BASE_URL 的 host。

    依据 gsc_auth.py:401-411：缺失时 `os.getenv("GSC_FRONTEND_BASE", base)` 回退
    后端基址 ⇒ 302 落回后端域 ⇒ 前端路由 404（⛔ 不报错，最阴的一条）。
    同 host（无论值是否完全相等）⇒ 302 必然落后端域 ⇒ 等价于 404。
    """
    fe = (vals.get("GSC_FRONTEND_BASE") or "").strip()
    if not fe:
        return [
            "GSC_FRONTEND_BASE 缺失（gsc_auth.py 将回退后端基址，用户授权完 302 落后端域 ⇒ 前端 404 且无报错）\n"
            f"    期望形态：https://your-app.vercel.app（Vercel 前端域，≠ 后端域，注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    fe_host = (urlparse(fe).hostname or "").lower()
    # API_BASE_URL 的 host 也在这里取（不判 API 自身合法性——那是 judge_api_base_url 的职责）
    api = (vals.get("API_BASE_URL") or "").strip()
    api_host = (urlparse(api).hostname or "").lower()
    if fe_host and api_host and fe_host == api_host:
        return [
            f"GSC_FRONTEND_BASE 与 API_BASE_URL 同一 host（{fe_host}）⇒ 302 必落后端域 ⇒ 前端 404\n"
            f"    期望形态：前端域与后端域不同（如 https://your-app.vercel.app vs "
            f"https://autograph-backend.<yourname>.up.railway.app，注册位置 {_DEPLOY_REGISTRATION}）"
        ]
    return []


def _default_judges():
    return [judge_api_base_url, judge_gsc_state_hmac_secret, judge_gsc_frontend_base]


def check_values(vals: dict[str, str], judges=None) -> tuple[bool, list[str]]:
    """对一组输入值执行判据。返回 (是否全通过, 红项列表)。

    judges 可注入（self_test 变异鉴别力用）：移除某判据 ⇒ 对应红组应转绿。
    """
    judges = judges if judges is not None else _default_judges()
    reds: list[str] = []
    for j in judges:
        reds.extend(j(vals))
    return (not reds), reds


# ============================================================================
# 取值来源：环境变量 + --env-file
# ============================================================================

def parse_env_file(path: str | Path) -> dict[str, str]:
    """解析 .env 风格文件（KEY=VALUE，跳过 # 开头的注释行与空行）。

    ⛔ 不做行内 # 截断（URL 片段可能含 #）；不做变量替换（够用即可，
    不引入 dotenv 依赖）。值带匹配引号时剥掉引号。
    """
    result: dict[str, str] = {}
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"--env-file 不存在: {path}")
    for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            # 非 KEY=VALUE 行：跳过但不报错（宽松解析，兼容空行/注释尾）
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if (len(value) >= 2 and value[0] == value[-1]
                and value[0] in ("'", '"')):
            value = value[1:-1]
        result[key] = value
    return result


def resolve_values(env_file: str | None) -> dict[str, str]:
    """合并取值：os.environ 优先，--env-file 只补充环境中缺失的键。"""
    vals: dict[str, str] = {}
    if env_file:
        vals.update(parse_env_file(env_file))
    for key in _REQUIRED_VARS:
        if key in os.environ and os.environ[key]:
            vals[key] = os.environ[key]
    return vals


# ============================================================================
# self_test（A8 + A12② 变异鉴别力）
# ============================================================================

def self_test() -> int:
    """自测：5 组输入断言走向 + 逐判据移除变异（每个红组变绿 = 该判据有鉴别力）。

    全部纯内存构造，不读真实 env、不依赖生产凭据（⛔ 不满足 = 阻塞上报）。
    每组必须报出「命中 True/False」。
    """
    print("═══ 第 ⑮ 道（部署前置预检）自测：判据走向 + 变异鉴别力 ═══\n")

    # 合法的三值（self_test 专用测试数据，非判据硬编码）
    good_api = "https://autograph-backend.test.up.railway.app"
    good_fe = "https://autograph-app.example.com"
    good_secret = "a" * 40  # ≥32，仅长度相关

    cases = [
        ("① 三值齐全且异 host ⇒ 绿", {
            "API_BASE_URL": good_api,
            "GSC_STATE_HMAC_SECRET": good_secret,
            "GSC_FRONTEND_BASE": good_fe,
        }, True),
        ("② 缺 GSC_FRONTEND_BASE ⇒ 红", {
            "API_BASE_URL": good_api,
            "GSC_STATE_HMAC_SECRET": good_secret,
            # GSC_FRONTEND_BASE 缺失（模拟未注入）
        }, False),
        ("③ 两值同 host ⇒ 红", {
            "API_BASE_URL": "https://same-host.example.com/backend",
            "GSC_STATE_HMAC_SECRET": good_secret,
            "GSC_FRONTEND_BASE": "https://same-host.example.com",
        }, False),
        ("④ secret 长度 8 ⇒ 红", {
            "API_BASE_URL": good_api,
            "GSC_STATE_HMAC_SECRET": "12345678",  # 恰好 8 字符（< 32）
            "GSC_FRONTEND_BASE": good_fe,
        }, False),
        ("⑤ API_BASE_URL scheme ftp ⇒ 红", {
            "API_BASE_URL": "ftp://backend.example.com",
            "GSC_STATE_HMAC_SECRET": good_secret,
            "GSC_FRONTEND_BASE": good_fe,
        }, False),
    ]

    all_ok = True
    for name, vals, want in cases:
        ok, reds = check_values(vals)
        hit = ok == want
        print(f"  [基线] {name}: 判定={ok} 期望={'绿' if want else '红'} "
              f"→ {'✅ 命中' if hit else '❌ 偏离'}")
        if not ok and reds:
            print(f"         首条红因：{reds[0].splitlines()[0]}")
        all_ok = all_ok and hit
    print()

    # ── 变异鉴别力（A12②）：逐个移除判据，断言对应红组转绿 ─────────────
    judges = _default_judges()
    judge_names = ["API_BASE_URL", "GSC_STATE_HMAC_SECRET", "GSC_FRONTEND_BASE"]
    # 每个判据依赖哪个红组（组名），移除该判据后该组必须从红变绿
    # 第 ⑥-⑧ 组：让每个判据单独命中（前面 ②③④⑤ 已覆盖，这里按判据索引对齐）
    mut_targets = {
        0: {"⑤ API_BASE_URL scheme ftp ⇒ 红"},   # 移除 API 判据 → ⑤ 转绿
        1: {"④ secret 长度 8 ⇒ 红"},              # 移除 secret 判据 → ④ 转绿
        2: {"② 缺 GSC_FRONTEND_BASE ⇒ 红",       # 移除 frontend 判据 → ②③ 转绿
            "③ 两值同 host ⇒ 红"},
    }
    for idx, name in enumerate(judge_names):
        mutated = [j for i, j in enumerate(judges) if i != idx]
        flipped = [c for c in cases if c[0] in mut_targets[idx]]
        for cname, vals, _want in flipped:
            ok, _ = check_values(vals, mutated)
            hit = ok  # 移除判据后应转绿
            print(f"  [变异] 移除判据 {name:18s} → 组 {cname}: 判定={ok} "
                  f"→ {'✅ 转绿（有鉴别力）' if hit else '❌ 仍红（无鉴别力）'}")
            all_ok = all_ok and hit
    print()

    if all_ok:
        print("✅ 自测通过：5 组走向正确 + 逐判据移除变异全部转绿（判据对目标缺陷有鉴别力）")
        return 0
    print("❌ 自测失败（见上方 ❌ 项）")
    return 1


# ============================================================================
# 入口
# ============================================================================

def main() -> int:
    ap = argparse.ArgumentParser(description="GSC 部署前置预检（第⑮道，g195）")
    ap.add_argument("--env-file", metavar="PATH",
                    help=".env 风格文件（环境变量优先，文件补充缺失键）")
    ap.add_argument("--self-test", action="store_true", help="运行自测（含变异鉴别力）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    print("── [15] 部署前置预检：GSC 三注入值（API_BASE_URL / GSC_STATE_HMAC_SECRET / GSC_FRONTEND_BASE）──")
    vals = resolve_values(args.env_file)

    # 逐变量汇总（A3：缺任一判红 + 逐项说明；A4：secret 只报长度/存在）
    summary = []
    if "API_BASE_URL" in vals:
        summary.append(f"API_BASE_URL = {vals['API_BASE_URL']}")
    else:
        summary.append("API_BASE_URL = ❌ 缺失")
    if "GSC_STATE_HMAC_SECRET" in vals:
        summary.append(f"GSC_STATE_HMAC_SECRET = ✅ 存在（长度 {len(vals['GSC_STATE_HMAC_SECRET'])}, ⛔ 值不外显）")
    else:
        summary.append("GSC_STATE_HMAC_SECRET = ❌ 缺失")
    if "GSC_FRONTEND_BASE" in vals:
        summary.append(f"GSC_FRONTEND_BASE = {vals['GSC_FRONTEND_BASE']}")
    else:
        summary.append("GSC_FRONTEND_BASE = ❌ 缺失")
    for ln in summary:
        print(f"    {ln}")

    ok, reds = check_values(vals)
    if ok:
        print("  ✅ 三项注入值全部合规：可以上线（部署侧）")
        return 0

    print(f"  ❌ 部署前置预检未通过（{len(reds)} 项红）——上线前必须解决，注册位置 {_DEPLOY_REGISTRATION}：")
    for r in reds:
        for ln in r.splitlines():
            print(f"      {ln}")
        print("      -")
    print("  ⚠️ 提示：缺变量时请勿让 GSC 路由上线（契约 §3.5.6「cookie 通道未就绪 ⇒ 禁止上线」同源口径）")
    return 1


if __name__ == "__main__":
    sys.exit(main())