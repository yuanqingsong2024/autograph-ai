"""客户信息和项目内月报收件箱。"""
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.geo_trusted_models import (
    GEOCampaign, GEOKnowledgeSnapshot, GEOMonthlyIssue, GEOPublicationExecution, GEOReportJob,
)
from backend.routers.geo_promotion_support import response, user_id
from backend.services.geo_monthly import retry_monthly
from backend.services.geo_report_service import GEOReportService

router = APIRouter()


def project(campaign_id: int, current_user: dict = Depends(get_current_user),
            db: Session = Depends(get_db)) -> GEOCampaign:
    campaign = db.query(GEOCampaign).filter_by(id=campaign_id, user_id=user_id(current_user)).first()
    if not campaign:
        raise HTTPException(404, "项目不存在")
    return campaign


class ClientLabel(BaseModel):
    client_name: str = Field(min_length=1, max_length=100)


@router.patch("/campaigns/{campaign_id}/client")
def save_client(body: ClientLabel, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    name = body.client_name.strip()
    if not name:
        raise HTTPException(422, "请填写客户名称")
    campaign.settings = {**(campaign.settings or {}), "client_name": name}
    db.commit()
    return response("客户资料已更新", {"client_name": name})


@router.get("/campaigns/{campaign_id}/snapshots")
def snapshots(campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    rows = db.query(
        GEOKnowledgeSnapshot.id, GEOKnowledgeSnapshot.campaign_id, GEOKnowledgeSnapshot.knowledge_base_id,
        GEOKnowledgeSnapshot.snapshot_hash, GEOKnowledgeSnapshot.member_count,
        GEOKnowledgeSnapshot.created_by, GEOKnowledgeSnapshot.created_at,
    ).filter_by(user_id=campaign.user_id, campaign_id=campaign.id).order_by(GEOKnowledgeSnapshot.id.desc()).limit(100)
    return response("项目知识快照", [dict(row._mapping) for row in rows])


@router.get("/campaigns/{campaign_id}/publications")
def publications(campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    rows = db.query(GEOPublicationExecution).filter_by(
        user_id=campaign.user_id, campaign_id=campaign.id,
    ).order_by(GEOPublicationExecution.id.desc()).limit(100)
    fields = ("id", "asset_version_id", "channel", "status", "publish_url", "published_at",
              "created_at", "attempt_count", "error_code", "error_summary")
    return response("项目发布记录", [{k: getattr(row, k) for k in fields} for row in rows])


@router.get("/campaigns/{campaign_id}/monthly")
def inbox(campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    rows = db.query(GEOMonthlyIssue).filter_by(
        user_id=campaign.user_id, campaign_id=campaign.id,
    ).order_by(GEOMonthlyIssue.id.desc()).limit(100)
    items = []
    for issue in rows:
        item = {key: getattr(issue, key) for key in (
            "id", "period", "run_id", "report_id", "schedule_id", "status", "reason", "attempts", "delivered_at")}
        if issue.report_id:
            job = db.query(GEOReportJob.status, GEOReportJob.expires_at).filter_by(
                user_id=campaign.user_id, campaign_id=campaign.id, id=issue.report_id).first()
            item["report_status"] = GEOReportService.effective_status(job) if job else None
        items.append(item)
    return response("站内月报", items)


@router.post("/campaigns/{campaign_id}/monthly/{issue_id}/retry")
def retry(issue_id: int, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    try:
        issue = retry_monthly(db, campaign.user_id, campaign.id, issue_id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return response("月报状态", {"id": issue.id, "status": issue.status})


@router.post("/campaigns/{campaign_id}/monthly/{issue_id}/renew")
def renew(issue_id: int, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    issue = db.query(GEOMonthlyIssue).filter_by(
        user_id=campaign.user_id, campaign_id=campaign.id, id=issue_id, status="delivered",
    ).first()
    if not issue:
        raise HTTPException(404, "尚无可下载的月报")
    job = db.query(GEOReportJob).filter_by(
        user_id=campaign.user_id, campaign_id=campaign.id, id=issue.report_id,
    ).with_for_update().one()
    if GEOReportService.effective_status(job) not in ("expired", "failed"):
        raise HTTPException(409, "仅可重新生成已到期或失败的下载")
    job.status, job.download_token, job.content, job.content_size = "queued", None, None, None
    job.error_code = job.error_summary = None
    job.updated_at = datetime.now(timezone.utc)
    db.commit()
    return response("已申请重建下载，不重复投递", {"id": job.id})


@router.get("/campaigns/{campaign_id}/outcomes")
def summary(campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    from backend.services.geo_retention import outcomes
    return response("项目成效", outcomes(db, campaign))


def customer_report(report_id: int, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    from backend.models.geo_trusted_models import GEOProjectEvent
    job = db.query(GEOReportJob).filter_by(
        id=report_id, campaign_id=campaign.id, user_id=campaign.user_id, format="html",
    ).first()
    if not job or not db.query(GEOProjectEvent.id).filter_by(
        report_id=report_id, user_id=campaign.user_id, campaign_id=campaign.id, kind="delivered",
    ).first():
        raise HTTPException(404, "未找到已交付客户报告")
    return job


@router.post("/campaigns/{campaign_id}/reports/{report_id}/adopt")
def adopt(job: GEOReportJob = Depends(customer_report), db: Session = Depends(get_db)):
    from backend.models.geo_trusted_models import GEOProjectEvent
    from backend.services.geo_retention import record_event
    if not db.query(GEOProjectEvent.id).filter_by(
        report_id=job.id, user_id=job.user_id, campaign_id=job.campaign_id, kind="download",
    ).first():
        raise HTTPException(409, "请先下载报告，再确认已实际采纳建议")
    record_event(db, job, "adopt")
    db.commit()
    return response("已确认采纳", {"id": job.id})


class Attribution(BaseModel):
    receipt: str = Field(min_length=1, max_length=255)


@router.post("/campaigns/{campaign_id}/reports/{report_id}/payment")
def attribute(body: Attribution, job: GEOReportJob = Depends(customer_report), db: Session = Depends(get_db)):
    from backend.models.delivery_models import BillingEvent, BillingOrder
    from backend.models.organization_models import OrganizationMember
    from backend.services.geo_retention import record_event
    event = db.query(BillingEvent).join(BillingOrder, BillingOrder.id == BillingEvent.order_id).join(
        OrganizationMember, OrganizationMember.organization_id == BillingOrder.org_id,
    ).filter(
        OrganizationMember.user_id == job.user_id, OrganizationMember.role.in_(("owner", "admin")),
        BillingEvent.receipt == body.receipt, BillingEvent.live_mode.is_(True),
        BillingEvent.outcome == "paid", BillingEvent.currency == "cny", BillingEvent.amount > 0,
    ).first()
    if not event or not 0 <= (event.refunded or 0) < event.amount:
        raise HTTPException(404, "未找到可归属的正式到账记录，请由组织账单管理员核对")
    try:
        record_event(db, job, "payment", at=datetime.fromtimestamp(event.created, timezone.utc),
                     receipt=event.receipt, amount=event.amount)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    db.commit()
    return response("已关联实际到账记录", {"id": job.id})



class SamplingBudget(BaseModel):
    month_usd: Decimal = Field(ge=0, le=1000000, decimal_places=9, allow_inf_nan=False)
    unit_usd: Decimal = Field(gt=0, le=1000000, decimal_places=9, allow_inf_nan=False)


@router.get("/campaigns/{campaign_id}/costs")
def costs(month: str | None = None, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    from backend.services.geo_budget import breakdown, period
    if month is not None:
        try:
            if datetime.strptime(month, "%Y-%m").strftime("%Y-%m") != month:
                raise ValueError
        except ValueError:
            raise HTTPException(422, "月份必须为 YYYY-MM")
    return response("品牌采样成本", breakdown(db, campaign, month or period()))


@router.put("/campaigns/{campaign_id}/budget")
def budget(body: SamplingBudget, campaign: GEOCampaign = Depends(project), db: Session = Depends(get_db)):
    from backend.services.geo_budget import SCALE, breakdown, period
    campaign.sampling_budget = {"cap": int(body.month_usd * SCALE), "unit": int(body.unit_usd * SCALE)}
    db.commit()
    return response("月预算已保存", breakdown(db, campaign, period()))
