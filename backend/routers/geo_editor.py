"""Project editorial tools. Separate team assets from private in-progress copies."""

import asyncio
import os
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field
from sqlalchemy.exc import IntegrityError

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOEditorBuffer,
    GEOSharedItem,
)
from backend.routers.geo_studio import BASE, context, get_db, project, response
from backend.routers.geo_workspace import ROOT, Input, owned
from backend.services import geo_batches, geo_depth, geo_edition, geo_editorial
from backend.services.geo_rights import Branding, lock_org

router = APIRouter()
DB = Depends(get_db)
CTX = Depends(context)
BATCH = Depends(owned)
PROJECT = Depends(project)
EDITOR = ROOT + "/jobs/{job_id}/editor"


class Resource(Input):
    scope: Literal["project", "team"] = "project"
    label: str = Field(min_length=1, max_length=100)
    kind: Literal["topic", "excerpt", "image"]
    body: str = Field(min_length=1, max_length=180000)


class Selection(Input):
    version_id: int = Field(gt=0)
    title: str = Field("", max_length=500)
    content: str = Field(..., max_length=30000)


class Evaluation(Input):
    version_id: int = Field(gt=0)
    previous: int = Field(ge=0)
    fidelity: int = Field(ge=1, le=5, strict=True)
    clarity: int = Field(ge=1, le=5, strict=True)
    substance: int = Field(ge=1, le=5, strict=True)
    note: str = Field(min_length=1, max_length=240)


class Copy(Selection):
    mode: geo_edition.Mode


class Recovery(Selection):
    serial: int = Field(ge=0)
    edition: geo_edition.Edition


def assets(db, ctx):
    return (
        db.query(GEOSharedItem)
        .filter_by(org_id=ctx["org_id"])
        .filter(GEOSharedItem.project_id.in_((0, ctx["campaign_id"])))
    )


@router.get(BASE + "/library")
def library(res: Response, ctx=CTX, db=DB):
    res.headers["Cache-Control"] = "no-store"
    return response(
        "团队资料",
        [
            {
                "id": r.id,
                "kind": r.kind,
                "scope": "project" if r.project_id else "team",
                "label": r.label,
                "body": r.body,
                "mine": r.user_id == ctx["user_id"],
            }
            for r in assets(db, ctx).order_by(GEOSharedItem.id.desc()).all()
        ],
    )


@router.post(BASE + "/library")
def add(body: Resource, ctx=CTX, db=DB):
    lock_org(db, ctx["org_id"])
    query = db.query(GEOSharedItem).filter_by(org_id=ctx["org_id"])
    if query.count() >= 60 or (
        body.kind == "image" and query.filter_by(kind="image").count() >= 12
    ):
        raise HTTPException(422, "组织资料最多 60 项，图片最多 12 张")
    value = body.body
    if body.kind == "image":
        value = Branding(publisher=body.label[:80], logo=value).clean(ctx["org_id"])[
            "logo"
        ]
    elif len(value) > (500 if body.kind == "topic" else 1500):
        raise HTTPException(422, "选题最多 500 字，摘录最多 1500 字")
    entry = GEOSharedItem(
        project_id=ctx["campaign_id"] if body.scope == "project" else 0,
        user_id=ctx["user_id"],
        org_id=ctx["org_id"],
        kind=body.kind,
        label=body.label,
        body=value,
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "同类型资料标题重复") from exc
    return response("已共享", entry.id)


@router.delete(BASE + "/library/{item_id}")
def remove(item_id: int, ctx=CTX, db=DB):
    if (
        not assets(db, ctx)
        .filter_by(id=item_id, user_id=ctx["user_id"])
        .delete(synchronize_session=False)
    ):
        raise HTTPException(404, "仅可删除本人共享的资料")
    db.commit()
    return response("已移除", True)


def current(db, batch, job_id, version_id, draft=True):
    _, job, v = geo_editorial.latest(db, batch, job_id)
    if (
        job.generation_type != "article"
        or version_id != v.id
        or (draft and v.approval_status != "draft")
    ):
        raise HTTPException(409, "版本或状态已变化，请刷新后重新打开")
    return v, geo_editorial.live_snapshot(db, batch, v)


def buffer(db, vid):
    return db.query(GEOEditorBuffer).filter_by(version_id=vid)


@router.get(EDITOR)
def open_editor(job_id: int, version_id: int, res: Response, batch=BATCH, db=DB):
    res.headers["Cache-Control"] = "no-store"
    v, _ = current(db, batch, job_id, version_id)
    recovery = buffer(db, v.id).first()
    versions = (
        db.query(GEOAssetVersion.id, GEOAssetVersion.version, GEOAssetVersion.title)
        .filter_by(user_id=batch.user_id, asset_id=v.asset_id, generation_job_id=job_id)
        .filter(GEOAssetVersion.version < v.version)
        .order_by(GEOAssetVersion.version.desc())
        .limit(30)
    )
    return response(
        "草稿",
        {
            "history": [
                {"id": row.id, "revision": row.version, "title": row.title}
                for row in versions
            ],
            "recovery": dict(recovery.payload, serial=recovery.serial)
            if recovery
            else None,
        },
    )


@router.get(EDITOR + "/history/{prior_id}")
def history(
    job_id: int, version_id: int, prior_id: int, res: Response, batch=BATCH, db=DB
):
    res.headers["Cache-Control"] = "no-store"
    v, _ = current(db, batch, job_id, version_id)
    old = (
        db.query(GEOAssetVersion)
        .filter_by(
            id=prior_id,
            user_id=batch.user_id,
            asset_id=v.asset_id,
            generation_job_id=job_id,
            knowledge_snapshot_id=v.knowledge_snapshot_id,
        )
        .filter(GEOAssetVersion.version < v.version)
        .first()
    )
    if not old:
        raise HTTPException(404, "该版本不可用")
    edition = (old.quality_report or {}).get("structured_fields", {}).get("edition", {})
    return response(
        "仅载入编辑区", {"title": old.title, "content": old.content, "edition": edition}
    )


@router.put(EDITOR + "/buffer")
def autosave(job_id: int, body: Recovery, batch=BATCH, db=DB):
    v, _ = current(db, batch, job_id, body.version_id)
    payload = body.model_dump(exclude={"serial", "version_id"})
    if len(str(payload["edition"])) > 8000:
        raise HTTPException(422, "配套文案过长")
    try:
        if not body.serial:
            db.add(GEOEditorBuffer(version_id=v.id, serial=1, payload=payload))
        elif (
            buffer(db, v.id)
            .filter_by(serial=body.serial)
            .update(
                {"serial": body.serial + 1, "payload": payload},
                synchronize_session=False,
            )
            != 1
        ):
            raise HTTPException(409, "已有更新的暂存，请重新打开")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "已有更新的暂存，请重新打开") from exc
    return response("已暂存", body.serial + 1)


@router.delete(EDITOR + "/buffer")
def discard(job_id: int, version_id: int, serial: int, batch=BATCH, db=DB):
    v, _ = current(db, batch, job_id, version_id)
    if not buffer(db, v.id).filter_by(serial=serial).delete(synchronize_session=False):
        raise HTTPException(409, "暂存已变化")
    db.commit()
    return response("暂存已清除", True)


def evaluation_view(rows):
    latest = rows[0] if rows else None
    dimensions = {
        "fidelity": "逐句对照原文，删除无出处的断言，区分假设与事实",
        "clarity": "拆分长句，解释术语并补齐条件",
        "substance": "合并重复提问，补充可核查的差异和反例",
    }
    weak = [tip for key, tip in dimensions.items() if latest and latest[key] < 4]
    return {"history": rows, "actions": weak, "ready": bool(latest and not weak)}


@router.get(EDITOR + "/evaluation")
def evaluations(job_id: int, version_id: int, res: Response, batch=BATCH, db=DB):
    res.headers["Cache-Control"] = "no-store"
    current(db, batch, job_id, version_id)
    _, job, _ = geo_editorial.latest(db, batch, job_id)
    return response(
        "编辑复评",
        evaluation_view((job.quality_report or {}).get("_editor_reviews", [])),
    )


@router.post(EDITOR + "/evaluation")
def evaluate(job_id: int, body: Evaluation, res: Response, batch=BATCH, db=DB):
    import time

    res.headers["Cache-Control"] = "no-store"
    _, job, v = geo_editorial.latest(db, batch, job_id)
    if (
        job.generation_type != "article"
        or v.id != body.version_id
        or v.approval_status != "draft"
    ):
        raise HTTPException(409, "请重新打开当前草稿")
    geo_editorial.live_snapshot(db, batch, v)
    report = job.quality_report or {}
    old = report.get("_editor_reviews", [])
    if (old[0]["serial"] if old else 0) != body.previous:
        raise HTTPException(409, "已有新评价，请重新加载")
    if old and old[0]["version_id"] == v.id:
        raise HTTPException(409, "本版本已评价，请保存修订版后再评")
    review = {
        **body.model_dump(exclude={"previous"}),
        "serial": body.previous + 1,
        "revision": v.version,
        "at": int(time.time()),
    }
    rows = [review, *old[:19]]
    # Internal work record only. The original asset, client view and approval
    # decision are deliberately not updated by a subjective editor score.
    job.quality_report = {**report, "_editor_reviews": rows}
    db.commit()
    return response("编辑评价已记录", evaluation_view(rows))


@router.post(EDITOR + "/style")
def style(job_id: int, body: Selection, res: Response, batch=BATCH, db=DB):
    from backend.services.geo_revision_report import style_report

    res.headers["Cache-Control"] = "no-store"
    v, snap = current(db, batch, job_id, body.version_id)
    fields = (v.quality_report or {}).get("structured_fields") or {}
    return response(
        "风格一致性",
        style_report(
            body.content,
            fields.get("editorial_rules") or {},
            [
                m["content"]
                for m in snap.member_manifest["members"]
                if m.get("source_ids")
                and m.get("content")
                and m.get("entry_type") != "prohibited_claim"
            ],
        ),
    )


@router.post(EDITOR + "/suggestions")
def suggestions(job_id: int, body: Selection, res: Response, batch=BATCH, db=DB):
    from backend.services.geo_revision_suggestions import review

    res.headers["Cache-Control"] = "no-store"
    v, snap = current(db, batch, job_id, body.version_id)
    fields = (v.quality_report or {}).get("structured_fields") or {}
    return response(
        "全文修改建议",
        review(
            body.content,
            snap.member_manifest["members"],
            fields.get("editorial_rules") or {},
        ),
    )


@router.post(EDITOR + "/proof")
def proof(job_id: int, body: Selection, batch=BATCH, db=DB):
    _, snap = current(db, batch, job_id, body.version_id, False)
    return response(
        "段落证据",
        geo_edition.paragraphs(body.content, snap.member_manifest["members"]),
    )


@router.post(EDITOR + "/suggest")
def suggest(job_id: int, body: Copy, batch=BATCH, campaign=PROJECT, db=DB):
    v, snap = current(db, batch, job_id, body.version_id)
    if os.getenv("GEO_GENERATION_MODE") != "ollama":
        raise HTTPException(422, "仅支持本机模型")
    quotes = [
        f["content"]
        for f in snap.member_manifest["members"]
        if f.get("source_ids")
        and f["entry_type"] != "prohibited_claim"
        and f["content"] in body.content
    ]
    if not quotes:
        raise HTTPException(422, "请先在正文中逐字引用有来源的资料")
    rules = v.quality_report["structured_fields"].get("editorial_rules", {})
    with geo_depth.capacity() as free:
        if not free:
            raise HTTPException(429, "本机模型繁忙，请稍后重试")
        db.rollback()
        try:
            proposal = asyncio.run(
                asyncio.wait_for(
                    geo_edition.suggest(
                        body.mode, body.title, body.content, quotes, rules
                    ),
                    timeout=95,
                )
            )
        except Exception as exc:
            raise HTTPException(422, "未获得合格建议，原文没有变化") from exc
    policy = geo_batches.batch_policy(db, campaign)
    if policy["org_id"] != batch.org_id:
        raise HTTPException(409, "项目组织已变更")
    current(db, batch, job_id, body.version_id)
    geo_batches._charge(db, policy, 1)
    db.commit()
    return response("未保存的建议", proposal)
