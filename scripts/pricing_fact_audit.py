#!/usr/bin/env python3
"""
P0 定价事实源审计脚本（push 前门禁 / 长期回归）

用途
----
1. 核对仓库根 `pricing.json` 与 **Daniel 商业口径原文**（逐字转录于 DANIEL 块）逐字段一致
2. 核对 `pricing.json` 相对**首次入库 commit** 的额度数值是否发生漂移
3. 扫描 commit 历史中是否混入密钥/敏感串
4. **实跑后端 `PricingService.get_plans()`，核对 `/plans` 派生结果与 `pricing.json` 逐项一致**
   （派生链漂移：事实源没变，但后端实现算出了别的数 → 用户看到的价与事实源脱节）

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
#:
#: 每条 = (正则, 类别)。类别决定"如何判定这是真值还是模式字面量"：
#:   token —— 固定前缀的密钥串（sk-/whsec_/pk_live/...），整串比对
#:   kv    —— key = value 形式，取 value 判定
#:   pem   —— PEM 私钥头，必须**下一行紧跟 base64 密钥体**才算真私钥
#:   url   —— 数据库 URL，取**密码位**判定
#:
#: 2026-10-27 实测教训：不要用 `[^:***@\s]+` 这种把多个字符塞进否定字符类的写法
#: —— 字符类里的 `*` 是**字面量**，会把模式写成匹配不到真实 `user:pass@` 的样子。
#: URL 改为显式分组，密码位单独取出来判定。
SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9]{16,}", "token"),
    (r"(?i)api[_-]?key\s*=\s*[\"']([^\"']{12,})", "kv"),
    (r"(?i)secret\s*=\s*[\"']([^\"']{8,})", "kv"),
    (r"whsec_[A-Za-z0-9]+", "token"),
    (r"pk_live[A-Za-z0-9_]+", "token"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "pem"),
    (r"postgresql://[^\s:/@]+:([^\s@]+)@", "url"),
]

#: 占位符特征 —— 命中以下任一即视为"脱敏/示例"，不是真密钥
#: （2026-10-27 实测：仓库文档里大量 `postgresql://user:***@host` 这类示例，
#:   审计脚本第一版把它们的**模式字面量**当成真泄漏，误报阻断 push）
PLACEHOLDER_PATTERNS = [
    r"\*{3,}",                  # *** / ****
    r"^[<$]\{?\{?[A-Za-z_]",    # ${VAR} / {VAR} / <VAR} / {var
    r"^\{?[A-Za-z_]+\}?$",      # {var}
    r"(?i)xxx+|your[_-]?|example|dummy|placeholder|redacted|changeme|"
    # ⭐⭐ 2026-10-29 实测补（编排方 §233）：测试桩惯用值 `fake-client-secret`
    #   会被 `(?i)secret\s*=\s*["']([^"']{8,})` 命中 ⇒ 误报阻断 push。
    #   ⭐⭐ 这些前缀（fake_/test_/sample_）在测试代码里【语义上就是占位符】，
    #   与既有 dummy/placeholder/example 同一类 ⇒ 并入占位符特征。
    #   ⭐⭐ 鉴别力已双向实证（见 §233 文档）：真值 `Zx9Kq...`/`sk-...` 仍报红。
    r"replace[_-]?me|todo|abc123|xxxxx|fake[_-]|test[_-]|sample[_-]",
]

#: 不得被提交的文件名模式
#: ⭐⭐ 2026-10-29 实测订正（编排方 §233）：原先的 `secret` / `credential`
#:   是【裸词匹配】⇒ 任何【文档型】文件名都命中 ⇒ `workspace/pricing/
#:   gsc-orphan-credentials.md`（⭐⭐ PM 决策 47 裁 1 强制指定的登记册文件名，
#:   ⛔ 不可改名）被判成"疑似密钥文件" ⇒ 假红阻断 push。
#:   ⇒ 改为：secret/credential 只在【疑似密钥文件类型】下才算命中。
#:   ⭐⭐ 双向鉴别力已实证（见 §233 文档）：
#:     正向 · `backend/config-secret.json`（真）⇒ 仍报红 ✅
#:     反向 · `workspace/pricing/gsc-orphan-credentials.md`（文档）⇒ 不报红 ✅
SECRET_FILE_PATTERNS = [
    r"(?i)^\.env", r"\.pem$", r"\.key$", r"^id_rsa",
    r"(?i)(secret|credential)[^/]*\.(json|ya?ml|toml|ini|env|txt|pem|key)$",
]

#: ⭐⭐ 工作区【凭据类落盘文件】的精确文件名模式（§233 派单 C，2026-10-29 编排方实跑抓出）
#:
#: 为什么需要这一条（⭐⭐ 这是既有判据的【盲区】，不是重复判据）：
#:   `audit_secrets()` 只扫 `origin..HEAD` 的 **diff 新增行** ⇒
#:   ⇒ **未跟踪文件根本不进 diff** ⇒ ⇒ 一个躺在工作区里、随时会被
#:      `git add .` 提交的真实凭据文件 ⇒ **既有审计完全无感知**。
#:
#:   实跑证据（§233）：
#:     backend/routers/gsc_auth.py:353 / :441
#:     backend/services/google_search_console.py:519 / :549
#:         token_path = f".gsc_token_{user_id}.json"
#:     ⇒ 真实 GSC OAuth 凭据（access_token + refresh_token）落在**仓库根**。
#:
#: ⭐⭐ 判据口径（⭐⭐ 必须精确，否则误伤设计令牌）：
#:   ① 只扫 **未跟踪 且 未被 .gitignore 忽略** 的文件
#:      （`git ls-files --others --exclude-standard`）
#:      ⇒ 已被 ignore 的正是【已修好】的状态 ⇒ 不该报红（⭐⭐ 这是「修好后转绿」的判据方向）；
#:   ② 文件名必须**精确匹配** `.gsc_token*.json` 这类【凭据落盘】命名
#:      ⇒ ⭐⭐ 绝不误伤 `frontend/src/styles/tokens/*.json`（设计令牌）、`token_tracker.py` 等。
#:
#: ⭐⭐ 双向鉴别力（编排方会实证）：
#:   正向 · 工作区存在未忽略的 `.gsc_token_9.json` ⇒ 报红 ✅
#:   反向 · 同名文件已被 .gitignore 忽略          ⇒ 不报红 ✅
#:   反向 · `frontend/src/styles/tokens/colors.json` ⇒ 不报红 ✅
WORKTREE_CRED_FILE_PATTERNS = [
    r"(?i)^\.gsc_token[\w.-]*\.json$",
    r"(?i)^\.gsc_refresh_token[\w.-]*\.json$",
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


def _is_placeholder(value: str) -> bool:
    """判断一个"疑似值"是不是占位符/示例（脱敏、脱敏模板、说明性文字）。

    2026-10-27 实测：仓库文档里大量 `postgresql://user:***@host` 这类**示例**，
    第一版审计脚本把它们的**模式字面量**当成真密钥，误报阻断 push。
    """
    v = (value or "").strip()
    if not v:
        return True
    for pat in PLACEHOLDER_PATTERNS:
        if re.search(pat, v, re.IGNORECASE):
            return True
    return False


def _classify_hit(kind: str, body: str, m, next_line: str) -> tuple[bool, str]:
    """判定一次命中是"真敏感串"还是"模式字面量"。

    返回 (is_real_secret, description)。

    分类规则（按类别，走结构化解析而不是正则猜测）：
      token —— 整串就是密钥；含占位符特征 → 假
      kv    —— 取捕获组（value）判定；value 是占位符 → 假
      pem   —— **下一行**必须是 base64 密钥体，否则只是模式字面量
      url   —— 取捕获组（**密码位**）判定；密码位是占位符 → 假
    """
    if kind == "token":
        val = m.group(0)
        if _is_placeholder(val):
            return False, "占位符/示例"
        return True, val[:60]

    if kind == "kv":
        val = m.group(1)
        if _is_placeholder(val):
            return False, "值为占位符/示例"
        return True, val[:40]

    if kind == "url":
        pwd = m.group(1)
        if _is_placeholder(pwd):
            return False, f"密码位为占位符（{pwd[:20]}）"
        return True, f"密码位 {pwd[:20]}"

    if kind == "pem":
        nxt = next_line.strip()
        # 真实 PEM：BEGIN 行之后紧跟一行 base64 密钥体
        if re.match(r"^[A-Za-z0-9+/]{40,}={0,2}$", nxt):
            return True, "PEM 私钥（含 base64 密钥体）"
        return False, "只有 PEM 头，无密钥体 → 模式字面量"

    return False, "未知类别"


def audit_secrets() -> list:
    """扫描提交历史里的敏感串。

    四个必须处理的假阳性源（2026-10-27 实测踩到）：
      ① **本脚本自身** —— 脚本里写着这些正则的字面量，
         `git diff` 会把新增行带进 diff，于是"扫描器扫到了自己"。
         → 排除本文件路径。
      ② **脱敏占位符** —— 仓库里大量 `postgresql://user:***@host` 形式的
         文档示例，`***` 是占位符不是真密码。
         → 见 `_is_placeholder()`。
      ③ **模式字面量** —— 文档里「在讲这个模式」而非「泄漏这个模式」
         （例：`P0-审计记录.md:62` 的敏感串模式清单行）。
         → 见 `_classify_hit()`。
      ④ **无法定位** —— 原实现只报命中计数不报位置，
         出了假阳性根本无从判断。
         → 报出 commit + 文件 + 命中内容。
    """
    problems = []
    self_name = "scripts/pricing_fact_audit.py"
    diff = git("diff", "origin/feat/saas-pricing-p0..HEAD")
    diff_lines = diff.splitlines()
    cur_file = ""
    for i, ln in enumerate(diff_lines):
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            continue
        if not ln.startswith("+") or cur_file == self_name:
            continue
        body = ln[1:]
        # 下一行（供 PEM 判据用：真实私钥的 BEGIN 行之后紧跟 base64 密钥体）
        nxt = ""
        for j in range(i + 1, min(i + 4, len(diff_lines))):
            if diff_lines[j].startswith("+"):
                nxt = diff_lines[j][1:]
                break
        for pat, kind in SECRET_PATTERNS:
            for m in re.finditer(pat, body):
                real, desc = _classify_hit(kind, body, m, nxt)
                if not real:
                    continue
                problems.append(
                    f"提交历史含敏感串：{cur_file} · /{pat}/ → {desc}"
                )
    names = git("diff", "--name-only", "origin/feat/saas-pricing-p0..HEAD")
    for name in names.splitlines():
        for pat in SECRET_FILE_PATTERNS:
            if re.search(pat, name):
                problems.append(f"提交了疑似密钥文件: {name}")
    return problems


def audit_worktree_pollution() -> list:
    """⭐⭐ 扫【工作区里的凭据类落盘文件】（§233 派单 C，2026-10-29 编排方实跑抓出）。

    为什么需要（⭐⭐ 这是 `audit_secrets()` 的【盲区】，不是重复判据）：
      `audit_secrets()` 只扫 `origin..HEAD` 的 **diff 新增行**
      ⇒ ⇒ **未跟踪文件根本不进 diff**
      ⇒ ⇒ 躺在工作区、随时会被 `git add .` 提交的真实凭据文件
         ⇒ **既有审计完全无感知**（⭐⭐ 实跑证据：§233 门禁 REAL_RC=0，
         ⭐⭐ 而工作区同时存在未忽略的 `.gsc_token_9.json`）。

    判据口径（⭐⭐ 三条都必须精确，否则误伤）：
      ① 只扫 **未跟踪 且 未被 .gitignore 忽略** 的文件
         （`git ls-files --others --exclude-standard`）
         ⇒ 已被 ignore 的正是【已修好】的状态 ⇒ 不该报红；
      ② 文件名必须**精确匹配** `.gsc_token*.json` 这类【凭据落盘】命名
         ⇒ ⭐⭐ 绝不误伤 `frontend/src/styles/tokens/*.json`（设计令牌）；
      ③ 只报**文件存在**，不打印其内容（⭐⭐ 凭据值不外泄）。

    ⭐⭐ 双向鉴别力（编排方 2026-10-29 实证）：
      正向 · 工作区存在未忽略的 `.gsc_token_9.json`  ⇒ 报红 ✅
      反向 · 同名文件已被 .gitignore 忽略            ⇒ 不报红 ✅
      反向 · `frontend/src/styles/tokens/colors.json` ⇒ 不报红 ✅
    """
    problems = []
    untracked = git("ls-files", "--others", "--exclude-standard")
    for name in untracked.splitlines():
        name = name.strip()
        if not name:
            continue
        base = Path(name).name
        for pat in WORKTREE_CRED_FILE_PATTERNS:
            if re.match(pat, base):
                problems.append(
                    f"工作区存在未忽略的凭据文件（随时会被 git add . 提交进仓库）：{name}"
                )
                break
    return problems


def audit_backend_derivation(head: dict) -> list:
    """核对后端 GET /plans 的派生结果与 pricing.json 逐项一致。

    为什么需要：pricing.json 是唯一事实源，但**派生链**（后端 API / 前端页 / PRICING.md）
    各有实现，任何一方的实现漂移都会让「用户看到的价」与「事实源」脱节。
    本项**实跑**后端 PricingService.get_plans()，逐档逐字段比对，而不是静态 grep。

    覆盖：4 档 × (name/price/price_display + 6 个 max_* 维度 + features + excluded_features + capabilities)
    """
    try:
        import os
        sys.path.insert(0, str(REPO))
        os.environ.setdefault("DATABASE_TYPE", "sqlite")
        from backend.services.billing.pricing_service import get_pricing_service
        api = {p["id"]: p for p in get_pricing_service().get_plans()}
    except Exception as exc:  # 导入失败 → 报问题，不静默放过
        return [f"[6] 后端 /plans 派生校验无法执行：{type(exc).__name__}: {exc}"]

    DIMS = (
        "max_websites",
        "max_ai_generation_per_month",
        "max_keywords",
        "max_publish_per_month",
        "max_seats",
        "max_website_audit_per_month",
    )

    def norm(v):
        """features/excluded_features 在 json 里是 {key,text}，在 API 里是 str。"""
        return v if isinstance(v, str) else (v.get("text") or v.get("key"))

    problems = []
    src = by_id(head)
    for plan_id, sp in src.items():
        gp = api.get(plan_id)
        if gp is None:
            problems.append(f"[6] 后端 /plans 缺少档位 {plan_id}")
            continue
        for k in ("name", "price", "price_display"):
            if sp.get(k) != gp.get(k):
                problems.append(f"[6] {plan_id}.{k} 漂移：json={sp.get(k)!r} vs api={gp.get(k)!r}")
        alimits = gp.get("limits") or {}
        for d in DIMS:
            if sp.get("limits", {}).get(d) != alimits.get(d):
                problems.append(
                    f"[6] {plan_id}.{d} 漂移：json={sp.get('limits', {}).get(d)!r} vs api={alimits.get(d)!r}"
                )
        fj = [norm(f) for f in sp.get("features", [])]
        fa = [norm(f) for f in gp.get("features", [])]
        if fj != fa:
            problems.append(f"[6] {plan_id}.features 漂移：\n      json={fj}\n      api ={fa}")
        ej = [norm(f) for f in sp.get("excluded_features", [])]
        ea = [norm(f) for f in gp.get("excluded_features", [])]
        if ej != ea:
            problems.append(f"[6] {plan_id}.excluded_features 漂移：\n      json={ej}\n      api ={ea}")
        cj = {k for k, v in (sp.get("capabilities") or {}).items() if v}
        ca = {k for k, v in (gp.get("capabilities") or {}).items() if v}
        if cj != ca:
            problems.append(f"[6] {plan_id}.capabilities 漂移：仅 json 有 {sorted(cj - ca)}；仅 api 有 {sorted(ca - cj)}")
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

    print("\n【4b】⭐⭐ 工作区凭据类落盘文件（未跟踪且未被忽略）")
    p4b = audit_worktree_pollution()
    for msg in p4b:
        print(f"  ❌ {msg}")
    print("  → " + ("✅ 零命中" if not p4b else f"❌ {len(p4b)} 处命中"))

    print("\n【5】pricing.json 工作区改动状态")
    dirty = git("diff", "--stat", "--", "pricing.json").strip()
    if dirty:
        print(f"  ⚠️ pricing.json 存在未提交改动：\n{dirty}")
    else:
        print("  ✅ pricing.json 无未提交改动")

    print("\n【6】后端 /plans 派生一致性（实跑 PricingService.get_plans）")
    p6 = audit_backend_derivation(head)
    if p6:
        for msg in p6:
            print(f"  ❌ {msg}")
    else:
        print("  → ✅ 4 档 × (name/price/price_display + 6 维度 + features + excluded + capabilities) 逐项一致")
    print("  → " + ("✅ 零漂移" if not p6 else f"❌ {len(p6)} 处漂移"))

    problems = p1 + p2 + p3 + p4 + p4b + p6
    print("\n" + "═" * 60)
    if problems:
        for p in problems:
            print("  ❌", p)
        print(f"\n❌ 审计未通过：{len(problems)} 项问题 —— 阻断 push")
        return 1
    print("✅ 审计全部通过 —— 无额度漂移、无敏感串、决策已收口、派生链一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
