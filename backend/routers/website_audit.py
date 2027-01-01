"""
网站 SEO/GEO 审计 API 路由

提供网站审计任务的创建、状态查询、报告获取等功能。
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.models.db_models import WebsiteAuditReport, AuditPage, User
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from models.db_models import WebsiteAuditReport, AuditPage, User
    from backend.core.database import get_db

try:
    from backend.services.website_audit_service import WebsiteAuditService
except ImportError:
    from backend.services.website_audit_service import WebsiteAuditService

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/website-audit", tags=["Website Audit"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class WebsiteAuditStartRequest(BaseModel):
    """开始网站审计请求"""
    url: str = Field(..., description="目标网站 URL，如 https://example.com")
    max_pages: int = Field(default=50, ge=1, le=500, description="最大分析页面数")
    target_keywords: Optional[list] = Field(default=None, description="目标关键词列表")


class WebsiteAuditStatusResponse(BaseModel):
    """审计状态响应"""
    id: int
    url: str
    status: str
    total_pages: int
    analyzed_pages: int
    seo_score_avg: Optional[float] = None
    geo_score_avg: Optional[float] = None
    issues_critical: int
    issues_warning: int
    issues_suggestion: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]


class PageAuditResult(BaseModel):
    """页面审计结果"""
    id: int
    url: str
    title: Optional[str]
    status: str
    http_status: Optional[str]
    seo_score: Optional[float]
    geo_score: Optional[float]
    word_count: int
    issues: list


class WebsiteAuditReportResponse(BaseModel):
    """完整审计报告响应"""
    id: int
    url: str
    domain: str
    status: str
    total_pages: int
    analyzed_pages: int
    seo_score_avg: Optional[float] = None
    geo_score_avg: Optional[float] = None
    issues_summary: dict
    report_data: Optional[dict]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]


# =============================================================================
# 辅助函数
# =============================================================================

def validate_url(url: str) -> str:
    """验证 URL 格式"""
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("缺少协议（http:// 或 https://）或域名")
        if parsed.scheme not in ('http', 'https'):
            raise ValueError("仅支持 HTTP/HTTPS 协议，请以 http:// 或 https:// 开头")
        return parsed.geturl()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "INVALID_WEBSITE_URL",
                "message": f"网址格式不正确：{e}。请输入完整的网址，例如 https://example.com",
            },
        )


def run_audit_task(report_id: int, max_pages: Optional[int] = None):
    """后台运行审计任务。

    BE-R2b / B-S5：`max_pages` 必须由请求原样透传到执行层。此前这里不传，
    `WebsiteAuditService.start_audit` 回落到默认 50 ⇒ 接口按 5 校验并写入
    `total_pages=5`，实际爬取却允许 50 页 —— 校验口径与执行口径不一致。
    """
    # 这里需要创建一个新的数据库会话
    from backend.core.database import SessionLocal

    db = SessionLocal()
    try:
        service = WebsiteAuditService()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        kwargs = {}
        if max_pages is not None:
            kwargs["max_pages"] = max_pages
        loop.run_until_complete(
            service.start_audit(db, report_id, **kwargs)
        )
    except Exception as e:
        logger.error(f"审计后台任务异常 report_id={report_id}: {e}")
        try:
            db.rollback()
            report = db.query(WebsiteAuditReport).filter(WebsiteAuditReport.id == report_id).first()
            if report:
                report.status = 'failed'
                report.error_message = str(e)[:2000]
                db.commit()
        except Exception as inner:
            db.rollback()
            logger.error(f"标记审计失败状态时出错 report_id={report_id}: {inner}")
    finally:
        db.close()


# =============================================================================
# API 端点
# =============================================================================

@router.post("/start", response_model=dict)
async def start_audit(
    request: WebsiteAuditStartRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.WEBSITE_AUDIT)),
):
    """
    开始网站审计任务

    - **url**: 目标网站 URL（必填）
    - **max_pages**: 最大分析页面数（默认 50，最大 500）
    - **target_keywords**: 目标关键词列表（可选）

    返回审计任务 ID，后续可通过状态接口查询进度。
    """
    # 验证 URL
    valid_url = validate_url(request.url)
    parsed = urlparse(valid_url)
    domain = parsed.netloc

    # 检查是否有进行中的任务
    existing = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.user_id == current_user["id"],
        WebsiteAuditReport.status.in_(['pending', 'running']),
        WebsiteAuditReport.url == valid_url
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "AUDIT_ALREADY_RUNNING",
                "message": (
                    f"该网站已有进行中的审计任务 (ID: {existing.id}，"
                    f"状态：{existing.status})。"
                    "请等待当前任务完成后再启动新的审计，"
                    "或在历史列表中删除未完成的任务。"
                ),
            },
        )

    # 创建审计报告记录
    report = WebsiteAuditReport(
        user_id=current_user["id"],
        url=valid_url,
        domain=domain,
        status='pending',
        total_pages=request.max_pages
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # 后台启动审计
    # BE-R2b / B-S5：把请求的 max_pages 透传到后台任务（见 run_audit_task 注释），
    # 保证「校验值 == 实际执行值」，不留「接口按 5 收、实际爬 50」的口径差。
    background_tasks.add_task(run_audit_task, report.id, request.max_pages)

    return {
        "success": True,
        "message": "审计任务已创建",
        "data": {
            "report_id": report.id,
            "url": valid_url,
            "domain": domain,
            "status": "pending"
        }
    }


@router.get("/{report_id}/status", response_model=dict)
async def get_audit_status(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取审计任务状态

    返回任务的实时进度和状态信息。
    """
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == current_user["id"]
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    return {
        "success": True,
        "data": {
            "id": report.id,
            "url": report.url,
            "domain": report.domain,
            "status": report.status,
            "total_pages": report.total_pages,
            "analyzed_pages": report.analyzed_pages,
            "seo_score_avg": float(report.seo_score_avg) if report.seo_score_avg is not None else None,
            "geo_score_avg": float(report.geo_score_avg) if report.geo_score_avg is not None else None,
            "issues": {
                "critical": report.issues_critical,
                "warning": report.issues_warning,
                "suggestion": report.issues_suggestion
            },
            "started_at": report.started_at.isoformat() if report.started_at else None,
            "completed_at": report.completed_at.isoformat() if report.completed_at else None,
            "error_message": report.error_message
        }
    }


@router.get("/{report_id}/report", response_model=dict)
async def get_audit_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取完整审计报告

    返回完整的审计结果，包括问题汇总和优化建议。
    """
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == current_user["id"]
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    if report.status == 'failed':
        # QA R5: 失败任务给出准确提示，而不是“尚未完成”
        reason = (report.error_message or '').strip()
        raise HTTPException(
            status_code=400,
            detail="审计任务已失败，无可用报告" + (f"：{reason}" if reason else "")
        )
    if report.status not in ('completed', 'partial'):
        raise HTTPException(
            status_code=400,
            detail=f"审计任务尚未完成，当前状态: {report.status}"
        )

    # 解析报告数据
    report_data = json.loads(report.report_data) if report.report_data else {}

    return {
        "success": True,
        "data": {
            "id": report.id,
            "url": report.url,
            "domain": report.domain,
            "status": report.status,
            "total_pages": report.total_pages,
            "analyzed_pages": report.analyzed_pages,
            "scores": {
                "seo_avg": float(report.seo_score_avg) if report.seo_score_avg is not None else None,
                "geo_avg": float(report.geo_score_avg) if report.geo_score_avg is not None else None
            },
            "issues_summary": {
                "critical": report.issues_critical,
                "warning": report.issues_warning,
                "suggestion": report.issues_suggestion
            },
            "summary": report_data.get("summary", {}),
            "issues_by_type": report_data.get("issues_by_type", {}),
            "top_issues": report_data.get("top_issues", []),
            # service 层 start_audit 已写入 report_data["fix_categories"]（按类别聚合的行动卡），
            # 此处必须一并返回，否则前端「先修哪类」区块恒为 undefined。
            "fix_categories": report_data.get("fix_categories", []),
            "started_at": report.started_at.isoformat() if report.started_at else None,
            "completed_at": report.completed_at.isoformat() if report.completed_at else None
        }
    }


@router.get("/{report_id}/pages", response_model=dict)
async def get_audit_pages(
    report_id: int,
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    sort_by: str = Query(default="seo_score", description="排序字段: seo_score/geo_score/word_count"),
    order: str = Query(default="asc", description="排序方向: asc/desc"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    分页获取页面审计结果

    支持排序和筛选，可查看每个页面的详细审计结果。
    """
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == current_user["id"]
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    # 构建查询
    query = db.query(AuditPage).filter(AuditPage.report_id == report_id)

    # 排序
    if sort_by == "seo_score":
        query = query.order_by(AuditPage.seo_score.asc() if order == "asc" else AuditPage.seo_score.desc())
    elif sort_by == "geo_score":
        query = query.order_by(AuditPage.geo_score.asc() if order == "asc" else AuditPage.geo_score.desc())
    elif sort_by == "word_count":
        query = query.order_by(AuditPage.word_count.asc() if order == "asc" else AuditPage.word_count.desc())
    else:
        query = query.order_by(AuditPage.id)

    # 分页
    total = query.count()
    pages = query.offset((page - 1) * page_size).limit(page_size).all()

    # 转换结果
    results = []
    for p in pages:
        results.append({
            "id": p.id,
            "url": p.url,
            "title": p.title,
            "status": p.status,
            "http_status": p.http_status,
            "seo_score": float(p.seo_score) if p.seo_score is not None else None,
            "geo_score": float(p.geo_score) if p.geo_score is not None else None,
            "word_count": p.word_count,
            "issues": json.loads(p.issues) if p.issues else [],
            "analyzed_at": p.analyzed_at.isoformat() if p.analyzed_at else None
        })

    return {
        "success": True,
        "data": {
            "pages": results,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size
            }
        }
    }


@router.get("/{report_id}/pages/{page_id}", response_model=dict)
async def get_page_detail(
    report_id: int,
    page_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取单个页面详细审计结果

    返回页面的完整 SEO 和 GEO 分析结果。
    """
    # 验证报告所有权
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == current_user["id"]
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    # 获取页面
    page = db.query(AuditPage).filter(
        AuditPage.id == page_id,
        AuditPage.report_id == report_id
    ).first()

    if not page:
        raise HTTPException(status_code=404, detail="页面不存在")

    return {
        "success": True,
        "data": {
            "id": page.id,
            "url": page.url,
            "title": page.title,
            "status": page.status,
            "http_status": page.http_status,
            "word_count": page.word_count,
            "seo_score": float(page.seo_score) if page.seo_score is not None else None,
            "geo_score": float(page.geo_score) if page.geo_score is not None else None,
            "seo_result": json.loads(page.seo_result) if page.seo_result else None,
            "geo_result": json.loads(page.geo_result) if page.geo_result else None,
            "issues": json.loads(page.issues) if page.issues else [],
            "crawled_at": page.crawled_at.isoformat() if page.crawled_at else None,
            "analyzed_at": page.analyzed_at.isoformat() if page.analyzed_at else None,
            "error_message": page.error_message
        }
    }


@router.delete("/{report_id}", response_model=dict)
async def delete_audit_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    删除审计报告

    删除报告及其所有关联的页面数据。
    """
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == current_user["id"]
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    # 删除关联的页面
    db.query(AuditPage).filter(AuditPage.report_id == report_id).delete()

    # 删除报告
    db.delete(report)
    db.commit()

    return {
        "success": True,
        "message": "审计报告已删除"
    }


@router.get("/history", response_model=dict)
async def get_audit_history(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=10, ge=1, le=50, description="每页数量"),
    status: Optional[str] = Query(default=None, description="状态筛选"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取审计历史

    返回用户的审计报告列表。
    """
    query = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.user_id == current_user["id"]
    )

    if status:
        query = query.filter(WebsiteAuditReport.status == status)

    query = query.order_by(WebsiteAuditReport.created_at.desc())

    total = query.count()
    reports = query.offset((page - 1) * page_size).limit(page_size).all()

    results = []
    for r in reports:
        results.append({
            "id": r.id,
            "url": r.url,
            "domain": r.domain,
            "status": r.status,
            "error_message": r.error_message,
            "total_pages": r.total_pages,
            "analyzed_pages": r.analyzed_pages,
            "seo_score_avg": float(r.seo_score_avg) if r.seo_score_avg is not None else None,
            "geo_score_avg": float(r.geo_score_avg) if r.geo_score_avg is not None else None,
            "issues_critical": r.issues_critical,
            "issues_warning": r.issues_warning,
            "issues_suggestion": r.issues_suggestion,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None
        })

    return {
        "success": True,
        "data": {
            "reports": results,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size
            }
        }
    }
