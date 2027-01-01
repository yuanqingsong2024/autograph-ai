"""Project production controls and authenticated, single-round client grants."""
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import User
from backend.models.geo_trusted_models import (
    GEOCampaign, GEODraftBatch, GEOClientRelease, GEOHandoff, GEOClientSeat,
    GEOImprovement, GEOStudioProfile, GEOProductionPlan,
)
from backend.routers.geo_promotion_support import response, user_id
from backend.routers.geo_retention import project
from backend.routers.geo_workspace import ROOT, Decision, Format, Input, active, approved, owned
from backend.services import geo_batches, geo_studio as studio, geo_handoff, geo_documents
from backend.services import geo_annotations
from backend.services.geo_production import Voice
from backend.services.geo_rights import active_branding, lock_org, require, rights

router = APIRouter()
BASE = "/campaigns/{campaign_id}/delivery/studio"


class Suggestion(Input):
    issue_id: int = Field(gt=0)
    metric: Literal["mention_rate", "citation_rate", "fact_accuracy"]


class Action(Input):
    action: Literal["execute", "review"]
    note: str = Field(default="", max_length=500)


class Schedule(Input):
    recipe: geo_batches.BatchInput
    days: Literal[1, 7]
    runs: int = Field(ge=1, le=30)
    due: int = Field(gt=0)


class Control(Input):
    action: Literal["pause", "resume", "cancel"]


def context(campaign=Depends(project), db=Depends(get_db)):
    return studio.scope(campaign, geo_batches.batch_policy(db, campaign)["org_id"])


@router.get(BASE)
def overview(res: Response, campaign=Depends(project), db=Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    ctx = studio.scope(campaign, require(db, campaign, "batch_generation")["org_id"])
    row = db.query(GEOStudioProfile).filter_by(**ctx).first()
    plans = db.query(GEOProductionPlan).filter_by(**ctx).order_by(GEOProductionPlan.id.desc())
    tasks = db.query(GEOImprovement).filter_by(**ctx).order_by(GEOImprovement.id.desc())
    return response("生产与复盘", dict(voice=row.voice if row else Voice().model_dump(),
        observations=studio.observations(db, campaign),
        plans=[studio.plan_view(p) for p in plans], tasks=[studio.action_view(t) for t in tasks]))


@router.put(BASE + "/voice")
def voice(body: Voice, ctx=Depends(context), db=Depends(get_db)):
    if any(not t or len(t) > 32 for t in body.terms):
        raise HTTPException(422, "关键词须为 1–32 字")
    row = db.query(GEOStudioProfile).filter_by(**ctx).first() or GEOStudioProfile(**ctx)
    row.voice = dict(body.model_dump(), terms=list(dict.fromkeys(body.terms)))
    db.add(row)
    db.commit()
    return response("已保存", row.voice)


@router.post(BASE + "/tasks")
def create_task(body: Suggestion, ctx=Depends(context), campaign=Depends(project), db=Depends(get_db)):
    keys = dict(**ctx, issue_id=body.issue_id, metric=body.metric)
    row = db.query(GEOImprovement).filter_by(**keys).first()
    if not row:
        metric = next((m for m in studio.observations(db, campaign)
                       if m["issue"] == body.issue_id and m["metric"] == body.metric), None)
        if not metric:
            raise HTTPException(409, "未找到可比较的已交付月报")
        row = GEOImprovement(**keys, baseline=metric, state="open", created=int(time.time()))
        db.add(row)
        db.commit()
    return response("已加入任务", studio.action_view(row))


@router.post(BASE + "/tasks/{task_id}")
def transition(task_id: int, body: Action, ctx=Depends(context), campaign=Depends(project), db=Depends(get_db)):
    row = db.query(GEOImprovement).filter_by(**ctx, id=task_id).with_for_update().first()
    if not row:
        raise HTTPException(404, "任务不存在")
    return response("已更新", studio.update_task(db, campaign, row, body))


@router.post(BASE + "/plans")
def schedule(body: Schedule, ctx=Depends(context), campaign=Depends(project), db=Depends(get_db)):
    now = int(time.time())
    if not now < body.due <= now + 366 * 86400:
        raise HTTPException(422, "首次执行须在未来一年内")
    studio.validate_recipe(db, campaign, body.recipe, ctx["org_id"])
    recipe = body.recipe.model_dump(exclude={"request_id"})
    pending = db.query(GEOProductionPlan).filter_by(**ctx).filter(GEOProductionPlan.state != "finished").all()
    for key in ("strict","routing","compare"):
        if recipe.get(key) is None:
            recipe.pop(key,None)
    if recipe.get("priority") is None:
        recipe.pop("priority", None)
    if recipe.get("depth") is None:
        recipe.pop("depth",None)
    if recipe.get("longform") is None:
        recipe.pop("longform", None)
    if len(pending) >= 30 or any(p.due == body.due and p.recipe == recipe for p in pending):
        raise HTTPException(409, "计划已存在或已达 30 条上限")
    row = GEOProductionPlan(**ctx, recipe=recipe, interval_days=body.days, due=body.due,
                            state="active", remaining=body.runs, attempts=0)
    db.add(row)
    db.commit()
    return response("已安排", studio.plan_view(row))


@router.post(BASE + "/plans/{plan_id}")
def control(plan_id: int, body: Control, ctx=Depends(context), db=Depends(get_db)):
    row = db.query(GEOProductionPlan).filter_by(**ctx, id=plan_id).with_for_update().first()
    if not row:
        raise HTTPException(404, "计划不存在")
    if body.action == "cancel" and row.state != "finished":
        row.state, row.error = "finished", "手动终止"
    elif body.action == "pause" and row.state == "active":
        row.state = "paused"
    elif body.action == "resume" and row.state in ("paused", "blocked"):
        row.state, row.error = "active", None
    else:
        raise HTTPException(409, "计划状态已变更")
    db.commit()
    return response("已更新", studio.plan_view(row))


class Grant(Input):
    username: str = Field(min_length=1, max_length=100)
    role: Literal["reader", "approver"]
    include_metrics: bool = False
    ticket_id: int = Field(gt=0)


def summary(db, campaign):
    metrics = studio.observations(db, campaign)
    if not metrics:
        raise HTTPException(409, "尚无可分享的可比月报，请取消附带指标")
    return [{k: m[k] for k in ("period", "name", "value", "change", "count")}
            for m in metrics if m["issue"] == metrics[0]["issue"]]


@router.post(ROOT + "/seats")
def grant(body: Grant, batch=Depends(owned), campaign=Depends(project), db=Depends(get_db)):
    require(db, campaign, "white_label")
    release = db.query(GEOClientRelease).filter_by(batch_id=batch.id).first()
    ticket = geo_handoff.history(db, batch).with_for_update().first()
    if (not release or not ticket or ticket.id != body.ticket_id or ticket.digest != release.digest
            or ticket.expires <= int(time.time()) or ticket.state != "pending"):
        raise HTTPException(409, "仅可授权当前待验收的交付轮次")
    approved(db, campaign, batch, ticket)
    client = db.query(User).filter_by(username=body.username).first()
    if not client or client.id == batch.user_id or not active(db, client.id):
        raise HTTPException(422, "请核对客户账号")
    keys = dict(handoff_id=ticket.id, client_id=client.id)
    row = db.query(GEOClientSeat).filter_by(**keys).first() or GEOClientSeat(**keys)
    ticket.named_only = 1
    row.role, row.revoked = body.role, None
    row.summary = summary(db, campaign) if body.include_metrics else None
    db.add(row)
    db.commit()
    return response("本轮已切换为实名交付", row.id)


@router.delete(ROOT + "/seats/{seat_id}")
def revoke(seat_id: int, batch=Depends(owned), db=Depends(get_db)):
    row = db.query(GEOClientSeat).join(GEOHandoff).filter(
        GEOHandoff.batch_id == batch.id, GEOClientSeat.id == seat_id).with_for_update().first()
    if not row:
        raise HTTPException(404, "授权不存在")
    row.revoked = row.revoked or int(time.time())
    db.commit()
    return response("已撤销", True)


def seats(db, uid):
    return db.query(GEOClientSeat, GEOHandoff, GEODraftBatch, GEOCampaign).join(
        GEOHandoff, GEOHandoff.id == GEOClientSeat.handoff_id).join(
        GEODraftBatch, GEODraftBatch.id == GEOHandoff.batch_id).join(
        GEOCampaign, GEOCampaign.id == GEODraftBatch.campaign_id).filter(
        GEOClientSeat.client_id == uid, GEOClientSeat.revoked.is_(None),
        GEOCampaign.user_id == GEODraftBatch.user_id)


def current(db, ticket, batch, campaign):
    policy = rights(db, campaign)
    return bool(policy["white_label"] and policy["batch_generation"] and policy["org_id"] == batch.org_id
                and active(db, batch.user_id) and ticket.expires > int(time.time())
                and ticket.state in ("pending", "accepted", "changes")
                and db.query(GEOClientRelease).filter_by(batch_id=batch.id, digest=ticket.digest).first())


@router.get("/client-space")
def portal(res: Response, user=Depends(get_current_user), db=Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    uid = user_id(user)
    rows = seats(db, uid).order_by(GEOHandoff.id.desc()).limit(100) if active(db, uid) else []
    return response("我的交付", [dict(id=s.id, role=s.role, label=t.label, created=t.created,
        expires=t.expires, state=t.state, available=current(db, t, b, c)) for s, t, b, c in rows])


def resolve(db, uid, seat_id, deciding=False, *, include_layout=False):
    query = seats(db, uid).filter(GEOClientSeat.id == seat_id)
    entry = query.first()
    if entry and deciding:
        lock_org(db, entry[2].org_id)
        entry = query.populate_existing().with_for_update().first()
    if not entry or not active(db, uid) or not current(db, *entry[1:]):
        raise HTTPException(404, "本轮授权不可用")
    seat, ticket, batch, campaign = entry
    if deciding and seat.role != "approver":
        raise HTTPException(403, "仅验收人可提交意见")
    doc = approved(db, campaign, batch, ticket)
    branding = active_branding(db, campaign) or {}
    doc.update({k: branding.get(k, "") for k in ("logo", "color", "footer")})
    if include_layout:
        from backend.services.geo_batches import preferences
        doc["layout"] = preferences(campaign, batch.org_id).get("layout", {})
    return seat, ticket, doc


@router.get("/client-space/{seat_id}")
def open_round(seat_id: int, res: Response, user=Depends(get_current_user), db=Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    seat, ticket, doc = resolve(db, user_id(user), seat_id)
    notes = geo_annotations.by_seat(db,seat) if seat.role == "approver" else []
    if seat.role == "approver" and seat.signed:
        doc["receipt"] = {k: getattr(ticket, k) for k in ("item","rating","note","decided")}
    return response("本轮交付", dict(doc, decision=ticket.state, role=seat.role, metrics=seat.summary or [],
                    annotations=[geo_annotations.view(n) for n in notes]))


@router.get("/client-space/{seat_id}/file/{fmt}")
def download(seat_id: int, fmt: Format, user=Depends(get_current_user), db=Depends(get_db)):
    return geo_documents.download(resolve(db, user_id(user), seat_id)[2], fmt)


@router.get("/client-space/{seat_id}/brief")
def brief(seat_id: int, user=Depends(get_current_user), db=Depends(get_db),
          template: Literal["summary", "acceptance", "manuscript","revision","cover","delivery"] = "summary",
          fmt: Literal["html", "pdf"] = "html"):
    from backend.services.geo_summary import report
    seat, ticket, doc = resolve(db, user_id(user), seat_id, include_layout=True)
    if template in ("revision","delivery"):
        from backend.services.geo_revision_report import client_report
        batch=db.get(GEODraftBatch,ticket.batch_id)
        doc["revisions"]=client_report(db,ticket,batch)
    if fmt == "pdf" and template != "delivery":
        raise HTTPException(422, "仅交付核验报告可选 PDF")
    return report(doc, ticket, seat.summary, template, doc.pop("layout"), fmt=fmt)



@router.post("/client-space/{seat_id}/decision")
def sign(seat_id: int, body: Decision, user=Depends(get_current_user), db=Depends(get_db)):
    seat, ticket, _ = resolve(db, user_id(user), seat_id, True)
    if ticket.state != "pending" and not seat.signed:
        raise HTTPException(409, "本轮已有验收意见")
    seat.signed = seat.signed or int(time.time())
    return response("已提交", geo_handoff.decide(db, ticket, body))


class AnnotationReply(Input):
    message: str = Field(min_length=1, max_length=500)


class Annotation(AnnotationReply):
    item: int = Field(ge=0)
    line: int = Field(gt=0)


@router.post("/client-space/{seat_id}/annotations")
def annotate(seat_id:int,body:Annotation,res:Response,user=Depends(get_current_user),db=Depends(get_db)):
    res.headers["Cache-Control"]="no-store"
    seat,ticket,doc=resolve(db,user_id(user),seat_id,True)
    return response("已提交批注",geo_annotations.add(db,seat,ticket,doc,body))


@router.post(ROOT + "/annotations/{note_id}/reply")
def answer(note_id:int,body:AnnotationReply,res:Response,batch=Depends(owned),campaign=Depends(project),db=Depends(get_db)):
    res.headers["Cache-Control"]="no-store"
    require(db,campaign,"white_label")
    lock_org(db,batch.org_id)
    return response("已回复",geo_annotations.reply(db,batch,note_id,body.message))
