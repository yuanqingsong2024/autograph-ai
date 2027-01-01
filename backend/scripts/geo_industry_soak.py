"""Run a full cycle of six synthetic deep-writing briefs, without a customer database."""

import argparse
import json
import os
import time
from types import SimpleNamespace

from backend.scripts.geo_benchmark import SAMPLES
from backend.services.geo_copydesk import LENSES
from backend.services.geo_depth import capacity
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter

EXTENDED = [
    (
        "租赁",
        "溪岸会议室的预约方式和场地容量？",
        "溪岸会议室通过电话预约。",
        "溪岸会议室容量为20人。",
        "溪岸餐厅有包间。",
    ),
    (
        "档案",
        "明桥档案馆的开放时间和文档格式？",
        "明桥档案馆每周二开放。",
        "明桥档案馆接收PDF文档。",
        "明桥图书馆有自习室。",
    ),
]
TRIALS = [*SAMPLES, *EXTENDED]
LONG_CASES = [
    (
        "印刷",
        "云岚印务的收稿格式与打样方式？",
        "云岚印务接收PDF文件。",
        "云岚印务提供纸质打样。",
        "云岚书店接受预订。",
    ),
    (
        "园艺",
        "松溪苗圃的预约时间及取苗方式？",
        "松溪苗圃每周三开放预约。",
        "松溪苗圃支持到场取苗。",
        "松溪公园有步道。",
    ),
]
EXTRA_CASES = [
    (
        "摄影",
        "青云影室的取片方式和预约日期？",
        "青云影室通过邮件交付照片。",
        "青云影室每周三开放预约。",
        "青云画室提供颜料。",
    ),
    (
        "仓储",
        "星桥仓库的交接时间和入库材料？",
        "星桥仓库每周五办理交接。",
        "星桥仓库入库需携带清单。",
        "星桥商店出售文具。",
    ),
]
ALL_SAMPLES = [*TRIALS, *LONG_CASES, *EXTRA_CASES]


def run(
    index,
    target=2000,
    *,
    strict=False,
    compare=False,
    trial=1,
    preferred=None,
    auto=False,
):
    sector, question, a, b, _ = ALL_SAMPLES[index]
    if preferred not in (None, "geo-qwen:7b", "geo-qwen:14b"):
        raise ValueError("只支持本机深度模型")
    # Model preference only: never supply a plan, prose or saved chapter.
    route = {"model": preferred, "target": target} if preferred else {}
    industry = list(LENSES)[index % 6] if index < len(SAMPLES) else None
    row = {
        "case": index,
        "trial": trial,
        "target": target,
        "model": os.getenv("GEO_DEEP_MODEL", "geo-qwen:7b"),
        "industry": industry,
        "sector": sector,
        "passed": False,
    }
    start = time.monotonic()
    facts = [
        {"content": q, "entry_type": "fact", "source_ids": [i], "revision_id": i}
        for i, q in enumerate([a, b], 1)
    ]
    snap = SimpleNamespace(
        snapshot_hash="synthetic", member_manifest={"members": facts}
    )
    try:
        doc = ModelManagerGenerationAdapter().generate(
            "article",
            snap,
            [1],
            {
                "depth": target,
                "_checkpoint": (route, None, trial),
                "industry": industry,
                "questions": [question],
                "_rules": {
                    **({"strict": True} if strict else {}),
                    **({"auto_route": True} if compare or auto else {}),
                    **({"compare": True} if compare else {}),
                    "cadence": "brief" if index % 2 else "analysis",
                },
                "_voice": {
                    "tone": "expert" if index % 2 == 0 and not compare else "practical"
                },
            },
        )
        report = GEOQualityGateService().evaluate(snap, doc, "article")
        body = doc["content"]
        writing = doc["metadata"]["writing"]
        quoted = body.startswith(
            (
                "原文依据\n\n" + a + "\n\n" + b + "\n\n",
                "原文依据\n\n" + b + "\n\n" + a + "\n\n",
            )
        )
        row.update(
            meter=(doc["metadata"].get("route") or {}).get("meter"),
            model_wait_ms=(doc["metadata"].get("route") or {}).get("model_wait_ms", 0),
            chapter_stats=writing.get("chapter_stats", []),
            chars=len(body),
            strict=strict,
            units=writing.get("prose_units"),
            model=doc["metadata"]["model_version"],
            outline=writing["outline"],
            filtered=writing["filtered"],
            recoveries=writing["recoveries"],
            chapter_rescues=writing.get("chapter_rescues", 0),
            primary_fills=writing.get("primary_fills", 0),
            prior_models=(doc["metadata"].get("route") or {}).get("prior", []),
            quality_rewrites=writing.get("quality_rewrites", 0),
            copy_review=writing.get("copy_review", {}),
            latency_ms=writing.get("latency_ms"),
            early_cuts=writing.get("early_cuts", 0),
            coverage=writing.get("coverage"),
            comparison=writing.get("comparison"),
            candidates=doc["metadata"].get("_candidates", []),
            inspection=writing.get("inspection"),
            roadmap=writing.get("roadmap"),
            semantic_cuts=writing.get("semantic_cuts"),
            scores=report["scores"],
            repaired=writing["repaired"],
            rewrites=writing["rewrites"],
            cadence=writing["cadence"],
            usage=doc["metadata"]["cost_summary"],
            review=report.get("semantic_review"),
            title=doc["title"],
            sample=body,
            entities=doc["structured_fields"]["entities"],
            passed=bool(
                quoted
                and (
                    target <= writing["prose_units"] <= target * 112 // 100
                    if strict
                    else max(2000, target * 0.88) <= len(body) <= 5000
                )
                and len(set(writing["outline"])) == {2000: 5, 3500: 7, 5000: 10}[target]
                and report["overall_passed"]
                and report["scores"]["citation"] == 100
            ),
        )
    except Exception as exc:  # noqa: BLE001 - count each failed inference
        row["meter"] = getattr(exc, "local_usage", None)
        row["error"] = type(exc).__name__
        if isinstance(exc, ValueError):
            row["reason"] = str(exc)[:80]
    row["seconds"] = round(time.monotonic() - start, 2)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--case", type=int, choices=range(len(SAMPLES)))
    parser.add_argument("--target", type=int, choices=[2000, 3500, 5000], default=2000)
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run paired software/3500 and manufacturing/5000 trials on both local models",
    )
    args = parser.parse_args()
    if args.compare and (args.case is not None or args.target != 2000):
        parser.error("--compare fixes its own cases and targets")
    failed = False
    with capacity() as acquired:
        if not acquired:
            parser.error("模型槽位忙")
        previous = os.environ.get("GEO_DEEP_MODEL")
        tests = [
            (index, args.target, previous)
            for index in (range(6) if args.case is None else [args.case])
        ]
        if args.compare:
            tests = [
                (i, target, model)
                for model in ("geo-qwen:7b", "geo-qwen:14b")
                for i, target in ((0, 3500), (1, 5000))
            ]
        saved = {
            key: os.getenv(key)
            for key in ("GEO_GENERATION_MODE", "GEO_LOCAL_STYLE", "GEO_DEEP_MODEL")
        }
        try:
            os.environ.update(GEO_GENERATION_MODE="ollama", GEO_LOCAL_STYLE="auto")
            for _ in range(args.rounds):
                for index, target, model in tests:
                    if model:
                        os.environ["GEO_DEEP_MODEL"] = model
                    row = run(index, target)
                    print(json.dumps(row, ensure_ascii=False), flush=True)
                    failed |= not row["passed"]
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
