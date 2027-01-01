"""Customer decisions are attached to a particular approved delivery, not a mutable project."""
import time
from fastapi import HTTPException

from backend.models.geo_trusted_models import GEOAssetVersion, GEOClientRelease, GEOHandoff
from backend.repositories.geo_asset_repository import GEOAssetRepository
from backend.repositories.geo_generation_repository import calculate_content_hash
from backend.services.geo_batches import EDITABLE_FIELDS
from backend.services.geo_editorial import latest, live_snapshot


def history(db, batch):
    return db.query(GEOHandoff).filter_by(batch_id=batch.id).order_by(GEOHandoff.id.desc())


def receipt(row):
    return {k: getattr(row, k) for k in ("id", "label", "state", "item", "rating", "note",
                                        "created", "expires", "decided", "started", "closed", "reminder")}


def visible(version):
    fields = (version.quality_report or {}).get("structured_fields", {})
    return {"title": version.title, "content": version.content, "edition": fields.get("edition"),
            "structure": {k: fields[k] for k in EDITABLE_FIELDS if k in fields}}


def prior(db, batch, ticket):
    if ticket.item is None or not 0 <= ticket.item < len(batch.job_ids):
        raise HTTPException(409, "交付项目已变更")
    job_id = batch.job_ids[ticket.item]
    asset, _, version = latest(db, batch, job_id)
    old = db.query(GEOAssetVersion).filter_by(
        user_id=batch.user_id, asset_id=asset.id, generation_job_id=job_id,
        id=ticket.versions[ticket.item], approval_status="approved",
    ).first()
    if not old:
        raise HTTPException(409, "原批准稿不可用")
    return asset, old, version


def new_round(db, batch, release):
    now = int(time.time())
    previous = history(db, batch).with_for_update().first()
    if previous:
        if previous.state == "changes":
            raise HTTPException(409, "请先处理客户修改工单")
        if previous.state == "revising":
            _, old, current = prior(db, batch, previous)
            if visible(old) == visible(current):
                raise HTTPException(409, "修改项与原交付稿相同，不能重新交付")
            previous.state, previous.closed = "resubmitted", now
        elif previous.state == "pending":
            previous.state = "withdrawn" if previous.expires > now else "expired"
            previous.closed = now
    db.add(GEOHandoff(batch_id=batch.id, digest=release.digest, label=release.label,
                      versions=release.versions, state="pending", created=now, expires=release.expires))


def decide(db, row, body):
    if row.state != "pending":
        if (row.state, row.rating, row.note, row.item) == (body.decision, body.rating, body.note, body.item):
            return row.state
        raise HTTPException(409, "本轮已提交，请重新打开原链接查看状态")
    if row.expires <= int(time.time()):
        raise HTTPException(404, "交付链接已过期")
    if body.decision == "changes":
        if body.item is None or body.item >= len(row.versions) or not body.note:
            raise HTTPException(422, "请选择需要修改的稿件并填写具体意见")
    elif body.item is not None:
        raise HTTPException(422, "验收针对整个批次")
    row.rating, row.note, row.item = body.rating, body.note, body.item
    row.state, row.decided = body.decision, int(time.time())
    if row.state == "accepted":
        row.closed = row.decided
    db.commit()
    return row.state


def start_revision(db, batch, ticket_id):
    ticket = history(db, batch).with_for_update().first()
    if not ticket or ticket.id != ticket_id or ticket.state != "changes":
        raise HTTPException(409, "修改工单已变更")
    asset, old, current = prior(db, batch, ticket)
    if old.id != current.id or asset.status != "approved":
        raise HTTPException(409, "仅可从当前未发布的批准稿修订")
    live_snapshot(db, batch, current)
    fields = {**current.quality_report["structured_fields"], "revision_of": current.id, "customer_base": current.id}
    # Copy the content into an unapproved version. The author must save a real change before review.
    report = {**current.quality_report, "structured_fields": fields, "overall_passed": False,
              "error_code": "GEO_REVISION_REQUIRED"}
    draft = GEOAssetRepository(db).create_version(
        batch.user_id, asset.id, commit=False, title=old.title, content=old.content,
        knowledge_snapshot_id=old.knowledge_snapshot_id, knowledge_snapshot_hash=old.knowledge_snapshot_hash,
        generation_job_id=old.generation_job_id, question_ids=old.question_ids,
        content_hash=calculate_content_hash(old.content, old.title, fields), quality_report=report,
        approval_status="draft", review_reason="客户要求修改：" + ticket.note,
    )
    asset.current_version_id, asset.status = draft.id, "draft"
    ticket.state, ticket.started = "revising", int(time.time())
    db.query(GEOClientRelease).filter_by(batch_id=batch.id).delete()
    db.commit()
    return draft.id


def compare(db, batch, job_id, before, after):
    asset, _, current = latest(db, batch, job_id)
    query = db.query(GEOAssetVersion).filter_by(asset_id=asset.id, generation_job_id=job_id, user_id=batch.user_id)
    versions = query.order_by(GEOAssetVersion.version.desc()).all()
    by_id = {v.id: v for v in versions}
    left = by_id.get(before) if before else versions[min(1, len(versions)-1)]
    right = by_id.get(after) if after else current
    if not left or not right:
        raise HTTPException(404, "版本不属于本任务")
    a, b = visible(left), visible(right)
    return dict(versions=[dict(id=v.id, number=v.version, state=v.approval_status) for v in versions],
                before=left.id, after=right.id, changes=[dict(field=k, old=a[k], new=b[k]) for k in a if a[k] != b[k]])
