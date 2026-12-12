"""
GEO 优化器

基于 GEO 分析结果的智能优化建议生成器。
支持 AI 适配器注入，可生成优化后的内容。

内置集成的增强分析器（延迟加载）：
- EEATAnalyzer: E-E-A-T 评估（Experience/Expertise/Authoritativeness/Trustworthiness）
- SchemaGenerator: Schema.org JSON-LD 结构化数据生成
- TopicClusterAnalyzer: 主题集群与语义覆盖度分析
- AuthorityScorer: 权威性来源评分
- TimelinessChecker: 内容时效性检测
- SemanticKeywordAnalyzer: 语义关键词扩展分析
- MultimediaAdapter: 多媒体适配分析（图片 Alt / 视频结构）
- CompetitorGEOAnalyzer: 竞品 GEO 对比分析
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Awaitable

from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
from autograph_content_sdk.analyzers.cross_platform_sim import CrossPlatformSimulator

# GEO 增强分析器（延迟导入，避免循环依赖）
_ANALYZER_NAMES = [
    "EEATAnalyzer",
    "SchemaGenerator",
    "TopicClusterAnalyzer",
    "AuthorityScorer",
    "TimelinessChecker",
    "SemanticKeywordAnalyzer",
    "MultimediaAdapter",
    "CompetitorGEOAnalyzer",
]

__all__ = ["GEOOptimizer"]


class GEOOptimizer:
    """
    GEO 优化器

    基于 GEO 分析结果，自动生成优化建议和优化后的内容。

    用法示例：
    ```python
    # 纯分析模式（无需 AI）
    optimizer = GEOOptimizer()
    result = optimizer.optimize(content, title="标题")

    # AI 优化模式
    optimizer = GEOOptimizer(ai_adapter=my_adapter)
    result = await optimizer.optimize_with_ai(content)
    ```
    """

    def __init__(
        self,
        ai_adapter: Optional[Any] = None,
        history_callback: Optional[Callable[[Dict], Optional[Awaitable[None]]]] = None,
        enable_enhancement: bool = True,
    ):
        """
        初始化 GEO 优化器

        Args:
            ai_adapter: AI 适配器（可选，用于 AI 优化模式）
            history_callback: 历史记录回调（可选）
            enable_enhancement: 是否启用增强分析器（默认 True），关闭可提升性能
        """
        self.geo_analyzer = GEOAnalyzer()
        self.platform_simulator = CrossPlatformSimulator()
        self.ai_adapter = ai_adapter
        self.history_callback = history_callback
        self.enable_enhancement = enable_enhancement
        self._enhancement_analyzers: Dict[str, Any] = {}
        self._enhancement_loaded = False

    # -------------------------------------------------------------------------
    # 增强分析器延迟加载
    # -------------------------------------------------------------------------

    def _load_enhancement_analyzers(self) -> None:
        """延迟加载增强分析器"""
        if self._enhancement_loaded:
            return
        self._enhancement_loaded = True

        try:
            from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer
            self._enhancement_analyzers["EEATAnalyzer"] = EEATAnalyzer()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.schema_generator import SchemaGenerator
            self._enhancement_analyzers["SchemaGenerator"] = SchemaGenerator()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.topic_cluster_analyzer import TopicClusterAnalyzer
            self._enhancement_analyzers["TopicClusterAnalyzer"] = TopicClusterAnalyzer()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.authority_scorer import AuthorityScorer
            self._enhancement_analyzers["AuthorityScorer"] = AuthorityScorer()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.timeliness_checker import TimelinessChecker
            self._enhancement_analyzers["TimelinessChecker"] = TimelinessChecker()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.semantic_keyword_analyzer import SemanticKeywordAnalyzer
            self._enhancement_analyzers["SemanticKeywordAnalyzer"] = SemanticKeywordAnalyzer()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.multimedia_adapter import MultimediaAdapter
            self._enhancement_analyzers["MultimediaAdapter"] = MultimediaAdapter()
        except Exception:
            pass

        try:
            from autograph_content_sdk.analyzers.competitor_analyzer import CompetitorGEOAnalyzer
            self._enhancement_analyzers["CompetitorGEOAnalyzer"] = CompetitorGEOAnalyzer()
        except Exception:
            pass

    def _run_enhancement_analysis(
        self,
        content: str,
        title: str,
        target_platform: Optional[str],
        html_content: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        运行所有增强分析器

        Args:
            content: 内容文本
            title: 标题
            target_platform: 目标平台
            html_content: HTML 格式内容（可选，用于多媒体分析）

        Returns:
            增强分析结果汇总
        """
        if not self.enable_enhancement:
            return {}

        self._load_enhancement_analyzers()

        results: Dict[str, Any] = {}

        # 1. E-E-A-T 分析
        eeat = self._enhancement_analyzers.get("EEATAnalyzer")
        if eeat:
            try:
                results["eeat"] = eeat.analyze(content)
            except Exception:
                results["eeat"] = None

        # 2. Schema 生成（仅生成建议，不实际输出 schema 字符串避免过长）
        schema_gen = self._enhancement_analyzers.get("SchemaGenerator")
        if schema_gen:
            try:
                # 检测内容类型并生成对应 schema 建议
                schema_suggestions = self._generate_schema_suggestions(content, schema_gen)
                results["schema"] = {
                    "suggestions": schema_suggestions,
                    "has_faq": any("FAQ" in s.get("schema_type", "") for s in schema_suggestions),
                }
            except Exception:
                results["schema"] = None

        # 3. 主题集群分析
        topic_analyzer = self._enhancement_analyzers.get("TopicClusterAnalyzer")
        if topic_analyzer:
            try:
                results["topic_cluster"] = topic_analyzer.analyze_content_cluster_fit(
                    content,
                    pillar_content=title,
                )
            except Exception:
                results["topic_cluster"] = None

        # 4. 权威性评分
        authority = self._enhancement_analyzers.get("AuthorityScorer")
        if authority:
            try:
                results["authority"] = authority.analyze_authority(content)
            except Exception:
                results["authority"] = None

        # 5. 时效性检测
        timeliness = self._enhancement_analyzers.get("TimelinessChecker")
        if timeliness:
            try:
                results["timeliness"] = timeliness.check_timeliness(content)
            except Exception:
                results["timeliness"] = None

        # 6. 语义关键词分析（以标题为主关键词）
        semantic = self._enhancement_analyzers.get("SemanticKeywordAnalyzer")
        if semantic and title:
            try:
                results["semantic_keywords"] = semantic.analyze_semantic_coverage(
                    content, seed_keyword=title, target_platform=target_platform
                )
            except Exception:
                results["semantic_keywords"] = None

        # 7. 多媒体适配分析
        multimedia = self._enhancement_analyzers.get("MultimediaAdapter")
        if multimedia and html_content:
            try:
                results["multimedia"] = multimedia.analyze_html_multimedia(html_content)
            except Exception:
                results["multimedia"] = None

        # 8. 竞品分析（跳过，需要竞品内容）
        results["competitor"] = None

        return results

    def _generate_schema_suggestions(
        self,
        content: str,
        schema_gen: Any
    ) -> List[Dict[str, str]]:
        """根据内容特征生成 Schema 建议"""
        suggestions = []
        content_lower = content.lower()

        # FAQ 检测
        faq_pattern = r"(?:Q|问题)[：:]"
        if re.search(faq_pattern, content):
            suggestions.append({
                "schema_type": "FAQPage",
                "action": "为 FAQ 内容生成 FAQPage Schema",
                "example": "Q: ... A: ...",
            })

        # HowTo 检测
        howto_pattern = r"(?:步骤|方法|如何|第一步|第二步|第三步|首先|其次|最后)"
        if re.search(howto_pattern, content):
            suggestions.append({
                "schema_type": "HowTo",
                "action": "为教程内容生成 HowTo Schema",
                "example": "步骤1 → 步骤2 → 步骤3",
            })

        # Article 检测（通用内容）
        suggestions.append({
            "schema_type": "Article",
            "action": "为文章内容生成 Article Schema",
            "example": "标题 + 作者 + 日期",
        })

        return suggestions

    def _collect_enhancement_suggestions(
        self,
        enhancement_results: Dict[str, Any],
        original_analysis: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """从增强分析结果中收集优化建议"""
        suggestions = []

        # E-E-A-T 建议
        eeat = enhancement_results.get("eeat")
        if eeat and eeat.get("overall_score", 0) < 70:
            eeat_suggestions = eeat.get("suggestions", [])
            # C-G5：① eeat_analyzer 返回的字段是 title/action/example，
            # 旧代码读 reason/recommendation ⇒ description/action 恒为空；
            # ② 旧代码取 [:2] 且只用 dimension 拼标题，E-E-A-T 各维度按
            # experience→expertise→... 顺序产出 ⇒ 前两条同为 experience，
            # 页面出现两条「E-E-A-T 优化：experience」重复项。
            # 这里按 (维度, 标题) 去重，并改用真实建议文本。
            _EEAT_DIM_CN = {
                "experience": "经验性",
                "expertise": "专业性",
                "authoritativeness": "权威性",
                "trustworthiness": "可信度",
            }
            seen_eeat: set[tuple[str, str]] = set()
            for s in eeat_suggestions:
                dim = str(s.get("dimension") or "综合")
                title = str(s.get("title") or "").strip()
                signature = (dim, title)
                if signature in seen_eeat:
                    continue
                seen_eeat.add(signature)
                suggestions.append({
                    "category": "eeat",
                    "priority": s.get("priority") or "high",
                    "title": title or f"E-E-A-T {_EEAT_DIM_CN.get(dim, dim)}优化",
                    "dimension": dim,
                    "dimension_label": _EEAT_DIM_CN.get(dim, dim),
                    "description": f"E-E-A-T 的{_EEAT_DIM_CN.get(dim, dim)}维度得分偏低",
                    "action": s.get("action", ""),
                    "example": s.get("example", ""),
                })
                if len(seen_eeat) >= 2:
                    break

        # Schema 建议
        schema_data = enhancement_results.get("schema")
        if schema_data and schema_data.get("suggestions"):
            for s in schema_data["suggestions"]:
                suggestions.append({
                    "category": "schema",
                    "priority": "medium",
                    "title": f"添加 {s['schema_type']} 结构化数据",
                    "description": "添加 Schema.org 结构化数据可显著提升 AI 引用率",
                    "action": s["action"],
                    "example": s["example"],
                })

        # 主题集群建议
        topic_data = enhancement_results.get("topic_cluster")
        if topic_data and topic_data.get("cluster_score", 0) < 70:
            gaps = topic_data.get("semantic_gaps", [])
            if gaps:
                # semantic_gaps 在 TopicClusterAnalyzer 中是 List[Dict]
                gap_names = [
                    g["topic"] if isinstance(g, dict) else str(g)
                    for g in gaps[:3]
                ]
                suggestions.append({
                    "category": "topic_cluster",
                    "priority": "medium",
                    "title": "扩展主题语义覆盖",
                    "description": f"建议补充 {len(gaps)} 个语义相关主题",
                    "action": "在内容中自然融入相关子主题",
                    "example": "、".join(gap_names),
                })

        # 权威性建议
        authority_data = enhancement_results.get("authority")
        if authority_data and authority_data.get("overall_score", 0) < 60:
            suggestions.append({
                "category": "authority",
                "priority": "high",
                "title": "增强内容权威性",
                "description": "引用权威来源可显著提升内容的可信度",
                "action": "添加政府/学术/行业权威机构的数据和引用",
                "example": "来源：IDC / Gartner / 麦肯锡",
            })

        # 时效性建议
        timeliness_data = enhancement_results.get("timeliness")
        if timeliness_data and timeliness_data.get("status") == "stale":
            suggestions.append({
                "category": "timeliness",
                "priority": "high",
                "title": "更新过时内容",
                "description": "内容中包含可能过时的数据引用",
                "action": "更新统计数据、补充最新信息、标注内容时效性",
                "example": "标注“截至 2024 年”",
            })

        # 语义关键词建议
        semantic_data = enhancement_results.get("semantic_keywords")
        if semantic_data and semantic_data.get("overall_score", 0) < 70:
            gaps = semantic_data.get("semantic_gaps", [])
            risks = semantic_data.get("over_optimization_risks", [])
            if gaps:
                # semantic_gaps 在 SemanticKeywordAnalyzer 中是 List[str]
                suggestions.append({
                    "category": "semantic_keywords",
                    "priority": "medium",
                    "title": "扩展语义关键词覆盖",
                    "description": "补充更多语义相关词汇提升主题覆盖度",
                    "action": "在保持自然的前提下融入相关术语",
                    "example": "、".join(str(g) for g in gaps[:3]),
                })
            if risks:
                suggestions.append({
                    "category": "semantic_keywords",
                    "priority": "low",
                    "title": "避免关键词堆砌",
                    "description": "检测到潜在的过度优化风险",
                    "action": "保持关键词密度自然，避免重复堆砌",
                    "example": "",
                })

        # 多媒体建议
        multimedia_data = enhancement_results.get("multimedia")
        if multimedia_data:
            if multimedia_data.get("image_score", 100) < 70:
                suggestions.append({
                    "category": "multimedia",
                    "priority": "medium",
                    "title": "优化图片 Alt 文本",
                    "description": "为所有内容图片添加描述性 Alt 属性",
                    "action": "为图片添加具体、描述性的 Alt 文本",
                    "example": "alt=\"2024年AI市场增长趋势图\"",
                })
            if multimedia_data.get("video_score", 100) < 60:
                suggestions.append({
                    "category": "multimedia",
                    "priority": "medium",
                    "title": "添加视频时间戳",
                    "description": "视频内容建议添加章节时间戳",
                    "action": "在视频描述中添加章节标记",
                    "example": "0:00 开场 | 2:30 核心内容 | 5:00 总结",
                })

        # 排序在 optimize() 合并后统一进行
        return suggestions

    def optimize(
        self,
        content: str,
        title: str = "",
        target_platform: Optional[str] = None,
        focus_areas: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        纯本地优化分析（无需 AI）

        基于 GEO 分析结果，生成详细的优化建议。

        Args:
            content: 内容文本
            title: 标题
            target_platform: 目标平台（如 'doubao', 'chatgpt'）
            focus_areas: 优先优化的领域（如 ['entity', 'citation']）

        Returns:
            优化结果 {
                "success": bool,
                "original_score": int,
                "optimized_score": int,
                "improvement": int,
                "analysis": dict,              # GEO 核心分析结果
                "suggestions": list,           # 优化建议（基础 + 增强）
                "before_after": dict,          # 优化前后对比
                "enhancement": dict,           # 增强分析结果（E-E-A-T / Schema / ...）
            }
        """
        if not content or not content.strip():
            return {
                "success": False,
                "error": "内容不能为空",
                "original_score": 0,
                "optimized_score": 0,
                "improvement": 0,
            }

        # 检测是否为 HTML 内容（用于多媒体分析）
        html_content = None
        if "<" in content and ">" in content and ("<img" in content or "<video" in content):
            html_content = content

        # 运行增强分析（可选）
        enhancement_results = {}
        if self.enable_enhancement:
            enhancement_results = self._run_enhancement_analysis(
                content, title, target_platform, html_content
            )

        # 分析原始内容
        analysis = self.geo_analyzer.analyze(content, title, target_platform)
        original_score = analysis["score"]

        # 生成基础优化建议
        base_suggestions = self._generate_optimization_suggestions(analysis, focus_areas)

        # 收集增强分析器的优化建议
        enhancement_suggestions = self._collect_enhancement_suggestions(
            enhancement_results, analysis
        )

        # 合并建议：基础建议在前，增强建议在后
        all_suggestions = base_suggestions + enhancement_suggestions

        # 全局按优先级排序（合并后统一排序，确保 high/medium/low 组间有序）
        priority_order = {"high": 0, "medium": 1, "low": 2}
        all_suggestions.sort(key=lambda x: priority_order.get(x["priority"], 2))

        # 估算优化后的得分
        optimized_score = self._estimate_optimized_score(analysis, all_suggestions)
        improvement = optimized_score - original_score

        # 生成优化前后对比
        before_after = self._generate_before_after_comparison(analysis, all_suggestions)

        # 如果有历史回调，记录
        if self.history_callback:
            record = {
                "type": "geo_optimize",
                "content": content,
                "title": title,
                "target_platform": target_platform,
                "original_score": original_score,
                "optimized_score": optimized_score,
                "improvement": improvement,
                "suggestions_count": len(all_suggestions),
            }
            try:
                callback_result = self.history_callback(record)
                if callback_result is not None:
                    # 仅在有运行中的事件循环时处理协程，否则静默跳过
                    try:
                        import asyncio
                        loop = asyncio.get_running_loop()
                    except RuntimeError:
                        # 无事件循环：协程需由调用方在 async 上下文中处理
                        pass
                    else:
                        if hasattr(callback_result, '__await__'):
                            asyncio.create_task(callback_result)
            except Exception:
                # 历史回调失败不影响主流程
                pass

        return {
            "success": True,
            "original_score": original_score,
            "optimized_score": optimized_score,
            # C-G5：optimized_score 是「按建议加分」的**预测值**，内容尚未被修改，
            # 之前页面把它当「优化后已达 100 分」展示。这里显式标注未应用，
            # 由前端渲染为「预测、未应用」。
            "optimized_score_is_predicted": True,
            "optimized_score_applied": False,
            "optimized_score_note": "预测分：按优化建议估算，内容尚未实际修改，不代表已达分",
            "improvement": improvement,
            "improvement_is_predicted": True,
            # C-G5：可引用性分与 GEO 分析分是两套不同口径的分析器，
            # 必须随响应返回口径说明，避免页面并排展示时被当成同一指标。
            "scoring_scope": "GEO",
            "score_basis": (
                "本分 = GEO 分析分（实体/引用友好/结构/可读性，按内容类型动态加权）；"
                "与「可引用性评分」不是同一指标：可引用性评分 = 答案块+自包含+结构+数据+权威 五项等权。"
                "两者可同时存在但不可互相替代。"
            ),
            "analysis": analysis,
            "suggestions": all_suggestions,
            "before_after": before_after,
            "platform_specific": self._generate_platform_specific_advice(analysis, target_platform),
            "enhancement": enhancement_results,
        }

    async def optimize_with_ai(
        self,
        content: str,
        title: str = "",
        target_platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        AI 辅助优化（需要 AI 适配器）

        使用 AI 模型生成优化后的内容。

        Args:
            content: 内容文本
            title: 标题
            target_platform: 目标平台

        Returns:
            AI 优化结果 {
                "success": bool,
                "original_score": int,
                "optimized_score": int,
                "improvement": int,
                "optimized_content": str,
                "analysis": dict,
                "tokens_used": int,
                "cost": float,
            }
        """
        if not self.ai_adapter:
            return {
                "success": False,
                "error": "AI 适配器未配置，请使用 optimize() 方法进行纯本地优化",
                "original_score": 0,
                "optimized_score": 0,
                "improvement": 0,
            }

        # 先进行本地分析
        analysis = self.geo_analyzer.analyze(content, title, target_platform)
        original_score = analysis["score"]

        # 运行增强分析
        enhancement_results = {}
        if self.enable_enhancement:
            html_content = None
            if "<" in content and ">" in content and ("<img" in content or "<video" in content):
                html_content = content
            enhancement_results = self._run_enhancement_analysis(
                content, title, target_platform, html_content
            )

        # 生成 AI 优化提示词
        platform_name = target_platform or "所有 AI 平台"
        prompt = self._build_ai_optimization_prompt(
            content, title, analysis, enhancement_results, platform_name
        )

        try:
            # 调用 AI 生成优化内容
            result = await self.ai_adapter.generate_text(
                prompt=prompt,
                max_tokens=4000,
                temperature=0.7,
            )

            optimized_content = result.get("content", "")
            tokens_used = result.get("tokens_used", 0)
            cost = result.get("cost", 0.0)

            # 分析优化后的内容
            if optimized_content:
                optimized_analysis = self.geo_analyzer.analyze(optimized_content, title, target_platform)
                optimized_score = optimized_analysis["score"]
            else:
                optimized_score = original_score

            improvement = optimized_score - original_score

            # 如果有历史回调，记录
            if self.history_callback:
                record = {
                    "type": "geo_ai_optimize",
                    "content": content,
                    "optimized_content": optimized_content,
                    "title": title,
                    "target_platform": target_platform,
                    "original_score": original_score,
                    "optimized_score": optimized_score,
                    "improvement": improvement,
                    "tokens_used": tokens_used,
                    "cost": cost,
                }
                try:
                    callback_result = self.history_callback(record)
                    if callback_result is not None and hasattr(callback_result, '__await__'):
                        await callback_result
                except Exception:
                    # 历史回调失败不影响主流程
                    pass

            return {
                "success": True,
                "original_score": original_score,
                "optimized_score": optimized_score,
                "improvement": improvement,
                "optimized_content": optimized_content,
                "analysis": optimized_analysis if optimized_content else analysis,
                "tokens_used": tokens_used,
                "cost": cost,
                "model": result.get("model", "unknown"),
                "enhancement": enhancement_results,
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "original_score": original_score,
                "optimized_score": original_score,
                "improvement": 0,
            }

    def _generate_optimization_suggestions(
        self,
        analysis: Dict[str, Any],
        focus_areas: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """生成优化建议"""
        suggestions = []

        # 实体识别优化建议
        if not focus_areas or "entity" in focus_areas:
            entity_score = analysis["entity_score"]
            if entity_score["score"] < 80:
                if entity_score["total_entities"] < 3:
                    suggestions.append({
                        "category": "entity",
                        "priority": "high",
                        "title": "增加实体信息",
                        "description": "内容中实体信息较少，建议添加人物、地点、机构等具体实体",
                        "action": "在内容中提及具体的公司名、人名、地名等",
                        "example": "如：百度公司、阿里巴巴、马云、北京、上海",
                    })
                if entity_score["type_coverage"] < 3:
                    suggestions.append({
                        "category": "entity",
                        "priority": "medium",
                        "title": "增加实体类型多样性",
                        "description": "建议增加不同类型的实体覆盖",
                        "action": "同时包含人物、机构、地点、事件等多种实体",
                        "example": "人物（马云）+ 机构（阿里巴巴）+ 地点（杭州）+ 事件（云栖大会）",
                    })

        # 引用友好度优化建议
        if not focus_areas or "citation" in focus_areas:
            citation_score = analysis["citation_score"]
            if citation_score["score"] < 80:
                if citation_score["faq_count"] == 0:
                    suggestions.append({
                        "category": "citation",
                        "priority": "high",
                        "title": "添加 FAQ 结构",
                        "description": "FAQ 是 AI 最常引用的内容格式之一",
                        "action": "在内容结尾添加常见问题解答（Q&A）",
                        "example": "Q：什么是人工智能？\nA：人工智能是...",
                    })
                if citation_score["data_references"] < 3:
                    suggestions.append({
                        "category": "citation",
                        "priority": "high",
                        "title": "增加数据引用",
                        "description": "具体数据能显著提升内容的可信度和引用率",
                        "action": "添加具体数字、百分比、统计数据",
                        "example": "如：2024年AI市场规模达480亿元，同比增长67.8%",
                    })
                if citation_score["source_annotations"] == 0:
                    suggestions.append({
                        "category": "citation",
                        "priority": "medium",
                        "title": "标注数据来源",
                        "description": "来源标注能增强内容的可信度",
                        "action": "添加数据出处说明",
                        "example": "据XX机构显示、数据显示、研究表明",
                    })

        # 结构化优化建议
        if not focus_areas or "structure" in focus_areas:
            structure_score = analysis["structure_score"]
            if structure_score["score"] < 80:
                if structure_score["headings"]["h2"] < 2:
                    suggestions.append({
                        "category": "structure",
                        "priority": "medium",
                        "title": "增加章节标题",
                        "description": "清晰的标题结构帮助 AI 理解内容层次",
                        "action": "使用 ## 二级标题划分内容章节",
                        "example": "## 第一部分\n...\n## 第二部分\n...",
                    })
                if structure_score["lists"] < 3:
                    suggestions.append({
                        "category": "structure",
                        "priority": "medium",
                        "title": "增加列表结构",
                        "description": "列表是 AI 提取结构化信息的首选格式",
                        "action": "使用列表（- 或 1.）组织要点",
                        "example": "- 要点1\n- 要点2\n- 要点3",
                    })

        # 可读性优化建议
        if not focus_areas or "readability" in focus_areas:
            readability_score = analysis["readability_score"]
            if readability_score["score"] < 80:
                if readability_score.get("avg_sentence_length", 0) > 25:
                    suggestions.append({
                        "category": "readability",
                        "priority": "medium",
                        "title": "缩短句子长度",
                        "description": "短句更易被 AI 理解和引用",
                        "action": "将长句拆分为短句",
                        "example": "将「在这种情况下，考虑到各种因素，我们可以得出结论...」拆分为多个短句",
                    })
                if readability_score.get("word_count", 0) < 500:
                    suggestions.append({
                        "category": "readability",
                        "priority": "medium",
                        "title": "扩充内容长度",
                        "description": "足够的内容长度确保 AI 有足够信息进行引用",
                        "action": "建议内容至少达到 500 词",
                        "example": "增加背景介绍、案例分析、详细解释等内容",
                    })

        # 排序在 optimize() 合并后统一进行，避免重复排序
        return suggestions

    def _estimate_optimized_score(
        self,
        analysis: Dict[str, Any],
        suggestions: List[Dict[str, Any]]
    ) -> int:
        """估算优化后的得分"""
        # 基础分数
        score = analysis["score"]

        # 根据建议类型估算加分
        for suggestion in suggestions:
            priority = suggestion["priority"]
            category = suggestion["category"]

            if priority == "high":
                if category == "entity":
                    score = min(100, score + 8)
                elif category == "citation":
                    score = min(100, score + 10)
                elif category in ("eeat", "authority", "timeliness"):
                    score = min(100, score + 6)
                else:
                    score = min(100, score + 5)
            elif priority == "medium":
                if category == "structure":
                    score = min(100, score + 5)
                elif category in ("schema", "topic_cluster", "semantic_keywords", "multimedia"):
                    score = min(100, score + 4)
                elif category == "readability":
                    score = min(100, score + 3)

        return int(score)

    def _generate_before_after_comparison(
        self,
        analysis: Dict[str, Any],
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """生成优化前后对比"""
        return {
            "entity": {
                "before": analysis["entity_score"]["score"],
                "after": min(100, analysis["entity_score"]["score"] + 15),
                "key_action": "增加实体信息覆盖",
            },
            "citation": {
                "before": analysis["citation_score"]["score"],
                "after": min(100, analysis["citation_score"]["score"] + 20),
                "key_action": "添加 FAQ 和数据引用",
            },
            "structure": {
                "before": analysis["structure_score"]["score"],
                "after": min(100, analysis["structure_score"]["score"] + 10),
                "key_action": "优化标题层级和列表结构",
            },
            "readability": {
                "before": analysis["readability_score"]["score"],
                "after": min(100, analysis["readability_score"]["score"] + 8),
                "key_action": "调整句子长度和内容长度",
            },
        }

    def _generate_platform_specific_advice(
        self,
        analysis: Dict[str, Any],
        target_platform: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """生成平台特定的建议"""
        if not target_platform:
            return None

        platform_configs = {
            "doubao": {
                "name": "豆包",
                "tips": ["使用简洁的列表结构", "强调数据支撑", "层次分明"],
            },
            "chatgpt": {
                "name": "ChatGPT",
                "tips": ["结构化输出", "添加引用标注", "专业术语解释"],
            },
            "claude": {
                "name": "Claude",
                "tips": ["详细阐述观点", "完整的上下文", "逻辑清晰"],
            },
            "gemini": {
                "name": "Gemini",
                "tips": ["多媒体内容", "最新信息", "结构化展示"],
            },
            "perplexity": {
                "name": "Perplexity",
                "tips": ["实时数据", "来源透明", "事实准确"],
            },
        }

        if target_platform in platform_configs:
            config = platform_configs[target_platform]
            return {
                "platform": target_platform,
                "platform_name": config["name"],
                "tips": config["tips"],
                "priority_fixes": self._get_priority_fixes(analysis),
            }

        return None

    def _get_priority_fixes(self, analysis: Dict[str, Any]) -> List[str]:
        """获取优先修复项"""
        fixes = []
        scores = {
            "实体识别": analysis["entity_score"]["score"],
            "引用友好度": analysis["citation_score"]["score"],
            "结构化程度": analysis["structure_score"]["score"],
            "可读性": analysis["readability_score"]["score"],
        }

        # 按分数排序，取最低的3项
        sorted_scores = sorted(scores.items(), key=lambda x: x[1])
        for name, score in sorted_scores[:3]:
            if score < 80:
                fixes.append(f"{name}（{score}分）")

        return fixes

    def _build_ai_optimization_prompt(
        self,
        content: str,
        title: str,
        analysis: Dict[str, Any],
        enhancement_results: Dict[str, Any],
        platform_name: str
    ) -> str:
        """构建 AI 优化提示词"""
        suggestions = self._generate_optimization_suggestions(analysis)

        prompt = f"""请优化以下内容，使其更适合在 {platform_name} 等 AI 平台中获得更好的引用和展示效果。

## 原始内容
标题：{title or '无标题'}
{content}

## 当前 GEO 分析结果
- 实体识别得分：{analysis['entity_score']['score']} 分
- 引用友好度得分：{analysis['citation_score']['score']} 分
- 结构化程度得分：{analysis['structure_score']['score']} 分
- 可读性得分：{analysis['readability_score']['score']} 分
- 综合得分：{analysis['score']} 分
"""
        # 加入增强分析结果（如果有）
        eeat = enhancement_results.get("eeat")
        if eeat:
            prompt += f"""
## E-E-A-T 评估
- Experience（经验性）：{eeat.get('experience', {}).get('score', 'N/A')} 分
- Expertise（专业性）：{eeat.get('expertise', {}).get('score', 'N/A')} 分
- Authoritativeness（权威性）：{eeat.get('authoritativeness', {}).get('score', 'N/A')} 分
- Trustworthiness（可信度）：{eeat.get('trustworthiness', {}).get('score', 'N/A')} 分
"""
        authority = enhancement_results.get("authority")
        if authority:
            recs = authority.get('recommendations', [])
            # recommendations 是 List[Dict]，取每条的 action 字段拼成字符串
            rec_labels = []
            for r in recs[:2]:
                if isinstance(r, dict):
                    rec_labels.append(r.get('action', str(r)))
                else:
                    rec_labels.append(str(r))
            prompt += f"""
## 权威性评估
- 权威性得分：{authority.get('overall_score', 'N/A')} 分
- 建议引用来源：{', '.join(rec_labels) or '无'}
"""
        timeliness = enhancement_results.get("timeliness")
        if timeliness:
            prompt += f"""
## 时效性
- 状态：{timeliness.get('status', 'unknown')}（得分：{timeliness.get('score', 'N/A')}）
"""
        prompt += """
## 优化建议
"""
        for i, s in enumerate(suggestions[:5], 1):
            prompt += f"{i}. [{s['priority'].upper()}] {s['title']}：{s['description']}\n"
            prompt += f"   操作：{s['action']}\n"

        prompt += """
## 要求
1. 保持原文的核心信息和观点
2. 按照上述建议进行优化
3. 优化后的内容应该：
   - 包含丰富的实体信息（人名、地名、机构名等）
   - 有 FAQ 结构或问答形式
   - 有具体的数据引用
   - 结构清晰，层次分明
   - 展现专业性和可信度（E-E-A-T）
4. 直接输出优化后的内容，不要添加解释说明

## 优化后的内容
"""

        return prompt


# 兼容原项目全局单例写法
_geo_optimizer: Optional[GEOOptimizer] = None


def get_geo_optimizer(
    ai_adapter: Optional[Any] = None,
    history_callback: Optional[Callable[[Dict], Optional[Awaitable[None]]]] = None
) -> GEOOptimizer:
    """获取 GEO 优化器实例"""
    return GEOOptimizer(ai_adapter=ai_adapter, history_callback=history_callback)
