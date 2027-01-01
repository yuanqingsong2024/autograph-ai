"""只读权益验收，不将定价声明等同于已签发的交付能力。"""
from backend.services.billing.pricing_service import get_pricing_service

CHECKS = (
    ("white_label", "白标", "项目 HTML 与月报白标、PNG、版式快照通过；外发域名不在范围内"),
    ("max_seats", "成员席位", "已验证代理版上限和企业版不限分支，均可移除补位；不代表协作开通"),
    ("api_access", "完整 API", "GEO 项目 API 通过：密钥、权限、限流、报告、批次；非全站 API"),
    ("batch_generation", "批量生成", "每批 1–20 项、共享组织生成额度、单项重试及草稿预览通过"),
    ("priority_support", "优先支持", "待签发：需值班与响应记录"),
    ("dedicated_support_24x7", "7×24 支持", "待签发：需排班与升级演练记录"),
)


def entitlement_review(plan):
    spec = get_pricing_service().get_plan(plan)
    if not spec:
        raise ValueError("未知方案")
    rows = []
    for key, label, evidence in CHECKS:
        seats = key == "max_seats"
        value = spec["limits"][key] if seats else spec["capabilities"][key]
        declared = "不限" if value == -1 else (str(value) if seats else "包含")
        rows.append({
            "key": key, "label": label, "declared": declared if value else "未授予",
            "result": evidence if value else "不适用",
            "pending": bool(value) and (not seats or (plan, value) not in {("agency", 10), ("enterprise", -1)}),
        })
    return rows


def eligible_plan(plan):
    # 本轮只允许无未验收高级权益的专业版；定制方案不进入自助路径。
    return plan == "pro" and not any(row["pending"] for row in entitlement_review(plan))
