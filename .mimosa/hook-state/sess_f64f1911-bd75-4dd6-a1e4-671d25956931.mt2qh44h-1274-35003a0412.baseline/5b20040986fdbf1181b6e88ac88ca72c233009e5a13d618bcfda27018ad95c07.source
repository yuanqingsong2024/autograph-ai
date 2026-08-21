"""
GEO 报告生成服务

生成 GEO 分析报告的 PDF 文档。
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

__all__ = ["GEOReportGenerator"]


class GEOReportGenerator:
    """
    GEO 报告生成器

    生成专业的 GEO 分析报告 PDF，包含：
    - 综合评分和等级
    - 四维度详细得分
    - AI 平台适配度分析
    - 优化建议
    """

    # 颜色配置
    PRIMARY_COLOR = colors.HexColor("#2563EB")
    SECONDARY_COLOR = colors.HexColor("#64748B")
    SUCCESS_COLOR = colors.HexColor("#10B981")
    WARNING_COLOR = colors.HexColor("#F59E0B")
    DANGER_COLOR = colors.HexColor("#EF4444")
    BG_COLOR = colors.HexColor("#F8FAFC")

    # 等级颜色映射
    GRADE_COLORS = {
        "A": SUCCESS_COLOR,
        "B": colors.HexColor("#84CC16"),
        "C": WARNING_COLOR,
        "D": colors.HexColor("#F97316"),
        "F": DANGER_COLOR,
    }

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """设置自定义样式"""
        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            parent=self.styles["Title"],
            fontSize=24,
            textColor=self.PRIMARY_COLOR,
            spaceAfter=6 * mm,
        ))
        self.styles.add(ParagraphStyle(
            name="SectionTitle",
            parent=self.styles["Heading2"],
            fontSize=14,
            textColor=self.PRIMARY_COLOR,
            spaceBefore=8 * mm,
            spaceAfter=4 * mm,
        ))
        self.styles.add(ParagraphStyle(
            name="SubTitle",
            parent=self.styles["Normal"],
            fontSize=10,
            textColor=self.SECONDARY_COLOR,
            spaceAfter=4 * mm,
        ))
        self.styles.add(ParagraphStyle(
            name="ReportBody",
            parent=self.styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=4 * mm,
        ))

    def generate(
        self,
        analysis_result: Dict[str, Any],
        content: str = "",
        title: str = "",
        content_type: Optional[str] = None
    ) -> bytes:
        """
        生成 PDF 报告

        Args:
            analysis_result: GEOAnalyzer 返回的分析结果
            content: 原始内容（用于报告展示）
            title: 内容标题
            content_type: 内容类型

        Returns:
            PDF 文件的字节数据
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        elements = []

        # 标题
        elements.append(Paragraph("GEO 分析报告", self.styles["ReportTitle"]))
        elements.append(Paragraph(
            f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
            self.styles["SubTitle"]
        ))

        if title:
            elements.append(Paragraph(f"内容标题：{title}", self.styles["SubTitle"]))

        if content_type:
            type_names = {
                "article": "文章",
                "post": "动态/短文",
                "ad": "广告文案",
                "email": "邮件",
                "script": "视频脚本",
                "summary": "摘要",
            }
            type_name = type_names.get(content_type, content_type)
            elements.append(Paragraph(f"内容类型：{type_name}", self.styles["SubTitle"]))

        elements.append(Spacer(1, 5 * mm))

        # 综合评分
        elements.extend(self._build_overall_score(analysis_result))
        elements.append(Spacer(1, 5 * mm))

        # 四维度得分
        elements.extend(self._build_dimension_scores(analysis_result))
        elements.append(Spacer(1, 5 * mm))

        # AI 平台适配度
        elements.extend(self._build_platform_scores(analysis_result))
        elements.append(Spacer(1, 5 * mm))

        # 优化建议
        elements.extend(self._build_suggestions(analysis_result))

        # 总体评价
        elements.extend(self._build_summary(analysis_result))

        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    def _build_overall_score(self, result: Dict[str, Any]) -> List:
        """构建综合评分部分"""
        elements = []
        elements.append(Paragraph("综合评分", self.styles["SectionTitle"]))

        score = result.get("score", 0)
        grade = result.get("grade", "F")
        summary = result.get("summary", "")

        # 评分卡片
        score_data = [
            [str(score), grade]
        ]
        score_table = Table(score_data, colWidths=[6 * cm, 3 * cm])
        score_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), self.BG_COLOR),
            ("BACKGROUND", (1, 0), (1, 0), self.GRADE_COLORS.get(grade, self.SECONDARY_COLOR)),
            ("TEXTCOLOR", (0, 0), (0, 0), self.PRIMARY_COLOR),
            ("TEXTCOLOR", (1, 0), (1, 0), colors.white),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("ALIGN", (1, 0), (1, 0), "CENTER"),
            ("FONTNAME", (0, 0), (0, 0), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (0, 0), 36),
            ("FONTSIZE", (1, 0), (1, 0), 24),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ("ROUNDEDCORNERS", [5, 5, 5, 5]),
        ]))
        elements.append(score_table)
        elements.append(Spacer(1, 3 * mm))

        # 总体评价
        elements.append(Paragraph(summary, self.styles["ReportBody"]))

        return elements

    def _build_dimension_scores(self, result: Dict[str, Any]) -> List:
        """构建四维度得分部分"""
        elements = []
        elements.append(Paragraph("四维度得分详情", self.styles["SectionTitle"]))

        # 权重配置
        weights = result.get("weights", {
            "entity": 0.30,
            "citation": 0.25,
            "structure": 0.25,
            "readability": 0.20,
        })

        dimensions = [
            ("entity_score", "实体识别", "人物、地点、机构、事件等实体信息"),
            ("citation_score", "引用友好度", "FAQ结构、数据引用、来源标注"),
            ("structure_score", "结构化程度", "标题层级、列表、段落划分"),
            ("readability_score", "可读性", "句子长度、内容长度、术语解释"),
        ]

        table_data = [["维度", "得分", "权重", "评价"]]
        for key, name, desc in dimensions:
            dim_result = result.get(key, {})
            score = dim_result.get("score", 0)
            weight = weights.get(key.split("_")[0], 0)
            weight_str = f"{weight * 100:.0f}%"

            # 根据得分确定评价
            if score >= 90:
                eval_text = "优秀"
                eval_color = self.SUCCESS_COLOR
            elif score >= 75:
                eval_text = "良好"
                eval_color = colors.HexColor("#84CC16")
            elif score >= 60:
                eval_text = "一般"
                eval_color = self.WARNING_COLOR
            else:
                eval_text = "较差"
                eval_color = self.DANGER_COLOR

            table_data.append([name, f"{score}", weight_str, eval_text])

        dim_table = Table(table_data, colWidths=[4 * cm, 2.5 * cm, 2 * cm, 2.5 * cm])
        dim_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), self.PRIMARY_COLOR),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 1), (-1, -1), self.BG_COLOR),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(dim_table)

        # 维度详情
        for key, name, desc in dimensions:
            dim_result = result.get(key, {})
            issues = dim_result.get("issues", [])
            if issues:
                elements.append(Spacer(1, 2 * mm))
                elements.append(Paragraph(f"<b>{name}</b> 问题：", self.styles["ReportBody"]))
                for issue in issues[:3]:  # 最多显示3个问题
                    elements.append(Paragraph(f"• {issue}", self.styles["ReportBody"]))

        return elements

    def _build_platform_scores(self, result: Dict[str, Any]) -> List:
        """构建 AI 平台适配度部分"""
        elements = []
        elements.append(Paragraph("AI 平台适配度", self.styles["SectionTitle"]))

        platform_scores = result.get("platform_scores", {})
        if not platform_scores:
            elements.append(Paragraph("暂无平台适配数据", self.styles["ReportBody"]))
            return elements

        # 适配度分类
        high_fit = [(k, v) for k, v in platform_scores.items() if v.get("fit") == "high"]
        medium_fit = [(k, v) for k, v in platform_scores.items() if v.get("fit") == "medium"]
        low_fit = [(k, v) for k, v in platform_scores.items() if v.get("fit") == "low"]

        # 高适配度平台
        if high_fit:
            elements.append(Paragraph("高适配平台（得分 ≥ 85）", self.styles["ReportBody"]))
            for platform_id, info in high_fit:
                elements.append(Paragraph(
                    f"• {info.get('name', platform_id)}：{info.get('score', 0)} 分",
                    self.styles["ReportBody"]
                ))

        # 中适配度平台
        if medium_fit:
            elements.append(Spacer(1, 2 * mm))
            elements.append(Paragraph("中适配平台（70-84 分）", self.styles["ReportBody"]))
            for platform_id, info in medium_fit:
                elements.append(Paragraph(
                    f"• {info.get('name', platform_id)}：{info.get('score', 0)} 分",
                    self.styles["ReportBody"]
                ))

        # 低适配度平台
        if low_fit:
            elements.append(Spacer(1, 2 * mm))
            elements.append(Paragraph("低适配平台（< 70 分）", self.styles["ReportBody"]))
            for platform_id, info in low_fit:
                elements.append(Paragraph(
                    f"• {info.get('name', platform_id)}：{info.get('score', 0)} 分",
                    self.styles["ReportBody"]
                ))

        return elements

    def _build_suggestions(self, result: Dict[str, Any]) -> List:
        """构建优化建议部分"""
        elements = []
        elements.append(Paragraph("优化建议", self.styles["SectionTitle"]))

        suggestions = result.get("suggestions", [])
        if not suggestions:
            elements.append(Paragraph("暂无优化建议，内容表现优秀！", self.styles["ReportBody"]))
            return elements

        # 按优先级分组
        high_priority = [s for s in suggestions if s.get("priority") == "high"]
        medium_priority = [s for s in suggestions if s.get("priority") == "medium"]

        # 高优先级建议
        if high_priority:
            elements.append(Paragraph("高优先级（建议优先处理）", self.styles["ReportBody"]))
            for i, suggestion in enumerate(high_priority[:5], 1):
                category = suggestion.get("category", "")
                message = suggestion.get("message", "")
                action = suggestion.get("action", "")
                elements.append(Paragraph(
                    f"<b>{i}. [{category}]</b> {message}",
                    self.styles["ReportBody"]
                ))
                if action:
                    elements.append(Paragraph(
                        f"   → {action}",
                        self.styles["ReportBody"]
                    ))

        # 中优先级建议
        if medium_priority:
            elements.append(Spacer(1, 3 * mm))
            elements.append(Paragraph("中优先级（可逐步优化）", self.styles["ReportBody"]))
            for i, suggestion in enumerate(medium_priority[:5], 1):
                category = suggestion.get("category", "")
                message = suggestion.get("message", "")
                elements.append(Paragraph(
                    f"<b>{i}. [{category}]</b> {message}",
                    self.styles["ReportBody"]
                ))

        return elements

    def _build_summary(self, result: Dict[str, Any]) -> List:
        """构建总体评价部分"""
        elements = []
        elements.append(Spacer(1, 5 * mm))
        elements.append(Paragraph("总体评价", self.styles["SectionTitle"]))

        summary = result.get("summary", "")
        elements.append(Paragraph(summary, self.styles["ReportBody"]))

        # 添加关键数据
        entity_score = result.get("entity_score", {})
        citation_score = result.get("citation_score", {})

        key_data = []
        total_entities = entity_score.get("total_entities", 0)
        if total_entities > 0:
            key_data.append(f"识别到 {total_entities} 个实体")

        faq_count = citation_score.get("faq_count", 0)
        if faq_count > 0:
            key_data.append(f"包含 {faq_count} 个 FAQ")

        data_refs = citation_score.get("data_references", 0)
        if data_refs > 0:
            key_data.append(f"包含 {data_refs} 处数据引用")

        if key_data:
            elements.append(Spacer(1, 3 * mm))
            elements.append(Paragraph("关键数据：", self.styles["ReportBody"]))
            for data in key_data:
                elements.append(Paragraph(f"• {data}", self.styles["ReportBody"]))

        return elements
