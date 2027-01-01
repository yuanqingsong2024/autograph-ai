"""四周导航复核。只读脱敏汇总，不读取生产库，不自动改菜单或权益。"""
import argparse
import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = {"/dashboard", "/geo/promotion", "/settings", "/profile", "/messages", "/brand-profile"}
QUOTAS = {
    "/creation-center": "ai_generation", "/seo/keywords": "keyword_expand",
    "/seo/website-audit": "website_audit", "/geo/site-audit": "website_audit",
    "/seo/technical": "technical_seo", "/geo/chat": "geo_chat", "/geo/eeat": "eeat_analyze",
    "/geo/analyze": "geo_score", "/geo/ai-visibility": "ai_visibility_sample",
    "/geo/citability": "citation_check", "/geo/citation-tracker": "citation_check",
}
WEEKS = ("week1", "week2", "week3", "week4")
FIELDS = ("route", "start", *WEEKS, "orgs_28d", "deliveries", "contract", "maintenance_hours")


def decide(row, protected, through):
    if protected or row.get("contract") == "yes":
        return "保留：核心或权益相关"
    if row.get("contract") != "no" or not all(row.get(k) for k in FIELDS):
        return "待核对"
    try:
        usage = [int(row[key]) for key in WEEKS]
        orgs, deliveries = int(row["orgs_28d"]), int(row["deliveries"])
        hours = float(row["maintenance_hours"])
        start = date.fromisoformat(row["start"])
    except ValueError:
        return "数据异常"
    if (start + timedelta(days=27) != through or min(*usage, orgs, deliveries) < 0
            or not 0 <= hours < float("inf") or orgs > sum(usage) or bool(orgs) != bool(sum(usage))):
        return "数据异常"
    if deliveries or orgs > 1 or sum(usage) > 3:
        return "保留：使用或交付"
    return "可折叠：须人工确认"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=date.fromisoformat, required=True, help="最后一个完整观测日")
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    sidebar = (ROOT / "frontend/src/layout/components/Sidebar.vue").read_text(encoding="utf-8")
    routes = re.findall(r'(?m)^\s+to="(/[^"]+)"', sidebar)
    if not routes or len(routes) != len(set(routes)):
        parser.error("请先核对完整导航清单")
    plans = json.loads((ROOT / "pricing.json").read_text(encoding="utf-8"))["quota_features"]["by_plan"]
    supplied = {}
    if args.input:
        with args.input.open(encoding="utf-8-sig", newline="") as fp:
            for item in csv.DictReader(fp):
                route = item["route"]
                if route not in routes or route in supplied:
                    parser.error("重复或未知入口")
                supplied[route] = item
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow((*FIELDS, "quota_reference", "decision"))
    for route in routes:
        row = supplied.get(route, {"route": route, "start": (args.through - timedelta(days=27)).isoformat()})
        quota = QUOTAS.get(route)
        linked = quota and any(quota in config for plan, config in plans.items() if plan != "free")
        decision = decide(row, route in CORE or linked, args.through)
        if decision == "数据异常":
            parser.error(f"{route} 周期或计数异常")
        cells = [row.get(key, "") or "" for key in FIELDS]
        if any(cell.lstrip().startswith(("=", "+", "-", "@")) for cell in cells):
            parser.error("仅接受汇总值")
        writer.writerow((*cells, quota or "", decision))


if __name__ == "__main__":
    main()
