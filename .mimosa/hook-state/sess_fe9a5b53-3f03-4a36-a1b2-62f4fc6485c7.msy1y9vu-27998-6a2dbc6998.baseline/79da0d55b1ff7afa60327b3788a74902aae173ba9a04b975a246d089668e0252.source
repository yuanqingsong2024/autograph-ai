"""
GEO 内容类型配置

针对不同内容类型定义不同的评估权重和优化策略。
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any

__all__ = ["ContentTypeConfig", "CONTENT_TYPE_PRESETS"]


class ContentTypeConfig:
    """
    内容类型配置类

    定义 6 种内容类型的 GEO 评估权重和优化策略。
    """

    # 预定义内容类型
    ARTICLE = "article"
    POST = "post"
    AD = "ad"
    EMAIL = "email"
    SCRIPT = "script"
    SUMMARY = "summary"

    # 默认权重
    DEFAULT_WEIGHTS = {
        "entity": 0.30,
        "citation": 0.25,
        "structure": 0.25,
        "readability": 0.20,
    }

    # 内容类型预设
    CONTENT_TYPE_PRESETS: Dict[str, Dict[str, Any]] = {
        ARTICLE: {
            "name": "文章",
            "description": "长篇深度文章和博客内容",
            "weights": {
                "entity": 0.30,
                "citation": 0.25,
                "structure": 0.25,
                "readability": 0.20,
            },
            "focus": ["数据引用", "结构清晰", "专业深度", "案例分析"],
            "min_word_count": 800,
            "suggestions": {
                "high_priority": [
                    "添加详细的数据支撑和统计数字",
                    "使用多级标题组织内容结构",
                    "添加 FAQ 常见问题解答",
                ],
                "medium_priority": [
                    "增加相关实体（人名、地名、机构）的提及",
                    "添加时间线和事件描述",
                    "使用列表和图表展示要点",
                ],
            },
        },
        POST: {
            "name": "动态/短文",
            "description": "社交媒体动态和短内容",
            "weights": {
                "entity": 0.35,
                "citation": 0.20,
                "structure": 0.20,
                "readability": 0.25,
            },
            "focus": ["实体精准", "简洁有力", "互动性", "时效性"],
            "min_word_count": 100,
            "max_word_count": 500,
            "suggestions": {
                "high_priority": [
                    "包含明确的实体信息（品牌、产品、人物）",
                    "使用热门话题标签",
                    "简洁有力的开头吸引注意",
                ],
                "medium_priority": [
                    "添加数据支撑（如：90%的用户...）",
                    "使用问句增加互动",
                    "包含行动号召（CTA）",
                ],
            },
        },
        AD: {
            "name": "广告文案",
            "description": "营销广告和推广文案",
            "weights": {
                "entity": 0.35,
                "citation": 0.30,
                "structure": 0.15,
                "readability": 0.20,
            },
            "focus": ["品牌实体", "号召性用语", "情感共鸣", "数据证明"],
            "min_word_count": 50,
            "max_word_count": 300,
            "suggestions": {
                "high_priority": [
                    "明确品牌和产品名称",
                    "添加具体的数据证明（转化率、用户数等）",
                    "包含强烈的行动号召（立即购买、限时优惠）",
                ],
                "medium_priority": [
                    "使用情感化的表达",
                    "突出差异化卖点",
                    "添加社会认同（用户评价、案例）",
                ],
            },
        },
        EMAIL: {
            "name": "邮件",
            "description": "营销邮件和商务沟通",
            "weights": {
                "entity": 0.25,
                "citation": 0.20,
                "structure": 0.30,
                "readability": 0.25,
            },
            "focus": ["清晰结构", "要点突出", "专业语气", "行动明确"],
            "min_word_count": 100,
            "max_word_count": 800,
            "suggestions": {
                "high_priority": [
                    "主题行包含关键词和价值主张",
                    "正文结构清晰（引言-要点-结语）",
                    "明确的行动按钮或回复指引",
                ],
                "medium_priority": [
                    "开头直接点明目的",
                    "使用列表突出关键信息",
                    "添加签名和联系信息",
                ],
            },
        },
        SCRIPT: {
            "name": "视频脚本",
            "description": "视频脚本和演讲稿",
            "weights": {
                "entity": 0.30,
                "citation": 0.20,
                "structure": 0.30,
                "readability": 0.20,
            },
            "focus": ["节奏感", "口语化", "视觉化表达", "时间控制"],
            "min_word_count": 300,
            "suggestions": {
                "high_priority": [
                    "开头有吸引力（hook）",
                    "结构清晰（开场-主体-结尾）",
                    "添加场景描述和视觉提示",
                ],
                "medium_priority": [
                    "使用短句便于口播",
                    "关键信息重复强调",
                    "包含字幕友好的表达",
                ],
            },
        },
        SUMMARY: {
            "name": "摘要",
            "description": "内容摘要和概述",
            "weights": {
                "entity": 0.25,
                "citation": 0.35,
                "structure": 0.20,
                "readability": 0.20,
            },
            "focus": ["核心观点", "数据支撑", "简洁凝练", "逻辑清晰"],
            "min_word_count": 100,
            "max_word_count": 500,
            "suggestions": {
                "high_priority": [
                    "提炼核心观点和关键结论",
                    "包含最重要的数据引用",
                    "逻辑清晰，层次分明",
                ],
                "medium_priority": [
                    "使用 bullet points 列出要点",
                    "添加一句话总结",
                    "包含关键实体和概念",
                ],
            },
        },
    }

    @classmethod
    def get_content_types(cls) -> List[Dict[str, str]]:
        """获取所有内容类型选项（用于 UI 下拉框）"""
        return [
            {
                "value": key,
                "label": config["name"],
                "description": config["description"],
            }
            for key, config in cls.CONTENT_TYPE_PRESETS.items()
        ]

    @classmethod
    def get_config(cls, content_type: str) -> Optional[Dict[str, Any]]:
        """获取指定内容类型的配置"""
        return cls.CONTENT_TYPE_PRESETS.get(content_type)

    @classmethod
    def get_weights(cls, content_type: str) -> Dict[str, float]:
        """获取指定内容类型的评估权重"""
        config = cls.get_config(content_type)
        if config:
            return config["weights"]
        return cls.DEFAULT_WEIGHTS.copy()

    @classmethod
    def get_focus_areas(cls, content_type: str) -> List[str]:
        """获取指定内容类型的关注领域"""
        config = cls.get_config(content_type)
        if config:
            return config.get("focus", [])
        return []

    @classmethod
    def get_type_specific_suggestions(
        cls,
        content_type: str,
        priority: str = "high_priority"
    ) -> List[str]:
        """获取指定内容类型的优化建议"""
        config = cls.get_config(content_type)
        if config:
            suggestions = config.get("suggestions", {})
            return suggestions.get(priority, [])
        return []

    @classmethod
    def validate_content_type(cls, content_type: str) -> bool:
        """验证内容类型是否有效"""
        return content_type in cls.CONTENT_TYPE_PRESETS

    @classmethod
    def get_word_count_range(cls, content_type: str) -> tuple:
        """获取指定内容类型的推荐字数范围"""
        config = cls.get_config(content_type)
        if config:
            min_count = config.get("min_word_count", 100)
            max_count = config.get("max_word_count", 5000)
            return (min_count, max_count)
        return (100, 5000)
