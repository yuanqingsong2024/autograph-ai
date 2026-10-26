#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
架构文档口径校验：P1 架构文档的 error_code / 状态码 / 关键字段是否与 PM 决策一致

为什么需要这道检查
------------------
P1 的错误契约在**三处**被书写：PM 预研文档、P1 架构文档、@backend 的实现。
2026-10-27 实测发现**架构文档把 error_code 语义写反了**：

    | PLAN_QUOTA_EXCEEDED | 资源总量型超限（网站/发布/席位） |   ← 错
    | PLAN_LIMIT_EXCEEDED | 通用上限拒绝 |                  ← 错

而 PM 决策 B1/B2 定的是：

    PLAN_LIMIT_EXCEEDED  = 资源总量型（网站/席位/关键词）  → 403
    PLAN_QUOTA_EXCEEDED  = 频次型（发布/AI生成/审计）      → 429

这是**会让实现直接走错**的一类错误 —— 而且它不会报错，只会让超限返回错误的状态码。
所以这里做机械校验：**文档与决策冲突 = 阻断**，防止错误的文档成为第二个事实源。

用法
----
    python scripts/check_arch_contract.py
    python scripts/check_arch_contract.py --verbose

退出码
------
    0 = 口径一致
    1 = 有冲突（阻断）
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ARCH_DOC = PROJECT_ROOT / "docs/design/architecture-pricing-p1.md"
PM_DOC = PROJECT_ROOT / "workspace/pricing/requirement-agent-p1-quota.md"

# PM 决策 B1/B2 的权威口径（Daniel 定价口径 + PM 决策，不可由文档改写）
#
# dims 列出该 error_code **应当覆盖**的全部维度（不限阶段）：
#   - 资源总量型：网站 / 席位 / 关键词（存量累积，不重置）
#   - 频次型：发布 / AI 生成 / 网站审计（自然月窗口，每月 1 日重置）
# 关键词虽在 P1b 才实现，但它在语义上就是资源总量型，必须归 PLAN_LIMIT_EXCEEDED。
TRUTH = {
    "PLAN_LIMIT_EXCEEDED": {
        "http": 403,
        "dims": ("网站", "席位", "关键词"),
        "desc": "资源总量型超限",
    },
    "PLAN_QUOTA_EXCEEDED": {
        "http": 429,
        "dims": ("发布", "AI 生成", "审计"),
        "desc": "频次配额超限",
    },
    "PLAN_FREEZED": {
        "http": 403,
        # PLAN_FREEZED 是**跨维度**的状态码（降级后存量超限，作用于网站/席位/关键词任意一个），
        # 文档描述它时通常不列具体维度，所以 dims 留空 = 不做维度归属判定。
        "dims": (),
        "desc": "降级冻结状态",
    },
}


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def _code_rows(src: str, code: str) -> list[str]:
    """取出提到该 error_code 的表格行 / 说明行。"""
    out = []
    for line in src.splitlines():
        if code in line:
            out.append(line.strip())
    return out


def check_code_semantics(src: str, code: str, spec: dict) -> tuple[bool, str]:
    """校验一个 error_code 的语义与 HTTP 状态码是否与权威口径一致。

    注意：本函数只判**明确写错**的情况。维度列写全或写少不算错
    （不同维度可能分散在多行说明里），但 HTTP 状态码写错、
    或把别的维度明确归到本码上，算错。
    """
    rows = _code_rows(src, code)
    if not rows:
        return False, f"文档中完全找不到 `{code}` —— 必须显式写出其语义与状态码"

    problems = []
    # 一行里可能同时出现多个 error_code，状态码归属必须**按码分割区间**取：
    #   表格：| `PLAN_LIMIT_EXCEEDED` | 403 | 资源维度超限 |   ← 数字在码后
    #   行内：403 `PLAN_LIMIT_EXCEEDED`（资源总量）/ 429 `PLAN_QUOTA_EXCEEDED`（频次）
    #         ← 数字在码前，且相邻码的数字会互相串
    # 所以对每个码，只看它与**前后相邻码**之间那一段里的状态码数字。
    all_codes = list(TRUTH.keys())
    for row in rows:
        positions = []
        for c in all_codes:
            for m in re.finditer(re.escape(c), row):
                positions.append((m.start(), m.end(), c))
        positions.sort()

        for idx, (s, e, c) in enumerate(positions):
            # 只处理本码；区间边界仍需用**所有**码的位置来切分
            if c != code:
                continue
            lo = positions[idx - 1][1] if idx > 0 else 0
            hi = positions[idx + 1][0] if idx + 1 < len(positions) else len(row)
            segment = row[lo:hi]

            # ① HTTP 状态码（只取本码区间内）
            nums = re.findall(r"\b(403|429|400|500)\b", segment)
            if nums:
                row_http = int(nums[0])
                if row_http != spec["http"]:
                    problems.append(
                        f"HTTP 状态码写成 {row_http}，应为 {spec['http']}：{row[:100]}"
                    )

            # ② 维度归属（也只取本码区间内的维度 —— 同行相邻码的维度不算本码的）
            seg_dims = [d for d in ("网站", "席位", "发布", "关键词", "AI 生成", "审计")
                        if d in segment]
            wrong = [d for d in seg_dims if d not in spec["dims"]]
            if wrong:
                problems.append(
                    f"维度归属错误：把 {wrong} 归到 `{code}`"
                    f"（本码语义 = {spec['desc']}，应归 {('/'.join(spec['dims'])) or '无'}）：{row[:90]}"
                )

    if problems:
        # 去重（同一行可能因多个码出现而重复命中）
        seen = set()
        uniq = []
        for p in problems:
            if p not in seen:
                seen.add(p)
                uniq.append(p)
        return False, "\n      ".join(uniq[:6])
    return True, f"{spec['http']} + {spec['desc']} ✅"


def check_free_of_legacy_fallback(src: str) -> tuple[bool, str]:
    """禁止出现旧口径：free 套餐名写作「免费」而非「¥0」的价格字面量。"""
    bad = []
    for i, line in enumerate(src.splitlines(), 1):
        if re.search(r"price_display[\"' ]*[:=][\"' ]*免费", line):
            bad.append(f":{i} {line.strip()[:90]}")
    if bad:
        return False, "\n      ".join(bad[:5])
    return True, "无「免费」旧口径字面量 ✅"


def check_freeze_code_present(src: str) -> tuple[bool, str]:
    """PLAN_FREEZED 必须存在（PM 决策 B4 + 冻结态文案）。"""
    if "PLAN_FREEZED" in src:
        return True, "PLAN_FREEZED ✅"
    return False, "缺少 `PLAN_FREEZED`（PM 决策 B4 降级冻结态需配套错误码）"


def check_template_present(src: str) -> tuple[bool, str]:
    """三档中文文案模板必须存在（PM 定稿）。"""
    missing = []
    if "最多支持" not in src:
        missing.append("资源总量型模板（…最多支持{N}个{资源}…）")
    if "额度已用完" not in src:
        missing.append("频次型模板（…额度已用完…）")
    if "冻结" not in src or "可查看/编辑" not in src:
        missing.append("冻结态模板（…可查看/编辑，但无法新增…）")
    if missing:
        return False, "缺少：" + "；".join(missing)
    return True, "三档文案模板 ✅"


def check_upgrade_fields(src: str) -> tuple[bool, str]:
    """PM 决策 B3：upgrade_url + contact_sales 必须有说明。"""
    missing = []
    if "upgrade_url" not in src:
        missing.append("upgrade_url")
    if "contact_sales" not in src and "contact_email" not in src:
        missing.append("contact_sales / contact_email")
    if missing:
        return False, "缺少 PM 决策 B3 要求的字段：" + "、".join(missing)
    return True, "upgrade_url + contact_sales ✅"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    print("═══ P1 架构文档口径校验 ═══\n")

    if not ARCH_DOC.exists():
        print(f"❌ 架构文档不存在：{ARCH_DOC.relative_to(PROJECT_ROOT)}")
        return 1

    src = _read(ARCH_DOC)
    print(f"  架构文档: {ARCH_DOC.relative_to(PROJECT_ROOT)}（{len(src.splitlines())} 行）")

    if PM_DOC.exists():
        pm = _read(PM_DOC)
        print(f"  PM 预研  : {PM_DOC.relative_to(PROJECT_ROOT)}（{len(pm.splitlines())} 行）")
    else:
        pm = ""
        print("  PM 预研  : 未找到（跳过交叉核对）")

    checks = []
    for code, spec in TRUTH.items():
        checks.append((f"{code} 语义与状态码", check_code_semantics(src, code, spec)))
    # PLAN_FREEZED 的存在性已由上面的语义检查覆盖（找不到即报"完全找不到"），
    # 不再重复单列一项。
    checks.append(("三档中文文案模板", check_template_present(src)))
    checks.append(("upgrade_url / contact_sales", check_upgrade_fields(src)))
    checks.append(("无「免费」旧口径", check_free_of_legacy_fallback(src)))

    # 交叉核对：架构文档与 PM 预研对同一 error_code 的归类是否一致
    #
    # ⚠️ 基准是 TRUTH（PM 决策），**不是 PM 预研文档** ——
    # 预研文档本身也可能写错（2026-10-27 实测：其 :154 把「发布」误列进
    # PLAN_LIMIT_EXCEEDED，与自己的 :30 冲突）。
    # 所以「两份文档不一致」只作为提示，真正阻断的是与 TRUTH 的冲突。
    # 只比对 **P1a 范围内的维度**（网站/席位/发布）。AI 生成/审计属 P1b。
    P1A_DIMS = ("网站", "席位", "发布")
    cross_problems = []
    if pm:
        for code, spec in TRUTH.items():
            a_rows = _code_rows(src, code)
            p_rows = _code_rows(pm, code)
            if not a_rows or not p_rows:
                continue
            a_dims = {d for d in P1A_DIMS for r in a_rows if d in r}
            p_dims = {d for d in P1A_DIMS for r in p_rows if d in r}
            if a_dims and p_dims and a_dims != p_dims:
                cross_problems.append(
                    f"{code}: 架构文档归 {sorted(a_dims)}，PM 预研归 {sorted(p_dims)}"
                    f"（提示：PM 预研自身可能有笔误，请以 PM 决策为准）"
                )
    if cross_problems:
        print("\n  ⚠️ 提示（不阻断）：PM 预研与架构文档口径不一致")
        for p in cross_problems:
            print(f"        {p[:120]}")
    else:
        print("\n  ✅ 架构文档与 PM 预研交叉一致")

    failures = []
    for name, (ok, detail) in checks:
        print(f"  {'✅' if ok else '❌'}  {name}")
        if detail and (not ok or args.verbose):
            for ln in detail.splitlines():
                print(f"        {ln}")
        if not ok:
            failures.append((name, detail))

    print()
    if failures:
        print(f"❌ {len(failures)}/{len(checks)} 项口径不一致：")
        for name, detail in failures:
            print(f"   ▸ {name}")
            for ln in detail.splitlines():
                print(f"       {ln}")
        print("\n  权威口径 = PM 决策 B1/B2/B3/B4（见 workspace/pricing/PM-决策记录.md）。")
        print("  文档与决策冲突时以决策为准；请修文档，不要改决策。")
        return 1

    print(f"✅ 全部 {len(checks)} 项口径一致 —— 架构文档可作为实现依据")
    return 0


if __name__ == "__main__":
    sys.exit(main())
