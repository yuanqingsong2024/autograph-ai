#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a checker 契约符合度检查（机械扫描，不依赖 @backend 提交）

用途
----
P1a 的 checker 有**两方契约**：@backend 的实现 vs @qa 的测试断言（`backend/tests/unit/test_p1a_resource_quota.py`）。
两侧任何一方改动都可能让契约走偏，而「测试全绿」在本阶段**不可信**（模块不存在时整文件 skip，看起来是绿的）。

本脚本从两侧源码**机械提取**契约并逐项比对，输出可直接执行的差异清单。

用法
----
    python scripts/p1a_contract_check.py
    python scripts/p1a_contract_check.py --verbose

退出码
------
    0 = 全部符合
    1 = 有不符合项（阻断）

注意：本脚本**只读**，不修改任何文件；不替代 @qa 的 pytest 断言。
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

BACKEND_CANDIDATES = [
    PROJECT_ROOT / "backend/services/resource_quota.py",
    PROJECT_ROOT / "backend/services/resource_quota_service.py",
]
QA_TEST = PROJECT_ROOT / "backend/tests/unit/test_p1a_resource_quota.py"


def count_qa_cases() -> int:
    """动态统计 QA 测试文件里的用例数（AST 解析，认 test_ 开头的函数/方法）。

    用途：提示语里若写死「17 个用例」，QA 增删用例会立刻过时并误导人
    （与 stage_gate 硬编码「11/11」同型问题）。取不到时返回 -1 表示未知。
    """
    try:
        tree = ast.parse(QA_TEST.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return -1
    total = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            total += 1
    return total


def _qa_cases_text() -> str:
    n = count_qa_cases()
    return f"{n} 个用例" if n >= 0 else "全部用例"


# ---------------------------------------------------------------- 提取

def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def extract_backend_module() -> tuple[Path | None, str]:
    """定位后端实现文件，返回 (路径, 源码)。优先 QA 期望的路径。"""
    for cand in BACKEND_CANDIDATES:
        if cand.exists():
            return cand, _read(cand)
    return None, ""


def extract_qa_calls(qa_src: str) -> dict[str, list[str]]:
    """从 QA 测试源码提取各 checker 的实际调用实参形态。"""
    out: dict[str, list[str]] = {}
    for m in re.finditer(r"check_(website|seat|publish)_quota\(([^)]*)\)", qa_src):
        args = " ".join(m.group(2).split())
        out.setdefault(f"check_{m.group(1)}_quota", []).append(args)
    return out


def extract_qa_limits(qa_src: str) -> list[str]:
    return re.findall(r"assert limit == (\d+)", qa_src)


def extract_qa_reasons(qa_src: str) -> list[str]:
    return sorted(set(re.findall(r'== "([A-Z][A-Z_]{3,})"', qa_src)))


def backend_signature(src: str, fname: str) -> str:
    m = re.search(rf"def {fname}\((.*?)\)\s*->\s*([A-Za-z\[\]\., ]+):", src, re.S)
    if not m:
        return ""
    params = " ".join(m.group(1).split())
    ret = " ".join(m.group(2).split())
    return f"({params}) -> {ret}"


def backend_signature_safe(src: str, fname: str) -> str:
    """用 AST 提取签名（最可靠，兼容多行/带类型标注/默认参数）。"""
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return ""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == fname:
            a = node.args
            parts: list[str] = []
            pos = list(a.posonlyargs) + list(a.args)
            defaults = list(a.defaults)
            n_def = len(defaults)
            for idx, arg in enumerate(pos):
                if arg.arg in ("self", "cls"):
                    continue
                seg = arg.arg
                if arg.annotation is not None:
                    seg += f": {_ast_unparse(arg.annotation)}"
                if idx >= len(pos) - n_def:
                    seg += f" = {_ast_unparse(defaults[idx - (len(pos) - n_def)])}"
                parts.append(seg)
            if a.vararg:
                parts.append("*" + a.vararg.arg)
            if a.kwarg:
                parts.append("**" + a.kwarg.arg)
            ret = _ast_unparse(node.returns) if node.returns is not None else ""
            return f"({', '.join(parts)}) -> {ret}"
    return ""


def _ast_unparse(node) -> str:
    import ast
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover
        return "?"


# ---------------------------------------------------------------- 契约定义
# 每项：(编号, 标题, 判定函数)
# 判定函数签名: (backend_src, qa_src, backend_sig, module_path) -> (符合: bool, 说明)

def c01_module_path(b, q, sig, path):
    want = "backend/services/resource_quota.py"
    if path is None:
        return False, "未找到后端实现文件"
    if path.name == "resource_quota.py":
        return True, f"{path.name} ✅"
    return False, (
        f"文件名应为 resource_quota.py（QA import: backend.services.resource_quota），"
        f"当前 {path.name} → QA 整文件 skip，{_qa_cases_text()}不会执行"
    )


def _tuple_arity(ret: str) -> int:
    """从返回类型标注里数出元组成分个数。取不到返回标注时返回 -1。

    注意：不能用 `Tuple\\[([^\\]]*)\\]` —— Optional[str] 里的 ']' 会提前截断，
    把 5 元组数成 4（反向验证时抓出过一次）。改为括号配平扫描。
    """
    if not ret:
        return -1
    m = re.search(r"[Tt]uple\[", ret)
    if not m:
        return -1
    start = m.end()          # '[' 之后的位置
    depth = 1
    parts: list[str] = []
    buf: list[str] = []
    i = start
    while i < len(ret):
        ch = ret[i]
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
            if depth == 0:
                parts.append("".join(buf))
                break
        if depth == 1 and ch == ",":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts = [p.strip() for p in parts if p.strip()]
    return len(parts)


def c02_four_tuple(b, q, sig, path):
    if not sig:
        return False, "未找到签名"
    ret = sig.split("->", 1)[-1] if "->" in sig else ""
    arity = _tuple_arity(ret)
    if arity == 4:
        return True, "4 元组 (allowed, usage, limit, reason) ✅"
    if arity > 0:
        # 明确写了元组长度但不是 4 —— 精确判红（本轮盲区教训：
        # 旧版兜底 `ret.count(",") >= 2 and "str" in ret` 会把 5 元组也判绿）
        return False, (
            f"返回值应为 4 元组 (allowed, usage, limit, reason)，"
            f"当前是 {arity} 元组: {ret.strip()[:70]}"
        )
    # 兜底：没有可解析的返回标注 → 看是否写了 4 个 return 分支
    if "Tuple[bool, int, int, str]" in ret or "tuple[bool, int, int, str]" in ret:
        return True, "4 元组 (allowed, usage, limit, reason) ✅"
    if ret.count(",") >= 2 and "str" in ret.lower():
        return True, f"疑似 4 元组: {ret.strip()[:60]}"
    return False, (
        f"返回值应为 4 元组 (allowed, usage, limit, reason)，当前: {ret.strip()[:70] or '未知'}"
    )


def c14_unified_entrypoint(b, q, sig, path):
    """总入口 check_resource_quota 也必须 4 元组 + 参数名 delta。

    本轮盲区教训：[02] 只查三个新 checker（check_website/seat/publish_quota），
    没查总入口 check_resource_quota —— 而总入口才是路由实际调用的函数，
    它一度返回 5 元组 (allowed, usage, limit, reason, plan_id)，
    门禁全绿但 QA 全部解包失败。
    """
    m = re.search(r"def check_resource_quota\((.*?)\)\s*->\s*([A-Za-z\[\]\., ]+):", b, re.S)
    if not m:
        return False, "未找到总入口 check_resource_quota"
    params = " ".join(m.group(1).split())
    ret = " ".join(m.group(2).split())
    arity = _tuple_arity(ret)
    if arity != 4:
        return False, (
            f"总入口 check_resource_quota 返回值应为 4 元组 "
            f"(allowed, usage, limit, reason)，当前 {arity if arity > 0 else '未知'} 元组: "
            f"{ret.strip()[:70] or '未标注'}"
        )
    # 参数名统一 delta（QA 调用 check_resource_quota(..., delta=1)）
    if "delta" not in params:
        return False, (
            f"总入口 check_resource_quota 的扣减参数名应为 delta"
            f"（QA 调用形态 delta=1），当前参数: {params[:80]}"
        )
    if re.search(r"\bamount\b", params):
        return False, (
            f"总入口参数名应统一为 delta，不应出现 amount（两套名字并存会致 "
            f"TypeError: unexpected keyword argument）：{params[:80]}"
        )
    return True, "总入口 4 元组 + delta ✅"


def c03_plan_id_param(b, q, sig, path):
    if not sig:
        return False, "未找到签名"
    if "plan_id" not in sig:
        return False, f"第 3 参应为 plan_id（额度内部查 pricing.json），当前: {sig[:80]}"
    return True, "plan_id ✅"


def c04_exclude_owner(b, q, sig, path):
    m = re.search(r"def check_seat_quota\((.*?)\)\s*->", b, re.S)
    if not m:
        return False, "未找到 check_seat_quota"
    params = m.group(1)
    if "exclude_owner" not in params:
        return False, "check_seat_quota 必须接受 exclude_owner 关键字参数（QA 显式传 exclude_owner=True）"
    return True, "exclude_owner ✅"


def c05_month_start_datetime(b, q, sig, path):
    if not sig:
        return False, "未找到签名"
    if "month_start" not in sig:
        return False, "check_publish_quota 第 4 参应为 month_start（QA 传 datetime）"
    if "datetime" not in b:
        return False, "month_start 应为 datetime 类型（QA fixture 传 datetime.datetime）"
    return True, "month_start(datetime) ✅"


def c06_amount_param(b, q, sig, path):
    """check_publish_quota 第 5 参（扣减数）参数名统一为 delta。

    指挥官裁决（2026-10-27）：delta / amount 两套名字并存会致
    TypeError: unexpected keyword argument，故统一为 delta
    （与 QA 调用形态、门禁 [11] 文字一致）。
    """
    if not sig:
        return False, "未找到签名"
    if "delta" not in sig:
        return False, (
            f"check_publish_quota 第 5 参应为 delta（扣减数，QA 传 delta=1 / delta=51），"
            f"当前: {sig[:80]}"
        )
    if re.search(r"\bamount\b", sig):
        return False, (
            f"参数名应统一为 delta，不应出现 amount（两套名字并存会致 TypeError）：{sig[:80]}"
        )
    return True, "delta ✅"


def c07_unlimited_minus_one(b, q, sig, path):
    """最关键：limit == -1 必须特判为「不限」，否则 enterprise 全被拒。"""
    hit = False
    for line in b.splitlines():
        s = line.strip()
        if re.search(r"(limit|current|max_\w+)\s*==\s*-1", s) or re.search(r"-1\s*==\s*(limit|current)", s):
            hit = True
            break
    if not hit:
        return False, (
            "缺少 limit == -1（不限）特判 —— (current+1) <= -1 恒为 False，"
            "会导致 enterprise 定制档全部被拒绝（P0 商业事故级）"
        )
    return True, "limit==-1 特判 ✅"


def c08_batch_50(b, q, sig, path):
    hit = "BATCH_TOO_LARGE" in b or "BATCH" in b.upper()
    if not hit:
        return False, "缺少单批 ≤50 拦截（PM 决策 14b，QA 断言 reason == 'BATCH_TOO_LARGE'）"
    return True, "单批≤50 ✅"


def c15_batch_limit_by_article_not_platform(b, q, sig, path):
    """单批上限必须按「篇数」判定，不得按「平台数」（PM 决策 8 护栏 + 14b）。

    背景：PM 决策记录 :202「单次批量发布**篇数**上限（≤50 **篇**/批）」、
    :44「单批≤50 **篇**（套餐无关硬上限）」—— 口径是篇数，不是平台数。

    盲区：原 [08] 只检查 `resource_quota.py` 里有没有 `BATCH_TOO_LARGE` 字样，
    **不检查判定对象**，且**完全看不到发布路由文件**。
    → `publishing.py` 用 `len(platforms) > 50`（平台数）判单批上限，门禁照样判绿。
    """
    offenders = []

    # ① 发布路由里不得用「平台数」判单批上限
    for rel in (
        "backend/routers/publishing.py",
        "backend/routers/batch_publish.py",
        "backend/routers/batch_operations.py",
    ):
        fpath = PROJECT_ROOT / rel
        if not fpath.exists():
            continue
        src = _read(fpath)
        for m in re.finditer(r"len\(\s*platforms\s*\)\s*[><=]+", src):
            line_start = src.rfind("\n", 0, m.start()) + 1
            line_end = src.find("\n", m.end())
            line = src[line_start:line_end if line_end > 0 else len(src)].strip()
            offenders.append(f"{rel}: 单批上限按平台数判定: {line[:80]}")
        # 文案若说「个平台」也算可疑（PM 口径是「篇」）
        for m in re.finditer(r"单批[^\n]{0,20}个平台", src):
            offenders.append(f"{rel}: 单批上限文案用「个平台」（PM 口径是「篇」）: {m.group(0)[:60]}")

    # ② resource_quota 侧必须按 delta（本次消耗篇数）判
    if not re.search(r"delta\s*>\s*MAX_BATCH_SIZE|delta\s*>=\s*MAX_BATCH_SIZE", b):
        offenders.append("resource_quota.py: 未见按 delta（本次消耗篇数）判定单批上限")

    if offenders:
        return False, (
            "单批上限必须按「篇数」判定（PM 决策 8 护栏 :202 / 14b :44），"
            "不得按平台数: " + " | ".join(offenders[:3])
        )
    return True, "单批上限按篇数判定 ✅"


# ---------------------------------------------------------------------------
# [16] 多篇发布入口必须把「本次实际篇数」作为 delta 传给额度 checker
# ---------------------------------------------------------------------------
# 背景（踩坑 25 教训）：[15] 只做**负向检查**（禁 len(platforms)）+ 只看 resource_quota.py，
# 分辨不出「把判定下移到 checker」与「直接删掉判定」。
# 本项是**正向断言**：确认每个「一次会发多篇」的入口，确实把篇数传下去了。
#
# 口径区分（实跑确认，勿混淆）：
#   - `publishing.py` / `batch_publish.py` = **单篇内容发多平台** → 一次消耗 1 篇 → delta=1 正确
#   - `batch_operations.py` 的 `publish_items(ids, platforms)` = **多篇 × 多平台** → 消耗 len(ids) 篇
#     ⚠️ 若按平台数记笛卡尔积，篇数会成倍放大
MULTI_ARTICLE_ENTRYPOINTS = {
    "backend/routers/batch_operations.py": "batch_operations 批量发布（ids × platforms）",
    "backend/services/workflow_engine.py": "工作流发布",
}


def c16_multi_article_entrypoint_delta(b, q, sig, path):
    """多篇发布入口必须显式传递真实篇数（delta=len(ids) 之类），不得恒为 1 或完全不预检。"""
    offenders = []
    for rel, label in MULTI_ARTICLE_ENTRYPOINTS.items():
        fpath = PROJECT_ROOT / rel
        if not fpath.exists():
            offenders.append(f"{rel}: 文件不存在（无法核查 {label}）")
            continue
        src = _read(fpath)
        if not src:
            offenders.append(f"{rel}: 文件为空")
            continue
        has_checker = (
            "check_and_raise" in src
            or "check_resource_quota" in src
            or "check_publish_quota" in src
        )
        if not has_checker:
            offenders.append(
                f"{rel}: {label} 完全没有额度预检调用（check_and_raise/check_resource_quota/"
                f"check_publish_quota 均无）→ 多篇发布不受额度约束"
            )
            continue
        # 有预检：delta 必须是「随篇数变化」的表达式，不能恒为 1
        deltas = re.findall(r"delta\s*=\s*([^,\n\)]+)", src)
        if not deltas:
            offenders.append(f"{rel}: 有预检但未显式传 delta（将走默认值 1 → 多篇只扣 1）")
            continue
        if all(d.strip() == "1" for d in deltas):
            offenders.append(
                f"{rel}: delta 恒为 1（{', '.join(d.strip() for d in deltas)}）"
                f"→ {label} 一次发多篇却只扣 1 篇额度"
            )
    if offenders:
        return False, (
            "多篇发布入口必须把实际篇数传给额度 checker（delta=len(ids) 之类），"
            "且必须有预检调用: " + " | ".join(offenders[:3])
        )
    return True, "多篇入口均传递真实篇数 ✅"


def c09_reason_codes(b, q, sig, path):
    want = extract_qa_reasons(q)
    missing = [w for w in want if w not in b]
    if missing:
        return False, f"缺少 QA 断言的 reason 枚举码: {missing}"
    return True, f"reason 码 {want} ✅"


def c10_role_lowercase(b, q, sig, path):
    bad = re.findall(r'role\s*==\s*["\']OWNER["\']', b)
    if bad:
        return False, "role == 'OWNER'（大写）永远匹配不上 → OWNER 数恒为 0 → 席位额度静默算错"
    if "owner" not in b.lower():
        return False, "未见 owner 相关处理"
    return True, "role 小写 ✅"


def c11_no_delta_default(b, q, sig, path):
    """QA 调用形态不含 delta → 实现有 delta 关键字但无默认值也可，但默认值必须是 1 或 0。"""
    m = re.search(r"def check_\w+_quota\((.*?)\)\s*->", b, re.S)
    if not m:
        return True, ""
    if "delta" in m.group(1) and "delta: int = " not in m.group(1):
        return False, "delta 必须有默认值（QA 调用不传 delta）"
    return True, "delta 有默认值 ✅"


def c12_no_user_id_fallback(b, q, sig, path):
    """【⭐ 本轮实跑发现的额度绕过路径】发布额度**只允许按组织计数**。

    2026-10-27 实跑发现实现里曾有：
        if org_id:
            check_publish_quota(...)      # 按组织计（正确）
        else:
            "WHERE user_id = ?"           # ← 静默降级为按用户计
    组织内 3 人各发 20 篇 = 60 篇，按用户计只记 20 篇 → 超额发布不被拦截。
    这类代码**不会报错**，只会静默失效，只能靠机械扫描拦住。

    权威依据：`docs/design/architecture-pricing-p1.md:158`
    「禁止传 `org_id=None` 或退化为按 user 计数」。
    """
    # 找发布计数相关的 SQL 片段
    offenders = []
    for m in re.finditer(r"SELECT\s+COUNT\(DISTINCT\s+content_id\)[^;]{0,400}?", b, re.S | re.I):
        frag = m.group(0)
        if re.search(r"\buser_id\b", frag, re.I):
            offenders.append(" ".join(frag.split())[:110])
    # 也检查直接出现 publish_records + user_id 的组合
    for m in re.finditer(r"publish_records[^;]{0,300}?user_id[^;]{0,120}", b, re.S | re.I):
        frag = " ".join(m.group(0).split())[:110]
        if frag not in offenders:
            offenders.append(frag)
    if offenders:
        return False, "发布计数出现按 user_id 的兜底路径（组织内多成员会低估用量 → 超额不被拦截）：" + \
            " | ".join(offenders[:2])
    return True, "发布计数仅按 organization_id ✅"


def c13_no_hardcoded_utc_month(b, q, sig, path):
    """【架构 §10】月度窗口时区必须可配置，默认沿用现状（服务器本地日期）。

    硬编码 UTC 会与 `quota_engine._monthly_key`（用 `date.today()`，服务器本地日期）
    不同源 → 同一自然月出现两个不同的"月初"，额度在月初错乱重置。

    权威依据：`docs/design/architecture-pricing-p1.md` §10 时区专章
    「做成可配置，默认值 = 现状行为（服务器本地日期）」。

    **判据粒度**：只抓**月度窗口上下文**里的 UTC —— 即同一行/邻行出现
    `month` / `day=1` / `月初` / `month_start` 等月度语义。
    这样 UTC 只用于审计日志等非月度用途时不会误报
    （豁免粒度必须精确 —— 不做整文件级别的粗放豁免）。
    """
    # ① 函数名级：`_month_start_utc` 本身就是月度 + UTC 的组合，无需上下文
    offenders = []
    for m in re.finditer(r"_month_start_utc", b):
        line_start = b.rfind("\n", 0, m.start()) + 1
        line_end = b.find("\n", m.end())
        line = b[line_start:line_end if line_end > 0 else len(b)].strip()
        offenders.append(f"函数名硬编码 UTC: {line[:90]}")

    # ② 表达式级：必须落在月度语义上下文里才判红
    month_ctx = re.compile(
        r"month|day\s*=\s*1|月初|月度|month_start|period_start", re.I)
    for pat, why in [
        (r"datetime\.now\(timezone\.utc\)", "硬编码 timezone.utc"),
        (r"datetime\.utcnow\(", "硬编码 utcnow"),
        (r"utcfromtimestamp\(", "硬编码 utcfromtimestamp"),
    ]:
        for m in re.finditer(pat, b, re.I):
            line_start = b.rfind("\n", 0, m.start()) + 1
            line_end = b.find("\n", m.end())
            line = b[line_start:line_end if line_end > 0 else len(b)].strip()
            # 看这一行 + 前后两行是否有月度语义
            ctx_start = b.rfind("\n", 0, max(0, line_start - 200))
            ctx_end = b.find("\n", min(len(b), line_end + 200))
            ctx = b[ctx_start if ctx_start > 0 else 0: ctx_end if ctx_end > 0 else len(b)]
            if month_ctx.search(ctx):
                offenders.append(f"{why}（月度窗口上下文）: {line[:80]}")

    if offenders:
        return False, ("月度窗口硬编码 UTC，须与 quota_engine._monthly_key 同源"
                       "（架构 §10：可配置 + 默认沿用现状服务器本地日期）："
                       + " | ".join(offenders[:2]))
    return True, "月度窗口时区与 _monthly_key 同源 ✅"


CONTRACT = [
    ("01", "模块路径 = resource_quota.py", "", c01_module_path),
    ("02", "返回 4 元组 (allowed, usage, limit, reason)", "website", c02_four_tuple),
    ("03", "第 3 参 = plan_id（额度内部查 pricing.json）", "website", c03_plan_id_param),
    ("04", "check_seat_quota 有 exclude_owner 关键字参数", "seat", c04_exclude_owner),
    ("05", "check_publish_quota 第 4 参 = month_start(datetime)", "publish", c05_month_start_datetime),
    ("06", "check_publish_quota 第 5 参 = delta（扣减数）", "publish", c06_amount_param),
    ("07", "limit == -1 特判为「不限」【最关键】", "", c07_unlimited_minus_one),
    ("08", "单批 ≤50 拦截 + BATCH_TOO_LARGE", "", c08_batch_50),
    ("09", "reason 枚举码覆盖 QA 断言", "", c09_reason_codes),
    ("10", "role 比较用小写 'owner'", "", c10_role_lowercase),
    ("11", "delta 有默认值（QA 不传）", "", c11_no_delta_default),
    ("12", "发布计数禁用 user_id 兜底（组织计数唯一）", "", c12_no_user_id_fallback),
    ("13", "月度窗口不硬编码 UTC（同源 _monthly_key）", "", c13_no_hardcoded_utc_month),
    ("14", "总入口 check_resource_quota 也 4 元组 + delta", "", c14_unified_entrypoint),
    ("15", "单批上限按「篇数」判定（非平台数）", "", c15_batch_limit_by_article_not_platform),
    ("16", "多篇发布入口传真实篇数（delta≠1）+ 有预检", "", c16_multi_article_entrypoint_delta),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    print("═══ P1a checker 契约符合度检查 ═══\n")

    path, bsrc = extract_backend_module()
    qsrc = _read(QA_TEST)

    if path is None:
        print("❌ 未找到 backend/services/resource_quota*.py —— @backend 尚未创建实现文件")
        return 1
    if not qsrc:
        print("❌ 未找到 QA 测试文件 backend/tests/unit/test_p1a_resource_quota.py")
        return 1

    print(f"  后端实现: {path.relative_to(PROJECT_ROOT)}")
    print(f"  QA 测试  : {QA_TEST.relative_to(PROJECT_ROOT)}\n")

    calls = extract_qa_calls(qsrc)
    if args.verbose:
        print("── QA 实际调用形态 ──")
        for k, vs in calls.items():
            for v in vs:
                print(f"    {k}({v})")
        print(f"  QA 断言的 limit 值: {extract_qa_limits(qsrc)}")
        print(f"  QA 断言的 reason 码: {extract_qa_reasons(qsrc)}\n")

    sigs = {f"check_{d}_quota": (backend_signature(bsrc, f"check_{d}_quota")
                                 or backend_signature_safe(bsrc, f"check_{d}_quota"))
            for d in ("website", "seat", "publish")}

    failures = []
    for num, title, target, fn in CONTRACT:
        sig = sigs.get(f"check_{target}_quota", "") if target else ""
        ok, detail = fn(bsrc, qsrc, sig, path)
        mark = "✅" if ok else "❌"
        print(f"  {mark}  [{num}] {title}")
        if detail:
            print(f"          {detail}")
        if not ok:
            failures.append((num, title, detail))

    print()
    if failures:
        print(f"❌ {len(failures)}/{len(CONTRACT)} 项不符合契约：")
        for num, title, detail in failures:
            print(f"   [{num}] {title}")
            if detail:
                print(f"        → {detail}")
        print(f"\n  这些差异会让 QA 的 {_qa_cases_text()} fail 或整文件 skip。")
        print("  修完请复跑本脚本 + pytest backend/tests/unit/test_p1a_resource_quota.py")
        return 1

    print(f"✅ 全部 {len(CONTRACT)} 项符合契约")
    print(f"  下一步：pytest backend/tests/unit/test_p1a_resource_quota.py（应显示 collected {_qa_cases_text().replace(' 个用例',' items')}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
