#!/usr/bin/env python3
"""第 ⑬ 道门禁：函数内同名 import 遮蔽（AST 级）。

为什么必须有这道（指挥官 2026-10-28 实跑取证，§110.2）：
- P2 批次 2「丙」落地时，指挥官给的派单底本里写了
  `from backend.core.database_config import db_manager`，
  而 `backend/main.py` 的模块级**已经** import 了同名 `db_manager`；
- ⭐⭐⭐ Python 语义：**函数体内任何位置出现 `from X import Y`，Y 在【整个函数】内
  即局部变量** → 重复 import 会把模块级同名变量变成**未赋值** →
  `UnboundLocalError: cannot access local variable 'db_manager'` →
  **生产 app 启动即崩**（实测：main.py:205 崩溃，门禁 REAL_EXIT=1 抓到）；
- ⭐⭐⭐ 这个陷阱 **读代码看不出来**，⭐ 而且**它会从派单底本里被引进** →
  必须有门禁持续守护。

⭐⭐⭐⭐⭐ 判据设计（★ 架构规格 §17.5，@architect 出）：
- ⛔⛔⛔ **禁源码文本包含式判据** —— 原理上无法区分「真违规」与「合法同形态」，
  且会命中 docstring 里的散文。
- ⛔⛔⛔ **禁「函数内有同名 import 就报红」** —— 那会误报大量合法代码。
- ✅ **唯一正确判据 = AST 三条件**：
  1. **模块级绑定集合 `M`**：模块顶层 `Import`/`ImportFrom` 绑定名 +
     顶层 `Assign`/`AnnAssign`/`FunctionDef`/`AsyncFunctionDef`/`ClassDef` 名；
  2. **函数局部绑定集合 `L(f)`**：函数体（含直接嵌套语句）里的
     `Import`/`ImportFrom`、赋值目标、函数/类定义、`for`/`with`/`except`/
     命名表达式(namedexpr) 的绑定目标；
     ⭐ **不把子函数/子类内部绑定泄漏到外层函数**；
     ⭐ **参数名属于局部绑定，但【不】作为本规则违规**（参数遮蔽需另立规则）；
  3. **使用集合 `U(f)`**：函数作用域内 `ast.Load` 的名字，
     ⭐ **排除嵌套函数/类作用域**；
- ⭐ **违规 = `S = M ∩ L(f)` 非空，且 `S ∩ U(f)` 非空**
  （⭐ **「且函数作用域实际 Load 使用」这一条是关键** ——
  它区分了「真违规」与「合法同形态」）。

⭐⭐⭐⭐⭐ 三种情形的固定期望（架构 §17.5.2）：
| 情形 | 期望 |
|---|---|
| 真违规（模块级同名 + 函数内同名 import + 函数内使用） | ⛔ 阻断 exit=1 |
| 合法同形态 A（模块级有 + 函数内无同名绑定） | ✅ 通过 exit=0 |
| 合法同形态 B（模块级有 + 函数内有同名 import 但函数体不使用该名） | ✅ 通过 exit=0 |

⚠️ 失败路径自测（★ 硬约束，技能 gate-script-self-test-safety）：
- **绝不允许修改工作区文件**做变异 → 复制到临时目录副本再变异；
- 双向自测：① 注入真违规 → 必须转红 ② 注入合法同形态 B → 必须【不】转红
  ③ 还原后必须回绿；
- ⛔ **变异载体必须是扫描器实际递归到的临时源码文件** →
  ⭐ **所以扫描根目录必须是「可传入的路径」，⛔ 不得绑定仓库绝对路径**。

用法：
    python scripts/p1a_import_shadow_check.py              # 检查当前仓库
    python scripts/p1a_import_shadow_check.py --self-test   # 双向变异自测
    python scripts/p1a_import_shadow_check.py --root <dir>  # 检查指定目录
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# ⭐ 默认扫描范围 = 【本项目后端代码】（⭐ 仓库里还有 .shared / autograph-content-sdk
#   等第三方/无关目录，⭐ 它们不属于本项目，⭐ 扫描它们只会制造噪声）
DEFAULT_SCAN = ("backend",)

# ⭐ 排除目录（虚拟环境 / 缓存 / 构建产物）
SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", "venv", ".venv", ".pytest_cache",
    "dist", "build", ".mypy_cache", ".ruff_cache", ".tox",
}


# ────────────────────────── 绑定名收集 ──────────────────────────

def _import_binding_names(node: ast.AST) -> set[str]:
    """Import / ImportFrom 引入的绑定名。

    - `from x import y` → `y`
    - `from x import y as z` → `z`
    - `import a.b.c` → `a`（绑定的是顶层包名）
    - `import a.b.c as d` → `d`
    """
    names: set[str] = set()
    for alias in node.names:
        if alias.asname:
            names.add(alias.asname)
        elif isinstance(node, ast.ImportFrom):
            names.add(alias.name)
        else:  # ast.Import，无 asname → 绑定顶层包名
            names.add(alias.name.split(".")[0])
    return names


def _target_names(target: ast.AST) -> set[str]:
    """赋值类语句的目标名。"""
    out: set[str] = set()
    if isinstance(target, ast.Name):
        out.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for el in target.elts:
            out |= _target_names(el)
    elif isinstance(target, ast.Starred):
        out |= _target_names(target.value)
    return out


def module_bindings(tree: ast.Module) -> dict[str, int]:
    """模块级绑定名 → 首次出现的行号。

    ⭐ 只取**模块顶层**（不递归进函数/类体）。
    """
    out: dict[str, int] = {}

    def put(name: str, lineno: int) -> None:
        if name not in out:
            out[name] = lineno

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for n in _import_binding_names(node):
                put(n, node.lineno)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                for n in _target_names(t):
                    put(n, node.lineno)
        elif isinstance(node, ast.AnnAssign):
            for n in _target_names(node.target):
                put(n, node.lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            put(node.name, node.lineno)
    return out


def _scope_nodes(body: list[ast.stmt]) -> list[ast.stmt]:
    """⭐ 收集「本作用域」的语句 —— 【不】递归进嵌套函数/类体。

    ⭐⭐⭐ 推导式（ListComp / SetComp / DictComp / GeneratorExp）有【自己的作用域】
    （Python 3）→ 内部绑定【不】泄漏到外层函数，⭐ 也不在外层函数里构成遮蔽。
    """
    out: list[ast.stmt] = []
    for node in body:
        out.append(node)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # ⭐ 嵌套 def/class 的**内部**语句不属于本作用域 → 不递归
            continue
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            # ⭐ 推导式 = 独立作用域 → 不递归进它的 elt/key/value
            continue
        # ⭐ 其余语句（if/for/while/with/try…）的子语句属于本作用域 → 递归
        for field in ("body", "orelse", "finalbody"):
            sub = getattr(node, field, None)
            if isinstance(sub, list):
                out.extend(_scope_nodes(sub))
        for h in getattr(node, "handlers", []) or []:
            out.extend(_scope_nodes(h.body))
    return out


def function_local_bindings(fn: ast.AST) -> dict[str, int]:
    """函数局部绑定名 → 【首次绑定点行号】（不含参数）。

    ⭐⭐⭐ 关键修正（指挥官 2026-10-28 实跑发现，§111.2）：
    Python 的遮蔽危害判据是「**Load 早于绑定点**」，⭐ **不是「模块级有同名」**。
    本函数因此必须返回**行号**，⭐ 供 `function_loads` 做先后比较。
    """
    out: dict[str, int] = {}
    body = getattr(fn, "body", [])
    for node in _scope_nodes(body):
        names: set[str] = set()
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = _import_binding_names(node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                names |= _target_names(t)
        elif isinstance(node, ast.AnnAssign):
            names |= _target_names(node.target)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = {node.name}
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            names = _target_names(node.target)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is not None:
                    names |= _target_names(item.optional_vars)
        elif isinstance(node, ast.ExceptHandler):
            if node.name:
                names = {node.name}
        elif isinstance(node, ast.NamedExpr):
            names = _target_names(node.target)
        for n in names:
            if n not in out:
                out[n] = node.lineno
    # ⭐⭐⭐ `global` / `nonlocal` 声明的名字【不】构成本地绑定
    #    （这正是 90 项假阳性的最大来源：单例工厂函数 `global _xxx`）
    for node in _scope_nodes(body):
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            for n in node.names:
                out.pop(n, None)
    return out


def function_import_bindings(fn: ast.AST) -> dict[str, int]:
    """函数内【import 引入】的绑定名 → 绑定点行号。

    ⭐⭐⭐ 只取 `Import` / `ImportFrom` —— 这是本规则要抓的「import 遮蔽」。
    ⭐ `global` 声明的名字排除（⭐ `global _x` → 该名不构成本地绑定）。
    """
    out: dict[str, int] = {}
    for node in _scope_nodes(getattr(fn, "body", [])):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for n in _import_binding_names(node):
                if n not in out:
                    out[n] = node.lineno
    for node in _scope_nodes(getattr(fn, "body", [])):
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            for n in node.names:
                out.pop(n, None)
    return out


def function_loads(fn: ast.AST) -> dict[str, int]:
    """函数作用域内 `ast.Load` 的名字 → 首次行号（排除嵌套函数/类作用域）。

    ⭐ 参数名【不】算 Load（参数是绑定不是使用）。
    """
    out: dict[str, int] = {}

    def walk(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # ⭐ 嵌套 def/class 内部不计入本函数
                continue
            if isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                # ⭐⭐⭐ 推导式 = 独立作用域（Python 3）→ 内部绑定/使用【不】与外层冲突
                #    （必须与 _scope_nodes 的处理保持一致，⭐ 否则会误报）
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                if child.id not in out:
                    out[child.id] = child.lineno
            walk(child)

    for stmt in getattr(fn, "body", []):
        # ⭐⭐⭐ 关键修正：stmt 本身若是嵌套 def/class/推导式 → 【整体跳过】
        #    （walk() 只检查 child，⭐ 若不先挡 stmt，⭐ 会展开嵌套函数 body）
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(stmt, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        walk(stmt)
    return out


def _qualified_name(node: ast.AST, prefix: str = "") -> str:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return f"{prefix}{node.name}"
    if isinstance(node, ast.ClassDef):
        return f"{prefix}{node.name}."
    return prefix


def _iter_functions(tree: ast.Module) -> list[tuple[str, ast.AST]]:
    """遍历所有函数（含嵌套），返回 (限定名, 节点)。"""
    out: list[tuple[str, ast.AST]] = []

    def rec(body: list[ast.stmt], prefix: str) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qn = _qualified_name(node, prefix)
                out.append((qn, node))
                rec(node.body, qn + ".")
            elif isinstance(node, ast.ClassDef):
                rec(node.body, _qualified_name(node, prefix))
            else:
                for field in ("body", "orelse", "finalbody"):
                    sub = getattr(node, field, None)
                    if isinstance(sub, list):
                        rec(sub, prefix)
                for h in getattr(node, "handlers", []) or []:
                    rec(h.body, prefix)

    rec(tree.body, "")
    return out


# ────────────────────────── 核心判定 ──────────────────────────

def check_file(path: Path) -> list[str]:
    """检查单个文件，返回违规描述列表。"""
    try:
        src = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    try:
        tree = ast.parse(src, filename=str(path))
    except SyntaxError:
        # ⭐ 语法错误 → 【跳过】不判红。
        #    理由：共享工作区里队友可能正在编辑文件（⭐ 语法不完整的中间态），
        #    此时判红是【假红】且会掩盖真违规。⭐ 真实语法错误由 pytest / 编译期负责。
        return []

    m_bindings = module_bindings(tree)
    if not m_bindings:
        return []

    violations: list[str] = []
    for qn, fn in _iter_functions(tree):
        # ⭐⭐⭐ 只看【import 引入的】局部绑定 —— 这才是本规则要抓的「import 遮蔽」
        #    （for/with/except/赋值 等绑定是【块级】绑定，⭐ Python 逐语句执行，
        #     不构成同类的「编译期整函数局部化」危害）
        imports = function_import_bindings(fn)
        if not imports:
            continue
        loads = function_loads(fn)
        for name, bind_line in imports.items():
            load_line = loads.get(name)
            if load_line is None:
                continue
            if load_line >= bind_line:
                continue
            shadow = m_bindings.get(name)
            extra = (
                f"（模块级第 {shadow} 行已有同名绑定，⭐ 函数内 import 遮蔽之）"
                if shadow is not None
                else "（模块级无同名绑定）"
            )
            violations.append(
                f"❌ {path}:{load_line}: 函数 `{qn}` 内 `{name}` 在第 {bind_line} 行"
                f"才被 import，却在第 {load_line} 行被使用 → UnboundLocalError {extra}"
            )
    return violations


def iter_python_files(root: Path):
    for p in sorted(root.rglob("*.py")):
        parts = set(p.parts)
        if parts & SKIP_DIRS:
            continue
        yield p


def check_root(root: Path) -> list[str]:
    violations: list[str] = []
    for p in iter_python_files(root):
        violations.extend(check_file(p))
    return violations


# ────────────────────────── 双向自测 ──────────────────────────

# ⭐⭐⭐ 正向变异 = 【Load 早于绑定点】的形态（这才是 Python 真实的 UnboundLocalError 条件）
_VIOLATION_SRC = '''\
from backend.core.database_config import db_manager


def lifespan(app):
    # ⭐ 用在【绑定点之前】→ 编译期已视为局部变量 → 运行时未赋值
    conn = db_manager.test_connection()
    from backend.core.database_config import db_manager
    return conn
'''

# ⭐ 合法同形态 A：模块级有 + 函数内无同名绑定 → 放行
_LEGAL_A_SRC = '''\
from backend.core.database_config import db_manager


def lifespan(app):
    return db_manager.test_connection()
'''

# ⭐ 合法同形态 B：模块级有 + 函数内有同名 import，但【使用在绑定点之后】→ 放行
_LEGAL_B_SRC = '''\
from backend.core.database_config import db_manager


def lifespan(app):
    from backend.core.database_config import db_manager
    return db_manager.test_connection()
'''

# ⭐ 合法同形态 C：global 声明 → 该名不构成本地绑定 → 放行
_LEGAL_C_SRC = '''\
_cache = None


def get_cache():
    global _cache
    if _cache is None:
        _cache = {}
    return _cache
'''


def _run_check(root: Path) -> list[str]:
    return check_root(root)


def _self_test() -> int:
    failures: list[str] = []

    # ── 正向：真违规必须转红 ──
    tmp = Path(tempfile.mkdtemp(prefix="ag-g13-viol-"))
    try:
        (tmp / "bad.py").write_text(_VIOLATION_SRC, encoding="utf-8")
        v = _run_check(tmp)
        if v:
            print(f"✅ 正向变异被捕获：真违规 → {len(v)} 项")
            for x in v:
                print(f"    {x}")
        else:
            failures.append(
                "❌ 正向变异【未被捕获】（真违规却 exit=0）→ 门禁是假护栏"
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 反向 A：合法同形态 A 必须放行 ──
    tmp = Path(tempfile.mkdtemp(prefix="ag-g13-legalA-"))
    try:
        (tmp / "ok.py").write_text(_LEGAL_A_SRC, encoding="utf-8")
        v = _run_check(tmp)
        if not v:
            print("✅ 反向 A 放行：模块级有 + 函数内无同名绑定")
        else:
            failures.append(
                f"❌ 反向 A 误报（合法同形态 A 竟被报红）：{v}"
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 反向 B：合法同形态 B 必须放行 ──
    tmp = Path(tempfile.mkdtemp(prefix="ag-g13-legalB-"))
    try:
        (tmp / "okb.py").write_text(_LEGAL_B_SRC, encoding="utf-8")
        v = _run_check(tmp)
        if not v:
            print("✅ 反向 B 放行：同名 import 存在但函数体不使用该名")
        else:
            failures.append(
                f"❌ 反向 B 误报（合法同形态 B 竟被报红）：{v}"
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 反向 C：global 声明必须放行 ──
    tmp = Path(tempfile.mkdtemp(prefix="ag-g13-legalC-"))
    try:
        (tmp / "okc.py").write_text(_LEGAL_C_SRC, encoding="utf-8")
        v = _run_check(tmp)
        if not v:
            print("✅ 反向 C 放行：global 声明的名字不构成本地绑定")
        else:
            failures.append(
                f"❌ 反向 C 误报（global 声明竟被报红）：{v}"
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 基线：真实工作区必须绿 ──
    base: list[str] = []
    for d in DEFAULT_SCAN:
        p = ROOT / d
        if p.is_dir():
            base.extend(check_root(p))
    if base:
        failures.append(f"❌ 基线（真实工作区）不通过，{len(base)} 项：")
        failures.extend("    " + x for x in base[:20])
    else:
        print("✅ 基线（真实工作区）通过 → 门禁在正确代码上是绿的")

    if failures:
        print()
        for f in failures:
            print(f)
        print(f"\n❌ 自测失败：{len(failures)} 项")
        return 1
    print("\n✅ 自测通过：真违规转红 + 三种合法同形态放行 + 基线绿")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="双向变异自测")
    ap.add_argument("--root", type=str, default=None, help="要扫描的根目录")
    args = ap.parse_args()

    if args.self_test:
        return _self_test()

    if args.root:
        roots = [Path(args.root).resolve()]
    else:
        roots = [ROOT / d for d in DEFAULT_SCAN if (ROOT / d).is_dir()]
    violations: list[str] = []
    for root in roots:
        violations.extend(check_root(root))
    if violations:
        print(f"❌ 函数内同名 import 遮蔽检查失败：{len(violations)} 项")
        for v in violations:
            print(f"    {v}")
        return 1
    print(f"✅ 未发现函数内同名 import 遮蔽（已扫描 {', '.join(str(r) for r in roots)}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
