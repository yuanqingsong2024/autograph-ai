#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 ⑮ 道门禁的【独立行为级复核探针】（指挥官自建）。

⭐⭐⭐ 为什么要独立于 `p1a_deploy_preflight_check.py` 的 `--self-test`：
- `--self-test` 由 @backend 自己写、自己跑 ⇒ ⛔ 若他删掉某个判据又顺手把
  `self_test` 的期望值改成对应走向，`--self-test` 仍然全绿 ⇒ **假绿**。
- 本探针【不读他的 self_test】，而是**自己构造对抗输入**、直接调用判据入口，
  断言「对抗组必须判红、正例必须判绿、密钥明文不得外泄」。
- ⇒ **删判据 ⇒ 对抗组转绿 ⇒ 本探针判红 ⇒ 门禁拦住**（双向鉴别力）。

⭐⭐ 与判据脚本的契约（@backend 需保证，g195 补充口径）：
- 判据脚本必须暴露 `check_values(vals: dict) -> (bool, list[str])`
- `vals` 的键是环境变量名；返回 `(是否全通过, 红项文本列表)`
- 红项文本里 ⛔ 不得出现密钥明文

用法：
    python scripts/p1a_deploy_preflight_probe.py [--script <path>]
    --script 用于变异测试（对脚本副本注入缺陷，验证本探针能抓到）

⭐⭐ 退出码：0 = 通过；1 = 失败（打印 ❌ 明细）。
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCRIPT = PROJECT_ROOT / "scripts" / "p1a_deploy_preflight_check.py"

# ⭐⭐ 对抗组：每一组都必须判红。缺任何一条判据 ⇒ 至少一组转绿 ⇒ 探针判红。
ADVERSARIAL_CASES: list[tuple[str, dict[str, str]]] = [
    (
        "缺 GSC_FRONTEND_BASE ⇒ 必须判红（缺则 302 落后端域 ⇒ 前端 404 且不报错）",
        {
            "API_BASE_URL": "https://backend.example.com",
            "GSC_STATE_HMAC_SECRET": "k" * 40,
        },
    ),
    (
        "GSC_FRONTEND_BASE 与 API_BASE_URL 同 host ⇒ 必须判红（等价 404）",
        {
            "API_BASE_URL": "https://same.example.com/backend",
            "GSC_STATE_HMAC_SECRET": "k" * 40,
            "GSC_FRONTEND_BASE": "https://same.example.com",
        },
    ),
    (
        "GSC_STATE_HMAC_SECRET 长度 8 ⇒ 必须判红（A 层 HMAC 密钥强度不足）",
        {
            "API_BASE_URL": "https://backend.example.com",
            "GSC_STATE_HMAC_SECRET": "12345678",
            "GSC_FRONTEND_BASE": "https://app.example.com",
        },
    ),
    (
        "API_BASE_URL scheme=ftp ⇒ 必须判红（对齐 gsc_auth.py:135 fail-closed）",
        {
            "API_BASE_URL": "ftp://backend.example.com",
            "GSC_STATE_HMAC_SECRET": "k" * 40,
            "GSC_FRONTEND_BASE": "https://app.example.com",
        },
    ),
    (
        "API_BASE_URL=not-a-url（scheme 为空）⇒ 必须判红",
        {
            "API_BASE_URL": "not-a-url",
            "GSC_STATE_HMAC_SECRET": "k" * 40,
            "GSC_FRONTEND_BASE": "https://app.example.com",
        },
    ),
]

# ⭐⭐ 正例组：必须判绿（防止「永远判红」的探针自身无鉴别力）
POSITIVE_CASE = (
    "三值齐全且异 host ⇒ 必须判绿",
    {
        "API_BASE_URL": "https://backend.example.com",
        "GSC_STATE_HMAC_SECRET": "k" * 40,
        "GSC_FRONTEND_BASE": "https://app.example.com",
    },
)

# ⭐⭐ 密钥明文哨兵：判红文本里出现它 ⇒ A4 违规
SECRET_SENTINEL = "S3CR3T_SENTINEL_VALUE_MUST_NOT_LEAK_9f3a"


def _load_module(script: Path):
    spec = importlib.util.spec_from_file_location("p1a_deploy_preflight_check_under_test", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载判据脚本：{script}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description="第 ⑮ 道独立复核探针")
    ap.add_argument("--script", default=str(DEFAULT_SCRIPT), help="判据脚本路径（变异测试可指向副本）")
    args = ap.parse_args()

    script = Path(args.script).resolve()
    print(f"═══ 第 ⑮ 道独立复核探针（判据脚本：{script.name}）═══\n")

    if not script.exists():
        print(f"❌ 判据脚本不存在：{script}")
        return 1

    try:
        mod = _load_module(script)
    except BaseException as e:  # noqa: BLE001 —— 加载失败必须阻断
        print(f"❌ 判据脚本加载失败：{type(e).__name__}: {e}")
        return 1

    # ① 契约检查：必须暴露 check_values(vals) -> (ok, reds)
    check_values: Any = getattr(mod, "check_values", None)
    if not callable(check_values):
        print("❌ 判据脚本未暴露可调用的 check_values(vals) -> (ok, reds)（契约破坏）")
        return 1

    # ② 判据数量：至少 3 个 judge_*（缺判据 ⇒ 门禁必须抓到）
    judges = [n for n in dir(mod) if n.startswith("judge_") and callable(getattr(mod, n))]
    print(f"  [结构] judge_* 判据函数数量 = {len(judges)}：{sorted(judges)}")
    if len(judges) < 3:
        print("❌ 判据函数少于 3 个（三个注入值各需一条判据）")
        return 1

    all_ok = True

    # ③ 对抗组：每组必须判红
    for name, vals in ADVERSARIAL_CASES:
        try:
            ok, reds = check_values(vals)
        except BaseException as e:  # noqa: BLE001
            print(f"  [对抗] {name}: ❌ 判据抛异常 {type(e).__name__}: {e}")
            all_ok = False
            continue
        hit = not ok  # 必须判红 ⇒ ok 必须是 False
        print(f"  [对抗] {name}: 判定={'红' if not ok else '绿'} 期望=红 → {'✅ 命中' if hit else '❌ 偏离（该判据缺失或失效）'}")
        if not hit:
            all_ok = False
        if reds:
            print(f"         首条红因：{str(reds[0]).splitlines()[0]}")

    # ④ 正例组：必须判绿（防探针自身「永远判红」）
    name, vals = POSITIVE_CASE
    try:
        ok, reds = check_values(vals)
    except BaseException as e:  # noqa: BLE001
        print(f"  [正例] {name}: ❌ 判据抛异常 {type(e).__name__}: {e}")
        return 1
    hit = bool(ok)
    print(f"  [正例] {name}: 判定={'绿' if ok else '红'} 期望=绿 → {'✅ 命中' if hit else '❌ 偏离（判据过严，把合法配置也判红）'}")
    if not hit:
        all_ok = False
        if reds:
            print(f"         首条红因：{str(reds[0]).splitlines()[0]}")

    # ⑤ 密钥明文不外泄（把哨兵塞进 secret，对抗组判红文本里不得出现）
    # ⭐⭐ 两条路径都要测：
    #   ① 长度不足分支（短哨兵）—— 判红文本里不得出现短哨兵
    #   ② 长度充足分支（长哨兵）—— ⭐⭐ 若判据实现里把 secret 拼进任何一条红因文本
    #      （哪怕是「同 host」这种与 secret 无关的红项），都会泄漏 ⇒ 必须抓到
    short_sentinel = "SHORT9f3a"
    long_sentinel = SECRET_SENTINEL  # 长度 ≥ 32 ⇒ 走「secret 合法」路径
    for label, sentinel in (("短哨兵(长度不足分支)", short_sentinel),
                            ("长哨兵(长度充足·与 secret 无关的红项路径)", long_sentinel)):
        leak_vals = {
            "API_BASE_URL": "https://backend.example.com",
            "GSC_STATE_HMAC_SECRET": sentinel,
            # ⭐⭐ 故意让 frontend 与后端同 host ⇒ 触发「与 secret 无关」的红项
            # ⭐⭐ 若实现把 secret 值塞进全局摘要/红项列表 ⇒ 此路径会泄漏
            "GSC_FRONTEND_BASE": "https://backend.example.com",
        }
        try:
            _ok, leak_reds = check_values(leak_vals)
        except BaseException as e:  # noqa: BLE001
            print(f"  [密钥] ❌ 判据抛异常 {type(e).__name__}: {e}")
            return 1
        blob = "\n".join(str(r) for r in (leak_reds or []))  # type: ignore[union-attr]
        leaked = sentinel in blob
        print(f"  [密钥] {label} 出现在红因文本中 → {'❌ 明文泄漏' if leaked else '✅ 未泄漏'}")
        if leaked:
            all_ok = False

    print()
    if all_ok:
        print("✅ 独立复核通过：5 组对抗输入全部判红 + 正例判绿 + 密钥零明文泄漏（判据有鉴别力）")
        return 0
    print("❌ 独立复核失败（见上方 ❌ 项）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
