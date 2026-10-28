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


def is_auth(name: str) -> bool:
    return name in AUTH_DEPS or name.startswith("require_")


def auth_deps_of(route) -> set:
    out = set()
    try:
        sig = inspect.signature(route.endpoint)
    except (TypeError, ValueError):
        return out
    for p in sig.parameters.values():
        default = p.default
        if not isinstance(default, FDepends):
            continue
        fn = getattr(default, "dependency", None)
        if fn is None:
            continue
        name = getattr(fn, "__name__", "")
        if is_auth(name):
            out.add(name)
    return out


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
