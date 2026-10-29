#!/usr/bin/env python3
"""
全仓路由鉴权覆盖率扫描（零鉴权路由基线检测）—— 运行时判据版

用途
----
检测**生产 app**（`backend.main.app`）里**没有任何有效鉴权依赖**的路由。零鉴权路由 =
任何人都能调用的业务端点，其中涉及写操作/删除的会构成越权与「付费绕过」风险
（例如 `batch_operations.delete_items_by_type` 可删任意用户的 PublishRecord）。

判据（⭐ 权威 = `scripts/probe_zero_auth_runtime.py`，§185/§187/§195 口径；本脚本复用）
------------------------------------------------------------------------------
- 只统计 `fastapi.routing.APIRoute`（⭐ 排除 Starlette 内置 Route：`/docs`
  `/openapi.json` `/redoc` `/docs/oauth2-redirect` —— 公开且非业务路由）
- 鉴权判据 = 端点签名参数中 `fastapi.params.Depends` 的 `dependency.__name__`
  命中鉴权依赖名集合（⭐ 枚举全，⛔ 只认 `get_current_user` 会得 95 ≠ 51 假阳 44）
- §195（PM 决策 41）升级：写操作（POST/PUT/DELETE/PATCH）上
  `get_current_user_optional` / `get_current_user_id` **不算鉴权**
  （GET 类读操作允许 optional）
- `require_*` 前缀依赖一律视为鉴权
- ⛔ 非鉴权依赖（get_version_service / get_*_service / get_db / get_config_manager /
  get_collector_manager 等）不在集合内 ⇒ 自动排除 —— 修复 §181③ 根因①
  （`Depends(get_version_service)` 不再被误判为「有鉴权」）

⚠️ 判据由 `probe_zero_auth_runtime.py` 单点维护，⭐ 本脚本 import 复用，
   两处永不分裂；改判据只改 probe。

白名单（PM 决策 40 Q3 裁定：运行时路径 + 逐条理由；⛔ 不用文件级、⛔ 不用末段名匹配）
--------------------------------------------------------------------------------
逐条登记于 PUBLIC_PATHS（见下）。零鉴权路由中「本就应公开」的逐条豁免，
每一条给理由。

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
import json
import sys
from pathlib import Path

# ⭐ 仓库根入 sys.path[0]（生产方式定位）。
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# ⭐ 权威判据（§185/§187/§195 口径）—— 直接复用 probe，两处永不分裂
import probe_zero_auth_runtime as probe  # noqa: E402

# ⚠️ 导入 backend.main 前禁用日志：启动会用 stdout 打 INFO/WARNING，污染 --json。
import logging as _logging  # noqa: E402
_logging.disable(_logging.CRITICAL)
from fastapi.routing import APIRoute  # noqa: E402
from backend.main import app  # noqa: E402

#: 运行时路径白名单（PM 决策 40 Q3 逐条登记 + PM 决策 43 Q-a 加「数据性质」字段；
#: ⛔ 不用文件级/末段名匹配；⛔ 未列完整路径会被漏判）。
#: 结构 = {path: {"reason": 理由, "data_kind": 数据性质}}
#: 数据性质三类（PM 决策 43 Q-a）：
#:   ① OAuth 回调（设计上必须公开，回调 URL 无法带凭证）
#:   ② 公开目录（全站共享，公开读取）
#:   ③ 公开只读（健康/价格等非私有资源）
#:   ⑤ 公开凭据访问（token/签名即凭证）
PUBLIC_PATHS: dict[str, dict] = {
    "/api/health": {"reason": "main.py 根健康检查（监控探针必达）", "data_kind": "③ 公开只读"},
    "/api/v1/auth/health": {"reason": "认证服务健康检查", "data_kind": "③ 公开只读"},
    "/api/v1/auth/login": {"reason": "登录端点（认证入口）", "data_kind": "④ 认证入口"},
    "/api/v1/auth/register": {"reason": "注册端点（认证入口）", "data_kind": "④ 认证入口"},
    "/api/v1/auth/logout": {"reason": "登出端点（无状态登出无需身份）", "data_kind": "④ 认证入口"},
    "/api/v1/auth/verify-token": {"reason": "令牌自检端点（POST 校验自身令牌）", "data_kind": "④ 认证入口"},
    "/api/v1/billing/plans": {"reason": "套餐价格表展示", "data_kind": "③ 公开只读"},
    "/api/v1/billing/webhook": {"reason": "支付 webhook（第三方回调，凭签名访问）", "data_kind": "⑤ 公开回调"},
    "/api/v1/gsc/callback": {"reason": "GSC OAuth 浏览器回调（§230 读-G：身份来自 state 反查，"
                                      "PM 决策 50 裁 4；浏览器跳转不带 Authorization 头，设计上必须公开）",
                              "data_kind": "① OAuth 回调"},
    "/api/v1/share/public/{token}": {"reason": "公开分享链接读取（token 即凭证）", "data_kind": "⑤ 公开凭据访问"},
    "/api/v1/share/public/{token}/verify": {"reason": "公开分享校验（token 即凭证）", "data_kind": "⑤ 公开凭据访问"},
    "/api/v1/templates/list": {"reason": "全站共享模板目录公开读取（PM 决策 43 Q-b）；"
                                         "⛔ 若未来引入用户私有模板端点（我的模板/收藏），"
                                         "该私有端点不得进本白名单（强制鉴权）",
                                "data_kind": "② 公开目录"},
}

# 登记元数据由统一收口补齐，避免遗漏新增白名单条目；模板条目登记于本次 §200 收口。
for _path, _meta in PUBLIC_PATHS.items():
    _meta.setdefault("registered_commit", "9d3c434c" if _path != "/api/v1/templates/list" else "工作区当前提交")

#: 私有数据端点清单（PM 决策 43 Q-a「用户私有数据必须强制 get_current_user，GET 也不例外」——
#: §198.1 第 3 类漏检的修复口径）。命中此清单的路由即使只挂 optional/弱依赖，也判【待处置】。
#: ⭐ 由编排方/权威清单逐条维护（B5 修正终版 §200.3 行号表）；判据读本清单，不靠启发式。
PRIVATE_DATA_PATHS: dict[str, str] = {
    "/api/v1/cost-stats/summary": "用户成本汇总（私有）",
    "/api/v1/cost-stats/trend": "用户成本趋势（私有）",
    "/api/v1/cost-stats/report": "用户成本报表（私有）",
    "/api/v1/cost-stats/alerts": "用户成本告警（私有）",
    "/api/v1/cost-stats/cost-analysis": "用户成本分析（私有）",
    "/api/v1/cost-stats/token-summary": "用户令牌用量汇总（私有）",
    "/api/v1/ai/usage/statistics": "用户 AI 用量统计（私有）",
}
# ⭐ GSC 读侧 /connect /status /sites（gsc_auth.py）：
#   §230 读-G 修复后已全部挂 Depends(get_current_user)（真实 user_id 存 state），
#   非旧版「假依赖恒返 1」—— 已由 @backend 根治，非待修项。
#   （编排方 §193 快照说的「假 get_current_user_id」已删除，:103 注释为证）


def _module_file(route) -> str:
    """路由端点所属模块 → 文件名（backend.routers.versions → versions.py）。"""
    ep = getattr(route, "endpoint", None)
    mod = str(getattr(ep, "__module__", "")) if ep is not None else ""
    return mod.rsplit(".", 1)[-1] + ".py" if mod else "unknown.py"


def scan() -> dict:
    """运行时判据扫描生产 app 全路由鉴权覆盖（复用 probe 判据）。"""
    files: dict[str, dict] = {}
    total = 0
    with_auth = 0
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue  # ⭐ 排除 Starlette 内置 Route（/docs /openapi.json 等）
        path = getattr(route, "path", None)
        if path is None:
            continue
        methods = sorted(getattr(route, "methods", []) or [])
        fname = _module_file(route)
        total += 1

        auth_deps = probe.auth_deps_of(route)  # ⭐ 权威判据（含 §195 写弱排除）
        # ⭐⭐ §219 判据升级（方案① 强弱依赖分级）：弱依赖（optional / user_id）
        #    【不算】有效鉴权 —— 匿名请求仍可到达业务代码（optional 允许未登录，
        #    get_current_user_id 可能恒返默认值）。只有强依赖才算 has_auth。
        #    ⛔ 例外：命中路径白名单（本就公开）⇒ 不报待处置。
        strong_deps = auth_deps - probe.WEAK_DEPS
        is_public = path in PUBLIC_PATHS
        # ⚠️ 白名单内路由如果只有弱依赖（如 templates/list），仍算「公开豁免」，
        #    不落入 true_zero，由 PUBLIC_PATHS 登记说明理由。
        has_auth = bool(strong_deps) if not is_public else bool(auth_deps)
        # ⭐ PM 决策 43 Q-a：私有数据端点即使 GET 豁免（optional 算鉴权）也必须强鉴权
        #   ⇒ 命中 PRIVATE_DATA_PATHS 且未挂强鉴权依赖 → 判【待处置】。
        is_private = path in PRIVATE_DATA_PATHS
        if is_private:
            has_auth = has_auth and bool(strong_deps & {"get_current_user", "get_admin_user", "require_admin"})

        f = files.setdefault(fname, {
            "file": fname, "routes": 0, "with_auth": 0,
            "zero_auth": 0, "public": False,
            "zero_detail": [],
        })
        f["routes"] += 1
        if has_auth:
            f["with_auth"] += 1
            with_auth += 1
        else:
            f["zero_auth"] += 1
            f["zero_detail"].append({
                "path": path,
                "method": methods[0] if methods else "",
                "deps": sorted(auth_deps),
                "public": is_public,
            })

    return {
        "files": list(files.values()),
        "total_routes": total,
        "with_auth": with_auth,
        "zero_auth": total - with_auth,
        "public_paths_count": len(PUBLIC_PATHS),
        "public_paths": [{"path": p, **meta} for p, meta in PUBLIC_PATHS.items()],
        # 真零鉴权文件 = 文件有零鉴权路由 且 不是全部按路径级白名单豁免
        "zero_files": [f["file"] for f in files.values()
                       if f["zero_auth"]
                       and not all(zd.get("public") for zd in f["zero_detail"])],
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
        bp = REPO_ROOT / "workspace" / "pricing" / "zero-auth-baseline.json"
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
        print("═══ 全仓路由鉴权覆盖率（运行时判据 · probe_zero_auth_runtime 口径）═══\n")
        print(f"{'file':<32}{'routes':>7}{'auth':>6}{'zero':>6}  note")
        for f in r["files"]:
            if not f["zero_auth"]:
                continue
            note = "公开（路径级白名单）" if all(
                zd.get("public") for zd in f["zero_detail"]) else ""
            print(f"{f['file']:<32}{f['routes']:>7}{f['with_auth']:>6}{f['zero_auth']:>6}  {note}")
        print(
            f"\n合计 {len(r['files'])} 文件 / {r['total_routes']} 路由 / "
            f"带鉴权 {r['with_auth']} / 零鉴权 {r['zero_auth']}"
        )
        print(f"路径级白名单 {r['public_paths_count']} 条")
        print(f"真零鉴权文件（非白名单）：{len(r['zero_files'])} → {', '.join(r['zero_files'])}")

        # 逐条列出零鉴权路由及白名单状态（编排方验收：输出必须写明口径与基线）
        print("\n零鉴权路由逐条清单（路径级白名单状态）：")
        for f in r["files"]:
            for zd in f["zero_detail"]:
                tag = "白名单" if zd.get("public") else "🔴 真零鉴权"
                print(f"  [{tag}] {zd['method']} {zd['path']}")

    if args.strict and r["zero_auth"]:
        print(f"\n❌ 严格模式：{r['zero_auth']} 个零鉴权路由")
        return 1

    if args.baseline:
        bp = REPO_ROOT / "workspace" / "pricing" / "zero-auth-baseline.json"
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