"""Private original candidate pair. Never copied into version or release metadata."""

import secrets

from fastapi import HTTPException

from backend.models.geo_trusted_models import GEOGenerationJob
from backend.services import geo_editorial


def create(metadata):
    pair = metadata.get("_candidates")
    if not pair or len(pair) != 2:
        return None
    return {"pair": pair, "flip": secrets.randbelow(2), "votes": {}}


def public(report):
    if not report or "_resume" in report:
        return None
    return {k: v for k, v in report.items() if k not in ("_ballot", "_editor_reviews")}


def locked(db, batch, job_id, version_id):
    _, job, current = geo_editorial.latest(db, batch, job_id)
    if current.id != version_id:
        raise HTTPException(409, "当前版本已变化")
    geo_editorial.live_snapshot(db, batch, current)
    db.refresh(job, with_for_update=True)
    ballot = (job.quality_report or {}).get("_ballot")
    if not ballot:
        raise HTTPException(404, "没有可比较的双稿")
    return job, ballot, current


def pending(db, version, uid):
    if not (
        (version.quality_report or {})
        .get("generation_metadata", {})
        .get("writing", {})
        .get("comparison")
        or {}
    ).get("shared_plan"):
        return False
    job = db.get(GEOGenerationJob, version.generation_job_id)
    if (
        not job
        or job.asset_version_id != version.id
        or job.user_id != version.user_id
        or job.user_id == uid
    ):
        return False
    ballot = (job.quality_report or {}).get("_ballot")
    return bool(ballot and str(uid) not in ballot["votes"])


def blind(ballot):
    return [
        {k: ballot["pair"][i ^ ballot["flip"]][k] for k in ("title", "content")}
        for i in range(2)
    ]


def vote(db, job, ballot, uid, answer):
    if str(uid) in ballot["votes"]:
        raise HTTPException(409, "已提交，请刷新")
    result = {"choice": "skip"}
    if answer.choice != "skip":
        if not answer.note or answer.a is None or answer.b is None:
            raise HTTPException(422, "请评完两稿并填写理由")
        grades = [answer.a.model_dump(), answer.b.model_dump()]
        result = {
            "choice": (int(answer.choice == "B") ^ ballot["flip"]) + 1
            if answer.choice != "tie"
            else "tie",
            "grades": [grades[i ^ ballot["flip"]] for i in range(2)],
            "note": answer.note,
        }
    updated = {**ballot, "votes": {**ballot["votes"], str(uid): result}}
    job.quality_report = {**job.quality_report, "_ballot": updated}
    db.commit()


def summary(ballot):
    return {
        "candidates": ballot["pair"],
        "bias": bias([r["score"] for r in ballot["pair"]], ballot["votes"]),
        "feedback": [v for v in ballot["votes"].values() if v["choice"] != "skip"],
    }


def bias(scores, votes):
    """Signed delta is machine minus the mean of three 1–5 ratings scaled to 100."""
    count = comparable = agree = 0
    gaps = []
    for vote in votes.values():
        if vote["choice"] == "skip" or len(scores) != 2:
            continue
        count += 1
        if vote["choice"] != "tie" and scores[0] != scores[1]:
            comparable += 1
            agree += int(vote["choice"] == scores.index(max(scores)) + 1)
        for score, g in zip(scores, vote["grades"]):
            gaps.append(
                score - (g["fidelity"] + g["clarity"] + g["substance"]) * 20 / 3
            )
    return {
        "count": count,
        "comparable": comparable,
        "agree": agree,
        "delta": round(sum(gaps) / len(gaps), 2) if gaps else None,
        "mae": round(sum(map(abs, gaps)) / len(gaps), 2) if gaps else None,
    }


def combine(pair, base, choices, depth):
    from backend.services.geo_chapters import NUMBERS, split

    title = pair[base - 1]["title"]
    if not choices:
        return title, pair[base - 1]["content"]
    try:
        left, right = [split(c["content"], depth) for c in pair]
    except (ValueError, KeyError) as exc:
        raise HTTPException(422, "原稿无法按章拆分") from exc
    prefix, headings, _ = left
    if left[:2] != right[:2] or len(choices) != len(headings):
        raise HTTPException(422, "依据和大纲必须一致，请为每一章选稿")
    return title, prefix + "\n\n".join(
        f"第{NUMBERS[i]}章：{heading}\n\n{(left, right)[choices[i] - 1][2][i]}"
        for i, heading in enumerate(headings)
    )


def compose(db, batch, body):
    from backend.models.geo_trusted_models import GEOEditorBuffer

    job, ballot, v = locked(db, batch, body.job, body.version)
    if job.asset_version_id != v.id or v.approval_status != "draft":
        raise HTTPException(409, "只能从未修改的初稿选稿")
    if db.query(GEOEditorBuffer.id).filter_by(version_id=v.id).first():
        raise HTTPException(409, "请先处理暂存的编辑内容")
    title, content = combine(
        ballot["pair"], body.base, body.chapters, job.input_params.get("depth")
    )
    changed = (title, content) != (v.title, v.content)
    action = geo_editorial.ReviewAction(
        action="save", version_id=v.id, title=title, content=content
    )
    if body.apply:
        if not changed:
            raise HTTPException(409, "与现稿相同，无需保存")
        geo_editorial.change(db, batch, job.id, action, commit=False, require_pass=True)
        _, _, draft = geo_editorial.latest(db, batch, job.id)
        result = {"version": draft.id}
        db.commit()
        return result
    report = geo_editorial.revise(
        geo_editorial.GEOAssetReviewService(db),
        job,
        v,
        action,
        geo_editorial.live_snapshot(db, batch, v),
        preview=True,
    )
    issues = [k for k, g in report["gates"].items() if not g["passed"]]
    if not report["overall_passed"]:
        issues.extend((report.get("semantic_review") or {}).get("conflicts", []))
        if not issues:
            issues.append("未通过内容与结构复核")
    if (report.get("core_eeat") or {}).get("verdict") == "BLOCK":
        issues.append("core_eeat")
    return {
        "title": title,
        "content": content,
        "changed": changed,
        "passed": not issues,
        "issues": issues,
        "units": report["generation_metadata"]["writing"].get("prose_units"),
    }


def calibration(rows):
    """Equal weight per job, not per reviewer. Never feed back into published grades."""
    from statistics import mean

    dimensions = ("fidelity", "clarity", "substance")
    grades = {key: [] for key in dimensions}
    samples = []
    machine = []
    evaluations = []
    for row in rows:
        scores = [row.first_score, row.second_score]
        if None in scores or not row.votes:
            continue
        votes = {k: v for k, v in row.votes.items() if v.get("choice") != "skip"}
        if not votes:
            continue
        samples.append(bias(scores, votes))
        machine.append(mean(scores))
        evaluations.append(
            [
                (score, mean(grade[k] for k in dimensions) * 20)
                for v in votes.values()
                for score, grade in zip(scores, v["grades"], strict=True)
            ]
        )
        for key in dimensions:
            grades[key].append(
                mean(g[key] for v in votes.values() for g in v["grades"])
            )
    delta = mean(s["delta"] for s in samples) if samples else None
    # Hold out every reviewer and both candidates of the test job together.
    held_out = []
    if len(samples) >= 5:
        for i, pairs in enumerate(evaluations):
            offset = mean(s["delta"] for j, s in enumerate(samples) if j != i)
            held_out.append(
                mean(
                    abs(max(0, min(100, score - offset)) - rating)
                    for score, rating in pairs
                )
            )
    return {
        "held_out_mae": round(mean(held_out), 2) if held_out else None,
        "jobs": len(samples),
        **{
            key: sum(s[key] for s in samples)
            for key in ("count", "comparable", "agree")
        },
        "delta": round(delta, 2) if samples else None,
        "mae": round(mean(s["mae"] for s in samples), 2) if samples else None,
        "dimensions": {k: round(mean(v), 2) for k, v in grades.items() if v},
        "machine": round(mean(machine), 2) if samples else None,
        "preview": round(max(0, min(100, mean(machine) - delta)), 2)
        if len(samples) >= 5
        else None,
    }
