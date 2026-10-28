#!/usr/bin/env python3
"""
全仓路由鉴权覆盖率扫描（零鉴权路由基线检测）—— AST 判据版

用途
----
检测 `backend/routers/*.py` 里**没有任何鉴权依赖**的路由。零鉴权路由 = 任何人都能调用的
业务端点，其中涉及写操作/删除的会构成越权与「付费绕过」风险
（例如 `batch_operations.delete_items_by_type` 可删任意用户的 PublishRecord
→ 发布计数被清零 = 直接绕过付费）。

判据（§168③ / §179 / §216 —— 从「文本窗口启发式」升级为 AST 判据）
----------------------------------------------------------------------
旧版（§153 前）：`AUTH_RE` 文本正则 + `WINDOW=14` 行窗口 ⇒ 两个固有缺陷：
1. **WINDOW=14 会跨到下一个路由** ⇒ 自身无鉴权的路由因紧随其后的路由带
   `current_user` 被误判「有鉴权」（编排方 AST 实跑定位：batch_operations /
   notification / publishing / statistics / crawler_management 共 5 条真缺陷
   曾被漏检，@backend 已补测）；
2. 裸 `current_user` 子串会命中 `current_user_id` / `get_current_user_id` 等
   **并非鉴权**的标识（§179 边界确认）。

新版（AST）：逐个路由函数解析 **参数默认值里的 `Depends(...)` 调用**：
- `Depends(get_current_user)` / `Depends(get_current_user_optional)` /
  `Depends(get_current_user_id)` / `Depends(get_admin_user)` / `Depends(require_admin)`
  均命中 ⇒ 有鉴权；
- ⛔ **不看注解**：`current_user: dict = None` 死参数（删了 Depends 但名字留在签名）
  若按注解判会假绿 —— AST 只看默认值 Depends，天然把死参数判为**零鉴权**（§153
  versions.py:261 变异体必须红）。
- ⛔ **不做行窗口**：AST 天然按函数边界，杜绝跨路由污染。

⚠️ 判定口径与误判
------------------
1. **假阳性**：确实无鉴权但**本就应公开**的路由（如 `auth.py` 登录/注册、
   `share_link.py` 公开分享、`billing.py` `/plans`）⇒ 白名单机制（文件级）排除。
2. **假阴性**：router 级依赖（`APIRouter(dependencies=[...])`）或中间件间接注入
   ⇒ 本脚本不覆盖 router 级依赖（`include_router` 时注入的依赖不在函数签名里）。
   由第 ⑬a 道（双身份运行时判据）+ 运行时探针（probe_anon_reachability.py）兜底。

白名单（文件级，PM 决策 39 已裁定机制不变）
--------------------------------------------
仅 `auth.py` / `share_link.py` / `billing.py` 3 个公开文件，⛔ 无行级能力。

用法
----
    python scripts/scan_zero_auth_routes.py                # 报告（默认）
    python scripts/scan_zero_auth_routes.py --json         # 机器可读
    python scripts/scan_zero_auth_routes.py --strict       # 有零鉴权路由则退出码 1
    python scripts/scan_zero_auth_routes.py --baseline     # 与已记录基线对比，有新增则退出码 1

退出码
------
    0 = 通过（strict 模式下无零鉴权；baseline 模式下无新增）
    1 = 发现问题
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROUTERS = REPO / "backend" / "routers"

_METHODS = ("get", "post", "put", "delete", "patch")

#: 已知「本就应公开」的路由白名单（文件级）。
#: 逐条给出理由，避免变成「垃圾桶」。
PUBLIC_ROUTES: dict[str, str] = {
    "auth.py": "登录/注册/刷新令牌等公开认证端点",
    "share_link.py": "公开分享链接读取",
    "billing.py": "/plans 价格展示等公开定价端点",
}


def _router_var_names(tree: ast.Module) -> set[str]:
    """收集模块内 `X = APIRouter(...)` 的变量名（含 `router` 常规名）。"""
    names = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            callee = ast.unparse(node.value.func)
            if callee == "APIRouter" or callee.endswith(".APIRouter"):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        names.add(t.id)
    return names or {"router"}


def _is_depends_default(d) -> bool:
    """默认值是否为 Depends(...) / require_*(...) 调用（FastAPI 依赖注入点）。"""
    if isinstance(d, ast.Call):
        low = ast.unparse(d.func).lower()
        return "depends" in low or "require" in low
    return False


def _func_has_auth(node) -> bool:
    """AST 判据：参数默认值里有无 Depends(...)/require_*(...) 调用。

    ⛔ 只看默认值，不看注解 —— `current_user: dict = None` 死参数（删了 Depends
    但名字留在签名）必须判为【零鉴权】（§153 versions.py:261 变异体要红）。
    """
    n_pos = len(node.args.args) + len(node.args.posonlyargs)
    n_def = len(node.args.defaults)
    off = n_pos - n_def
    # 位置参数默认值（与 defaults 尾部对齐）
    for i, d in enumerate(node.args.defaults):
        if d is not None and 0 <= i + off < n_pos and _is_depends_default(d):
            return True
    # 关键字参数默认值（kwonlyargs 语义）
    for d in node.args.kw_defaults:
        if d is not None and _is_depends_default(d):
            return True
    return False


def scan() -> dict:
    """AST 判据扫描全仓路由鉴权覆盖。返回结构兼容旧版（--json / --baseline 不变）。"""
    files = []
    total = 0
    with_auth = 0
    for f in sorted(ROUTERS.glob("*.py")):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        rnames = _router_var_names(tree)
        n_route = 0
        n_auth = 0
        zero = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            # 收集该函数的所有路由装饰器（一函数可叠多个 @router.<method>）
            decs = []
            for dec in node.decorator_list:
                d = ast.unparse(dec)
                dot = d.find(".")
                if dot <= 0:
                    continue
                var, rest = d[:dot], d[dot + 1:]
                if var in rnames:
                    meth = rest.split("(")[0]
                    if meth in _METHODS:
                        decs.append((getattr(dec, "lineno", node.lineno), meth))
            if not decs:
                continue
            has_auth = _func_has_auth(node)
            for ln, meth in decs:  # 每条装饰器 = 一条路由（共享函数鉴权状态）
                n_route += 1
                if has_auth:
                    n_auth += 1
                else:
                    zero.append({"line": ln, "method": meth.upper(), "func": node.name})
        total += n_route
        with_auth += n_auth
        files.append(
            {
                "file": f.name,
                "routes": n_route,
                "with_auth": n_auth,
                "zero_auth": n_route - n_auth,
                "public": f.name in PUBLIC_ROUTES,
                "zero_detail": zero,
            }
        )
    return {
        "files": files,
        "total_routes": total,
        "with_auth": with_auth,
        "zero_auth": total - with_auth,
        "zero_files": [f["file"] for f in files if f["zero_auth"] and not f["public"]],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="有零鉴权路由则退出码 1")
    ap.add_argument(
        "--baseline",
        action="store_true",
        help="与已记录基线对比，有新增则退出码 1",
    )
    ap.add_argument(
        "--write-baseline",
        action="store_true",
        help="把当前扫描结果写入基线文件（用于修完路由后刷新基线）",
    )
    args = ap.parse_args()

    r = scan()

    if args.write_baseline:
        bp = REPO / "workspace" / "pricing" / "zero-auth-baseline.json"
        bp.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "total_routes": r["total_routes"],
            "with_auth": r["with_auth"],
            "zero_auth": r["zero_auth"],
            "zero_files": r["zero_files"],
            "files": r["files"],
        }
        bp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✅ 基线已更新：{bp}")
        print(f"   zero_auth = {r['zero_auth']} / total_routes = {r['total_routes']}")
        return 0

    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("═══ 全仓路由鉴权覆盖率（AST 判据）═══\n")
        print(f"{'file':<30}{'routes':>7}{'auth':>6}{'zero':>6}  note")
        for f in r["files"]:
            if not f["zero_auth"]:
                continue
            note = "公开（白名单）" if f["public"] else ""
            print(f"{f['file']:<30}{f['routes']:>7}{f['with_auth']:>6}{f['zero_auth']:>6}  {note}")
        print(
            f"\n合计 {len(r['files'])} 文件 / {r['total_routes']} 路由 / "
            f"带鉴权 {r['with_auth']} / 零鉴权 {r['zero_auth']}"
        )
        print(f"零鉴权文件（排除白名单）：{len(r['zero_files'])} → {', '.join(r['zero_files'])}")

    if args.strict and r["zero_auth"]:
        print(f"\n❌ 严格模式：{r['zero_auth']} 个零鉴权路由")
        return 1

    if args.baseline:
        bp = REPO / "workspace" / "pricing" / "zero-auth-baseline.json"
        if not bp.exists():
            print(f"\n⚠️ 基线文件不存在：{bp}")
            return 1
        base = json.loads(bp.read_text(encoding="utf-8"))
        base_map = {f["file"]: f["zero_auth"] for f in base["files"]}
        cur_map = {f["file"]: f["zero_auth"] for f in r["files"]}
        new = []
        for fn, n in cur_map.items():
            b = base_map.get(fn)
            if b is None:
                if n:
                    new.append(f"{fn}: 新增零鉴权路由 {n} 个")
            elif n > b:
                new.append(f"{fn}: 零鉴权路由从 {b} 增至 {n}（+{n - b}）")
        for fn, b in base_map.items():
            if fn not in cur_map:
                new.append(f"{fn}: 文件消失（需人工确认是否整体删除）")
        if new:
            print("\n❌ 相对基线有新增零鉴权路由：")
            for x in new:
                print("   ❌", x)
            return 1
        print(f"\n✅ 相对基线无新增零鉴权路由（当前 {r['zero_auth']} 个）")
    return 0


if __name__ == "__main__":
    sys.exit(main())