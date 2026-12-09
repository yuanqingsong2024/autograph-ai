"""
SEO 评分器

基于关键词密度、标题优化、内容结构评分。
原项目 content_analyzer.py 中 SEOScorer 的解耦版。
"""
from __future__ import annotations

from typing import Dict, List

from autograph_content_sdk.analyzers.content import ContentAnalyzer
from autograph_content_sdk.analyzers.chinese_text_stats import count_words_cn

__all__ = ["SEOScorer"]


class SEOScorer:
    """SEO 评分器"""

    def __init__(self) -> None:
        self.content_analyzer = ContentAnalyzer()

    def calculate_seo_score(
        self,
        content: str,
        title: str = "",
        keywords: List[str] = None,
    ) -> Dict:
        """计算 SEO 评分"""
        if not content or not content.strip():
            return {
                "overall_score": 0,
                "keyword_density": 0,
                "title_optimization": 0,
                "content_structure": 0,
                "details": {
                    "primary_keywords": [],
                    "keyword_count": 0,
                    "title_length": 0,
                    "meta_description": False,
                },
            }

        keywords = keywords or []
        word_stats = self.content_analyzer.count_words(content)

        keyword_density_score = self._calculate_keyword_density(content, keywords)
        title_score = self._calculate_title_optimization(title, keywords)
        structure_score = self._calculate_content_structure(content, word_stats)

        overall_score = (
            keyword_density_score * 0.4 + title_score * 0.3 + structure_score * 0.3
        )

        primary_keywords = self._extract_keywords(content, 5)

        # 权重算式随响应返回，前端可直接展示（验收：总分 = 页面列出的权重算式）
        weights = {"keyword_density": 0.4, "title_optimization": 0.3, "content_structure": 0.3}
        formula = (
            "overall_score = keyword_density * 0.4"
            " + title_optimization * 0.3"
            " + content_structure * 0.3"
        )
        return {
            "overall_score": round(overall_score, 1),
            "keyword_density": round(keyword_density_score, 1),
            "title_optimization": round(title_score, 1),
            "content_structure": round(structure_score, 1),
            # 口径标注：本分为 SEO 口径（区别于 GEO/综合评分口径），避免同页多分无解释
            "scoring_scope": "SEO",
            "weights": weights,
            "formula": formula,
            "details": {
                "primary_keywords": primary_keywords,
                "keyword_count": len(keywords),
                "title_length": len(title) if title else 0,
                "meta_description": len(content) >= 150,
            },
        }

    def _calculate_keyword_density(self, content: str, keywords: List[str]) -> float:
        if not keywords:
            return 50

        content_lower = content.lower()
        # 字符口径词数（中英混排），修复中文按空格分词=1词导致关键词密度失真
        total_words = count_words_cn(content)["total_words"]
        if total_words == 0:
            return 0

        densities = []
        for kw in keywords:
            count = content_lower.count(kw.lower())
            densities.append((count / total_words) * 100)

        avg = sum(densities) / len(densities) if densities else 0

        if 1 <= avg <= 3:
            return 100
        elif (0.5 <= avg < 1) or (3 < avg <= 5):
            return 80
        elif (0.1 <= avg < 0.5) or (5 < avg <= 8):
            return 60
        return 40

    def _calculate_title_optimization(self, title: str, keywords: List[str]) -> float:
        if not title or not title.strip():
            return 0

        score = 0
        tlen = len(title)

        if 10 <= tlen <= 60:
            score += 30
        elif (5 <= tlen < 10) or (60 < tlen <= 80):
            score += 20
        else:
            score += 10

        if keywords:
            title_lower = title.lower()
            kw_in_title = sum(1 for kw in keywords if kw.lower() in title_lower)
            ratio = kw_in_title / len(keywords)
            if ratio >= 0.5:
                score += 70
            elif ratio >= 0.3:
                score += 50
            elif ratio > 0:
                score += 30
            else:
                score += 10
        else:
            score += 35

        return min(score, 100)

    def _calculate_content_structure(self, content: str, word_stats: Dict) -> float:
        score = 0
        wc = word_stats["total_words"]

        if wc >= 300:
            score += 40
        elif wc >= 200:
            score += 30
        elif wc >= 100:
            score += 20
        else:
            score += 10

        if word_stats["paragraphs"] >= 3:
            score += 30
        elif word_stats["paragraphs"] == 2:
            score += 20
        else:
            score += 10

        heading_count = content.count("#") + content.count("##") + content.count("###")
        if heading_count >= 2:
            score += 30
        elif heading_count == 1:
            score += 20
        else:
            score += 10

        return min(score, 100)

    def _extract_keywords(self, content: str, limit: int = 5) -> List[str]:
        """提取关键词（优先用 jieba，不可用时回退到正则）"""
        try:
            import jieba

            words = jieba.lcut(content)
            stop_words = {
                "的", "了", "在", "是", "我", "有", "和", "就", "不", "人",
                "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去",
                "你", "会", "着", "没有", "看", "好", "自己", "这",
            }
            filtered = [
                w for w in words
                if len(w) >= 2 and w not in stop_words and not w.isdigit() and w.strip()
            ]
            freq: Dict[str, int] = {}
            for w in filtered:
                freq[w] = freq.get(w, 0) + 1
            sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
            return [w for w, _ in sorted_words[:limit]]
        except ImportError:
            import re

            words = re.findall(r"[\u4e00-\u9fff]{2,}", content)
            return list(set(words))[:limit]
