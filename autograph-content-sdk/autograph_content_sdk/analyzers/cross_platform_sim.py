"""
跨平台模拟器

模拟内容在各 AI 平台（豆包、ChatGPT、Claude、Gemini 等）中的展示效果。
零外部依赖。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

__all__ = ["CrossPlatformSimulator"]


class CrossPlatformSimulator:
    """
    跨平台内容模拟器

    模拟内容在各大 AI 搜索/对话平台中的展示格式，
    帮助用户了解内容适配情况。
    """

    # 平台配置
    PLATFORM_CONFIGS = {
        "doubao": {
            "name": "豆包",
            "provider": "字节跳动",
            "max_input": 32000,
            "prefers_format": ["列表", "简洁", "结构化"],
            "citation_style": "简洁摘要式",
            "strengths": ["列表结构", "数据支撑", "清晰层次"],
        },
        "deepseek": {
            "name": "DeepSeek",
            "provider": "深度求索",
            "max_input": 64000,
            "prefers_format": ["技术分析", "逻辑清晰", "数据驱动"],
            "citation_style": "引用标注式",
            "strengths": ["深度分析", "逻辑严谨", "引用丰富"],
        },
        "chatgpt": {
            "name": "ChatGPT",
            "provider": "OpenAI",
            "max_input": 128000,
            "prefers_format": ["段落+列表", "数据引用", "专业分析"],
            "citation_style": "参考式",
            "strengths": ["结构清晰", "引用规范", "分析全面"],
        },
        "claude": {
            "name": "Claude",
            "provider": "Anthropic",
            "max_input": 200000,
            "prefers_format": ["详细解释", "长文本", "上下文完整"],
            "citation_style": "综合分析式",
            "strengths": ["详细阐述", "逻辑清晰", "上下文理解"],
        },
        "gemini": {
            "name": "Gemini",
            "provider": "Google",
            "max_input": 1000000,
            "prefers_format": ["多媒体", "结构化", "最新信息"],
            "citation_style": "来源标注式",
            "strengths": ["多模态", "实时信息", "结构化输出"],
        },
        "perplexity": {
            "name": "Perplexity",
            "provider": "Perplexity AI",
            "max_input": 500000,
            "prefers_format": ["事实导向", "来源标注", "最新数据"],
            "citation_style": "实时引用式",
            "strengths": ["实时信息", "来源透明", "数据准确"],
        },
        "kimi": {
            "name": "Kimi",
            "provider": "月之暗面",
            "max_input": 200000,
            "prefers_format": ["长文本", "详细分析", "案例丰富"],
            "citation_style": "综合引用式",
            "strengths": ["超长上下文", "详细分析", "案例支撑"],
        },
        "wenxin": {
            "name": "文心一言",
            "provider": "百度",
            "max_input": 32000,
            "prefers_format": ["中文语境", "结构化", "专业术语"],
            "citation_style": "引用摘要式",
            "strengths": ["中文理解", "专业知识", "结构清晰"],
        },
        "qwen": {
            "name": "通义千问",
            "provider": "阿里",
            "max_input": 32000,
            "prefers_format": ["技术内容", "逻辑清晰", "实用导向"],
            "citation_style": "参考式",
            "strengths": ["技术深度", "逻辑严谨", "实用性强"],
        },
        "yuanbao": {
            "name": "腾讯元宝",
            "provider": "腾讯",
            "max_input": 32000,
            "prefers_format": ["腾讯生态", "时效性", "社交属性"],
            "citation_style": "综合式",
            "strengths": ["生态联动", "时效性强", "互动性好"],
        },
        "spark": {
            "name": "讯飞星火",
            "provider": "科大讯飞",
            "max_input": 32000,
            "prefers_format": ["语音交互", "知识问答", "行业专业"],
            "citation_style": "引用标注式",
            "strengths": ["语音识别", "行业报告", "智能客服"],
        },
        "tiangong": {
            "name": "天工 AI",
            "provider": "昆仑万维",
            "max_input": 32000,
            "prefers_format": ["搜索增强", "智能写作", "知识图谱"],
            "citation_style": "引用摘要式",
            "strengths": ["AI 搜索", "知识图谱", "内容创作"],
        },
        "metaso": {
            "name": "秘塔搜索",
            "provider": "秘塔科技",
            "max_input": 32000,
            "prefers_format": ["学术引用", "数据支撑", "信息来源"],
            "citation_style": "学术引用式",
            "strengths": ["学术搜索", "信息聚合", "知识整理"],
        },
        "hailuoai": {
            # N15：原为 name="Claude AI" / provider="字节跳动"，与同表 claude 条目
            # （Anthropic）重复出现且归属错标。海螺 AI 的真实归属是 MiniMax；
            # 字节跳动的对话产品是豆包（doubao）。
            "name": "海螺 AI",
            "provider": "MiniMax",
            "max_input": 32000,
            "prefers_format": ["创意内容", "故事叙述", "情感共鸣"],
            "citation_style": "创意式",
            "strengths": ["创意写作", "故事生成", "营销文案"],
        },
        "youcom": {
            "name": "You.com",
            "provider": "You.com",
            "max_input": 32000,
            "prefers_format": ["搜索增强", "知识图谱", "个性化"],
            "citation_style": "引用标注式",
            "strengths": ["AI 搜索", "知识整理", "创意写作"],
        },
    }

    def __init__(self):
        pass

    def simulate(
        self,
        content: str,
        title: str = "",
        platform: str = "doubao"
    ) -> Dict[str, Any]:
        """
        模拟内容在指定平台的展示效果

        Args:
            content: 内容文本
            title: 标题
            platform: 平台 ID

        Returns:
            模拟结果 {
                "platform": str,
                "preview": str,
                "fit_score": int,
                "issues": list,
                "suggestions": list,
                "rendered_sections": list,
            }
        """
        config = self.PLATFORM_CONFIGS.get(platform, self.PLATFORM_CONFIGS["doubao"])

        # 分析内容结构
        sections = self._parse_sections(content, title)

        # 计算适配得分
        fit_score = self._calculate_fit_score(sections, config)

        # 生成问题和建议
        issues, suggestions = self._analyze_fit_issues(sections, config)

        # 生成预览格式
        preview = self._render_preview(sections, config, title)

        return {
            "platform": platform,
            "platform_name": config["name"],
            "provider": config["provider"],
            "preview": preview,
            "fit_score": fit_score,
            "fit_level": self._score_to_level(fit_score),
            "issues": issues,
            "suggestions": suggestions,
            "rendered_sections": sections,
            "config": {
                "max_input": config["max_input"],
                "citation_style": config["citation_style"],
                "prefers_format": config["prefers_format"],
            },
        }

    def simulate_all(
        self,
        content: str,
        title: str = ""
    ) -> Dict[str, Any]:
        """
        模拟内容在所有平台的展示效果

        Returns:
            所有平台的模拟结果
        """
        results = {}
        for platform_id in self.PLATFORM_CONFIGS:
            results[platform_id] = self.simulate(content, title, platform_id)

        # 按适配度排序
        sorted_results = sorted(
            results.items(),
            key=lambda x: x[1]["fit_score"],
            reverse=True
        )

        return {
            "results": dict(sorted_results),
            "best_platform": sorted_results[0][0] if sorted_results else None,
            "avg_score": sum(r["fit_score"] for r in results.values()) / len(results) if results else 0,
        }

    def compare(
        self,
        content: str,
        title: str = "",
        platforms: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        多平台对比

        Args:
            content: 内容文本
            title: 标题
            platforms: 平台 ID 列表

        Returns:
            对比结果
        """
        if platforms is None:
            platforms = list(self.PLATFORM_CONFIGS.keys())[:5]  # 默认前5个

        results = []
        for platform in platforms:
            if platform in self.PLATFORM_CONFIGS:
                sim_result = self.simulate(content, title, platform)
                results.append({
                    "platform": platform,
                    "name": sim_result["platform_name"],
                    "fit_score": sim_result["fit_score"],
                    "fit_level": sim_result["fit_level"],
                    "issues": sim_result["issues"],
                    "preview": sim_result["preview"][:200] + "..." if len(sim_result["preview"]) > 200 else sim_result["preview"],
                })

        # 按得分排序
        results.sort(key=lambda x: x["fit_score"], reverse=True)

        return {
            "results": results,
            "best_platform": results[0]["platform"] if results else None,
            "content_length": len(content),
            "word_count": len(content.split()),
        }

    def _parse_sections(
        self,
        content: str,
        title: str = ""
    ) -> Dict[str, Any]:
        """解析内容结构"""
        sections = {
            "title": title,
            "has_title": bool(title),
            "headings": [],
            "paragraphs": [],
            "lists": [],
            "faq": [],
            "data_references": [],
            "code_blocks": [],
            "entities": [],
            "word_count": len(content.split()),
            "has_conclusion": False,
        }

        # 提取标题
        h1_matches = re.findall(r"^# (.+)", content, re.MULTILINE)
        h2_matches = re.findall(r"^## (.+)", content, re.MULTILINE)
        h3_matches = re.findall(r"^### (.+)", content, re.MULTILINE)

        sections["headings"] = {
            "h1": h1_matches,
            "h2": h2_matches,
            "h3": h3_matches,
            "total": len(h1_matches) + len(h2_matches) + len(h3_matches),
        }

        # 提取列表
        bullet_items = re.findall(r"^\s*[-*+]\s+(.+)", content, re.MULTILINE)
        numbered_items = re.findall(r"^\s*\d+[.、]\s+(.+)", content, re.MULTILINE)
        sections["lists"] = {
            "bullet": bullet_items,
            "numbered": numbered_items,
            "total": len(bullet_items) + len(numbered_items),
        }

        # 提取 FAQ
        faq_pattern = r"(?:Q[：:]?\s*(.+?)(?:\n|$))|(?:问题[：:]?\s*(.+?)(?:\n|$))"
        faq_matches = re.findall(faq_pattern, content, re.IGNORECASE)
        sections["faq"] = [q[0] or q[1] for q in faq_matches if q[0] or q[1]]

        # 提取数据引用
        data_patterns = [
            r"\d+%",  # 百分比
            r"\d+万",
            r"\d+亿",
            r"\d+\.\d+",
            r"20\d{2}年\d{1,2}月",
        ]
        sections["data_references"] = []
        for pattern in data_patterns:
            sections["data_references"].extend(re.findall(pattern, content))

        # 提取代码块
        sections["code_blocks"] = re.findall(r"```[\s\S]*?```", content)

        # 检查结尾是否有总结
        conclusion_keywords = ["总之", "综上所述", "总结", "最后", "综上所述"]
        sections["has_conclusion"] = any(kw in content for kw in conclusion_keywords)

        # 提取实体（简化版）
        entity_patterns = [
            (r"[A-Z][a-z]+ [A-Z][a-z]+", "person"),  # 英文人名
            (r"[\u4e00-\u9fa5]{2,4}(?:公司|集团|医院|学校|银行)", "organization"),  # 中文机构
        ]
        for pattern, entity_type in entity_patterns:
            matches = re.findall(pattern, content)
            sections["entities"].extend([{"text": m, "type": entity_type} for m in matches])

        return sections

    def _calculate_fit_score(
        self,
        sections: Dict[str, Any],
        config: Dict[str, Any]
    ) -> int:
        """计算平台适配得分"""
        score = 60  # 基础分

        # 标题检查
        if sections["has_title"]:
            score += 10

        # 标题层级
        if sections["headings"]["total"] >= 3:
            score += 10
        elif sections["headings"]["total"] >= 1:
            score += 5

        # 列表结构
        if sections["lists"]["total"] >= 3:
            score += 10
        elif sections["lists"]["total"] >= 1:
            score += 5

        # FAQ 结构
        if len(sections["faq"]) >= 2:
            score += 15
        elif len(sections["faq"]) >= 1:
            score += 10

        # 数据引用
        if len(sections["data_references"]) >= 3:
            score += 15
        elif len(sections["data_references"]) >= 1:
            score += 10

        # 实体密度
        if len(sections["entities"]) >= 5:
            score += 10
        elif len(sections["entities"]) >= 2:
            score += 5

        # 结尾总结
        if sections["has_conclusion"]:
            score += 5

        # 内容长度
        word_count = sections["word_count"]
        if word_count >= 500:
            score += 5
        elif word_count < 300:
            score -= 10

        return min(100, max(0, score))

    def _analyze_fit_issues(
        self,
        sections: Dict[str, Any],
        config: Dict[str, Any]
    ) -> tuple[List[str], List[str]]:
        """分析适配问题和建议"""
        issues = []
        suggestions = []

        if not sections["has_title"]:
            issues.append("缺少标题")
            suggestions.append("添加标题以提高 AI 理解")

        if sections["headings"]["total"] < 2:
            issues.append("标题层级不足")
            suggestions.append("使用 ## 二级标题划分章节")

        if sections["lists"]["total"] < 3:
            issues.append("列表内容偏少")
            suggestions.append("使用列表（- 或 1.）组织要点")

        if len(sections["faq"]) == 0:
            issues.append("缺少 FAQ 结构")
            suggestions.append("添加常见问题解答（Q&A）")

        if len(sections["data_references"]) < 2:
            issues.append("数据引用不足")
            suggestions.append("添加具体数据和统计数字")

        if len(sections["entities"]) < 3:
            issues.append("实体信息偏少")
            suggestions.append("增加人物、地点、机构等实体信息")

        if sections["word_count"] < 500:
            issues.append("内容长度不足")
            suggestions.append("扩充内容至 500 词以上")

        return issues, suggestions

    def _render_preview(
        self,
        sections: Dict[str, Any],
        config: Dict[str, Any],
        title: str = ""
    ) -> str:
        """渲染预览格式"""
        lines = []

        # 标题
        if sections["title"]:
            lines.append(f"# {sections['title']}")
        elif title:
            lines.append(f"# {title}")
        else:
            lines.append("# 内容标题")

        lines.append("")

        # 如果有 H1 标题，保留
        if sections["headings"]["h1"]:
            lines.append(f"## {sections['headings']['h1'][0]}")
            lines.append("")

        # 如果有 H2 标题，保留前两个
        for h2 in sections["headings"]["h2"][:2]:
            lines.append(f"### {h2}")
            lines.append("")

        # 列表内容
        if sections["lists"]["bullet"]:
            for item in sections["lists"]["bullet"][:5]:
                lines.append(f"- {item}")
            lines.append("")

        # 数据引用
        if sections["data_references"]:
            lines.append(f"**关键数据**: {', '.join(sections['data_references'][:3])}")
            lines.append("")

        # FAQ
        if sections["faq"]:
            lines.append("### 常见问题")
            for q in sections["faq"][:3]:
                lines.append(f"**Q: {q}**")
                lines.append("A: ...")
                lines.append("")

        # 平台适配说明
        lines.append("---")
        lines.append(f"📱 **{config['name']} 适配说明**")
        lines.append(f"推荐格式: {', '.join(config['prefers_format'][:3])}")
        lines.append(f"引用风格: {config['citation_style']}")

        return "\n".join(lines)

    def _score_to_level(self, score: int) -> str:
        """分数转等级"""
        if score >= 85:
            return "high"
        elif score >= 70:
            return "medium"
        return "low"

    def get_platform_info(self, platform: str) -> Optional[Dict[str, Any]]:
        """获取平台信息"""
        if platform in self.PLATFORM_CONFIGS:
            config = self.PLATFORM_CONFIGS[platform].copy()
            config["id"] = platform
            return config
        return None

    def list_platforms(self) -> List[Dict[str, Any]]:
        """列出所有支持的平台"""
        return [
            {"id": pid, **config}
            for pid, config in self.PLATFORM_CONFIGS.items()
        ]


# 兼容原项目全局单例写法
_cross_platform_simulator: Optional[CrossPlatformSimulator] = None


def get_cross_platform_simulator() -> CrossPlatformSimulator:
    """获取跨平台模拟器实例"""
    return CrossPlatformSimulator()
