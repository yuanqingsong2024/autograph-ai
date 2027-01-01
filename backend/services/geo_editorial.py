"""Batch editing reuses the version store and the same approval gate as the asset workspace."""
import json
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError

from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset, GEOGenerationJob
from backend.repositories.geo_generation_repository import calculate_content_hash
from backend.services.geo_asset_review_service import GEOAssetReviewService, AssetReviewError
from backend.services.geo_batches import EDITABLE_FIELDS
from backend.services.geo_edition import Edition, freeze
from backend.services.geo_generation_snapshot import generation_snapshot, UnavailableFacts
from backend.services.geo_quality_gate_service import GEOQualityGateService
from backend.services.sampling.adapters.generation import _draft


class ReviewAction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    version_id: int = Field(gt=0)
    action: Literal["save", "submit", "approve", "reject"]
    title: str = Field(default="", max_length=500)
    content: str = Field(default="", max_length=30000)
    structure: dict | None = None
    edition: Edition | None = None
    reason: str = Field(default="", max_length=500)


def latest(db, batch, job_id):
    if job_id not in batch.job_ids:
        raise HTTPException(404, "任务不在该批次")
    pair = db.query(GEOContentAsset, GEOGenerationJob).join(
        GEOGenerationJob, GEOGenerationJob.asset_id == GEOContentAsset.id,
    ).filter(
        GEOGenerationJob.id == job_id, GEOGenerationJob.status == "succeeded",
        GEOGenerationJob.user_id == batch.user_id, GEOGenerationJob.campaign_id == batch.campaign_id,
        GEOContentAsset.user_id == batch.user_id, GEOContentAsset.campaign_id == batch.campaign_id,
    ).populate_existing().with_for_update().first()
    if not pair:
        raise HTTPException(409, "批次尚有未完成项或资产不可用")
    asset, job = pair
    version = db.query(GEOAssetVersion).filter_by(
        id=asset.current_version_id, asset_id=asset.id, generation_job_id=job_id,
        user_id=batch.user_id, knowledge_snapshot_id=job.knowledge_snapshot_id,
    ).populate_existing().with_for_update().first()
    if not version:
        raise HTTPException(409, "当前版本不属于该任务")
    return asset, job, version


def live_snapshot(db, batch, version):
    try:
        snap = generation_snapshot(db, batch.user_id, batch.campaign_id, version.knowledge_snapshot_id)
    except UnavailableFacts as exc:
        raise HTTPException(409, str(exc)) from exc
    if snap.snapshot_hash != version.knowledge_snapshot_hash:
        raise HTTPException(409, "版本依据已变更，请重新生成")
    return snap


def revise(service, job, version, body, snapshot, *, preview=False, require_pass=False):
    if version.approval_status != "draft" or not body.title or not body.content:
        raise HTTPException(409, "仅可修改草稿，标题和正文不能为空")
    old = version.quality_report or {}
    structure = body.structure
    if structure is None:
        structure = {k: v for k, v in old.get("structured_fields", {}).items() if k in EDITABLE_FIELDS}
    if set(structure) - set(EDITABLE_FIELDS) or len(json.dumps(structure, ensure_ascii=False)) > 30000:
        raise HTTPException(422, "只可编辑规定的结构字段，最多 30000 字符")
    members = [f for f in snapshot.member_manifest["members"] if f["entry_type"] != "prohibited_claim"]
    title, content, fields = _draft(job.generation_type, json.dumps({
        **structure, "title": body.title, "content": body.content,
    }), members, body.title)
    if any(fields.get(k) != v for k, v in structure.items()):
        raise HTTPException(422, "结构字段格式不正确，请核对格式和空白字符")
    if industry := (old.get("structured_fields") or {}).get("industry"):
        fields["industry"] = industry
    customer_base = old.get("structured_fields", {}).get("customer_base")
    if customer_base:
        fields["customer_base"] = customer_base
    for key in ("depth","editorial_rules"):
        if key in old.get("structured_fields",{}):
            fields[key]=old["structured_fields"][key]
    if job.generation_type=="article" and (job.input_params or {}).get("_delivery_batch"):
        from backend.services.geo_depth import corpus, similarity
        history=corpus(service.db,job)
        if history:
            fields["previous_overlap"]=similarity(content,history,[f["text"] for f in fields["facts"]])
    if body.edition is not None:
        if job.generation_type != "article":
            raise HTTPException(422,"配套文案仅可用于文章")
        freeze(service.db,job,version,body.edition,fields)
    elif "edition" in old.get("structured_fields",{}):
        fields["edition"] = old["structured_fields"]["edition"]
    fields["revision_of"] = version.id
    report = GEOQualityGateService().evaluate(
        snapshot, dict(title=title, content=content, structured_fields=fields), job.generation_type)
    if customer_base:
        original = service.repository.get_version(job.user_id, customer_base)
        if not original or original.asset_id != version.asset_id:
            raise HTTPException(409, "原批准稿不可用")
        previous = original.quality_report["structured_fields"]
        if (title == original.title and content == original.content
                and fields.get("edition") == previous.get("edition")
                and all(fields.get(k) == previous.get(k) for k in EDITABLE_FIELDS)):
            raise HTTPException(409, "请根据客户意见修改标题、正文或结构后再保存")
    report["structured_fields"] = fields
    for key in ("core_eeat", "generation_metadata"):
        if key in old:
            report[key] = old[key]
    meta = report.get("generation_metadata") or {}
    if meta.get("writing"):
        from backend.services.geo_features import diagnostics
        writing = dict(meta["writing"], diagnostics=diagnostics(content, [q["text"] for q in fields.get("facts", [])]))
        if fields.get("depth"):
            from backend.services.geo_chapters import split
            try:
                original, _, _ = split(version.content, fields["depth"])
                prefix, headings, _ = split(content, fields["depth"])
                from backend.services.geo_copydesk import inspect_copy
                from backend.services.geo_inspection import analyse, coverage
                writing["coverage"]=coverage(content,[q["text"] for q in fields.get("facts",[])])
                writing["inspection"]=analyse(content,[q["text"] for q in fields.get("facts",[])],fields.get("previous_overlap") or 0)
                writing["copy_review"] = inspect_copy(title,content,fields["depth"],semantic=True)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            if original != prefix:
                raise HTTPException(422, "请保留原文依据和阅读说明")
            writing.update(outline=headings, sections=len(headings))
            if (fields.get("editorial_rules") or {}).get("strict"):
                from backend.services.geo_depth import count_prose
                writing.update(strict=True,prose_units=count_prose(content,fields["depth"],[f["text"] for f in fields.get("facts",[])]))
        report["generation_metadata"] = dict(meta, writing=writing)
    if preview:
        return report
    if require_pass and (not report["overall_passed"] or (report.get("core_eeat") or {}).get("verdict") == "BLOCK"):
        raise HTTPException(422, "组合稿未通过质检，请调整章节")
    draft = service.repository.create_version(
        job.user_id, version.asset_id, commit=False, title=title, content=content,
        knowledge_snapshot_id=snapshot.id, knowledge_snapshot_hash=snapshot.snapshot_hash,
        generation_job_id=job.id, question_ids=job.question_ids, quality_report=report,
        content_hash=calculate_content_hash(content, title, fields), approval_status="draft",
    )
    return draft


def change(db, batch, job_id, body, *, reviewer_id=None, commit=True, require_pass=False):
    asset, job, version = latest(db, batch, job_id)
    if body.version_id != version.id:
        raise HTTPException(409, "草稿已更新，请刷新后重新核对")
    service = GEOAssetReviewService(db)
    if body.action != "save" and (body.title or body.content or body.structure is not None or body.edition is not None):
        raise HTTPException(422, "请先保存再审核")
    if body.action in ("approve", "reject") and not body.reason:
        raise HTTPException(422, "请填写审核意见")
    try:
        if body.action != "reject":
            snap = live_snapshot(db, batch, version)
        if body.action == "save":
            if asset.status != "draft":
                raise HTTPException(409, "资产不在草稿状态")
            asset.current_version_id = revise(service, job, version, body, snap, require_pass=require_pass).id
            if job.generation_type == "article":
                from backend.models.geo_trusted_models import GEOEditorBuffer
                db.query(GEOEditorBuffer).filter_by(version_id=version.id).delete(synchronize_session=False)
            db.commit() if commit else db.flush()
        elif body.action == "submit":
            service.submit_for_review(asset.id, version.id, batch.user_id, commit=commit)
        else:
            service.review_version(version.id, batch.user_id, body.action, body.reason, reviewer_id=reviewer_id, commit=commit)
    except (AssetReviewError, IntegrityError) as exc:
        db.rollback()
        raise HTTPException(409, exc.message if isinstance(exc, AssetReviewError) else "版本冲突，请刷新") from exc


def export_approved(db, batch, versions):
    if not batch.job_ids or len(versions) != len(batch.job_ids):
        raise HTTPException(409, "请先逐项审核整个批次")
    items = []
    for job_id, expected in zip(batch.job_ids, versions):
        job, v, fields = approved(db, batch, job_id, expected)
        items.append(dict(job_id=job.id, type=job.generation_type, version_id=v.id, title=v.title,
                          content=v.content, approved_at=v.approved_at, sources=fields.get("facts", []),
                          **({"edition":fields["edition"]} if fields.get("edition") else {}),
                          structure={k: fields[k] for k in EDITABLE_FIELDS if k in fields}))
    return dict(batch_id=batch.id, campaign_id=batch.campaign_id, items=items)


def approved(db, batch, job_id, expected):
    asset, job, v = latest(db, batch, job_id)
    report = v.quality_report or {}
    if (v.id != expected or v.approval_status != "approved" or not v.approved_at
            or asset.status not in ("approved", "published", "monitoring")
            or not report.get("overall_passed") or (report.get("core_eeat") or {}).get("verdict") == "BLOCK"):
        raise HTTPException(409, "版本变更或有未批准稿件，无法导出")
    live_snapshot(db, batch, v)
    fields = report["structured_fields"]
    if calculate_content_hash(v.content, v.title, fields) != v.content_hash:
        raise HTTPException(409, "内容与批准版本不一致")
    return job, v, fields
