"""测试用：与 FastAPI 版本无关地列出已注册路由（QA-1016 BUG-012）。

FastAPI ≥0.120 起，include_router 不再把子路由平铺进 app.routes，而是放一个
_IncludedRouter 占位，导致直接遍历 app.routes 找不到 /api/v1/... 路径。
这里合并 app.routes 中可见的路由与 OpenAPI paths，按 path 聚合 methods。
"""
from types import SimpleNamespace


def flat_routes(app):
    merged = {}
    for r in app.routes:
        path = getattr(r, "path", None)
        if path:
            merged.setdefault(path, set()).update(getattr(r, "methods", None) or ())
    for path, ops in app.openapi().get("paths", {}).items():
        merged.setdefault(path, set()).update(m.upper() for m in ops if m.lower() != "parameters")
    return [SimpleNamespace(path=p, methods=m) for p, m in merged.items()]
