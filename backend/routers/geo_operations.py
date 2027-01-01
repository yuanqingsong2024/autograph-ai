"""Admin follow-up desk: support and delivery only. Never retries or publishes work."""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.middleware.auth_middleware import require_admin
from backend.models.delivery_models import OperationsEvent as Event, ProductFeedback
from backend.models.geo_trusted_models import GEOGenerationJob, GEOMonthlyIssue, GEOReportJob, GEOSamplingRun
from backend.workers.delivery_health import delivery_counts

router = APIRouter(prefix="/api/v1/operations")
Kind = Literal["feedback", "generation", "sampling", "report", "monthly"]
State = Literal["open", "working", "closed"]
SOURCES = dict(feedback=ProductFeedback, generation=GEOGenerationJob, sampling=GEOSamplingRun,
               report=GEOReportJob, monthly=GEOMonthlyIssue)


class FollowUp(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    state: State
    note: str = Field(min_length=1, max_length=500)
    revision: int = Field(ge=0)


def timeline(db, kind, target):
    return db.query(Event).filter_by(kind=kind, target=target).order_by(Event.revision.desc())


def source_exists(db, kind, target):
    if not db.query(SOURCES[kind].id).filter_by(id=target).first():
        raise HTTPException(404, "该记录不存在")


@router.get("")
def inbox(res: Response, kind: Kind = "feedback", state: State | None = None,
          before: int | None = Query(None, gt=0), admin: dict = Depends(require_admin), db: Session = Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    model = SOURCES[kind]
    last = db.query(Event.target, func.max(Event.revision).label("rev")).filter_by(kind=kind).group_by(Event.target).subquery()
    fields = [model.id, model.created_at]
    if kind == "feedback":
        fields.extend([model.message, model.source, model.rating])
    else:
        fields.extend([model.campaign_id, model.status])
        if kind == "monthly":
            fields.extend([model.period, model.report_id, model.delivered_at])
    query = db.query(*fields, func.coalesce(Event.state, "open").label("state"),
                     func.coalesce(Event.revision, 0).label("revision"), Event.note, Event.operator).select_from(
        model).outerjoin(last, last.c.target == model.id).outerjoin(
            Event, and_(Event.kind == kind, Event.target == model.id, Event.revision == last.c.rev))
    if state:
        query = query.filter(func.coalesce(Event.state, "open") == state)
    if before:
        query = query.filter(model.id < before)
    rows = query.order_by(model.id.desc()).limit(26).all()
    return {"success": True, "data": {"items": [dict(r._mapping) for r in rows[:25]],
            "next": rows[24].id if len(rows) > 25 else None,
            "alerts": delivery_counts(db, datetime.now(timezone.utc))}}


@router.get("/{kind}/{target}")
def history(kind: Kind, target: int, res: Response, admin: dict = Depends(require_admin), db: Session = Depends(get_db)):
    res.headers["Cache-Control"] = "no-store"
    source_exists(db, kind, target)
    return {"success": True, "data": [dict(revision=e.revision, operator=e.operator, state=e.state,
            note=e.note, created_at=e.created_at) for e in timeline(db, kind, target).limit(50)]}


@router.post("/{kind}/{target}")
def follow(kind: Kind, target: int, body: FollowUp, admin: dict = Depends(require_admin), db: Session = Depends(get_db)):
    source_exists(db, kind, target)
    prior = timeline(db, kind, target).first()
    if body.revision != (prior.revision if prior else 0):
        raise HTTPException(409, "有新的处理记录，请刷新后核对")
    db.add(Event(kind=kind, target=target, operator=admin["id"], revision=body.revision + 1,
                 created_at=datetime.now(timezone.utc), note=body.note, state=body.state))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "记录冲突，请刷新") from exc
    return {"success": True, "data": {"revision": body.revision + 1}}
