#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b 第 10 道门禁：契约异常类「可接住 + 状态码对」（PM 决策 33 双判据，§46 真根因护栏）

背景（指挥官 2026-10-28 实跑 §46）：main.py 无任何 AppException handler →
契约异常类（PlanLimitExceededError / PlanFrozenError / PlanNoOrgError /
PlanIdentityMissingError）在生产 app 落 Exception 兜底 → 500 INTERNAL_ERROR
（data 七字段全丢）。第 9 道门禁 4 项检测全不涉及「能否被 handler 接住」→ 逃逸。

本门禁（静态，不依赖运行时/数据库）：
  [1] 可接住：8 档契约错误码对应异常类，其**自身或父类**（排除 Exception/BaseException
      兜底——它们恒在注册表，不过滤会恒真=假护栏）必须出现在 backend/main.py 的
      handler 注册集合（@app.exception_handler(X) / app.add_exception_handler(X, _)）
  [2] 状态码对：PlanLimitExceededError/PlanFrozenError/PlanNoOrgError → 403、
      PlanIdentityMissingError → 401、PlanQuotaExceededError/QuotaExceededError → 429
      （对照 resource_quota.py / core/exceptions.py 的 status_code 类属性）

⚠️ 当前必然红（@backend 未落地 AppException handler）——转红 = 门禁第一次抓到真缺陷。
退出码：0 = 符合；1 = 阻断。

用法：
    python scripts/p1b_contract_handler_check.py
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "backend"

MAIN = PY / "main.py"
EXCEPTIONS = PY / "core" / "exceptions.py"
QUOTA = PY / "services" / "resource_quota.py"
CONTRACT_HANDLERS = PY / "core" / "contract_handlers.py"

#: 兜底异常（恒在注册表；可接住判据必须排除，否则恒真 = 假护栏）
_FALLBACK = {"Exception", "BaseException"}


def _collect_handler_registered_classes(main_src: str) -> dict:
    """从 main.py + 可复用注册函数（AC-46 register_contract_handlers）提取 handler 注册。

    ⚠️ P1b AC-46 落地后，契约 handler 被抽到 resource_quota.py 的
    `register_contract_handlers(app)`（main.py 调用同一函数）——检测器必须跟随：
    除 main.py 直接 `@app.exception_handler(X)` 外，还要扫该可复用函数体内注册。
    返回 dict[class_name → 注册次数]（次 > 1 = 重复注册，如 QuotaExceededError 双导入两份）。
    """
    from collections import Counter

    counts = Counter()

    def _extract_from_call(node) -> None:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            if attr == "exception_handler" or attr == "add_exception_handler":
                args = node.args
                if args:
                    arg = args[0]
                    if isinstance(arg, ast.Name):
                        counts[arg.id] += 1
                    elif isinstance(arg, ast.Attribute):
                        counts[arg.attr] += 1

    for path in (MAIN, QUOTA, CONTRACT_HANDLERS):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            _extract_from_call(node)
    return counts


def _collect_contract_exceptions() -> dict:
    """收集契约异常类：类名 → (定义文件, 定义的基类名列表)。

    覆盖 core/exceptions.py（QuotaExceededError）与 resource_quota.py（Plan* 族）。
    """
    classes = {}

    for path in (EXCEPTIONS, QUOTA):
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            bases = []
            for b in node.bases:
                if isinstance(b, ast.Name):
                    bases.append(b.id)
                elif isinstance(b, ast.Attribute):
                    bases.append(b.attr)
            classes[node.name] = {"file": path.name, "bases": bases}
    return classes


def _mro_chain(name: str, classes: dict, _seen=None) -> set:
    """展开类名到其自身 + 祖先链（按定义文件内的 base 递归；注：跨文件继承近似）。"""
    if _seen is None:
        _seen = set()
    chain = {name}
    if name in _seen:
        return chain
    _seen.add(name)
    for base in classes.get(name, {}).get("bases", []):
        chain |= _mro_chain(base, classes, _seen)
    return chain


_EXPECTED_STATUS = {
    "PlanLimitExceededError": 403,
    "PlanFrozenError": 403,
    "PlanNoOrgError": 403,
    "PlanIdentityMissingError": 401,
    "PlanQuotaExceededError": 429,
    "QuotaExceededError": 429,
}


def main() -> int:
    print("═══ 第 10 道门禁：契约异常可接住 + 状态码对（PM 决策 33）═══\n")
    failures = []

    main_src = MAIN.read_text(encoding="utf-8")
    registered_counts = _collect_handler_registered_classes(main_src)
    registered = set(registered_counts)
    print(f"main.py + register_contract_handlers handler 注册（类名→次数）: {dict(registered_counts)}")

    # ── [0] 重复注册检测（如 QuotaExceededError 双导入被注册两遍）──
    print("\n── [0] 重复注册检测（同一类注册 >1 次 = 双导入/重复）──")
    for cls_name, cnt in sorted(registered_counts.items()):
        if cls_name in _FALLBACK:
            continue
        if cnt > 1:
            failures.append(f"{cls_name} 被注册 {cnt} 次（双导入路径重复注册）")
            print(f"  ❌ {cls_name}: 注册 {cnt} 次（应 1 次；双导入路径的独立模块对象各注册一份）")
        else:
            print(f"  ✅ {cls_name}: 注册 {cnt} 次")

    classes = _collect_contract_exceptions()

    # ── [1] 可接住 ──
    print("\n── [1] 可接住（自身或父类在注册集合，排除 Exception/BaseException 兜底）──")
    for cls_name, expect_status in _EXPECTED_STATUS.items():
        if cls_name not in classes:
            failures.append(f"{cls_name} 未在资源/异常模块中找到类定义")
            print(f"  ❌ {cls_name}: 未找到定义")
            continue
        chain = _mro_chain(cls_name, classes) - _FALLBACK
        hit = chain & registered
        if hit:
            print(f"  ✅ {cls_name}: 可接住（{sorted(hit)} 被注册）")
        else:
            failures.append(f"{cls_name} 不可接住（自身/业务父类均未注册；§46→500）")
            print(f"  ❌ {cls_name}: 不可接住（MRO 排除兜底后 {sorted(chain)} 均未注册）")

    # ── [2] 状态码对 ──
    print("\n── [2] 状态码对（对照 §7 归属表）──")
    for cls_name, expect_status in _EXPECTED_STATUS.items():
        if cls_name not in classes:
            continue
        # 从类体 super().__init__(...) 调用提取状态码（AppException 第 3 位置参数）
        src_text = ""
        for path in (EXCEPTIONS, QUOTA):
            t = path.read_text(encoding="utf-8")
            if cls_name in t:
                src_text = t
                break
        # 跨文件收集所有 ClassDef（name → node）
        classdefs = {}
        for path in (EXCEPTIONS, QUOTA):
            t = path.read_text(encoding="utf-8")
            tr = ast.parse(t)
            for n in ast.walk(tr):
                if isinstance(n, ast.ClassDef):
                    classdefs.setdefault(n.name, n)

        def _extract_status(cls_name: str, _seen=None) -> int:
            """在类体 super().__init__ 位置第 3 参找状态码；查不到沿基类递归（跨文件）。"""
            if _seen is None:
                _seen = set()
            if cls_name in _seen:
                return None
            _seen.add(cls_name)
            node = classdefs.get(cls_name)
            if node is None:
                return None
            for sub in ast.walk(node):
                if (
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "__init__"
                ):
                    args = sub.args
                    if len(args) >= 3 and isinstance(args[2], ast.Constant) and isinstance(args[2].value, int):
                        return args[2].value
            # 未直接取到 → 沿基类链
            for base in classes.get(cls_name, {}).get("bases", []):
                v = _extract_status(base, _seen)
                if v is not None:
                    return v
            return None

        actual = _extract_status(cls_name)
        if actual == expect_status:
            print(f"  ✅ {cls_name}: status_code = {actual}（期望 {expect_status}）")
        else:
            failures.append(f"{cls_name}: status_code={actual} ≠ 期望 {expect_status}")
            print(f"  ❌ {cls_name}: status_code={actual} ≠ 期望 {expect_status}")

    # ── [3] 响应体形态（§59.6 新增判据：顶层 error_code + status:"error" + 顶层
    #      data 七字段；禁 error.details 嵌套形态）──
    print("\n── [3] 响应体形态（§59.6：顶层 error_code/status/data 七字段，禁 error.details 嵌套）──")
    handlers_src = ""
    for path in (MAIN, QUOTA, CONTRACT_HANDLERS):
        try:
            t = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        if "content={" in t or "content=problem.to_dict()" in t or '"data"' in t:
            handlers_src += t
    if not handlers_src:
        failures.append("未找到响应体构造源码（content=...）")
        print("  ❌ 未找到响应体构造源码")
    else:
        # 顶层 data + error_code + status:"error" 形态
        has_top_data = "data" in handlers_src
        has_error_code = "error_code" in handlers_src
        has_status_error = '"error"' in handlers_src or "'error'" in handlers_src
        # 禁 error.details 嵌套（AppException.to_dict 的 {"error":{"code","details"...}} 形态）
        nested = re.search(r'"error"\s*:\s*\{[^}]*"details"', handlers_src)
        if has_top_data and has_error_code and has_status_error and not nested:
            print("  ✅ 响应体为契约形态（顶层 error_code/status/data）")
        else:
            failures.append(
                f"响应体形态不符：top_data={has_top_data} error_code={has_error_code} "
                f"status_error={has_status_error} nested={bool(nested)}"
            )
            print(
                f"  ❌ 响应体形态不符（§59.6）：顶层 data={has_top_data} / error_code={has_error_code} "
                f"/ status:error={has_status_error} / error.details 嵌套={bool(nested)}"
            )

    # ── 结论 ──
    print("\n" + "═" * 60)
    if failures:
        print(f"❌ 发现 {len(failures)} 项契约 handler 问题：")
        for f in failures:
            print(f"   ▸ {f}")
        print("─ 预期：当前应红（@backend 未落地 AppException handler）→ 落地后转绿。")
        return 1
    print("✅ 契约异常类全部可接住且状态码对（PM 决策 33）")
    return 0


if __name__ == "__main__":
    sys.exit(main())