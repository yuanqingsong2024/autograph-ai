"""
内容时效性检测器

检测内容中数据的时效性状态，识别需要更新的数据点。

功能：
- 检测内容中的时间敏感数据
- 估算数据年龄
- 识别需要更新的内容点
- 生成更新建议

Reference:
- Content Freshness Guidelines
- AI Search Engine Timeliness Factors
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

__all__ = ["TimelinessChecker"]


class TimelinessChecker:
    """
    内容时效性检测器

    用于检测内容中数据的时效性状态，帮助用户识别需要更新的内容。

    用法示例：
    ```python
    checker = TimelinessChecker()
    result = checker.check_timeliness("内容文本...", content_type="tech")
    ```

    时间敏感度阈值（单位：年）：
    - news: 1年内
    - tech: 2年内
    - business: 3年内
    - general: 5年内
    """

    # 内容类型对应的时效阈值（年）
    SENSITIVITY_THRESHOLDS = {
        "news": 1,       # 新闻类
        "tech": 2,      # 技术类
        "business": 3,   # 商业类
        "general": 5,   # 一般类
        "academic": 3,   # 学术类
        "health": 2,     # 健康类
        "finance": 1,    # 金融类
    }

    # 时间敏感关键词
    TIME_SENSITIVE_KEYWORDS = [
        "最新", "最近", "当前", "今年", "去年", "明年",
        "日前", "近日", "时下", "今日", "目前",
        "趋势", "现状", "报告", "数据",
    ]

    def __init__(self):
        """初始化时效性检测器"""
        self.thresholds = self.SENSITIVITY_THRESHOLDS

    def check_timeliness(
        self,
        content: str,
        content_type: str = "general",
        current_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        检查内容时效性

        Args:
            content: 内容文本
            content_type: 内容类型 (news/tech/business/general/academic/health/finance)
            current_date: 当前日期，默认为今天

        Returns:
            {
                "status": str,              # fresh/aging/stale
                "score": int,              # 0-100
                "grade": str,
                "dated_references": [{
                    "text": str,
                    "date": str,
                    "age_years": float,
                    "issue_level": str,    # critical/warning/info
                    "position": int,
                }],
                "content_date": Optional[str],
                "last_update_indicator": Optional[str],
                "update_suggestions": List[Dict],
                "summary": str,
            }
        """
        if not content or not content.strip():
            return self._empty_result()

        # 获取当前日期
        if current_date:
            try:
                now = datetime.strptime(current_date, "%Y-%m-%d")
            except ValueError:
                now = datetime.now()
        else:
            now = datetime.now()

        # 获取阈值
        threshold = self.thresholds.get(content_type, 3)

        # 检测内容中的日期引用
        dated_references = self.detect_dated_data(content, now)

        # 检测内容发布日期
        content_date = self._detect_content_date(content, now)

        # 检测更新指示词
        update_indicator = self._detect_update_indicator(content)

        # 计算时效状态
        status, score = self._calculate_timeliness(
            dated_references, content_date, threshold, now
        )

        # 生成建议
        update_suggestions = self.suggest_update_points(
            dated_references, content_date, threshold
        )

        return {
            "status": status,
            "score": score,
            "grade": self._get_grade(score),
            "dated_references": dated_references,
            "content_date": content_date,
            "last_update_indicator": update_indicator,
            "threshold_years": threshold,
            "update_suggestions": update_suggestions,
            "summary": self._generate_summary(status, score, dated_references, threshold),
        }

    def detect_dated_data(
        self,
        content: str,
        reference_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        检测内容中的时间敏感数据

        Args:
            content: 内容文本
            reference_date: 参考日期（当前日期）

        Returns:
            [{
                "text": str,        # 包含日期的文本
                "date": str,        # 提取的日期字符串
                "year": Optional[int],
                "age_years": float,
                "issue_level": str,
                "position": int,
            }]
        """
        if reference_date is None:
            reference_date = datetime.now()

        dated_items = []

        # 日期模式
        date_patterns = [
            # 完整日期
            (r"(\d{4})年(\d{1,2})月(\d{1,2})日?", "full_date"),
            (r"(\d{4})-(\d{1,2})-(\d{1,2})", "iso_date"),
            (r"(\d{4})/(\d{1,2})/(\d{1,2})", "slash_date"),
            # 年月
            (r"(\d{4})年(\d{1,2})月", "year_month"),
            (r"(\d{4})-(\d{2})", "iso_year_month"),
            # 年份
            (r"(\d{4})年", "year_only"),
            # 英文日期
            (r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2}),?\s+(\d{4})", "eng_full"),
            (r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})", "eng_year_month"),
        ]

        for pattern, date_type in date_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                date_str = match.group(0)

                # 解析日期
                parsed_date = self._parse_date(match, date_type)
                if parsed_date is None:
                    continue

                # 计算年龄
                age_days = (reference_date - parsed_date).days
                age_years = age_days / 365.25

                # 跳过未来日期
                if age_years < 0:
                    continue

                # 确定问题级别
                if age_years > 5:
                    issue_level = "critical"  # 严重过期
                elif age_years > 3:
                    issue_level = "warning"    # 即将过期
                elif age_years > 2:
                    issue_level = "info"      # 需要注意
                else:
                    issue_level = "ok"       # 正常

                # 获取上下文
                start = max(0, match.start() - 20)
                end = min(len(content), match.end() + 40)
                context = content[start:end].strip()

                dated_items.append({
                    "text": context,
                    "date": date_str,
                    "year": parsed_date.year,
                    "month": parsed_date.month if hasattr(parsed_date, 'month') else None,
                    "age_years": round(age_years, 1),
                    "issue_level": issue_level,
                    "position": match.start(),
                })

        # 按年龄排序（最旧的在前）
        dated_items.sort(key=lambda x: x["age_years"], reverse=True)

        # 去重
        seen_dates = set()
        unique_items = []
        for item in dated_items:
            if item["date"] not in seen_dates:
                seen_dates.add(item["date"])
                unique_items.append(item)

        return unique_items

    def suggest_update_points(
        self,
        dated_references: List[Dict[str, Any]],
        content_date: Optional[str],
        threshold: float
    ) -> List[Dict[str, Any]]:
        """
        建议需要更新的数据点

        Args:
            dated_references: 过时的数据引用
            content_date: 内容发布日期
            threshold: 时效阈值（年）

        Returns:
            [{
                "text": str,
                "age_years": float,
                "priority": str,      # high/medium/low
                "reason": str,
                "suggestion": str,
            }]
        """
        suggestions = []

        # 分析过时数据
        for ref in dated_references:
            if ref["issue_level"] in ["critical", "warning"]:
                priority = "high" if ref["issue_level"] == "critical" else "medium"

                suggestions.append({
                    "text": ref["text"][:50] + "..." if len(ref["text"]) > 50 else ref["text"],
                    "age_years": ref["age_years"],
                    "priority": priority,
                    "reason": f"数据发布于 {ref['year']} 年，距今 {ref['age_years']:.1f} 年",
                    "suggestion": f"建议更新为最新数据或标注数据时效性",
                })

        # 内容整体过旧建议
        if dated_references:
            oldest = dated_references[0]
            if oldest["age_years"] > threshold:
                suggestions.append({
                    "text": "整体内容",
                    "age_years": oldest["age_years"],
                    "priority": "high",
                    "reason": f"内容中最旧数据距今 {oldest['age_years']:.1f} 年，超过阈值 {threshold} 年",
                    "suggestion": "建议进行全面更新，刷新所有数据和案例",
                })

        # 无日期引用建议
        if not dated_references and not content_date:
            suggestions.append({
                "text": "全文",
                "age_years": 0,
                "priority": "low",
                "reason": "内容中未发现明确的日期引用",
                "suggestion": "建议添加数据发布时间，标注数据时效性",
            })

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 2))

        return suggestions[:10]  # 最多返回10条

    def estimate_data_age(self, date_str: str, current_date: Optional[str] = None) -> float:
        """
        估算数据年龄（年）

        Args:
            date_str: 日期字符串
            current_date: 当前日期

        Returns:
            年龄（年）
        """
        if current_date:
            try:
                now = datetime.strptime(current_date, "%Y-%m-%d")
            except ValueError:
                now = datetime.now()
        else:
            now = datetime.now()

        # 解析日期
        parsed_date = self._parse_date_string(date_str)
        if parsed_date is None:
            return 0.0

        # 计算年龄
        age_days = (now - parsed_date).days
        return age_days / 365.25

    def _parse_date(self, match: re.Match, date_type: str) -> Optional[datetime]:
        """解析正则匹配结果为日期"""
        try:
            if date_type == "full_date":
                year = int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3)) if match.lastindex >= 3 else 1
                return datetime(year, month, day)

            elif date_type == "year_month":
                year = int(match.group(1))
                month = int(match.group(2))
                return datetime(year, month, 1)

            elif date_type == "year_only":
                year = int(match.group(1))
                return datetime(year, 1, 1)

            elif date_type in ["iso_date", "slash_date"]:
                year = int(match.group(1))
                month = int(match.group(2))
                day = int(match.group(3))
                return datetime(year, month, day)

            elif date_type == "iso_year_month":
                year = int(match.group(1))
                month = int(match.group(2))
                return datetime(year, month, 1)

            elif date_type == "eng_full":
                month_str = match.group(1)
                year = int(match.group(3))
                month = self._month_to_number(month_str)
                return datetime(year, month, 1)

            elif date_type == "eng_year_month":
                month_str = match.group(1)
                year = int(match.group(2))
                month = self._month_to_number(month_str)
                return datetime(year, month, 1)

        except (ValueError, TypeError):
            pass

        return None

    def _parse_date_string(self, date_str: str) -> Optional[datetime]:
        """解析日期字符串"""
        # 尝试各种格式
        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y年%m月%d日",
            "%Y年%m月",
            "%Y年",
            "%b %d, %Y",
            "%B %Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        return None

    def _month_to_number(self, month_str: str) -> int:
        """将英文月份转换为数字"""
        months = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4,
            "may": 5, "jun": 6, "jul": 7, "aug": 8,
            "sep": 9, "oct": 10, "nov": 11, "dec": 12,
            "january": 1, "february": 2, "march": 3, "april": 4,
            "may": 5, "june": 6, "july": 7, "august": 8,
            "september": 9, "october": 10, "november": 11, "december": 12,
        }
        return months.get(month_str.lower()[:3], 1)

    def _detect_content_date(self, content: str, now: datetime) -> Optional[str]:
        """检测内容发布日期"""
        # 常见发布日期模式
        patterns = [
            r"发布于[：:]?\s*(\d{4})年(\d{1,2})月(\d{1,2})日?",
            r"发表于[：:]?\s*(\d{4})年(\d{1,2})月(\d{1,2})日?",
            r"(\d{4})-(\d{2})-(\d{2})",  # ISO格式
            r"(\d{4})/(\d{2})/(\d{2})",
        ]

        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                try:
                    parsed = self._parse_date(match, "iso_date")
                    if parsed and parsed <= now:
                        return parsed.strftime("%Y-%m-%d")
                except:
                    continue

        return None

    def _detect_update_indicator(self, content: str) -> Optional[str]:
        """检测更新指示词"""
        patterns = [
            (r"最后更新[：:]?\s*[^\n]{2,20}", "update_date"),
            (r"更新于[：:]?\s*[^\n]{2,20}", "update_date"),
            (r"更新时间[：:]?\s*[^\n]{2,20}", "update_date"),
            (r"last updated[：:]\s*[^\n]{2,20}", "update_date"),
            (r"updated on[：:]\s*[^\n]{2,20}", "update_date"),
        ]

        for pattern, indicator_type in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(0)[:50]

        return None

    def _calculate_timeliness(
        self,
        dated_references: List[Dict[str, Any]],
        content_date: Optional[str],
        threshold: float,
        now: datetime
    ) -> Tuple[str, int]:
        """计算时效性状态和得分"""
        if not dated_references and not content_date:
            return "unknown", 50  # 无法判断

        # 计算平均数据年龄
        if dated_references:
            avg_age = sum(d["age_years"] for d in dated_references) / len(dated_references)
        else:
            avg_age = 0

        # 确定状态
        if avg_age <= threshold * 0.5:
            status = "fresh"
            base_score = 100
        elif avg_age <= threshold:
            status = "fresh"
            base_score = 80
        elif avg_age <= threshold * 1.5:
            status = "aging"
            base_score = 60
        else:
            status = "stale"
            base_score = 30

        # 严重过期数据惩罚
        critical_count = sum(1 for d in dated_references if d["issue_level"] == "critical")
        if critical_count > 0:
            base_score -= critical_count * 10

        # 有更新指示词加成
        if content_date or dated_references:
            base_score = min(100, base_score + 5)

        return status, max(0, min(100, base_score))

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
            "status": "unknown",
            "score": 0,
            "grade": "F",
            "dated_references": [],
            "content_date": None,
            "last_update_indicator": None,
            "threshold_years": 3,
            "update_suggestions": [],
            "summary": "内容为空，无法评估时效性",
        }

    def _generate_summary(
        self,
        status: str,
        score: int,
        dated_references: List[Dict[str, Any]],
        threshold: float
    ) -> str:
        """生成评估总结"""
        if status == "fresh":
            summary = f"内容时效性良好，数据均在{threshold:.0f}年阈值内。"
        elif status == "aging":
            summary = f"内容时效性一般，部分数据接近{threshold:.0f}年阈值。"
        elif status == "stale":
            summary = f"内容时效性较差，存在超过{threshold:.0f}年的数据。"
        else:
            summary = "无法判断内容时效性，建议添加发布日期。"

        if dated_references:
            oldest = dated_references[0]
            summary += f" 最旧数据发布于 {oldest['year']} 年，距今 {oldest['age_years']:.1f} 年。"

        return summary


# ============================================================================
# 模块级便捷函数
# ============================================================================

_checker: Optional[TimelinessChecker] = None


def get_timeliness_checker() -> TimelinessChecker:
    """获取时效性检测器单例"""
    global _checker
    if _checker is None:
        _checker = TimelinessChecker()
    return _checker


def check_timeliness(content: str, **kwargs) -> Dict[str, Any]:
    """便捷函数：检查内容时效性"""
    return get_timeliness_checker().check_timeliness(content, **kwargs)
