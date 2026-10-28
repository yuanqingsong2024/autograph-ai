"""假依赖探针（编排方权威产出 · §198）—— 找出【名字命中鉴权依赖集合】但【实现不做任何身份判定】的依赖。

⭐⭐ 为什么需要这个脚本（§198 实证）：
  现有 `scripts/probe_zero_auth_runtime.py` 按【依赖名】判鉴权 ⇒ 名字命中即算保护。
  但 `backend/routers/gsc_auth.py:58` 的 `get_current_user_id()` 是**假依赖**：
      async def get_current_user_id() -> int:
          from fastapi import Request
          return 1
  ⇒ 签名里没有任何 Depends、真实代码只 `return 1` ⇒ **对任何调用者都返回 user_id=1**。
  ⇒ 探针把它判为「已保护」⇒ 4 条 GET 路由成为**假阴性**（实际匿名可通）。

⭐ 本脚本用 **AST** 取真实代码行（自动剥离 docstring 与注释）判定「是否读身份来源」，
  ⛔ 不用关键词 grep（早期版本因 docstring 里出现 "JWT" 而漏判）。

判定口径（假依赖 = 同时满足）：
  (a) 依赖名命中 AUTH_DEPS 或 require_* 前缀
  (b) 签名里【无】嵌套 Depends（即不委托给 get_current_user / get_current_user_optional）
  (c) 真实代码里【不读】任何身份来源（credential / authorization / jwt / decode / verify / api_key / current_user）

用法:
  cd <repo>
  PYTHONPATH=<repo>/autograph-content-sdk \
    /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
    scripts/probe_fake_deps.py
"""
import ast
import inspect
import json
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.params import Depends as FDepends  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402

AUTH_DEPS = {
    "get_current_user",
    "get_current_user_optional",
    "get_current_user_id",
    "get_admin_user",
    "require_admin",
    "get_current_organization",
    "get_organization_member",
    "require_role",
    "require_owner",
}

# ⭐ 身份来源关键词（对【真实代码文本】判定，docstring/注释已剥离）
ID_SOURCE_KEYS = [
    "credential",
    "authorization",
    "jwt",
    "decode",
    "verify",
    "api_key",
    "apikey",
    "current_user",
]


def _code_parts(fn):
    """返回 (真实代码文本, 所有 return 表达式列表)；失败则 (None, [])"""
    try:
        src = textwrap.dedent(inspect.getsource(fn))
        tree = ast.parse(src)
    except (OSError, TypeError, SyntaxError, IndentationError):
        return None, []
    fndef = tree.body[0]
    if not isinstance(fndef, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None, []
    body = fndef.body
    # 剥离 docstring
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    mod = ast.Module(body=body, type_ignores=[])
    try:
        code = ast.unparse(mod)
    except Exception:
        code = ""
    returns = []
    for node in ast.walk(mod):
        if isinstance(node, ast.Return) and node.value is not None:
            try:
                returns.append(ast.unparse(node.value))
            except Exception:
                pass
    return code, returns


def _has_nested_dep(fn) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    return any(isinstance(p.default, FDepends) for p in sig.parameters.values())


def _reads_identity(code: str) -> bool:
    low = code.lower()
    return any(k in low for k in ID_SOURCE_KEYS)


def main() -> None:
    from backend.main import app

    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    hits = []
    for r in routes:
        try:
            sig = inspect.signature(r.endpoint)
        except (TypeError, ValueError):
            continue
        for p in sig.parameters.values():
            fn = getattr(p.default, "dependency", None)
            if fn is None:
                continue
            name = getattr(fn, "__name__", "")
            if name not in AUTH_DEPS and not name.startswith("require_"):
                continue
            if _has_nested_dep(fn):
                continue
            code, returns = _code_parts(fn)
            if code is None:
                continue
            if _reads_identity(code):
                continue
            mod = getattr(inspect.getmodule(fn), "__file__", "?")
            hits.append(
                {
                    "path": getattr(r, "path", "?"),
                    "methods": sorted(getattr(r, "methods", []) or []),
                    "dep": name,
                    "dep_file": mod,
                    "dep_line": inspect.getsourcelines(fn)[1],
                    "dep_code": code,
                    "dep_returns": returns,
                }
            )

    fakes = {}
    for it in hits:
        fakes.setdefault((it["dep"], it["dep_file"], it["dep_line"]), it)
    protected = sorted({(it["path"], tuple(it["methods"])) for it in hits})

    print("FAKE_DEPS =", len(fakes))
    for it in fakes.values():
        loc = it["dep_file"].split("/backend/")[-1]
        print(
            f"  FAKE {it['dep']} @ {loc}:{it['dep_line']}"
            f"  returns={it['dep_returns']}"
        )
    print("FAKE_PROTECTED_ROUTES =", len(protected))
    for p, m in protected:
        print("  PROTECTED", p, list(m))

    out = {
        "fake_deps": [
            {
                "dep": v["dep"],
                "file": v["dep_file"],
                "line": v["dep_line"],
                "code": v["dep_code"],
                "returns": v["dep_returns"],
            }
            for v in fakes.values()
        ],
        "protected_routes": [{"path": p, "methods": list(m)} for p, m in protected],
    }
    path = os.environ.get("FAKE_DEPS_OUT")
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print("WROTE", path)


if __name__ == "__main__":
    main()
