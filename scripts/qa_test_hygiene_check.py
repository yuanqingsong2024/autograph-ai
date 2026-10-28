#!/usr/bin/env python3
"""
测试卫生门禁：检测会导致**随机红（flaky）**的三类测试基础设施缺陷

为什么需要
----------
P1a 曾出现「连跑 3 次全量，第 3 次随机红」的故障。根因不是业务代码，而是**测试种子数据**：

1. **非唯一 id 生成器** —— 用 time.timestamp() 取模当 id
   → 同一毫秒内多个用例必撞同一 id；且约每 1000 秒回绕 → 长时间跑必然撞回旧 id
2. **INSERT OR IGNORE + 共享 id** —— id 冲突时**静默沿用旧行**
   → 用例读到上一次的种子（如 plan 从 agency 变成 pro）→ 断言随机红
3. **id 段跨文件冲突** —— 两个测试文件用同一段种子 id → 互相污染

这三类缺陷的共同特征：**不改变退出码逻辑，只让结果与执行顺序/时刻相关**。
因此常规测试跑一遍是绿的，**必须用机械检测**才能发现。

本门禁检查
----------
对 backend/tests/ 下所有 Python 文件：

[1] 不得用时间戳/随机数当**种子数据主键**
[2] 种子数据 id 段不得与全仓其他文件冲突
[3] 出现 INSERT OR IGNORE 就必须声明独占 id 段
[4] 测试文件不得在 sys.path.insert 里硬编码**主仓绝对路径**
[5] 前端配置不得出现"配置双源"（P0.5 第 7 项）：vite/vitest 两个 config
    都必须引用共享常量 components.config.mjs，禁止内联 `Components({ ... })`
    （判据精确 pattern：只匹配 Components({ 内联实参形态，AutoImport 不算）

用法
----
    python scripts/qa_test_hygiene_check.py
    python scripts/qa_test_hygiene_check.py --verbose
    python scripts/qa_test_hygiene_check.py --frontend-dir /tmp/xxx  # 变异自测指向副本

退出码
------
    0 = 通过
    1 = 发现卫生问题（阻断）
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TESTS = REPO / "backend" / "tests"

#: 形如 900_000_001 / 900000001 的高段 id 常量（种子数据专用段）
ID_SEGMENT_RE = re.compile(r"\b(\d{1,3}(?:_\d{3})+|\d{9,12})\b")

#: 已知「主仓绝对路径」—— 出现即硬编码（worktree 跑测试时会把主仓代码插到 sys.path 最前）
MAIN_REPO_ABS = "/Volumes/software/new-code/autograph.ai"

TIMESTAMP_CALLS = ("timestamp(", "time.time(", "time.monotonic(")


def _iter_test_files():
    if not TESTS.exists():
        return
    for f in sorted(TESTS.rglob("*.py")):
        if "__pycache__" in f.parts:
            continue
        yield f


def _has_timestamp_id_generator(src):
    """找「用时间戳当 id」的函数。

    判据：函数名含 id（非 test_ 开头）、函数体出现 timestamp()/time.time()、
    且函数体内出现 id 类变量名。显式用 itertools.count 的排除（那是正确写法）。
    """
    hits = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return hits
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        fname = node.name.lower()
        if "id" not in fname or fname.startswith("test"):
            continue
        body_src = ast.get_source_segment(src, node) or ""
        if not any(c in body_src for c in TIMESTAMP_CALLS):
            continue
        # 函数名含 id 即视为 id 生成器候选；函数体内出现 id 类变量名亦然
        # （注意：`_next_org_id` 函数体里**没有** org_id 字面量，只有函数名含 ——
        #  早期版本用「函数体内必须出现 id 变量名」判据，漏掉了真实根因）
        name_looks_like_id_gen = bool(re.search(r"(_id|id_|_ids|ids)\b", fname))
        body_mentions_id = bool(re.search(r"\b(org_id|user_id|org_user_id|content_id|record_id)\b", body_src))
        if not (name_looks_like_id_gen or body_mentions_id):
            continue
        if "itertools.count" in body_src:
            continue
        hits.append((node.name, node.lineno))
    return hits


def _id_segments(src):
    """收集文件里形如 900_000_001 的高段 id 常量（种子数据专用段）。

    ⭐ **只认「实际代码里出现的 id 段」，不认注释与 docstring 里的**（2026-10-28 修）。
    为什么：真实案例 —— 测试文件在注释里写「独占段 997_500_001 起（与 r2 999_000_001、
    bo 997_300_001 区隔）」，本意是**声明自己不用**那些段；但文本扫描把这句声明
    里的 999_000_001 / 997_300_001 当成"本文件使用了这些段" → 误报跨文件撞车。
    → 假红会让门禁被忽略（这正是本门禁要防的失败模式），必须精确。

    实现：走 AST，只取**代码节点**里的数字/字符串常量，并排除 docstring
    （注释根本不在 AST 里 → 自动排除）。AST 解析失败 → 返回空集（宁可漏报不可误报）。
    """
    out = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out

    # 收集 docstring 节点（模块/类/函数的第一个字符串表达式）→ 排除
    doc_nodes = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None)
        if not body:
            continue
        first = body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            doc_nodes.add(id(first.value))

    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant):
            continue
        if id(node) in doc_nodes:
            continue
        val = node.value
        if isinstance(val, bool):
            continue
        if isinstance(val, int):
            # 9~12 位整数 = 高段种子 id（对应 997_500_000 写法）
            if 10**8 <= val < 10**12:
                out.add(str(val))
        elif isinstance(val, str):
            # 字符串里的 id 段（SQL 字面量等）仍需检测
            for m in ID_SEGMENT_RE.finditer(val):
                norm = m.group(1).replace("_", "")
                if len(norm) >= 9:
                    out.add(norm)
    return out


def _is_detector_file(src):
    """判断该文件是否是「禁止某种写法的检测器」。

    判据：文件里所有含 `INSERT OR IGNORE` 的字符串常量，**都**出现在 `re.compile(...)`
    的参数里（即作为**被检测的模式**），而没有任何一处是 `execute_update(...)` 的实参。
    → 这种文件里的 `INSERT OR IGNORE` 是「检测目标字面量」，不是「实际执行的 SQL」→ 误报。

    例：test_qa_r4_sql_portability.py 的 PATTERN 正则就是禁止 INSERT OR IGNORE 的检测器。
    """
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False

    # 收集「实际执行 SQL」的字符串：作为 execute_update/execute_query 实参的常量
    executed = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            fname = getattr(fn, "attr", None) or getattr(fn, "id", None)
            if fname and fname.startswith("execute"):
                for arg in list(node.args) + [kw.value for kw in node.keywords]:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        executed.add(id(arg))

    # 收集所有含关键字的字符串常量
    keyword = re.compile(r"INSERT\s+OR\s+IGNORE", re.IGNORECASE)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if keyword.search(node.value) and id(node) not in executed:
                continue
            if keyword.search(node.value) and id(node) in executed:
                return False  # 有实际执行的 → 不是检测器
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument(
        "--frontend-dir",
        default=None,
        help="前端目录（默认 REPO/frontend）。变异自测时指向临时副本。",
    )
    args = ap.parse_args()
    frontend_dir = Path(args.frontend_dir) if args.frontend_dir else REPO / "frontend"

    problems = []
    seg_owner = {}

    # [5] 前端配置双源（P0.5 第 7 项 · @orchestrator §132 派单）
    # 根因：同一份组件选项事实存在两个来源 → 必然漂移（历史实证：vitest 缺 3 选项
    # → 重新生成扁平别名 components.d.ts → 覆盖构建产物 → 反复 diff 污染）。
    # @frontend e47a3879 已抽 frontend/components.config.mjs 为单一事实源。
    # 判据（精确 pattern，防假护栏）：
    #   ① 内联 `Components({` 必须 0 命中 —— 内联实参 = 双源复发信号。
    #      ⚠️ 只匹配 `Components({` 形态：`Components(sharedComponentsOptions)` 是引用
    #      共享常量（合法）；`AutoImport({...})` 内的 ElementPlusResolver 属另一插件
    #      （正常，非双源）→ 不误伤。
    #   ② 每个配置文件必须恰好 1 行引用 components.config（vite=1 且 vitest=1）。
    FE_CONFIG_FILES = ("vite.config.mjs", "vitest.config.mts")
    for fname in FE_CONFIG_FILES:
        fe_path = frontend_dir / fname
        if not fe_path.exists():
            problems.append("[5] 前端配置文件缺失：%s（双源判据无法判定）" % fe_path)
            continue
        try:
            text = fe_path.read_text(encoding="utf-8")
        except OSError as exc:
            problems.append("[5] 无法读取前端配置 %s：%s" % (fe_path, exc))
            continue
        fe_rel = fe_path.relative_to(frontend_dir)
        # 判据①：内联 Components({ 必须 0 命中
        if re.search(r"Components\(\{", text):
            problems.append(
                "[5] %s 出现内联 Components({ ... }) —— 组件选项存在第二来源，"
                "应改为引用共享常量 Components(sharedComponentsOptions)（§132）" % fe_rel
            )
        # 判据②：components.config 引用必须恰好 1 行
        ref_lines = sum(1 for ln in text.splitlines() if "components.config" in ln)
        if ref_lines != 1:
            problems.append(
                "[5] %s 引用 components.config %d 行（期望恰好 1 —— 单一事实源）" % (fe_rel, ref_lines)
            )

    for f in _iter_test_files():
        try:
            src = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = f.relative_to(REPO)

        # [1] 时间戳 id 生成器
        for fn, lineno in _has_timestamp_id_generator(src):
            problems.append(
                "[1] %s:%d 函数 `%s` 用时间戳生成 id → 必然概率撞车（改用独占段 + 单调计数器）" % (rel, lineno, fn)
            )

        # [4] 硬编码主仓绝对路径
        # 只有「把主仓路径插进 sys.path」才是缺陷；
        # 「把主仓路径写成常量用于**检测**它」是正确写法（conftest.py 的兜底断言）→ 不报；
        # 注释里的**示例代码**（教学说明）→ 不报。
        for i, raw in enumerate(src.splitlines(), 1):
            line = raw.strip()
            if MAIN_REPO_ABS not in line:
                continue
            if line.startswith("#"):
                continue  # 注释里的示例/说明，不是可执行代码
            if re.search(r"sys\.path\.(insert|append)\s*\(", line):
                problems.append(
                    "[4] %s:%d sys.path 硬编码主仓绝对路径 → 会把主仓代码解析到 worktree 之外" % (rel, i)
                )
            elif re.search(r"sys\.path\.(insert|append)\s*\(\s*0\s*,\s*_MAIN_REPO", line):
                problems.append(
                    "[4] %s:%d sys.path 插入了主仓路径常量 → 会把主仓代码解析到 worktree 之外" % (rel, i)
                )

        # [3] INSERT OR IGNORE + 独占段声明
        # 只看**实际执行的 SQL**，不看「检测器」文件里的正则/字符串常量
        # （test_qa_r4_sql_portability.py 本身就是禁止 INSERT OR IGNORE 的检测器，
        #   它的 PATTERN 正则里含该字面量 → 属误报）
        if re.search(r"INSERT\s+OR\s+IGNORE", src, re.IGNORECASE) and not _is_detector_file(src):
            has_own_segment = bool(re.search(r"独占", src))
            if not has_own_segment:
                problems.append(
                    "[3] %s 使用 INSERT OR IGNORE 但未声明独占 id 段 → id 冲突时会静默沿用旧行（随机红根因）" % rel
                )

        for s in _id_segments(src):
            seg_owner.setdefault(s, []).append(str(rel))

    # [2] id 段跨文件冲突
    for seg, owners in seg_owner.items():
        uniq = sorted(set(owners))
        if len(uniq) > 1:
            problems.append("[2] id 段 %s 被多个测试文件使用 → 跨文件撞车：%s" % (seg, ", ".join(uniq)))

    print("═══ 测试卫生门禁（随机红根因检测 + 前端配置双源）═══\n")
    print("扫描目录：%s" % TESTS.relative_to(REPO))
    print("检查项：[1] 时间戳 id 生成器  [2] id 段跨文件冲突  [3] INSERT OR IGNORE 缺独占段"
          "  [4] sys.path 硬编码主仓路径  [5] 前端配置双源\n")
    if problems:
        for p in problems:
            print("  ❌ %s" % p)
        print("\n❌ 发现 %d 项卫生问题" % len(problems))
        return 1
    print("✅ 卫生检查通过 —— 无时间戳 id 生成器 / 无 id 段冲突 / 无静默沿用旧行 / "
          "无硬编码主仓路径 / 前端配置单源")
    return 0


if __name__ == "__main__":
    sys.exit(main())
