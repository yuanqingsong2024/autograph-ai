"""只读统计经财务核对的首批到期诊断，不联网，不签发试点权限。"""
import argparse
import csv
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

FIELDS = (
    "client_ref", "due", "diagnosis_ref", "diagnosis_paid", "diagnosis_fen", "diagnosis_refund_fen",
    "retest_ref", "retest_paid", "retest_fen", "retest_refund_fen", "finance_ref",
)


def summarize(rows, through):
    clients, receipts = set(), set()
    cohort = []

    def reference(value):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
            raise ValueError("请使用脱敏编号")

    def settlement(row, kind):
        receipt = row[kind + "_ref"]
        reference(receipt)
        if receipt in receipts:
            raise ValueError("到账凭据重复")
        receipts.add(receipt)
        paid = date.fromisoformat(row[kind + "_paid"])
        amount, refund = (int(row[kind + suffix]) for suffix in ("_fen", "_refund_fen"))
        if paid > through or not 0 <= refund <= amount or amount <= 0:
            raise ValueError("到账日期或金额不符")
        return paid, amount - refund

    for index, row in enumerate(rows, 2):
        try:
            if set(row) != set(FIELDS) or None in row.values():
                raise ValueError("缺少字段")
            client = row["client_ref"]
            reference(client)
            reference(row["finance_ref"])
            if client in clients:
                raise ValueError("同一客户只提交首次诊断")
            clients.add(client)
            due = date.fromisoformat(row["due"])
            paid, initial = settlement(row, "diagnosis")
            if paid > due:
                raise ValueError("诊断到账晚于到期日")
            net = 0
            if any(row[key] for key in FIELDS if key.startswith("retest_")):
                renewed, net = settlement(row, "retest")
                if renewed < paid:
                    raise ValueError("复测早于首笔诊断")
            if due <= through and initial > 0:
                cohort.append((due, index, net))
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"第 {index} 行：核对脱敏编号、日期、金额、重复凭据及复测字段") from exc

    first = sorted(cohort)[:5]
    count = sum(net > 0 for _, _, net in first)
    return {
        "through": through.isoformat(), "eligible": len(cohort), "first_group": len(first),
        "net_paid_retests": count, "retest_net_fen": sum(net for _, _, net in first),
        "threshold_met": len(first) == 5 and count >= 2,
        "basis": "仅核算输入清单；不验证渠道真实性，不开放订阅",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--through", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    if args.through > datetime.now(timezone.utc).date():
        parser.error("统计截止日不可在未来")
    try:
        with args.input.open(encoding="utf-8-sig", newline="") as fp:
            reader = csv.DictReader(fp)
            if reader.fieldnames != list(FIELDS):
                parser.error("请使用原始模板表头")
            result = summarize(reader, args.through)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["threshold_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
