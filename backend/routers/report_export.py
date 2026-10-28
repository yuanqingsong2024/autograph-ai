"""
报告导出 API 路由

提供 SEO/GEO 审计报告导出功能，支持 JSON、Markdown、CSV、Excel、PDF 格式。
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session

try:
    from backend.middleware.auth_middleware import get_current_user
    from backend.models.db_models import WebsiteAuditReport, AuditPage
    from backend.core.database import get_db
except ImportError:
    from middleware.auth_middleware import get_current_user
    from models.db_models import WebsiteAuditReport, AuditPage
    from backend.core.database import get_db

try:
    from backend.services.report_export_service import ReportExportService, export_to_excel, export_to_pdf
except ImportError:
    from backend.services.report_export_service import ReportExportService, export_to_excel, export_to_pdf

import json
import io

router = APIRouter(prefix="/api/v1/reports", tags=["报告导出"])


# =============================================================================
# 辅助函数
# =============================================================================

def get_audit_data_for_export(db: Session, report_id: int, user_id: int) -> dict:
    """获取审计数据用于导出"""
    report = db.query(WebsiteAuditReport).filter(
        WebsiteAuditReport.id == report_id,
        WebsiteAuditReport.user_id == user_id
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="审计报告不存在")

    # 获取页面数据
    pages = db.query(AuditPage).filter(AuditPage.report_id == report_id).all()

    # 解析报告数据
    report_data = {}
    if report.report_data:
        try:
            report_data = json.loads(report.report_data)
        except json.JSONDecodeError:
            pass

    # 构建导出数据
    audit_data = {
        "id": report.id,
        "url": report.url,
        "domain": report.domain,
        "total_pages": report.total_pages,
        "analyzed_pages": report.analyzed_pages,
        "seo_score_avg": float(report.seo_score_avg) if report.seo_score_avg else 0,
        "geo_score_avg": float(report.geo_score_avg) if report.geo_score_avg else 0,
        "issues_critical": report.issues_critical,
        "issues_warning": report.issues_warning,
        "issues_suggestion": report.issues_suggestion,
        "issues_by_type": report_data.get("issues_by_type", {}),
        "top_issues": report_data.get("top_issues", []),
        "pages": [],
    }

    # 添加页面详情
    for page in pages:
        page_issues = []
        if page.issues:
            try:
                page_issues = json.loads(page.issues)
            except json.JSONDecodeError:
                pass

        audit_data["pages"].append({
            "id": page.id,
            "url": page.url,
            "title": page.title,
            "status": page.status,
            "seo_score": float(page.seo_score) if page.seo_score else 0,
            "geo_score": float(page.geo_score) if page.geo_score else 0,
            "word_count": page.word_count,
            "issues": page_issues,
            "analyzed_at": page.analyzed_at.isoformat() if page.analyzed_at else None,
        })

    return audit_data


# =============================================================================
# API 端点
# =============================================================================

@router.get("/{report_id}/export", response_model=dict)
async def export_report(
    report_id: int,
    format: str = Query(default="json", pattern="^(json|markdown)$"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    导出审计报告

    - **report_id**: 报告 ID
    - **format**: 导出格式，支持 json、markdown

    返回对应格式的报告内容。
    """
    audit_data = get_audit_data_for_export(db, report_id, current_user["id"])

    if format == "json":
        report = ReportExportService.generate_json_report(audit_data)
        return JSONResponse(content=report)

    elif format == "markdown":
        report = ReportExportService.generate_summary_markdown(audit_data)
        return {
            "success": True,
            "data": {
                "format": "markdown",
                "content": report,
            }
        }


@router.get("/{report_id}/export/excel")
async def export_report_excel(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    导出审计报告为 Excel 格式

    - **report_id**: 报告 ID

    返回 Excel 文件下载。
    """
    audit_data = get_audit_data_for_export(db, report_id, current_user["id"])

    try:
        excel_data = export_to_excel(audit_data)

        return StreamingResponse(
            io.BytesIO(excel_data),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=seo_audit_report_{report_id}.xlsx"
            }
        )
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.get("/{report_id}/export/pdf")
async def export_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    导出审计报告为 PDF 格式

    - **report_id**: 报告 ID

    返回 PDF 文件下载。
    """
    audit_data = get_audit_data_for_export(db, report_id, current_user["id"])

    try:
        pdf_data = export_to_pdf(audit_data)

        return StreamingResponse(
            io.BytesIO(pdf_data),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=seo_audit_report_{report_id}.pdf"
            }
        )
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.get("/{report_id}/summary", response_model=dict)
async def get_report_summary(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取审计报告摘要

    - **report_id**: 报告 ID

    返回报告的关键指标和摘要信息。
    """
    audit_data = get_audit_data_for_export(db, report_id, current_user["id"])

    # 计算统计数据
    pages = audit_data.get("pages", [])

    # SEO 得分分布
    seo_scores = [p["seo_score"] for p in pages if p.get("seo_score")]
    seo_distribution = {
        "excellent": len([s for s in seo_scores if s >= 90]),
        "good": len([s for s in seo_scores if 80 <= s < 90]),
        "fair": len([s for s in seo_scores if 60 <= s < 80]),
        "poor": len([s for s in seo_scores if s < 60]),
    }

    # 问题最多的页面
    pages_with_issues = sorted(
        pages,
        key=lambda x: len(x.get("issues", [])),
        reverse=True
    )[:5]

    # 最需要优化的页面
    pages_by_seo = sorted(
        [p for p in pages if p.get("seo_score")],
        key=lambda x: x.get("seo_score", 0)
    )[:5]

    return {
        "success": True,
        "data": {
            "report_info": {
                "id": audit_data["id"],
                "url": audit_data["url"],
                "domain": audit_data["domain"],
                "total_pages": audit_data["total_pages"],
                "analyzed_pages": audit_data["analyzed_pages"],
            },
            "scores": {
                "seo_avg": audit_data["seo_score_avg"],
                "geo_avg": audit_data["geo_score_avg"],
                "distribution": seo_distribution,
            },
            "issues": {
                "critical": audit_data["issues_critical"],
                "warning": audit_data["issues_warning"],
                "suggestion": audit_data["issues_suggestion"],
            },
            "top_issues": audit_data.get("top_issues", [])[:10],
            "pages_needing_attention": [
                {
                    "url": p["url"],
                    "title": p["title"],
                    "seo_score": p["seo_score"],
                    "issues_count": len(p.get("issues", [])),
                }
                for p in pages_by_seo
            ],
            "pages_with_most_issues": [
                {
                    "url": p["url"],
                    "title": p["title"],
                    "issues_count": len(p.get("issues", [])),
                }
                for p in pages_with_issues
            ],
        }
    }
