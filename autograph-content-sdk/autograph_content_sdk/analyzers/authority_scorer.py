"""
内容权威性评分器

评估内容中数据来源的权威性等级，帮助用户了解内容的可信度水平。

功能：
- 识别内容中的数据来源
- 评估来源的权威等级
- 给出来源优化建议

Reference:
- Google E-E-A-T Guidelines
- 权威来源评估标准
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = ["AuthorityScorer"]


class AuthorityScorer:
    """
    内容权威性评分器

    用于评估内容中数据来源的权威性等级。

    用法示例：
    ```python
    scorer = AuthorityScorer()
    result = scorer.analyze_authority("内容文本...")
    ```

    权威等级：
    - government: 政府机构 (权重 1.0)
    - official: 官方机构 (权重 0.9)
    - academic: 学术机构 (权重 0.85)
    - media: 权威媒体 (权重 0.7)
    - industry: 行业机构 (权重 0.65)
    - company: 企业来源 (权重 0.5)
    - unknown: 未知来源 (权重 0.3)
    """

    # 权威等级配置
    AUTHORITY_LEVELS = {
        "government": {
            "level": 1,
            "name": "政府机构",
            "weight": 1.0,
            "examples": [
                "国务院", "发改委", "教育部", "科技部", "工信部",
                "卫健委", "人民银行", "银保监会", "证监会", "统计局",
                "国家标准委", "知识产权局", "商务部", "财政部",
            ],
        },
        "official": {
            "level": 2,
            "name": "官方机构",
            "weight": 0.9,
            "examples": [
                "中国科学院", "中国社会科学院", "国家标准委",
                "CDC", "WHO", "UN", "W3C",
            ],
        },
        "academic": {
            "level": 3,
            "name": "学术机构",
            "weight": 0.85,
            "examples": [
                "MIT", "Stanford", "Harvard", "Princeton", "Yale",
                "Nature", "Science", "Cell", "IEEE", "ACM",
                "arXiv", "ACL", "CVPR", "ICML",
            ],
        },
        "media": {
            "level": 4,
            "name": "权威媒体",
            "weight": 0.7,
            "examples": [
                "新华社", "人民日报", "央视", "BBC", "NYT",
                "FT", "WSJ", "Bloomberg", "Reuters", "AP",
                "凤凰网", "财新", "第一财经", "36kr",
            ],
        },
        "industry": {
            "level": 5,
            "name": "行业机构",
            "weight": 0.65,
            "examples": [
                "IDC", "Gartner", "Forrester", "McKinsey", "BCG",
                "Bain", "艾瑞", "易观", "QuestMobile", "App Annie",
                "CNNIC", "Trustdata", "AdMaster",
            ],
        },
        "company": {
            "level": 6,
            "name": "企业来源",
            "weight": 0.5,
            "examples": [
                "公司官网", "企业报告", "产品文档", "官方博客",
            ],
        },
        "unknown": {
            "level": 7,
            "name": "未知来源",
            "weight": 0.3,
            "examples": [],
        },
    }

    def __init__(self):
        """初始化权威性评分器"""
        self.authority_levels = self.AUTHORITY_LEVELS

    def analyze_authority(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        分析内容权威性

        Args:
            content: 内容文本
            metadata: 可选元数据

        Returns:
            {
                "overall_score": int,        # 0-100
                "grade": str,
                "sources": [{
                    "text": str,
                    "source_type": str,
                    "authority_level": int,
                    "authority_name": str,
                    "weight": float,
                    "position": int,
                }],
                "source_distribution": Dict,
                "recommendations": List[Dict],
            }
        """
        if not content or not content.strip():
            return self._empty_result()

        metadata = metadata or {}

        # 提取所有来源
        sources = self._extract_sources(content)

        # 评估每个来源
        source_details = []
        source_counts: Dict[str, int] = {}

        for source in sources:
            source_info = self._evaluate_source(source, metadata)
            source_details.append(source_info)

            # 统计各类型数量
            source_type = source_info["source_type"]
            source_counts[source_type] = source_counts.get(source_type, 0) + 1

        # 计算综合得分
        overall_score = self._calculate_overall_score(source_details, metadata)

        # 生成建议
        recommendations = self._generate_recommendations(
            source_details, source_counts, overall_score
        )

        return {
            "overall_score": overall_score,
            "grade": self._get_grade(overall_score),
            "sources": source_details[:20],  # 最多返回20个
            "source_distribution": source_counts,
            "total_sources": len(sources),
            "recommendations": recommendations,
            "summary": self._generate_summary(overall_score, source_counts),
        }

    def _extract_sources(self, content: str) -> List[Dict[str, Any]]:
        """提取内容中的所有来源引用"""
        sources = []

        # 1. 显式来源标注
        source_patterns = [
            # 中文来源
            (r"来源[：:]\s*([^\n]{2,50})", "explicit_source"),
            (r"据[^\s]+显示", "stated_by"),
            (r"根据[^\s]+", "according_to"),
            (r"来自[^\s]+", "from_source"),
            (r"数据来源[：:]\s*([^\n]{2,50})", "data_source"),
            (r"资料来源[：:]\s*([^\n]{2,50})", "data_source"),
            # 英文来源
            (r"(?:source|according to|from)[：:\s]+([A-Za-z0-9\s\.]{2,30})", "explicit_source_en"),
            (r"data (?:from|source)[：:\s]+([A-Za-z0-9\s\.]{2,30})", "data_source_en"),
        ]

        for pattern, source_type in source_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                text = match.group(1) if match.lastindex else match.group(0)
                sources.append({
                    "text": text.strip()[:100],
                    "type": source_type,
                    "position": match.start(),
                    "context": content[max(0, match.start()-20):match.end()+30],
                })

        # 2. 机构名称识别
        for level_name, level_config in self.authority_levels.items():
            if level_name == "unknown":
                continue

            for example in level_config["examples"]:
                if example in content:
                    # 查找上下文
                    pattern = rf".{{0,30}}{re.escape(example)}.{{0,50}}"
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        # 避免重复
                        if not any(s["text"] == example for s in sources):
                            sources.append({
                                "text": example,
                                "type": "organization_reference",
                                "position": match.start(),
                                "context": match.group(0),
                            })

        # 3. 引用标注识别
        citation_patterns = [
            (r"\[\d+\]", "citation_bracket"),
            (r"\(\d+\)", "citation_parenthesis"),
            (r"\(\w+,?\s*\d{4}\)", "citation_academic"),  # (Smith, 2020)
        ]

        for pattern, citation_type in citation_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                sources.append({
                    "text": match.group(0),
                    "type": citation_type,
                    "position": match.start(),
                })

        # 去重（基于文本）
        seen = set()
        unique_sources = []
        for s in sources:
            if s["text"] not in seen and len(s["text"]) > 1:
                seen.add(s["text"])
                unique_sources.append(s)

        return unique_sources

    def _evaluate_source(
        self,
        source: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """评估单个来源的权威性"""
        text = source["text"]

        # 检测来源类型和权威等级
        for level_name, level_config in self.authority_levels.items():
            if level_name == "unknown":
                continue

            for example in level_config["examples"]:
                if example in text:
                    return {
                        "text": text,
                        "source_type": level_name,
                        "authority_level": level_config["level"],
                        "authority_name": level_config["name"],
                        "weight": level_config["weight"],
                        "position": source["position"],
                        "context": source.get("context", ""),
                    }

        # 未识别到权威来源
        return {
            "text": text,
            "source_type": "unknown",
            "authority_level": 7,
            "authority_name": "未知来源",
            "weight": 0.3,
            "position": source["position"],
            "context": source.get("context", ""),
        }

    def _calculate_overall_score(
        self,
        source_details: List[Dict],
        metadata: Dict[str, Any]
    ) -> int:
        """计算综合权威性得分"""
        if not source_details:
            return 30  # 无来源时的基础分

        # 加权计算
        total_weight = 0
        weighted_sum = 0

        for source in source_details:
            weight = source["weight"]
            # 位置权重（出现在开头的来源更重要）
            position_bonus = 1.0 if source["position"] < 500 else 0.8

            weighted_sum += weight * 100 * position_bonus
            total_weight += weight

        if total_weight > 0:
            base_score = weighted_sum / total_weight
        else:
            base_score = 30

        # 元数据加成
        metadata_bonus = 0
        if metadata.get("organization"):
            metadata_bonus += 10
        if metadata.get("author"):
            metadata_bonus += 5
        if metadata.get("publish_date"):
            metadata_bonus += 5

        score = min(100, base_score + metadata_bonus)
        return int(score)

    def _generate_recommendations(
        self,
        source_details: List[Dict],
        source_counts: Dict[str, int],
        overall_score: int
    ) -> List[Dict[str, Any]]:
        """生成优化建议"""
        recommendations = []

        # 统计已识别的权威来源类型
        recognized_types = set(s["source_type"] for s in source_details if s["source_type"] != "unknown")

        # 建议1：增加政府机构来源
        if "government" not in recognized_types:
            recommendations.append({
                "type": "source_diversity",
                "priority": "high",
                "title": "增加政府机构来源引用",
                "action": "引用政府机构（如国务院、发改委）的政策或数据",
                "example": "根据国务院发布的《新一代人工智能发展规划》...",
                "impact": "政府机构来源能显著提升内容权威性",
            })

        # 建议2：增加学术来源
        if "academic" not in recognized_types:
            recommendations.append({
                "type": "source_diversity",
                "priority": "high",
                "title": "增加学术研究引用",
                "action": "引用学术论文或研究报告",
                "example": "根据MIT2024年的研究《AI搜索引擎发展趋势》...",
                "impact": "学术引用增强内容的专业性",
            })

        # 建议3：增加行业研究机构
        if "industry" not in recognized_types:
            recommendations.append({
                "type": "source_diversity",
                "priority": "medium",
                "title": "增加行业数据引用",
                "action": "引用IDC、Gartner等行业的报告数据",
                "example": "根据IDC2024年中国云计算市场报告...",
                "impact": "行业数据让内容更具说服力",
            })

        # 建议4：标注明确来源
        unknown_count = source_counts.get("unknown", 0)
        if unknown_count > len(source_details) * 0.5:
            recommendations.append({
                "type": "source_transparency",
                "priority": "medium",
                "title": "明确标注数据来源",
                "action": "为所有数据添加明确的来源标注",
                "example": "来源：XXX机构2024年报告",
                "impact": "明确的来源标注提升可信度",
            })

        # 建议5：总分低时的综合建议
        if overall_score < 50:
            recommendations.append({
                "type": "overall",
                "priority": "high",
                "title": "全面提升来源权威性",
                "action": "引用更多权威机构的研究结论和数据",
                "impact": "权威来源是E-E-A-T的核心要素",
            })

        return recommendations

    def _get_grade(self, score: int) -> str:
        """根据得分获取等级"""
        if score >= 90:
            return "A"
        elif score >= 75:
            return "B"
        elif score >= 60:
            return "C"
        elif score >= 40:
            return "D"
        return "F"

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "overall_score": 0,
            "grade": "F",
            "sources": [],
            "source_distribution": {},
            "total_sources": 0,
            "recommendations": [],
            "summary": "内容为空，无法评估权威性",
        }

    def _generate_summary(
        self,
        overall_score: int,
        source_counts: Dict[str, int]
    ) -> str:
        """生成评估总结"""
        # 统计高权重来源
        high_authority = sum(
            count for st, count in source_counts.items()
            if st in ["government", "official", "academic"]
        )

        if overall_score >= 85:
            summary = "内容权威性优秀，引用了大量权威来源。"
        elif overall_score >= 70:
            summary = "内容权威性良好，有可靠的来源支撑。"
        elif overall_score >= 50:
            summary = "内容权威性一般，建议增加更多权威来源。"
        else:
            summary = "内容权威性较低，需要大幅增加权威来源引用。"

        if high_authority > 0:
            summary += f" 已识别 {high_authority} 个高权重权威来源。"
        elif overall_score < 50:
            summary += " 建议优先增加政府机构和学术研究来源。"

        return summary

    def get_authority_level_info(self, level_name: str) -> Optional[Dict[str, Any]]:
        """获取权威等级信息"""
        return self.authority_levels.get(level_name)


# ============================================================================
# 模块级便捷函数
# ============================================================================

_authority_scorer: Optional[AuthorityScorer] = None


def get_authority_scorer() -> AuthorityScorer:
    """获取权威性评分器单例"""
    global _authority_scorer
    if _authority_scorer is None:
        _authority_scorer = AuthorityScorer()
    return _authority_scorer


def analyze_authority(content: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
    """便捷函数：分析内容权威性"""
    return get_authority_scorer().analyze_authority(content, metadata)
