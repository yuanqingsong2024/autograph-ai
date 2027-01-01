"""Owner work queue. Never fetch draft bodies for the dashboard."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import GEOAssetVersion as Version
from backend.models.geo_trusted_models import GEOCampaign
from backend.models.geo_trusted_models import GEOContentAsset as Asset
from backend.models.geo_trusted_models import GEODraftBatch as Batch
from backend.models.geo_trusted_models import GEOGenerationJob as Job
from backend.routers.geo_promotion_support import response, user_id
from backend.routers.geo_retention import project
from backend.routers.geo_workspace import ROOT, Input, owned
from backend.services import geo_batches as batches
from backend.services import geo_editorial
from backend.services.geo_longform import learn
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.geo_rights import require, rights

router = APIRouter()
STYLE = "/campaigns/{campaign_id}/delivery/rhythm"
PAGE = 20
PROJECT = Depends(project)
SESSION = Depends(get_db)
BATCH = Depends(owned)
USER = Depends(get_current_user)


class Sample(Input):
    job_id: int = Field(gt=0)
    version_id: int = Field(gt=0)


class Recovery(Input):
    attempts: dict[int, int] = Field(min_length=1, max_length=batches.MAX_ITEMS)


@router.get(STYLE)
def current(campaign=PROJECT, db=SESSION):
    org = require(db, campaign, "batch_generation")["org_id"]
    return response("项目样稿", batches.rhythm_for(campaign, org) or {})


@router.delete(STYLE)
def clear(campaign=PROJECT, db=SESSION):
    org = batches.batch_policy(db, campaign)["org_id"]
    db.refresh(campaign, with_for_update=True)
    if batches.rhythm_for(campaign, org):
        campaign.settings = {
            k: v for k, v in campaign.settings.items() if k != "rhythm"
        }
        db.commit()
    return response("已恢复默认风格", {})


def sample_style(db,batch,job_id,version_id):
    job, v, fields = geo_editorial.approved(db, batch, job_id, version_id)
    snap = geo_editorial.live_snapshot(db, batch, v)
    report = GEOQualityGateService().evaluate(
        snap,
        {
            "title": v.title,
            "content": v.content,
            "structured_fields": {**fields, "requires_grounding": True},
        },
        job.generation_type,
    )
    if (
        job.generation_type != "article"
        or not report["overall_passed"]
        or report["scores"]["overall"] < 80
    ):
        raise HTTPException(422, "请使用当前质检通过且综合分至少八十分的已批准文章")
    try:
        style = learn(v.content, [f["text"] for f in fields["facts"]])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return v,style


@router.post(ROOT + "/rhythm")
def remember(body: Sample, batch=BATCH, campaign=PROJECT, db=SESSION):
    _, style = sample_style(db,batch,body.job_id,body.version_id)
    db.refresh(campaign, with_for_update=True)
    campaign.settings = {
        **(campaign.settings or {}),
        "rhythm": dict(style, org_id=batch.org_id),
    }
    db.commit()
    return response("已学习段落和句式", style)


@router.post(ROOT + "/recover")
def recover(body: Recovery, batch_id: int, campaign=PROJECT, db=SESSION):
    batches.recover(db, campaign, batch_id, body.attempts)
    return response("已重新排队", {"count": len(body.attempts)})


def page(db, uid, org, before=None):
    query = (
        db.query(
            Batch.id, Batch.campaign_id, GEOCampaign.name, Batch.job_ids, Batch.created
        )
        .join(GEOCampaign, GEOCampaign.id == Batch.campaign_id)
        .filter(GEOCampaign.user_id == uid, Batch.user_id == uid, Batch.org_id == org)
    )
    if before:
        query = query.filter(Batch.id < before)
    rows = query.order_by(Batch.id.desc()).limit(PAGE + 1).all()
    ids = [jid for row in rows[:PAGE] for jid in row.job_ids]
    jobs = (
        {
            (j.campaign_id, j.id): j
            for j in db.query(
                Job.id,
                Job.campaign_id,
                Job.status,
                Job.error_code,
                Job.attempt_count,
                Version.approval_status,
            )
            .outerjoin(
                Asset,
                (Asset.id == Job.asset_id)
                & (Asset.user_id == uid)
                & (Asset.campaign_id == Job.campaign_id),
            )
            .outerjoin(
                Version,
                (Version.id == Asset.current_version_id)
                & (Version.user_id == uid)
                & (Version.generation_job_id == Job.id),
            )
            .filter(Job.user_id == uid, Job.id.in_(ids))
        }
        if ids
        else {}
    )
    items = []
    for row in rows[:PAGE]:
        tasks = [
            jobs[row.campaign_id, jid]
            for jid in row.job_ids
            if (row.campaign_id, jid) in jobs
        ]
        failed = [j for j in tasks if j.status == "failed"]
        items.append(
            {
                "id": row.id,
                "project": row.name,
                "campaign": row.campaign_id,
                "created": row.created,
                "total": len(row.job_ids),
                "failed": len(failed),
                "cancelled": sum(j.status == "cancelled" for j in tasks),
                "blocked": sum(j.status == "needs_user_action" for j in tasks),
                "missing": len(row.job_ids) - len(tasks),
                "done": sum(j.status == "succeeded" for j in tasks),
                "review": sum(
                    j.status == "succeeded" and j.approval_status != "approved"
                    for j in tasks
                ),
                "attempts": {
                    j.id: j.attempt_count
                    for j in failed
                    if j.attempt_count < batches.MAX_ATTEMPTS
                    and j.error_code not in batches.NEW_INPUT_REQUIRED
                },
            }
        )
    return {"items": items, "next": rows[PAGE - 1].id if len(rows) > PAGE else None}


@router.get("/production")
def production(before: int | None = Query(None, gt=0), user=USER, db=SESSION):
    uid = user_id(user)
    owner = db.query(GEOCampaign.user_id).filter_by(user_id=uid).first()
    policy = rights(db, owner) if owner else None
    data = (
        page(db, uid, policy["org_id"], before)
        if policy and policy["batch_generation"]
        else {"items": [], "next": None}
    )
    return response("批量生产待办", data)
