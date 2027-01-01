"""Bounded, repeatable local model load test; never invokes the provider or a database."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import statistics
import time
from types import SimpleNamespace

from backend.scripts.compare_geo_models import CASES, grade
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter
from backend.services.geo_writing import TEMPLATES


def trial(i):
    sector, question, first, second, other = CASES[i % len(CASES)]
    industry = list(TEMPLATES)[i % len(CASES)]
    facts = [dict(entry_type="fact", content=q, revision_id=n, source_ids=[n])
             for n, q in enumerate((first, other, second), 1)]
    snap = SimpleNamespace(snapshot_hash="synthetic", member_manifest={"members": facts})
    start = time.monotonic()
    row = dict(sector=sector, template=industry, passed=False)
    try:
        item = ModelManagerGenerationAdapter().generate(
            "article", snap, [1], {"style": "", "industry": industry, "questions": [question]})
        report = GEOQualityGateService().evaluate(snap, item, "article")
        metrics = grade(item["content"], (first, second), other)
        clean = not any(metrics[k] for k in ("irrelevant", "new_numbers", "prohibited", "repeated"))
        row.update(metrics, tokens=item["metadata"]["cost_summary"]["tokens"], checks=report["semantic_review"],
                   passed=report["overall_passed"] and clean and metrics["hits"] == 2 and metrics["chars"] >= 400)
        if i < len(CASES):
            row["sample"] = item["content"]
    except Exception as exc:
        row["error"] = type(exc).__name__
    return dict(row, ms=round(1000 * (time.monotonic() - start)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["geo-qwen:7b", "geo-qwen:14b"], default="geo-qwen:7b")
    parser.add_argument("--rounds", type=int, choices=range(1, 41), default=10)
    parser.add_argument("--concurrency", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--style", choices=["briefing", "guided"], default="briefing")
    args = parser.parse_args()
    if args.style == "guided" and args.model != "geo-qwen:14b":
        parser.error("guided 仅适用于 14B")
    os.environ.update(GEO_GENERATION_MODE="ollama", GEO_OLLAMA_MODEL=args.model, GEO_LOCAL_STYLE=args.style)
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        rows = []
        for row in pool.map(trial, range(args.rounds * len(CASES))):
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    latency = sorted(r["ms"] for r in rows)
    failures = sum(not r["passed"] for r in rows)
    print(json.dumps(dict(**vars(args), total=len(rows), failed=failures,
                          elapsed_seconds=round(time.monotonic()-start, 2),
                          median_ms=statistics.median(latency), p95_ms=latency[math.ceil(len(rows)*.95)-1])))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
