"""匿名可达性探针 v5（编排方权威产出 · §198.1 起）—— 运行时行为判据。

⭐⭐⭐⭐ v5 升级（⭐⭐ PM 决策 51 裁 1 / §229）：⭐⭐⭐⭐ 加【结构性守卫依赖判据】GUARD_DEP_VIOLATION
  ⭐⭐ 决策 51 裁 1 = 门禁断言形态从「C1_GUARD_CRASH == 0（文案分类）」改为
  ⭐⭐⭐⭐ 「GUARD_DEP_VIOLATION == 0（结构性，不靠文案匹配）」＋ 500 三分降为【监控清单】
  ⭐⭐ 判据原理（⭐⭐ §228 最小复现 + §229 真实历史版本复现，两次独立确认）：
      守卫依赖对象若是【staticmethod / classmethod 描述符】⇒ 描述符未绑定
      ⇒ FastAPI 视为同步 callable ⇒ coroutine 未 await ⇒ 500
  ⭐⭐⭐⭐ 该判据【结构性】：⭐⭐ 不依赖响应文案、⭐⭐ 不依赖状态码、⭐⭐ 静态可判
  ⭐⭐⭐⭐ 且已实测鉴别力：⭐⭐ 修复形态 0 违例 / ⭐⭐ 历史缺陷形态 4 违例（报红 ✅）
  ⭐⭐⭐⭐ ⭐⭐ 注意：⭐⭐ 判据必须限定【鉴权守卫】节点 —— ⭐⭐ 否则同步依赖（get_db 等）会大量误报

⭐⭐⭐⭐ v4 升级（⭐⭐ PM 决策 50 裁 1 / §227）：⭐⭐ 500 的 C1/C2 分类
  ⭐⭐ v3 只报「500 = 可达」，⭐⭐ 但 500 有【三种成因】（§211）：
      ① C1 守卫崩溃（guard crash）    ⇒ 真·安全缺陷 ⇒ 门禁必须阻断
      ② C2 环境缺配置（如缺 OAuth credentials）⇒ ⭐⭐ 不是安全缺陷
      ③ C3 用户凭据缺失                  ⇒ ⭐⭐ 不是安全缺陷（正常业务状态）
  ⭐⭐ v4 读 500 响应的【message / detail】文本，⭐⭐ 命中
      scripts/known_benign_500_messages.txt（独立关键词清单）⇒ 归 C2_BENIGN
      ⇒ 其余 500 ⇒ 归 C1_GUARD_CRASH
  ⭐⭐ 新输出：C1_GUARD_CRASH（⭐⭐ 门禁断言 == 0）/ C2_BENIGN（⭐⭐ 列出、不断言）/ C3_USER_CRED_MISSING（⭐⭐ 列出、不断言）
  ⭐⭐⭐ 「配置类清单」独立成文件 ⇒ 改词不需要改脚本；⭐⭐ 门禁须校验该文件【非空】（⭐⭐ 空 ⇒ 分类失效 ⇒ 假红）
  ⭐⭐⭐ 「C2 分类」是【文案匹配】⇒ 天然脆弱 ⇒ ⭐⭐ 因此 PM 决策 50 同时要求
      「C2/C3 进监控清单（列出、不断言）」⇒ ⭐⭐ 文案改字漏判时，⭐⭐ C1 断言仍会正确变红

⭐⭐⭐ v3 三处升级（⭐⭐ 编排方 06:3x 实跑驱动）：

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

#: ⭐⭐⭐ v4：500「配置类」关键词清单文件（⭐⭐ PM 决策 50 裁 1：独立文件维护，⭐⭐ 由 @qa 维护）
BENIGN_500_KEYWORDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "known_benign_500_messages.txt")

#: ⭐⭐⭐⭐ v5：鉴权守卫节点名集合（⭐⭐ 决策 51 裁 1 结构性判据的适用范围）
#: ⭐⭐ 只对【这些】节点及其直接子依赖做描述符检查 ⇒ ⭐⭐ 避免同步依赖（get_db 等）误报
GUARD_DEP_NAMES = frozenset({
    "get_current_user",
    "get_admin_user",
    "require_admin",
    "get_current_organization",
    "get_organization_member",
    "require_role",
    "require_owner",
})

#: ⭐⭐ v5：需要判定「是不是描述符」的依赖对象类型（⭐⭐ ★★ 精确条件 ★★）
#: ⭐⭐ 同类内定义的 staticmethod / classmethod ⇒ 未绑定 ⇒ coroutine 未 await ⇒ 500
DESCRIPTOR_TYPES = (staticmethod, classmethod)

#: ⭐⭐ 带参路由的占位符候选值（⭐⭐ v3 新增 ⇒ 修 §210 覆盖缺口）
#: ⭐⭐ 依次尝试，⭐⭐ 取【第一个非 404/405】的响应；⭐⭐ 全是 404/405 ⇒ 判据不可判
PLACEHOLDER_VALUES = ("1", "999999999", "test-probe-slug")


def resp_json(text):
    """⭐⭐ 解析响应体为 JSON（⭐⭐ 失败则原样返回字符串）。"""
    try:
        return json.loads(text)
    except Exception:
        return text


def load_benign_500_keywords():
    """⭐⭐ 读取「配置类 500」关键词清单。

    ⭐⭐ 清单为【空】⇒ 分类失效 ⇒ 所有 500 都进 C1_GUARD_CRASH ⇒ 门禁假红
    ⇒ ⭐⭐⭐ 因此本函数返回 (keywords, loaded) —— ⭐⭐ loaded=False 必须被调用方显式处理。
    """
    try:
        with open(BENIGN_500_KEYWORDS_FILE, "r", encoding="utf-8") as fh:
            kws = [ln.strip() for ln in fh
                   if ln.strip() and not ln.strip().startswith("#")]
    except OSError:
        return [], False
    return kws, True


def classify_500(text: str, keywords):
    """⭐⭐ 500 响应体分类（⭐⭐ PM 决策 50 裁 1 + §213 判据级精化）。

    返回 "C1_GUARD_CRASH"（真·守卫崩溃）/ "C2_BENIGN"（环境缺配置）。
    ⭐⭐⭐ §213：coroutine 未 await 是【判据级】的 C1 正向信号 ——
      响应体含 "'coroutine' object has no attribute ..." ⇒ 100% 是
      class-body 静态方法描述符缺陷（守卫崩溃），无需 dump 堆栈即可判因，
      且【优先于】关键词清单匹配（不能因为文案里同时有配置字样就误归 C2）。
    默认保守：未命中配置清单 ⇒ 归 C1（宁可假红不可假绿）。
    """
    low = (text or "").lower()
    if "coroutine" in low and "has no attribute" in low:
        return "C1_GUARD_CRASH"
    for kw in keywords:
        if kw.lower() in low:
            return "C2_BENIGN"
    return "C1_GUARD_CRASH"


def extract_500_text(payload) -> str:
    """⭐⭐ 从 500 响应 JSON 里抽出【message / detail】文本（⭐⭐ 不含 URL 等其它字段）。"""
    parts = []
    if isinstance(payload, dict):
        for key in ("message", "detail", "msg", "error"):
            val = payload.get(key)
            if isinstance(val, str):
                parts.append(val)
            elif isinstance(val, (list, dict)):
                parts.append(json.dumps(val, ensure_ascii=False))
    elif isinstance(payload, str):
        parts.append(payload)
    return " ".join(parts)


def _dep_name(call):
    """⭐⭐ 取依赖对象的名字（函数 / 描述符 / 实例 都能取到可读名）。"""
    return getattr(call, "__name__", None) or type(call).__name__


def _is_descriptor(call) -> bool:
    """⭐⭐ 该依赖对象是否是【未绑定的描述符】（staticmethod / classmethod）。"""
    return type(call) in DESCRIPTOR_TYPES


def scan_guard_dep_violations(app):
    """⭐⭐⭐⭐ v5：结构性【守卫依赖对象身份】扫描（⭐⭐ PM 决策 51 裁 1）。

    ⭐⭐⭐⭐ 判据：⭐⭐ 鉴权守卫节点（或其直接子依赖）若是【未绑定的 staticmethod/classmethod
    ⭐⭐ 描述符】⇒ FastAPI 视为同步 callable ⇒ coroutine 未 await ⇒ HTTP 500
    ⭐⭐⭐⭐ ⇒ 这是【结构性】判据：⭐⭐ 不靠响应文案、不靠状态码

    ⭐⭐ 返回 (violations, guards_seen)：
      violations  = [{"route","kind","guard","dep","repr"}]  ⭐⭐ 门禁断言 == 0
      guards_seen = 实际扫到的守卫名集合（⭐⭐ 用于确认判据【有覆盖面】，⭐⭐ 不是空扫）
    """
    from fastapi.routing import APIRoute

    violations = []
    guards_seen = set()

    def walk(node, route):
        name = _dep_name(node.call)
        if name in GUARD_DEP_NAMES or name.startswith("require_"):
            guards_seen.add(name)
            if _is_descriptor(node.call):
                violations.append({
                    "route": route, "kind": "GUARD_IS_DESCRIPTOR",
                    "guard": name, "dep": name, "repr": repr(node.call)[:200],
                })
            for child in node.dependencies:
                if _is_descriptor(child.call):
                    violations.append({
                        "route": route, "kind": "DEP_IS_DESCRIPTOR",
                        "guard": name, "dep": _dep_name(child.call),
                        "repr": repr(child.call)[:200],
                    })
        for child in node.dependencies:
            walk(child, route)

    for r in app.routes:
        if isinstance(r, APIRoute):
            walk(r.dependant, getattr(r, "path", "?"))
    return violations, sorted(guards_seen)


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


def _resp_text(resp):
    """⭐⭐ 尝试取响应体文本（⭐⭐ 失败不抛异常）。"""
    try:
        return resp.text[:600]
    except Exception:
        return ""


def probe_route(client, path: str):
    """⭐⭐ 依次尝试多个占位值 ⇒ 返回 (status, used_path, detail, body_text)。"""
    last = None
    for cand in fill_paths(path):
        try:
            resp = client.request("GET", cand)
            code = resp.status_code
        except Exception as exc:
            last = (None, cand, f"{type(exc).__name__}: {exc}"[:160])
            continue
        if code not in UNDETERMINED_CODES:
            return (code, cand, "", _resp_text(resp))
        last = (code, cand, "", "")
    return last if last else (None, path, "", "")


def main() -> None:
    from fastapi.testclient import TestClient
    from backend.main import app

    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    client = TestClient(app)

    # ⭐⭐⭐⭐ v5：结构性守卫依赖判据（⭐⭐ 决策 51 裁 1：门禁断言形态）
    guard_violations, guards_seen = scan_guard_dep_violations(app)

    keywords, kw_loaded = load_benign_500_keywords()
    if not kw_loaded:
        print("⛔ BENIGN_500_KEYWORDS_FILE 读取失败 ⇒ 500 分类失效（所有 500 会进 C1）"
              f"  file={BENIGN_500_KEYWORDS_FILE}")
    elif not keywords:
        print("⛔ BENIGN_500_KEYWORDS_FILE 为空 ⇒ 500 分类失效（所有 500 会进 C1）"
              f"  file={BENIGN_500_KEYWORDS_FILE}")

    reachable = []
    reachable_422 = []
    reachable_non_wl = []
    blocked = []
    undetermined = []
    coverage_gained = []
    c1_guard_crash = []
    c2_benign = []
    c3_user_cred_missing = []

    for r in sorted(routes, key=lambda x: getattr(x, "path", "")):
        path = getattr(r, "path", "?")
        methods = set(getattr(r, "methods", set()) or set())
        if not (methods & SAFE_METHODS):
            continue
        code, used_path, detail, body = probe_route(client, path)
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
            if code >= 500:
                # ⭐⭐⭐ v4：500 三分（C1 守卫崩溃 / C2 环境缺配置 / C3 用户凭据缺失）
                payload = resp_json(body) if body else ""
                text = extract_500_text(payload)
                kind = classify_500(text, keywords)
                item["kind"] = kind
                item["detail_text"] = text[:240]
                if kind == "C2_BENIGN":
                    c2_benign.append(item)
                else:
                    # ⭐⭐ C3 = 【用户级凭据缺失】：文案提到用户自己的凭据/授权缺失
                    low = text.lower()
                    if any(k in low for k in ("请先连接", "未连接", "尚未授权", "缺少授权",
                                              "请先授权", "not connected", "no credentials for user")):
                        kind = "C3_USER_CRED_MISSING"
                        item["kind"] = kind
                        c3_user_cred_missing.append(item)
                    else:
                        c1_guard_crash.append(item)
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
    reachable_whitelisted = [it for it in reachable if is_whitelisted(it["path"])]
    anon_read_2xx = [it for it in reachable if 200 <= int(it["status"]) < 300]
    anon_guard_500 = [it for it in reachable if int(it["status"]) == 500]
    anon_in_business = [it for it in reachable if int(it["status"]) in {400, 422}]
    print("RUNTIME_WHITELISTED =", len(reachable_whitelisted),
          "  ⭐ 白名单内匿名可达（公开允许，排除出待处置）")
    print("ANON_READ_2XX =", len([it for it in anon_read_2xx if not is_whitelisted(it["path"])]),
          "  ⭐⭐ 白名单外 2xx 匿名可读")
    print("ANON_GUARD_500 =", len([it for it in anon_guard_500 if not is_whitelisted(it["path"])]),
          "  ⭐⭐ 白名单外守卫崩溃")
    print("ANON_IN_BUSINESS =", len([it for it in anon_in_business if not is_whitelisted(it["path"])]),
          "  ⭐ 白名单外进入业务（400/422）")
    print("ANON_REACHABLE_NON_WHITELIST =", len(reachable_non_wl),
          "  ⭐⭐⭐ 白名单外可达 ⇒ ⭐⭐ 这是【真·安全待处置】的候选集")
    for it in reachable_non_wl:
        print("  NONWL", it["path"], it["methods"], "->", it["status"])
    print("⭐⭐⭐ 500 三分分类（⭐⭐ PM 决策 50 裁 1）")
    print("C1_GUARD_CRASH =", len(c1_guard_crash),
          "  ⭐⭐⭐ 守卫崩溃（真·安全缺陷）⇒ 门禁断言 == 0")
    for it in c1_guard_crash:
        print("  C1", it["path"], it["methods"], "->", it["status"], "|", it.get("detail_text", ""))
    print("C2_BENIGN =", len(c2_benign),
          "  ⭐⭐ 环境缺配置（不是安全缺陷）⇒ 列出、不断言")
    for it in c2_benign:
        print("  C2", it["path"], it["methods"], "->", it["status"], "|", it.get("detail_text", ""))
    print("C3_USER_CRED_MISSING =", len(c3_user_cred_missing),
          "  ⭐⭐ 用户凭据缺失（正常业务状态）⇒ 列出、不断言")
    for it in c3_user_cred_missing:
        print("  C3", it["path"], it["methods"], "->", it["status"], "|", it.get("detail_text", ""))
    print("BENIGN_500_KEYWORDS_LOADED =", kw_loaded,
          "  ⭐⭐ 清单是否成功加载（False ⇒ 分类失效 ⇒ 门禁会假红）")
    print()
    print("⭐⭐⭐⭐ GUARD_DEP_VIOLATION =", len(guard_violations),
          "  ⭐⭐⭐⭐ 结构性守卫依赖判据（⭐⭐ 决策 51 裁 1）⇒ 门禁断言 == 0")
    print("  ⭐⭐ 守卫覆盖 =", guards_seen,
          "  ⭐⭐ 空列表 ⇒ 判据【空扫】⇒ 结论无效（不是「无违例」）")
    for it in guard_violations:
        print("  GVIOL", it["route"], it["kind"], it["guard"], "->", it["dep"],
              "|", it["repr"])
    print()
    print("COVERAGE_GAINED =", len(coverage_gained),
          "  ⭐⭐ v3 多占位值 ⇒ 带参路由首次被覆盖（⭐⭐ §210 覆盖缺口）")
    for it in coverage_gained:
        print("  GAINED", it["path"], it["methods"], "->", it["status"])

    path = os.environ.get("ANON_REACH_OUT")
    if path:
        reachable_whitelisted = [it for it in reachable if is_whitelisted(it["path"])]
        anon_read_2xx = [it for it in reachable if 200 <= int(it["status"]) < 300]
        anon_guard_500 = [it for it in reachable if int(it["status"]) == 500]
        anon_in_business = [it for it in reachable if int(it["status"]) in {400, 422}]
        anon_read_2xx_nw = [it for it in anon_read_2xx if not is_whitelisted(it["path"])]
        anon_guard_500_nw = [it for it in anon_guard_500 if not is_whitelisted(it["path"])]
        anon_in_business_nw = [it for it in anon_in_business if not is_whitelisted(it["path"])]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"reachable": reachable,
                       "reachable_422": reachable_422,
                       "reachable_non_whitelist": reachable_non_wl,
                       "reachable_whitelisted": reachable_whitelisted,
                       "runtime_whitelisted_count": len(reachable_whitelisted),
                       "anon_read_2xx_count": len(anon_read_2xx_nw),
                       "anon_guard_500_count": len(anon_guard_500_nw),
                       "anon_in_business_count": len(anon_in_business_nw),
                       "blocked": blocked,
                       "undetermined": undetermined,
                       "coverage_gained": coverage_gained,
                       "c1_guard_crash": c1_guard_crash,
                       "c2_benign": c2_benign,
                       "c3_user_cred_missing": c3_user_cred_missing,
                       "benign_500_keywords_loaded": kw_loaded,
                       "guard_dep_violation": guard_violations,
                       "guard_dep_violation_count": len(guard_violations),
                       "guards_seen": guards_seen},
                      fh, ensure_ascii=False, indent=1)
        print("WROTE", path)


if __name__ == "__main__":
    main()
