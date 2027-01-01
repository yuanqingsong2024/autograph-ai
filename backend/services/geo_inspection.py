"""Bounded, explainable signals for local editing. These are not proof of truth."""

import re
from collections import Counter

from backend.services.geo_argument import concepts
from backend.services.geo_copydesk import HEADING
from backend.services.geo_writing import normalized, semantics

HOLLOW = re.compile(
    r"众所周知|毋庸置疑|显而易见的是|总而言之|综上所述|不容忽视|起到至关重要的作用|进行深入的分析|具有重要的意义|提供有力的支持"
)
OBJECT = re.compile(
    r"时间|地点|金额|文件|样表|清单|日期|原文|材料|步骤|规格|方式|来源|证据|范围|凭证|小时|尺寸|课程|课时|名单|席位|面积|时段|取件|交接|规则|合同|参数|工况|保修|名额|预约|版本|条件|场地|发票"
)
ACTION = re.compile(
    r"核实|确认|比较|对比|核对|询问|检查|记录|对照|比较|若|假设|是否|区分|查阅|请教|查验|验证|收集|留存|要求"
)


def analyse(text, quotes=(), overlap=0):
    headings = list(HEADING.finditer(text))
    chapters = []
    openings = Counter()
    for i, h in enumerate(headings):
        prose = text[
            h.end() : headings[i + 1].start() if i + 1 < len(headings) else None
        ]
        for q in quotes:
            if q:
                prose = prose.replace(q, "")
        lines = [
            s.strip() for s in re.split("[。！？\\n]", prose) if len(normalized(s)) >= 6
        ]
        specific = sum(
            bool(ACTION.search(s) and (OBJECT.search(s) or len(concepts(s)) >= 2))
            for s in lines
        )
        filler = sum(bool(HOLLOW.search(s)) for s in lines)
        conflicts = semantics(prose, [{"content": q} for q in quotes])["conflicts"]
        repeated = 0
        for line in lines:
            openings[line[:6]] += 1
            repeated += int(openings[line[:6]] > 2)
        fixes = []
        if conflicts:
            fixes.append("冲突待核对：" + conflicts[0][:48])
        if filler or repeated:
            fixes.append("删除套话或重复句首，换成具体的对照和反例")
        if not lines or specific * 4 < len(lines):
            fixes.append("补充要核验的对象、判断条件和可查凭证")
        chapters.append(
            {
                "chapter": i + 1,
                "total": len(lines),
                "specific": specific,
                "filler": filler,
                "repeated": repeated,
                "fixes": fixes,
            }
        )
    total = sum(c["total"] for c in chapters)
    density = round(100 * sum(c["specific"] for c in chapters) / max(1, total))
    penalty = min(
        12,
        sum(c["repeated"] + c["filler"] + int(bool(c["fixes"])) for c in chapters)
        + overlap // 5,
    )
    return {
        "density": density,
        "chapters": chapters,
        "penalty": penalty,
        "overlap": overlap,
    }


def progress(jobs, estimate):
    """Job-equivalent work; checkpoints are provisional until the version commits."""
    import time

    finished = blocked = 0
    partial = 0.0
    for job in jobs:
        if job.status in ("succeeded", "failed", "cancelled"):
            finished += 1
            continue
        if job.status not in ("running", "queued"):
            blocked += 1
        total = {2000: 5, 3500: 7, 5000: 10}.get((job.input_params or {}).get("depth"))
        if total:
            saved = (job.quality_report or {}).get("_resume") or {}
            partial += min(len(saved.get("chapters", [])), total) / (total + 1)
    return {
        "finished": finished,
        "blocked": blocked,
        "percent": int(100 * (finished + partial) / len(jobs)) if jobs else 0,
        "expected_at": int(time.time()) + estimate["seconds"]
        if estimate and not blocked
        else None,
    }


def eta(jobs):
    """Simulate a local slot pool using completed tasks in this batch only."""
    import os
    import time
    from datetime import UTC
    from math import ceil
    from statistics import median

    from backend.services import geo_depth

    samples = {}
    pending = []
    for job in jobs:
        params = job.input_params or {}
        key = (
            job.generation_type,
            params.get("depth"),
            bool((params.get("_rules") or {}).get("compare")),
        )
        if job.status in ("running", "queued"):
            pending.append((key, job))
        elif job.status == "succeeded" and job.started_at and job.completed_at:
            duration = (job.completed_at - job.started_at).total_seconds()
            if duration > 0:
                samples.setdefault(key, []).append(duration)
    if not pending:
        return None
    fallback = 0
    slots = geo_depth.limits()[1] if os.getenv("GEO_GENERATION_MODE") == "ollama" else 1
    lanes = [0.0] * slots
    sequential = 0
    delayed = 0
    # Delayed jobs shouldn't hold up runnable work or report an ETA before release.
    now = time.time()

    def release(row):
        job = row[1]
        return (
            (job.input_params or {}).get("_not_before", 0)
            if job.status == "queued"
            else 0
        )

    def schedule(row):
        job = row[1]
        return (
            job.status != "running",
            max(0, release(row) - now),
            -(job.input_params or {}).get("_priority", 0),
        )

    for key, job in sorted(pending, key=schedule):
        delay = max(0, release((key, job)) - now)
        delayed += int(delay > 0)
        params = {
            **(job.input_params or {}),
            "_resume_model": (
                (getattr(job, "quality_report", None) or {}).get("_resume") or {}
            ).get("model"),
        }
        weight = geo_depth.execution_weight(params, slots) if slots > 1 else 1
        if key in samples:
            duration = median(samples[key])
        else:
            fallback += 1
            duration = (key[1] / 2000 * 120 * (2 if key[2] else 1)) if key[1] else 30
        if job.status == "running" and job.started_at:
            start = job.started_at
            if not start.tzinfo:
                start = start.replace(tzinfo=UTC)
            duration -= max(0, time.time() - start.timestamp())
        lanes.sort()
        duration = max(1, duration)
        start_time = max(delay, lanes[weight - 1])
        lanes[:weight] = [start_time + duration] * weight
        sequential = max(sequential, delay) + duration
    estimate = {
        "seconds": ceil(max(lanes)),
        "pending": len(pending),
        "fallback": fallback,
    }
    if slots > 1 or delayed:
        estimate.update(slots=slots, serial_seconds=ceil(sequential), delayed=delayed)
    return estimate


# Match concrete terms from the selected excerpts only. A mention is not a citation.
ANCHORS = re.compile(
    r"席位|成员|导出|文档|样表|扬程|保修|质保|开放|预约|开课|课程|作业|提交|学习区|取件|签收|展位|面积|布展|时间|期限|交接|设备|费用|价格|容量|服务|规格|参数|日期|培训|交付|合同|验收|许可|CSV|PDF",
    re.IGNORECASE,
)


def coverage(text, quotes):
    terms = [{m.group().lower() for m in ANCHORS.finditer(q)} for q in quotes]
    headings = list(HEADING.finditer(text))
    linked = set()
    matched = 0
    total = 0
    rows = []
    for i, h in enumerate(headings):
        body = text[
            h.end() : headings[i + 1].start() if i + 1 < len(headings) else None
        ]
        for q in quotes:
            if q:
                body = body.replace(q, "")
        evidence = set()
        for sentence in re.split(r"[。！？\n]", body):
            if len(normalized(sentence)) < 6:
                continue
            total += 1
            words = {m.group().lower() for m in ANCHORS.finditer(sentence)}
            refs = {n for n, t in enumerate(terms, 1) if words & t}
            if refs:
                matched += 1
                evidence.update(refs)
        linked.update(evidence)
        rows.append(sorted(evidence))
    return {
        "available": len(terms),
        "linked": len(linked),
        "chapters": rows,
        "sentences": matched,
        "total": total,
    }
