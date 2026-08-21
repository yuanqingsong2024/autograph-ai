"""
SEO/GEO 报告导出服务

支持生成 PDF 和 Excel 格式的审计报告。
"""
import io
import json
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class ReportExportService:
    """报告导出服务"""

    @staticmethod
    def generate_json_report(audit_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成 JSON 格式报告

        Args:
            audit_data: 审计数据

        Returns:
            格式化的 JSON 报告
        """
        report = {
            "report_type": "SEO/GEO Audit Report",
            "generated_at": datetime.now().isoformat(),
            "website": audit_data.get("url", ""),
            "summary": {
                "total_pages": audit_data.get("total_pages", 0),
                "analyzed_pages": audit_data.get("analyzed_pages", 0),
                "seo_score_avg": audit_data.get("seo_score_avg", 0),
                "geo_score_avg": audit_data.get("geo_score_avg", 0),
                "issues": {
                    "critical": audit_data.get("issues_critical", 0),
                    "warning": audit_data.get("issues_warning", 0),
                    "suggestion": audit_data.get("issues_suggestion", 0),
                },
            },
            "page_results": [],
        }

        # 添加页面详细结果
        if "pages" in audit_data:
            for page in audit_data["pages"]:
                report["page_results"].append({
                    "url": page.get("url", ""),
                    "title": page.get("title", ""),
                    "seo_score": page.get("seo_score", 0),
                    "geo_score": page.get("geo_score", 0),
                    "word_count": page.get("word_count", 0),
                    "issues": page.get("issues", []),
                })

        return report

    @staticmethod
    def generate_csv_data(audit_data: Dict[str, Any]) -> List[List[Any]]:
        """
        生成 CSV 格式数据（用于 Excel 导出）

        Args:
            audit_data: 审计数据

        Returns:
            CSV 行的列表
        """
        rows = []

        # 表头
        rows.append([
            "URL",
            "页面标题",
            "SEO 得分",
            "GEO 得分",
            "字数",
            "问题数量",
            "问题类型",
            "状态",
        ])

        # 数据行
        if "pages" in audit_data:
            for page in audit_data.get("pages", []):
                issues = page.get("issues", [])
                issue_types = list(set([i.get("type", "unknown") for i in issues]))

                rows.append([
                    page.get("url", ""),
                    page.get("title", ""),
                    page.get("seo_score", 0),
                    page.get("geo_score", 0),
                    page.get("word_count", 0),
                    len(issues),
                    ", ".join(issue_types),
                    page.get("status", ""),
                ])

        return rows

    @staticmethod
    def generate_summary_markdown(audit_data: Dict[str, Any]) -> str:
        """
        生成 Markdown 格式报告

        Args:
            audit_data: 审计数据

        Returns:
            Markdown 格式的报告文本
        """
        md = []
        md.append("# SEO/GEO 网站审计报告\n")

        # 基本信息
        md.append("## 📊 审计概览\n")
        md.append(f"- **网站**: {audit_data.get('url', 'N/A')}")
        md.append(f"- **总页面数**: {audit_data.get('total_pages', 0)}")
        md.append(f"- **已分析页面**: {audit_data.get('analyzed_pages', 0)}")
        md.append(f"- **SEO 平均分**: {audit_data.get('seo_score_avg', 0):.1f}")
        md.append(f"- **GEO 平均分**: {audit_data.get('geo_score_avg', 0):.1f}")
        md.append("")

        # 问题汇总
        md.append("## ⚠️ 问题汇总\n")
        md.append(f"- 🔴 严重问题: {audit_data.get('issues_critical', 0)}")
        md.append(f"- 🟡 警告问题: {audit_data.get('issues_warning', 0)}")
        md.append(f"- 🔵 建议问题: {audit_data.get('issues_suggestion', 0)}")
        md.append("")

        # 问题详情
        if "issues_by_type" in audit_data:
            md.append("## 📋 按类型分类的问题\n")
            for issue_type, count in audit_data.get("issues_by_type", {}).items():
                if count > 0:
                    md.append(f"- **{issue_type.upper()}**: {count} 个问题")
            md.append("")

        # Top 问题列表
        if "top_issues" in audit_data:
            md.append("## 🔍 主要问题\n")
            for i, issue in enumerate(audit_data.get("top_issues", [])[:10], 1):
                severity_icon = {"critical": "🔴", "warning": "🟡", "suggestion": "🔵"}.get(
                    issue.get("severity", ""), "⚪"
                )
                md.append(f"{severity_icon} {i}. {issue.get('message', '')}")
                if issue.get("action"):
                    md.append(f"   - 建议: {issue.get('action', '')}")
            md.append("")

        # 页面得分排名
        if "pages" in audit_data and len(audit_data["pages"]) > 0:
            md.append("## 📈 页面得分排名\n")
            sorted_pages = sorted(
                audit_data["pages"],
                key=lambda x: x.get("seo_score", 0)
            )

            md.append("### SEO 得分最低的 5 个页面\n")
            for page in sorted_pages[:5]:
                md.append(f"- **{page.get('title', 'N/A')}** ({page.get('seo_score', 0):.0f}分)")
                md.append(f"  - URL: {page.get('url', '')}")

            md.append("\n### SEO 得分最高的 5 个页面\n")
            for page in sorted_pages[-5:]:
                md.append(f"- **{page.get('title', 'N/A')}** ({page.get('seo_score', 0):.0f}分)")
                md.append(f"  - URL: {page.get('url', '')}")

        # 生成时间
        md.append(f"\n---\n")
        md.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")

        return "\n".join(md)


def export_to_excel(audit_data: Dict[str, Any]) -> bytes:
    """
    导出为 Excel 文件

    Args:
        audit_data: 审计数据

    Returns:
        Excel 文件的字节数据
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()

        # ========== 概览 Sheet ==========
        ws_summary = wb.active
        ws_summary.title = "审计概览"

        # 设置列宽
        ws_summary.column_dimensions['A'].width = 20
        ws_summary.column_dimensions['B'].width = 50

        # 标题样式
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=12)

        # 添加标题
        ws_summary['A1'] = "SEO/GEO 审计报告"
        ws_summary['A1'].font = Font(bold=True, size=16)
        ws_summary.merge_cells('A1:B1')

        ws_summary['A3'] = "项目"
        ws_summary['B3'] = "数值"
        for cell in ['A3', 'B3']:
            ws_summary[cell].fill = header_fill
            ws_summary[cell].font = header_font
            ws_summary[cell].alignment = Alignment(horizontal='center')

        # 添加数据
        summary_data = [
            ("网站 URL", audit_data.get('url', 'N/A')),
            ("总页面数", audit_data.get('total_pages', 0)),
            ("已分析页面", audit_data.get('analyzed_pages', 0)),
            ("SEO 平均分", f"{audit_data.get('seo_score_avg', 0):.1f}"),
            ("GEO 平均分", f"{audit_data.get('geo_score_avg', 0):.1f}"),
            ("严重问题", audit_data.get('issues_critical', 0)),
            ("警告问题", audit_data.get('issues_warning', 0)),
            ("建议问题", audit_data.get('issues_suggestion', 0)),
            ("生成时间", datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        ]

        for row_idx, (label, value) in enumerate(summary_data, start=4):
            ws_summary[f'A{row_idx}'] = label
            ws_summary[f'B{row_idx}'] = value

        # ========== 页面详情 Sheet ==========
        ws_pages = wb.create_sheet("页面详情")

        # 表头
        headers = ['URL', '页面标题', 'SEO 得分', 'GEO 得分', '字数', '问题数', '状态']
        for col_idx, header in enumerate(headers, start=1):
            cell = ws_pages.cell(row=1, column=col_idx)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        # 设置列宽
        ws_pages.column_dimensions['A'].width = 60
        ws_pages.column_dimensions['B'].width = 40
        ws_pages.column_dimensions['C'].width = 12
        ws_pages.column_dimensions['D'].width = 12
        ws_pages.column_dimensions['E'].width = 10
        ws_pages.column_dimensions['F'].width = 10
        ws_pages.column_dimensions['G'].width = 12

        # 添加页面数据
        pages = audit_data.get('pages', [])
        for row_idx, page in enumerate(pages, start=2):
            ws_pages.cell(row=row_idx, column=1).value = page.get('url', '')
            ws_pages.cell(row=row_idx, column=2).value = page.get('title', '')
            ws_pages.cell(row=row_idx, column=3).value = page.get('seo_score', 0)
            ws_pages.cell(row=row_idx, column=4).value = page.get('geo_score', 0)
            ws_pages.cell(row=row_idx, column=5).value = page.get('word_count', 0)
            ws_pages.cell(row=row_idx, column=6).value = len(page.get('issues', []))
            ws_pages.cell(row=row_idx, column=7).value = page.get('status', '')

            # SEO 得分着色
            seo_score = page.get('seo_score', 0)
            score_cell = ws_pages.cell(row=row_idx, column=3)
            if seo_score >= 80:
                score_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif seo_score >= 60:
                score_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            else:
                score_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

        # ========== 问题详情 Sheet ==========
        ws_issues = wb.create_sheet("问题详情")

        issue_headers = ['页面 URL', '问题类型', '严重程度', '问题描述', '建议操作']
        for col_idx, header in enumerate(issue_headers, start=1):
            cell = ws_issues.cell(row=1, column=col_idx)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        # 设置列宽
        ws_issues.column_dimensions['A'].width = 50
        ws_issues.column_dimensions['B'].width = 15
        ws_issues.column_dimensions['C'].width = 12
        ws_issues.column_dimensions['D'].width = 50
        ws_issues.column_dimensions['E'].width = 50

        # 添加问题数据
        row_idx = 2
        for page in pages:
            url = page.get('url', '')
            for issue in page.get('issues', []):
                ws_issues.cell(row=row_idx, column=1).value = url
                ws_issues.cell(row=row_idx, column=2).value = issue.get('type', '')
                ws_issues.cell(row=row_idx, column=3).value = issue.get('severity', '')
                ws_issues.cell(row=row_idx, column=4).value = issue.get('message', '')
                ws_issues.cell(row=row_idx, column=5).value = issue.get('action', '')

                # 严重程度着色
                severity = issue.get('severity', '')
                severity_cell = ws_issues.cell(row=row_idx, column=3)
                if severity == 'critical':
                    severity_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                elif severity == 'warning':
                    severity_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

                row_idx += 1

        # 保存到字节流
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return output.read()

    except ImportError:
        logger.error("openpyxl 未安装，无法导出 Excel")
        raise ImportError("请安装 openpyxl: pip install openpyxl")


def export_to_pdf(audit_data: Dict[str, Any]) -> bytes:
    """
    导出为 PDF 文件

    Args:
        audit_data: 审计数据

    Returns:
        PDF 文件的字节数据
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        # 创建 PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)

        # 样式
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            alignment=TA_CENTER,
            spaceAfter=30,
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=12,
        )
        normal_style = styles['Normal']

        # 内容
        content = []

        # 标题
        content.append(Paragraph("SEO/GEO 网站审计报告", title_style))
        content.append(Spacer(1, 12))

        # 概览信息
        content.append(Paragraph("📊 审计概览", heading_style))

        summary_data = [
            ['项目', '数值'],
            ['网站 URL', audit_data.get('url', 'N/A')],
            ['总页面数', str(audit_data.get('total_pages', 0))],
            ['已分析页面', str(audit_data.get('analyzed_pages', 0))],
            ['SEO 平均分', f"{audit_data.get('seo_score_avg', 0):.1f}"],
            ['GEO 平均分', f"{audit_data.get('geo_score_avg', 0):.1f}"],
            ['严重问题', str(audit_data.get('issues_critical', 0))],
            ['警告问题', str(audit_data.get('issues_warning', 0))],
            ['建议问题', str(audit_data.get('issues_suggestion', 0))],
        ]

        summary_table = Table(summary_data, colWidths=[2*inch, 4*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        content.append(summary_table)
        content.append(Spacer(1, 20))

        # 问题汇总
        content.append(Paragraph("⚠️ 问题汇总", heading_style))

        issues_data = [
            ['严重程度', '数量', '说明'],
            ['🔴 严重', str(audit_data.get('issues_critical', 0)), '需要立即修复'],
            ['🟡 警告', str(audit_data.get('issues_warning', 0)), '建议尽快处理'],
            ['🔵 建议', str(audit_data.get('issues_suggestion', 0)), '可选优化项'],
        ]

        issues_table = Table(issues_data, colWidths=[1.5*inch, 1*inch, 3.5*inch])
        issues_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        content.append(issues_table)

        # 页面得分（如果有）
        pages = audit_data.get('pages', [])
        if pages:
            content.append(PageBreak())
            content.append(Paragraph("📈 页面得分详情", heading_style))

            # 按 SEO 得分排序
            sorted_pages = sorted(pages, key=lambda x: x.get('seo_score', 0))

            page_data = [['页面标题', 'SEO 得分', 'GEO 得分', '字数', '问题数']]
            for page in sorted_pages[:20]:  # 最多显示 20 个
                page_data.append([
                    page.get('title', 'N/A')[:40] + ('...' if len(page.get('title', '')) > 40 else ''),
                    f"{page.get('seo_score', 0):.0f}",
                    f"{page.get('geo_score', 0):.0f}",
                    str(page.get('word_count', 0)),
                    str(len(page.get('issues', []))),
                ])

            page_table = Table(page_data, colWidths=[2.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
            page_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            content.append(page_table)

        # 页脚
        content.append(Spacer(1, 30))
        content.append(Paragraph(
            f"<i>报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>",
            ParagraphStyle('Footer', parent=normal_style, fontSize=8, alignment=TA_CENTER)
        ))

        # 生成 PDF
        doc.build(content)
        buffer.seek(0)

        return buffer.read()

    except ImportError:
        logger.error("reportlab 未安装，无法导出 PDF")
        raise ImportError("请安装 reportlab: pip install reportlab")
