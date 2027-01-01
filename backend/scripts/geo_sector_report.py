"""Aggregate a complete geo_benchmark JSONL run without publishing prompts or copy."""

import argparse
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from backend.scripts.geo_benchmark import SAMPLES


def summarize(lines):
    records = [json.loads(line) for line in lines if line.strip()]
    if not records or not all(isinstance(r, dict) for r in records):
        raise ValueError("缺少逐次记录或汇总")
    last = records.pop()
    if (
        last.get("total") != len(records)
        or len(records) < 2 * len(SAMPLES)
        or len(records) % 2
    ):
        raise ValueError("不完整的行业或稿型覆盖")
    groups = defaultdict(list)
    for index, r in enumerate(records):
        case = index // 2 % len(SAMPLES)
        if (
            r.get("index") != index
            or r.get("case") != case
            or r.get("sector") != SAMPLES[case][0]
            or r.get("long") is not (index % 2 == 0)
            or not isinstance(r.get("passed"), bool)
            or type(r.get("ms")) is not int
            or r["ms"] < 0
        ):
            raise ValueError(f"记录 {index} 顺序或字段不符")
        if r["passed"] and (
            r.get("hits") != 2
            or r.get("new_numbers") != []
            or any(
                r.get(k) is not False for k in ("irrelevant", "repeated", "prohibited")
            )
        ):
            raise ValueError(f"记录 {index} 缺少合格依据")
        groups[r["sector"], r["long"]].append(r)
    passed = sum(r["passed"] for r in records)
    if last.get("passed") != passed:
        raise ValueError("合格计数不符")
    rows = []
    for (sector, long), items in groups.items():
        ms = sorted(r["ms"] for r in items)
        rows.append(
            dict(
                sector=sector,
                style="行业稿" if long else "短稿",
                count=len(ms),
                passed=sum(r["passed"] for r in items),
                both_quotes=sum(r.get("hits") == 2 for r in items),
                missing_grade=sum("hits" not in r for r in items),
                **{
                    k: sum(bool(r.get(k)) for r in items)
                    for k in (
                        "irrelevant",
                        "repeated",
                        "new_numbers",
                        "prohibited",
                        "fallback",
                    )
                },
                median_ms=statistics.median(ms),
                p95_ms=ms[math.ceil(len(ms) * 0.95) - 1],
            )
        )
    return {"total": len(records), "passed": passed, "groups": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8") as stream:
            report = summarize(stream)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["passed"] != report["total"])


if __name__ == "__main__":
    raise SystemExit(main())
