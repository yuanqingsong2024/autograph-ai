"""Offline production-path evaluation; synthetic cases only. No customer or cloud inputs."""

import argparse
import json
import math
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx

from backend.scripts.compare_geo_models import CASES, grade
from backend.services.geo_features import DESKS
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.geo_writing import overlap, shingles
from backend.services.sampling.adapters.generation import ModelManagerGenerationAdapter

SAMPLES = [
    *CASES,
    (
        "教育",
        "星澄写作课每周几开课，作业怎么提交？",
        "星澄写作课每周六开课。",
        "星澄写作课通过学习区提交作业。",
        "星澄摄影课使用纸质教材。",
    ),
    (
        "物流",
        "杉原快运的取件时段和签收方式？",
        "杉原快运每天下午取件。",
        "杉原快运需要本人签收。",
        "杉原仓库周日休息。",
    ),
    (
        "展览",
        "秋岚书展的布展时间和展位面积？",
        "秋岚书展周五开始布展。",
        "秋岚书展标准展位面积为9平方米。",
        "秋岚车展开设试驾区。",
    ),
    (
        "软件",
        "迁移到《青杉工作台》前如何确认导出格式与人员上限？",
        "青杉工作台允许导出PDF文件。",
        "青杉工作台最多支持8名成员。",
        "青杉邮箱支持日历同步。",
    ),
    (
        "制造",
        "采购《楚河机组》如何核对质保与额定功率？",
        "楚河机组保修期为12个月。",
        "楚河机组额定功率为5千瓦。",
        "楚河风扇有静音模式。",
    ),
    (
        "文旅",
        "准备去《玉泉美术馆》，如何安排闭馆日和预约渠道？",
        "玉泉美术馆每周一闭馆。",
        "玉泉美术馆通过官网预约。",
        "玉泉书城有咖啡区。",
    ),
    (
        "教育",
        "为在职学员核对《白帆设计课》的时长和上课方式。",
        "白帆设计课每次授课90分钟。",
        "白帆设计课采用线上直播。",
        "白帆画室设有储物柜。",
    ),
    (
        "物流",
        "发货前如何确认《晨汐专线》的截单时间和计费依据？",
        "晨汐专线每天中午截单。",
        "晨汐专线按实际重量计费。",
        "晨汐同城支持夜间配送。",
    ),
    (
        "展览",
        "参展商应如何核对《竹海工艺展》的进场证件及撤展日？",
        "竹海工艺展凭工作证进场。",
        "竹海工艺展周日撤展。",
        "竹海灯会提供地图。",
    ),
]


def trial(index, *, chapters=False):
    case = (index // 2) % len(SAMPLES)
    sector, question, a, b, noise = SAMPLES[case]
    industry = list(DESKS)[case % len(DESKS)]
    long = index % 2 == 0
    candidates = [a, noise, b]
    if case >= 6:
        candidates.extend(["北街书店周末营业。", "远松画廊提供讲解服务。"])
    shift = case % len(candidates)
    facts = [
        {"entry_type": "fact", "revision_id": i, "content": q, "source_ids": [i]}
        for i, q in enumerate(candidates[shift:] + candidates[:shift], 1)
    ]
    snapshot = SimpleNamespace(
        snapshot_hash="synthetic", member_manifest={"members": facts}
    )
    params = {"questions": [question], "style": ""}
    if long:
        params["industry"] = industry
        if chapters:
            params["longform"] = True
    row = {
        "index": index,
        "case": case,
        "sector": sector,
        "long": long,
        "passed": False,
    }
    started = time.monotonic()
    try:
        draft = ModelManagerGenerationAdapter().generate(
            "article", snapshot, [1], params
        )
        report = GEOQualityGateService().evaluate(snapshot, draft, "article")
        route = draft["metadata"]["route"]
        body = draft["content"]
        metrics = grade(body, [a, b], noise)
        metrics["irrelevant"] = any(q in body for q in candidates if q not in (a, b))
        clean = not any(
            metrics[k] for k in ("irrelevant", "repeated", "new_numbers", "prohibited")
        )
        bindings = draft["structured_fields"]["facts"]
        supported = all(
            f["text"] in body.splitlines()[f["paragraph"] - 1] for f in bindings
        )
        row.update(
            metrics,
            model=route["selected"],
            fallback=bool(route["prior"]),
            inputs=route["evidence_count"],
            tokens=draft["metadata"]["cost_summary"]["tokens"],
            passed=bool(
                clean
                and supported
                and metrics["hits"] == 2
                and report["overall_passed"]
                and (not long or len(body) >= 400)
                and (not chapters or (len(body) >= 800 and draft["metadata"]["writing"]["sections"] == 5))
            ),
        )
        if long and index < len(SAMPLES) * 2:
            row["sample"] = body
    except Exception as exc:  # noqa: BLE001 - every failed attempt must count in the trial
        row["error"] = type(exc).__name__
    row["ms"] = round((time.monotonic() - started) * 1000)
    return row


def capacity(rows, seconds):
    if not rows or seconds <= 0:
        raise ValueError("缺少测试结果")
    passed = [r for r in rows if r["passed"]]
    latency = sorted(r["ms"] for r in rows)
    rate = len(passed) * 3600 / seconds
    return {
        "total": len(rows),
        "passed": len(passed),
        "seconds": round(seconds, 2),
        "median_ms": statistics.median(latency),
        "p95_ms": latency[math.ceil(len(rows) * 0.95) - 1],
        "fallback": sum(bool(r.get("fallback")) for r in rows),
        "observed_per_hour": round(rate, 1),
        "suggested_per_hour": math.floor(rate * 0.6),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=900)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 14400:
        parser.error("duration must be 1–14400 seconds")
    os.environ.update(GEO_GENERATION_MODE="ollama", GEO_LOCAL_STYLE="auto")
    port = int(os.environ.get("GEO_OLLAMA_PORT", "11434"))
    start = time.monotonic()
    rows, sizes, first = [], [], {}
    with (
        ThreadPoolExecutor(max_workers=2) as pool,
        httpx.Client(trust_env=False, timeout=5) as client,
    ):
        while time.monotonic() - start < args.seconds or len(rows) < 2 * len(SAMPLES):
            for row in pool.map(trial, range(len(rows), len(rows) + 2)):
                if "sample" in row:
                    grams = shingles(row["sample"])
                    if row["sector"] in first:
                        row["same_sector_overlap"] = overlap(
                            first[row["sector"]], grams
                        )
                    else:
                        first[row["sector"]] = grams
                rows.append(row)
                print(json.dumps(row, ensure_ascii=False), flush=True)
            response = client.get(f"http://127.0.0.1:{port}/api/ps")
            response.raise_for_status()
            sizes.append(
                sum(
                    m["size"]
                    for m in response.json()["models"]
                    if m["name"] in ("geo-qwen:7b", "geo-qwen:14b")
                )
            )
            if len(rows) >= 4 and all("error" in r for r in rows[-4:]):
                break
    stats = capacity(rows, time.monotonic() - start)
    print(json.dumps(dict(stats, max_loaded=max(sizes))))
    return int(stats["passed"] != len(rows) or stats["seconds"] < args.seconds)


if __name__ == "__main__":
    raise SystemExit(main())
