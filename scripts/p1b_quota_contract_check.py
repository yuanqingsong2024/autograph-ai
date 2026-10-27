#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b 第 9 道门禁：频次型拒绝路径**单一模板 + 机器码不泄漏** + 归属链 WARNING 口径

背景（指挥官 2026-10-28 实跑发现，PM 需求单 §9.8 要求补建）：
  频次型（429）文案模板在仓里有**两份独立实现**：
    ① backend/core/exceptions.py:163-193      class QuotaExceededError
       → cn_plan = PLAN_NAMES_CN.get(plan, plan) or "当前"   ← 走中文名映射
    ② backend/services/resource_quota.py:130-158  class PlanQuotaExceededError
       → f"您的{plan or '当前'}..."                            ← 裸 plan（机器码）
  两份行为不一致：直接构造 ② 且不传 message 时，文案会输出
  「您的pro本月 30 次…」→ **英文机器码泄漏进用户可见文案**。

  而第 7 道门禁（p1a_message_contract_check.py）**只扫两个文件**：
      QUOTA = services/resource_quota.py
      QUOTA_SERVICE = services/resource_quota_service.py
  → `grep -c exceptions` = **0** → backend/core/exceptions.py **完全逃逸**。

  另外：决策 25（PM 归属链不可解时的 WARNING 口径）目前**无任何门禁守护**，
  静默 `return None` 会让「不可解」变成无声失败（产品语义：不可解是数据治理异常，
  静默失败不可取，但也不该打扰终端用户 → 日志 + 结构化字段是正解）。

本门禁做四件事（全部静态，不依赖运行时/数据库）：
  [1] 频次型模板**唯一来源**校验：仓内不得存在第二份频次型拒绝模板实现
  [2] **机器码不泄漏**校验：任何频次型 message 模板不得直接插入原始 plan 参数
  [3] 频次型 raise 点**必须显式传 message 或中文套餐名**（不得走会泄漏的 fallback）
  [4] 归属链 WARNING 口径校验：不可解分支必须是 logger.warning + 结构化字段，
      不得静默 return None

退出码：0 = 符合；1 = 阻断

用法：
    python scripts/p1b_quota_contract_check.py
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "backend"

EXCEPTIONS = PY / "core" / "exceptions.py"
QUOTA = PY / "services" / "resource_quota.py"
QUOTA_SERVICE = PY / "services" / "resource_quota_service.py"
ORG_CONTEXT = PY / "services" / "org_context.py"

# 频次型错误类（"本月 N 次 X 额度已用完" 这一族）
FREQUENCY_CLASSES = {
    "QuotaExceededError": EXCEPTIONS,
    "PlanQuotaExceededError": QUOTA,
}

# 套餐中文名映射的权威定义处（唯一来源原则）
PLAN_NAMES_CN_SOURCES = [
    QUOTA_SERVICE,
    EXCEPTIONS,
]

# 归属链不可解时允许的日志级别（决策 25：WARNING 为主）
ALLOWED_ORG_LOG_LEVELS = {"warning", "warn"}

# 不得出现的静默失败特征：except 分支里只有 return None / pass
SILENT_MARKERS = ("return None", "pass")


def read(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def class_body(src: str, cls_name: str) -> str:
    """取某个 class 定义的完整源码块。

    ⭐ 必须用 ast 的 end_lineno 精确取范围。
       早期实现按「下一个 top-level def/class」切分 → 会把 `__init__` 方法体整个切掉
       （class 体里的缩进代码不是 top-level）→ 扫描 `self.message = ...` 永远扫不到
       → **假阴性**。
    """
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return ""
    lines = src.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == cls_name:
            start = node.lineno - 1
            end = node.end_lineno if node.end_lineno else len(lines)
            return "\n".join(lines[start:end])
    return ""


def plan_names_cn_defs() -> list:
    """找出所有定义 PLAN_NAMES_CN 的位置（应唯一）。"""
    hits = []
    for p in sorted(PY.rglob("*.py")):
        if "tests" in p.parts:
            continue
        src = read(p)
        if not src:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id == "PLAN_NAMES_CN":
                        hits.append(p)
    return hits


def fstring_vars(node) -> set:
    """收集一个 f-string 表达式节点里用到的所有变量名。

    ⭐ 直接在**原 AST 节点**上遍历，不把源码片段重新 parse。
       原因：隐式拼接的 f-string（多行相邻字面量）经 get_source_segment 取出后
       含换行/引号，重新 parse 会拆散 JoinedStr → 变量名全丢（实测 vars=set()）。
    ⭐ 必须递归展开 BoolOp / IfExp —— 否则 `{plan or '当前'}` 会漏检
       （`plan` 包在 BoolOp 里，不是裸 Name）。
    """
    names = set()

    def _walk_value(n):
        if isinstance(n, ast.Name):
            names.add(n.id)
        elif isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.BoolOp):
            for v in n.values:
                _walk_value(v)
        elif isinstance(n, ast.IfExp):
            _walk_value(n.body)
            _walk_value(n.orelse)
        elif isinstance(n, ast.Call):
            for a in list(n.args) + [k.value for k in n.keywords]:
                _walk_value(a)
        elif isinstance(n, (ast.Tuple, ast.List, ast.Set)):
            for e in n.elts:
                _walk_value(e)

    for j in ast.walk(node):
        if isinstance(j, ast.JoinedStr):
            for v in j.values:
                if isinstance(v, ast.FormattedValue):
                    _walk_value(v.value)
    return names


def main() -> int:
    print("═══ 第 9 道门禁：频次型单一模板 + 机器码不泄漏 + 归属链 WARNING ═══\n")
    print(f"权威源：workspace/pricing/P1b-需求文档.md §9.8（PM 要求补建）")
    print(f"实现模块：backend/core/exceptions.py + backend/services/resource_quota.py")
    print(f"           + backend/services/org_context.py\n")

    failures = []

    exc_src = read(EXCEPTIONS)
    quota_src = read(QUOTA)
    svc_src = read(QUOTA_SERVICE)
    org_src = read(ORG_CONTEXT)

    if not exc_src:
        print(f"❌ 找不到 {EXCEPTIONS}")
        return 1
    if not quota_src:
        print(f"❌ 找不到 {QUOTA}")
        return 1

    # ── [1] 频次型模板唯一来源 ───────────────────────────────
    print("── [1] 频次型拒绝模板「唯一来源」校验 ──")
    dup = []
    for cls, path in FREQUENCY_CLASSES.items():
        body = class_body(quota_src if path == QUOTA else exc_src, cls)
        if not body:
            continue
        # 频次型模板的特征：含「额度已用完」或「额度将于下月1日重置」
        if ("额度已用完" in body) or ("额度将于下月1日重置" in body) or (
            "额度已用完" in body or "下月1日重置" in body
        ):
            dup.append(f"{path.name}:{cls}")
    if len(dup) > 1:
        print(f"   ❌ 仓内存在 {len(dup)} 份频次型拒绝模板实现：")
        for d in dup:
            print(f"      ▸ {d}")
        print(f"      → 必须收敛为**唯一来源**（否则行为漂移，机器码会泄漏进用户文案）")
        failures.append(f"频次型模板有 {len(dup)} 份实现（双份实现风险）")
    else:
        print(f"   ✅ 频次型模板唯一来源（{len(dup)} 份）")
    print("   ℹ️  双份实现存在时的具体行为差异（供人工确认收敛方向）：")
    print("      · exceptions.py  QuotaExceededError      → PLAN_NAMES_CN.get(plan, plan)  ← 中文名")
    print("      · resource_quota.py PlanQuotaExceededError → f\"您的{plan or '当前'}...\"   ← 机器码")

    # ── [2] 机器码不泄漏校验 ─────────────────────────────────
    print("\n── [2] 机器码不泄漏校验（频次型 message 模板）──")
    leaked = []
    for cls, path in FREQUENCY_CLASSES.items():
        body = class_body(quota_src if path == QUOTA else exc_src, cls)
        if not body:
            continue
        try:
            tree = ast.parse(body)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            # ⚠️ target 可能是 `self.message`（ast.Attribute）而非 `message`（ast.Name）——
            #    只认 ast.Name 会让整段扫描静默失效（假阴性）。
            tgt_names = []
            for t in node.targets:
                if isinstance(t, ast.Name):
                    tgt_names.append(t.id)
                elif isinstance(t, ast.Attribute):
                    tgt_names.append(t.attr)
            if not any(n in ("message", "self.message") for n in tgt_names):
                continue
            # 只看 f-string 赋值
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.JoinedStr):
                    # 该 f-string 里用到的所有变量（直接在原 AST 上遍历）
                    used = fstring_vars(sub)
                    # 已转换为中文名的变量 = 安全
                    safe = {"cn_plan", "cn_feature"}
                    # 机器码风险变量
                    risky = used & {"plan", "plan_id", "quota_type"}
                    # quota_type 走 cn_feature 了（cn_feature = _cn_feature_name(quota_type)）
                    # 但若直接插入 quota_type 而没有 cn_feature 变量，则仍有风险
                    if "cn_feature" in used:
                        risky.discard("quota_type")
                    if "cn_plan" in used:
                        risky.discard("plan")
                    risky = {r for r in risky if r not in safe}
                    if risky:
                        leaked.append(
                            f"{path.name}:{cls} → 模板直接插入机器码变量 "
                            f"{sorted(risky)}，未经 PLAN_NAMES_CN 转换"
                        )
    if leaked:
        for l in leaked:
            print(f"   ❌ {l}")
        print(f"      → 机器码（如 `pro`）会直接进用户可见文案；必须过 PLAN_NAMES_CN")
        failures.append("频次型 message 模板泄漏机器码")
    else:
        print("   ✅ 频次型 message 模板未直接插入机器码")

    # ── [3] raise 点必须显式传 message / 中文名 ───────────────
    print("\n── [3] 频次型 raise 点必须显式传 message 或中文套餐名 ──")
    scope = quota_src + "\n" + exc_src
    # 搜 raise PlanQuotaExceededError( / raise QuotaExceededError(
    raise_sites = []
    for cls in FREQUENCY_CLASSES:
        for m in re.finditer(r"raise\s+" + cls + r"\s*\(", scope):
            seg = scope[m.start():m.start() + 700]
            line_no = scope[:m.start()].count("\n") + 1
            raise_sites.append((cls, line_no, seg))
    if not raise_sites:
        print("   ❌ 找不到任何 `raise <频次型错误类>(` —— 频次型不可达")
        failures.append("频次型错误零 raise")
    else:
        bad = []
        for cls, line_no, seg in raise_sites:
            # 提取实参文本
            head = seg[seg.index("(") + 1:]
            # 粗取到匹配的右括号
            depth = 1
            args = ""
            for ch in head:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
                args += ch
            has_message = "message" in args
            has_cn_plan = "cn_plan" in args
            # 显式传中文套餐名：plan= 后面跟中文名变量
            plan_cn = re.search(r"plan\s*=\s*[\"']?[一-鿿]", args) or re.search(
                r"plan\s*=\s*cn_plan", args
            )
            if has_message or has_cn_plan or plan_cn:
                continue
            bad.append(f"{cls} @ 行≈{line_no}：未显式传 message / 中文套餐名 → 走会泄漏机器码的 fallback")
        if bad:
            for b in bad:
                print(f"   ❌ {b}")
            failures.append(f"{len(bad)} 处频次型 raise 未显式传 message/中文名")
        else:
            print(f"   ✅ {len(raise_sites)} 处频次型 raise 均显式传 message / 中文套餐名")

    # ── [4] 归属链 WARNING 口径（决策 25）─────────────────────
    print("\n── [4] 归属链不可解分支 WARNING 口径（决策 25）──")
    if not org_src:
        print(f"   ❌ 找不到 {ORG_CONTEXT}")
        failures.append("缺 org_context.py")
    else:
        # 找 except 分支里的日志调用与 return None
        try:
            tree = ast.parse(org_src)
        except SyntaxError as e:
            print(f"   ❌ org_context.py 语法错误：{e}")
            failures.append("org_context.py 语法错误")
            tree = None
        if tree:
            # ⭐⭐ 关键区分（防假阳性，指挥官 2026-10-28 自测发现）：
            #   「归属链不可解」= organization_members 首选 + users.organization_id
            #    回落**都落空**后的**函数级** return None（这才是决策 25 的对象）。
            #   而 except 块里的 return None 是**另一回事**：
            #     · "no such table" → 合法容错（最小库场景）
            #     · 其他异常 → 真失败，ERROR 级日志是**语义正确**的
            #   早期实现按「函数内最后一个 return None」取 → 把 except 里的容错
            #   误判成「静默失败」→ 2 个假阳性。必须按**祖先链**判定：
            #   该 Return 是否位于某个 ExceptHandler 内部。
            funcs = [
                n for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            bad = []
            checked = 0

            def _in_except(node, fn):
                """判断 node 是否位于 fn 内某个 ExceptHandler 内部。"""
                for h in ast.walk(fn):
                    if isinstance(h, ast.ExceptHandler):
                        for sub in ast.walk(h):
                            if sub is node:
                                return True
                return False

            for fn in funcs:
                body_src = ast.get_source_segment(org_src, fn) or ""
                if not re.search(r"organization_members|organization_id", body_src):
                    continue
                # 只取**不在 except 内**的 return None（= 回落链走完仍无解）
                rets = [
                    n for n in ast.walk(fn)
                    if isinstance(n, ast.Return)
                    and isinstance(n.value, ast.Constant)
                    and n.value.value is None
                    and not _in_except(n, fn)
                ]
                if not rets:
                    continue
                last_ret = max(rets, key=lambda n: n.lineno)
                checked += 1
                lines = org_src.splitlines()
                # 该 return 之前 10 行内必须有 WARNING 日志 + 结构化字段
                lo = max(0, last_ret.lineno - 11)
                window = "\n".join(lines[lo:last_ret.lineno])
                lv = re.search(r"logger\.(debug|info|warning|warn|error|critical)\s*\(", window)
                # ⭐ 结构化字段的三种合法写法都要认：
                #   ① logger.warning("...", extra={"user_id": uid, "reason": "ambiguous_org"})
                #   ② logger.warning("... user_id=%s reason=%s", uid, "ambiguous_org")
                #   ③ logger.warning(f"... user_id={uid} reason=ambiguous_org")
                # 早期只用 `user_id\s*=` 判 → 漏掉 ①（extra={...} 写法）→ 合法代码被误判红。
                has_fields = bool(
                    re.search(r"user_id\s*=", window)
                    or re.search(r"[\"']user_id[\"']\s*:", window)
                    or re.search(r"keyword_id\s*=", window)
                    or re.search(r"[\"']keyword_id[\"']\s*:", window)
                    or re.search(r"reason\s*=", window)
                    or re.search(r"[\"']reason[\"']\s*:", window)
                )
                if not lv:
                    bad.append(
                        f"org_context.py:{fn.name} 回落链走完仍无解（行 {last_ret.lineno}）"
                        f"→ **静默 return None，无任何日志**（决策 25：不可解需 WARNING + 结构化字段）"
                    )
                elif lv.group(1) not in ALLOWED_ORG_LOG_LEVELS:
                    bad.append(
                        f"org_context.py:{fn.name} 行 {last_ret.lineno} 归属链不可解用 "
                        f"`logger.{lv.group(1)}` —— 决策 25 要求 WARNING"
                    )
                elif not has_fields:
                    bad.append(
                        f"org_context.py:{fn.name} 行 {last_ret.lineno} 归属链不可解有日志但"
                        f"**缺结构化字段**（user_id= / keyword_id= / reason=\"ambiguous_org\"）"
                    )
            if checked == 0:
                print("   ✅ 未检出「回落链走完仍无解」的函数级 return None（无 WARNING 口径要求）")
            elif bad:
                for b in bad:
                    print(f"   ❌ {b}")
                failures.append(f"归属链 WARNING 口径不符（{len(bad)} 项）")
            else:
                print(f"   ✅ 归属链「不可解」分支符合决策 25（{checked} 处：WARNING + 结构化字段）")
            print("   ℹ️  except 块内的 return None = 容错/真失败（ERROR 语义正确），不判红")

    # ── 结论 ─────────────────────────────────────────────────
    print("\n" + "═" * 60)
    if failures:
        print(f"❌ 发现 {len(failures)} 项 P1b 契约一致性问题：")
        for f in failures:
            print(f"   ▸ {f}")
        print("═" * 60)
        return 1
    print("✅ P1b 频次型单一模板 / 机器码不泄漏 / 归属链 WARNING 通过")
    print("═" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
