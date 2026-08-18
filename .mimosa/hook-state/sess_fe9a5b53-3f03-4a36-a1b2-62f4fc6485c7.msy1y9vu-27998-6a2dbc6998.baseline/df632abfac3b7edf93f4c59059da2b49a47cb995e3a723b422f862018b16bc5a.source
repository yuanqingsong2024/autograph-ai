"""
语义关键词分析器

分析内容中语义相关关键词的覆盖情况，帮助内容更好地被 AI 理解和引用。

功能：
- 提取语义相关关键词
- 计算语义覆盖度
- 识别语义空白
- 生成关键词优化建议

Reference:
- Semantic SEO Best Practices
- AI Search Keyword Intent Analysis
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = ["SemanticKeywordAnalyzer"]


class SemanticKeywordAnalyzer:
    """
    语义关键词分析器

    用于分析内容中语义相关关键词的覆盖情况。

    用法示例：
    ```python
    analyzer = SemanticKeywordAnalyzer()
    result = analyzer.analyze_semantic_coverage(
        content="内容文本...",
        seed_keyword="SEO"
    )
    ```

    功能：
    - 提取语义相关关键词
    - 计算语义覆盖度
    - 识别语义空白
    - 检测关键词堆砌
    - 生成优化建议
    """

    # 预定义语义关系网络
    SEMANTIC_NETWORK = {
        # SEO 相关
        "SEO": {
            "exact": ["SEO", "搜索引擎优化", "搜索排名", "网站优化"],
            "synonyms": ["搜索引擎营销", "SEM", "网站推广"],
            "related": ["关键词优化", "外链建设", "内链策略", "技术SEO", "页面SEO"],
            "tools": ["Google Search Console", "Ahrefs", "SEMrush", "Moz"],
        },
        # GEO 相关
        "GEO": {
            "exact": ["GEO", "生成式引擎优化", "AI搜索优化", "AI引用优化"],
            "synonyms": ["人工智能搜索优化", "AI引用优化"],
            "related": ["AI引用优化", "语义搜索", "实体识别", "内容权威性"],
            "platforms": ["ChatGPT", "Claude", "Gemini", "Perplexity"],
        },
        # 内容营销
        "内容营销": {
            "exact": ["内容营销", "内容运营", "内容策略"],
            "synonyms": ["内容创作", "内容分发"],
            "related": ["内容规划", "内容日历", "用户参与", "内容变现"],
            "formats": ["文章", "视频", "图文", "直播", "播客"],
        },
        # 数据分析
        "数据分析": {
            "exact": ["数据分析", "数据挖掘"],
            "synonyms": ["商业智能", "BI", "数据科学"],
            "related": ["数据可视化", "A/B测试", "用户画像", "指标体系"],
            "tools": ["Python", "SQL", "Tableau", "Power BI"],
        },
        # AI/机器学习
        "AI": {
            "exact": ["AI", "人工智能", "机器智能"],
            "synonyms": ["Artificial Intelligence"],
            "related": ["机器学习", "深度学习", "神经网络", "自然语言处理"],
            "applications": ["计算机视觉", "语音识别", "知识图谱", "推荐系统"],
        },
    }

    # 关键词密度推荐范围
    DENSITY_RECOMMENDATIONS = {
        "title": (0.3, 0.5),      # 标题中关键词密度 30%-50%
        "first_paragraph": (0.02, 0.05),  # 首段密度 2%-5%
        "body": (0.01, 0.03),      # 正文密度 1%-3%
        "meta_description": (0.1, 0.2),  # meta 描述密度 10%-20%
    }

    def __init__(self):
        """初始化语义关键词分析器"""
        self.semantic_network = self.SEMANTIC_NETWORK

    def analyze_semantic_coverage(
        self,
        content: str,
        seed_keyword: str,
        target_platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        分析语义关键词覆盖度

        Args:
            content: 内容文本
            seed_keyword: 种子关键词
            target_platform: 目标平台

        Returns:
            {
                "seed_keyword": str,
                "semantic_coverage": float,    # 0.0-1.0
                "overall_score": int,          # 0-100
                "keyword_variations": [{
                    "keyword": str,
                    "type": str,       # exact/semantic/variation
                    "frequency": int,
                    "positions": List[int],
                    "density": float,
                }],
                "semantic_gaps": List[str],    # 缺失的语义关键词
                "over_optimization_risks": List[Dict],
                "suggestions": List[Dict],
                "summary": str,
            }
        """
        if not content or not seed_keyword:
            return self._empty_result()

        # 获取语义扩展词
        expanded_terms = self._expand_semantic_keywords(seed_keyword)

        # 提取关键词变体
        variations = self._extract_keyword_variations(content, expanded_terms)

        # 计算覆盖度
        coverage = self._calculate_coverage(variations, expanded_terms)

        # 识别语义空白
        gaps = self._identify_semantic_gaps(variations, expanded_terms)

        # 检测过度优化风险
        over_optimization = self._detect_over_optimization(content, seed_keyword, variations)

        # 计算综合得分
        overall_score = self._calculate_overall_score(coverage, gaps, over_optimization)

        # 生成建议
        suggestions = self._generate_suggestions(
            seed_keyword, variations, gaps, over_optimization
        )

        return {
            "seed_keyword": seed_keyword,
            "semantic_coverage": round(coverage, 3),
            "overall_score": overall_score,
            "keyword_variations": variations,
            "semantic_gaps": gaps,
            "over_optimization_risks": over_optimization,
            "suggestions": suggestions,
            "summary": self._generate_summary(
                seed_keyword, coverage, gaps, over_optimization
            ),
        }

    def extract_semantic_keywords(
        self,
        content: str,
        seed_keyword: str,
        top_n: int = 20
    ) -> List[Dict[str, Any]]:
        """
        提取语义相关关键词

        Args:
            content: 内容文本
            seed_keyword: 种子关键词
            top_n: 返回数量

        Returns:
            [{
                "keyword": str,
                "type": str,
                "frequency": int,
                "positions": List[int],
                "relevance": float,
            }]
        """
        # 获取语义扩展
        expanded_terms = self._expand_semantic_keywords(seed_keyword)

        # 提取变体
        variations = self._extract_keyword_variations(content, expanded_terms)

        # 计算相关性
        for v in variations:
            # 基于类型和频率计算相关性
            type_weights = {"exact": 1.0, "semantic": 0.8, "variation": 0.6}
            v["relevance"] = type_weights.get(v["type"], 0.5) * min(v["frequency"] / 5, 1)

        # 排序
        variations.sort(key=lambda x: x["relevance"], reverse=True)

        return variations[:top_n]

    def _expand_semantic_keywords(self, seed_keyword: str) -> Dict[str, List[str]]:
        """
        扩展语义关键词

        Args:
            seed_keyword: 种子关键词

        Returns:
            {
                "exact": [],
                "synonyms": [],
                "related": [],
                "all": [],
            }
        """
        # 在预定义网络中查找
        for key, network in self.semantic_network.items():
            if seed_keyword in key or key in seed_keyword:
                return {
                    "exact": network.get("exact", []),
                    "synonyms": network.get("synonyms", []),
                    "related": network.get("related", []),
                    "all": (
                        network.get("exact", []) +
                        network.get("synonyms", []) +
                        network.get("related", [])
                    ),
                }

        # 未找到时，基于关键词生成近似词
        all_terms = [seed_keyword]
        # 添加常见的相关词缀
        suffixes = ["优化", "方法", "策略", "技巧", "指南", "教程"]
        for suffix in suffixes:
            if suffix not in seed_keyword:
                all_terms.append(seed_keyword + suffix)
                all_terms.append(f"如何{suffix}{seed_keyword}")

        return {
            "exact": [seed_keyword],
            "synonyms": [],
            "related": all_terms[1:],
            "all": all_terms,
        }

    def _extract_keyword_variations(
        self,
        content: str,
        expanded_terms: Dict[str, List[str]]
    ) -> List[Dict[str, Any]]:
        """提取关键词变体"""
        variations = []
        all_terms = expanded_terms.get("all", [])

        for term in all_terms:
            # 统计出现次数和位置
            positions = [m.start() for m in re.finditer(re.escape(term), content)]

            if positions:
                # 确定类型
                if term in expanded_terms.get("exact", []):
                    kw_type = "exact"
                elif term in expanded_terms.get("synonyms", []):
                    kw_type = "semantic"
                else:
                    kw_type = "variation"

                # 计算密度
                density = len(term) * len(positions) / max(len(content), 1)

                variations.append({
                    "keyword": term,
                    "type": kw_type,
                    "frequency": len(positions),
                    "positions": positions,
                    "density": round(density, 5),
                })

        return variations

    def _identify_semantic_gaps(
        self,
        variations: List[Dict[str, Any]],
        expanded_terms: Dict[str, List[str]]
    ) -> List[str]:
        """识别语义空白"""
        covered = {v["keyword"] for v in variations}
        all_terms = set(expanded_terms.get("all", []))

        # 计算缺失的关键词
        gaps = []
        for term in all_terms:
            if term not in covered:
                # 确定缺失的关键词类型
                if term in expanded_terms.get("exact", []):
                    gaps.append(term)
                elif term in expanded_terms.get("synonyms", []):
                    gaps.append(term)

        return gaps[:10]  # 最多返回10个

    def _calculate_coverage(
        self,
        variations: List[Dict[str, Any]],
        expanded_terms: Dict[str, List[str]]
    ) -> float:
        """计算语义覆盖度"""
        if not expanded_terms.get("all"):
            return 0.0

        all_terms = set(expanded_terms.get("all", []))
        covered = {v["keyword"] for v in variations}

        if not all_terms:
            return 0.0

        return len(covered & all_terms) / len(all_terms)

    def _detect_over_optimization(
        self,
        content: str,
        seed_keyword: str,
        variations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """检测过度优化风险"""
        risks = []

        # 1. 关键词密度过高
        total_freq = sum(v["frequency"] for v in variations)
        density = total_freq * len(seed_keyword) / max(len(content), 1)

        if density > 0.05:  # 超过 5%
            risks.append({
                "type": "over_density",
                "level": "high" if density > 0.08 else "medium",
                "keyword": seed_keyword,
                "density": round(density, 4),
                "threshold": 0.05,
                "message": f"关键词密度过高（{density:.2%}），可能被搜索引擎视为堆砌",
            })

        # 2. 关键词堆砌检测（连续出现）
        consecutive = self._check_consecutive_keywords(content, seed_keyword)
        if consecutive > 3:
            risks.append({
                "type": "consecutive_keywords",
                "level": "high",
                "keyword": seed_keyword,
                "consecutive_count": consecutive,
                "threshold": 3,
                "message": f"关键词连续出现 {consecutive} 次，建议分散布局",
            })

        # 3. 标题关键词密度
        title_match = re.search(r"^#?\s*(.{0,60})", content, re.MULTILINE)
        if title_match:
            title = title_match.group(1)
            title_density = title.count(seed_keyword) / max(len(title), 1)
            if title_density > 0.1:
                risks.append({
                    "type": "title_stuffing",
                    "level": "medium",
                    "keyword": seed_keyword,
                    "density": round(title_density, 4),
                    "threshold": 0.1,
                    "message": "标题中关键词密度过高",
                })

        return risks

    def _check_consecutive_keywords(self, content: str, keyword: str) -> int:
        """检查连续出现的关键词次数"""
        pattern = rf"{re.escape(keyword)}[\s,，、]+"
        matches = list(re.finditer(pattern, content))

        if not matches:
            return 0

        max_consecutive = 1
        current_consecutive = 1

        for i in range(1, len(matches)):
            gap = matches[i].start() - matches[i-1].end()
            if gap < 50:  # 50字符内算连续
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 1

        return max_consecutive

    def _calculate_overall_score(
        self,
        coverage: float,
        gaps: List[str],
        over_optimization: List[Dict[str, Any]]
    ) -> int:
        """计算综合得分"""
        # 基础分（覆盖度）
        base_score = coverage * 70

        # 覆盖率加成
        if len(gaps) == 0:
            base_score += 20
        elif len(gaps) <= 2:
            base_score += 10

        # 过度优化惩罚
        high_risk_count = sum(1 for r in over_optimization if r.get("level") == "high")
        base_score -= high_risk_count * 15

        return max(0, min(100, int(base_score)))

    def _generate_suggestions(
        self,
        seed_keyword: str,
        variations: List[Dict[str, Any]],
        gaps: List[str],
        over_optimization: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """生成优化建议"""
        suggestions = []

        # 覆盖度建议
        if len(gaps) > 0:
            suggestions.append({
                "type": "coverage",
                "priority": "high",
                "title": "补充语义关键词",
                "action": f"建议在内容中增加以下关键词：{', '.join(gaps[:3])}",
                "example": f"除了「{seed_keyword}」，可以添加相关概念「{gaps[0] if gaps else seed_keyword}」",
                "impact": "语义关键词覆盖能提升内容在AI搜索中的表现",
            })

        # 密度建议
        total_freq = sum(v["frequency"] for v in variations)
        if total_freq == 0:
            suggestions.append({
                "type": "keyword_missing",
                "priority": "high",
                "title": "增加种子关键词",
                "action": f"在内容中至少出现 3-5 次「{seed_keyword}」",
                "example": f"建议在首段、正文和结尾各出现一次「{seed_keyword}」",
                "impact": "种子关键词是AI理解内容主题的基础",
            })

        # 过度优化建议
        for risk in over_optimization:
            if risk["type"] == "over_density":
                suggestions.append({
                    "type": "over_optimization",
                    "priority": "medium",
                    "title": "降低关键词密度",
                    "action": "减少关键词重复，使用同义词替换",
                    "example": f"将部分「{seed_keyword}」替换为「{seed_keyword}的方法」等变体",
                    "impact": "避免被视为关键词堆砌",
                })
            elif risk["type"] == "consecutive_keywords":
                suggestions.append({
                    "type": "over_optimization",
                    "priority": "medium",
                    "title": "分散关键词布局",
                    "action": "在关键词之间插入其他内容",
                    "example": "使用同位语、连接词等间隔",
                    "impact": "提升内容自然度",
                })

        # 变体使用建议
        if not any(v["type"] == "semantic" for v in variations):
            suggestions.append({
                "type": "semantic_variety",
                "priority": "low",
                "title": "增加语义变体",
                "action": "使用同义词和相关概念丰富表达",
                "example": "SEO → 搜索引擎优化 → 搜索排名技巧",
                "impact": "语义多样性提升内容深度",
            })

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 2))

        return suggestions[:8]  # 最多返回8条

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "seed_keyword": "",
            "semantic_coverage": 0.0,
            "overall_score": 0,
            "keyword_variations": [],
            "semantic_gaps": [],
            "over_optimization_risks": [],
            "suggestions": [],
            "summary": "未提供内容或种子关键词",
        }

    def _generate_summary(
        self,
        seed_keyword: str,
        coverage: float,
        gaps: List[str],
        over_optimization: List[Dict[str, Any]]
    ) -> str:
        """生成总结"""
        if coverage >= 0.8:
            summary = f"「{seed_keyword}」语义覆盖度优秀。"
        elif coverage >= 0.5:
            summary = f"「{seed_keyword}」语义覆盖度良好，但仍有优化空间。"
        elif coverage >= 0.3:
            summary = f"「{seed_keyword}」语义覆盖度一般，建议补充相关关键词。"
        else:
            summary = f"「{seed_keyword}」语义覆盖度较低，需要大幅增加相关内容。"

        if gaps:
            summary += f" 建议增加：{', '.join(gaps[:2])}。"

        high_risk = [r for r in over_optimization if r.get("level") == "high"]
        if high_risk:
            summary += f" 注意：存在 {len(high_risk)} 项过度优化风险。"

        return summary


# ============================================================================
# 模块级便捷函数
# ============================================================================

_analyzer: Optional[SemanticKeywordAnalyzer] = None


def get_semantic_keyword_analyzer() -> SemanticKeywordAnalyzer:
    """获取语义关键词分析器单例"""
    global _analyzer
    if _analyzer is None:
        _analyzer = SemanticKeywordAnalyzer()
    return _analyzer


def analyze_semantic_keywords(content: str, seed_keyword: str, **kwargs) -> Dict[str, Any]:
    """便捷函数：分析语义关键词覆盖度"""
    return get_semantic_keyword_analyzer().analyze_semantic_coverage(
        content, seed_keyword, **kwargs
    )
