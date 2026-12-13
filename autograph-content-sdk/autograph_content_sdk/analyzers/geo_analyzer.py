"""
GEO（生成式引擎优化）分析引擎

针对 AI 搜索/对话平台的优化分析，评估内容被 AI 引用的潜力。
零外部依赖（仅用标准库 re）。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from .geo_config import ContentTypeConfig
from autograph_content_sdk.analyzers.chinese_text_stats import (
    readability_metrics,
    extract_entities_mixed,
    count_words_cn,
)

__all__ = ["GEOAnalyzer"]


class GEOAnalyzer:
    """
    GEO 分析器

    评估内容在 AI 搜索/对话平台（如豆包、ChatGPT、Claude、Gemini 等）中的引用潜力。

    评分维度：
    - 实体识别（30%）：人名、地名、机构、事件等实体密度
    - 引用友好度（25%）：FAQ结构、数据引用、来源标注
    - 结构化程度（25%）：标题层级、列表、代码块
    - 可读性（20%）：段落长度、专业术语解释

    支持内容类型：
    - article: 文章
    - post: 动态/短文
    - ad: 广告文案
    - email: 邮件
    - script: 视频脚本
    - summary: 摘要
    """

    # 默认权重配置（通用）
    DEFAULT_WEIGHTS = {
        "entity": 0.30,
        "citation": 0.25,
        "structure": 0.25,
        "readability": 0.20,
    }

    # 阈值配置
    MIN_WORD_COUNT = 300
    MIN_ENTITIES = 3
    MIN_FAQ_COUNT = 1
    MIN_DATA_REFERENCES = 1
    MAX_PARAGRAPH_LENGTH = 150

    def __init__(self, content_type: Optional[str] = None):
        """
        初始化 GEO 分析器

        Args:
            content_type: 内容类型（可选），支持 article/post/ad/email/script/summary
                         不指定则使用默认权重
        """
        self.entity_analyzer = _EntityRecognizer()
        self.content_type = content_type
        self._weights = ContentTypeConfig.get_weights(content_type) if content_type else self.DEFAULT_WEIGHTS.copy()

    def analyze(
        self,
        content: str,
        title: str = "",
        platform: Optional[str] = None,
        content_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        综合 GEO 分析

        Args:
            content: 待分析内容
            title: 标题（可选）
            platform: 目标平台（可选，如 'doubao', 'chatgpt', 'claude' 等）
            content_type: 内容类型（可选），支持 article/post/ad/email/script/summary
                         不指定则使用初始化时传入的类型

        Returns:
            包含以下字段的分析结果：
            {
                "score": int,              # 综合评分 0-100
                "grade": str,              # 等级 A/B/C/D/F
                "content_type": str,       # 内容类型
                "content_type_name": str,  # 内容类型名称
                "weights": dict,           # 使用的权重配置
                "entity_score": dict,       # 实体识别得分详情
                "citation_score": dict,     # 引用友好度得分详情
                "structure_score": dict,    # 结构化程度得分详情
                "readability_score": dict,  # 可读性得分详情
                "platform_scores": dict,    # 各平台适配得分
                "suggestions": list,        # 优化建议（含类型特定建议）
                "summary": str,             # 总体评价
            }
        """
        # 确定内容类型
        final_content_type = content_type or self.content_type

        # 获取权重配置
        weights = ContentTypeConfig.get_weights(final_content_type) if final_content_type else self._weights
        self._weights = weights  # 更新当前权重

        # 获取内容类型名称
        type_config = ContentTypeConfig.get_config(final_content_type) if final_content_type else None
        content_type_name = type_config["name"] if type_config else "通用"

        # 分项分析
        entity_analysis = self._analyze_entities(content)
        citation_analysis = self._analyze_citation_friendly(content)
        structure_analysis = self._analyze_structure(content)
        readability_analysis = self._analyze_readability(content, final_content_type)

        # 计算各维度得分（使用动态权重）
        entity_score = entity_analysis["score"]
        citation_score = citation_analysis["score"]
        structure_score = structure_analysis["score"]
        readability_score = readability_analysis["score"]

        # 综合评分（使用配置的权重）
        total_score = int(
            entity_score * weights["entity"]
            + citation_score * weights["citation"]
            + structure_score * weights["structure"]
            + readability_score * weights["readability"]
        )

        # 平台适配评分
        platform_scores = self._analyze_platforms(content, platform)

        # 生成建议（包含类型特定建议）
        suggestions = self._generate_suggestions({
            "entity": entity_analysis,
            "citation": citation_analysis,
            "structure": structure_analysis,
            "readability": readability_analysis,
        }, final_content_type)

        return {
            "score": total_score,
            "grade": self._get_grade(total_score),
            "content_type": final_content_type or "article",
            "content_type_name": content_type_name,
            "weights": weights,
            # 权重算式随响应返回，前端可直接展示（验收：总分 = 页面列出的权重算式）
            "formula": (
                "total_score = entity_score * {entity}"
                " + citation_score * {citation}"
                " + structure_score * {structure}"
                " + readability_score * {readability}"
            ).format(**weights),
            # 口径标注：本分为 GEO 口径（区别于 SEO 口径），避免同页多分无解释
            "scoring_scope": "GEO",
            "entity_score": entity_analysis,
            "citation_score": citation_analysis,
            "structure_score": structure_analysis,
            "readability_score": readability_analysis,
            "platform_scores": platform_scores,
            "suggestions": suggestions,
            "summary": self._generate_summary(total_score, entity_analysis, citation_analysis, content_type_name),
        }

    def _analyze_entities(self, content: str) -> Dict[str, Any]:
        """分析实体识别得分（中英混排，见 chinese_text_stats.extract_entities_mixed）"""
        # 用中英混排实体识别，替代旧的纯中文规则（修复英文品牌/AI平台/年份全漏=0）
        entities = extract_entities_mixed(content)

        # 按类型统计（brand/date/product/technology/person/location/organization/event）
        entity_types = {
            "person": 0,
            "location": 0,
            "organization": 0,
            "event": 0,
            "product": 0,
            "technology": 0,
            "brand": 0,
            "date": 0,
        }
        for entity in entities:
            entity_type = entity.get("type", "other")
            if entity_type in entity_types:
                entity_types[entity_type] += 1

        # 计算得分
        score = 0
        issues: List[str] = []

        total_entities = sum(entity_types.values())

        if total_entities == 0:
            issues.append("未识别到任何实体，AI 难以建立内容关联")
            score = 30
        elif total_entities < self.MIN_ENTITIES:
            issues.append(f"实体数量偏少（{total_entities}个），建议增加")
            score = 50
        else:
            # 实体密度评分（字符口径词数，修复中文按空格分词=1词导致密度失真）
            word_count = count_words_cn(content)["total_words"]
            entity_density = total_entities / word_count * 1000 if word_count > 0 else 0

            if entity_density >= 30:
                score = 100
            elif entity_density >= 20:
                score = 85
            elif entity_density >= 10:
                score = 70
            else:
                score = 60

        # 类型覆盖评分
        type_coverage = sum(1 for v in entity_types.values() if v > 0)
        if type_coverage >= 4:
            score = min(100, score + 5)

        return {
            "score": score,
            "total_entities": total_entities,
            "entity_types": entity_types,
            "type_coverage": type_coverage,
            "entities": entities[:20],  # 最多返回20个实体
            "issues": issues,
        }

    def _analyze_citation_friendly(self, content: str) -> Dict[str, Any]:
        """分析引用友好度"""
        score = 100
        issues: List[str] = []
        factors: Dict[str, Any] = {}

        # 1. FAQ 结构检测
        faq_pattern = r"(?:Q[：:]|问题[：:]|常见问题[：:])(.+?)(?:A[：:]|答案[：:]|回答[：:])(.+?)(?=\n\n|$)"
        faqs = re.findall(faq_pattern, content, re.DOTALL)
        factors["faq_count"] = len(faqs)

        if len(faqs) < self.MIN_FAQ_COUNT:
            issues.append("建议添加 FAQ 结构，方便 AI 提取问答信息")
            score -= 20

        # 2. 数据引用检测
        data_patterns = [
            r"\d+%",  # 百分比
            r"\d+万",  # 大数字
            r"\d+亿",
            r"\d+\.\d+",  # 小数
            r"20\d{2}年",  # 年份
            r"\d+月\d+日",  # 日期
        ]
        data_count = 0
        for pattern in data_patterns:
            data_count += len(re.findall(pattern, content))

        factors["data_references"] = data_count

        if data_count < self.MIN_DATA_REFERENCES:
            issues.append("建议添加具体数据（百分比、数字、年份等）增强可信度")
            score -= 15

        # 3. 来源标注检测
        source_patterns = [
            r"据[^\s]+显示",
            r"根据[^\s]+",
            r"来自[^\s]+",
            r"数据显示",
            r"研究表明",
            r"调查表明",
            r"来源[：:][^\n]+",
        ]
        source_count = 0
        for pattern in source_patterns:
            source_count += len(re.findall(pattern, content))

        factors["source_annotations"] = source_count

        if source_count == 0:
            issues.append("建议标注数据来源，增强引用可信度")
            score -= 10

        # 4. 定义术语检测
        definition_patterns = [
            r"是指[^\n]+",
            r"定义为[^\n]+",
            r"即[^\n，。]+",
            r"也就是说[^\n]+",
        ]
        definition_count = 0
        for pattern in definition_patterns:
            definition_count += len(re.findall(pattern, content))

        factors["definitions"] = definition_count

        # 5. 时间线/步骤检测
        timeline_patterns = [
            r"\d+[.、]\s*\S+",  # 1. 2. 3.
            r"首先[，、]?\S+",
            r"然后[，、]?\S+",
            r"最后[，、]?\S+",
        ]
        timeline_count = 0
        for pattern in timeline_patterns:
            timeline_count += len(re.findall(pattern, content))

        factors["timelines"] = timeline_count

        return {
            "score": max(0, score),
            "faq_count": len(faqs),
            "data_references": data_count,
            "source_annotations": source_count,
            "definitions": definition_count,
            "timelines": timeline_count,
            "issues": issues,
        }

    def _analyze_structure(self, content: str) -> Dict[str, Any]:
        """分析结构化程度"""
        score = 100
        issues: List[str] = []

        # 标题层级
        h1_count = len(re.findall(r"^# .+", content, re.MULTILINE))
        h2_count = len(re.findall(r"^## .+", content, re.MULTILINE))
        h3_count = len(re.findall(r"^### .+", content, re.MULTILINE))

        if h1_count == 0:
            issues.append("缺少主标题（H1），建议添加")
            score -= 15
        elif h1_count > 1:
            issues.append("主标题（H1）过多，建议只保留一个")
            score -= 5

        if h2_count == 0:
            issues.append("缺少子标题（H2），建议添加章节标题")
            score -= 10
        elif h2_count < 2:
            issues.append("子标题较少，建议增加章节划分")
            score -= 5

        # 列表结构
        list_count = len(re.findall(r"^\s*[-*+]\s+.+", content, re.MULTILINE))
        numbered_list = len(re.findall(r"^\s*\d+[.、]\s+.+", content, re.MULTILINE))

        if list_count + numbered_list == 0:
            issues.append("建议使用列表结构组织信息")
            score -= 10
        elif list_count + numbered_list < 3:
            issues.append("列表较少，建议增加列表以提高可读性")
            score -= 5

        # 代码块（技术内容适用）
        code_blocks = len(re.findall(r"```[\s\S]*?```", content))
        if code_blocks > 0:
            score = min(100, score + 5)  # 技术内容有代码块加分

        # 段落数量
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        if len(paragraphs) < 3:
            issues.append("段落过少，建议增加段落划分")
            score -= 10

        return {
            "score": max(0, score),
            "headings": {"h1": h1_count, "h2": h2_count, "h3": h3_count},
            "lists": list_count + numbered_list,
            "code_blocks": code_blocks,
            "paragraphs": len(paragraphs),
            "issues": issues,
        }

    def _analyze_readability(self, content: str, content_type: Optional[str] = None) -> Dict[str, Any]:
        """分析可读性（中英混排字符口径，见 chinese_text_stats）"""
        metrics = readability_metrics(content)
        word_count = metrics["word_count"]
        sentences = metrics["sentence_count"]

        if word_count == 0:
            return {"score": 0, "level": "unknown", "issues": ["内容为空"]}

        # N16：平均句长必须与页面展示的「字数」同源（字数 ÷ 句数）。
        # 原实现用 char_count（含标点）作分子，页面展示的 word_count 是
        # total_words ⇒ 同一页出现「81 字，平均句子长度 30.7」（92/3），
        # 与 81/3=27 自相矛盾。此处统一为 word_count / sentence_count。
        avg_sentence_len = word_count / sentences if sentences else 0.0

        score = 100
        issues: List[str] = []

        # 根据内容类型调整期望字数
        min_words = self.MIN_WORD_COUNT
        if content_type:
            min_range, max_range = ContentTypeConfig.get_word_count_range(content_type)
            min_words = min_range

        # 段落长度检查
        long_paragraphs = 0
        for para in content.split("\n\n"):
            if len(para) > self.MAX_PARAGRAPH_LENGTH * 5:
                long_paragraphs += 1

        if long_paragraphs > 0:
            issues.append(f"存在 {long_paragraphs} 个过长段落，建议拆分")
            score -= 15

        # 平均句子长度（字符口径：字符数 / 句数）
        max_sentence_len = 50
        if content_type == "post":
            max_sentence_len = 35  # 短文需要更短的句子
        elif content_type == "script":
            max_sentence_len = 45

        if avg_sentence_len > max_sentence_len:
            issues.append(f"句子过长（平均{avg_sentence_len:.1f}字符/句），建议缩短")
            score -= 20
        elif avg_sentence_len > max_sentence_len - 10:
            issues.append(f"句子偏长（平均{avg_sentence_len:.1f}字符/句），建议适当缩短")
            score -= 10

        # 内容长度（根据内容类型调整）
        type_name = "该" if not content_type else ContentTypeConfig.get_config(content_type)["name"]
        if word_count < min_words:
            issues.append(f"内容过短（{word_count}字），{type_name}类型建议至少{min_words}字")
            score -= 15

        # 术语解释检测
        term_explanations = len(re.findall(r"[（(][^（）()]+[）)]", content))
        if term_explanations > 0:
            score = min(100, score + 5)  # 有术语解释加分

        # 确定等级
        if score >= 90:
            level = "excellent"
        elif score >= 75:
            level = "good"
        elif score >= 60:
            level = "moderate"
        else:
            level = "poor"

        return {
            "score": max(0, score),
            "level": level,
            "word_count": word_count,
            "char_count": metrics["char_count"],
            "sentence_count": sentences,
            "avg_sentence_length": round(avg_sentence_len, 1),
            "avg_word_length": metrics["avg_word_length"],
            "term_explanations": term_explanations,
            "issues": issues,
        }

    def _analyze_platforms(self, content: str, target_platform: Optional[str] = None) -> Dict[str, Any]:
        """
        分析各平台的适配得分

        Args:
            content: 内容
            target_platform: 目标平台（如指定则只返回该平台得分）

        Returns:
            各平台适配得分 {
                "doubao": {"score": 85, "fit": "high", "tips": [...]},
                "chatgpt": {...},
                ...
            }
        """
        # 基础分析（字符口径词数）
        word_count = count_words_cn(content)["total_words"]
        has_faq = bool(re.search(r"(?:Q[：:]|问题[：:])", content))
        has_data = bool(re.search(r"\d+%|\d+万|\d+亿", content))
        has_definitions = bool(re.search(r"是指|定义为|即", content))
        has_lists = bool(re.search(r"^\s*[-*\d]+\s+", content, re.MULTILINE))

        # 各平台权重配置（已支持 14 个主流 AI 平台）
        platform_configs = {
            # 国内主流 AI 助手
            "doubao": {
                "name": "豆包",
                "weights": {"entity": 0.35, "structure": 0.30, "citation": 0.20, "readability": 0.15},
                "prefers": ["列表", "简洁表达", "实用建议"],
                "region": "CN",
            },
            "wenxin": {
                "name": "文心一言",
                "weights": {"entity": 0.35, "structure": 0.25, "citation": 0.25, "readability": 0.15},
                "prefers": ["中文语境", "结构化", "文化背景"],
                "region": "CN",
            },
            "kimi": {
                "name": "Kimi",
                "weights": {"entity": 0.30, "readability": 0.30, "citation": 0.25, "structure": 0.15},
                "prefers": ["长文本", "详细分析", "深度解读"],
                "region": "CN",
            },
            "qwen": {
                "name": "通义千问",
                "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
                "prefers": ["技术内容", "逻辑清晰", "代码示例"],
                "region": "CN",
            },
            "yuanbao": {
                "name": "腾讯元宝",
                "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
                "prefers": ["腾讯生态", "时效性", "社交属性"],
                "region": "CN",
            },
            "spark": {
                "name": "讯飞星火",
                "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
                "prefers": ["语音交互", "知识问答", "行业专业"],
                "region": "CN",
            },
            "tiangong": {
                "name": "天工 AI",
                "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
                "prefers": ["搜索增强", "智能写作", "知识图谱"],
                "region": "CN",
            },
            "hailuo": {
                "name": "海螺 AI",
                "weights": {"entity": 0.25, "readability": 0.35, "citation": 0.20, "structure": 0.20},
                "prefers": ["创意内容", "故事叙述", "情感共鸣"],
                "region": "CN",
            },
            "metaso": {
                "name": "秘塔搜索",
                "weights": {"entity": 0.35, "citation": 0.30, "structure": 0.20, "readability": 0.15},
                "prefers": ["学术引用", "数据支撑", "信息来源"],
                "region": "CN",
            },
            "deepseek": {
                "name": "DeepSeek",
                "weights": {"entity": 0.30, "citation": 0.30, "structure": 0.20, "readability": 0.20},
                "prefers": ["数据支撑", "逻辑清晰", "深度推理"],
                "region": "CN",
            },
            # 国际主流 AI 助手
            "chatgpt": {
                "name": "ChatGPT",
                "weights": {"entity": 0.25, "citation": 0.30, "readability": 0.25, "structure": 0.20},
                "prefers": ["结构化", "数据引用", "实用示例"],
                "region": "GLOBAL",
            },
            "claude": {
                "name": "Claude",
                "weights": {"entity": 0.30, "readability": 0.30, "citation": 0.25, "structure": 0.15},
                "prefers": ["详细解释", "清晰逻辑", "深度分析"],
                "region": "GLOBAL",
            },
            "gemini": {
                "name": "Gemini",
                "weights": {"entity": 0.30, "citation": 0.25, "structure": 0.25, "readability": 0.20},
                "prefers": ["多媒体", "结构化", "最新信息"],
                "region": "GLOBAL",
            },
            "perplexity": {
                "name": "Perplexity",
                "weights": {"entity": 0.35, "citation": 0.35, "structure": 0.15, "readability": 0.15},
                "prefers": ["最新数据", "来源标注", "实时信息"],
                "region": "GLOBAL",
            },
        }

        results = {}

        # 如果指定了目标平台，只分析该平台
        platforms_to_analyze = (
            {target_platform: platform_configs[target_platform]}
            if target_platform and target_platform in platform_configs
            else platform_configs
        )

        for platform_id, config in platforms_to_analyze.items():
            weights = config["weights"]

            # 计算各维度得分（简化计算，使用已有分析）
            entity_score = 100 if word_count > 500 else 70
            citation_score = 100 if (has_faq and has_data and has_definitions) else 70
            structure_score = 100 if has_lists else 60
            readability_score = 85

            # 加权计算平台得分
            platform_score = int(
                entity_score * weights["entity"]
                + citation_score * weights["citation"]
                + structure_score * weights["structure"]
                + readability_score * weights["readability"]
            )

            # 适配度评级
            if platform_score >= 85:
                fit = "high"
            elif platform_score >= 70:
                fit = "medium"
            else:
                fit = "low"

            results[platform_id] = {
                "name": config["name"],
                "score": platform_score,
                "fit": fit,
                "prefers": config["prefers"],
                "region": config.get("region", "GLOBAL"),
            }

        return results

    def _generate_suggestions(
        self,
        analyses: Dict[str, Dict],
        content_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """生成优化建议（包含内容类型特定建议）"""
        suggestions: List[Dict[str, Any]] = []

        # 通用建议
        # 实体识别建议
        if analyses["entity"]["score"] < 80:
            entity_count = analyses["entity"]["total_entities"]
            if entity_count < self.MIN_ENTITIES:
                suggestions.append({
                    "type": "entity",
                    "priority": "high",
                    "category": "实体识别",
                    "message": "实体数量偏少，建议增加人物、地点、机构等实体信息",
                    "action": "添加更多具体实体（人名、地点、品牌、事件等）",
                    "impact": "提升 AI 对内容的关联理解能力",
                })

            type_coverage = analyses["entity"]["type_coverage"]
            if type_coverage < 3:
                suggestions.append({
                    "type": "entity",
                    "priority": "medium",
                    "category": "实体识别",
                    "message": f"实体类型覆盖不足（{type_coverage}种），建议多元化",
                    "action": "在内容中增加不同类型的实体",
                    "impact": "增强内容在多领域的引用潜力",
                })

        # 引用友好度建议
        if analyses["citation"]["score"] < 80:
            if analyses["citation"]["faq_count"] < self.MIN_FAQ_COUNT:
                suggestions.append({
                    "type": "citation",
                    "priority": "high",
                    "category": "引用友好度",
                    "message": "缺少 FAQ 结构，建议添加问答形式的内容",
                    "action": "在内容结尾添加常见问题解答（Q&A）",
                    "impact": "FAQ 是 AI 最常引用的内容格式之一",
                })

            if analyses["citation"]["data_references"] < self.MIN_DATA_REFERENCES:
                suggestions.append({
                    "type": "citation",
                    "priority": "high",
                    "category": "引用友好度",
                    "message": "缺少具体数据支撑，建议添加统计数据",
                    "action": "添加百分比、数字、年份等具体数据",
                    "impact": "数据引用能显著提升内容的可信度和引用率",
                })

            if analyses["citation"]["source_annotations"] == 0:
                suggestions.append({
                    "type": "citation",
                    "priority": "medium",
                    "category": "引用友好度",
                    "message": "缺少来源标注，建议标注数据出处",
                    "action": "添加\"据XX显示\"、\"数据显示\"等来源说明",
                    "impact": "来源标注增强内容的可信度",
                })

        # 结构化建议
        if analyses["structure"]["score"] < 80:
            if analyses["structure"]["headings"]["h2"] < 2:
                suggestions.append({
                    "type": "structure",
                    "priority": "medium",
                    "category": "结构化程度",
                    "message": "章节标题偏少，建议增加子标题划分",
                    "action": "使用 ## 二级标题划分内容章节",
                    "impact": "清晰的标题结构帮助 AI 理解内容层次",
                })

            if analyses["structure"]["lists"] < 3:
                suggestions.append({
                    "type": "structure",
                    "priority": "medium",
                    "category": "结构化程度",
                    "message": "列表内容偏少，建议增加列表结构",
                    "action": "使用列表（- 或 1.）组织要点信息",
                    "impact": "列表是 AI 提取结构化信息的首选格式",
                })

        # 可读性建议
        if analyses["readability"]["score"] < 80:
            avg_len = analyses["readability"].get("avg_sentence_length", 0)
            max_len = 25 if content_type == "post" else 30
            if avg_len > max_len:
                suggestions.append({
                    "type": "readability",
                    "priority": "medium",
                    "category": "可读性",
                    "message": f"句子偏长（平均{avg_len:.1f}词），建议缩短",
                    "action": f"将长句拆分为短句，每句控制在 {max_len} 词以内",
                    "impact": "短句更易被 AI 理解和引用",
                })

            word_count = analyses["readability"].get("word_count", 0)
            min_words = ContentTypeConfig.get_config(content_type)["min_word_count"] if content_type else self.MIN_WORD_COUNT
            if word_count < min_words:
                suggestions.append({
                    "type": "readability",
                    "priority": "medium",
                    "category": "可读性",
                    "message": f"内容过短（{word_count}词），建议扩充",
                    "action": f"建议内容至少达到 {min_words} 词以提供足够上下文",
                    "impact": "足够的内容长度确保 AI 有足够信息进行引用",
                })

        # 内容类型特定建议
        if content_type:
            type_high_suggestions = ContentTypeConfig.get_type_specific_suggestions(content_type, "high_priority")
            type_medium_suggestions = ContentTypeConfig.get_type_specific_suggestions(content_type, "medium_priority")

            for action in type_high_suggestions:
                suggestions.append({
                    "type": "content_type",
                    "priority": "high",
                    "category": f"{ContentTypeConfig.get_config(content_type)['name']}优化",
                    # C-G5：message 必须是可直接展示的真实建议文本。
                    # 原实现前缀 [ARTICLE] 等内容类型占位符会原样透传到分析页
                    # （11 条建议中 6 条带占位），此处不再拼占位，内容类型改由
                    # content_type / category 字段承载。
                    "message": action,
                    "action": action,
                    "content_type": content_type,
                    "impact": "针对内容类型的特定优化建议",
                })

            for action in type_medium_suggestions:
                suggestions.append({
                    "type": "content_type",
                    "priority": "medium",
                    "category": f"{ContentTypeConfig.get_config(content_type)['name']}优化",
                    "message": action,
                    "action": action,
                    "content_type": content_type,
                    "impact": "针对内容类型的优化建议",
                })

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 2))

        return suggestions

    def _generate_summary(
        self,
        total_score: int,
        entity_analysis: Dict,
        citation_analysis: Dict,
        content_type_name: str = "通用"
    ) -> str:
        """生成总体评价"""
        if total_score >= 90:
            summary = f"内容 GEO 表现优秀，具有很高的 AI 引用潜力。"
        elif total_score >= 80:
            summary = f"内容 GEO 表现良好，稍加优化即可获得更好的 AI 引用效果。"
        elif total_score >= 70:
            summary = f"内容 GEO 表现中等，存在一些可优化的空间。"
        elif total_score >= 60:
            summary = f"内容 GEO 表现一般，需要进行针对性优化以提升 AI 引用率。"
        else:
            summary = f"内容 GEO 表现较差，建议从实体、引用、结构等多方面进行全面优化。"

        # 添加具体建议
        if entity_analysis["total_entities"] < self.MIN_ENTITIES:
            summary += " 实体信息较少是主要短板。"
        elif citation_analysis["faq_count"] == 0:
            summary += " 建议添加 FAQ 结构以提升引用率。"

        # 添加内容类型说明
        # C-G5：不用 [通用] 之类方括号占位前缀，改为自然中文句式，
        # 避免摘要被误当占位符展示。
        if content_type_name != "通用":
            summary = f"按{content_type_name}内容类型评估，{summary}"

        return summary

    def _get_grade(self, score: int) -> str:
        """根据得分获取等级"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        return "F"


# ---------------------------------------------------------------------------
# 内部实体识别模块
# ---------------------------------------------------------------------------


class _EntityRecognizer:
    """
    简易实体识别器

    基于规则的中文实体识别，支持：
    - 人名（常见姓氏+名字模式）
    - 地名（省/市/县/区后缀）
    - 机构名（公司/学校/医院等后缀）
    - 事件名（会议/活动/战争等）
    - 产品名
    - 技术术语

    后续可接入 NLP 服务（如 jieba）进行增强。
    """

    # 常见姓氏
    COMMON_SURNAMES = {
        "王", "李", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴",
        "徐", "孙", "胡", "朱", "高", "林", "何", "郭", "马", "罗",
        "梁", "宋", "郑", "谢", "韩", "唐", "冯", "于", "董", "萧",
        "程", "曹", "袁", "邓", "许", "傅", "沈", "曾", "彭", "吕",
    }

    # 地名后缀
    LOCATION_SUFFIXES = {
        "省", "市", "县", "区", "镇", "村", "街", "路", "道",
        "州", "都", "城", "岛", "山", "河", "江", "湖", "海",
    }

    # 机构后缀
    ORGANIZATION_SUFFIXES = {
        "公司", "集团", "厂", "店", "行", "社", "所", "院",
        "大学", "学院", "学校", "中学", "小学", "医院",
        "局", "部", "委", "办", "厅", "处", "队", "站",
        "银行", "酒店", "宾馆", "饭店", "餐厅", "商场",
    }

    # 事件后缀
    EVENT_SUFFIXES = {
        "会议", "论坛", "峰会", "大会", "展览", "展会",
        "战争", "革命", "运动", "事件", "活动", "比赛",
        "演唱会", "节日", "庆典", "仪式",
    }

    # 技术术语后缀
    TECH_SUFFIXES = {
        "技术", "系统", "平台", "框架", "协议", "标准",
        "算法", "模型", "引擎", "服务", "产品", "方案",
    }

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        提取文本中的实体

        Returns:
            实体列表 [{
                "text": str,      # 实体文本
                "type": str,      # 类型 (person/location/organization/event/technology)
                "start": int,     # 起始位置
                "end": int,       # 结束位置
            }]
        """
        entities = []

        # 提取人名
        entities.extend(self._extract_persons(text))

        # 提取地名
        entities.extend(self._extract_locations(text))

        # 提取机构名
        entities.extend(self._extract_organizations(text))

        # 提取事件名
        entities.extend(self._extract_events(text))

        # 提取技术术语
        entities.extend(self._extract_technologies(text))

        # 去重（按文本）
        seen = set()
        unique_entities = []
        for e in entities:
            if e["text"] not in seen and len(e["text"]) >= 2:
                seen.add(e["text"])
                unique_entities.append(e)

        return unique_entities

    def _extract_persons(self, text: str) -> List[Dict[str, Any]]:
        """提取人名"""
        entities = []
        # 姓氏 + 1-2 个汉字的名字
        pattern = rf"([{'|'.join(self.COMMON_SURNAMES)}][\u4e00-\u9fa5]{{1,2}})"
        for match in re.finditer(pattern, text):
            entities.append({
                "text": match.group(0),
                "type": "person",
                "start": match.start(),
                "end": match.end(),
            })
        return entities

    def _extract_locations(self, text: str) -> List[Dict[str, Any]]:
        """提取地名"""
        entities = []
        for suffix in self.LOCATION_SUFFIXES:
            # 2-4 个汉字 + 后缀
            pattern = rf"([\u4e00-\u9fa5]{{2,4}}{suffix})"
            for match in re.finditer(pattern, text):
                entities.append({
                    "text": match.group(0),
                    "type": "location",
                    "start": match.start(),
                    "end": match.end(),
                })
        return entities

    def _extract_organizations(self, text: str) -> List[Dict[str, Any]]:
        """提取机构名"""
        entities = []
        for suffix in self.ORGANIZATION_SUFFIXES:
            # 2-6 个汉字 + 后缀
            pattern = rf"([\u4e00-\u9fa5]{{2,6}}{suffix})"
            for match in re.finditer(pattern, text):
                entities.append({
                    "text": match.group(0),
                    "type": "organization",
                    "start": match.start(),
                    "end": match.end(),
                })
        return entities

    def _extract_events(self, text: str) -> List[Dict[str, Any]]:
        """提取事件名"""
        entities = []
        for suffix in self.EVENT_SUFFIXES:
            # 2-6 个汉字 + 后缀
            pattern = rf"([\u4e00-\u9fa5]{{2,6}}{suffix})"
            for match in re.finditer(pattern, text):
                entities.append({
                    "text": match.group(0),
                    "type": "event",
                    "start": match.start(),
                    "end": match.end(),
                })
        return entities

    def _extract_technologies(self, text: str) -> List[Dict[str, Any]]:
        """提取技术术语"""
        entities = []
        for suffix in self.TECH_SUFFIXES:
            # 2-8 个汉字 + 后缀
            pattern = rf"([\u4e00-\u9fa5]{{2,8}}{suffix})"
            for match in re.finditer(pattern, text):
                entities.append({
                    "text": match.group(0),
                    "type": "technology",
                    "start": match.start(),
                    "end": match.end(),
                })
        return entities


# 兼容原项目全局单例写法
_geo_analyzer: Optional[GEOAnalyzer] = None


def get_geo_analyzer() -> GEOAnalyzer:
    """获取 GEO 分析器实例"""
    return GEOAnalyzer()
