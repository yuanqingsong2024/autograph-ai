"""Project publishing preferences, schedule changes and staged knowledge imports."""

import asyncio
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from pydantic import Field
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOKnowledgeBase,
    GEOProductionPlan,
)
from backend.routers.geo_studio import BASE, context, get_db, project, response
from backend.routers.geo_workspace import ROOT, Input, owned
from backend.services import (
    geo_batches,
    geo_chapters,
    geo_depth,
    geo_editorial,
    geo_sources,
    geo_studio,
)
from backend.services.geo_rights import require

router = APIRouter()
PROJ = Depends(project)
DB = Depends(get_db)
CTX = Depends(context)
OWNED = Depends(owned)


class Rules(Input):
    perspective: Literal["reader","advisor","team"] | None = None
    ending: Literal["question","action","comparison"] | None = None
    standards: dict[str, str] | None = Field(None, max_length=20)
    cadence: Literal["brief", "analysis", "balanced"] | None = None
    preferred: list[str] | None = Field(None, max_length=8)
    snapshot: int | None = Field(None, gt=0)
    guidance: str = Field("", max_length=300)
    avoid: list[str] = Field(default_factory=list, max_length=12)


class RepairItem(Input):
    job:int=Field(gt=0,strict=True)
    attempt:int=Field(gt=0,strict=True)
    keep:int=Field(ge=0,le=10,strict=True)


class RepairBatch(Input):
    items:list[RepairItem]=Field(min_length=1,max_length=20)


@router.post(ROOT+"/repair-failed",status_code=202)
def repair_failed(body:RepairBatch,batch=OWNED,campaign=PROJ,db=DB):
    attempts={row.job:row.attempt for row in body.items}
    if len(attempts)!=len(body.items):
        raise HTTPException(422,"任务不可重复")
    geo_batches.recover_groups(db,campaign,{batch.id:attempts},keep_chapters={row.job:row.keep for row in body.items})
    return response("已重新排队",True)


class Layout(Input):
    catalog_title: str | None = Field(None,max_length=36)
    closing: str | None = Field(None,max_length=180)
    per_page: int | None = Field(None,ge=2,le=10,strict=True)
    hide_metrics: bool | None = None
    page_catalog: bool | None = None
    introduction: str | None = Field(None, max_length=160)
    signoff: bool | None = None
    headline: str = Field("", max_length=48)
    accent: str = Field("#075c5a", pattern="^#[a-fA-F0-9]{6}$")
    order: Literal["metrics", "catalog"] = "metrics"
    compact: bool = False


class Publication(Input):
    rules: Rules
    layout: Layout | None = None


class Move(Input):
    previous: int = Field(gt=0)
    due: int = Field(gt=0)


@router.get(BASE + "/publication")
def configuration(res: Response, campaign=PROJ, db=DB):
    res.headers["Cache-Control"] = "no-store"
    policy = require(db, campaign, "batch_generation")
    saved = geo_batches.preferences(campaign, policy["org_id"])
    return response(
        "项目规范",
        {
            "rules": saved.get("rules", Rules().model_dump()),
            "layout": saved.get("layout", Layout().model_dump(exclude_none=True))
            if policy["white_label"]
            else None,
            "offline": os.getenv("GEO_GENERATION_MODE") == "ollama",
        },
    )


@router.put(BASE + "/publication")
def configure(body: Publication, campaign=PROJ, ctx=CTX, db=DB):
    if body.layout is not None:
        require(db, campaign, "white_label")
    if body.rules.snapshot:
        geo_batches._check_snapshot(db, campaign, body.rules.snapshot)
    if any(
        not t or len(t) > 24 or any(b in t for b in body.rules.avoid)
        for t in body.rules.preferred or []
    ):
        raise HTTPException(422, "推荐用语须为 1–24 字，且不能包含禁用词")
    standards = body.rules.standards or {}
    for alias, canonical in standards.items():
        if (
            not 1 <= len(alias) <= 24
            or not 1 <= len(canonical) <= 48
            or alias == canonical
            or any(t in canonical for t in body.rules.avoid)
            or any(t in alias + canonical for t in ("\n", "\r", "="))
            or canonical in standards
        ):
            raise HTTPException(422, "请检查别名、标准表述、循环映射或禁用词")
    if any(not t or len(t) > 32 for t in body.rules.avoid):
        raise HTTPException(422, "每个禁用词限一至三十二字")
    db.refresh(campaign, with_for_update=True)
    saved = geo_batches.preferences(campaign, ctx["org_id"])
    updated = {
        **saved,
        "org": ctx["org_id"],
        "rules": body.rules.model_dump(
            exclude={
                k
                for k in ("preferred", "cadence", "standards", "perspective", "ending")
                if getattr(body.rules, k) is None
            }
        ),
    }
    if body.layout is not None:
        updated["layout"] = body.layout.model_dump(exclude_none=True)
    campaign.settings = {**(campaign.settings or {}), "publication": updated}
    db.commit()
    return response("规范已更新", True)


@router.post(BASE + "/plans/{plan_id}/move")
def move(plan_id: int, body: Move, campaign=PROJ, ctx=CTX, db=DB):
    now = int(time.time())
    if not now < body.due <= now + 366 * 86400:
        raise HTTPException(422, "请在未来一年内排期")
    plans = db.query(GEOProductionPlan).filter_by(**ctx)
    plan = plans.filter_by(id=plan_id).populate_existing().with_for_update().first()
    if not plan or plan.due != body.previous or plan.state not in ("active", "paused"):
        raise HTTPException(409, "计划已更新、受阻或终止，请刷新")
    if any(
        p.id != plan_id and p.recipe == plan.recipe and p.state != "finished"
        for p in plans.filter_by(due=body.due)
    ):
        raise HTTPException(409, "此时已有相同计划")
    geo_studio.validate_recipe(
        db,
        campaign,
        geo_batches.BatchInput(**plan.recipe, request_id="calendar"),
        ctx["org_id"],
    )
    plan.due = body.due
    db.commit()
    return response("已改期", geo_studio.plan_view(plan))


@router.post(BASE + "/knowledge/{kb_id}/documents")
async def documents(
    kb_id: int, files: list[UploadFile], preview: bool = False, campaign=PROJ, db=DB
):
    require(db, campaign, "batch_generation")
    if not 1 <= len(files) <= 5:
        raise HTTPException(422, "一次请选择一至五份文档")
    kb = (
        db.query(GEOKnowledgeBase)
        .filter_by(
            id=kb_id, user_id=campaign.user_id, campaign_id=campaign.id, status="active"
        )
        .first()
    )
    if not kb:
        raise HTTPException(404, "请选择本项目的有效知识库")
    inputs = []
    for f in files:
        blob = await f.read(4 * 1024**2 + 1)
        if len(blob) > 4 * 1024**2:
            raise HTTPException(413, "单份文档最多 4 MiB")
        inputs.append((f.filename or "", blob))
    try:
        cleaned = {}
        rows = await run_in_threadpool(geo_sources.prepare, inputs, cleaned)
    except Exception as exc:
        raise HTTPException(
            422, "文件无法解析或超出限制，请检查格式、文字层、公式和条数"
        ) from exc
    if preview:
        existing = geo_sources.existing_keys(db, kb, rows)
        return response(
            "清洗预览，不写入知识库",
            {
                **cleaned,
                "existing": len(existing),
                "new": len(rows) - len(existing),
                "examples": [
                    {"file": n, "text": line[:180]}
                    for n, _, k, line in rows
                    if k not in existing
                ][:5],
            },
        )
    geo_batches.batch_policy(db, campaign)
    try:
        return response("已导入未审核草稿", geo_sources.ingest(db, kb, rows))
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "资料已更新，请刷新重试") from exc


class Rewrite(Input):
    version_id: int = Field(gt=0)
    chapter: int = Field(ge=0, le=9)
    heading: str = Field(min_length=1, max_length=60)
    mode: Literal["rewrite", "polish", "repair", "paragraph"]
    paragraph: int | None = Field(default=None, ge=0, le=1199)
    text: str = Field(min_length=8, max_length=1200)


@router.get(ROOT + "/jobs/{job_id}/previous")
def previous(job_id: int, version_id: int, res: Response, batch=OWNED, db=DB):
    res.headers["Cache-Control"] = "no-store"
    _, job, version = geo_editorial.latest(db, batch, job_id)
    if version.id != version_id:
        raise HTTPException(409, "版本已变化，请刷新")
    prior = (
        db.query(GEOAssetVersion)
        .filter_by(
            asset_id=version.asset_id, user_id=batch.user_id, generation_job_id=job.id
        )
        .filter(GEOAssetVersion.version < version.version)
        .order_by(GEOAssetVersion.version.desc())
        .first()
    )
    if not prior:
        raise HTTPException(404, "该稿件没有上一版")
    return response(
        "上一版",
        {"revision": prior.version, "title": prior.title, "content": prior.content},
    )


@router.post(ROOT + "/jobs/{job_id}/rewrite")
def rewrite(
    job_id: int, body: Rewrite, res: Response, batch=OWNED, campaign=PROJ, db=DB
):
    res.headers["Cache-Control"] = "no-store"
    if os.getenv("GEO_GENERATION_MODE") != "ollama":
        raise HTTPException(422, "局部改写只在本机模型模式提供")
    _, job, version = geo_editorial.latest(db, batch, job_id)
    fields = (version.quality_report or {}).get("structured_fields", {})
    if (
        version.id != body.version_id
        or version.approval_status != "draft"
        or not fields.get("depth")
    ):
        raise HTTPException(409, "仅可预览当前深度文章草稿")
    geo_editorial.live_snapshot(db, batch, version)
    try:
        _, headings, chapters = geo_chapters.split(version.content, fields["depth"])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if body.chapter >= len(chapters) or "\n" in body.heading:
        raise HTTPException(422, "章节无效")
    quotes = [f["text"] for f in fields["facts"]]
    history = geo_depth.corpus(db, job) + [
        geo_depth.fragments(t) for i, t in enumerate(chapters) if i != body.chapter
    ]
    rules = fields.get("editorial_rules") or {}
    if body.mode == "paragraph":
        parts = chapters[body.chapter].split("\n\n")
        n = body.paragraph
        if (
            n is None
            or n >= len(parts)
            or headings[body.chapter] != body.heading
            or parts[n].strip() != body.text
        ):
            raise HTTPException(409, "段落与已保存版本不一致，请先保存并刷新")
        if any(q and q in body.text for q in quotes):
            raise HTTPException(422, "含原文引用的段落不可整段重写")
        rules = dict(
            rules,
            上文=parts[n - 1][-120:] if n else "",
            下文=parts[n + 1][:120] if n + 1 < len(parts) else "",
        )
        history.extend(
            geo_depth.fragments(t) for i, t in enumerate(parts) if i != n and t.strip()
        )
    elif body.paragraph is not None:
        raise HTTPException(422, "仅段落改写可指定段号")
    with geo_depth.capacity() as free:
        if not free:
            raise HTTPException(429, "本机模型正忙，请稍后再试")
        # Do not hold the organization or version locks during inference.
        db.rollback()
        try:
            result = asyncio.run(
                asyncio.wait_for(
                    geo_chapters.propose(
                        body.mode, body.heading, body.text, quotes, rules, history
                    ),
                    timeout=95,
                )
            )
        except Exception as exc:
            raise HTTPException(
                422, "暂未得到符合规范的建议，请缩短选区或调整标题"
            ) from exc
        policy = geo_batches.batch_policy(db, campaign)
        if policy["org_id"] != batch.org_id:
            raise HTTPException(409, "当前项目组织已变化")
        _, _, current = geo_editorial.latest(db, batch, job_id)
        if current.id != body.version_id or current.approval_status != "draft":
            raise HTTPException(409, "版本已变化，请刷新")
        geo_editorial.live_snapshot(db, batch, current)
        geo_batches._charge(db, policy, 1)
        db.commit()
        return response("仅预览，未保存", {"text": result})
