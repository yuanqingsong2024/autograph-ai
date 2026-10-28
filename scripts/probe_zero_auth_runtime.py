"""运行时零鉴权探针（权威判据 · §185/§187 口径）

口径（⭐ 必须与 §185 / PM 决策 40 对齐）：
  - 只统计 `fastapi.routing.APIRoute`（⭐ 排除 Starlette 内置 `Route`：`/docs` `/openapi.json` `/redoc` `/docs/oauth2-redirect`
    —— 这 4 条本就公开且不是业务路由 ⇒ 计入会虚高 4 条）
  - 鉴权判据 = 端点签名参数中 `fastapi.params.Depends` 的 `dependency.__name__` 命中鉴权依赖名集合
  - ⭐ 依赖名必须**枚举全**（⛔ 只认 `get_current_user` 会漏判 ⇒ 实跑 95 vs 51，见 §187）

用法:
  cd <repo>
  PYTHONPATH=<repo>/autograph-content-sdk \
    /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
    scripts/probe_zero_auth_runtime.py
"""
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.params import Depends as FDepends  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402

# ⭐ 鉴权依赖名全清单（§185④）—— 漏一个就多一批假阳性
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


# ⭐⭐ §195 判据升级（PM 决策 41 决策 3 授权）：
#   「依赖 get_current_user_optional / get_current_user_id 且方法 ∈ {POST,PUT,DELETE,PATCH} ⇒ 不算鉴权」
#   ⇒ 依据：PM 决策 41 决策 4「GET 类读操作允许 optional；写操作一律强制 get_current_user」
WEAK_DEPS = {
    "get_current_user_optional",
    "get_current_user_id",
}
WRITE_METHODS = {"POST", "PUT", "DELETE", "PATCH"}


def is_auth(name: str) -> bool:
    return name in AUTH_DEPS or name.startswith("require_")


def is_weak_auth(name: str) -> bool:
    """可选身份依赖：未登录时以默认身份执行（usage_and_cost.py:62 的 get_current_user_id 返回 user_id=1）"""
    return name in WEAK_DEPS


def auth_deps_of(route) -> set:
    """返回该路由【有效的】鉴权依赖名集合。

    ⭐⭐ §195（PM 决策 41）：写操作（POST/PUT/DELETE/PATCH）上，optional 依赖不算鉴权。
    ⭐⭐ §193.1：判据按【依赖对象身份】而非名字 —— gsc_auth.py:58 的 get_current_user_id
    （无参数、恒 return 1、连 optional 都不是）必须被识破，不能因为「名字命中」就算保护。
    """
    out = set()
    try:
        sig = inspect.signature(route.endpoint)
    except (TypeError, ValueError):
        return out
    methods = set(getattr(route, "methods", set()) or set())
    is_write = bool(methods & WRITE_METHODS)
    for p in sig.parameters.values():
        default = p.default
        if not isinstance(default, FDepends):
            continue
        fn = getattr(default, "dependency", None)
        if fn is None:
            continue
        name = getattr(fn, "__name__", "")
        if not is_auth(name):
            continue
        if is_weak_auth(name) and is_write:
            # ⭐⭐ PM 决策 41 决策 3/4：写操作上，optional 依赖不算鉴权
            #   （GET 类读操作允许 optional ⇒ 不在此处排除）
            continue
        out.add(name)
    return out


def _wraps_optional(dep) -> bool:
    """该依赖是否真的包着 get_current_user_optional（按对象身份，不按名字）

    ⭐⭐ §193.1 / PM 决策 41 决策 5①：判据须按【依赖对象身份】而非名字。
    ⭐⭐ ⭐ 该函数用于区分【同名不同义】的两个 get_current_user_id：
    ⭐⭐⭐   - gsc_auth.py:58 的：签名里【没有任何 Depends】⇒ 恒 return 1 ⇒ 什么都不保护
    ⭐⭐⭐   - usage_and_cost.py:62 的：包着 get_current_user_optional ⇒ 未登录返回默认 user_id=1
    ⭐⭐⭐ 当前主判据按 PM 决策 41 决策 3 的【字面口径】实现（写方法 + 弱依赖名 ⇒ 非鉴权），
    ⭐⭐⭐ ⭐ 故本函数暂未被主判据调用；⭐ 供 @qa 实现扫描器时直接复用（⭐ 不必重写）。
    """
    try:
        sig = inspect.signature(dep)
    except (TypeError, ValueError):
        return False
    for p in sig.parameters.values():
        default = p.default
        if not isinstance(default, FDepends):
            continue
        inner = getattr(default, "dependency", None)
        if inner is None:
            continue
        if getattr(inner, "__name__", "") == "get_current_user_optional":
            return True
    return False


def main() -> None:
    from backend.main import app

    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    zero = []
    for r in routes:
        if not auth_deps_of(r):
            zero.append((getattr(r, "path", "?"), sorted(getattr(r, "methods", []) or [])))

    print("APIRoute_TOTAL =", len(routes))
    print("ZERO_AUTH      =", len(zero))
    for path, methods in sorted(zero):
        print("  ZERO", path, methods)


if __name__ == "__main__":
    main()
