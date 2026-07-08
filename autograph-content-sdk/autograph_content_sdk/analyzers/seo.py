"""
SEO 分析引擎

原项目 backend/services/seo_analyzer.py 的解耦版。
零外部依赖（仅用标准库 re）。
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

__all__ = ["SEOAnalyzer"]


class SEOAnalyzer:
    """SEO 分析器"""

    TITLE_MIN_LENGTH = 30
    TITLE_MAX_LENGTH = 60
    DESCRIPTION_MIN_LENGTH = 120
    DESCRIPTION_MAX_LENGTH = 160
    KEYWORD_DENSITY_MIN = 0.5
    KEYWORD_DENSITY_MAX = 2.5
    HEADING_MIN_COUNT = 2
    IMAGE_ALT_REQUIRED = True
    INTERNAL_LINKS_MIN = 2
    EXTERNAL_LINKS_MIN = 1

    def analyze(
        self,
        content: str,
        title: str = "",
        keywords: Optional[List[str]] = None,
    ) -> Dict:
        """综合 SEO 分析"""
        if keywords is None:
            keywords = []

        title_analysis = self._analyze_title(title)
        keyword_analysis = self._analyze_keywords(content, keywords)
        content_analysis = self._analyze_content(content)
        structure_analysis = self._analyze_structure(content)
        readability_score = self._calculate_readability(content)

        total_score = self._calculate_total_score({
            "title": title_analysis,
            "keywords": keyword_analysis,
            "content": content_analysis,
            "structure": structure_analysis,
            "readability": readability_score,
        })

        suggestions = self._generate_suggestions({
            "title": title_analysis,
            "keywords": keyword_analysis,
            "content": content_analysis,
            "structure": structure_analysis,
        })

        return {
            "score": total_score,
            "grade": self._get_grade(total_score),
            "title": title_analysis,
            "keywords": keyword_analysis,
            "content": content_analysis,
            "structure": structure_analysis,
            "readability": readability_score,
            "suggestions": suggestions,
        }

    def _analyze_title(self, title: str) -> Dict:
        length = len(title)
        score = 0
        issues: List[str] = []

        if length == 0:
            issues.append("缺少标题")
        elif length < self.TITLE_MIN_LENGTH:
            issues.append(f"标题过短（{length}字符），建议至少{self.TITLE_MIN_LENGTH}字符")
            score = 50
        elif length > self.TITLE_MAX_LENGTH:
            issues.append(f"标题过长（{length}字符），建议不超过{self.TITLE_MAX_LENGTH}字符")
            score = 70
        else:
            score = 100

        return {
            "length": length,
            "score": score,
            "optimal_range": f"{self.TITLE_MIN_LENGTH}-{self.TITLE_MAX_LENGTH}",
            "issues": issues,
        }

    def _analyze_keywords(self, content: str, keywords: List[str]) -> Dict:
        if not keywords:
            return {"density": {}, "score": 50, "issues": ["未设置关键词"]}

        content_lower = content.lower()
        word_count = len(content.split())
        density: Dict[str, Dict] = {}
        issues: List[str] = []
        total_score = 0

        for keyword in keywords:
            count = content_lower.count(keyword.lower())
            kw_density = (count / word_count * 100) if word_count > 0 else 0
            density[keyword] = {"count": count, "density": round(kw_density, 2)}

            if count == 0:
                issues.append(f"关键词 '{keyword}' 未出现")
                total_score += 0
            elif kw_density < self.KEYWORD_DENSITY_MIN:
                issues.append(f"关键词 '{keyword}' 密度过低（{kw_density:.2f}%）")
                total_score += 50
            elif kw_density > self.KEYWORD_DENSITY_MAX:
                issues.append(f"关键词 '{keyword}' 密度过高（{kw_density:.2f}%），可能被视为关键词堆砌")
                total_score += 60
            else:
                total_score += 100

        avg_score = total_score / len(keywords) if keywords else 0
        return {
            "density": density,
            "score": int(avg_score),
            "optimal_range": f"{self.KEYWORD_DENSITY_MIN}-{self.KEYWORD_DENSITY_MAX}%",
            "issues": issues,
        }

    def _analyze_content(self, content: str) -> Dict:
        word_count = len(content.split())
        char_count = len(content)
        paragraph_count = len([p for p in content.split("\n\n") if p.strip()])

        score = 0
        issues: List[str] = []

        if word_count < 300:
            issues.append(f"内容过短（{word_count}字），建议至少300字")
            score = 50
        elif word_count < 500:
            score = 70
        elif word_count < 1000:
            score = 85
        else:
            score = 100

        if paragraph_count < 3:
            issues.append("段落过少，建议分段以提高可读性")
            score = min(score, 80)

        return {
            "word_count": word_count,
            "char_count": char_count,
            "paragraph_count": paragraph_count,
            "score": score,
            "issues": issues,
        }

    def _analyze_structure(self, content: str) -> Dict:
        h1_count = len(re.findall(r"^# .+", content, re.MULTILINE))
        h2_count = len(re.findall(r"^## .+", content, re.MULTILINE))
        h3_count = len(re.findall(r"^### .+", content, re.MULTILINE))
        list_count = len(re.findall(r"^\s*[-*+]\s+.+", content, re.MULTILINE))
        link_count = len(re.findall(r"\[.+?\]\(.+?\)", content))
        image_count = len(re.findall(r"!\[.*?\]\(.+?\)", content))

        score = 100
        issues: List[str] = []

        if h1_count == 0:
            issues.append("缺少主标题（H1）")
            score -= 20
        elif h1_count > 1:
            issues.append("主标题（H1）过多，建议只使用一个")
            score -= 10

        if h2_count < self.HEADING_MIN_COUNT:
            issues.append(f"子标题过少（{h2_count}个），建议至少{self.HEADING_MIN_COUNT}个")
            score -= 15

        if list_count == 0:
            issues.append("建议使用列表来组织信息")
            score -= 10

        if link_count < self.INTERNAL_LINKS_MIN:
            issues.append(f"链接过少（{link_count}个），建议添加相关链接")
            score -= 10

        if image_count == 0:
            issues.append("建议添加图片以增强内容吸引力")
            score -= 10

        return {
            "headings": {"h1": h1_count, "h2": h2_count, "h3": h3_count},
            "lists": list_count,
            "links": link_count,
            "images": image_count,
            "score": max(0, score),
            "issues": issues,
        }

    def _calculate_readability(self, content: str) -> Dict:
        sentences = [s.strip() for s in re.split(r"[。！？.!?]", content) if s.strip()]
        words = content.split()

        if not sentences or not words:
            return {"score": 0, "level": "unknown", "avg_sentence_length": 0}

        avg_len = len(words) / len(sentences)
        if avg_len < 15:
            score, level = 100, "easy"
        elif avg_len < 20:
            score, level = 85, "moderate"
        elif avg_len < 25:
            score, level = 70, "moderate_hard"
        else:
            score, level = 50, "hard"

        return {
            "score": score,
            "level": level,
            "avg_sentence_length": round(avg_len, 1),
            "sentence_count": len(sentences),
        }

    def _calculate_total_score(self, analyses: Dict) -> int:
        weights = {
            "title": 0.2,
            "keywords": 0.25,
            "content": 0.25,
            "structure": 0.2,
            "readability": 0.1,
        }
        total = 0
        for key, weight in weights.items():
            if key in analyses:
                total += analyses[key].get("score", 0) * weight
        return int(total)

    def _get_grade(self, score: int) -> str:
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        return "F"

    def _generate_suggestions(self, analyses: Dict) -> List[Dict]:
        suggestions: List[Dict] = []

        if analyses["title"]["score"] < 100:
            for issue in analyses["title"]["issues"]:
                suggestions.append({
                    "type": "title",
                    "priority": "high",
                    "message": issue,
                    "action": "优化标题长度",
                })

        if analyses["keywords"]["score"] < 80:
            for issue in analyses["keywords"]["issues"]:
                suggestions.append({
                    "type": "keywords",
                    "priority": "high",
                    "message": issue,
                    "action": "调整关键词使用",
                })

        if analyses["content"]["score"] < 80:
            for issue in analyses["content"]["issues"]:
                suggestions.append({
                    "type": "content",
                    "priority": "medium",
                    "message": issue,
                    "action": "扩充内容",
                })

        if analyses["structure"]["score"] < 80:
            for issue in analyses["structure"]["issues"]:
                suggestions.append({
                    "type": "structure",
                    "priority": "medium",
                    "message": issue,
                    "action": "优化内容结构",
                })

        return suggestions


# 兼容原项目全局单例写法
_seo_analyzer: Optional[SEOAnalyzer] = None


def get_seo_analyzer() -> SEOAnalyzer:
    """获取 SEO 分析器实例（每次返回新实例，无全局状态污染）"""
    return SEOAnalyzer()
