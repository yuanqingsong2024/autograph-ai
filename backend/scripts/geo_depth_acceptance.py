"""Synthetic offline acceptance through the production adapter and quality gate."""
import argparse
import json
import os
import time
from types import SimpleNamespace

from backend.scripts.geo_benchmark import SAMPLES
from backend.services.geo_depth import capacity
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter

CASES = {2000: (0, 5), 3500: (1, 7), 5000: (2, 10)}


def trial(target):
    index, chapters = CASES[target]
    sector, question, first, second, _ = SAMPLES[index]
    facts = [
        {"entry_type": "fact", "content": text, "revision_id": n, "source_ids": [n]}
        for n, text in enumerate((first, second), 1)
    ]
    snap = SimpleNamespace(snapshot_hash="synthetic", member_manifest={"members": facts})
    start = time.monotonic()
    doc = ModelManagerGenerationAdapter().generate(
        "article", snap, [1], {"questions": [question], "style": "", "depth": target}
    )
    report = GEOQualityGateService().evaluate(snap, doc, "article")
    body = doc["content"]
    outline = doc["metadata"]["writing"]["outline"]
    passed = (
        report["overall_passed"]
        and report["scores"]["citation"] == 100
        and all(text in body for text in (first, second))
        and max(2000, target * 0.88) <= len(body) <= 5000
        and len(set(outline)) == len(outline) == chapters
        and all("章：" + heading in body for heading in outline)
    )
    return {
        "sector": sector,
        "target": target,
        "chars": len(body),
        "chapters": chapters,
        "scores": report["scores"],
        "seconds": round(time.monotonic() - start, 2),
        "passed": passed,
        "title": doc["title"],
        "content": body,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, choices=CASES)
    args = parser.parse_args()
    os.environ["GEO_GENERATION_MODE"] = "ollama"
    failed = False
    with capacity() as acquired:
        if not acquired:
            parser.error("本机模型槽位忙，请稍后重试")
        for target in [args.target] if args.target else CASES:
            row = trial(target)
            print(json.dumps(row, ensure_ascii=False), flush=True)
            failed |= not row["passed"]
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
