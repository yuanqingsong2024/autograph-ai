#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 第 7 道门禁：文案 / 错误码逐档一致性

背景（指挥官 2026-10-27 实跑发现）：
  契约 §4.1「文案定稿」要求 6 档文案**逐档固定**，但实现与契约有 6 处漂移，
  且 `PLAN_FROZEN` / `PLAN_FREEZED` 拼写不一致、冻结态整档零实现。
  既有 6 道门禁都**不查实现文案**（check_arch_contract.py 只查文档），
  → 这类漂移完全逃逸。

本门禁做三件事（全部静态，不依赖运行时/数据库）：
  [1] FEATURE_NAMES_CN 定稿校验：值必须与契约 §4.1 表格逐字一致，且唯一来源在 service 层
  [2] 6 档文案模板校验：实现源码里必须能逐字找到契约模板的关键片段
  [3] error_code 拼写校验：实现里必须用 PLAN_FREEZED（不得出现 PLAN_FROZEN）

退出码：0 = 符合；1 = 阻断

用法：
    python scripts/p1a_message_contract_check.py
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "backend"
QUOTA = PY / "services" / "resource_quota.py"
QUOTA_SERVICE = PY / "services" / "resource_quota_service.py"

# ─────────────────────────────────────────────────────────────
# 契约 §4.1 定稿（权威来源：workspace/pricing/P1a-实现契约.md §4.1）
# ─────────────────────────────────────────────────────────────

# feature -> 资源名（不带「数量/篇数/次数/席位」后缀）
FEATURE_NAMES_CN_CONTRACT = {
    "website": "网站",
    "websites": "网站",
    "publish": "发布",
    "publishes": "发布",
    "publishing": "发布",
    "seat": "席位",
    "seats": "席位",
    "ai_generation": "AI 生成",
    "website_audit": "网站审计",
    "keyword_expand": "关键词扩展",
}

# 6 档文案模板 —— 用「必须逐字出现的关键片段」表示
# 片段刻意选在模板的**字面骨架**上，去掉 {变量} 部分。
MESSAGE_TEMPLATES = [
    {
        "id": "① 资源总量型超限",
        "must": ["最多支持", "个", "，当前已有", "个。"],
        "tail": "升级套餐可解锁更多。",
        "note": "您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。",
    },
    {
        "id": "② 功能未包含(limit==0)",
        "must": ["不包含"],
        "tail": "升级到更高套餐即可使用。",
        "note": "您的{套餐名}不包含{资源}，",
    },
    {
        "id": "③ 不设上限(limit==-1)",
        "must": ["对", "不设上限"],
        "tail": None,
        "note": "您的{套餐名}对{资源}不设上限。",
    },
    {
        "id": "④ 频次型用尽(429)",
        "must": ["本月", "次", "额度已用完", "已用"],
        "tail": "额度将于下月1日重置，或升级套餐立即提升。",
        "note": "您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。",
    },
    {
        "id": "⑤ 单批超限",
        "must": ["单批发布最多", "篇", "当前批次"],
        "tail": "请分批发布。",
        "note": "单批发布最多{N}篇，当前批次{M}篇。",
    },
    {
        "id": "⑥ 冻结态(403 PLAN_FREEZED)",
        "must": ["已降级至", "超出上限", "已冻结", "可查看/编辑", "无法新增"],
        "tail": "升级即可恢复。",
        "note": "您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。",
    },
    {
        # 第 7 档（2026-10-27 补）：PM 决策 14 方案 A —— 发布额度只按组织计数，
        # org_id 解析不出时「显式拒绝」而非按 user_id 静默降级（后者 = 额度绕过口）。
        # 归因是「账号没加入组织」（该去加入组织），不是配额用尽（该等下月/升级），
        # 因此必须是 403 PLAN_NO_ORG，不能复用 429 PLAN_QUOTA_EXCEEDED。
        "id": "⑦ 无组织归属(403 PLAN_NO_ORG)",
        "must": ["当前账号未归属任何组织", "无法按组织额度", "请联系管理员加入组织后重试"],
        "tail": "请联系管理员加入组织后重试。",
        "note": "当前账号未归属任何组织，无法按组织额度{动作}；请联系管理员加入组织后重试。",
    },
    {
        # 第 8 档（2026-10-27 补）：publish_batch 的 user_id 改必填后，
        # 「缺身份」分支原本复用 PlanQuotaExceededError(429) → 前端显示「等下月重置」，
        # 而用户该做的是**重新登录**。归因是认证问题 → 必须 401 PLAN_IDENTITY_MISSING。
        # 不得复用 429（白等一个计费周期）/ 403 PLAN_NO_ORG（引导不同：加入组织 vs 重新登录）。
        "id": "⑧ 身份缺失(401 PLAN_IDENTITY_MISSING)",
        "must": ["当前请求缺少用户身份", "无法进行额度校验", "请重新登录后重试"],
        "tail": "请重新登录后重试。",
        "note": "当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。",
    },
]

# 已知「禁止出现的错误措辞」—— 实现里出现即判漂移
FORBIDDEN_PHRASES = [
    ("套餐无关硬上限", "第 ⑤ 档模板无此括号说明"),
    ("套餐最多支持", "「{套餐名}」后不得再跟「套餐」"),
    ("套餐不包含", "「{套餐名}」后不得再跟「套餐」"),
    ("套餐对", "「{套餐名}」后不得再跟「套餐」"),
    ("套餐的", "「{套餐名}」后不得再跟「套餐」"),
]

# 带后缀的资源名（终审定稿要求不带）
FORBIDDEN_RESOURCE_NAMES = ["网站数量", "发布篇数", "团队席位", "AI 生成次数", "网站审计次数", "关键词扩展数"]


def decide_frozen_code_policy() -> tuple[str, str]:
    """从 PM 决策记录读「冻结态 error_code」的唯一口径。

    为什么动态读：PM 决策 17 与其需求文档 L-09 对冻结态 error_code 有冲突
    （决策 17 说「沿用 PLAN_LIMIT_EXCEEDED 不新增码」，L-09 写「被拦（PLAN_FREEZED）」）。
    口径是产品决策，可能变 —— 门禁必须**跟随权威源**，不能硬编码，否则改一次决策就要改门禁。

    返回 (policy, evidence)：
      policy = "FROZEN_CODE"   → 冻结态用独立 error_code `PLAN_FREEZED`
      policy = "REUSE_LIMIT"   → 冻结态沿用 `PLAN_LIMIT_EXCEEDED`（不新增码）
    """
    dec = read(ROOT / "workspace" / "pricing" / "PM-决策记录.md")
    if not dec:
        return "FROZEN_CODE", "未找到 PM 决策记录，按契约 §4.1 默认口径 `PLAN_FREEZED`"

    # 决策 17 的「错误契约（冻结态）」小节
    m = re.search(r"###\s*错误契约（冻结态）(.*?)(?=\n###|\n##|$)", dec, re.S)
    sec = m.group(1) if m else ""

    # 决策 17 原文形如：
    #   `PLAN_FREEZED`（或沿用 `PLAN_LIMIT_EXCEEDED` 403 语义）？→ **沿用 PLAN_LIMIT_EXCEEDED 403**
    # → 结论以「→」之后的实际取值为准（前面是选项列举）
    # 新写法（PM 2026-10-27 终裁）：`错误码 = \`PLAN_FREEZED\`（403）`（403）
    m_frozen = re.search(r"错误码\s*=\s*\**\s*`?PLAN_FREEZED", sec)
    if m_frozen:
        return "FROZEN_CODE", "PM 决策 17 §错误契约：冻结态错误码 = `PLAN_FREEZED`（403）"
    # 初稿写法：`…？→ **沿用 PLAN_LIMIT_EXCEEDED 403**`
    concl = re.search(r"→\s*\**\s*沿用\s*`?PLAN_LIMIT_EXCEEDED", sec)
    if concl:
        return "REUSE_LIMIT", "PM 决策 17 §错误契约结论：沿用 `PLAN_LIMIT_EXCEEDED` 403（不新增错误码）"
    if "沿用" in sec and "PLAN_LIMIT_EXCEEDED" in sec and "PLAN_FREEZED" not in sec:
        return "REUSE_LIMIT", "PM 决策 17 §错误契约：沿用 `PLAN_LIMIT_EXCEEDED` 403（不新增错误码）"

    # 若决策记录里显式写了沿用
    if re.search(r"冻结态.*沿用\s*`?PLAN_LIMIT_EXCEEDED", dec):
        return "REUSE_LIMIT", "PM 决策记录：冻结态沿用 `PLAN_LIMIT_EXCEEDED` 403"

    return "FROZEN_CODE", "PM 决策记录未要求沿用 `PLAN_LIMIT_EXCEEDED` → 冻结态用独立 `PLAN_FREEZED`（契约 §4.1 口径）"


def read(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def parse_dict_literal(src: str, const_name: str):
    """在源码中找出 `const_name = { ... }` 的字面量 dict。"""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return None, f"语法错误: {e}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == const_name:
                    try:
                        return ast.literal_eval(node.value), None
                    except (ValueError, SyntaxError):
                        return None, None
    return None, None


def collect_string_literals(src: str):
    """收集源码里所有字符串字面量（拼接后的 f-string 也会被 ast 拆成多个片段）。"""
    frags = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return frags
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            frags.append(node.value)
    return frags


def main() -> int:
    print("═══ 第 7 道门禁：文案 / 错误码逐档一致性 ═══\n")
    print(f"契约权威源：workspace/pricing/P1a-实现契约.md §4.1")
    print(f"实现模块：  backend/services/resource_quota.py (+ resource_quota_service.py)\n")

    failures = []

    quota_src = read(QUOTA)
    svc_src = read(QUOTA_SERVICE)

    if not quota_src:
        print(f"❌ 找不到实现文件 {QUOTA}")
        return 1
    if not svc_src:
        print(f"❌ 找不到实现文件 {QUOTA_SERVICE}")
        return 1

    # ── [1] FEATURE_NAMES_CN 定稿 ─────────────────────────────
    print("── [1] FEATURE_NAMES_CN 定稿校验 ──")
    d, err = parse_dict_literal(svc_src, "FEATURE_NAMES_CN")
    if err:
        print(f"❌ {QUOTA_SERVICE.name} 解析失败：{err}")
        failures.append("service 层 FEATURE_NAMES_CN 无法解析")
    elif d is None:
        print(f"❌ {QUOTA_SERVICE.name} 里找不到 FEATURE_NAMES_CN 字典字面量")
        failures.append("service 层缺 FEATURE_NAMES_CN")
    else:
        bad = []
        for feat, expect in FEATURE_NAMES_CN_CONTRACT.items():
            got = d.get(feat)
            if got is None:
                bad.append(f"缺 key `{feat}`（应为 `{expect}`）")
            elif got != expect:
                bad.append(f"`{feat}` = `{got}`，应为 `{expect}`")
        # 终审定稿的复数键必须归一到单数映射值
        # ⚠️ 不能用 rstrip("s")（会剥掉尾部连续 s：publishes → publishe）
        PLURAL_TO_SINGULAR = {
            "websites": "website",
            "publishes": "publish",
            "publishing": "publish",
            "seats": "seat",
        }
        for feat, singular in PLURAL_TO_SINGULAR.items():
            if feat in d and singular in d and d[feat] != d[singular]:
                bad.append(f"复数键 `{feat}` = `{d[feat]}`，未归一（应等于 `{singular}` = `{d[singular]}`）")
        if bad:
            for b in bad:
                print(f"   ❌ {b}")
            failures.append(f"FEATURE_NAMES_CN 定稿不符（{len(bad)} 项）")
        else:
            print(f"   ✅ 定稿一致（{len(FEATURE_NAMES_CN_CONTRACT)} 个 feature）")

    # resource_quota.py 内不得再有一份重复的 FEATURE_NAMES_CN（唯一来源原则）
    d2, _ = parse_dict_literal(quota_src, "FEATURE_NAMES_CN")
    if d2 is not None:
        print("   ❌ resource_quota.py 内存在重复的 FEATURE_NAMES_CN —— 应从 service 层 import（唯一来源原则）")
        failures.append("FEATURE_NAMES_CN 存在第二份定义（应唯一来源）")
    else:
        print("   ✅ resource_quota.py 无重复定义（唯一来源在 service 层）")

    # 带后缀的资源名
    hit = [w for w in FORBIDDEN_RESOURCE_NAMES if w in quota_src or w in svc_src]
    if hit:
        for w in hit:
            print(f"   ❌ 出现带后缀资源名 `{w}`（终审定稿要求不带「数量/篇数/次数/席位」后缀）")
        failures.append("资源名带后缀")
    else:
        print("   ✅ 无带后缀资源名")

    # ── [2] 6 档文案模板 ─────────────────────────────────────
    print("\n── [2] 6 档文案模板校验 ──")
    all_frags = collect_string_literals(quota_src) + collect_string_literals(svc_src)
    blob = "\n".join(all_frags)
    # 拼接后的完整源码（f-string 分片拼回也靠 blob；为稳妥同时用源码正文做「跨片拼接」检查）
    full = quota_src + "\n" + svc_src

    def has(fragment: str) -> bool:
        """片段可能在 f-string 里被拆成多片（如 f"您的{plan}" + "套餐..."），
        故同时检查：① 字面量 blob 里直接含 ② 源码去掉换行/引号后含。"""
        if fragment in blob:
            return True
        squashed = re.sub(r'["\'\s\n]+', "", full)
        return re.sub(r'["\'\s\n]+', "", fragment) in squashed

    for tpl in MESSAGE_TEMPLATES:
        missing = [m for m in tpl["must"] if not has(m)]
        tail_ok = True if tpl["tail"] is None else has(tpl["tail"])
        if missing or not tail_ok:
            detail = []
            if missing:
                detail.append("缺片段 " + "、".join(f"`{m}`" for m in missing))
            if not tail_ok:
                detail.append(f"缺尾部 `{tpl['tail']}`")
            print(f"   ❌ {tpl['id']}：{'；'.join(detail)}")
            print(f"      契约：{tpl['note']}")
            failures.append(f"文案漂移：{tpl['id']}")
        else:
            print(f"   ✅ {tpl['id']}")

    # 禁止措辞
    print("\n── [2b] 禁止措辞校验 ──")
    bad_phrase = False
    for phrase, why in FORBIDDEN_PHRASES:
        if phrase in full:
            print(f"   ❌ 出现 `{phrase}` —— {why}")
            bad_phrase = True
            failures.append(f"禁止措辞 `{phrase}`：{why}")
    if not bad_phrase:
        print("   ✅ 无禁止措辞")

    # ── [3] error_code 拼写 ──────────────────────────────────
    print("\n── [3] error_code 拼写 / 冻结态可达性校验 ──")
    policy, evidence = decide_frozen_code_policy()
    print(f"   口径来源：{evidence}")
    print(f"   生效口径：{policy}")

    if policy == "FROZEN_CODE":
        # 冻结态用独立 error_code PLAN_FREEZED
        if "PLAN_FROZEN" in full:
            print("   ❌ 实现里出现 `PLAN_FROZEN` —— 权威口径是 `PLAN_FREEZED`（带 D）")
            failures.append("error_code 拼写错误 PLAN_FROZEN")
        else:
            print("   ✅ 未出现错误的 `PLAN_FROZEN`")
        if "PLAN_FREEZED" in full:
            print("   ✅ 已使用 `PLAN_FREEZED`")
        else:
            print("   ❌ 实现里找不到 `PLAN_FREEZED`（冻结态整档未实现？）")
            failures.append("缺 PLAN_FREEZED")
        raise_found = re.search(r"raise\s+PlanFrozenError\s*\(", full)
        if not raise_found:
            print("   ❌ 全仓没有 `raise PlanFrozenError(` —— 冻结态不可达（只有类定义）")
            failures.append("冻结态不可达（零 raise）")
        else:
            print("   ✅ 存在 `raise PlanFrozenError(`")
    else:
        # 冻结态沿用 PLAN_LIMIT_EXCEEDED 403 → 不应有独立错误码 / 独立 raise 路径
        if "PLAN_FROZEN" in full:
            print("   ❌ 实现里出现 `PLAN_FROZEN` —— 该拼写从未被任何权威源使用")
            failures.append("error_code 拼写错误 PLAN_FROZEN")
        else:
            print("   ✅ 未出现 `PLAN_FROZEN`")
        if "PLAN_FREEZED" in full:
            print("   ❌ 实现里出现 `PLAN_FREEZED` —— 当前口径为「沿用 PLAN_LIMIT_EXCEEDED 不新增码」")
            failures.append("多余的 PLAN_FREEZED（当前口径不新增错误码）")
        else:
            print("   ✅ 未新增 `PLAN_FREEZED` 错误码（符合「沿用 PLAN_LIMIT_EXCEEDED」）")
        raise_found = re.search(r"raise\s+PlanFrozenError\s*\(", full)
        if raise_found:
            print("   ❌ 存在独立 `raise PlanFrozenError(` —— 当前口径要求沿用 `PLAN_LIMIT_EXCEEDED` 同通道")
            failures.append("冻结态走了独立错误码（当前口径不新增）")
        else:
            print("   ✅ 无独立 `raise PlanFrozenError(`（走 PLAN_LIMIT_EXCEEDED 同通道）")

    # ── [4] 第 7 档 PLAN_NO_ORG 可达性（无组织归属 → 403，不是 429）──────────
    # 为什么单列一节：第 7 档是「归属缺失」维度，与「配额用尽(429)」/「资源超限(403)」都不同。
    # 历史上它复用 PlanQuotaExceededError(429) —— 前端会误显示「本月额度已用完」，
    # 而用户该做的是「加入组织」。语义错会直接误导付费用户。
    print("\n── [4] 第 7 档 PLAN_NO_ORG 可达性校验 ──")
    if "PLAN_NO_ORG" not in full:
        print("   ❌ 实现里找不到 `PLAN_NO_ORG`（第 7 档整档未实现？）")
        failures.append("缺 PLAN_NO_ORG")
    else:
        print("   ✅ 已使用 `PLAN_NO_ORG`")
    if re.search(r"raise\s+PlanNoOrgError\s*\(", full):
        print("   ✅ 存在 `raise PlanNoOrgError(`（第 7 档可达）")
    else:
        print("   ❌ 全仓没有 `raise PlanNoOrgError(` —— 第 7 档不可达（只有类定义）")
        failures.append("第7档不可达（零 raise PlanNoOrgError）")
    # REASON_NO_ORG 分支不得再落进频次型 429 通道
    if re.search(r"REASON_NO_ORG[\s\S]{0,400}PlanQuotaExceededError\s*\(", full):
        print("   ❌ `REASON_NO_ORG` 分支仍会抛 `PlanQuotaExceededError`（429）—— 应为 403 PLAN_NO_ORG")
        failures.append("REASON_NO_ORG 仍走 429 通道")
    else:
        print("   ✅ `REASON_NO_ORG` 不再落 429 通道")

    # ── [5] 第 7 档在路由层不得被裸 HTTPException 绕过 ──────────────────────
    # 背景（指挥官 2026-10-27 实跑发现 @backend 在途代码）：
    #   `raise HTTPException(status_code=403, detail="当前账号未归属任何组织…")`
    #   → main.py:485 的 error_code_map 把 403 映射成 **FORBIDDEN**（不是 PLAN_NO_ORG）
    #   → 响应体只有 {status, error_code, message, timestamp}，**没有 data 字段**
    #   → 前端读不到 data.upgrade_url / data.plan_id
    #   → 第 7 档在这类入口整档失效，用户看不到「请加入组织」的引导。
    # 只有 `raise PlanNoOrgError(` 才走 AppException 分支 → 产出 PLAN_NO_ORG + data。
    print("\n── [5] 第 7 档路由层可达性（不得被裸 HTTPException 绕过）──")
    router_hits = []
    for rpath in sorted((PY / "routers").glob("*.py")):
        rsrc = read(rpath)
        if not rsrc:
            continue
        for m in re.finditer(r"HTTPException\s*\(", rsrc):
            seg = rsrc[m.start():m.start() + 400]
            # 只看紧邻的 status_code/detail 是否表达「未归属任何组织」
            if "未归属任何组织" in seg or "未加入组织" in seg:
                line_no = rsrc[:m.start()].count("\n") + 1
                router_hits.append(f"{rpath.name}:{line_no}")
    if router_hits:
        for h in router_hits:
            print(f"   ❌ {h} 用裸 `HTTPException(...)` 表达「未归属任何组织」→ error_code 会变成 FORBIDDEN 且无 data 字段")
        failures.append(
            f"第7档被裸 HTTPException 绕过（{len(router_hits)} 处）—— 须改用 `raise PlanNoOrgError(`"
        )
    else:
        print("   ✅ 路由层无裸 `HTTPException` 表达「未归属任何组织」（均走 PlanNoOrgError）")

    # ── [6] 第 8 档 PLAN_IDENTITY_MISSING 可达性（401，不是 429）────────────
    # 为什么单列：第 8 档归因是**认证问题**（请求没带身份），
    # 历史上它复用 PlanQuotaExceededError(429) → 前端显示「本月额度已用完，等下月重置」，
    # 而用户该做的是**重新登录** → 白等一个计费周期。
    # 同时不得复用 403 PLAN_NO_ORG（第 7 档引导「加入组织」，语义不同）。
    print("\n── [6] 第 8 档 PLAN_IDENTITY_MISSING 可达性校验 ──")
    # ⚠️ 检查范围必须含 batch_publish_service.py —— `raise PlanIdentityMissingError(` 在那里，
    #    而 `full` 只含 resource_quota.py + resource_quota_service.py（类定义所在）。
    bps = read(PY / "services" / "batch_publish_service.py")
    scope = full + "\n" + bps
    if "PLAN_IDENTITY_MISSING" not in full:
        print("   ❌ 实现里找不到 `PLAN_IDENTITY_MISSING`（第 8 档整档未实现？）")
        failures.append("缺 PLAN_IDENTITY_MISSING")
    else:
        print("   ✅ 已使用 `PLAN_IDENTITY_MISSING`")
    if re.search(r"raise\s+PlanIdentityMissingError\s*\(", scope):
        print("   ✅ 存在 `raise PlanIdentityMissingError(`（第 8 档可达）")
    else:
        print("   ❌ 全仓没有 `raise PlanIdentityMissingError(` —— 第 8 档不可达（只有类定义）")
        failures.append("第8档不可达（零 raise PlanIdentityMissingError）")
    # 第 8 档必须是 401，且不得落进 429 通道
    # ⚠️ 实现里 401 可能写成 int（`401,`）或 str（`"401",`）—— 两种都要认
    idm = re.search(r"class\s+PlanIdentityMissingError[\s\S]{0,1200}?super\(\)\.__init__\(", full)
    if idm:
        seg = full[idm.start():idm.start() + 1200]
        if re.search(r'["\']?401["\']?\s*,', seg):
            print("   ✅ 第 8 档 status_code = 401")
        else:
            print("   ❌ 第 8 档 status_code 不是 401")
            failures.append("第8档 status_code 非 401")
        if "PLAN_IDENTITY_MISSING" in seg:
            print("   ✅ 第 8 档 error_code = PLAN_IDENTITY_MISSING")
        else:
            print("   ❌ 第 8 档 error_code 不是 PLAN_IDENTITY_MISSING")
            failures.append("第8档 error_code 错")
    else:
        print("   ❌ 找不到 `class PlanIdentityMissingError` 定义")
        failures.append("第8档类定义缺失")
    # 缺身份分支不得再抛 429（检查范围 scope 已含 batch_publish_service.py）
    if re.search(r"user_id\s+is\s+None[\s\S]{0,400}PlanQuotaExceededError\s*\(", scope):
        print("   ❌ 「缺身份」分支仍抛 `PlanQuotaExceededError`（429）—— 应为 401 PLAN_IDENTITY_MISSING")
        failures.append("缺身份分支仍走 429 通道")
    else:
        print("   ✅ 「缺身份」分支不落 429 通道")

    # ── 结论 ─────────────────────────────────────────────────
    print("\n" + "═" * 60)
    if failures:
        print(f"❌ 发现 {len(failures)} 项文案/错误码一致性问题：")
        for f in failures:
            print(f"   ▸ {f}")
        print("═" * 60)
        return 1
    print("✅ 文案 / 错误码逐档一致性通过")
    print("═" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
