#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定价口径一致性校验 —— 独立入口（不依赖 pytest 的断言收集）

用途：
  - CI 集成：在流水线里一条命令校验"四处口径逐项一致"
  - 本地快速自检：改动定价后立刻知道是否引入口径漂移

用法：
  cd <repo root> && python3 scripts/pricing_consistency_check.py

输出：
  - stdout: 逐项校验结果（通过 / 失败 + 定位到文件与字段）
  - 退出码: 0 = 全部一致；非 0 = 存在不一致（可直接用于 CI 判定）

依赖：
  - fastapi / httpx（用于 TestClient 实跑 /api/v1/billing/plans）
  - 无需启动后端服务
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

for _p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# 复用 pytest 测试模块中的校验逻辑与期望表
from tests import test_pricing_consistency as T  # type: ignore  # noqa: E402


class CheckResult:
    """单条校验结果。"""

    def __init__(self, name: str, ok: bool, detail: str = "", skipped: bool = False) -> None:
        self.name = name
        self.ok = ok
        self.detail = detail
        self.skipped = skipped


def _safe(name: str, fn) -> CheckResult:
    """执行一条校验，捕获 pytest.fail / AssertionError。

    pytest.skip 视为「跳过」而非「失败」——跳过原因会在输出中注明，
    但不会让退出码非 0（跳过本身不代表口径不一致）。
    """
    try:
        fn()
        return CheckResult(name, True)
    except pytest.skip.Exception as exc:  # type: ignore[attr-defined]
        return CheckResult(name, True, f"SKIPPED: {exc}", skipped=True)
    except BaseException as exc:  # noqa: BLE001 — 需捕获 pytest.fail
        msg = str(exc)
        # pytest 的 fail 输出里第一行是 "Failed: ..."，保留可读摘要
        lines = [ln for ln in msg.splitlines() if ln.strip()]
        summary = lines[0] if lines else exc.__class__.__name__
        if summary.startswith("Failed: "):
            summary = summary[len("Failed: "):]
        return CheckResult(name, False, summary)


def run_all() -> List[CheckResult]:
    """执行全部校验项。"""
    results: List[CheckResult] = []

    # ---- 读取数据源 ----
    try:
        api_result = T.load_api_plans_via_testclient()
    except BaseException as exc:  # noqa: BLE001
        results.append(CheckResult(
            "接口可达性 /api/v1/billing/plans", False,
            f"端点调用异常: {exc.__class__.__name__}: {exc}",
        ))
        return results

    try:
        json_plans = T.load_pricing_json_plans()
    except BaseException as exc:  # noqa: BLE001
        results.append(CheckResult(
            "pricing.json 可解析", False,
            f"{exc.__class__.__name__}: {exc}",
        ))
        return results

    try:
        md_text = T._read_text(T.PRICING_MD)
        md_rows = T.parse_md_pricing_table(md_text)
    except BaseException as exc:  # noqa: BLE001
        results.append(CheckResult(
            "PRICING.md 可解析", False,
            f"{exc.__class__.__name__}: {exc}",
        ))
        return results

    api_by_id = T._api_plans_by_id(api_result)
    json_by_id = {p.get("id"): p for p in json_plans}

    # ---- 硬性交付物 ----
    results.append(_safe(
        "硬性交付物：pricing.json 存在且非空",
        lambda: T.test_pricing_json_exists(json_plans),
    ))
    results.append(_safe(
        "硬性交付物：PRICING.md 存在且含概览表",
        lambda: T.test_pricing_md_exists(md_rows),
    ))
    results.append(_safe(
        "接口可达：GET /api/v1/billing/plans 返回 200 且含 plans",
        lambda: T.test_api_plans_endpoint_reachable(api_result),
    ))

    # ---- 与唯一口径一致 ----
    results.append(_safe(
        "pricing.json 与唯一口径一致",
        lambda: T.test_pricing_json_matches_canonical(json_plans),
    ))
    results.append(_safe(
        "PRICING.md 与唯一口径一致",
        lambda: T.test_pricing_md_matches_canonical(dict(md_rows)),
    ))
    results.append(_safe(
        "/api/v1/billing/plans 与唯一口径一致",
        lambda: T.test_api_plans_matches_canonical(api_result),
    ))

    # ---- 新增校验 1：excluded_features ----
    results.append(_safe(
        "excluded_features：每个 plan 均已透出",
        lambda: T.test_api_plans_expose_excluded_features(api_result),
    ))
    results.append(_safe(
        "excluded_features：free 恰好 4 项且 key 正确",
        lambda: T.test_api_plans_free_excluded_features_exact(api_result),
    ))
    results.append(_safe(
        "excluded_features：pro/agency/enterprise 为空数组",
        lambda: T.test_api_plans_other_plans_excluded_features_empty(api_result),
    ))
    results.append(_safe(
        "免费版不含项：4 项禁止能力未出现在 included 权益里",
        lambda: T.test_free_excluded_items_not_in_free_features(json_plans, api_result),
    ))

    # ---- 新增校验 2：旧标识残留 ----
    results.append(_safe(
        "旧 plan id：全库无 personal/team 作 plan id 使用",
        T.test_no_legacy_plan_id_usage,
    ))
    results.append(_safe(
        "旧套餐名：全库无「个人版」「团队版」",
        T.test_no_legacy_plan_names,
    ))
    results.append(_safe(
        "旧价格：定价语境下无 19/499/999 残留",
        T.test_no_legacy_price_values,
    ))

    # ---- 新增校验 3：enterprise price 表达 ----
    results.append(_safe(
        "enterprise.price：null 或 0 + price_display 含「定制」",
        lambda: T.test_enterprise_price_expression(api_result, json_plans),
    ))
    results.append(_safe(
        "price_display：与口径一致",
        lambda: T.test_price_display_matches_expected(api_result, json_plans),
    ))

    # ---- 新增校验 4：limits 键集合严格性 ----
    results.append(_safe(
        "limits 键集合：/plans 恰好 5 个 max_* 键",
        lambda: T.test_api_plans_limits_keyset_exact(api_result),
    ))

    # ---- 新增校验 5：文档两处 ----
    for doc_path, label in ((T.USER_MANUAL, "使用说明.md"), (T.DEV_PLAN, "DEVELOPMENT_PLAN.md")):
        results.append(_safe(
            f"文档表格：{label} 套餐表与 pricing.json 一致",
            lambda dp=doc_path: T.test_doc_tables_match_pricing_json(dp, json_plans),
        ))

    # ---- A 层：三处交叉一致 ----
    results.append(_safe(
        "三处交叉一致：pricing.json ↔ PRICING.md ↔ /plans 的 5 项 limits",
        lambda: T.test_three_sources_cross_consistent_limits(json_plans, dict(md_rows), api_result),
    ))
    results.append(_safe(
        "PRICING.md 的 max_* 字段对照表与 pricing.json 一致",
        lambda: T.test_pricing_md_field_table_matches_pricing_json(json_plans),
    ))

    # ---- 前端 ----
    results.append(_safe(
        "前端 Pricing.vue：无硬编码价格字面量",
        T.test_frontend_vue_has_no_hardcoded_price,
    ))
    results.append(_safe(
        "前端 Pricing.vue：静态 plans 与口径一致（或已纯 API 派生）",
        T.test_frontend_vue_plans_match_canonical,
    ))

    # ---- 措辞与支付方式 ----
    results.append(_safe(
        "措辞：正式套餐权益无「规划中/实验」",
        lambda: T.test_no_planning_or_experiment_wording_in_features(json_plans, api_result),
    ))
    results.append(_safe(
        "支付方式：仅保留信用卡",
        T.test_only_credit_card_payment_method,
    ))

    # ---- 口径自检 ----
    results.append(_safe(
        "口径表自身完整性自检",
        T.test_canonical_spec_selfcheck,
    ))

    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="定价口径一致性校验（独立入口）",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="以 JSON 输出结果（供 CI 解析）",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="只输出失败项与汇总",
    )
    args = parser.parse_args()

    results = run_all()

    failed = [r for r in results if not r.ok]
    passed = [r for r in results if r.ok and not r.skipped]
    skipped = [r for r in results if r.skipped]

    if args.json:
        payload = {
            "total": len(results),
            "passed": len(passed),
            "failed": len(failed),
            "skipped": len(skipped),
            "results": [
                {"name": r.name, "ok": r.ok, "skipped": r.skipped, "detail": r.detail}
                for r in results
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    print("=" * 72)
    print("定价口径一致性校验（独立入口）")
    print("=" * 72)
    print()

    for r in results:
        if r.skipped:
            print(f"  [SKIP] {r.name}")
            for line in r.detail.splitlines():
                print(f"         {line}")
        elif r.ok:
            if not args.quiet:
                print(f"  [PASS] {r.name}")
        else:
            print(f"  [FAIL] {r.name}")
            for line in r.detail.splitlines():
                print(f"         {line}")
    print()
    print(
        f"汇总: 共 {len(results)} 项 —— 通过 {len(passed)}，"
        f"失败 {len(failed)}，跳过 {len(skipped)}"
    )
    print(f"退出码: {1 if failed else 0}（{'存在口径不一致' if failed else '全部一致'}）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
