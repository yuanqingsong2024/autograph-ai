"""Version-scoped internal review and a separate, explicitly released customer view."""
import hashlib
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import User, Notification
from backend.models.geo_trusted_models import (
    GEOClientSeat, GEOCampaign, GEOAssetVersion, GEODraftBatch, GEOHandoff, GEOReviewTask, GEOReviewComment, GEOClientRelease,
)
from backend.models.organization_models import OrganizationMember
from backend.routers.geo_promotion_support import response, user_id
from backend.routers.geo_retention import project
from backend.services import geo_batches, geo_editorial, geo_documents, geo_handoff, geo_insights
from backend.services import geo_annotations, geo_ballot
from backend.services.geo_rights import active_branding, require, rights, lock_org

router = APIRouter()
ROOT = "/campaigns/{campaign_id}/delivery/batches/{batch_id}"
Format = Literal["docx", "md", "pdf"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Collaborate(Input):
    version_id: int = Field(gt=0)
    action: Literal["assign", "comment"]
    reviewer_id: int | None = Field(default=None, gt=0)
    message: str = Field(default="", max_length=500)


class Reply(Input):
    action: Literal["approve", "reject", "comment"]
    message: str = Field(min_length=1, max_length=500)


class Decision(Input):
    decision: Literal["accepted", "changes"]
    rating: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=1000)
    item: int | None = Field(default=None, ge=0)


class Selection(Input):
    versions: list[int] = Field(min_length=1, max_length=geo_batches.MAX_ITEMS)
    label: str = Field(min_length=1, max_length=100)


def members(db, batch):
    return db.query(User).join(OrganizationMember, OrganizationMember.user_id == User.id).filter(
        OrganizationMember.organization_id == batch.org_id,
        OrganizationMember.role.in_(("member", "admin", "owner")),
        User.id != batch.user_id, User.is_active.in_(("true", "1")),
    )


def owned(batch_id: int, campaign=Depends(project), db=Depends(get_db)):
    policy = geo_batches.batch_policy(db, campaign)
    batch = geo_batches.batches(db, campaign, policy["org_id"]).filter_by(id=batch_id).first()
    if not batch:
        raise HTTPException(404, "批次不存在")
    return batch


def thread(db, task):
    notes = db.query(GEOReviewComment, User.username).outerjoin(
        User, User.id == GEOReviewComment.author_id
    ).filter(GEOReviewComment.task_id == task.id).order_by(GEOReviewComment.id.desc()).limit(100).all()
    return dict(reviewer_id=task.reviewer_id, decided_by=task.decided_by, comments=[
        dict(author=name or "已注销", message=row.message, created=row.created) for row, name in reversed(notes)
    ])


@router.get(ROOT + "/workspace")
def workspace(res: Response, batch=Depends(owned), db=Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    release = db.query(GEOClientRelease).filter_by(batch_id=batch.id).first()
    tasks = db.query(GEOReviewTask).filter_by(batch_id=batch.id).all()
    return response("客户项目", dict(
        seats=[dict(id=s.id, username=name, role=s.role, ticket_id=s.handoff_id,
                    signed=s.signed, revoked=s.revoked, metrics=bool(s.summary))
               for s, name in db.query(GEOClientSeat, User.username).join(
                   User, User.id == GEOClientSeat.client_id).join(
                   GEOHandoff, GEOHandoff.id == GEOClientSeat.handoff_id
               ).filter(GEOHandoff.batch_id == batch.id).order_by(GEOClientSeat.id.desc())],
        receipts=[geo_handoff.receipt(r) for r in geo_handoff.history(db, batch).limit(30)],
        annotations=geo_annotations.for_owner(db,batch),
        insights=geo_insights.inspect_batch(db, batch),
        members=[dict(id=u.id, name=u.username) for u in members(db, batch).order_by(User.id)],
        threads={str(t.version_id): thread(db, t) for t in tasks},
        release=dict(label=release.label, expires=release.expires) if release else None,
    ))


def notify_review(db, recipient, batch, version_id, action):
    if recipient:
        db.add(Notification(user_id=recipient, type="geo_review", title="内容审批 · "+action,
                   content=f"批次 #{batch.id} · 版本 #{version_id} · {action}。请在工作台查看。"))


def comment(db, task, uid, message):
    if not message:
        raise HTTPException(422, "请填写评论")
    db.add(GEOReviewComment(task_id=task.id, author_id=uid, message=message, created=int(time.time())))


@router.post(ROOT + "/jobs/{job_id}/collaborate")
def collaborate(job_id: int, body: Collaborate, batch=Depends(owned), db=Depends(get_db)):
    _, _, version = geo_editorial.latest(db, batch, job_id)
    if version.id != body.version_id or version.approval_status != "pending_review":
        raise HTTPException(409, "仅可处理当前待审稿")
    task = db.query(GEOReviewTask).filter_by(version_id=version.id, batch_id=batch.id).first()
    if not task:
        task = GEOReviewTask(version_id=version.id, batch_id=batch.id)
        db.add(task)
        db.flush()
    if body.action == "assign":
        if body.reviewer_id and not members(db, batch).filter(User.id == body.reviewer_id).with_for_update().first():
            raise HTTPException(422, "请指定本组织其他在职编辑")
        if task.reviewer_id != body.reviewer_id:
            notify_review(db,body.reviewer_id,batch,version.id,"新指派")
            notify_review(db,task.reviewer_id,batch,version.id,"指派已解除")
        task.reviewer_id = body.reviewer_id
    else:
        comment(db, task, batch.user_id, body.message)
        notify_review(db,task.reviewer_id,batch,version.id,"负责人留言")
    db.commit()
    return response("已更新协作", True)


def active(db, uid):
    u = db.get(User, uid)
    return u and str(u.is_active).lower() in ("true", "1")


def assigned(db, uid):
    return db.query(GEOReviewTask, GEOAssetVersion, GEODraftBatch, GEOCampaign).join(
        GEOAssetVersion, GEOAssetVersion.id == GEOReviewTask.version_id
    ).join(GEODraftBatch, GEODraftBatch.id == GEOReviewTask.batch_id).join(
        GEOCampaign, GEOCampaign.id == GEODraftBatch.campaign_id
    ).filter(GEOReviewTask.reviewer_id == uid, GEOAssetVersion.approval_status == "pending_review",
             GEOAssetVersion.user_id == GEODraftBatch.user_id, GEOCampaign.user_id == GEODraftBatch.user_id)


def allowed(db, uid, batch, campaign):
    if not active(db, batch.user_id) or not members(db, batch).filter(User.id == uid).first():
        return False
    policy = rights(db, campaign)
    return policy["batch_generation"] and policy["org_id"] == batch.org_id


@router.get("/review-inbox")
def inbox(res: Response, user=Depends(get_current_user), db=Depends(get_db)):
    uid = user_id(user)
    res.headers["Cache-Control"] = "no-store"
    result = []
    for task, version, batch, campaign in assigned(db, uid).order_by(GEOReviewTask.id):
        if not allowed(db, uid, batch, campaign):
            continue
        item = next((i for i in geo_batches.manifest(db, batch, True, editorial=True)["items"]
                     if i["version_id"] == version.id and i.get("approval") == "pending_review"), None)
        if item and geo_ballot.pending(db,version,uid):
            result.append(dict(project=campaign.name,comments=[],item=dict(version_id=version.id,question=item["question"],blind=True)))
        elif item:
            result.append(dict(project=campaign.name, **thread(db, task), item={
                k: item.get(k) for k in ("title", "draft", "structure", "question", "sources", "scores", "version_id")
            }))
        if len(result) >= 20:
            break
    return response("我的待审", result)


class Ratings(Input):
    fidelity:int=Field(ge=1,le=5)
    clarity:int=Field(ge=1,le=5)
    substance:int=Field(ge=1,le=5)

class Vote(Input):
    choice:Literal["A","B","tie","skip"]
    a:Ratings|None=None
    b:Ratings|None=None
    note:str=Field("",max_length=500)

def ballot_context(db,uid,version_id):
    row=assigned(db,uid).filter(GEOReviewTask.version_id==version_id).first()
    if not row:
        raise HTTPException(404,"盲评任务不可用")
    task,v,batch,campaign=row
    geo_batches.batch_policy(db,campaign)
    job,ballot,current=geo_ballot.locked(db,batch,v.generation_job_id,version_id)
    db.refresh(task)
    if (job.asset_version_id!=version_id or job.user_id==uid or current.approval_status!="pending_review"
        or task.reviewer_id!=uid or not allowed(db,uid,batch,campaign) or str(uid) in ballot["votes"]):
        raise HTTPException(409,"盲评已结束或指派状态已变更")
    return job,ballot

@router.get("/review-inbox/{version_id}/blind")
def blind(version_id:int,res:Response,user=Depends(get_current_user),db=Depends(get_db)):
    res.headers["Cache-Control"]="no-store"
    _,ballot=ballot_context(db,user_id(user),version_id)
    return response("独立盲评",geo_ballot.blind(ballot))

@router.post("/review-inbox/{version_id}/blind")
def vote(version_id:int,body:Vote,user=Depends(get_current_user),db=Depends(get_db)):
    uid=user_id(user)
    job,ballot=ballot_context(db,uid,version_id)
    geo_ballot.vote(db,job,ballot,uid,body)
    return response("已记录，不改变批准状态",True)


@router.post("/review-inbox/{version_id}")
def reply(version_id: int, body: Reply, user=Depends(get_current_user), db=Depends(get_db)):
    uid = user_id(user)
    pair = assigned(db, uid).filter(GEOReviewTask.version_id == version_id).first()
    if not pair:
        raise HTTPException(404, "任务不可用")
    task, version, batch, campaign = pair
    geo_batches.batch_policy(db, campaign)
    job_id = version.generation_job_id
    _, _, current = geo_editorial.latest(db, batch, job_id)
    db.refresh(task)
    if (current.id != version_id or current.approval_status != "pending_review" or task.reviewer_id != uid
            or not allowed(db, uid, batch, campaign)):
        raise HTTPException(409, "指派已变更或权限已失效")
    notify_review(db,batch.user_id,batch,version_id,{"comment":"审稿人留言","approve":"审核通过","reject":"退回修改"}[body.action])
    if body.action == "comment":
        comment(db, task, uid, body.message)
        db.commit()
    else:
        action = geo_editorial.ReviewAction(version_id=version_id, action=body.action, reason=body.message)
        geo_editorial.change(db, batch, job_id, action, reviewer_id=uid)
    return response("已处理", True)


def approved(db, campaign, batch, selection):
    result = geo_editorial.export_approved(db, batch, selection.versions)
    return geo_documents.projection(result, selection.label, active_branding(db, campaign))


@router.post(ROOT + "/document/{fmt}")
def document(fmt: Format, body: Selection, batch=Depends(owned), campaign=Depends(project), db=Depends(get_db)):
    return geo_documents.download(approved(db, campaign, batch, body), fmt)


@router.post(ROOT + "/release")
def release(body: Selection, res: Response, batch=Depends(owned), campaign=Depends(project), db=Depends(get_db)):
    require(db, campaign, "white_label")
    approved(db, campaign, batch, body)
    row = db.query(GEOClientRelease).filter_by(batch_id=batch.id).first()
    if not row:
        row = GEOClientRelease(batch_id=batch.id)
        db.add(row)
    token = secrets.token_urlsafe(32)
    row.digest = hashlib.sha256(token.encode()).hexdigest()
    row.versions, row.label = body.versions, body.label
    row.expires = int(time.time()) + 7 * 86400
    geo_handoff.new_round(db, batch, row)
    db.commit()
    res.headers["Cache-Control"] = "no-store"
    return response("仅显示一次", {"token": token, "expires": row.expires})


@router.delete(ROOT + "/release")
def withdraw(batch_id: int, campaign=Depends(project), db=Depends(get_db)):
    batch = db.query(GEODraftBatch).filter_by(id=batch_id, campaign_id=campaign.id, user_id=campaign.user_id).first()
    if not batch:
        raise HTTPException(404, "批次不存在")
    lock_org(db, batch.org_id)
    previous = geo_handoff.history(db, batch).with_for_update().first()
    if previous and previous.state == "pending":
        previous.state, previous.closed = "withdrawn", int(time.time())
    db.query(GEOClientRelease).filter_by(batch_id=batch.id).delete()
    db.commit()
    return response("已撤回", True)


def resolve_link(db, key, *, deciding=False):
    x_delivery_link = key
    digest = hashlib.sha256(x_delivery_link.encode()).hexdigest()
    row = db.query(GEOClientRelease).filter_by(digest=digest).filter(
        GEOClientRelease.expires > int(time.time())).first()
    if not row:
        raise HTTPException(404, "交付链接已失效")
    batch = db.get(GEODraftBatch, row.batch_id)
    if deciding:
        lock_org(db, batch.org_id)
        row = db.query(GEOClientRelease).filter_by(digest=digest, batch_id=batch.id).filter(
            GEOClientRelease.expires > int(time.time())).populate_existing().with_for_update().first()
        if not row:
            raise HTTPException(404, "链接已更新，请重新打开")
    query = db.query(GEOHandoff).filter_by(batch_id=batch.id, digest=digest)
    ticket = (query.with_for_update() if deciding else query).first()
    if not ticket or ticket.named_only or ticket.versions != row.versions or ticket.state in ("withdrawn", "expired", "revising", "resubmitted"):
        raise HTTPException(404, "交付记录已失效")
    campaign = db.query(GEOCampaign).filter_by(id=batch.campaign_id, user_id=batch.user_id).first()
    if (not campaign or not active(db, batch.user_id)
            or require(db, campaign, "white_label")["org_id"] != batch.org_id
            or require(db, campaign, "batch_generation")["org_id"] != batch.org_id):
        raise HTTPException(403, "客户交付已暂停")
    return ticket, approved(db, campaign, batch, row)


def resolve(x_delivery_link: str = Header(default=""), db=Depends(get_db)):
    ticket, doc = resolve_link(db, x_delivery_link)
    return dict(doc, decision=ticket.state)


@router.post("/client-delivery/decision")
def decision(body: Decision, res: Response, x_delivery_link: str = Header(default=""), db=Depends(get_db)):
    ticket, _ = resolve_link(db, x_delivery_link, deciding=True)
    res.headers["Cache-Control"] = "no-store"
    return response("已记录本轮意见", geo_handoff.decide(db, ticket, body))


@router.post(ROOT + "/tickets/{ticket_id}/start")
def start(ticket_id: int, batch=Depends(owned), db=Depends(get_db)):
    return response("已撤回旧链接并建立修订稿", geo_handoff.start_revision(db, batch, ticket_id))


@router.get(ROOT + "/jobs/{job_id}/compare")
def compare(job_id: int, res: Response, before: int | None = None, after: int | None = None,
            batch=Depends(owned), db=Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    return response("版本对照", geo_handoff.compare(db, batch, job_id, before, after))


@router.get("/campaigns/{campaign_id}/delivery/knowledge/{snapshot_id}")
def knowledge(snapshot_id: int, res: Response, q: str = "", campaign=Depends(project), db=Depends(get_db)):
    require(db, campaign, "batch_generation")
    res.headers["Cache-Control"] = "no-store"
    return response("快照核查", geo_insights.knowledge(db, campaign, snapshot_id, q))


@router.get("/campaigns/{campaign_id}/delivery/queue")
def queue(res: Response, campaign=Depends(project), db=Depends(get_db)):
    org_id = require(db, campaign, "batch_generation")["org_id"]
    res.headers["Cache-Control"] = "no-store"
    return response("交付待办", geo_insights.queue(db, campaign, org_id))


@router.get("/client-delivery")
def preview(res: Response, doc=Depends(resolve)):
    res.headers["Cache-Control"] = "no-store"
    return response("已批准交付", doc)


@router.get("/client-delivery/{fmt}")
def client_document(fmt: Format, doc=Depends(resolve)):
    return geo_documents.download(doc, fmt)
