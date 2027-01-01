"""Internal project desk: batch actions, reusable writing presets and handoff tracking."""

import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field
from sqlalchemy import func

from backend.models.geo_trusted_models import (
    GEOClientAnnotation,
    GEOClientSeat,
    GEODraftBatch,
    GEOHandoff,
    GEOStudioProfile,
)
from backend.routers.geo_production import sample_style
from backend.routers.geo_studio import BASE, context, get_db, project, response
from backend.routers.geo_workspace import ROOT, Input, owned
from backend.services import geo_batches, geo_bulk
from backend.services.geo_production import Voice
from backend.services.geo_rights import active_branding, require

router = APIRouter()
CTX = Depends(context)
PROJECT = Depends(project)
DB = Depends(get_db)
BATCH = Depends(owned)


class Pin(Input):
    job: int = Field(gt=0)
    version: int = Field(gt=0)


class Selection(Input):
    items: list[Pin] = Field(min_length=1, max_length=geo_batches.MAX_ITEMS)


class Command(Selection):
    action: Literal["submit", "approve", "reject", "save", "repair"]
    apply: bool = False
    reason: str = Field("", max_length=500)
    prefix: str = Field("", max_length=80)
    find: str = Field("", max_length=120)
    replacement: str = Field("", max_length=240)


class Archive(Selection):
    formats: list[Literal["docx", "pdf", "md"]] = Field(min_length=1, max_length=3)


@router.post(ROOT + "/bulk")
def bulk(body: Command, res: Response, batch=BATCH, db=DB):
    res.headers["Cache-Control"] = "no-store"
    preview = geo_bulk.process(db, batch, body)
    if not body.apply:
        return response("仅预览，未修改", {"preview": preview})
    return response(
        "整组选中稿件已更新",
        {"batch": geo_batches.manifest(db, batch, True, editorial=True)},
    )


@router.post(ROOT + "/archive")
def archive(body: Archive, batch=BATCH, campaign=PROJECT, db=DB):
    return geo_bulk.archive(db, batch, body, active_branding(db, campaign))


class Preset(Input):
    include_layout: bool = False
    label: str = Field(min_length=1, max_length=48)


class Example(Pin):
    batch: int = Field(gt=0)


def library(campaign, ctx):
    return geo_batches.preferences(campaign, ctx["org_id"]).get("presets", [])


def update(db, campaign, ctx, entries, **changes):
    pref = geo_batches.preferences(campaign, ctx["org_id"])
    settings = {
        **(campaign.settings or {}),
        "publication": {**pref, "org": ctx["org_id"], "presets": entries},
    }
    if "layout" in changes:
        settings["publication"]["layout"] = changes.pop("layout")
    if "rules" in changes:
        settings["publication"]["rules"] = changes.pop("rules")
    campaign.settings = {**settings, **changes}
    db.commit()


def source(db, ctx, ref):
    batch = db.query(GEODraftBatch).filter_by(**ctx, id=ref["batch"]).first()
    if not batch:
        raise HTTPException(409, "范文批次不可用")
    return sample_style(db, batch, ref["job"], ref["version"])


@router.get(BASE + "/presets")
def presets(res: Response, ctx=CTX, campaign=PROJECT):
    res.headers["Cache-Control"] = "no-store"
    return response("本项目模板与范文", library(campaign, ctx))


@router.post(BASE + "/presets")
def capture(body: Preset, ctx=CTX, campaign=PROJECT, db=DB):
    db.refresh(campaign, with_for_update=True)
    entries = library(campaign, ctx)
    if any(r["label"] == body.label and r["kind"] == "template" for r in entries):
        raise HTTPException(409, "已有同名模板")
    profile = db.query(GEOStudioProfile).filter_by(**ctx).first()
    rules = geo_batches.preferences(campaign, ctx["org_id"]).get("rules", {})
    item = {
        "kind": "template",
        "label": body.label,
        "voice": profile.voice if profile else Voice().model_dump(),
        "rules": {
            k: v for k, v in rules.items() if k in ("guidance", "preferred", "cadence", "perspective", "ending")
        },
    }
    if body.include_layout:
        require(db, campaign, "white_label")
        from backend.routers.geo_publication import Layout

        layout = geo_batches.preferences(campaign, ctx["org_id"]).get("layout") or {}
        item["layout"] = Layout.model_validate(layout).model_dump(exclude_none=True)
    return insert(db, campaign, ctx, entries, item)


def insert(db, campaign, ctx, entries, item):
    if len(entries) >= 30:
        raise HTTPException(422, "项目模板和范文合计最多 30 项")
    from uuid import uuid4

    item["id"] = uuid4().hex
    update(db, campaign, ctx, [item, *entries])
    return response("已保存", item)


@router.post(BASE + "/examples")
def bookmark(body: Example, ctx=CTX, campaign=PROJECT, db=DB):
    db.refresh(campaign, with_for_update=True)
    entries = library(campaign, ctx)
    ref = body.model_dump()
    if any(r.get("source") == ref for r in entries):
        raise HTTPException(409, "已经收藏该版本")
    version, style = source(db, ctx, ref)
    return insert(
        db,
        campaign,
        ctx,
        entries,
        {"label": version.title, "kind": "example", "source": ref, "rhythm": style},
    )


def lookup(entries, key):
    item = next((r for r in entries if r["id"] == key), None)
    if not item:
        raise HTTPException(404, "模板或范文已移除")
    return item


@router.post(BASE + "/presets/{key}/apply")
def apply_preset(key: str, ctx=CTX, campaign=PROJECT, db=DB):
    db.refresh(campaign, with_for_update=True)
    entries = library(campaign, ctx)
    item = lookup(entries, key)
    if item["kind"] == "example":
        _, style = source(db, ctx, item["source"])
        update(db, campaign, ctx, entries, rhythm=dict(style, org_id=ctx["org_id"]))
    else:
        current = geo_batches.preferences(campaign, ctx["org_id"]).get("rules", {})
        rules = {
            "snapshot": current.get("snapshot"),
            "avoid": current.get("avoid", []),
            **({"standards": current["standards"]} if current.get("standards") else {}),
            "guidance": "",
            **item["rules"],
        }
        if any(b in p for p in rules.get("preferred") or [] for b in rules["avoid"]):
            raise HTTPException(409, "模板推荐词与当前禁用词冲突")
        row = db.query(GEOStudioProfile).filter_by(
            **ctx
        ).with_for_update().first() or GEOStudioProfile(**ctx)
        row.voice = Voice.model_validate(item["voice"]).model_dump()
        db.add(row)
        extra = {}
        if item.get("layout"):
            require(db, campaign, "white_label")
            from backend.routers.geo_publication import Layout

            extra["layout"] = Layout.model_validate(item["layout"]).model_dump(exclude_none=True)
        update(db, campaign, ctx, entries, rules=rules, **extra)
    return response("已应用于后续文章", True)


@router.delete(BASE + "/presets/{key}")
def remove(key: str, ctx=CTX, campaign=PROJECT, db=DB):
    db.refresh(campaign, with_for_update=True)
    entries = library(campaign, ctx)
    lookup(entries, key)
    update(db, campaign, ctx, [i for i in entries if i["id"] != key])
    return response("已移除，当前偏好不变", True)


@router.get(BASE + "/review-board")
def board(res: Response, ctx=CTX, campaign=PROJECT, db=DB):
    require(db, campaign, "white_label")
    res.headers["Cache-Control"] = "no-store"
    tickets = (
        db.query(GEOHandoff)
        .join(GEODraftBatch, GEODraftBatch.id == GEOHandoff.batch_id)
        .filter(
            GEODraftBatch.user_id == ctx["user_id"],
            GEODraftBatch.campaign_id == ctx["campaign_id"],
            GEODraftBatch.org_id == ctx["org_id"],
        )
        .order_by(GEOHandoff.id.desc())
        .limit(50)
        .all()
    )
    ids = [t.id for t in tickets]
    active = GEOClientSeat
    note = GEOClientAnnotation
    unanswered = dict(
        db.query(active.handoff_id, func.count(note.id))
        .join(note, note.seat_id == active.id)
        .filter(
            active.handoff_id.in_(ids),
            active.revoked.is_(None),
            active.role == "approver",
            note.answer.is_(None),
        )
        .group_by(active.handoff_id)
        .all()
    )
    now = int(time.time())
    rows = []
    for ticket in tickets:
        status = ticket.state
        if status == "pending" and ticket.expires <= now:
            status = "expired"
        rows.append(
            {
                "id": ticket.id,
                "batch": ticket.batch_id,
                "state": status,
                "label": ticket.label,
                "expires": ticket.expires,
                "created": ticket.created,
                "unanswered": unanswered.get(ticket.id, 0)
                if status == "pending"
                else 0,
                "item": ticket.item,
                "started": ticket.started,
                "closed": ticket.closed,
            }
        )
    return response("最近五十轮", rows)


class Blend(Input):
    keys: list[str] = Field(min_length=2, max_length=10)
    apply: bool = False


@router.post(BASE + "/blend")
def blend(body: Blend, ctx=CTX, campaign=PROJECT, db=DB):
    from statistics import median

    db.refresh(campaign, with_for_update=True)
    entries = library(campaign, ctx)
    items = [lookup(entries, k) for k in body.keys]
    if len(set(body.keys)) != len(items) or any(
        item["kind"] != "example" for item in items
    ):
        raise HTTPException(422, "请选择不同的批准范文")
    styles = [source(db, ctx, item["source"])[1] for item in items]
    style = {
        "sentence_chars": round(median(s["sentence_chars"] for s in styles)),
        **{
            k: sum(s[k] for s in styles) * 2 > len(styles)
            for k in ("compact", "questions")
        },
    }
    if body.apply:
        update(db, campaign, ctx, entries, rhythm=dict(style, org_id=ctx["org_id"]))
    return response("已应用" if body.apply else "仅预览", style)
