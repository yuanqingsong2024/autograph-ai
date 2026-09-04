"""Skill 注册表 - 意图路由与动态加载。"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any

from .loader import SkillLoader
from .types import LoadLevel, RouteMatch, Skill, SkillMetadata

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class IntentRouter:
    """意图路由 - 将自然语言映射到最佳 Skill。"""

    def __init__(self, loader: SkillLoader):
        self.loader = loader

        # 预设关键词模式 (可扩展)
        self._keyword_patterns: dict[str, list[str]] = {
            "seo-analysis": [
                r"seo",
                r"搜索引擎优化",
                r"关键词",
                r"排名",
                r"meta",
                r"搜索.*分析",
            ],
            "geo-optimization": [
                r"geo",
                r"生成式引擎",
                r"e-e-a-t",
                r"权威性",
                r"可信度",
                r"结构化数据",
                r"schema",
                r"ai.*搜索",
                r"搜索引擎.*ai",
            ],
            "content-generation": [
                r"生成内容",
                r"生成.*文章",
                r"写文章",
                r"创作",
                r"ai.*生成",
                r"内容.*生成",
                r"文章.*生成",
            ],
            "content-rewrite": [
                r"改写",
                r"优化内容",
                r"润色",
                r"重写",
                r"文章.*优化",
            ],
            "multi-platform-publish": [
                r"发布",
                r"多平台",
                r"公众号",
                r"微博",
                r"知乎",
                r"小红书",
                r"同步",
                r"分发",
            ],
            "competitor-analysis": [
                r"竞品",
                r"竞争对手",
                r"分析.*对手",
                r"市场.*分析",
            ],
            "keyword-research": [
                r"关键词.*研究",
                r"关键词.*挖掘",
                r"长尾关键词",
                r"搜索趋势",
            ],
            "website-audit": [
                r"网站.*审计",
                r"网站.*检测",
                r"技术.*seo",
                r"健康.*检查",
            ],
        }

    def route(self, intent: str) -> RouteMatch | None:
        """将意图路由到最佳匹配的 Skill。

        Args:
            intent: 自然语言描述的任务

        Returns:
            匹配结果，包含置信度
        """
        intent_lower = intent.lower()
        candidates: list[tuple[str, float, str]] = []  # (skill_name, confidence, reason)

        matched_names: set[str] = set()

        for skill_name, patterns in self._keyword_patterns.items():
            for pattern in patterns:
                if re.search(pattern, intent_lower, re.IGNORECASE):
                    if skill_name not in matched_names:
                        confidence = min(0.9, 0.5 + 0.1 * len(patterns))
                        candidates.append((skill_name, confidence, f"关键词匹配: {pattern}"))
                        matched_names.add(skill_name)
                    break

        # 2. 描述语义匹配
        all_metadata = self.loader.get_all_metadata()
        for metadata in all_metadata:
            if metadata.name in matched_names:
                continue

            # 计算描述相似度 (简单词重叠)
            desc_words = set(metadata.description.lower().split())
            intent_words = set(intent_lower.split())
            overlap = len(desc_words & intent_words)

            if overlap >= 1:
                confidence = min(0.7, 0.3 + 0.1 * overlap)
                candidates.append((metadata.name, confidence, f"描述匹配: {overlap}个词重叠"))

        # 3. 返回最佳匹配
        if not candidates:
            logger.debug(f"未找到匹配 Skill: {intent}")
            return None

        candidates.sort(key=lambda x: x[1], reverse=True)
        best_name, best_confidence, best_reason = candidates[0]

        # 获取完整 Skill 元数据
        metadata = self.loader.get_skill_metadata(best_name)
        if not metadata:
            return None

        return RouteMatch(
            skill=metadata,
            confidence=best_confidence,
            reason=best_reason,
        )

    def get_all_matches(self, intent: str, threshold: float = 0.3) -> list[RouteMatch]:
        """获取所有高于阈值的匹配。

        Args:
            intent: 自然语言意图
            threshold: 置信度阈值

        Returns:
            所有匹配结果列表
        """
        intent_lower = intent.lower()
        matches: list[RouteMatch] = []

        for skill_metadata in self.loader.get_all_metadata():
            confidence = self._calculate_confidence(intent_lower, skill_metadata)
            if confidence >= threshold:
                matches.append(RouteMatch(
                    skill=skill_metadata,
                    confidence=confidence,
                    reason="语义匹配",
                ))

        matches.sort(key=lambda x: x.confidence, reverse=True)
        return matches

    def _calculate_confidence(self, intent: str, metadata: SkillMetadata) -> float:
        """计算意图与 Skill 的匹配置信度。"""
        confidence = 0.0

        # 关键词匹配
        skill_patterns = self._keyword_patterns.get(metadata.name, [])
        for pattern in skill_patterns:
            if re.search(pattern, intent, re.IGNORECASE):
                confidence = max(confidence, 0.6)
                break

        # 描述词重叠
        desc_words = set(metadata.description.lower().split())
        intent_words = set(intent.split())
        overlap = len(desc_words & intent_words)
        confidence = max(confidence, min(0.5, 0.2 + 0.05 * overlap))

        return confidence


class SkillRegistry:
    """Skill 注册表 - 管理 Skills 生命周期和路由。"""

    def __init__(self, loader: SkillLoader):
        self.loader = loader
        self.router = IntentRouter(loader)

        # 动态 Skill (运行时注册的)
        self._dynamic_skills: dict[str, Skill] = {}

        # 路由历史 (用于学习)
        self._route_history: list[tuple[str, str, float]] = []

    def initialize(self, root_dir: str | Path) -> int:
        """初始化注册表 - 预加载所有 Skills。

        Args:
            root_dir: 项目根目录

        Returns:
            加载的 Skills 数量
        """
        return self.loader.preload(root_dir)

    def route_intent(self, intent: str) -> SkillMetadata | None:
        """路由自然语言意图到最佳 Skill。

        Args:
            intent: 自然语言任务描述

        Returns:
            匹配的 Skill 元数据
        """
        match = self.router.route(intent)
        if match:
            self._route_history.append((intent, match.skill.name, match.confidence))
            return match.skill
        return None

    def load_skill(self, skill_name: str, level: LoadLevel = LoadLevel.CONTENT) -> Skill | None:
        """加载指定 Skill。

        Args:
            skill_name: Skill 名称
            level: 加载层级

        Returns:
            完整 Skill 对象
        """
        # 优先检查动态 Skills
        if skill_name in self._dynamic_skills:
            return self._dynamic_skills[skill_name]

        return self.loader.load_skill(skill_name, level)

    def register_dynamic(self, skill: Skill) -> None:
        """注册动态 Skill (运行时创建)。

        Args:
            skill: Skill 对象
        """
        self._dynamic_skills[skill.metadata.name] = skill
        logger.info(f"注册动态 Skill: {skill.metadata.name}")

    def get_route_suggestions(self, intent: str) -> list[dict[str, Any]]:
        """获取路由建议列表。

        Args:
            intent: 自然语言意图

        Returns:
            建议列表，每项包含 name, description, confidence
        """
        matches = self.router.get_all_matches(intent)

        return [
            {
                "name": m.skill.name,
                "description": m.skill.description,
                "confidence": m.confidence,
                "reason": m.reason,
            }
            for m in matches[:5]  # 最多返回 5 个
        ]

    def get_statistics(self) -> dict[str, Any]:
        """获取注册表统计信息。"""
        return {
            "total_skills": len(self.loader.get_all_metadata()),
            "dynamic_skills": list(self._dynamic_skills.keys()),
            "route_history_count": len(self._route_history),
            "by_category": self._count_by_category(),
        }

    def _count_by_category(self) -> dict[str, int]:
        """按分类统计 Skills。"""
        counts: dict[str, int] = {}
        for metadata in self.loader.get_all_metadata():
            counts[metadata.category] = counts.get(metadata.category, 0) + 1
        return counts


# SkillLoader 类型扩展
from .loader import SkillLoader as _Loader

def get_skill_metadata(self: _Loader, name: str) -> SkillMetadata | None:
    """获取 Skill 元数据。"""
    return self._metadata_cache.get(name)

SkillLoader.get_skill_metadata = get_skill_metadata
