"""Bounded loopback-only endurance run. Never contacts cloud providers, queues, or storage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import statistics
import time
from types import SimpleNamespace

import httpx

from backend.scripts.compare_geo_models import CASES, grade
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter


def trial(i):
    sector, question, a, b, noise = CASES[i % 3]
    facts = [dict(entry_type="fact", content=q, revision_id=n, source_ids=[n])
             for n, q in enumerate((a, noise, b), 1)]
    snap = SimpleNamespace(snapshot_hash="synthetic", member_manifest={"members": facts})
    guide = i % 2 == 0
    expected = "geo-qwen:14b" if guide else "geo-qwen:7b"
    row = dict(index=i, sector=sector, expected=expected, passed=False)
    params = dict(questions=[question], style="")
    if guide:
        params["industry"] = ["software", "manufacturing", "travel"][i % 3]
    start = time.monotonic()
    try:
        result = ModelManagerGenerationAdapter().generate("article", snap, [1], params)
        report = GEOQualityGateService().evaluate(snap, result, "article")
        metrics = grade(result["content"], (a, b), noise)
        route = result["metadata"]["route"]
        clean = not any(metrics[k] for k in ("irrelevant", "repeated", "new_numbers", "prohibited"))
        row.update(metrics, model=route["selected"], fallback=bool(route["prior"]),
                   passed=clean and metrics["hits"] == 2 and report["overall_passed"]
                   and (not guide or metrics["chars"] >= 400))
    except Exception as exc:
        row["error"] = type(exc).__name__
    return dict(row, ms=round((time.monotonic()-start)*1000))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=600)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 14400:
        parser.error("duration must be 1–14400 seconds")
    os.environ.update(GEO_GENERATION_MODE="ollama", GEO_LOCAL_STYLE="auto")
    port = int(os.environ.get("GEO_OLLAMA_PORT", "11434"))
    rows, sizes = [], []
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool, httpx.Client(timeout=8, trust_env=False) as client:
        while time.monotonic()-start < args.seconds:
            for r in pool.map(trial, range(len(rows), len(rows)+2)):
                rows.append(r)
                print(json.dumps(r, ensure_ascii=False), flush=True)
            response = client.get(f"http://127.0.0.1:{port}/api/ps")
            response.raise_for_status()
            size = sum(m["size"] for m in response.json()["models"] if m["name"] in ("geo-qwen:7b","geo-qwen:14b"))
            sizes.append(size)
            print(json.dumps(dict(elapsed=round(time.monotonic()-start, 1), loaded_bytes=size)), flush=True)
            if len(rows) >= 4 and all("error" in row for row in rows[-4:]):
                break
    ms = sorted(row["ms"] for row in rows)
    elapsed = time.monotonic()-start
    failures = sum(not row["passed"] for row in rows)
    print(json.dumps(dict(total=len(rows), seconds=round(elapsed,2), failures=failures,
                          fallback=sum(bool(row.get("fallback")) for row in rows), max_loaded=max(sizes),
                          median_ms=statistics.median(ms), p95_ms=ms[math.ceil(len(rows)*.95)-1])))
    return int(bool(failures or elapsed < args.seconds))


if __name__ == "__main__":
    raise SystemExit(main())
