"""匿名可达性探针 v2（编排方权威产出 · §198.1）—— 运行时行为判据，修正 v1 的假阳性。

⭐⭐ v1 的两个假阳性（编排方实跑发现，第 21 次自我认错）：
  ① **404 = 路由未匹配**，不是「匿名可达」的证据
     例：`/api/{module}/order` 依赖真鉴权 `get_current_user`（无凭证应 401），
        但探针填占位符 "1" 后路径不匹配 ⇒ 404 ⇒ 被 v1 误判为「匿名可达」。
  ② **422 = 参数校验失败**（请求确实进到了路由函数，鉴权通过后才校验参数）
     ⇒ 422 反而是「进到了业务代码」的证据，不能一概排除。

⭐ 本版判据（只对 GET/HEAD，只读无副作用）：
  - **401 / 403** ⇒ 真被挡住（BLOCKED）
  - **404 / 405** ⇒ **路由未匹配** ⇒ 不计入可达（判据不可判 ⇒ 排除，但单独列出供人工看）
  - **405** 同理
  - 其余（200 / 500 / 422 / 400 …）⇒ **进到了业务代码** ⇒ ANON_REACHABLE
  ⭐ **500 特别注意**：内部错误说明请求已通过鉴权进入业务逻辑 ⇒ 可达（§198 的 gsc/connect 就是 500）

⭐⭐ **这个探针回答的问题与静态探针不同**：
  - 静态探针 `probe_zero_auth_runtime.py`：「这条路由【声明】了鉴权依赖吗」
  - 本探针：「不带任何凭证打过去，【真的】被挡住吗」
  ⇒ 静态漏报的（假依赖、弱依赖豁免）本探针能抓；本探针抓不到的写操作由静态探针 + 假依赖探针覆盖。

用法:
  cd <repo>
  PYTHONPATH=<repo>/autograph-content-sdk \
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


def fill_path(path: str) -> str:
    out = path
    for seg in path.split("/"):
        if seg.startswith("{") and seg.endswith("}"):
            out = out.replace(seg, "1")
    return out


def main() -> None:
    from fastapi.testclient import TestClient
    from backend.main import app

    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    client = TestClient(app)

    reachable = []
    blocked = []
    undetermined = []

    for r in sorted(routes, key=lambda x: getattr(x, "path", "")):
        path = getattr(r, "path", "?")
        methods = set(getattr(r, "methods", set()) or set())
        if not (methods & SAFE_METHODS):
            continue
        try:
            resp = client.request("GET", fill_path(path))
            code = resp.status_code
        except Exception as exc:
            undetermined.append({"path": path, "methods": sorted(methods), "status": "EXC",
                                 "detail": f"{type(exc).__name__}: {exc}"[:160]})
            continue
        item = {"path": path, "methods": sorted(methods), "status": code}
        if code in BLOCK_CODES:
            blocked.append(item)
        elif code in UNDETERMINED_CODES:
            undetermined.append(item)
        else:
            reachable.append(item)

    print("GET_ROUTES_PROBED =", len(reachable) + len(blocked) + len(undetermined))
    print("ANON_REACHABLE   =", len(reachable), "  ⭐ 匿名请求【没有】被 401/403 挡住")
    for it in reachable:
        print("  REACHABLE", it["path"], it["methods"], "->", it["status"])
    print("ANON_BLOCKED     =", len(blocked))
    print("UNDETERMINED     =", len(undetermined), "  ⭐ 404/405 = 路由未匹配，判据不可判")
    for it in undetermined:
        print("  UNDET", it["path"], it["methods"], "->", it["status"], it.get("detail", ""))

    path = os.environ.get("ANON_REACH_OUT")
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"reachable": reachable, "blocked": blocked, "undetermined": undetermined},
                      fh, ensure_ascii=False, indent=1)
        print("WROTE", path)


if __name__ == "__main__":
    main()
