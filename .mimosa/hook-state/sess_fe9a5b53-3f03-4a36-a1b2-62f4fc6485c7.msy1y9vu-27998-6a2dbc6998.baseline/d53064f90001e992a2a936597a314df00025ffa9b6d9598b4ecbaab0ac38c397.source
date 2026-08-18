"""
GEO 优化建议引擎

基于 GEO 分析结果，生成具体、可执行的优化建议和示例代码。
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class OptimizationPriority(Enum):
    """优化优先级"""
    CRITICAL = "critical"   # 必须立即处理
    HIGH = "high"          # 高优先级
    MEDIUM = "medium"       # 中优先级
    LOW = "low"            # 低优先级


class OptimizationCategory(Enum):
    """优化类别"""
    ENTITY = "entity"           # 实体优化
    CITATION = "citation"       # 引用优化
    STRUCTURE = "structure"     # 结构优化
    READABILITY = "readability" # 可读性优化
    CONTENT = "content"         # 内容质量
    PLATFORM = "platform"        # 平台适配


@dataclass
class OptimizationSuggestion:
    """优化建议"""
    priority: OptimizationPriority
    category: OptimizationCategory
    title: str
    description: str
    current_issue: str
    recommended_action: str
    example_before: str = ""
    example_after: str = ""
    estimated_impact: str = ""  # 预估提升分值
    effort: str = "medium"     # 所需工作量
    affected_dimensions: List[str] = field(default_factory=list)
    target_platforms: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)


class GEOOptimizerEngine:
    """GEO 优化建议引擎"""

    def __init__(self):
        # 常见实体类型及建议提及的关键词
        self.entity_templates = {
            "brand": ["品牌名称", "产品名称", "公司名"],
            "product": ["产品特点", "功能描述", "使用场景"],
            "location": ["城市", "地区", "国家"],
            "person": ["创始人", "专家", "关键人物"],
            "organization": ["合作机构", "认证机构", "行业协会"],
            "metric": ["数据指标", "统计数字", "性能参数"],
            "date": ["重要日期", "活动时间", "截止日期"],
        }

        # 各平台的内容偏好
        self.platform_preferences = {
            "doubao": {
                "style": "列表式、简洁明了",
                "structure": "多级标题、bullet points",
                "features": ["列表结构", "数据支撑", "清晰层次"]
            },
            "chatgpt": {
                "style": "段落+列表混合",
                "structure": "引言-正文-总结",
                "features": ["逻辑清晰", "引用丰富", "分析全面"]
            },
            "claude": {
                "style": "详细解释式",
                "structure": "长段落、上下文完整",
                "features": ["详细阐述", "背景说明", "深度分析"]
            },
            "gemini": {
                "style": "结构化+多媒体",
                "structure": "标题清晰、层次分明",
                "features": ["多媒体", "结构化", "时效性强"]
            },
            "perplexity": {
                "style": "事实导向",
                "structure": "数据+来源+结论",
                "features": ["数据准确", "来源可靠", "时效性强"]
            },
            "kimi": {
                "style": "长文本友好",
                "structure": "详细章节、案例丰富",
                "features": ["超长上下文", "详细分析", "案例支撑"]
            },
            "wenxin": {
                "style": "中文语境优化",
                "structure": "总分总结构",
                "features": ["中文理解", "专业知识", "结构清晰"]
            },
            "qwen": {
                "style": "技术深度",
                "structure": "技术解析+代码示例",
                "features": ["技术深度", "逻辑严谨", "实用导向"]
            }
        }

    def generate_suggestions(
        self,
        geo_result: Dict[str, Any],
        target_platforms: List[str] = None
    ) -> List[OptimizationSuggestion]:
        """
        基于 GEO 分析结果生成优化建议

        Args:
            geo_result: GEO 分析结果
            target_platforms: 目标平台列表

        Returns:
            List[OptimizationSuggestion]: 优化建议列表
        """
        suggestions = []

        # 提取各维度得分
        entity_score = geo_result.get("entity_score", {})
        citation_score = geo_result.get("citation_score", {})
        structure_score = geo_result.get("structure_score", {})
        readability_score = geo_result.get("readability_score", {})

        # 1. 实体优化建议
        suggestions.extend(self._analyze_entity_optimization(entity_score, geo_result))

        # 2. 引用优化建议
        suggestions.extend(self._analyze_citation_optimization(citation_score, geo_result))

        # 3. 结构优化建议
        suggestions.extend(self._analyze_structure_optimization(structure_score, geo_result))

        # 4. 可读性优化建议
        suggestions.extend(self._analyze_readability_optimization(readability_score, geo_result))

        # 5. 平台特定建议
        if target_platforms:
            suggestions.extend(self._generate_platform_specific_suggestions(
                target_platforms, geo_result
            ))

        # 按优先级排序
        suggestions.sort(key=lambda x: {
            OptimizationPriority.CRITICAL: 0,
            OptimizationPriority.HIGH: 1,
            OptimizationPriority.MEDIUM: 2,
            OptimizationPriority.LOW: 3
        }[x.priority])

        return suggestions

    def _analyze_entity_optimization(
        self,
        entity_score: Dict,
        full_result: Dict
    ) -> List[OptimizationSuggestion]:
        """分析实体优化建议"""
        suggestions = []
        score = entity_score.get("score", 0)
        entities = entity_score.get("entities", [])
        entity_types = entity_score.get("entity_types", {})

        if score < 40:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.CRITICAL,
                category=OptimizationCategory.ENTITY,
                title="实体密度严重不足",
                description="内容中缺少足够的实体信息，AI 难以准确理解和引用。",
                current_issue=f"当前实体数量: {len(entities)}，实体类型: {list(entity_types.keys())}",
                recommended_action="增加以下实体的提及：",
                example_before="本文介绍如何优化网站性能。",
                example_after="本文由 SEO 专家张三撰写，介绍 Google Analytics 和 Search Console 在阿里云服务器上的性能优化方法。",
                estimated_impact="+15-25 分",
                effort="low",
                affected_dimensions=["entity_score", "citation_score"],
                references=[
                    "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
                    "https://www.semrush.com/blog/seo-content/"
                ]
            ))

        # 检查缺失的实体类型
        missing_types = set(self.entity_templates.keys()) - set(entity_types.keys())
        if missing_types:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.HIGH,
                category=OptimizationCategory.ENTITY,
                title="实体类型覆盖不足",
                description=f"缺少以下类型的实体信息: {', '.join(missing_types)}",
                current_issue=f"已覆盖: {list(entity_types.keys())}",
                recommended_action="在内容中增加以下元素的提及：",
                example_before="我们的服务受到客户好评。",
                example_after="我们的服务在北京、上海、深圳等一线城市受到腾讯云、阿里云企业客户的广泛好评。",
                estimated_impact="+8-12 分",
                effort="low",
                affected_dimensions=["entity_score"]
            ))

        # 实体密度建议
        density = entity_score.get("density", 0)
        if density < 0.05:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.MEDIUM,
                category=OptimizationCategory.ENTITY,
                title="实体密度偏低",
                description="实体密度低于推荐值（5%），建议增加实体关键词。",
                current_issue=f"当前密度: {density:.2%}",
                recommended_action="在每 100 字内容中提及 5 个以上实体",
                estimated_impact="+5-8 分",
                effort="medium",
                affected_dimensions=["entity_score"]
            ))

        return suggestions

    def _analyze_citation_optimization(
        self,
        citation_score: Dict,
        full_result: Dict
    ) -> List[OptimizationSuggestion]:
        """分析引用优化建议"""
        suggestions = []
        score = citation_score.get("score", 0)
        faq_count = citation_score.get("faq_count", 0)
        data_refs = citation_score.get("data_references", 0)

        if faq_count == 0:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.CRITICAL,
                category=OptimizationCategory.CITATION,
                title="缺少 FAQ 内容",
                description="FAQ 是 AI 平台最常引用的内容格式之一，添加 FAQ 可显著提升引用率。",
                current_issue="未检测到 FAQ 内容",
                recommended_action="在内容末尾添加 FAQ 部分，涵盖 3-5 个常见问题",
                example_before="以上就是关于 SEO 优化的全部内容。",
                example_after="""以上就是关于 SEO 优化的全部内容。

## 常见问题（FAQ）

**Q: SEO 优化需要多长时间见效？**
A: 通常需要 3-6 个月才能看到显著效果，具体取决于竞争程度和优化力度。

**Q: 一个页面应该包含多少个关键词？**
A: 建议关键词密度保持在 1-3%，避免过度堆砌。

**Q: 外链还有用吗？**
A: 高质量外链仍然重要，但更注重自然获取而非刻意制造。""",
                estimated_impact="+10-20 分",
                effort="low",
                affected_dimensions=["citation_score", "structure_score"],
                references=[
                    "https://developers.google.com/search/docs/specialties/overview#faq",
                    "https://schema.org/FAQPage"
                ]
            ))

        if data_refs == 0:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.HIGH,
                category=OptimizationCategory.CITATION,
                title="缺少数据引用",
                description="数据支撑的内容更容易被 AI 引用和认可。",
                current_issue="未检测到具体数据引用",
                recommended_action="添加具体的数据、统计数字和权威来源",
                example_before="SEO 优化可以显著提升网站流量。",
                example_after="SEO 优化可以显著提升网站流量。根据 Backlinko 的研究，排名第一的页面平均获得 31.77% 的点击率，而排名前三的页面占据了 75% 以上的点击。",
                estimated_impact="+8-15 分",
                effort="medium",
                affected_dimensions=["citation_score", "entity_score"],
                references=[
                    "https://backlinko.com/search-engine-ranking",
                    "https://www.statista.com/"
                ]
            ))

        if citation_score.get("authority_sources", 0) == 0:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.MEDIUM,
                category=OptimizationCategory.CITATION,
                title="缺少权威来源引用",
                description="引用权威来源可增强内容的可信度和 AI 引用率。",
                current_issue="未检测到权威来源",
                recommended_action="在关键论述处添加权威来源链接（如政府网站、学术机构、知名媒体）",
                estimated_impact="+5-10 分",
                effort="medium",
                affected_dimensions=["citation_score"]
            ))

        return suggestions

    def _analyze_structure_optimization(
        self,
        structure_score: Dict,
        full_result: Dict
    ) -> List[OptimizationSuggestion]:
        """分析结构优化建议"""
        suggestions = []
        score = structure_score.get("score", 0)

        if not structure_score.get("has_title"):
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.CRITICAL,
                category=OptimizationCategory.STRUCTURE,
                title="缺少文章标题",
                description="清晰的标题是 AI 理解内容的基础。",
                current_issue="未检测到有效标题",
                recommended_action="使用 <h1> 标签添加清晰的标题",
                effort="low",
                affected_dimensions=["structure_score", "readability_score"]
            ))

        if not structure_score.get("has_hierarchy"):
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.HIGH,
                category=OptimizationCategory.STRUCTURE,
                title="缺少内容层级结构",
                description="使用多级标题（H2、H3）组织内容，便于 AI 解析。",
                current_issue="未检测到多级标题结构",
                recommended_action="使用 H2 划分主要章节，H3 划分子章节",
                example_before="内容全文无标题分层",
                example_after="""## 第一章：SEO 基础

### 1.1 什么是 SEO
内容...

### 1.2 SEO 的重要性
内容...

## 第二章：技术优化

### 2.1 页面速度优化
内容...""",
                estimated_impact="+8-12 分",
                effort="medium",
                affected_dimensions=["structure_score"]
            ))

        if not structure_score.get("has_lists"):
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.MEDIUM,
                category=OptimizationCategory.STRUCTURE,
                title="缺少列表结构",
                description="列表是 AI 最容易解析和引用的格式之一。",
                current_issue="未检测到列表结构",
                recommended_action="将关键要点转换为有序或无序列表",
                example_before="SEO 优化的要点包括：网站速度要快，内容质量要高，外链要自然。",
                example_after="SEO 优化的要点包括：\n1. 网站速度要快\n2. 内容质量要高\n3. 外链要自然\n4. 技术 SEO 要完善",
                estimated_impact="+5-8 分",
                effort="low",
                affected_dimensions=["structure_score", "readability_score"]
            ))

        return suggestions

    def _analyze_readability_optimization(
        self,
        readability_score: Dict,
        full_result: Dict
    ) -> List[OptimizationSuggestion]:
        """分析可读性优化建议"""
        suggestions = []
        score = readability_score.get("score", 0)
        avg_sentence_len = readability_score.get("avg_sentence_length", 0)

        if avg_sentence_len > 35:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.HIGH,
                category=OptimizationCategory.READABILITY,
                title="句子过长",
                description=f"平均句子长度 {avg_sentence_len:.0f} 字，超过推荐值 25 字。",
                current_issue=f"当前平均句子长度: {avg_sentence_len:.0f} 字",
                recommended_action="拆分长句，每句保持在 15-25 字之间",
                example_before="通过以上分析我们可以得出结论，在进行 SEO 优化时需要综合考虑网站速度、内容质量、外链建设、技术实现、用户体验等多个维度的因素才能取得最佳效果。",
                example_after="通过以上分析可以得出结论。进行 SEO 优化时，需要综合考虑多个维度：网站速度、内容质量、外链建设等。只有全面优化，才能取得最佳效果。",
                estimated_impact="+5-10 分",
                effort="medium",
                affected_dimensions=["readability_score"]
            ))

        if readability_score.get("paragraph_length", 0) > 150:
            suggestions.append(OptimizationSuggestion(
                priority=OptimizationPriority.MEDIUM,
                category=OptimizationCategory.READABILITY,
                title="段落过长",
                description="长段落不利于阅读和 AI 解析。",
                current_issue=f"当前平均段落长度: {readability_score.get('paragraph_length', 0):.0f} 字",
                recommended_action="每个段落保持在 3-5 句话，100-150 字以内",
                estimated_impact="+3-5 分",
                effort="medium",
                affected_dimensions=["readability_score"]
            ))

        return suggestions

    def _generate_platform_specific_suggestions(
        self,
        platforms: List[str],
        geo_result: Dict
    ) -> List[OptimizationSuggestion]:
        """生成平台特定的优化建议"""
        suggestions = []

        for platform in platforms:
            prefs = self.platform_preferences.get(platform, {})
            if not prefs:
                continue

            platform_name = self._get_platform_display_name(platform)
            current_scores = geo_result.get("platform_scores", {}).get(platform, {})
            current_fit = current_scores.get("fit", "medium")

            if current_fit in ("low", "medium"):
                suggestions.append(OptimizationSuggestion(
                    priority=OptimizationPriority.MEDIUM,
                    category=OptimizationCategory.PLATFORM,
                    title=f"针对 {platform_name} 优化",
                    description=f"当前对 {platform_name} 的适配度为 {current_fit}，建议优化。",
                    current_issue=f"平台适配度: {current_fit}",
                    recommended_action=f"采用 {prefs.get('style', '标准')} 风格，使用 {prefs.get('structure', '标准')} 结构",
                    effort="medium",
                    target_platforms=[platform],
                    affected_dimensions=["structure_score", "citation_score"],
                    references=[]
                ))

        return suggestions

    def _get_platform_display_name(self, platform: str) -> str:
        """获取平台显示名称"""
        names = {
            "doubao": "豆包",
            "chatgpt": "ChatGPT",
            "claude": "Claude",
            "gemini": "Gemini",
            "perplexity": "Perplexity",
            "kimi": "Kimi",
            "wenxin": "文心一言",
            "qwen": "通义千问",
            "yuanbao": "腾讯元宝",
            "deepseek": "DeepSeek",
        }
        return names.get(platform, platform)

    def generate_content_outline(
        self,
        target_platforms: List[str],
        content_topic: str,
        word_count: int = 1500
    ) -> Dict[str, Any]:
        """
        生成针对特定平台优化的内容大纲

        Args:
            target_platforms: 目标平台列表
            content_topic: 内容主题
            word_count: 目标字数

        Returns:
            Dict: 建议的内容大纲
        """
        # 合并目标平台的内容偏好
        combined_preferences = {
            "style": "结构清晰",
            "sections": [],
            "features": []
        }

        for platform in target_platforms:
            prefs = self.platform_preferences.get(platform, {})
            combined_preferences["features"].extend(prefs.get("features", []))

        # 去重
        combined_preferences["features"] = list(set(combined_preferences["features"]))

        # 生成大纲
        outline = {
            "title": f"{content_topic} - 完整指南",
            "target_platforms": target_platforms,
            "target_word_count": word_count,
            "sections": [
                {
                    "heading": "概述",
                    "content_type": "introduction",
                    "word_count": int(word_count * 0.1),
                    "required_elements": ["定义", "背景", "重要性"],
                    "platform_friendly": True
                },
                {
                    "heading": "核心要点",
                    "content_type": "main_content",
                    "word_count": int(word_count * 0.4),
                    "required_elements": [
                        "3-5 个关键要点（使用列表）",
                        "每个要点有详细解释",
                        "包含数据支撑"
                    ],
                    "platform_friendly": True
                },
                {
                    "heading": "案例分析",
                    "content_type": "case_study",
                    "word_count": int(word_count * 0.2),
                    "required_elements": [
                        "具体案例",
                        "数据结果",
                        "经验总结"
                    ],
                    "platform_friendly": True
                },
                {
                    "heading": "常见问题（FAQ）",
                    "content_type": "faq",
                    "word_count": int(word_count * 0.15),
                    "required_elements": [
                        "5-8 个常见问题",
                        "简明扼要的回答",
                        "可操作性强"
                    ],
                    "platform_friendly": True
                },
                {
                    "heading": "总结",
                    "content_type": "conclusion",
                    "word_count": int(word_count * 0.1),
                    "required_elements": [
                        "核心结论",
                        "行动建议",
                        "资源推荐"
                    ],
                    "platform_friendly": True
                }
            ],
            "formatting_tips": [
                "使用多级标题（H2、H3）组织结构",
                "关键要点使用列表呈现",
                "每个列表项不超过 3 行",
                "添加表格展示对比数据",
                "重要数据加粗或使用引用格式"
            ],
            "seo_elements": [
                "在标题和首段包含核心关键词",
                "每个 H2 包含 1-2 个长尾关键词",
                "FAQ 中的问题使用问句形式"
            ]
        }

        return outline

    def suggestions_to_markdown(
        self,
        suggestions: List[OptimizationSuggestion]
    ) -> str:
        """将优化建议转换为 Markdown 格式"""
        lines = [
            "# GEO 优化建议报告\n",
            f"生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n",
            "---",
            "\n## 执行摘要\n",
            f"共生成 {len(suggestions)} 条优化建议：\n"
        ]

        # 按优先级分组
        by_priority = {}
        for s in suggestions:
            if s.priority.value not in by_priority:
                by_priority[s.priority.value] = []
            by_priority[s.priority.value].append(s)

        priority_order = ["critical", "high", "medium", "low"]
        priority_labels = {
            "critical": "🔴 紧急",
            "high": "🟠 高优先级",
            "medium": "🟡 中优先级",
            "low": "🟢 低优先级"
        }

        for priority in priority_order:
            if priority not in by_priority:
                continue

            lines.append(f"\n### {priority_labels[priority]}\n")

            for suggestion in by_priority[priority]:
                lines.extend([
                    f"\n#### {suggestion.title}\n",
                    f"**类别**: {suggestion.category.value}\n",
                    f"**问题**: {suggestion.current_issue}\n",
                    f"**建议**: {suggestion.recommended_action}\n",
                    f"**预估提升**: {suggestion.estimated_impact}\n",
                    f"**工作量**: {suggestion.effort}\n"
                ])

                if suggestion.example_before and suggestion.example_after:
                    lines.extend([
                        "\n**优化示例**:\n",
                        "> 修改前:\n",
                        f"> {suggestion.example_before}\n",
                        "\n> 修改后:\n",
                        f"> {suggestion.example_after}\n"
                    ])

                if suggestion.references:
                    lines.append("\n**参考资料**:\n")
                    for ref in suggestion.references:
                        lines.append(f"- {ref}\n")

        return "".join(lines)
