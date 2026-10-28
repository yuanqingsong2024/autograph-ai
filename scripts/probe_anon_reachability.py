"""匿名可达性探针 v3（编排方权威产出 · §198.1 起）—— 运行时行为判据。

⭐⭐⭐ v3 三处升级（⭐⭐ 编排方 06:3x 实跑驱动）：
  ① ⭐⭐⭐ **白名单感知**（§222）：v2 不认白名单 ⇒ 「白名单外可达」永远不为 0 ⇒ 门禁无法断。
     ⇒ v3 输出 ANON_REACHABLE_NON_WHITELIST（⭐⭐ 既有 ANON_REACHABLE 数字【语义不变】，⭐⭐ 基线可对照）
  ② ⭐⭐⭐ **422 单列**（§220）：422 = 【参数校验失败】，⭐⭐ 不是「鉴权放行」
     ⇒ v3 单列 REACHABLE_422，⭐⭐ 并明确提示「不能据此断言业务数据可达」
  ③ ⭐⭐⭐ **带参路由覆盖缺口修复**（§210）：v2 把 `{provider_id}` 填 "1" ⇒ 记录不存在 ⇒ 404
     ⇒ 【带路径参数的路由永远不被运行时探针覆盖】⇒ v3 依次尝试多个占位值，⭐⭐ 取【第一个非 404/405】的响应
     ⇒ v3 输出 COVERAGE_GAINED（⭐⭐ 本轮新覆盖到的路由）

⭐⭐ v1/v2 的两个假阳性（编排方实跑发现，第 21 次自我认错）：
  ① **404 = 路由未匹配**，不是「匿名可达」的证据
  ② **422 = 参数校验失败**（请求确实进到了路由函数，鉴权通过后才校验参数）

⭐⭐ 本版判据（只对 GET/HEAD，只读无副作用）：
  - **401 / 403** ⇒ 真被挡住（BLOCKED）
  - **404 / 405** ⇒ **路由未匹配** ⇒ 不计入可达（判据不可判 ⇒ 排除，但单独列出供人工看）
  - 其余（200 / 500 / 422 / 400 …）⇒ **进到了业务代码** ⇒ ANON_REACHABLE
  ⭐ **500 特别注意**：内部错误说明请求已通过鉴权进入业务逻辑 ⇒ 可达（§198 的 gsc/connect 就是 500）
  ⭐⭐ **500 ≠ 守卫崩溃**：可能是 guard crash / 环境缺配置 / 凭据缺失 ⇒ 必须逐条判因（§211）

⭐⭐ **白名单口径**（PM 决策 45：白名单 = 预期公开原则）：
  - 3 个前缀：/api/v1/auth/、/api/v1/billing/、/api/v1/share/public/
  - 精确路径：/api/health、/api/v1/gsc/callback、/api/v1/templates/list
    （⭐⭐ /api/v1/templates/list = 决策 43 Q-b「公开素材目录」⇒ 返回 content_templates 全表，
      ⭐⭐ 含 template_content 正文，但属【公开素材】⇒ 登记成立）
  ⭐⭐ 白名单登记的是【路径】，⭐⭐ 不是「可以免于身份绑定」⇒ 白名单路由同样可以、且通常必须做身份绑定

用法:
  cd <repo>
  PYTHONPATH=<repo>:<repo>/autograph-content-sdk \
    /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
    scripts/probe_anon_reachability.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.routing import APIRoute  # noqa: E402

SAFE_METHODS = {"GET", "HEAD"}
BLOCK_CODES = {401, 403}
UNDETERMINED_CODES = {404, 405}

#: 白名单前缀（公开原则，PM 决策 45）
WHITELIST_PREFIXES = (
    "/api/v1/auth/",
    "/api/v1/billing/",
    "/api/v1/share/public/",
)

#: 白名单精确路径（公开原则，PM 决策 45 + 决策 43 Q-b）
WHITELIST_EXACT = (
    "/api/health",
    "/api/v1/gsc/callback",
    "/api/v1/templates/list",
)

#: ⭐⭐ 带参路由的占位符候选值（⭐⭐ v3 新增 ⇒ 修 §210 覆盖缺口）
#: ⭐⭐ 依次尝试，⭐⭐ 取【第一个非 404/405】的响应；⭐⭐ 全是 404/405 ⇒ 判据不可判
PLACEHOLDER_VALUES = ("1", "999999999", "test-probe-slug")


def is_whitelisted(path: str) -> bool:
    """⭐⭐ 路径是否在白名单（公开原则）。"""
    if path in WHITELIST_EXACT:
        return True
    return any(path.startswith(p) for p in WHITELIST_PREFIXES)


def fill_paths(path: str):
    """⭐⭐ 返回该路径的多个候选填充值（⭐⭐ 无路径参数 ⇒ 只返回原路径）。"""
    segs = [s for s in path.split("/") if s.startswith("{") and s.endswith("}")]
    if not segs:
        return [path]
    outs = []
    for val in PLACEHOLDER_VALUES:
        out = path
        for s in segs:
            out = out.replace(s, val)
        outs.append(out)
    return outs


def probe_route(client, path: str):
    """⭐⭐ 依次尝试多个占位值 ⇒ 返回 (status, used_path, detail)。"""
    last = None
    for cand in fill_paths(path):
        try:
            resp = client.request("GET", cand)
            code = resp.status_code
        except Exception as exc:
            last = (None, cand, f"{type(exc).__name__}: {exc}"[:160])
            continue
        if code not in UNDETERMINED_CODES:
            return (code, cand, "")
        last = (code, cand, "")
    return last if last else (None, path, "")


def main() -> None:
    from fastapi.testclient import TestClient
    from backend.main import app

    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    client = TestClient(app)

    reachable = []
    reachable_422 = []
    reachable_non_wl = []
    blocked = []
    undetermined = []
    coverage_gained = []

    for r in sorted(routes, key=lambda x: getattr(x, "path", "")):
        path = getattr(r, "path", "?")
        methods = set(getattr(r, "methods", set()) or set())
        if not (methods & SAFE_METHODS):
            continue
        code, used_path, detail = probe_route(client, path)
        if code is None:
            undetermined.append({"path": path, "methods": sorted(methods), "status": "EXC",
                                "detail": detail})
            continue
        item = {"path": path, "methods": sorted(methods), "status": code}
        if code in BLOCK_CODES:
            blocked.append(item)
        elif code in UNDETERMINED_CODES:
            item["tried"] = used_path
            undetermined.append(item)
        else:
            reachable.append(item)
            if code == 422:
                reachable_422.append(item)
            if not is_whitelisted(path):
                reachable_non_wl.append(item)
            # ⭐⭐ v3 覆盖缺口修复的证据：⭐⭐ 若多占位值里有一个命中了非 404 ⇒ 记为新覆盖
            if used_path != path:
                coverage_gained.append(item)

    print("GET_ROUTES_PROBED =", len(reachable) + len(blocked) + len(undetermined))
    print("ANON_REACHABLE   =", len(reachable), "  ⭐ 匿名请求【没有】被 401/403 挡住")
    for it in reachable:
        print("  REACHABLE", it["path"], it["methods"], "->", it["status"])
    print("ANON_BLOCKED     =", len(blocked))
    print("UNDETERMINED     =", len(undetermined), "  ⭐ 404/405 = 路由未匹配，判据不可判")
    for it in undetermined:
        print("  UNDET", it["path"], it["methods"], "->", it["status"], it.get("detail", ""))
    print()
    print("ANON_REACHABLE_422 =", len(reachable_422),
          "  ⭐⭐ 422 = 参数校验失败（进到了路由但参数没过）⇒ 不能据此断言业务数据可达")
    for it in reachable_422:
        print("  REACH422", it["path"], it["methods"], "->", it["status"])
    print()
    print("ANON_REACHABLE_NON_WHITELIST =", len(reachable_non_wl),
          "  ⭐⭐⭐ 白名单外可达 ⇒ ⭐⭐ 这是【真·安全待处置】的候选集")
    for it in reachable_non_wl:
        print("  NONWL", it["path"], it["methods"], "->", it["status"])
    print()
    print("COVERAGE_GAINED =", len(coverage_gained),
          "  ⭐⭐ v3 多占位值 ⇒ 带参路由首次被覆盖（⭐⭐ §210 覆盖缺口）")
    for it in coverage_gained:
        print("  GAINED", it["path"], it["methods"], "->", it["status"])

    path = os.environ.get("ANON_REACH_OUT")
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"reachable": reachable,
                       "reachable_422": reachable_422,
                       "reachable_non_whitelist": reachable_non_wl,
                       "blocked": blocked,
                       "undetermined": undetermined,
                       "coverage_gained": coverage_gained},
                      fh, ensure_ascii=False, indent=1)
        print("WROTE", path)


if __name__ == "__main__":
    main()
