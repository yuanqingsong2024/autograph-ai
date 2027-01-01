"""Private project diagnostics. Never put these fields in client exports."""
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import time

from fastapi import HTTPException

from backend.models.geo_trusted_models import (
    GEOAssetVersion, GEOContentAsset, GEODraftBatch, GEOGenerationJob, GEOHandoff,
    GEOKnowledgeRevision, GEOKnowledgeSource,
)
from backend.services.geo_generation_snapshot import generation_snapshot, UnavailableFacts, _utc
from backend.services.geo_writing import normalized, overlap, shingles


def knowledge(db, campaign, snapshot_id, q):
    if len(q) > 100:
        raise HTTPException(422, "检索词过长")
    try:
        snap = generation_snapshot(db, campaign.user_id, campaign.id, snapshot_id)
    except UnavailableFacts as exc:
        raise HTTPException(409, str(exc)) from exc
    facts = snap.member_manifest["members"]
    titles = dict(db.query(GEOKnowledgeSource.id, GEOKnowledgeSource.title).filter_by(
        user_id=campaign.user_id, knowledge_base_id=snap.knowledge_base_id).filter(
        GEOKnowledgeSource.id.in_({sid for f in facts for sid in f.get("source_ids", [])})).all())
    dates = dict(db.query(GEOKnowledgeRevision.id, GEOKnowledgeRevision.expires_at).filter_by(
        user_id=campaign.user_id).filter(GEOKnowledgeRevision.id.in_([f["revision_id"] for f in facts])).all())
    seen, rows = {}, []
    soon = datetime.now(timezone.utc) + timedelta(days=30)
    for f in facts:
        rid = f["revision_id"]
        expires = dates.get(rid)
        sources = [titles[s] for s in f.get("source_ids", []) if s in titles]
        key = normalized(f["content"])
        first = seen.setdefault(key, rid)
        if q.strip().casefold() not in " ".join([f["content"], f["entry_type"], *sources]).casefold():
            continue
        rows.append(dict(id=rid, text=f["content"], kind=f["entry_type"], sources=sources,
                         duplicate=first if first != rid else None,
                         expires=_utc(expires) if expires else None,
                         soon=bool(expires and _utc(expires) <= soon)))
    return dict(total=len(rows), items=rows[:100])


def costs(jobs):
    totals = {}
    for job in jobs:
        meta = (job.quality_report or {}).get("generation_metadata") or {}
        model = meta.get("model_version") or "未记录"
        usage = meta.get("cost_summary") or {}
        row = totals.setdefault(model, dict(model=model, jobs=0, requests=0, tokens=0, missing_tokens=0,
                                            known_usd=Decimal(0), estimated_usd=Decimal(0), unknown=0, retries=0))
        row["jobs"] += 1
        row["retries"] += max(0, job.attempt_count-1)
        row["requests"] += usage.get("requests") or 0
        row["tokens"] += usage.get("tokens") or 0
        row["missing_tokens"] += int(usage.get("tokens") is None)
        amount = usage.get("cost_usd", usage.get("amount"))
        if amount is None or usage.get("currency", "USD") != "USD":
            row["unknown"] += 1
            if usage.get("estimated_cost") is not None and usage.get("currency", "USD") == "USD":
                row["estimated_usd"] += Decimal(str(usage["estimated_cost"]))
        else:
            row["known_usd"] += Decimal(str(amount))
    return [{**r, "known_usd": str(r["known_usd"]), "estimated_usd": str(r["estimated_usd"])}
            for r in totals.values()]


def prose_grams(text, report):
    """Do not mistake mandatory literal quotations for duplicated original prose."""
    fields = (report or {}).get("structured_fields") or {}
    for quote in sorted({r.get("text", "") for r in fields.get("facts", [])}, key=len, reverse=True):
        if quote:
            text = text.replace(quote,"")
    body = normalized(text.replace("资料原文｜", ""))
    return shingles(body) if len(body) >= 60 else set()


def inspect_batch(db, batch):
    jobs = db.query(GEOGenerationJob).filter_by(user_id=batch.user_id, campaign_id=batch.campaign_id).filter(
        GEOGenerationJob.id.in_(batch.job_ids)).all()
    query = db.query(GEOAssetVersion.generation_job_id, GEOAssetVersion.content,
                     GEOAssetVersion.quality_report).join(
        GEOContentAsset, GEOContentAsset.current_version_id == GEOAssetVersion.id).filter(
        GEOContentAsset.campaign_id == batch.campaign_id, GEOContentAsset.user_id == batch.user_id,
        GEOAssetVersion.user_id == batch.user_id, GEOAssetVersion.generation_job_id.isnot(None))
    active = query.filter(GEOAssetVersion.generation_job_id.in_(batch.job_ids)).all()
    older = query.filter(~GEOAssetVersion.generation_job_id.in_(batch.job_ids)).order_by(
        GEOAssetVersion.id.desc()).limit(50).all()
    pairs, known = [], {}
    for job, text, report in [*active, *older]:
        grams = shingles(text)
        prose = prose_grams(text, report)
        for other, (original, previous, prior_prose) in known.items():
            score = 100 if text.strip() == original.strip() else overlap(grams, previous)
            prose_score = overlap(prose, prior_prose) if prose and prior_prose else None
            if score >= 80 or (prose_score is not None and prose_score >= 70):
                pairs.append(dict(job=other, similar=job, percent=score, prose=prose_score))
        if job in batch.job_ids:
            known[job] = (text, grams, prose)
    return dict(costs=costs(jobs), duplicates=sorted(pairs, key=lambda p: -max(p["percent"], p["prose"] or 0))[:30])


def queue(db, campaign, org_id):
    rows = db.query(GEOHandoff).join(GEODraftBatch, GEODraftBatch.id == GEOHandoff.batch_id).filter(
        GEODraftBatch.user_id == campaign.user_id, GEODraftBatch.campaign_id == campaign.id,
        GEODraftBatch.org_id == org_id, GEOHandoff.state.in_(("changes", "revising", "pending")),
    ).order_by(GEOHandoff.created).all()
    now = int(time.time())
    return [dict(batch=r.batch_id, label=r.label, state=r.state,
                 overdue=bool(r.reminder) or r.created <= now-172800)
            for r in rows if r.state != "pending" or r.expires > now]


def reconcile(db, now):
    """Atomic predicates make repeated or concurrent scheduler ticks safe."""
    pending = db.query(GEOHandoff).filter(GEOHandoff.state == "pending")
    expired = pending.filter(GEOHandoff.expires <= now).update(
        {"state": "expired", "closed": now}, synchronize_session=False)
    reminded = pending.filter(GEOHandoff.expires > now, GEOHandoff.created <= now-172800,
                              GEOHandoff.reminder.is_(None)).update({"reminder": now}, synchronize_session=False)
    db.commit()
    db.expire_all()
    return dict(expired=expired, reminded=reminded)
