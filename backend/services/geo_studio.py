"""Campaign operations: bounded planning and evidence-based improvement reviews."""
import time
from datetime import timezone

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm.exc import NoResultFound
from pydantic import ValidationError

from backend.models.db_models import User
from backend.models.geo_trusted_models import (
    GEOCampaign, GEOMonthlyIssue, GEOProductionPlan, GEOQuestion, GEOQuestionSet,
    GEOReportJob, GEOSamplingRun,
)
from backend.services import geo_batches
from backend.services.geo_metrics_service import GEOMetricsService, GEOComparisonIncompatible
from backend.services.geo_monthly import validate_scope
from backend.services.geo_rights import lock_org, require

METRICS = {
    "mention_rate": ("品牌提及", "补齐品牌名称、别名和适用场景，再用原题复测"),
    "citation_rate": ("来源引用", "为关键结论补充可核实的一手来源，并检查链接可访问性"),
    "fact_accuracy": ("事实准确", "核对单位、适用范围和有效日期，修订冲突原文"),
}


def scope(campaign, org_id):
    return dict(user_id=campaign.user_id, campaign_id=campaign.id, org_id=org_id)


def observations(db, campaign):
    """Only comparable, delivered monthly pairs. Never use clicks or billing as a proxy."""
    owner = dict(user_id=campaign.user_id, campaign_id=campaign.id)
    issues = db.query(GEOMonthlyIssue).filter_by(**owner, status="delivered").order_by(
        GEOMonthlyIssue.id.desc()).limit(12)
    result = []
    for issue in issues:
        report = db.query(GEOReportJob).filter_by(**owner, id=issue.report_id).first()
        run = db.query(GEOSamplingRun).filter_by(**owner, id=issue.run_id, status="succeeded").first()
        if not report or report.status not in ("succeeded", "expired") or not run:
            continue
        config = run.config_snapshot or {}
        locked = config.get("monthly")
        if not locked or not locked.get("baseline_run_id"):
            continue
        try:
            validate_scope(db, run)
            metrics = GEOMetricsService(db).calculate_metrics(campaign.user_id, locked["baseline_run_id"], run.id)
        except (ValueError, GEOComparisonIncompatible, KeyError):
            continue
        at = run.created_at
        if not at.tzinfo:
            at = at.replace(tzinfo=timezone.utc)
        for key, (name, suggestion) in METRICS.items():
            metric = metrics.metrics[key]
            delta = (metrics.delta or {}).get(key)
            if not metric.measured or metric.value is None or delta is None:
                continue
            result.append(dict(issue=issue.id, period=issue.period, sampled=int(at.timestamp()),
                               baseline=locked["baseline_run_id"], metric=key, name=name,
                               value=round(metric.value*100, 2), change=round(delta*100, 2),
                               count=metric.denominator, suggestion=suggestion if metric.value < 1 else
                               "当前有效样本均命中；保留证据，扩充长尾问题并定期复测"))
    return result


def action_view(task):
    return dict(id=task.id, state=task.state, context=task.baseline, note=task.note,
                completed=task.completed, review=task.review)


def update_task(db, campaign, task, command):
    if command.action == "execute" and task.state == "open":
        if not command.note:
            raise HTTPException(422, "请填写实际执行记录")
        task.note, task.state, task.completed = command.note, "executed", int(time.time())
    elif command.action == "review" and task.state == "executed":
        latest = next((m for m in observations(db, campaign) if m["metric"] == task.metric
                       and m["baseline"] == task.baseline["baseline"]
                       and m["sampled"] > task.completed and m["issue"] != task.issue_id), None)
        if not latest:
            raise HTTPException(409, "暂无执行后同基线的可比复测，不能以原样本复盘")
        difference = round(latest["value"] - task.baseline["value"], 2)
        task.review = dict(**latest, improvement=difference,
                           next_step="继续观察并扩大样本" if difference > 0 else METRICS[task.metric][1])
        task.state = "reviewed"
    else:
        raise HTTPException(409, "任务状态已变化，请刷新")
    db.commit()
    return action_view(task)


def validate_recipe(db, campaign, body, org_id):
    geo_batches.publication_rules(campaign, org_id, body.knowledge_snapshot_id)
    geo_batches.validate_material(db, campaign, body)
    if (len(body.types)*len(body.question_ids) > geo_batches.MAX_ITEMS
            or len(set(body.types)) != len(body.types) or len(set(body.question_ids)) != len(body.question_ids)
            or body.industry and "article" not in body.types):
        raise HTTPException(422, "计划每轮最多 20 项，问题与类型不可重复，行业模板仅供文章")
    rows = db.query(GEOQuestion.question_set_id).join(GEOQuestionSet, GEOQuestionSet.id == GEOQuestion.question_set_id
        ).filter(GEOQuestion.id.in_(body.question_ids), GEOQuestion.user_id == campaign.user_id,
                 GEOQuestion.is_active.is_(True), GEOQuestionSet.status == "frozen",
                 GEOQuestionSet.user_id == campaign.user_id, GEOQuestionSet.campaign_id == campaign.id).all()
    if len(rows) != len(body.question_ids) or len({r[0] for r in rows}) != 1:
        raise HTTPException(422, "请选择本项目同一冻结题集中的有效问题")


def plan_view(plan):
    return dict(id=plan.id, due=plan.due, state=plan.state, days=plan.interval_days, remaining=plan.remaining,
                batch=plan.last_batch, error=plan.error, attempts=plan.attempts, recipe=plan.recipe)


def tick_one(db, plan_id, now):
    record = db.get(GEOProductionPlan, plan_id)
    if not record:
        return "skipped"
    lock_org(db, record.org_id)
    plan = db.query(GEOProductionPlan).filter_by(id=plan_id, state="active").filter(
        GEOProductionPlan.due <= now).populate_existing().with_for_update().first()
    if not plan:
        db.rollback()
        return "skipped"
    try:
        with db.begin_nested():
            campaign = db.query(GEOCampaign).filter_by(id=plan.campaign_id, user_id=plan.user_id).first()
            owner = db.get(User, plan.user_id)
            if not campaign or not owner or str(owner.is_active).lower() not in ("true", "1"):
                raise HTTPException(403, "项目或账户不可用")
            if campaign.status not in ("draft", "active") or require(db, campaign, "batch_generation")["org_id"] != plan.org_id:
                raise HTTPException(403, "项目暂停或组织发生变化")
            body = geo_batches.BatchInput(**plan.recipe, request_id=f"schedule-{plan.id}-{plan.due}")
            batch = geo_batches.create(db, campaign, body, commit=False)
            plan.last_batch = batch.id
            plan.remaining -= 1
            period = plan.interval_days * 86400
            # Skip missed slots; never replay days of work after downtime.
            plan.due += ((now-plan.due)//period+1)*period
            plan.state = "active" if plan.remaining else "finished"
            plan.error = None
    except ValidationError:
        plan.state, plan.error = "blocked", "计划配置无效，请重新创建"
    except HTTPException as exc:
        plan.state, plan.error = "blocked", str(exc.detail)[:200]
    plan.attempts += 1
    db.commit()
    return "blocked" if plan.state == "blocked" else "queued"


def tick(db, now=None):
    now = int(time.time()) if now is None else now
    ids = [row.id for row in db.query(GEOProductionPlan.id).filter(
        GEOProductionPlan.state == "active", GEOProductionPlan.due <= now
    ).order_by(GEOProductionPlan.due, GEOProductionPlan.id).limit(100)]
    db.rollback()
    stats = dict(queued=0, blocked=0, skipped=0, transient=0)
    for plan_id in ids:
        try:
            stats[tick_one(db, plan_id, now)] += 1
        except NoResultFound:
            db.rollback()
            row = db.query(GEOProductionPlan).filter_by(id=plan_id, state="active").with_for_update().first()
            if row:
                row.state, row.error = "blocked", "组织不可用"
                stats["blocked"] += 1
            db.commit()
        except OperationalError:
            db.rollback()
            stats["transient"] += 1
    return stats
