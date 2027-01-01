"""导出本次权益签发检查表，不写入客户或套餐数据。"""
from backend.services.billing.entitlements import entitlement_review


def matrix():
    plans = ("free", "pro", "agency", "enterprise")
    checks = [entitlement_review(plan) for plan in plans]
    lines = ["| 权益 | 免费 | 专业 | 代理 | 企业 | 本地验证范围 |",
             "|---|---|---|---|---|---|"]
    for group in zip(*checks, strict=True):
        evidence = "；".join(dict.fromkeys(r["result"] for r in group if r["declared"] != "未授予"))
        lines.append("| " + " | ".join([group[0]["label"], *(r["declared"] for r in group), evidence]) + " |")
    return "\n".join(lines)


def proof(key):
    """仅两份内置虚构样本；不读真实项目，不接受任意客户数据。"""
    from backend.services.geo_report_renderer import render_customer_report

    campaign, client, publisher, brand = {
        "a": (101, "青禾样例商店", "南山示例工作室", "青禾示例茶具"),
        "b": (202, "林野样例门店", "北岸示例咨询", "林野示例背包"),
    }[key]
    names = ("mention_rate", "first_recommend_rate", "average_rank", "citation_rate", "fact_accuracy")
    unknown = dict(value=None, numerator=None, denominator=0, excluded=1)
    def run(index, purpose):
        return dict(purpose=purpose, run_id=campaign + index, question_set_version=1,
                    source_label="合成示意，不是实测", window_start=f"2026-11-{index}1",
                    window_end=f"2026-11-{index}2", samples=[],
                    metrics={name: unknown for name in names})

    return render_customer_report({
        "campaign_id": campaign, "client": client, "filters": {},
        "runs": [run(1, "baseline"), run(2, "retest")],
        "comparison": {"delta": {name: unknown for name in names}},
    }, brand, proof_publisher=publisher)


if __name__ == "__main__":
    import argparse
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", choices=["a", "b"], help="单份脱敏 HTML 校样")
    args = parser.parse_args()
    if args.proof:
        sys.stdout.buffer.write(proof(args.proof))
    else:
        print(matrix())
