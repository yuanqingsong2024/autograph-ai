"""Owner-scoped work lists; counts are independent of the page cursor."""

import time
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import Field
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import aliased

from backend.models.geo_trusted_models import GEOAssetVersion as Version
from backend.models.geo_trusted_models import GEOClientAnnotation as Note
from backend.models.geo_trusted_models import GEOClientSeat as Seat
from backend.models.geo_trusted_models import GEOContentAsset as Asset
from backend.models.geo_trusted_models import GEODraftBatch as Batch
from backend.models.geo_trusted_models import GEOGenerationJob as Job
from backend.models.geo_trusted_models import GEOHandoff as Round
from backend.models.geo_trusted_models import GEOKnowledgeBase as KB
from backend.models.geo_trusted_models import GEOKnowledgeEntry as Entry
from backend.models.geo_trusted_models import GEOKnowledgeRevision as Rev
from backend.models.geo_trusted_models import GEOKnowledgeRevisionSource as Link
from backend.models.geo_trusted_models import GEOKnowledgeSource as Source
from backend.routers.geo_studio import BASE, get_db, project, response
from backend.routers.geo_workspace import Input
from backend.services import (
    geo_batches,
    geo_dispatch,
    geo_editorial,
    geo_handoff,
    geo_revision_report,
)
from backend.services.geo_rights import require, rights

router = APIRouter(prefix=BASE + "/hub")
DB = Depends(get_db)
PROJECT = Depends(project)
CURSOR = Query(None, gt=0)
SIZE = 20


def page(query, ident, before, flags, selected):
    expressions = {
        "all": func.count(ident),
        **{k: func.count(case((f, 1))) for k, f in flags.items()},
    }
    # The unfiltered landing page used to execute the same joins twice.
    combined = selected == "all" and before is None
    if combined:
        query = query.add_columns(
            *(expr.over().label("_total_" + k) for k, expr in expressions.items())
        )
    else:
        counts = dict(
            zip(
                expressions,
                query.with_entities(*expressions.values()).one(),
                strict=True,
            )
        )
        if selected != "all":
            query = query.filter(flags[selected])
        if before is not None:
            query = query.filter(ident < before)
    rows = query.order_by(ident.desc()).limit(SIZE + 1).all()
    if combined:
        counts = {
            k: rows[0]._mapping["_total_" + k] if rows else 0 for k in expressions
        }
    return {
        "counts": counts,
        "next": rows[SIZE - 1].id if len(rows) > SIZE else None,
        "items": [
            {k: v for k, v in r._mapping.items() if not k.startswith("_total_")}
            for r in rows[:SIZE]
        ],
    }


def knowledge_query(db, campaign, *, include_approved_id=False):
    uid = campaign.user_id
    # Do not let a draft hide the expiry of the last approved version.
    recent = (
        db.query(
            Entry.id,
            Entry.entry_type.label("kind"),
            Entry.title,
            Entry.knowledge_base_id.label("kb"),
            func.max(Rev.revision_no).label("newest"),
            func.max(case((Rev.review_status == "approved", Rev.revision_no))).label(
                "approved"
            ),
        )
        .join(KB, KB.id == Entry.knowledge_base_id)
        .outerjoin(Rev, and_(Rev.entry_id == Entry.id, Rev.user_id == uid))
        .filter(
            KB.user_id == uid,
            KB.campaign_id == campaign.id,
            KB.status == "active",
            Entry.user_id == uid,
            Entry.is_active.is_(True),
        )
        .group_by(Entry.id, Entry.entry_type, Entry.title, Entry.knowledge_base_id)
        .subquery()
    )
    live = aliased(Rev)
    r = recent.c
    linked = (
        db.query(Link.revision_id)
        .join(Source, Source.id == Link.source_id)
        .filter(
            Link.revision_id == Rev.id,
            Source.user_id == uid,
            Source.knowledge_base_id == r.kb,
        )
        .correlate(Rev, recent)
        .exists()
    )
    records = (
        db.query(
            r.id,
            r.title,
            r.kb,
            r.kind,
            r.newest,
            Rev.review_status.label("review"),
            Rev.id.label("revision"),
            *([live.id.label("live_id")] if include_approved_id else []),
            live.expires_at.label("expires"),
            live.valid_from.label("starts"),
            linked.label("linked"),
            func.count(Rev.id).over(partition_by=Rev.content_hash).label("copies"),
        )
        .select_from(recent)
        .outerjoin(
            Rev,
            and_(Rev.entry_id == r.id, Rev.revision_no == r.newest, Rev.user_id == uid),
        )
        .outerjoin(
            live,
            and_(
                live.entry_id == r.id,
                live.revision_no == r.approved,
                live.user_id == uid,
            ),
        )
        .subquery()
    )
    return records


def conflict_state(db, campaign):
    from backend.services.geo_consistency import LIMIT, conflicts

    records = knowledge_query(db, campaign, include_approved_id=True)
    r = records.c
    now = datetime.now(UTC)
    rows = (
        db.query(
            r.id,
            r.title,
            r.live_id.label("revision"),
            Rev.content,
            r.revision.label("latest"),
            r.review,
        )
        .select_from(records)
        .join(Rev, Rev.id == r.live_id)
        .filter(
            Rev.user_id == campaign.user_id,
            r.kind != "prohibited_claim",
            or_(r.starts.is_(None), r.starts <= now),
            or_(r.expires.is_(None), r.expires > now),
        )
        .order_by(r.id.desc())
        .limit(LIMIT + 1)
        .all()
    )
    result = conflicts(rows)
    by_id = {row.id: row for row in rows}
    for item in result["items"]:
        for ref in (item["left"], item["right"]):
            row = by_id[ref["entry"]]
            ref.update(latest=row.latest, review=row.review)
    return result


@router.get("/conflicts")
def knowledge_conflicts(res: Response, campaign=PROJECT, db=DB):
    res.headers["Cache-Control"] = "no-store"
    return response("知识冲突线索", conflict_state(db, campaign))


class Correction(Input):
    revision: int = Field(gt=0)
    other: int = Field(gt=0)
    latest: int = Field(gt=0)
    content: str | None = Field(default=None, min_length=1, max_length=10000)


@router.post("/conflicts/correction")
def correct_conflict(body: Correction, res: Response, campaign=PROJECT, db=DB):
    from sqlalchemy.exc import IntegrityError

    from backend.schemas.geo_trusted import RevisionCreate
    from backend.services.geo_knowledge_service import GEOKnowledgeService

    res.headers["Cache-Control"] = "no-store"
    uid = campaign.user_id
    # Serialize corrections to the same pair before checking both current approvals.
    revisions = (
        db.query(Rev)
        .join(Entry, Entry.id == Rev.entry_id)
        .join(KB, KB.id == Entry.knowledge_base_id)
        .filter(
            Rev.user_id == uid,
            Entry.user_id == uid,
            KB.user_id == uid,
            KB.campaign_id == campaign.id,
            Rev.id.in_([body.revision, body.other]),
        )
        .order_by(Rev.id)
        .with_for_update()
        .all()
    )
    state = conflict_state(db, campaign)
    ref = next(
        (
            r
            for issue in state["items"]
            if {issue["left"]["revision"], issue["right"]["revision"]}
            == {body.revision, body.other}
            for r in (issue["left"], issue["right"])
            if r["revision"] == body.revision
        ),
        None,
    )
    if len(revisions) != 2 or not ref or ref["latest"] != body.latest:
        raise HTTPException(409, "冲突已变化，请重新核对")
    service = GEOKnowledgeService(db)
    old = next(r for r in revisions if r.id == body.revision)
    sources = service.list_revision_sources(uid, old.id)
    if body.content is None:
        latest = service.get_revision(uid, ref["latest"])
        return response(
            "待复核知识",
            {
                "original": old.content,
                "sources": [source.id for source in sources],
                "revision_sources": [
                    s.id for s in service.list_revision_sources(uid, body.latest)
                ]
                if body.latest != old.id
                else [],
                "proposed": latest.content if latest and latest.id != old.id else None,
            },
        )
    if ref["review"] in ("draft", "pending_review"):
        raise HTTPException(409, "已有未审修订，请先处理")
    if (
        not sources
        or not body.content.strip()
        or body.content.strip() == old.content.strip()
    ):
        raise HTTPException(422, "须有原始来源且修订内容不能与原文相同")
    try:
        revision = service.create_revision(
            old.entry_id,
            uid,
            RevisionCreate(
                content=body.content.strip(),
                source_ids=[source.id for source in sources],
                valid_from=old.valid_from,
                expires_at=old.expires_at,
            ),
        )
    except IntegrityError as exc:
        raise HTTPException(409, "修订已存在，请刷新核对") from exc
    if not revision:
        raise HTTPException(409, "知识或来源已变化")
    return response("已生成待提交草稿", {"revision": revision.id})


@router.get("/coverage")
def knowledge_coverage(res: Response, campaign=PROJECT, db=DB):
    """Per-kind quality of the latest active entries, not historical approvals."""
    res.headers["Cache-Control"] = "no-store"
    records = knowledge_query(db, campaign)
    r = records.c
    now = datetime.now(UTC)
    eligible = r.kind != "prohibited_claim"
    effective = and_(
        r.review == "approved",
        or_(r.starts.is_(None), r.starts <= now),
        or_(r.expires.is_(None), r.expires > now),
    )
    flags = {
        "sourced": and_(eligible, r.linked),
        "missing": and_(eligible, ~r.linked),
        "ready": and_(effective, or_(~eligible, r.linked)),
        "duplicate": r.copies > 1,
        "expired": or_(r.review == "expired", r.expires <= now),
        "soon": and_(r.expires > now, r.expires <= now + timedelta(days=14)),
    }
    rows = (
        db.query(
            r.kind,
            func.count(r.id).label("total"),
            *(func.count(case((cond, 1))).label(key) for key, cond in flags.items()),
        )
        .group_by(r.kind)
        .order_by(r.kind)
        .all()
    )
    items = [dict(row._mapping) for row in rows]
    totals = {k: sum(row[k] for row in items) for k in ("total", *flags)}
    denominator = totals["sourced"] + totals["missing"]
    return response(
        "各类型知识的最新修订覆盖情况",
        {
            "items": items,
            "totals": totals,
            "source_percent": round(100 * totals["sourced"] / denominator, 1)
            if denominator
            else None,
        },
    )


@router.get("/knowledge")
def knowledge(
    res: Response,
    filter_by: Literal[
        "all",
        "attention",
        "expired",
        "soon",
        "pending",
        "missing",
        "duplicate",
        "future",
    ] = "all",
    before: int | None = CURSOR,
    campaign=PROJECT,
    db=DB,
):
    res.headers["Cache-Control"] = "no-store"
    policy = rights(db, campaign)
    records = knowledge_query(db, campaign)
    r = records.c
    now = datetime.now(UTC)
    flags = {
        "expired": or_(r.expires <= now, r.review == "expired"),
        "soon": and_(r.expires > now, r.expires <= now + timedelta(days=14)),
        "pending": or_(
            r.review.is_(None), r.review.in_(["pending_review", "draft", "rejected"])
        ),
        "missing": and_(r.kind != "prohibited_claim", ~r.linked),
        "duplicate": r.copies > 1,
        "future": r.starts > now,
    }
    flags["attention"] = or_(*flags.values())
    query = db.query(
        *records.c,
        *[f.label(k) for k, f in flags.items() if k != "attention"],
    )
    data = page(query, r.id, before, flags, filter_by)
    for item in data["items"]:
        for key in ("expires", "starts"):
            dt = item[key]
            if dt is not None:
                item[key] = int(
                    (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).timestamp()
                )
    data["production"] = policy["batch_generation"]
    data["delivery"] = policy["white_label"]
    return response("按项目整理的最新修订和已批准口径", data)


def scope(campaign, org):
    return and_(
        Batch.user_id == campaign.user_id,
        Batch.campaign_id == campaign.id,
        Batch.org_id == org,
    )


@router.get("/runs")
def runs(
    res: Response,
    filter_by: Literal[
        "all",
        "active",
        "paused",
        "failed",
        "blocked",
        "review",
        "approved",
        "cancelled",
    ] = "all",
    before: int | None = CURSOR,
    campaign=PROJECT,
    db=DB,
):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    query = db.query(
        Job.id,
        Batch.id.label("batch"),
        Job.generation_type.label("kind"),
        Job.status,
        Job.attempt_count.label("attempt"),
        Job.started_at.label("started"),
        Job.completed_at.label("finished"),
        Version.id.label("version"),
        case(
            (
                Job.status.in_(["needs_user_action", "queued", "failed", "running"]),
                func.json_array_length(Job.quality_report["_resume"]["chapters"]),
            ),
            else_=0,
        ).label("saved"),
        Job.quality_report["generation_metadata"]["model_version"]
        .as_string()
        .label("model"),
        Job.quality_report["generation_metadata"]["cost_summary"]["requests"]
        .as_integer()
        .label("requests"),
        Job.error_code.label("error"),
        Version.approval_status.label("approval"),
        Job.input_params["_priority"].as_integer().label("priority"),
        Job.input_params["depth"].as_integer().label("depth"),
        Batch.created,
    ).select_from(Job)
    query = scoped_jobs(query, campaign, org)
    flags = {
        "active": Job.status.in_(["queued", "running"]),
        "failed": Job.status == "failed",
        "paused": and_(
            Job.status == "needs_user_action", Job.error_code == "USER_PAUSED"
        ),
        "blocked": and_(
            Job.status == "needs_user_action",
            func.coalesce(Job.error_code, "") != "USER_PAUSED",
        ),
        "review": and_(
            Job.status == "succeeded",
            func.coalesce(Version.approval_status, "") != "approved",
        ),
        "approved": and_(
            Job.status == "succeeded", Version.approval_status == "approved"
        ),
        "cancelled": Job.status == "cancelled",
    }
    data = page(query, Job.id, before, flags, filter_by)
    for item in data["items"]:
        item["saved"] = item["saved"] or 0
        if item["error"] == "USER_PAUSED" and item["status"] == "needs_user_action":
            item.update(status="paused", error=None)
        item["retryable"] = (
            item["status"] == "failed"
            and item["attempt"] < geo_batches.MAX_ATTEMPTS
            and item["error"] not in geo_batches.NEW_INPUT_REQUIRED
        )
    return response("项目生产任务", data)


class Attempt(Input):
    batch: int = Field(gt=0)
    id: int = Field(gt=0)
    attempt: int = Field(ge=0)


class Retry(Input):
    items: list[Attempt] = Field(min_length=1, max_length=geo_batches.MAX_ITEMS)


@router.post("/retry")
def retry(body: Retry, campaign=PROJECT, db=DB):
    groups = {}
    if len({item.id for item in body.items}) != len(body.items):
        raise HTTPException(422, "任务重复")
    for item in body.items:
        groups.setdefault(item.batch, {})[item.id] = item.attempt
    try:
        geo_batches.recover_groups(db, campaign, groups)
    except HTTPException:
        db.rollback()
        raise
    return response("已重新排队", len(body.items))


@router.get("/deliveries")
def deliveries(
    res: Response,
    filter_by: Literal[
        "all", "pending", "due", "changes", "unanswered", "accepted", "closed"
    ] = "all",
    before: int | None = CURSOR,
    campaign=PROJECT,
    db=DB,
):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "white_label")["org_id"]
    now = int(time.time())
    pending = and_(Round.state == "pending", Round.expires > now)
    expired = and_(Round.state == "pending", Round.expires <= now)
    unanswered = (
        db.query(func.count(Note.id))
        .select_from(Seat)
        .join(Note, Note.seat_id == Seat.id)
        .filter(
            Seat.handoff_id == Round.id,
            Seat.revoked.is_(None),
            Seat.role == "approver",
            Note.answer.is_(None),
        )
        .correlate(Round)
        .scalar_subquery()
    )
    query = (
        db.query(
            Round.id,
            Round.batch_id.label("batch"),
            Round.label,
            Round.expires,
            Round.created,
            Round.started,
            Round.closed,
            Round.item,
            case((expired, "expired"), else_=Round.state).label("state"),
            case((pending, unanswered), else_=0).label("unanswered"),
        )
        .select_from(Round)
        .join(Batch, Batch.id == Round.batch_id)
        .filter(scope(campaign, org))
    )
    flags = {
        "pending": pending,
        "due": and_(pending, Round.expires <= now + 48 * 3600),
        "changes": Round.state.in_(["changes", "revising"]),
        "unanswered": and_(pending, unanswered > 0),
        "accepted": Round.state == "accepted",
        "closed": or_(
            expired, Round.state.in_(["resubmitted", "expired", "withdrawn"])
        ),
    }
    return response("客户交付进度", page(query, Round.id, before, flags, filter_by))


class BatchControl(Input):
    job: int | None = Field(default=None, gt=0)
    attempt: int | None = Field(default=None, ge=0)
    action: Literal["pause", "resume", "cancel"]


@router.post("/batches/{batch_id}/control")
def control(batch_id: int, body: BatchControl, campaign=PROJECT, db=DB):
    """Serialize with claims and checkpoint writes, without touching completed versions."""
    org = geo_batches.batch_policy(db, campaign)["org_id"]
    batch = (
        geo_batches.batches(db, campaign, org)
        .filter_by(id=batch_id)
        .with_for_update()
        .first()
    )
    if not batch:
        raise HTTPException(404, "批次不存在")
    rows = (
        db.query(Job)
        .filter(
            Job.user_id == campaign.user_id,
            Job.campaign_id == campaign.id,
            Job.id.in_(batch.job_ids),
            Job.input_params["_delivery_batch"].as_integer() == batch.id,
        )
        .order_by(Job.id)
        .populate_existing()
        .with_for_update()
        .all()
    )
    if len(rows) != len(batch.job_ids):
        raise HTTPException(409, "批次内容已变化")
    if body.model_fields_set & {"job", "attempt"}:
        if body.action != "cancel" or body.job is None or body.attempt is None:
            raise HTTPException(422, "取消单项需要任务和执行次数")
        rows = [j for j in rows if j.id == body.job and j.attempt_count == body.attempt]
        if not rows:
            raise HTTPException(409, "任务已变化，请刷新")
    paused = [
        j
        for j in rows
        if j.status == "needs_user_action" and j.error_code == "USER_PAUSED"
    ]
    active = [j for j in rows if j.status in ("queued", "running")]
    jobs = {"pause": active, "resume": paused, "cancel": active + paused}[body.action]
    if not jobs:
        raise HTTPException(409, "没有可操作的任务，请刷新")
    if body.action == "resume":
        for snapshot in {j.knowledge_snapshot_id for j in jobs}:
            geo_batches._check_snapshot(db, campaign, snapshot)
    for j in jobs:
        if body.action == "pause":
            if j.status == "running":
                # This is an interruption, not a failed attempt. Preserve the same seed.
                j.attempt_count = max(0, j.attempt_count - 1)
            j.status = "needs_user_action"
            j.error_code = "USER_PAUSED"
            j.error_summary = "已暂停，继续时复用最近保存的完整章节"
        elif body.action == "resume":
            j.status = "queued"
            j.error_code = j.error_summary = None
        else:
            j.status = "cancelled"
            j.error_code = j.error_summary = None
            j.completed_at = datetime.now(UTC)
            j.quality_report = None
        j.lease_owner = j.lease_expires_at = None
    db.commit()
    return response("批次已更新", len(jobs))


class Compare(Input):
    rounds: list[int] = Field(min_length=2, max_length=5)


def excerpt(old, new):
    start = next(
        (i for i, (a, b) in enumerate(zip(old, new, strict=False)) if a != b),
        min(len(old), len(new)),
    )
    return {
        "offset": start,
        "before": old[max(0, start - 20) : start + 80],
        "after": new[max(0, start - 20) : start + 80],
    }


@router.post("/batches/{batch_id}/compare")
def compare(batch_id: int, body: Compare, res: Response, campaign=PROJECT, db=DB):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "white_label")["org_id"]
    b = geo_batches.batches(db, campaign, org).filter_by(id=batch_id).first()
    if not b:
        raise HTTPException(404, "批次不存在")
    rounds = geo_handoff.history(db, b).filter(Round.id.in_(body.rounds)).all()[::-1]
    if len(rounds) != len(body.rounds) or any(
        len(r.versions) != len(b.job_ids) for r in rounds
    ):
        raise HTTPException(409, "请选择同一批次的不同交付轮次")
    ids = {v for r in rounds for v in r.versions}
    versions = {
        v.id: v
        for v in db.query(Version)
        .join(Asset, Version.asset_id == Asset.id)
        .filter(
            Version.id.in_(ids),
            Version.user_id == b.user_id,
            Asset.user_id == b.user_id,
            Asset.campaign_id == b.campaign_id,
            Version.approval_status == "approved",
            Version.generation_job_id.in_(b.job_ids),
        )
        .all()
    }
    output = []
    for i, job in enumerate(b.job_ids):
        last = None
        for ticket in rounds:
            v = versions.get(ticket.versions[i])
            if not v or v.generation_job_id != job:
                raise HTTPException(409, "历史交付版本不可用")
            new = geo_handoff.visible(v)
            fields = [key for key in new if last and last[key] != new[key]]
            hunks = (
                geo_revision_report.changes(last["content"], v.content)
                if "content" in fields
                else []
            )
            output.append(
                {
                    "job": job,
                    "round": ticket.id,
                    "version": v.version,
                    "title": v.title,
                    "changes": fields,
                    "hunks": hunks[:10],
                    "hunk_count": len(hunks),
                    "difference": excerpt(last["content"], v.content)
                    if "content" in fields
                    else None,
                }
            )
            last = new
    return response("按轮次逐版比较", output)


@router.get("/batches/{batch_id}/reuse/{job_id}")
def reuse(
    batch_id: int, job_id: int, version: int, res: Response, campaign=PROJECT, db=DB
):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    batch = geo_batches.batches(db, campaign, org).filter_by(id=batch_id).first()
    if not batch or job_id not in batch.job_ids:
        raise HTTPException(404, "任务不存在")
    _, v, fields = geo_editorial.approved(db, batch, job_id, version)
    facts = list(
        dict.fromkeys(
            f["text"]
            for f in fields.get("facts", [])
            if f.get("source_ids") and f.get("text")
        )
    )
    if not facts:
        raise HTTPException(422, "缺少可引用的批准事实")
    return response(
        "仅供复核，不自动发布",
        {
            "article": "# " + v.title + "\n\n" + v.content,
            "social": v.title + "\n\n" + "\n".join("• " + q for q in facts[:3]),
            "script": "片头｜"
            + v.title
            + "\n\n"
            + "\n\n".join(f"镜头 {n}｜字幕与口播\n{q}" for n, q in enumerate(facts, 1)),
        },
    )


class AssetPin(Input):
    batch: int = Field(gt=0)
    job: int = Field(gt=0)
    version: int = Field(gt=0)


class Package(Input):
    items: list[AssetPin] = Field(min_length=1, max_length=10)


class Category(AssetPin):
    category: str = Field(max_length=28)


@router.get("/assets")
def assets(
    res: Response,
    q: str = Query("", max_length=80),
    category: str = Query("", max_length=28),
    kind: Literal[
        "all", "article", "video_script", "faq", "product_comparison"
    ] = "all",
    before: int | None = CURSOR,
    campaign=PROJECT,
    db=DB,
):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    tags = geo_batches.preferences(campaign, org).get("categories", {})
    query = (
        db.query(
            Asset.id,
            Batch.id.label("batch"),
            Job.id.label("job"),
            Version.id.label("version"),
            Version.title,
            Version.approval_status.label("state"),
            Job.generation_type.label("kind"),
        )
        .select_from(Asset)
        .join(
            Version,
            and_(
                Version.id == Asset.current_version_id,
                Version.asset_id == Asset.id,
                Version.user_id == campaign.user_id,
            ),
        )
        .join(
            Job,
            and_(
                Job.id == Version.generation_job_id,
                Job.asset_id == Asset.id,
                Job.campaign_id == campaign.id,
                Job.user_id == campaign.user_id,
            ),
        )
        .join(Batch, Batch.id == Job.input_params["_delivery_batch"].as_integer())
        .filter(
            scope(campaign, org),
            Asset.user_id == campaign.user_id,
            Asset.campaign_id == campaign.id,
        )
    )
    if q.strip():
        query = query.filter(
            or_(
                Version.title.contains(q.strip(), autoescape=True),
                Version.content.contains(q.strip(), autoescape=True),
            )
        )
    if category:
        query = query.filter(
            Asset.id.in_([int(i) for i, name in tags.items() if name == category])
        )
    if kind != "all":
        query = query.filter(Job.generation_type == kind)
    if before:
        query = query.filter(Asset.id < before)
    rows = query.order_by(Asset.id.desc()).limit(SIZE + 1).all()
    return response(
        "当前项目资产",
        {
            "items": [
                {**row._mapping, "category": tags.get(str(row.id), "")}
                for row in rows[:SIZE]
            ],
            "categories": sorted(set(tags.values())),
            "next": rows[SIZE - 1].id if len(rows) > SIZE else None,
        },
    )


class ManyCategories(Package):
    category: str = Field(max_length=28)


class ExportPackage(Package):
    format: Literal["standard", "office", "editorial"] = "standard"


def resolve_assets(db, campaign, org, pins):
    if len({p.job for p in pins}) != len(pins):
        raise HTTPException(422, "选择了重复任务")
    rows = []
    for p in sorted(pins, key=lambda p: (p.batch, p.job)):
        b = geo_batches.batches(db, campaign, org).filter_by(id=p.batch).first()
        if not b:
            raise HTTPException(404, "批次不可用")
        asset, job, v = geo_editorial.latest(db, b, p.job)
        if v.id != p.version:
            raise HTTPException(409, "版本已改变，请重新选择")
        rows.append((b, asset, job, v))
    return rows


@router.put("/categories")
def categories(body: ManyCategories, campaign=PROJECT, db=DB):
    org = geo_batches.batch_policy(db, campaign)["org_id"]
    db.refresh(campaign, with_for_update=True)
    pref = geo_batches.preferences(campaign, org)
    tags = dict(pref.get("categories", {}))
    rows = resolve_assets(db, campaign, org, body.items)
    for _, asset, _, _ in rows:
        if body.category:
            tags[str(asset.id)] = body.category
        else:
            tags.pop(str(asset.id), None)
    if len(tags) > 500:
        raise HTTPException(422, "当前项目最多分类 500 项，请先取消部分分类")
    campaign.settings = {
        **(campaign.settings or {}),
        "publication": {**pref, "org": org, "categories": tags},
    }
    db.commit()
    return response("已更新分类", len(rows))


@router.put("/category")
def classify(body: Category, campaign=PROJECT, db=DB):
    pin = AssetPin(batch=body.batch, job=body.job, version=body.version)
    categories(ManyCategories(items=[pin], category=body.category), campaign, db)
    return response("已更新分类", True)


@router.post("/inspection")
def inspection(body: Package, res: Response, campaign=PROJECT, db=DB):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    from backend.services.geo_rights import active_branding

    preferences = geo_batches.preferences(campaign, org)
    rules = preferences.get("rules", {})
    branded = rights(db, campaign)["white_label"]
    branding = active_branding(db, campaign) if branded else None
    result = []
    for batch, _, job, v in resolve_assets(db, campaign, org, body.items):
        report = v.quality_report or {}
        fields = report.get("structured_fields", {})
        blockers = []
        try:
            geo_editorial.approved(db, batch, job.id, v.id)
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
            blockers.append(exc.detail)
        checks = geo_dispatch.check(v.title, v.content, fields, rules)
        notes = report.get("semantic_review") or {}
        result.append(
            {
                "job": job.id,
                "batch": batch.id,
                "version": v.id,
                "title": v.title,
                "approved": v.approval_status == "approved",
                "blockers": blockers,
                "quality": bool(report.get("overall_passed")),
                "platforms": checks,
                "brand": geo_revision_report.brand_check(
                    branding,
                    preferences.get("layout"),
                    rules,
                    v.title,
                    v.content,
                    fields,
                )
                if branded
                else None,
                "citations": sum(
                    bool(f.get("source_ids")) for f in fields.get("facts", [])
                ),
                "attention": len(notes.get("uncertain", []))
                + len(notes.get("conflicts", [])),
            }
        )
    return response("交付前内部报告，不替代批准或平台审核", result)


@router.post("/precheck")
def precheck(body: AssetPin, res: Response, campaign=PROJECT, db=DB):
    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    b = geo_batches.batches(db, campaign, org).filter_by(id=body.batch).first()
    if not b:
        raise HTTPException(404, "批次不可用")
    _, _, v = geo_editorial.latest(db, b, body.job)
    if v.id != body.version:
        raise HTTPException(409, "稿件版本已变化")
    geo_editorial.live_snapshot(db, b, v)
    fields = (v.quality_report or {}).get("structured_fields", {})
    return response(
        "内部格式复核，不代表平台接受",
        geo_dispatch.check(
            v.title,
            v.content,
            fields,
            geo_batches.preferences(campaign, org).get("rules", {}),
        ),
    )


@router.post("/package")
def package(body: ExportPackage, campaign=PROJECT, db=DB):
    return geo_dispatch.bundle(db, campaign, body.items, body.format)


@router.post("/candidates")
def candidates(body: AssetPin, res: Response, campaign=PROJECT, db=DB):
    from backend.services import geo_ballot

    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    batch = geo_batches.batches(db, campaign, org).filter_by(id=body.batch).first()
    if not batch:
        raise HTTPException(404, "批次不可用")
    job, ballot, v = geo_ballot.locked(db, batch, body.job, body.version)
    return response(
        "生成时的原始候选与匿名反馈",
        dict(
            geo_ballot.summary(ballot),
            editable=job.asset_version_id == v.id and v.approval_status == "draft",
            outline=v.quality_report["generation_metadata"]["writing"].get(
                "outline", []
            ),
        ),
    )


def scoped_jobs(query, campaign, org):
    return (
        query.join(Batch, Batch.id == Job.input_params["_delivery_batch"].as_integer())
        .outerjoin(
            Asset,
            and_(
                Asset.id == Job.asset_id,
                Asset.user_id == Job.user_id,
                Asset.campaign_id == Job.campaign_id,
            ),
        )
        .outerjoin(
            Version,
            and_(
                Version.id == Asset.current_version_id,
                Version.generation_job_id == Job.id,
                Version.user_id == Job.user_id,
            ),
        )
        .filter(
            scope(campaign, org),
            Job.user_id == campaign.user_id,
            Job.campaign_id == campaign.id,
        )
    )


class Composition(AssetPin):
    base: Literal[1, 2]
    chapters: list[Literal[1, 2]] = Field(default_factory=list, max_length=10)
    apply: bool = False


@router.post("/compose")
def compose(body: Composition, res: Response, campaign=PROJECT, db=DB):
    from backend.services import geo_ballot

    res.headers["Cache-Control"] = "no-store"
    org = geo_batches.batch_policy(db, campaign)["org_id"]
    batch = geo_batches.batches(db, campaign, org).filter_by(id=body.batch).first()
    if not batch:
        raise HTTPException(404, "批次不可用")
    return response("候选组合", geo_ballot.compose(db, batch, body))


@router.get("/performance")
def performance(res: Response, campaign=PROJECT, db=DB):
    from backend.services.geo_ballot import calibration
    from backend.services.geo_performance import signals, summarize

    res.headers["Cache-Control"] = "no-store"
    org = require(db, campaign, "batch_generation")["org_id"]
    meta = Job.quality_report["generation_metadata"]
    writing = Version.quality_report["generation_metadata"]["writing"]
    query = db.query(
        Batch.id.label("batch"),
        Job.id.label("job"),
        Job.generation_type.label("kind"),
        Job.created_at.label("created"),
        Job.started_at.label("started"),
        Job.completed_at.label("finished"),
        Job.attempt_count.label("attempt"),
        Version.id.label("version"),
        Version.approval_status.label("approval"),
        meta["route"]["model_wait_ms"].as_integer().label("model_wait_ms"),
        meta["route"]["latency_ms"].as_integer().label("inference_ms"),
        writing["inspection"]["chapters"].label("sections"),
        Job.status,
        meta["model_version"].as_string().label("model"),
        meta["cost_summary"].label("cost"),
        Job.input_params["_rules"]["compare"].as_boolean().label("requested"),
        meta["writing"]["comparison"]["scores"].label("scores"),
        Job.quality_report["_ballot"]["votes"].label("votes"),
        Job.quality_report["_ballot"]["pair"][0]["score"]
        .as_integer()
        .label("first_score"),
        Job.quality_report["_ballot"]["pair"][1]["score"]
        .as_integer()
        .label("second_score"),
        Version.quality_report["overall_passed"].as_boolean().label("passed"),
        Version.quality_report["scores"]["overall"].as_integer().label("score"),
        writing["inspection"]["density"].as_integer().label("density"),
        writing["coverage"]["available"].as_integer().label("available"),
        writing["coverage"]["linked"].as_integer().label("linked"),
    ).select_from(Job)
    rows = scoped_jobs(query, campaign, org).order_by(Job.id.desc()).limit(100).all()
    return response(
        "最近100次任务",
        dict(
            summarize(rows),
            calibration=calibration(rows),
            items=[signals(r) for r in rows],
        ),
    )
