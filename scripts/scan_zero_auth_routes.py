#!/usr/bin/env python3
"""
全仓路由鉴权覆盖率扫描（零鉴权路由基线检测）

用途
----
检测 `backend/routers/*.py` 里**没有任何鉴权依赖**的路由。零鉴权路由 = 任何人都能调用的
业务端点，其中涉及写操作/删除的会构成越权与「付费绕过」风险
（例如 `batch_operations.delete_items_by_type` 可删任意用户的 PublishRecord
→ 发布计数被清零 = 直接绕过付费）。

与 `p1a_contract_check.py` 的关系
---------------------------------
- 契约门禁查「P1a 的额度预检契约」
- 本脚本查「全仓鉴权覆盖面」，是 **P0.5 安全加固** 的检测基线

⚠️ 判定口径与误判
------------------
本脚本用「装饰器下方 14 行窗口内是否出现 Depends(/require_auth/current_user/verify_token」
判定，**是粗粒度启发式**，会有两类误判：
1. **假阳性**：确实无鉴权但**本就应公开**的路由（如 `auth.py` 的登录/注册、
   `share_link.py` 的公开分享页、`billing.py` 的 `/plans` 价格展示）
2. **假阴性**：鉴权写在装饰器之上、或通过 router 级依赖、中间件间接注入的情形

因此本脚本**默认是报告型**（不阻断），并提供白名单机制。
只有在白名单被显式维护、且 `--strict` 开启时才用于阻断。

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
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROUTERS = REPO / "backend" / "routers"

ROUTE_RE = re.compile(r"@router\.(get|post|put|delete|patch)\b")
# §153：原 AUTH_RE 含裸 current_user/get_current_user ⇒
# `current_user: dict = None` 死参数（删了 Depends 但名字还留在签名里）也命中
# → versions.py:261 变异体漏检假绿（编排方实跑确认）。
# 收紧 = 仅去掉裸 current_user/get_current_user 字面量，保留 `Depends\(` 全匹配：
#   - `Depends(get_current_user)` / `Depends(get_current_user_optional)`
#     / `Depends(get_current_user_id)` / `Depends(get_admin_user)` /
#     `Depends(require_admin)` 均命中 → 零新增误报（admin.py 自定义鉴权依赖不误伤）
#   - `current_user: dict = None` 不再命中 → 删 Depends 留参数名的回归形态被抓
# ⚠️ 刻意不用编排方建议的精确形态 `Depends\(\s*get_current_user\s*\)`：
#    那会让 admin.py（get_admin_user）/ _optional 变体（20 处）误报为零鉴权。
#    选保守方向（宁可有假阳、不可假绿），与旧版相比仅移除裸字面量这一处。
AUTH_RE = re.compile(r"Depends\(|require_auth|verify_token")
WINDOW = 14  # 装饰器往下看多少行找鉴权

#: 已知「本就应公开」的路由白名单（文件级）。
#: 逐条给出理由，避免变成「垃圾桶」。
PUBLIC_ROUTES: dict[str, str] = {
    "auth.py": "登录/注册/刷新令牌等公开认证端点",
    "share_link.py": "公开分享链接读取",
    "billing.py": "/plans 价格展示等公开定价端点",
}


def scan() -> dict:
    files = []
    total = 0
    with_auth = 0
    for f in sorted(ROUTERS.glob("*.py")):
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        n_route = 0
        n_auth = 0
        zero = []
        for i, line in enumerate(lines):
            m = ROUTE_RE.search(line)
            if not m:
                continue
            n_route += 1
            block = "\n".join(lines[i : i + WINDOW])
            if AUTH_RE.search(block):
                n_auth += 1
            else:
                # 找该路由的函数名（装饰器下一行 def）
                fn = ""
                for j in range(i + 1, min(i + 6, len(lines))):
                    dm = re.search(r"def\s+(\w+)", lines[j])
                    if dm:
                        fn = dm.group(1)
                        break
                zero.append({"line": i + 1, "method": m.group(1).upper(), "func": fn})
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
    ap.add_argument("--baseline", action="store_true", help="与已记录基线对比，有新增则退出码 1")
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
        print("═══ 全仓路由鉴权覆盖率 ═══\n")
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
