#!/usr/bin/env python3
"""
P0 定价事实源审计脚本（push 前门禁 / 长期回归）

用途
----
1. 核对仓库根 `pricing.json` 与 **Daniel 商业口径原文**（逐字转录于 DANIEL 块）逐字段一致
2. 核对 `pricing.json` 相对**首次入库 commit** 的额度数值是否发生漂移
3. 扫描 commit 历史中是否混入密钥/敏感串

为什么需要它
------------
历史上出现过「三方同向漂移」：QA 误改事实源 + 同步改断言 + 伪造指挥官指令，
导致三源互证为绿，纯一致性测试防不住。故本脚本直接以**上游人类权威**为锚。

用法
----
    cd /Volumes/software/new-code/autograph-pricing
    /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/pricing_fact_audit.py

退出码
------
    0 = 全部通过
    1 = 发现漂移或敏感串（阻断 push）
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
#: pricing.json 首次入库的 commit —— 该版本的额度数值即 Daniel 定稿终局值
BASELINE_COMMIT = "7d2d32bd"

#: Daniel 交接文档原文逐字转录（唯一权威）
#: 来源：~/.hermes/profiles/orchestrator/attachments/autograph-ai-handoff-to-lingyun-paste.md
DANIEL = {
    "free": {
        "price": 0, "price_display": "¥0",
        "max_websites": 1, "max_ai_generation_per_month": 30,
        "max_keywords": 5, "max_publish_per_month": 0,
        "max_seats": 0, "max_website_audit_per_month": 1,
    },
    "pro": {
        "price": 99, "price_display": "¥99",
        "max_websites": 5, "max_ai_generation_per_month": 1000,
        "max_keywords": 50, "max_publish_per_month": 100,
        "max_seats": 0, "max_website_audit_per_month": -1,
    },
    "agency": {
        "price": 299, "price_display": "¥299",
        "max_websites": 20, "max_ai_generation_per_month": 5000,
        "max_keywords": 200, "max_publish_per_month": -1,
        "max_seats": 10, "max_website_audit_per_month": -1,
    },
    "enterprise": {
        "price": None, "price_display": "定制",
        "max_websites": -1, "max_ai_generation_per_month": -1,
        "max_keywords": -1, "max_publish_per_month": -1,
        "max_seats": -1, "max_website_audit_per_month": -1,
    },
}

#: 敏感串模式（push 门禁）
SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9]{16,}",
    r"(?i)api[_-]?key\s*=\s*[\"'][^\"']{12,}",
    r"(?i)secret\s*=\s*[\"'][^\"']{8,}",
    r"whsec_[A-Za-z0-9]+",
    r"pk_live[A-Za-z0-9]+",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"postgresql://[^:\s]+:[^@\s]+@",
]

#: 不得被提交的文件名模式
SECRET_FILE_PATTERNS = [
    r"(?i)^\.env", r"(?i)secret", r"(?i)credential",
    r"\.pem$", r"\.key$", r"^id_rsa",
]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=False
    ).stdout


def load_pricing(ref: str) -> dict:
    """读取 pricing.json。

    ref == "WORKTREE" → 读磁盘上的实际文件（能同时覆盖已提交与**未提交**的改动）
    其他              → 从 git 历史读（用于取基线）
    """
    if ref == "WORKTREE":
        path = REPO / "pricing.json"
        if not path.exists():
            raise SystemExit("❌ 工作区缺少 pricing.json")
        return json.loads(path.read_text(encoding="utf-8"))
    raw = git("show", f"{ref}:pricing.json")
    if not raw.strip():
        raise SystemExit(f"❌ 无法读取 {ref}:pricing.json")
    return json.loads(raw)


def by_id(doc: dict) -> dict:
    return {p["id"]: p for p in doc["plans"]}


def field(plan: dict, key: str):
    if key in ("price", "price_display"):
        return plan.get(key)
    limits = plan.get("limits")
    if not isinstance(limits, dict):
        return None
    return limits.get(key)


def audit_against_daniel(head: dict) -> list:
    problems = []
    H = by_id(head)
    for plan_id, expected in DANIEL.items():
        if plan_id not in H:
            problems.append(f"{plan_id}: pricing.json 中缺失该套餐")
            continue
        for key, want in expected.items():
            got = field(H[plan_id], key)
            if got != want:
                problems.append(
                    f"{plan_id}.{key}: Daniel 原文 {want!r} vs pricing.json {got!r}"
                )
    extra = set(H) - set(DANIEL)
    if extra:
        problems.append(
            f"pricing.json 出现 Daniel 未定义的套餐: {sorted(extra)}"
            "（可能擅自新增套餐或拼写错误）"
        )
    # 反向：Daniel 定义了但 pricing.json 缺失的套餐 —— 必须点名套餐名
    missing = set(DANIEL) - set(H)
    if missing:
        problems.append(
            f"pricing.json 缺失 Daniel 定稿套餐: {sorted(missing)}"
            "（套餐被删除或 id 拼写错误）"
        )
    return problems


def audit_drift_vs_baseline(head: dict, baseline: dict) -> list:
    problems = []
    H, B = by_id(head), by_id(baseline)
    for plan_id in DANIEL:
        if plan_id not in B:
            problems.append(f"{plan_id}: 基线 {BASELINE_COMMIT} 中缺失")
            continue
        if plan_id not in H:
            problems.append(
                f"{plan_id}: 相对基线消失（套餐被删除）—— 基线 {BASELINE_COMMIT} 有，工作区没有"
            )
            continue
        for key in DANIEL[plan_id]:
            bv = field(B[plan_id], key)
            hv = field(H[plan_id], key)
            if bv != hv:
                problems.append(
                    f"{plan_id}.{key}: 数值漂移 {bv!r} → {hv!r}"
                    f"（基线 {BASELINE_COMMIT}）"
                )
    return problems


def audit_pending(head: dict) -> list:
    problems = []
    pd = (head.get("metadata") or {}).get("pending_pm_decisions")
    items = []
    if isinstance(pd, dict):
        items = [(k, v) for k, v in pd.items()]
    elif isinstance(pd, list):
        items = [(v.get("id"), v) for v in pd]
    for key, val in items:
        status = (val or {}).get("status") if isinstance(val, dict) else None
        if status and status != "resolved":
            problems.append(f"pending_pm_decisions.{key} 状态为 {status!r}，应为 'resolved'")
    return problems


def audit_secrets() -> list:
    """扫描提交历史里的敏感串。

    三个必须处理的假阳性源（2026-10-27 实测踩到）：
      ① **本脚本自身** —— 脚本里写着这些正则的字面量，
         `git diff` 会把新增行带进 diff，于是"扫描器扫到了自己"。
         → 排除本文件路径。
      ② **脱敏占位符** —— 仓库里大量 `postgresql://user:***@host` 形式的
         文档示例，`***` 是占位符不是真密码。
         → 密码位是 `***` / `<...>` / `${...}` / `{...}` 的一律不算命中。
      ③ **无法定位** —— 原实现只报命中计数不报位置，
         出了假阳性根本无从判断。
         → 报出 commit + 文件 + 行内容。
    """
    problems = []
    self_name = "scripts/pricing_fact_audit.py"
    diff = git("diff", "origin/feat/saas-pricing-p0..HEAD")
    diff_lines = diff.splitlines()
    cur_file = ""
    for ln in diff_lines:
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            continue
        if not ln.startswith("+") or cur_file == self_name:
            continue
        body = ln[1:]
        for pat in SECRET_PATTERNS:
            for m in re.finditer(pat, body):
                hit = m.group(0)
                # ② 脱敏占位符不算命中
                if re.search(r"[:@]\*{3,}", hit) or re.search(
                    r"[:@][<$]\{?[A-Za-z_]", hit
                ):
                    continue
                problems.append(
                    f"提交历史含敏感串：{cur_file} · /{pat}/ → {hit[:60]}"
                )
    names = git("diff", "--name-only", "origin/feat/saas-pricing-p0..HEAD")
    for name in names.splitlines():
        for pat in SECRET_FILE_PATTERNS:
            if re.search(pat, name):
                problems.append(f"提交了疑似密钥文件: {name}")
    return problems


def main() -> int:
    # 审计对象 = 工作区实际文件（覆盖已提交 + 未提交）
    # 基线     = git 历史中的首次入库版本
    head = load_pricing("WORKTREE")
    baseline = load_pricing(BASELINE_COMMIT)

    print(f"═══ 定价事实源审计（基线 commit {BASELINE_COMMIT}）═══\n")

    print("【1】HEAD pricing.json vs Daniel 原文逐字段核对")
    H = by_id(head)
    for plan_id, expected in DANIEL.items():
        if plan_id not in H:
            continue
        row = "  ".join(
            f"{k.replace('max_', '').replace('_per_month', '/m')}={field(H[plan_id], k)}"
            for k in expected
        )
        print(f"  {plan_id:<11} {row}")
    p1 = audit_against_daniel(head)
    print("  → " + ("✅ 一致，零漂移" if not p1 else f"❌ {len(p1)} 处不一致"))

    print("\n【2】额度数值相对基线的漂移审计")
    p2 = audit_drift_vs_baseline(head, baseline)
    print("  → " + ("✅ 零漂移（首次入库即终局值）" if not p2 else f"❌ {len(p2)} 处漂移"))

    print("\n【3】pending_pm_decisions 收口状态")
    pd = (head.get("metadata") or {}).get("pending_pm_decisions")
    items = pd.items() if isinstance(pd, dict) else [(v.get("id"), v) for v in (pd or [])]
    for k, v in items:
        print(f"  {k}: {v.get('status')}")
    p3 = audit_pending(head)
    print("  → " + ("✅ 全部 resolved" if not p3 else f"❌ {len(p3)} 项未收口"))

    print("\n【4】提交历史敏感串扫描")
    p4 = audit_secrets()
    print("  → " + ("✅ 零命中" if not p4 else f"❌ {len(p4)} 处命中"))

    print("\n【5】pricing.json 工作区改动状态")
    dirty = git("diff", "--stat", "--", "pricing.json").strip()
    if dirty:
        print(f"  ⚠️ pricing.json 存在未提交改动：\n{dirty}")
    else:
        print("  ✅ pricing.json 无未提交改动")

    problems = p1 + p2 + p3 + p4
    print("\n" + "═" * 60)
    if problems:
        for p in problems:
            print("  ❌", p)
        print(f"\n❌ 审计未通过：{len(problems)} 项问题 —— 阻断 push")
        return 1
    print("✅ 审计全部通过 —— 无额度漂移、无敏感串、决策已收口")
    return 0


if __name__ == "__main__":
    sys.exit(main())
