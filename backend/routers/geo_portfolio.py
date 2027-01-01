"""Owner's multi-brand overview. No company-wide access to another editor's projects."""

import time

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field
from sqlalchemy import func

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOBrandProfile,
    GEOCampaign,
    GEOContentAsset,
    GEODraftBatch,
    GEOGenerationJob,
    GEOHandoff,
    GEOImprovement,
    GEOKnowledgeSnapshot,
    GEOMonthlyIssue,
    GEOProductionPlan,
    GEOQuestionSet,
)
from backend.routers.geo_promotion_support import response, user_id
from backend.routers.geo_workspace import Input
from backend.services.geo_rights import lock_org, require, rights

router = APIRouter()
authenticated = Depends(get_current_user)
session = Depends(get_db)


class Group(Input):
    projects: list[int] = Field(min_length=1, max_length=50)
    label: str = Field(max_length=40)


class Pause(Input):
    plans: list[int] = Field(min_length=1, max_length=100)


def counts(db, uid, model, *conditions):
    return dict(
        db.query(model.campaign_id, func.count(model.id))
        .filter(model.user_id == uid, *conditions)
        .group_by(model.campaign_id)
        .all()
    )


def next_step(row):
    if not row["snapshots"]:
        return "knowledge", "审核知识并创建快照"
    if not row["frozen"]:
        return "diagnosis", "建立并冻结问题集"
    if row["changes"]:
        return "generation", "处理客户修改"
    if row.get("expiring"):
        return "generation", "优先跟进即将到期的交付"
    if row["blocked"]:
        return "generation", "检查受阻计划"
    if row["pending"]:
        return "generation", "跟进客户验收"
    if not row["assets"]:
        return "generation", "生成首份草稿"
    if not row["approved"]:
        return "assets", "审核内容资产"
    if row["tasks"]:
        return "generation", "处理优化任务"
    return "monitoring", "查看复测与月报"


def production_stats(db, uid, org):
    """Bound each project independently. Only project/job keys enter the window."""
    from collections import defaultdict
    from statistics import mean

    from backend.services.geo_delivery_usage import _count

    j, batch, asset, v = (
        GEOGenerationJob,
        GEODraftBatch,
        GEOContentAsset,
        GEOAssetVersion,
    )
    ranked = (
        db.query(
            j.id.label("job"),
            func.row_number()
            .over(partition_by=j.campaign_id, order_by=j.id.desc())
            .label("position"),
        )
        .join(batch, batch.id == j.input_params["_delivery_batch"].as_integer())
        .filter(
            j.user_id == uid,
            batch.user_id == uid,
            batch.org_id == org,
            batch.campaign_id == j.campaign_id,
            j.status.in_(("failed", "succeeded")),
        )
        .subquery()
    )
    report = v.quality_report
    query = (
        db.query(
            j.campaign_id,
            j.status,
            j.quality_report["generation_metadata"]["cost_summary"].label("cost"),
            report["scores"]["overall"].as_integer().label("score"),
            report["overall_passed"].as_boolean().label("passed"),
        )
        .select_from(j)
        .join(ranked, ranked.c.job == j.id)
        .outerjoin(
            asset,
            (asset.id == j.asset_id)
            & (asset.user_id == uid)
            & (asset.campaign_id == j.campaign_id),
        )
        .outerjoin(
            v,
            (v.id == asset.current_version_id)
            & (v.user_id == uid)
            & (v.generation_job_id == j.id),
        )
        .filter(ranked.c.position <= 100)
    )
    groups = defaultdict(list)
    for row in query:
        groups[row.campaign_id].append(row)
    result = {}
    for cid, rows in groups.items():
        checked = [r for r in rows if r.status == "succeeded" and r.passed is not None]
        scores = [r.score for r in checked if r.score is not None]
        costs = [r.cost or {} for r in rows]
        result[cid] = {
            "jobs": len(rows),
            "failed": sum(r.status == "failed" for r in rows),
            "checked": len(checked),
            "passed": sum(bool(r.passed) for r in checked),
            "score": round(mean(scores), 1) if scores else None,
            "requests": sum(_count(c.get("requests")) for c in costs),
            "known_tokens": sum(
                _count(c.get("known_tokens", c.get("tokens"))) for c in costs
            ),
            "incomplete": sum(
                c.get("tokens") is None or c.get("requests") is None for c in costs
            ),
        }
    return result


@router.get("/portfolio")
def portfolio(res: Response, user=authenticated, db=session):
    uid = user_id(user)
    res.headers["Cache-Control"] = "no-store"
    pairs = (
        db.query(GEOCampaign, GEOBrandProfile.canonical_name)
        .join(GEOBrandProfile, GEOBrandProfile.id == GEOCampaign.brand_profile_id)
        .filter(GEOCampaign.user_id == uid, GEOBrandProfile.user_id == uid)
        .order_by(GEOCampaign.id.desc())
        .all()
    )
    if not pairs:
        return response(
            "品牌总览",
            {
                "items": [],
                "batch_generation": False,
                "white_label": False,
                "api_access": False,
            },
        )
    policy = rights(db, pairs[0][0])
    org_id = policy["org_id"]
    stats = {
        "snapshots": counts(db, uid, GEOKnowledgeSnapshot),
        "frozen": counts(db, uid, GEOQuestionSet, GEOQuestionSet.status == "frozen"),
        "assets": counts(db, uid, GEOContentAsset),
        "approved": counts(
            db,
            uid,
            GEOContentAsset,
            GEOContentAsset.status.in_(("approved", "published", "monitoring")),
        ),
        "reports": counts(
            db, uid, GEOMonthlyIssue, GEOMonthlyIssue.status == "delivered"
        ),
    }
    production = production_stats(db, uid, org_id) if policy["batch_generation"] else {}
    calendar = {}
    active = {}
    deadlines = {}
    if policy["batch_generation"]:
        stats["tasks"] = counts(
            db,
            uid,
            GEOImprovement,
            GEOImprovement.org_id == org_id,
            GEOImprovement.state != "reviewed",
        )
        stats["blocked"] = counts(
            db,
            uid,
            GEOProductionPlan,
            GEOProductionPlan.org_id == org_id,
            GEOProductionPlan.state == "blocked",
        )
        for pid, cid, state, due, days, remaining in (
            db.query(
                GEOProductionPlan.id,
                GEOProductionPlan.campaign_id,
                GEOProductionPlan.state,
                GEOProductionPlan.due,
                GEOProductionPlan.interval_days,
                GEOProductionPlan.remaining,
            )
            .filter_by(user_id=uid, org_id=org_id)
            .filter(GEOProductionPlan.state != "finished")
            .order_by(GEOProductionPlan.id)
        ):
            calendar.setdefault(cid, []).append(
                {
                    "id": pid,
                    "state": state,
                    "due": due,
                    "days": days,
                    "remaining": remaining,
                }
            )
            if state == "active":
                active.setdefault(cid, []).append(pid)
        tickets = (
            db.query(GEODraftBatch.campaign_id, func.count(GEOHandoff.id))
            .join(GEOHandoff, GEOHandoff.batch_id == GEODraftBatch.id)
            .filter(GEODraftBatch.user_id == uid, GEODraftBatch.org_id == org_id)
            .group_by(GEODraftBatch.campaign_id)
        )
        now = int(time.time())
        pending = tickets.filter(
            GEOHandoff.state == "pending", GEOHandoff.expires > now
        )
        stats["pending"] = dict(pending.all())
        deadlines = {
            cid: (count, earliest)
            for cid, count, earliest in pending.filter(
                GEOHandoff.expires <= now + 72 * 3600
            ).add_columns(func.min(GEOHandoff.expires))
        }
        stats["changes"] = dict(
            tickets.filter(GEOHandoff.state.in_(("changes", "revising"))).all()
        )
    rows = []
    for project, brand in pairs:
        settings = project.settings or {}
        row = {
            "id": project.id,
            "brand": brand,
            "project": project.name,
            "production": production.get(project.id),
            "status": project.status,
            "client": settings.get("client_name") or "",
            "group": settings.get("portfolio_group") or "",
            "active": active.get(project.id, []),
            "calendar": calendar.get(project.id, []),
            "blocked": 0,
            "pending": 0,
            "expiring": deadlines.get(project.id, (0, None))[0],
            "deadline": deadlines.get(project.id, (0, None))[1],
            "changes": 0,
            "tasks": 0,
        }
        row.update({key: mapping.get(project.id, 0) for key, mapping in stats.items()})
        row["tab"], row["next"] = next_step(row)
        rows.append(row)
    return response(
        "品牌总览",
        dict(
            items=rows,
            **{
                key: policy[key]
                for key in ("batch_generation", "white_label", "api_access")
            },
        ),
    )


@router.put("/portfolio/group")
def group(body: Group, user=authenticated, db=session):
    projects = (
        db.query(GEOCampaign)
        .filter(GEOCampaign.user_id == user_id(user), GEOCampaign.id.in_(body.projects))
        .order_by(GEOCampaign.id)
        .with_for_update()
        .all()
    )
    if len(projects) != len(body.projects):
        raise HTTPException(409, "项目不可用或重复，未更改分组")
    for project in projects:
        project.settings = {**(project.settings or {}), "portfolio_group": body.label}
    db.commit()
    return response("分组已更新", len(projects))


@router.post("/portfolio/pause")
def pause(body: Pause, user=authenticated, db=session):
    uid = user_id(user)
    first = db.query(GEOCampaign).filter_by(user_id=uid).first()
    if not first:
        raise HTTPException(404, "项目不存在")
    oid = require(db, first, "batch_generation")["org_id"]
    lock_org(db, oid)
    if require(db, first, "batch_generation")["org_id"] != oid:
        raise HTTPException(409, "组织已变更")
    plans = (
        db.query(GEOProductionPlan)
        .join(GEOCampaign, GEOCampaign.id == GEOProductionPlan.campaign_id)
        .filter(
            GEOProductionPlan.user_id == uid,
            GEOCampaign.user_id == uid,
            GEOProductionPlan.org_id == oid,
            GEOProductionPlan.id.in_(body.plans),
            GEOProductionPlan.state == "active",
        )
        .order_by(GEOProductionPlan.id)
        .with_for_update()
        .all()
    )
    if len(plans) != len(body.plans):
        raise HTTPException(409, "计划列表已变更，请刷新；本次未暂停任何计划")
    for plan in plans:
        plan.state = "paused"
    db.commit()
    return response("已暂停后续生产", len(plans))


class PlanPin(Input):
    id: int = Field(gt=0)
    due: int = Field(gt=0)


class Dispatch(Input):
    items: list[PlanPin] = Field(min_length=1, max_length=20)
    confirm: bool = False


@router.post("/portfolio/dispatch")
def dispatch(body: Dispatch, user=authenticated, db=session):
    from backend.services import geo_batches, geo_studio

    uid = user_id(user)
    first = db.query(GEOCampaign).filter_by(user_id=uid).first()
    if not first:
        raise HTTPException(404, "无可用项目")
    org = geo_batches.batch_policy(db, first)["org_id"]
    due = {p.id: p.due for p in body.items}
    pairs = (
        db.query(GEOProductionPlan, GEOCampaign)
        .join(GEOCampaign, GEOCampaign.id == GEOProductionPlan.campaign_id)
        .filter(
            GEOProductionPlan.user_id == uid,
            GEOProductionPlan.org_id == org,
            GEOCampaign.user_id == uid,
            GEOProductionPlan.id.in_(due),
            GEOProductionPlan.state == "active",
            GEOProductionPlan.remaining > 0,
            GEOCampaign.status.in_(["active", "draft"]),
        )
        .order_by(GEOProductionPlan.id)
        .populate_existing()
        .with_for_update()
        .all()
    )
    if len(pairs) != len(body.items) or any(p.due != due[p.id] for p, _ in pairs):
        raise HTTPException(409, "计划重复、已执行或状态变更，请刷新总览")
    prepared = []
    for p, c in pairs:
        if require(db, c, "batch_generation")["org_id"] != org:
            raise HTTPException(409, "项目组织已变化")
        recipe = geo_batches.BatchInput(
            **p.recipe, request_id=f"schedule-{p.id}-{p.due}"
        )
        geo_studio.validate_recipe(db, c, recipe, org)
        prepared.append((p, c, recipe))
    total = sum(len(r.types) * len(r.question_ids) for _, _, r in prepared)
    ids = []
    if body.confirm:
        now = int(time.time())
        try:
            for p, c, r in prepared:
                b = geo_batches.create(db, c, r, commit=False)
                p.last_batch = b.id
                ids.append(b.id)
                p.remaining -= 1
                p.attempts += 1
                p.error = None
                period = p.interval_days * 86400
                p.due += max(1, (now - p.due) // period + 1) * period
                if not p.remaining:
                    p.state = "finished"
            db.commit()
        except Exception:
            db.rollback()
            raise
    return response(
        "计划已执行" if body.confirm else "仅预览",
        {
            "jobs": total,
            "batches": ids,
            "projects": len({c.id for _, c, _ in prepared}),
        },
    )
