"""Atomic GEO batch admission, shared by interactive users and project clients."""
import hashlib
import os
import time
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from backend.core.month_window import utc_month_key
from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOContentAsset,
    GEODraftBatch,
    GEOGenerationJob,
    GEOQuestion,
    GEOQuestionSet,
    GEOReviewTask,
)
from backend.schemas.geo_trusted import GenerationJobCreate
from backend.services.billing.pricing_service import get_pricing_service
from backend.services.geo_features import Industry
from backend.services.geo_generation_job_service import (
    GenerationJobValidationError,
    GEOGenerationJobService,
)
from backend.services.geo_generation_snapshot import (
    UnavailableFacts,
    generation_snapshot,
)
from backend.services.geo_rights import lock_org, require

EDITABLE_FIELDS = ("entities", "faq", "comparison_dimensions", "script", "storyboard", "material_suggestions")
MAX_ITEMS = 20
MAX_ATTEMPTS = 3
NEW_INPUT_REQUIRED = {"LOCAL_INPUT_TOO_LARGE", "SNAPSHOT_NOT_FOUND", "QUESTION_NOT_FOUND"}
QUALITY_CHECKS = {
    "fact_consistency": "请核对正文是否逐字引用已审核事实",
    "source_coverage": "请给引用的事实补充来源",
    "prohibited_claim": "请移除禁用表述",
    "geo_structure": "请补齐该内容类型的必填结构",
}


class BatchInput(BaseModel):
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")
    knowledge_snapshot_id: int = Field(gt=0)
    question_ids: list[int] = Field(min_length=1, max_length=MAX_ITEMS)
    types: list[Literal["article", "faq", "product_comparison", "video_script"]] = Field(min_length=1, max_length=4)
    style: str = Field(default="", max_length=500)
    industry: Industry | None = None
    longform: bool | None = None
    depth: Literal[2000,3500,5000] | None = None
    strict: bool | None = None
    compare: bool | None = None
    routing: Literal["auto","fixed"] | None = None
    priority: Literal["high", "low"] | None = None
    delay_minutes: int | None = Field(None, ge=1, le=1440)
    auto_retry: bool | None = None


def _charge(db, policy, count):
    limit = get_pricing_service().get_plan_limits(policy["plan"])["max_ai_generation_per_month"]
    if limit != -1 and count > limit:
        raise HTTPException(429, "本月组织生成额度不足")
    # Same authoritative counter as QuotaEngine, inside the manifest transaction.
    updated = db.execute(text("""
        INSERT INTO quota_usage (subject_type, subject_id, feature, month, usage_count)
        VALUES ('org', :org, 'ai_generation', :month, :count)
        ON CONFLICT(subject_type, subject_id, feature, month)
        DO UPDATE SET usage_count = quota_usage.usage_count + excluded.usage_count
        WHERE :cap = -1 OR quota_usage.usage_count + excluded.usage_count <= :cap
    """), {"org": policy["org_id"], "month": utc_month_key(), "count": count, "cap": limit})
    if updated.rowcount != 1:
        raise HTTPException(429, "本月组织生成额度不足")


def batch_policy(db, campaign):
    policy = require(db, campaign, "batch_generation")
    lock_org(db, policy["org_id"])
    return require(db, campaign, "batch_generation")


def batches(db, campaign, org_id):
    return db.query(GEODraftBatch).filter_by(campaign_id=campaign.id, user_id=campaign.user_id, org_id=org_id)


def _check_snapshot(db, campaign, snapshot_id):
    try:
        return generation_snapshot(db, campaign.user_id, campaign.id, snapshot_id)
    except UnavailableFacts as exc:
        raise HTTPException(422, str(exc)) from exc


def validate_material(db, campaign, body):
    snap = _check_snapshot(db, campaign, body.knowledge_snapshot_id)
    if body.compare and (not body.depth or body.routing!="auto"):
        raise HTTPException(422,"双稿择优需开启深度文章和智能选模")
    if not body.depth and (body.strict or body.routing):
        raise HTTPException(422,"字数和模型策略仅适用于深度文章")
    if body.depth:
        if body.longform or "article" not in body.types or os.getenv("GEO_GENERATION_MODE")!="ollama":
            raise HTTPException(422, "深度写作需要离线模式及文章类型，不可同时选择固定五章")
        quotes={m["content"] for m in snap.member_manifest["members"]
                if m["entry_type"]!="prohibited_claim" and m["content"].strip() and m.get("source_ids")}
        if not 2<=len(quotes)<=12 or sum(map(len,quotes))>1600:
            raise HTTPException(422,"深度写作需 2–12 条有来源事实，总长不超过 1600 字")
    if body.longform and (not body.industry or "article" not in body.types or
            len({m["content"].strip() for m in snap.member_manifest["members"]
                 if m["entry_type"] != "prohibited_claim" and m["content"].strip() and m.get("source_ids")}) < 2):
        raise HTTPException(422, "多章节文章需指定行业且至少有两条不同的有来源事实")

    return len(quotes) if body.depth else 0


def rhythm_for(campaign, org_id):
    sample = (campaign.settings or {}).get("rhythm")
    if (isinstance(sample, dict) and sample.get("org_id") == org_id
            and type(sample.get("sentence_chars")) is int and type(sample.get("compact")) is bool
            and type(sample.get("questions")) is bool):
        return {k: sample[k] for k in ("compact", "questions", "sentence_chars")}


def preferences(campaign,org):
    saved=(campaign.settings or {}).get("publication") or {}
    return saved if saved.get("org")==org else {}


def publication_rules(campaign, org_id, snapshot_id):
    rules = preferences(campaign, org_id).get("rules", {})
    if rules.get("snapshot") and rules["snapshot"] != snapshot_id:
        raise HTTPException(422, "请选择品牌规范指定的知识快照")
    return rules


def create(db, campaign, body, *, commit=True):
    if commit and body.request_id.startswith("schedule-"):
        raise HTTPException(422, "计划编号不可用于手动批次")
    count = len(body.question_ids) * len(body.types)
    if (count > MAX_ITEMS or len(set(body.question_ids)) != len(body.question_ids)
            or len(set(body.types)) != len(body.types)):
        raise HTTPException(422, "问题和类型不可重复，每批最多 20 项")
    policy = batch_policy(db, campaign)
    if body.industry and "article" not in body.types:
        raise HTTPException(422, "行业导读仅适用于文章")
    fingerprint = hashlib.sha256(body.model_dump_json(exclude_none=True).encode()).hexdigest()
    existing = db.query(GEODraftBatch).filter_by(campaign_id=campaign.id, request_id=body.request_id).first()
    if existing:
        if existing.org_id != policy["org_id"] or existing.fingerprint != fingerprint:
            raise HTTPException(409, "该请求编号已用于其他批次内容")
        return existing
    ids = db.query(GEOQuestion.question_set_id).join(
        GEOQuestionSet, GEOQuestionSet.id == GEOQuestion.question_set_id,
    ).filter(
        GEOQuestion.id.in_(body.question_ids), GEOQuestion.user_id == campaign.user_id,
        GEOQuestion.is_active.is_(True), GEOQuestionSet.user_id == campaign.user_id,
        GEOQuestionSet.campaign_id == campaign.id, GEOQuestionSet.status == "frozen",
    ).all()
    if len(ids) != len(body.question_ids) or len(set(ids)) != 1:
        raise HTTPException(422, "请选择本项目同一冻结题集中的有效问题")
    evidence_count = validate_material(db, campaign, body)
    rhythm = rhythm_for(campaign, policy['org_id'])
    rules=publication_rules(campaign,policy["org_id"],body.knowledge_snapshot_id)
    if body.strict:
        rules={**rules,"strict":True}
    if body.routing=="auto":
        rules={**rules,"auto_route":True,**({"compare":True} if body.compare else {})}
    _charge(db, policy, count)
    batch = GEODraftBatch(
        campaign_id=campaign.id, org_id=policy["org_id"], user_id=campaign.user_id,
        request_id=body.request_id, fingerprint=fingerprint, job_ids=[], created=int(time.time()),
    )
    db.add(batch)
    db.flush()
    from backend.models.geo_trusted_models import GEOStudioProfile
    profile = db.query(GEOStudioProfile).filter_by(user_id=campaign.user_id, campaign_id=campaign.id,
                                                  org_id=policy["org_id"]).first()
    voice = profile.voice if profile else {}
    industry = body.industry or voice.get("industry")
    service = GEOGenerationJobService(db)
    start = int(time.time()) + 60 * (body.delay_minutes or 0)
    try:
        batch.job_ids = [
            service.create_job(campaign.user_id, GenerationJobCreate(
                campaign_id=campaign.id, knowledge_snapshot_id=body.knowledge_snapshot_id,
                question_ids=[question], generation_type=kind,
                input_params={"style": body.style.strip(), "_delivery_batch": batch.id,
                              **({"_auto_retry": True} if body.auto_retry else {}),
                              **({"_not_before": start} if body.delay_minutes else {}),
                              **({"_priority": 1 if body.priority == "high" else -1} if body.priority else {}),
                              **({"_voice": voice} if voice else {}),
                              **({"depth":body.depth, "_evidence_count":evidence_count} if body.depth and kind=="article" else {}),
                              **({"_rules":rules} if rules and kind=="article" else {}),
                              **({"longform": True} if body.longform and kind == "article" else {}),
                              **({"_rhythm": rhythm} if rhythm and kind == "article" else {}),
                              **({"industry": industry} if industry and kind == "article" else {})},
            ), commit=False).id for question in body.question_ids for kind in body.types
        ]
    except GenerationJobValidationError as exc:
        if commit:
            db.rollback()
        raise HTTPException(422, str(exc)) from exc
    if commit:
        db.commit()
    else:
        db.flush()
    return batch


def retry(db, campaign, batch_id, job_id, attempt):
    return recover(db, campaign, batch_id, {job_id: attempt})


def recover(db, campaign, batch_id, attempts):
    return recover_groups(db,campaign,{batch_id:attempts})[batch_id]


def recover_groups(db,campaign,groups, *, keep_chapters=None):
    """Pin every batch and attempt before charging once. Do not commit per group."""
    policy=batch_policy(db,campaign)
    selected={b.id:b for b in batches(db,campaign,policy["org_id"]).filter(GEODraftBatch.id.in_(list(groups))).all()}
    attempts={}
    for batch_id,group in groups.items():
        batch=selected.get(batch_id)
        if not batch or not group or not set(group).issubset(batch.job_ids):
            raise HTTPException(404, "批次任务不存在")
        if attempts.keys() & group.keys():
            raise HTTPException(422,"任务重复")
        attempts.update(group)
    if not 1<=len(attempts)<=MAX_ITEMS:
        raise HTTPException(422,"请一次选择 1–20 项")
    jobs = db.query(GEOGenerationJob).filter(
        GEOGenerationJob.id.in_(list(attempts)), GEOGenerationJob.user_id == campaign.user_id,
        GEOGenerationJob.campaign_id == campaign.id,
    ).order_by(GEOGenerationJob.id).populate_existing().with_for_update().all()
    if len(jobs) != len(attempts) or any(job.status != "failed" or job.attempt_count != attempts[job.id]
            or job.attempt_count >= MAX_ATTEMPTS for job in jobs):
        raise HTTPException(409, "仅可重试当前失败项，每项最多执行 3 次")
    if any(job.error_code in NEW_INPUT_REQUIRED for job in jobs):
        raise HTTPException(422, "请更换输入后新建批次")
    for snapshot_id in {job.knowledge_snapshot_id for job in jobs}:
        _check_snapshot(db, campaign, snapshot_id)
    # Validate the whole selection under the same row locks as quota/retry.
    if keep_chapters is not None:
        if set(keep_chapters)!=set(attempts):
            raise HTTPException(422,"请逐项确认保留范围")
        for job in jobs:
            keep=keep_chapters[job.id]
            state=(job.quality_report or {}).get("_resume") or {}
            chapters=state.get("chapters") or []
            if not 0<=keep<=len(chapters):
                raise HTTPException(409,"保存进度已变化，请刷新")
    _charge(db, policy, len(jobs))
    for job in jobs:
        if keep_chapters is not None and (job.quality_report or {}).get("_resume"):
            meta=dict(job.quality_report)
            state=meta.pop("_resume")
            keep=keep_chapters[job.id]
            if keep:
                meta["_resume"]={**state,"chapters":state["chapters"][:keep]}
            job.quality_report=meta
        job.status = "queued"
        job.error_code = job.error_summary = job.completed_at = None
    db.commit()
    return selected


def diagnose_failure(code, retryable, completed):
    if code in NEW_INPUT_REQUIRED:
        return {"kind":"输入","action":"核对题目、快照与材料长度后新建批次"}
    if not retryable:
        return {"kind":"次数耗尽","action":"已达到尝试上限，请排查原因后新建批次"}
    if code=="LEASE_EXPIRED":
        return {"kind":"执行超时","action":"核对后台任务和计量，确认没有仍在执行的工作"}
    if code=="ASSET_CREATION_FAILED":
        return {"kind":"保存失败","action":"先确认没有重复资产，并检查存储状态"}
    return {"kind":"生成中断" if completed else "生成失败",
            "action":"可保留已核实章节，从指定位置重新生成后文" if completed else "检查模型连接、输出质量和素材范围后再试"}


def manifest(db, batch, include_content=False, *, editorial=False):
    # Project API clients see the original model response, not internal work in progress.
    target = GEOContentAsset.current_version_id if editorial else GEOGenerationJob.asset_version_id
    query = db.query(GEOGenerationJob, GEOAssetVersion).outerjoin(
        GEOContentAsset, (GEOContentAsset.id == GEOGenerationJob.asset_id)
        & (GEOContentAsset.user_id == batch.user_id) & (GEOContentAsset.campaign_id == batch.campaign_id)
    ).outerjoin(
        GEOAssetVersion, (GEOAssetVersion.id == target)
        & (GEOAssetVersion.generation_job_id == GEOGenerationJob.id)
        & (GEOAssetVersion.user_id == batch.user_id),
    ).filter(GEOGenerationJob.id.in_(batch.job_ids), GEOGenerationJob.user_id == batch.user_id,
             GEOGenerationJob.campaign_id == batch.campaign_id).order_by(GEOGenerationJob.id)
    items = []
    timing=[]
    for job, version in query:
        if editorial:
            timing.append(job)
        report = (version.quality_report or {}) if version else {}
        cost = report.get("generation_metadata", {}).get("cost_summary", {})
        item = {"id": job.id, "question_id": job.question_ids[0], "type": job.generation_type,
                    "attempts": job.attempt_count, "status": job.status, "error": job.error_code,
                    "version_id": job.asset_version_id, "cost_usd": cost.get("amount"),
                    "quality_passed": report.get("overall_passed"),
                    "retryable": job.status == "failed" and job.attempt_count < MAX_ATTEMPTS
                    and job.error_code not in NEW_INPUT_REQUIRED}
        if editorial:
            if job.status=="queued" and (job.input_params or {}).get("_not_before",0)>time.time():
                item["not_before"]=job.input_params["_not_before"]
            item["priority"] = (job.input_params or {}).get("_priority", 0)
            saved = (job.quality_report or {}).get("_resume", {})
            if job.status=="needs_user_action" and job.error_code=="USER_PAUSED":
                item["status"]="paused"
            if saved and item["status"] in ("running", "failed", "queued", "paused"):
                item["completed_chapters"] = len(saved["chapters"])
            if job.status=="failed":
                item["diagnosis"]=diagnose_failure(job.error_code,item["retryable"],item.get("completed_chapters",0))
        if include_content and version:
            from backend.services.sampling.adapters.local_draft import MODELS
            fields = report.get("structured_fields", {})
            if editorial:
                from backend.services.geo_argument import actions
                item.update(remedies=actions(report),version_id=version.id, approval=version.approval_status,
                            reason=version.review_reason, revision=version.version,
                            industry=fields.get("industry"), _semantic=report.get("semantic_review"),
                            route=report.get("generation_metadata", {}).get("route"),
                            edits=report.get("generation_metadata", {}).get("edits"),
                            scores=report.get("scores"), writing=report.get("generation_metadata", {}).get("writing"),
                            overlap=fields.get("previous_overlap"), depth=fields.get("depth"),
                            edition=fields.get("edition"),
                            sources=fields.get("facts", []),
                            structure={k: fields[k] for k in EDITABLE_FIELDS if k in fields})
            item.update(
                title=version.title, draft=version.content,
                extractive=report.get("generation_metadata", {}).get("model_version") in MODELS
                and not report.get("generation_metadata", {}).get("writing")
                and not report.get("generation_metadata", {}).get("edits"),
                source_count=len({sid for fact in fields.get("facts", []) for sid in fact.get("source_ids", [])}),
                review_notes=[note for key, note in QUALITY_CHECKS.items()
                              if report.get("gates", {}).get(key, {}).get("passed") is False],
            )
        items.append(item)
    if editorial and items:
        questions = dict(db.query(GEOQuestion.id, GEOQuestion.question_text).join(
            GEOQuestionSet, GEOQuestionSet.id == GEOQuestion.question_set_id,
        ).filter(GEOQuestion.id.in_([row["question_id"] for row in items]),
                 GEOQuestion.user_id == batch.user_id, GEOQuestionSet.campaign_id == batch.campaign_id).all())
        assigned = dict(db.query(GEOReviewTask.version_id, GEOReviewTask.reviewer_id)
                        .filter_by(batch_id=batch.id).all())
        seen = {}
        for row in items:
            row["reviewer_id"] = assigned.get(row.get("version_id"))
            row["question"] = questions.get(row["question_id"])
            if not row.get("draft"):
                continue
            check = row.pop("_semantic", {}) or {}
            row["review_notes"].extend("事实冲突：" + line for line in check.get("conflicts", []))
            row["review_notes"].extend("请查证：" + line for line in check.get("uncertain", []))
            lines = [line.strip() for line in row["draft"].splitlines() if line.strip()]
            if len(lines) != len(set(lines)):
                row["review_notes"].append("出现重复段落，请检查正文")
            identity = (row["type"], "".join(row["draft"].split()))
            if identity in seen:
                row["review_notes"].append(f"与任务 #{seen[identity]} 正文相同，请复核问题相关性")
            else:
                seen[identity] = row["id"]
    result={"id": batch.id, "request_id": batch.request_id, "created": batch.created, "items": items}
    if editorial:
        from backend.services.geo_inspection import eta, progress
        estimate=eta(timing)
        result["progress"]=progress(timing,estimate)
        if estimate:
            result["estimate"]=estimate
    return result
