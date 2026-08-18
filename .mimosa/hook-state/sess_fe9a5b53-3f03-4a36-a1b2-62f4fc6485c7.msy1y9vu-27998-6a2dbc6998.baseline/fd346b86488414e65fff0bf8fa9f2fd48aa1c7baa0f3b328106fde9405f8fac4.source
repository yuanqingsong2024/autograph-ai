"""
竞品 GEO 对比分析器

与竞品内容进行 GEO 得分对比分析，帮助用户了解相对位置和差距。

功能：
- 与多个竞品内容进行 GEO 得分对比
- 识别自身内容的优势和劣势
- 生成改进优先级建议

Reference:
- Competitive SEO Analysis
- GEO Benchmarking Methods
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

__all__ = ["CompetitorGEOAnalyzer"]


class CompetitorGEOAnalyzer:
    """
    竞品 GEO 对比分析器

    用于与竞品内容进行 GEO 得分对比分析。

    用法示例：
    ```python
    analyzer = CompetitorGEOAnalyzer()
    result = analyzer.compare_with_competitors(
        content="您的内容...",
        competitor_contents=["竞品内容1", "竞品内容2"]
    )
    ```

    功能：
    - 多维度得分对比
    - 差距分析
    - 优势识别
    - 改进优先级建议
    """

    def __init__(self):
        """初始化竞品分析器"""
        # 将导入延迟到实际使用时
        self._geo_analyzer = None
        self._eeat_analyzer = None
        self._schema_generator = None

    @property
    def geo_analyzer(self):
        """延迟加载 GEO 分析器"""
        if self._geo_analyzer is None:
            from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
            self._geo_analyzer = GEOAnalyzer()
        return self._geo_analyzer

    @property
    def eeat_analyzer(self):
        """延迟加载 E-E-A-T 分析器"""
        if self._eeat_analyzer is None:
            from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer
            self._eeat_analyzer = EEATAnalyzer()
        return self._eeat_analyzer

    @property
    def schema_generator(self):
        """延迟加载 Schema 生成器"""
        if self._schema_generator is None:
            from autograph_content_sdk.analyzers.schema_generator import SchemaGenerator
            self._schema_generator = SchemaGenerator()
        return self._schema_generator

    def compare_with_competitors(
        self,
        content: str,
        competitor_contents: List[str],
        metrics: Optional[List[str]] = None,
        target_platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        与竞品内容对比 GEO 表现

        Args:
            content: 自身内容
            competitor_contents: 竞品内容列表
            metrics: 要对比的指标列表，默认对比所有
            target_platform: 目标平台

        Returns:
            {
                "overall_comparison": {
                    "your_score": int,
                    "avg_competitor_score": float,
                    "ranking": int,
                    "total_competitors": int,
                },
                "metric_comparisons": {
                    "geo_score": {...},
                    "entity_score": {...},
                    "citation_score": {...},
                    "structure_score": {...},
                    "readability_score": {...},
                },
                "gap_analysis": List[Dict],
                "advantages": List[Dict],
                "improvement_priorities": List[Dict],
                "summary": str,
            }
        """
        if not content or not content.strip():
            return self._empty_result()

        if not competitor_contents:
            return self._single_content_analysis(content)

        metrics = metrics or [
            "geo_score", "entity", "citation", "structure", "readability",
            "eeat"
        ]

        # 分析自身内容
        own_analysis = self._analyze_content(content, metrics, target_platform)

        # 分析竞品内容
        competitor_analyses = []
        for competitor in competitor_contents:
            analysis = self._analyze_content(competitor, metrics, target_platform)
            competitor_analyses.append(analysis)

        # 计算对比
        comparison = self._calculate_comparisons(
            own_analysis, competitor_analyses, metrics
        )

        # 生成建议
        suggestions = self._generate_improvement_suggestions(
            comparison, own_analysis
        )

        return {
            "overall_comparison": comparison["overall"],
            "metric_comparisons": comparison["metrics"],
            "gap_analysis": comparison["gaps"],
            "advantages": comparison["advantages"],
            "improvement_priorities": suggestions,
            "summary": self._generate_summary(comparison),
        }

    def _analyze_content(
        self,
        content: str,
        metrics: List[str],
        target_platform: Optional[str]
    ) -> Dict[str, Any]:
        """分析单个内容"""
        analysis = {}

        # GEO 分析
        if "geo_score" in metrics:
            geo_result = self.geo_analyzer.analyze(content, platform=target_platform)
            analysis["geo_score"] = geo_result["score"]
            analysis["geo_grade"] = geo_result["grade"]

            # 维度得分
            if "entity" in metrics:
                analysis["entity_score"] = geo_result["entity_score"]["score"]
            if "citation" in metrics:
                analysis["citation_score"] = geo_result["citation_score"]["score"]
            if "structure" in metrics:
                analysis["structure_score"] = geo_result["structure_score"]["score"]
            if "readability" in metrics:
                analysis["readability_score"] = geo_result["readability_score"]["score"]

        # E-E-A-T 分析
        if "eeat" in metrics:
            eeat_result = self.eeat_analyzer.analyze(content)
            analysis["eeat_score"] = eeat_result["overall_score"]
            analysis["experience_score"] = eeat_result["experience"]["score"]
            analysis["expertise_score"] = eeat_result["expertise"]["score"]
            analysis["authoritativeness_score"] = eeat_result["authoritativeness"]["score"]
            analysis["trustworthiness_score"] = eeat_result["trustworthiness"]["score"]

        return analysis

    def _calculate_comparisons(
        self,
        own: Dict[str, Any],
        competitors: List[Dict[str, Any]],
        metrics: List[str]
    ) -> Dict[str, Any]:
        """计算对比结果"""
        # 计算各指标的平均竞品得分
        avg_scores: Dict[str, float] = {}
        for metric in metrics:
            scores = []
            for comp in competitors:
                if metric in comp:
                    scores.append(comp[metric])
            avg_scores[metric] = sum(scores) / len(scores) if scores else 0

        # 计算排名
        own_geo = own.get("geo_score", 0)
        all_geo_scores = [own_geo] + [c.get("geo_score", 0) for c in competitors]
        all_geo_scores.sort(reverse=True)
        ranking = all_geo_scores.index(own_geo) + 1

        # 生成各指标对比
        metric_comparisons = {}
        for metric in metrics:
            if metric not in own:
                continue

            own_score = own[metric]
            avg_score = avg_scores[metric]
            comp_scores = [c.get(metric, 0) for c in competitors]

            # 确定差距
            gap = own_score - avg_score
            gap_percent = (gap / avg_score * 100) if avg_score > 0 else 0

            # 确定状态
            if gap > 10:
                status = "ahead"
            elif gap < -10:
                status = "behind"
            else:
                status = "similar"

            metric_comparisons[metric] = {
                "your_score": own_score,
                "avg_competitor_score": round(avg_score, 1),
                "competitor_scores": comp_scores,
                "gap": round(gap, 1),
                "gap_percent": round(gap_percent, 1),
                "status": status,
                "winner": "you" if gap > 0 else "competitor",
            }

        # 识别差距
        gaps = []
        for metric, comp in metric_comparisons.items():
            if comp["gap"] < -10:
                gaps.append({
                    "metric": metric,
                    "gap": comp["gap"],
                    "gap_percent": comp["gap_percent"],
                    "priority": "high" if comp["gap"] < -20 else "medium",
                    "description": f"在 {self._get_metric_name(metric)} 方面落后竞品 {abs(comp['gap']):.0f} 分",
                })

        # 识别优势
        advantages = []
        for metric, comp in metric_comparisons.items():
            if comp["gap"] > 10:
                advantages.append({
                    "metric": metric,
                    "advantage": comp["gap"],
                    "description": f"在 {self._get_metric_name(metric)} 方面领先竞品 {comp['gap']:.0f} 分",
                })

        # 总体对比
        overall = {
            "your_score": own.get("geo_score", 0),
            "avg_competitor_score": round(avg_scores.get("geo_score", 0), 1),
            "ranking": ranking,
            "total_competitors": len(competitors),
        }

        return {
            "overall": overall,
            "metrics": metric_comparisons,
            "gaps": sorted(gaps, key=lambda x: x["gap"]),
            "advantages": advantages,
        }

    def _get_metric_name(self, metric: str) -> str:
        """获取指标名称"""
        names = {
            "geo_score": "GEO 综合得分",
            "entity_score": "实体识别",
            "citation_score": "引用友好度",
            "structure_score": "结构化程度",
            "readability_score": "可读性",
            "eeat_score": "E-E-A-T 综合",
            "experience_score": "经验性",
            "expertise_score": "专业性",
            "authoritativeness_score": "权威性",
            "trustworthiness_score": "可信度",
        }
        return names.get(metric, metric)

    def _generate_improvement_suggestions(
        self,
        comparison: Dict[str, Any],
        own_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """生成改进建议"""
        suggestions = []

        # 基于差距的建议
        for gap in comparison["gaps"]:
            suggestions.append({
                "metric": gap["metric"],
                "metric_name": self._get_metric_name(gap["metric"]),
                "priority": gap["priority"],
                "title": f"提升 {self._get_metric_name(gap['metric'])}",
                "action": f"当前落后竞品 {abs(gap['gap']):.0f} 分，需要重点优化",
                "gap": gap["gap"],
                "impact": "high" if gap["gap"] < -20 else "medium",
            })

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 2))

        return suggestions[:5]  # 最多返回5条

    def _single_content_analysis(self, content: str) -> Dict[str, Any]:
        """单独分析（无竞品）"""
        geo_result = self.geo_analyzer.analyze(content)
        eeat_result = self.eeat_analyzer.analyze(content)

        return {
            "overall_comparison": {
                "your_score": geo_result["score"],
                "avg_competitor_score": None,
                "ranking": 1,
                "total_competitors": 0,
            },
            "metric_comparisons": {
                "geo_score": {
                    "your_score": geo_result["score"],
                    "avg_competitor_score": 0,
                    "status": "unknown",
                },
                "eeat_score": {
                    "your_score": eeat_result["overall_score"],
                    "avg_competitor_score": 0,
                    "status": "unknown",
                },
            },
            "gap_analysis": [],
            "advantages": [],
            "improvement_priorities": [
                {
                    "metric": "eeat",
                    "metric_name": "E-E-A-T",
                    "priority": "medium",
                    "title": f"提升 E-E-A-T 评分",
                    "action": f"当前 E-E-A-T 得分为 {eeat_result['overall_score']} 分，建议从经验性、专业性、权威性、可信度四个维度进行优化",
                    "gap": 100 - eeat_result["overall_score"],
                    "impact": "medium",
                }
            ],
            "summary": f"您的内容 GEO 得分为 {geo_result['score']} 分，等级 {geo_result['grade']}，E-E-A-T 得分为 {eeat_result['overall_score']} 分。",
        }

    def _generate_summary(self, comparison: Dict[str, Any]) -> str:
        """生成总结"""
        overall = comparison["overall"]
        gaps = comparison["gaps"]
        advantages = comparison["advantages"]

        # 排名总结
        ranking_text = f"排名第 {overall['ranking']} 位（共 {overall['total_competitors'] + 1} 个）"

        # 得分对比
        if overall["avg_competitor_score"]:
            diff = overall["your_score"] - overall["avg_competitor_score"]
            if diff > 10:
                score_text = f"领先平均水平 {diff:.0f} 分"
            elif diff < -10:
                score_text = f"落后平均水平 {abs(diff):.0f} 分"
            else:
                score_text = "与平均水平相当"
        else:
            score_text = "无竞品数据对比"

        # 主要差距
        if gaps:
            worst_gap = gaps[0]
            gap_text = f"主要差距在 {self._get_metric_name(worst_gap['metric'])}（落后 {abs(worst_gap['gap']):.0f} 分）"
        else:
            gap_text = "各项指标均领先或接近竞品"

        return f"整体{ranking_text}，{score_text}。{gap_text}。"

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "overall_comparison": {},
            "metric_comparisons": {},
            "gap_analysis": [],
            "advantages": [],
            "improvement_priorities": [],
            "summary": "内容为空，无法进行分析",
        }


# ============================================================================
# 模块级便捷函数
# ============================================================================

_analyzer: Optional[CompetitorGEOAnalyzer] = None


def get_competitor_analyzer() -> CompetitorGEOAnalyzer:
    """获取竞品分析器单例"""
    global _analyzer
    if _analyzer is None:
        _analyzer = CompetitorGEOAnalyzer()
    return _analyzer


def compare_with_competitors(content: str, competitor_contents: List[str], **kwargs) -> Dict[str, Any]:
    """便捷函数：与竞品对比"""
    return get_competitor_analyzer().compare_with_competitors(
        content, competitor_contents, **kwargs
    )
