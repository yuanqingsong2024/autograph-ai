"""Internal project controls and project-scoped external delivery API."""
import hashlib
import secrets
import time

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.models.db_models import User
from backend.models.geo_trusted_models import (
    GEOCampaign, GEOClientKey, GEODraftBatch, GEOKnowledgeSnapshot, GEOQuestion,
    GEOQuestionSet, GEOReportJob,
)
from backend.routers.geo_promotion_support import response
from backend.routers.geo_retention import project
from backend.services import geo_batches, geo_editorial
from backend.services.geo_batches import BatchInput
from backend.services.geo_retention import record_event
from backend.services.geo_report_service import GEOReportService, ReportScopeError
from backend.services.geo_rights import Branding, active_branding, lock_org, require, rights

router = APIRouter()
internal = APIRouter(prefix="/campaigns/{campaign_id}/delivery")
external = APIRouter(prefix="/open/v1", tags=["GEO 客户开放 API"])
PER_MINUTE = 60


class KeyName(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    can_generate: bool = False


def keys(db, campaign, org_id):
    return db.query(GEOClientKey).filter_by(
        campaign_id=campaign.id, user_id=campaign.user_id, org_id=org_id, revoked=None,
    ).filter(GEOClientKey.expires > int(time.time()))


@internal.get("")
def settings(campaign=Depends(project), db: Session = Depends(get_db)):
    policy = rights(db, campaign)
    branding = active_branding(db, campaign)
    rows = keys(db, campaign, policy["org_id"]).all() if policy["api_access"] else []
    return response("项目交付权益", {
        **policy,
        "branding": {k: v for k, v in branding.items() if k != "org_id"} if branding else None,
        "keys": [dict(id=r.id, name=r.name, expires=r.expires, can_generate=r.can_generate,
                      last_used=r.last_used) for r in rows],
    })


@internal.put("/branding")
def set_branding(body: Branding, campaign=Depends(project), db: Session = Depends(get_db)):
    policy = require(db, campaign, "white_label")
    campaign.report_branding = body.clean(policy["org_id"])
    db.commit()
    return response("白标已保存", True)


@internal.delete("/branding")
def remove_branding(campaign=Depends(project), db: Session = Depends(get_db)):
    require(db, campaign, "white_label")
    campaign.report_branding = None
    db.commit()
    return response("已恢复标准版式", True)


@internal.post("/keys", status_code=201)
def issue(body: KeyName, res: Response, campaign=Depends(project), db: Session = Depends(get_db)):
    org_id = require(db, campaign, "api_access")["org_id"]
    lock_org(db, org_id)
    require(db, campaign, "api_access")
    if not body.name.strip() or keys(db, campaign, org_id).count() >= 5:
        raise HTTPException(422, "请填写用途，每项目最多 5 个有效密钥")
    token = "geo_" + secrets.token_urlsafe(32)
    row = GEOClientKey(campaign_id=campaign.id, user_id=campaign.user_id, org_id=org_id,
                       name=body.name.strip(), digest=hashlib.sha256(token.encode()).hexdigest(),
                       can_generate=body.can_generate, expires=int(time.time()) + 90 * 86400)
    db.add(row)
    db.commit()
    res.headers["Cache-Control"] = "no-store"
    return response("仅显示一次", {"id": row.id, "key": token})


@internal.delete("/keys/{key_id}")
def revoke(key_id: int, campaign=Depends(project), db: Session = Depends(get_db)):
    # Project owner may revoke an old key even after a downgrade.
    db.query(GEOClientKey).filter_by(campaign_id=campaign.id, user_id=campaign.user_id,
                                     id=key_id, revoked=None).update({"revoked": int(time.time())})
    db.commit()
    return response("已撤销", True)


def client(res: Response, x_project_key: str = Header(default=""), db: Session = Depends(get_db)):
    now = int(time.time())
    digest = hashlib.sha256(x_project_key.encode()).hexdigest()
    query = db.query(GEOClientKey).filter_by(digest=digest, revoked=None).filter(GEOClientKey.expires > now)
    if db.get_bind().dialect.name == "sqlite":
        query.update({GEOClientKey.calls: GEOClientKey.calls}, synchronize_session=False)
    key = query.with_for_update().first()
    if not key:
        raise HTTPException(401, "项目密钥无效或已过期")
    campaign = db.query(GEOCampaign).filter_by(id=key.campaign_id, user_id=key.user_id).first()
    user = db.get(User, key.user_id)
    if (not campaign or not user or str(user.is_active).lower() not in ("true", "1")
            or require(db, campaign, "api_access")["org_id"] != key.org_id):
        raise HTTPException(403, "项目授权已停止")
    if key.window != now // 60:
        key.window, key.calls = now // 60, 0
    if key.calls >= PER_MINUTE:
        raise HTTPException(429, "请在下一分钟重试", headers={"Retry-After": str(60 - now % 60)})
    key.calls += 1
    key.last_used = now
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-RateLimit-Remaining"] = str(PER_MINUTE - key.calls)
    write = key.can_generate
    db.commit()
    return campaign, write


def read_project(access=Depends(client)):
    return access[0]


def write_project(access=Depends(client)):
    if not access[1]:
        raise HTTPException(403, "只读密钥不能提交生成任务")
    return access[0]


@external.get("/project")
def summary(access=Depends(client), db: Session = Depends(get_db)):
    campaign, write = access
    return response("项目概览", dict(id=campaign.id, name=campaign.name, can_generate=write,
                                    brand=campaign.brand_profile.canonical_name,
                                    max_batch=geo_batches.MAX_ITEMS, requests_per_minute=PER_MINUTE))


@external.get("/inputs")
def inputs(campaign=Depends(read_project), db: Session = Depends(get_db),
           offset: int = Query(0, ge=0)):
    questions = db.query(GEOQuestion).join(GEOQuestionSet).filter(
        GEOQuestionSet.campaign_id == campaign.id, GEOQuestionSet.user_id == campaign.user_id,
        GEOQuestionSet.status == "frozen", GEOQuestion.user_id == campaign.user_id,
        GEOQuestion.is_active.is_(True),
    ).order_by(GEOQuestion.id.desc()).offset(offset).limit(100)
    snapshots = db.query(GEOKnowledgeSnapshot.id).filter_by(
        user_id=campaign.user_id, campaign_id=campaign.id,
    ).order_by(GEOKnowledgeSnapshot.id.desc()).offset(offset).limit(100)
    return response("生成输入", {
        "snapshot_ids": [r.id for r in snapshots],
        "questions": [dict(id=q.id, set_id=q.question_set_id, text=q.question_text) for q in questions],
    })


def reports(db, campaign):
    return db.query(GEOReportJob).filter_by(
        campaign_id=campaign.id, user_id=campaign.user_id, format="html", status="succeeded",
    )


@external.get("/reports")
def list_reports(campaign=Depends(read_project), db: Session = Depends(get_db), offset: int = Query(0, ge=0)):
    from datetime import datetime, timezone
    rows = reports(db, campaign).filter(
        GEOReportJob.expires_at > datetime.now(timezone.utc),
    ).with_entities(GEOReportJob.id, GEOReportJob.created_at, GEOReportJob.expires_at).order_by(
        GEOReportJob.id.desc(),
    ).offset(offset).limit(50)
    return response("客户报告", [dict(id=r.id, created=r.created_at, expires=r.expires_at)
                             for r in rows])


@external.get("/reports/{report_id}")
def download(report_id: int, campaign=Depends(read_project), db: Session = Depends(get_db)):
    row = reports(db, campaign).filter_by(id=report_id).first()
    if not row:
        raise HTTPException(404, "报告不可用")
    try:
        file = GEOReportService(db).download(campaign.user_id, row.id, row.download_token)
    except ReportScopeError:
        raise HTTPException(404, "报告不可用")
    record_event(db, row, "download")
    db.commit()
    return Response(file.content, media_type="text/html", headers={
        "X-Content-Type-Options": "nosniff",
        "Content-Disposition": f'attachment; filename="{file.filename}"', "Cache-Control": "no-store",
    })


def batch_query(db, campaign):
    policy = require(db, campaign, "batch_generation")
    return geo_batches.batches(db, campaign, policy["org_id"])


# The same operations use either a project-owner session or a scoped project key.
def mount_batches(api, read, write):
    @api.get("/batches")
    def history(campaign=Depends(read), db: Session = Depends(get_db), offset: int = Query(0, ge=0)):
        rows = batch_query(db, campaign).order_by(GEODraftBatch.id.desc()).offset(offset).limit(20)
        return response("批次历史", [dict(id=b.id, created=b.created, count=len(b.job_ids)) for b in rows])

    @api.get("/batches/{batch_id}")
    def detail(batch_id: int, res: Response, campaign=Depends(read), db: Session = Depends(get_db)):
        res.headers["Cache-Control"] = "no-store"
        batch = batch_query(db, campaign).filter_by(id=batch_id).first()
        if not batch:
            raise HTTPException(404, "批次不存在")
        return response("批次明细", geo_batches.manifest(db, batch, include_content=True, editorial=api is internal))

    @api.post("/batches", status_code=202)
    def submit(body: BatchInput, campaign=Depends(write), db: Session = Depends(get_db)):
        return response("批次已受理", geo_batches.manifest(db, geo_batches.create(db, campaign, body)))

    @api.post("/batches/{batch_id}/jobs/{job_id}/retry", status_code=202)
    def retry(batch_id: int, job_id: int, attempt: int = Query(ge=1), campaign=Depends(write),
              db: Session = Depends(get_db)):
        batch = geo_batches.retry(db, campaign, batch_id, job_id, attempt)
        return response("已重新排队", geo_batches.manifest(db, batch))


class ExportSelection(BaseModel):
    versions: list[int] = Field(min_length=1, max_length=geo_batches.MAX_ITEMS)


def editorial_batch(db, campaign, batch_id):
    policy = geo_batches.batch_policy(db, campaign)
    batch = geo_batches.batches(db, campaign, policy["org_id"]).filter_by(id=batch_id).first()
    if not batch:
        raise HTTPException(404, "批次不存在")
    return batch


@internal.post("/batches/{batch_id}/jobs/{job_id}/review")
def change_draft(batch_id: int, job_id: int, body: geo_editorial.ReviewAction,
                 campaign=Depends(project), db: Session = Depends(get_db)):
    batch = editorial_batch(db, campaign, batch_id)
    geo_editorial.change(db, batch, job_id, body)
    return response("已更新", geo_batches.manifest(db, batch, include_content=True, editorial=True))


@internal.post("/batches/{batch_id}/export")
def download_approved(batch_id: int, body: ExportSelection, res: Response, campaign=Depends(project),
                      db: Session = Depends(get_db)):
    batch = editorial_batch(db, campaign, batch_id)
    res.headers["Cache-Control"] = "no-store"
    return response("已核对批准版本", geo_editorial.export_approved(db, batch, body.versions))


mount_batches(internal, project, project)
mount_batches(external, read_project, write_project)
router.include_router(internal)
router.include_router(external)
