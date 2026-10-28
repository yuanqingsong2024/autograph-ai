#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b 第 10 道门禁：契约异常可接住 + 状态码对 + 运行时行为（PM 决策 33）

⭐ 判据终版 = §126 / §129（§59 已作废，勿照 §59 施工）
[1] 不作为阻断判据 —— 注册表内容不再是判据（§126 终版订正：
    注册与不注册都是【合法】实现，A 版注册基类 handler / B 版靠 Exception
    兜底 + from_error 均产出 RFC7807；[1] 仅信息性打印）
[3] 静态形态段保持信息性（§83/§86.2 五次实锤：静态文本扫描原理上抓不住
    运行时形态，has_* 恒真 = 假护栏）
唯一硬判据 = [4] 运行时行为（TestClient(backend.main:app) 抛 5 档契约异常
    → 断言响应体形态：状态码 / error_code / 两形态并存 403 RFC7807 vs 429 扁平 /
    顶层 data 7 键基线（403/429 共有；403 档加 contact_sales） / 两层语义）

各段职责（当前脚本）：
  [1] 可接住 —— 信息性（§126 终版：注册表内容不再阻断）
  [2] 状态码对 —— 扫 super().__init__ 第 3 位置实参 + 跨文件沿基类递归
      （兜住 PlanQuotaExceededError：全关键字 super().__init__，429 在基类）
  [0] 重复注册/定义点检测 —— 保留（判【重复/冲突】而非【某类必须在场】；
      符合「静态判据只能禁重复」原则）
  [3] 响应体形态 —— 静态信息性（不阻断）
  [4] 运行时行为 —— 唯一硬判据（§126/§129，扁平/嵌套变异必红；变异自测见
      scripts/p1b_contract_handler_mutation_check.py）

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

# ⭐ 运行时判据需要 import backend.main → 确保两条路径在 sys.path：
# ① ROOT（仓库根）→ 使 `import backend.main` 可解析（backend 命名空间包）
# ② ROOT/backend → 使 main.py 内部的 `from core.xxx import`（双导入路径，§74）可解析
# ⚠️ §86.4/指挥官硬约束：只加 ROOT 不够——main.py 用 `from core.logging_config` /
#    `from services.background_scheduler` 等裸路径 → 需 backend 目录也在 sys.path，
#    否则从非仓库根 cwd 启动会 ModuleNotFoundError（而非判红）。
for _p in (str(ROOT), str(PY)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MAIN = PY / "main.py"
EXCEPTIONS = PY / "core" / "exceptions.py"
QUOTA = PY / "services" / "resource_quota.py"
CONTRACT_HANDLERS = PY / "core" / "contract_handlers.py"

#: 兜底异常（恒在注册表；可接住判据必须排除，否则恒真 = 假护栏）
_FALLBACK = {"Exception", "BaseException"}


def _collect_handler_registered_classes(main_src: str = "", paths: tuple | None = None) -> dict:
    """从 main.py + 可复用注册函数（AC-46 register_contract_handlers）提取 handler 注册。

    ⚠️ P1b AC-46 落地后，契约 handler 被抽到 resource_quota.py 的
    `register_contract_handlers(app)`（main.py 调用同一函数）——检测器必须跟随：
    除 main.py 直接 `@app.exception_handler(X)` 外，还要扫该可复用函数体内注册。
    返回 dict[class_name → 注册次数]（次 > 1 = 重复注册，如 QuotaExceededError 双导入两份）。

    ⚠️ §69 重复注册判据：必须按【真实类名】计数，不能按源码标识符——
    双导入路径常用别名（`from core.exceptions import QuotaExceededError as
    CoreQuotaExceededError`），若按标识符计数，`QuotaExceededError` 与
    `CoreQuotaExceededError` 会被记成两个不同键 → 漏判重复。故先建文件内
    import 别名映射（别名 → 真实类名），注册处 arg 为 Name 时解析回真实类名。

    paths 可注入（默认仓库真实文件）——变异自测用临时目录副本验证（§67 纪律：
    失败路径自测绝不动工作区文件）。
    """
    from collections import Counter

    if paths is None:
        paths = (MAIN, QUOTA, CONTRACT_HANDLERS)

    counts = Counter()

    # ⭐ 跨文件别名缺口修复（@orchestrator §批次3 派单 1 + 384de08c 两段式）：
    #   别名 import 可能在文件 A、注册在文件 B → 每文件独立建 map 会漏判。
    #   正解 = 两段式：
    #   ① 先聚合所有被扫文件的 import 别名 → 全局 map（别名 → 真实类名集合）
    #   ② 每个注册点：有本地映射用本地；否则用全仓并集
    #   ⚠️ 同名别名在【多个文件】指向【不同真实类名】→ 视为歧义（双导入
    #      重复注册信号），报 ALIAS_AMBIGUITY 而非静默取一个（384de08c 第 3 点）。
    global_alias: dict[str, set[str]] = {}

    def _build_alias_map(tree) -> dict[str, str]:
        """扫描 ImportFrom/Import，建 {使用名 → 真实类全路径} 映射。

        - `from backend.core.exceptions import QuotaExceededError as QE`
            → {"QE": "backend.core.exceptions.QuotaExceededError"}
        - `from core.exceptions import QuotaExceededError as QE`
            → {"QE": "core.exceptions.QuotaExceededError"}   ← 与上行同类名但不同源
        - `from x import QuotaExceededError`（无别名）→ {"QuotaExceededError": "x.QuotaExceededError"}
        - `import core.exceptions as ce` → 不建类名映射（Attribute 形态由 attr 直取）

        ⚠️ 记录【完整来源路径】而非类名最后一段：双导入隐患（§74）正是
        backend.core.exceptions vs core.exceptions 的【类名相同、模块不同】
        —— 只记类名会去重后误判「无歧义」。
        每文件内同名目标以后写为准（Python import 覆盖语义一致）；
        跨文件同名不同来源由调用方聚合为集合 → 歧义检测。
        """
        alias = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = (node.module or "").strip(".")
                for a in node.names:
                    real = f"{mod}.{a.name}".strip(".")
                    alias[a.asname or a.name] = real
            elif isinstance(node, ast.Import):
                # import core.exceptions as ce → 类名只能经 Attribute 引用，_extract 已处理
                pass
        return alias

    def _extract_from_call(node) -> None:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            if attr == "exception_handler" or attr == "add_exception_handler":
                args = node.args
                if args:
                    arg = args[0]
                    if isinstance(arg, ast.Name):
                        targets = global_alias.get(arg.id)
                        if targets is None:
                            # 无映射保持原名（本文件无本地定义 & 全仓并集也没有）
                            counts[arg.id] += 1
                        elif len(targets) == 1:
                            # 别名（双导入路径）→ 解析回唯一真实类名（全路径取末段）
                            counts[next(iter(targets)).split(".")[-1]] += 1
                        else:
                            # ⭐ 同名别名跨文件指向多个真实类名 = 歧义（双导入信号）
                            counts[f"ALIAS_AMBIGUITY:{arg.id}"] += 1
                    elif isinstance(arg, ast.Attribute):
                        counts[arg.attr] += 1

    # 第一遍：聚合所有文件的 import 别名 → 全局 map（跨文件共享，集合去重）
    for path in paths:
        if not path.exists():
            continue  # ⚠️ @backend 38b6b2e3 revert 删除了 contract_handlers.py（生产走 rfc7807 兜底）
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for use, real in _build_alias_map(tree).items():
            global_alias.setdefault(use, set()).add(real)

    # 第二遍：统一扫描注册（用全局 map 解析别名）
    for path in paths:
        if not path.exists():
            continue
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


def _runtime_contract_behavior(app) -> list:
    """§86.2/§92.5 运行时行为断言（第 10 道门禁唯一有效判据）。

    静态源码扫描（旧判据[3]）被扁平 JSONResponse 逃逸（§86.2 第 5 次实锤）——
    扁平版源码同样含 "data"/"error_code"/"status" 字面量。本段走生产 app 运行时：
    【能抓住扁平版】= 断言响应体 JSON 顶层 error_code + 顶层 data（7 键基线，403 档加 contact_sales）+ 分档形态：
    · 429 = 扁平形态（无 detail/details 容器，quota_exceeded_handler）
    · 403/401 = RFC7807 形态（有 detail/details 容器，from_error）
    · 有套餐档：data.plan 中文名 / data.plan_id 机器码 / details.plan == data.plan_id（§24）
    · noorg/identity：响应体兜底 free（§92.3）、异常层原样空（无套餐语义）

    ⚠️ 构造异常必须传机器码（§90.4：details.plan 存什么透出什么；传中文名=测「调用方传错」）。

    返回失败消息列表（空 = 全通过）。
    """
    from datetime import datetime
    from fastapi import APIRouter
    from fastapi.testclient import TestClient

    failures = []

    def _make_router():
        router = APIRouter()

        async def _limit():
            from backend.services.resource_quota import PlanLimitExceededError
            raise PlanLimitExceededError(quota_type="website", limit=5, current=5, plan="pro", plan_id="pro")

        async def _frozen():
            from backend.services.resource_quota import PlanFrozenError
            raise PlanFrozenError(quota_type="website", limit=5, current=6, plan="free", plan_id="free")

        async def _noorg():
            from backend.services.resource_quota import PlanNoOrgError
            raise PlanNoOrgError(quota_type="publish", action="发布")

        async def _identity():
            from backend.services.resource_quota import PlanIdentityMissingError
            raise PlanIdentityMissingError(message="当前请求缺少用户身份")

        async def _quota():
            from backend.services.resource_quota import PlanQuotaExceededError
            raise PlanQuotaExceededError(quota_type="publish", limit=10, current=10, plan="pro", plan_id="pro")

        router.add_api_route("/__gate10_e2e_limit", _limit, methods=["GET"])
        router.add_api_route("/__gate10_e2e_frozen", _frozen, methods=["GET"])
        router.add_api_route("/__gate10_e2e_noorg", _noorg, methods=["GET"])
        router.add_api_route("/__gate10_e2e_identity", _identity, methods=["GET"])
        router.add_api_route("/__gate10_e2e_quota", _quota, methods=["GET"])
        return router

    # (path, exp_status, exp_code, exp_mc, exp_cn, exp_no_pkg)
    checks = [
        ("/__gate10_e2e_limit", 403, "PLAN_LIMIT_EXCEEDED", "pro", "专业版", False),
        ("/__gate10_e2e_frozen", 403, "PLAN_FREEZED", "free", "免费版", False),
        ("/__gate10_e2e_noorg", 403, "PLAN_NO_ORG", "free", "免费版", True),
        ("/__gate10_e2e_identity", 401, "PLAN_IDENTITY_MISSING", "free", "免费版", True),
        ("/__gate10_e2e_quota", 429, "PLAN_QUOTA_EXCEEDED", "pro", "专业版", False),
    ]

    router = _make_router()
    app.include_router(router)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            for pathname, expect_status, expect_code, exp_mc, exp_cn, exp_no_pkg in checks:
                resp = client.get(pathname)
                try:
                    body = resp.json()
                except Exception:
                    body = {}
                if resp.status_code != expect_status:
                    failures.append(f"{pathname}: status={resp.status_code} ≠ {expect_status}")
                    print(f"  ❌ {pathname}: status={resp.status_code} ≠ {expect_status}")
                    continue
                # 顶层 error_code（不能只有 error.details 嵌套里的 code）
                top_code = body.get("error_code")
                if top_code != expect_code:
                    failures.append(f"{pathname}: 顶层 error_code={top_code!r} ≠ {expect_code}")
                    print(f"  ❌ {pathname}: 顶层 error_code={top_code!r} ≠ {expect_code}（是否嵌在 error 容器里？）")
                    continue
                # 顶层 data 7 键基线（§141.5 口径重订：403/429 共有 7 键，403 档加 contact_sales——扁平版把
                # data 藏进 error.details → 顶层 data 缺失为扁平特征）
                data = body.get("data")
                if not isinstance(data, dict):
                    failures.append(f"{pathname}: 顶层 data 缺失（扁平版特征）")
                    print(f"  ❌ {pathname}: 顶层 data 缺失（扁平版特征）")
                    continue
                # ⭐ 7 键基线（§141.5 口径：403 与 429 共有）+ 403 档独有 contact_sales
                #   7 键基线 = quota_type/limit/current/reset_at/plan/plan_id/upgrade_url
                #   contact_sales = enterprise 专属升级按钮字段（权威口径见速查表 :9/:11 —— 429 档不提供）
                BASE_FIELDS = ("quota_type", "limit", "current", "reset_at",
                               "plan", "plan_id", "upgrade_url")
                expect_keys = BASE_FIELDS + (("contact_sales",) if expect_status != 429 else ())
                for field in expect_keys:
                    if field not in data:
                        failures.append(f"{pathname}: data 缺 {field}（7 键基线 + 403 独有）")
                        print(f"  ❌ {pathname}: data 缺 {field}（7 键基线 + 403 独有）")
                        # §178 订正②：continue 而非 break —— break 会掩盖后置缺失
                        # 字段（reset_at 在 BASE_FIELDS 排在 contact_sales 前，同时缺
                        # 两个时 break 只报 reset_at，contact_sales 被吞 → 诊断精度受损）
                        continue
                # ⭐ contact_sales：429 档必须【键不存在】（§141 硬约束——写成
                # data.get(...) is None 会放过「键存在但值为 None」的劣化实现）
                if expect_status == 429 and "contact_sales" in data:
                    failures.append(f"{pathname}: 429 档不得含 contact_sales 键（权威口径见速查表 :9/:11）：{data}")
                    print(f"  ❌ {pathname}: 429 档不得含 contact_sales 键：{data}")
                # ⭐ reset_at 必须非空且可解析为 ISO 时间（PM 决策 25 七项判据之一）
                # 甲方案已落地：resource_quota._build_error_details → api_response
                # 透传真实值（实测 5 档均 '2026-11-01'）；非硬编码空串
                reset_at = data.get("reset_at")
                if not reset_at:
                    failures.append(f"{pathname}: reset_at 为空（§25 七项判据：真实重置时间）")
                    print(f"  ❌ {pathname}: reset_at 为空（应填真实重置时间）")
                else:
                    try:
                        datetime.fromisoformat(str(reset_at))
                    except (TypeError, ValueError):
                        failures.append(f"{pathname}: reset_at 非 ISO 时间：{reset_at!r}")
                        print(f"  ❌ {pathname}: reset_at 非 ISO 时间：{reset_at!r}")
                # ⭐ 分档断言（§92.5 权威口径）
                details = body.get("details") or {}
                if expect_status == 429:
                    if data.get("plan_id") != exp_mc:
                        failures.append(f"{pathname}: plan_id 应机器码 {exp_mc}：{data}")
                        print(f"  ❌ {pathname}: plan_id 应机器码 {exp_mc}：{data}")
                elif exp_no_pkg:
                    if not (data.get("plan") == "免费版" and data.get("plan_id") == "free"):
                        failures.append(f"{pathname}: 响应体应兜底 free：{data}")
                        print(f"  ❌ {pathname}: 响应体应兜底 free（§92.3）：{data}")
                    if details.get("plan") != "":
                        failures.append(f"{pathname}: 异常层应原样空（无套餐语义）：{body}")
                        print(f"  ❌ {pathname}: 异常层应原样空（§92.3 无套餐语义）：{details}")
                else:
                    if data.get("plan") != exp_cn:
                        failures.append(f"{pathname}: data.plan 应中文名 {exp_cn}：{data}")
                        print(f"  ❌ {pathname}: data.plan 应中文名 {exp_cn}：{data}")
                    if data.get("plan_id") != exp_mc or details.get("plan") != exp_mc:
                        failures.append(f"{pathname}: plan_id/details.plan 应机器码 {exp_mc}：{data} / {details}")
                        print(f"  ❌ {pathname}: plan_id/details.plan 应机器码 {exp_mc}（§24）：{data} / {details}")
                # ⭐ 形态断言（§92.5 —— 第 ⑩ 道门禁唯一有效判据）
                if expect_status == 429:
                    if "detail" in body or "details" in body:
                        failures.append(f"{pathname}: 429 = 扁平形态，不得含 detail/details 容器")
                        print(f"  ❌ {pathname}: 429 = 扁平形态（无 detail/details 容器）：{body}")
                else:
                    if "detail" not in body or "details" not in body:
                        failures.append(f"{pathname}: 403/401 = RFC7807 形态（须有 detail/details）")
                        print(f"  ❌ {pathname}: 403/401 = RFC7807 形态（须有 detail/details）：{body}")
    finally:
        app.router.routes[:] = [
            r for r in app.router.routes
            if getattr(r, "path", "") not in {c[0] for c in checks}
        ]
    return failures


def main() -> int:
    print("═══ 第 10 道门禁：契约异常可接住 + 状态码对 + 运行时行为（PM 决策 33 + §86）═══\n")
    failures = []

    # ⭐ 运行时源：生产 app（§86.4——静态 AST 源码扫描会被扁平版字面量骗过 → 假绿）
    try:
        import backend.main as m
    except Exception as exc:  # pragma: no cover
        failures.append(f"无法 import backend.main（运行时判据不可用）：{exc}")
        print(f"  ❌ import backend.main 失败：{exc}")
        m = None

    if m is not None:
        from backend.core.exceptions import AppException

        registered_objs = set(m.app.exception_handlers.keys())
        # ── [1] 可接住（信息性：§92 订正后生产走 rfc7807 Exception 兜底路径，非专用 handler）──
        # @backend 38b6b2e3 revert：移除 contract_handlers.py（生产本就正确——rfc7807
        # from_error 能正确产出契约响应，§90.2 实跑 5 档全合规）。故「AppException 专用
        # handler 未注册」不再视为缺陷；有效判据 = [4] 运行时行为（§92.5 形态断言）。
        print("\n── [1] 可接住（信息性：§126 终版订正——注册表内容不再是判据，[4] 运行时为准）──")
        if AppException in registered_objs:
            handler = m.app.exception_handlers[AppException]
            hname = getattr(handler, "__name__", str(handler))
            print(f"  ℹ️ AppException 已注册（handler={hname}）——合法实现路径之一")
        else:
            # §126.1：注册与不注册都是【合法】实现（A 版注册 handler / B 版靠
            # Exception 兜底 + from_error 均产出 RFC7807）→ 不再阻断。
            # 有效判据 = [4] 运行时行为形态断言（扁平/B 版会被抓）。
            print(
                "  ℹ️ AppException 未注册（当前走 Exception 兜底 + from_error —— "
                "合法实现路径；有效性由 [4] 运行时行为判定，此处仅信息）"
            )

        # ── [4] 运行时行为（§86.2/§92.5 —— 唯一有效判据：静态源码扫描被扁平版逃逸）──
        print("\n── [4] 运行时行为：TestClient 抛 5 类契约异常 → 形态断言（§92.5）──")
        rt_fail = _runtime_contract_behavior(m.app)
        failures.extend(rt_fail)
        if not rt_fail:
            print("  ✅ 5 类契约异常经生产 app 均返回契约形态（429 扁平 / 403-401 RFC7807 + 两层语义）")
    else:
        # import 失败时退回静态（尽力而为，但仍报 import 问题）
        failures.append("运行时判据（[1]/[4]）不可用：import backend.main 失败")

    main_src = MAIN.read_text(encoding="utf-8")
    registered_counts = _collect_handler_registered_classes(main_src)
    registered = set(registered_counts)
    print(f"main.py + register_contract_handlers handler 注册（类名→次数）: {dict(registered_counts)}")

    # ── [0] 重复注册检测（如 QuotaExceededError 双导入被注册两遍）──
    # ⚠️ @orchestrator §83：`exception_handlers` 是 dict，重复注册会【覆盖】→
    # 运行时永远只有 1 个 key → 报「注册 N 次」是【误表述】。真风险 = 同名可复用
    # 注册函数在多个文件定义（双路径隐患，如 core/contract_handlers.py 与
    # services/resource_quota.py 历史并存）→ 报【定义点重复】才是事实。
    print("\n── [0] 重复注册/定义点检测（同一异常注册 >1 处 = 双路径隐患）──")
    for cls_name, cnt in sorted(registered_counts.items()):
        if cls_name.startswith("ALIAS_AMBIGUITY:"):
            # ⭐ 同名别名在多个文件指向不同真实类名 = 歧义（双导入重复注册信号）
            aliased = cls_name.split(":", 1)[1]
            failures.append(
                f"别名 {aliased} 在多个文件指向不同真实类名（歧义：双导入重复注册信号，"
                f"注册点 {cnt} 处；应统一导入基准消除歧义）"
            )
            print(f"  ❌ 别名 {aliased}: 指向多个真实类名（歧义，{cnt} 处注册）")
            continue
        if cls_name in _FALLBACK:
            continue
        if cnt > 1:
            failures.append(
                f"{cls_name} 的同名可复用注册函数定义于 {cnt} 处（双路径隐患："
                f"同一逻辑 handler 重复注册；运行时 dict 覆盖只留 1 个，但删旧副本前"
                f"无法保证用的是权威源）"
            )
            print(f"  ❌ {cls_name}: 同名注册函数定义 {cnt} 处（双路径隐患，应只留权威源 1 处）")
        else:
            print(f"  ✅ {cls_name}: 注册 {cnt} 次")

    classes = _collect_contract_exceptions()

    # ── [1] 可接住（静态，信息性 —— §92 订正：生产走 rfc7807 兜底路径不要求
    #      AppException 专用注册；有效性由 [4] 运行时行为判定，此处不阻断）──
    print("\n── [1] 可接住（静态信息：§92 订正后不要求 AppException 注册，[4] 运行时为准）──")
    for cls_name in _EXPECTED_STATUS:
        if cls_name not in classes:
            print(f"  ℹ️ {cls_name}: 未在资源/异常模块中找到类定义")
            continue
        chain = _mro_chain(cls_name, classes) - _FALLBACK
        hit = chain & registered
        if hit:
            print(f"  ✅ {cls_name}: MRO 上有已注册类（{sorted(hit)}）")
        else:
            # §92：rfc7807 Exception 兜底能正确产出契约形态（from_error），
            # 无 AppException 注册是 revert 后的设计 → 仅信息，不 append failures
            print(f"  ℹ️ {cls_name}: MRO 排除兜底后 {sorted(chain)} 均未注册（当前设计走 rfc7807 兜底，[4] 判定有效性）")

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
        elif actual is None:
            # ⚠️ 提取失败 ≠ 违规（指挥官 §71 定级：PlanQuotaExceededError 全关键字
            # 调用 + 基类跨文件，静态提取有原理性天花板）→ 显式报「提取失败（非合规）」
            # 而【不】报「None ≠ 期望」——避免静默 None 变假红；有效性由 [4] 运行时兜底。
            print(f"  ⚠️ {cls_name}: status_code 静态提取失败（基类跨文件/全关键字调用——"
                  f"辅助检查降级，不阻断；[4] 运行时为准）")
        else:
            failures.append(f"{cls_name}: status_code={actual} ≠ 期望 {expect_status}")
            print(f"  ❌ {cls_name}: status_code={actual} ≠ 期望 {expect_status}")

    # ── [3] 响应体形态（信息性：静态文本扫描抓不住运行时形态，[4] 运行时为准）──
    # ⚠️ §86.2/§83 实锤 5 次：静态文本扫描【原理上抓不住运行时形态】——扁平版
    # JSONResponse 源码里同样含 "data"/"error_code"/"status" 字面量 → has_* 恒真
    # = 假护栏。本段仅信息打印，不 append failures；唯一硬判据 = [4] 运行时。
    print("\n── [3] 响应体形态（信息性：静态文本扫描抓不住运行时形态，[4] 运行时为准）──")
    handlers_src = ""
    for path in (MAIN, QUOTA, CONTRACT_HANDLERS):
        try:
            t = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        if "content={" in t or "content=problem.to_dict()" in t or '"data"' in t:
            handlers_src += t
    if handlers_src:
        has_top_data = "data" in handlers_src
        has_error_code = "error_code" in handlers_src
        has_status_error = '"error"' in handlers_src or "'error'" in handlers_src
        nested = re.search(r'"error"\s*:\s*\{[^}]*"details"', handlers_src)
        if has_top_data and has_error_code and has_status_error and not nested:
            print("  ✅ 源码含顶层 error_code/status/data（信息性；有效性由 [4] 运行时判定）")
        else:
            print(
                f"  ⚠️ 源码形态信息：top_data={has_top_data} error_code={has_error_code} "
                f"status_error={has_status_error} nested={bool(nested)}（不阻断；[4] 运行时为准）"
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