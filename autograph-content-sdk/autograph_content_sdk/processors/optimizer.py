"""
内容优化服务

整合 SEO、可读性、情感和敏感词分析，并提供 AI 驱动的内容优化。

原项目 backend/services/content_optimizer.py 的解耦版：
  - 去掉 SQLAlchemy / db_manager 依赖
  - 去掉 get_model_manager() 全局单例，改为构造注入
  - 历史记录改为可选回调
"""
from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union

from autograph_content_sdk.analyzers.readability import ReadabilityAnalyzer
from autograph_content_sdk.analyzers.seo import SEOAnalyzer
from autograph_content_sdk.analyzers.sentiment import SentimentAnalyzer
from autograph_content_sdk.analyzers.sensitive import SensitiveWordDetector
from autograph_content_sdk.protocols import AIAdapter, HistoryCallback, HistorySink

logger = logging.getLogger(__name__)

__all__ = ["ContentOptimizer"]

# history 参数接受三种形式：None / 回调函数 / HistorySink 对象
HistoryLike = Optional[Union[HistoryCallback, HistorySink]]


class ContentOptimizer:
    """内容优化服务（解耦版）"""

    #: 综合分权重（唯一口径：定义 / 实现 / 响应回传三处同源，B-S3-④）
    OVERALL_WEIGHTS = {"seo": 0.4, "readability": 0.3, "sensitive": 0.3}
    OVERALL_SCOPE = "CONTENT_OVERALL"
    OVERALL_FORMULA = (
        "综合分 = SEO分*0.4 + 可读性分*0.3 + 敏感词分*0.3"
        "（无敏感词记 100 分）"
    )
    SCORE_NOTE = (
        "综合分与 SEO 分口径不同：综合分衡量内容整体质量（SEO + 可读性 + 敏感词），"
        "SEO 分衡量搜索引擎优化度（标题 / 关键词 / 内容篇幅 / 结构 / 可读性）。"
        "两者不可直接比较，各自附 weights 与 formula。"
    )

    def __init__(
        self,
        ai_adapter: AIAdapter,
        *,
        seo_analyzer: Optional[SEOAnalyzer] = None,
        readability_analyzer: Optional[ReadabilityAnalyzer] = None,
        sentiment_analyzer: Optional[SentimentAnalyzer] = None,
        sensitive_detector: Optional[SensitiveWordDetector] = None,
        history: HistoryLike = None,
    ) -> None:
        """
        Args:
            ai_adapter: AI 适配器（注入，不依赖全局单例）
            seo_analyzer: SEO 分析器（可选，默认新建）
            readability_analyzer: 可读性分析器（可选）
            sentiment_analyzer: 情感分析器（可选）
            sensitive_detector: 敏感词检测器（可选）
            history: 历史记录处理器。可以是：
                - None: 不保存历史
                - 回调函数: async/同步函数，接收一个 dict
                - HistorySink 对象: 实现 .save(record) 方法
        """
        self.ai_adapter = ai_adapter
        self.seo_analyzer = seo_analyzer or SEOAnalyzer()
        self.readability_analyzer = readability_analyzer or ReadabilityAnalyzer()
        self.sentiment_analyzer = sentiment_analyzer or SentimentAnalyzer()
        self.sensitive_detector = sensitive_detector or SensitiveWordDetector()
        self.history = history

    async def analyze_content(
        self,
        content: str,
        title: str = "",
        keywords: Optional[List[str]] = None,
    ) -> Dict:
        """综合分析内容（不调用 AI，纯本地计算）"""
        seo_result = self.seo_analyzer.analyze(content, title, keywords or [])
        readability_result = self.readability_analyzer.analyze(content)
        sentiment_result = self.sentiment_analyzer.analyze(content)
        sensitive_result = self.sensitive_detector.detect(content)

        components = {
            "seo": seo_result["score"],
            "readability": readability_result["score"],
            "sensitive": 0 if sensitive_result["has_sensitive"] else 100,
        }
        overall_score = self._calculate_overall_score(components)

        suggestions = self._generate_comprehensive_suggestions({
            "seo": seo_result,
            "readability": readability_result,
            "sentiment": sentiment_result,
            "sensitive": sensitive_result,
        })

        return {
            "overall_score": overall_score,
            "overall_grade": self._get_grade(overall_score),
            # B-S3-④：综合分与 SEO 分各自回传口径，页面据此解释「75 C vs 39 F」
            "scoring": {
                "overall": {
                    "scope": self.OVERALL_SCOPE,
                    "weights": dict(self.OVERALL_WEIGHTS),
                    "formula": self.OVERALL_FORMULA,
                    "components": components,
                },
                "seo": seo_result.get("scoring"),
            },
            "score_note": self.SCORE_NOTE,
            "seo": seo_result,
            "readability": readability_result,
            "sentiment": sentiment_result,
            "sensitive": sensitive_result,
            "suggestions": suggestions,
            "summary": self._generate_summary(overall_score, suggestions),
        }

    async def optimize_content(
        self,
        content: str,
        optimization_type: str = "comprehensive",
        *,
        save_history: bool = True,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> Dict:
        """
        使用 AI 优化内容

        Args:
            content: 原始内容
            optimization_type: 优化类型 (seo / readability / comprehensive)
            save_history: 是否触发历史记录回调
            max_tokens: AI 生成最大 token
            temperature: AI 温度参数

        Returns:
            优化结果 dict
        """
        # 优化前分析
        before_analysis = await self.analyze_content(content)

        # 构建提示词
        if optimization_type == "seo":
            prompt = f"请优化以下内容的SEO效果，保持原意但提高搜索引擎友好度：\n\n{content}"
        elif optimization_type == "readability":
            prompt = f"请优化以下内容的可读性，使其更易理解：\n\n{content}"
        else:
            prompt = f"请全面优化以下内容，提高SEO效果和可读性：\n\n{content}"

        try:
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )

            optimized_content = result["content"]

            # 优化后分析
            after_analysis = await self.analyze_content(optimized_content)
            improvement = after_analysis["overall_score"] - before_analysis["overall_score"]

            record = {
                "success": True,
                "optimized_content": optimized_content,
                "original_content": content,
                "optimization_type": optimization_type,
                "tokens_used": result.get("tokens_used", 0),
                "model_used": result.get("model", "unknown"),
                "before_score": before_analysis["overall_score"],
                "after_score": after_analysis["overall_score"],
                "improvement": improvement,
                "cost": result.get("cost", 0.0),
            }

            # 触发历史记录回调（如果有）
            if save_history and self.history is not None:
                await self._save_history(record)

            return record

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_content": content,
            }

    async def _save_history(self, record: Dict) -> None:
        """触发历史记录回调（兼容函数和 HistorySink 对象）"""
        try:
            if callable(self.history) and not hasattr(self.history, "save"):
                # 是回调函数
                ret = self.history(record)
                if hasattr(ret, "__await__"):
                    await ret
            elif hasattr(self.history, "save"):
                # 是 HistorySink 对象
                await self.history.save(record)
        except Exception as e:
            logger.error("保存优化历史失败: %s", e)

    def _calculate_overall_score(self, scores: Dict) -> int:
        total = sum(
            scores[k] * w for k, w in self.OVERALL_WEIGHTS.items() if k in scores
        )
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

    def _generate_comprehensive_suggestions(self, analyses: Dict) -> List[Dict]:
        suggestions: List[Dict] = []

        if "seo" in analyses and analyses["seo"].get("suggestions"):
            suggestions.extend(analyses["seo"]["suggestions"])

        if "readability" in analyses:
            for issue in analyses["readability"].get("issues", []):
                suggestions.append({
                    "type": "readability",
                    "priority": "medium",
                    "message": issue,
                    "action": "优化可读性",
                })

        if "sentiment" in analyses:
            if analyses["sentiment"]["sentiment"] == "negative":
                suggestions.append({
                    "type": "sentiment",
                    "priority": "low",
                    "message": "内容情感偏负面，可能影响读者体验",
                    "action": "调整情感倾向",
                })

        if "sensitive" in analyses and analyses["sensitive"]["has_sensitive"]:
            suggestions.append({
                "type": "sensitive",
                "priority": "critical",
                "message": f'检测到{analyses["sensitive"]["count"]}个敏感词',
                "action": "立即处理敏感内容",
            })

        return suggestions

    def _generate_summary(self, score: int, suggestions: List[Dict]) -> str:
        grade = self._get_grade(score)
        critical_count = len([s for s in suggestions if s.get("priority") == "critical"])
        high_count = len([s for s in suggestions if s.get("priority") == "high"])

        if grade == "A":
            summary = f"内容质量优秀（{score}分），"
        elif grade == "B":
            summary = f"内容质量良好（{score}分），"
        elif grade == "C":
            summary = f"内容质量一般（{score}分），"
        else:
            summary = f"内容质量需要改进（{score}分），"

        if critical_count > 0:
            summary += f"发现{critical_count}个严重问题需要立即处理。"
        elif high_count > 0:
            summary += f"有{high_count}个重要问题建议优化。"
        else:
            summary += "整体表现不错。"

        return summary
