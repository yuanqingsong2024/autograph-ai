"""
竞品 GEO 对比监控服务

对比竞争对手的 GEO 表现，发现内容差距和市场机会。
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class CompetitorGEOData:
    """竞品 GEO 数据"""
    url: str
    domain: str
    geo_score: int
    seo_score: int
    top_pages: List[Dict[str, Any]] = field(default_factory=list)
    content_gaps: List[str] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    analyzed_at: str = ""


@dataclass
class GEOComparisonResult:
    """GEO 对比结果"""
    your_site: CompetitorGEOData
    competitors: List[CompetitorGEOData]
    comparison_summary: Dict[str, Any]
    content_gaps: List[Dict[str, Any]] = field(default_factory=list)
    opportunities: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[Dict[str, Any]] = field(default_factory=list)


class CompetitorGEOMonitor:
    """竞品 GEO 监控"""

    def __init__(self):
        self.audit_service = None

    async def compare_with_competitors(
        self,
        your_url: str,
        competitor_urls: List[str],
        max_pages_per_site: int = 50
    ) -> GEOComparisonResult:
        """
        对比你和竞争对手的 GEO 表现

        Args:
            your_url: 你的网站 URL
            competitor_urls: 竞争对手 URLs
            max_pages_per_site: 每个站点最大分析页面数

        Returns:
            GEOComparisonResult: 完整的对比结果
        """
        from backend.services.website_geo_audit_service import WebsiteGEOAuditService

        logger.info(f"Starting GEO comparison: {your_url} vs {len(competitor_urls)} competitors")

        # 分析你的网站
        your_audit_service = WebsiteGEOAuditService()
        your_report = await your_audit_service.audit_website(
            url=your_url,
            max_pages=max_pages_per_site
        )

        your_data = CompetitorGEOData(
            url=your_url,
            domain=your_report.domain,
            geo_score=your_report.overall_geo_score,
            seo_score=70,  # 简化：需要单独获取 SEO 分数
            top_pages=[
                {
                    "url": p.url,
                    "title": p.title,
                    "geo_score": p.geo_score
                }
                for p in your_report.page_results[:5]
            ],
            analyzed_at=datetime.now().isoformat()
        )

        # 分析竞争对手
        competitors_data = []
        for comp_url in competitor_urls:
            try:
                comp_service = WebsiteGEOAuditService()
                comp_report = await comp_service.audit_website(
                    url=comp_url,
                    max_pages=max_pages_per_site
                )

                competitors_data.append(CompetitorGEOData(
                    url=comp_url,
                    domain=comp_report.domain,
                    geo_score=comp_report.overall_geo_score,
                    seo_score=70,
                    top_pages=[
                        {
                            "url": p.url,
                            "title": p.title,
                            "geo_score": p.geo_score
                        }
                        for p in comp_report.page_results[:5]
                    ],
                    analyzed_at=datetime.now().isoformat()
                ))
            except Exception as e:
                logger.error(f"Failed to analyze competitor {comp_url}: {e}")
                continue

        # 生成对比分析
        comparison = self._generate_comparison(your_data, competitors_data)

        return GEOComparisonResult(
            your_site=your_data,
            competitors=competitors_data,
            comparison_summary=comparison["summary"],
            content_gaps=comparison["gaps"],
            opportunities=comparison["opportunities"],
            recommendations=comparison["recommendations"]
        )

    def _generate_comparison(
        self,
        your_data: CompetitorGEOData,
        competitors: List[CompetitorGEOData]
    ) -> Dict[str, Any]:
        """生成对比分析"""

        if not competitors:
            return {
                "summary": {
                    "your_geo_score": your_data.geo_score,
                    "competitor_count": 0,
                    "rank": "N/A",
                    "gap_to_average": 0
                },
                "gaps": [],
                "opportunities": [],
                "recommendations": []
            }

        # 计算统计数据
        comp_scores = [c.geo_score for c in competitors]
        avg_competitor_score = sum(comp_scores) / len(comp_scores) if comp_scores else 0
        max_competitor_score = max(comp_scores) if comp_scores else 0

        # 计算排名
        all_scores = [(your_data.domain, your_data.geo_score)] + \
                     [(c.domain, c.geo_score) for c in competitors]
        sorted_scores = sorted(all_scores, key=lambda x: x[1], reverse=True)
        rank = next((i + 1 for i, (d, _) in enumerate(sorted_scores) if d == your_data.domain), len(sorted_scores))

        # 找出差距
        your_score = your_data.geo_score
        gaps = []
        opportunities = []

        for comp in competitors:
            if comp.geo_score > your_score:
                gap = comp.geo_score - your_score
                gaps.append({
                    "competitor": comp.domain,
                    "gap": gap,
                    "your_score": your_score,
                    "competitor_score": comp.geo_score,
                    "reason": self._analyze_score_difference(your_data, comp)
                })

                # 发现机会
                for page in comp.top_pages:
                    if page["geo_score"] > your_score.geo_score if isinstance(your_score, int) else page["geo_score"] > your_data.geo_score:
                        opportunities.append({
                            "competitor": comp.domain,
                            "competitor_page": page["url"],
                            "competitor_score": page["geo_score"],
                            "opportunity_type": "high_performing_page",
                            "suggestion": f"分析竞争对手的高分页面: {page['title']}"
                        })

        # 生成建议
        recommendations = self._generate_recommendations(
            your_data, competitors, gaps, opportunities
        )

        return {
            "summary": {
                "your_geo_score": your_score,
                "competitor_count": len(competitors),
                "average_competitor_score": int(avg_competitor_score),
                "best_competitor_score": max_competitor_score,
                "rank": f"{rank}/{len(sorted_scores)}",
                "gap_to_average": int(your_score - avg_competitor_score),
                "gap_to_best": max_competitor_score - your_score
            },
            "gaps": gaps,
            "opportunities": opportunities,
            "recommendations": recommendations
        }

    def _analyze_score_difference(
        self,
        your_data: CompetitorGEOData,
        competitor_data: CompetitorGEOData
    ) -> str:
        """分析分数差距的原因"""
        reasons = []

        if competitor_data.geo_score - your_data.geo_score > 20:
            reasons.append("竞争对手整体 GEO 表现显著优于你")

        if len(competitor_data.top_pages) > len(your_data.top_pages):
            reasons.append("竞争对手有更多高质量页面")

        # 分析具体差距
        if not reasons:
            reasons.append("存在一定的 GEO 优化空间")

        return "; ".join(reasons)

    def _generate_recommendations(
        self,
        your_data: CompetitorGEOData,
        competitors: List[CompetitorGEOData],
        gaps: List[Dict],
        opportunities: List[Dict]
    ) -> List[Dict[str, Any]]:
        """生成对比优化建议"""
        recommendations = []

        # 基于差距的建议
        for gap in gaps[:3]:
            recommendations.append({
                "priority": "high",
                "type": "imitation",
                "title": f"学习 {gap['competitor']} 的 GEO 策略",
                "description": f"该竞争对手 GEO 得分比你高 {gap['gap']} 分",
                "action": "分析其高分页面的内容结构和实体布局",
                "estimated_impact": f"+{gap['gap'] // 2} 分"
            })

        # 基于机会的建议
        seen_opportunities = set()
        for opp in opportunities[:5]:
            key = opp["opportunity_type"]
            if key not in seen_opportunities:
                seen_opportunities.add(key)
                recommendations.append({
                    "priority": "medium",
                    "type": "content_gap",
                    "title": f"发现内容机会: {opp['opportunity_type']}",
                    "description": f"竞争对手 {opp['competitor']} 在该领域表现更好",
                    "action": opp["suggestion"],
                    "estimated_impact": "+5-10 分"
                })

        # 通用建议
        if your_data.geo_score < 60:
            recommendations.append({
                "priority": "critical",
                "type": "foundation",
                "title": "基础 GEO 优化",
                "description": "你的 GEO 得分较低，需要系统性优化",
                "action": "建议先进行完整的网站 GEO 审计，然后按优先级处理问题",
                "estimated_impact": "+10-20 分"
            })

        return recommendations

    def track_competitor_progress(
        self,
        competitor_url: str,
        historical_data: List[Dict]
    ) -> Dict[str, Any]:
        """
        跟踪竞争对手的 GEO 表现变化

        Args:
            competitor_url: 竞争对手 URL
            historical_data: 历史数据列表

        Returns:
            Dict: 变化趋势分析
        """
        if not historical_data:
            return {
                "has_history": False,
                "message": "暂无历史数据"
            }

        scores = [d.get("geo_score", 0) for d in historical_data]
        dates = [d.get("date", "") for d in historical_data]

        if len(scores) < 2:
            return {
                "has_history": True,
                "trend": "insufficient_data",
                "message": "历史数据不足，无法分析趋势"
            }

        # 计算趋势
        first_score = scores[0]
        last_score = scores[-1]
        change = last_score - first_score

        if change > 5:
            trend = "improving"
            message = f"竞争对手 GEO 得分上升了 {change} 分"
        elif change < -5:
            trend = "declining"
            message = f"竞争对手 GEO 得分下降了 {abs(change)} 分"
        else:
            trend = "stable"
            message = "竞争对手 GEO 得分保持稳定"

        return {
            "has_history": True,
            "competitor": competitor_url,
            "trend": trend,
            "message": message,
            "first_score": first_score,
            "last_score": last_score,
            "change": change,
            "average_score": sum(scores) / len(scores),
            "data_points": len(scores)
        }


# 便捷函数
async def quick_geo_comparison(
    your_url: str,
    competitor_url: str
) -> Dict[str, Any]:
    """快速 GEO 对比（简化版）"""
    monitor = CompetitorGEOMonitor()
    result = await monitor.compare_with_competitors(
        your_url=your_url,
        competitor_urls=[competitor_url],
        max_pages_per_site=20
    )

    return {
        "your_site": {
            "url": result.your_site.url,
            "geo_score": result.your_site.geo_score
        },
        "competitor": {
            "url": result.competitors[0].url if result.competitors else None,
            "geo_score": result.competitors[0].geo_score if result.competitors else 0
        },
        "comparison": result.comparison_summary,
        "recommendations": result.recommendations[:3]
    }
