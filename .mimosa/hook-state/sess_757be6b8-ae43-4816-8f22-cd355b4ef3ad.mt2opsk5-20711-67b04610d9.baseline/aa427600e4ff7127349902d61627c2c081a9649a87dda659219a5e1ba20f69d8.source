"""
采集数据处理器 — 从 collector_manager.py 拆分

负责数据标准化、去重、质量验证和关键词匹配等纯数据处理逻辑
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from backend.services.crawlers.models import SourceType

logger = logging.getLogger(__name__)


class CollectionDataProcessor:
    """采集数据处理器 — 纯数据处理，无状态依赖"""

    @staticmethod
    def item_to_dict(item) -> Dict[str, Any]:
        """
        将 CollectedItem 转换为字典

        Args:
            item: CollectedItem 实例

        Returns:
            字典格式的数据
        """
        return {
            "id": item.id,
            "title": item.title,
            "content": item.content,
            "source": item.source,
            "source_url": item.source_url,
            "author": item.author,
            "keywords": item.keywords or [],
            # 关键词匹配信息 - Requirements: 3.2
            "matched_keywords": getattr(item, 'matched_keywords', []) or [],
            "relevance_score": getattr(item, 'relevance_score', 0.0) or 0.0,
            "images": item.images or [],
            "created_at": item.created_at,
            "metadata": item.metadata or {},
            "ai_optimized": False
        }

    @staticmethod
    def add_keyword_matching_info(
        items: List[Dict[str, Any]],
        keywords: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        为采集项添加关键词匹配信息

        如果采集项没有 matched_keywords 或 relevance_score 字段，
        则根据关键词计算并添加这些字段。

        Args:
            items: 采集项列表
            keywords: 搜索关键词列表

        Returns:
            添加了关键词匹配信息的采集项列表

        Requirements: 3.2
        """
        if not keywords or not items:
            return items

        valid_keywords = [k.strip() for k in keywords if k and k.strip()]
        if not valid_keywords:
            return items

        for item in items:
            # 如果已有 matched_keywords，跳过
            if item.get('matched_keywords'):
                continue

            # 计算匹配的关键词
            title = (item.get('title') or '').lower()
            content = (item.get('content') or '').lower()
            combined_text = f"{title} {content}"

            matched = []
            for kw in valid_keywords:
                if kw.lower() in combined_text:
                    matched.append(kw)

            item['matched_keywords'] = matched

            # 计算相关性评分
            if matched:
                # 基础分：匹配关键词比例 (0-0.5)
                base_score = (len(matched) / len(valid_keywords)) * 0.5

                # 频率分：关键词出现次数加权 (0-0.3)
                total_occurrences = sum(combined_text.count(kw.lower()) for kw in matched)
                frequency_score = min(total_occurrences / 10, 1.0) * 0.3

                # 位置分：关键词在开头100字符内出现 (0-0.2)
                position_score = 0.0
                first_100_chars = combined_text[:100]
                for kw in matched:
                    if kw.lower() in first_100_chars:
                        position_score = 0.2
                        break

                item['relevance_score'] = round(min(base_score + frequency_score + position_score, 1.0), 2)
            else:
                item['relevance_score'] = 0.0

        return items

    @staticmethod
    def standardize_data(
        items: List[Dict[str, Any]],
        source_type: SourceType
    ) -> List[Dict[str, Any]]:
        """
        标准化不同数据源的格式

        Args:
            items: 原始数据列表
            source_type: 数据源类型

        Returns:
            标准化后的数据列表
        """
        standardized = []

        for item in items:
            # 确保必填字段存在
            std_item = {
                "id": item.get("id", 0),
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "source": item.get("source", ""),
                "source_type": source_type.value,
                "source_url": item.get("source_url", ""),
                "rank": item.get("rank"),
                "hot_value": item.get("hot_value"),
                "author": item.get("author"),
                "keywords": item.get("keywords", []),
                # 关键词匹配信息 - Requirements: 3.2
                "matched_keywords": item.get("matched_keywords", []),
                "relevance_score": item.get("relevance_score", 0.0),
                "images": item.get("images", []),
                "created_at": item.get("created_at"),
                "collected_at": item.get("collected_at", datetime.now().isoformat()),
                "metadata": item.get("metadata", {}),
                "ai_optimized": item.get("ai_optimized", False)
            }

            # 添加数据源标记
            std_item["metadata"]["source_type"] = source_type.value

            standardized.append(std_item)

        return standardized

    @staticmethod
    def deduplicate_data(
        items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        数据去重（基于标题和URL）

        Args:
            items: 数据列表

        Returns:
            去重后的数据列表
        """
        seen = set()
        deduplicated = []

        for item in items:
            # 使用标题和URL作为唯一标识
            key = (item.get("title", ""), item.get("source_url", ""))

            if key not in seen and key != ("", ""):
                seen.add(key)
                deduplicated.append(item)

        logger.info(f"去重: {len(items)} -> {len(deduplicated)} 条")
        return deduplicated

    @staticmethod
    def validate_data_quality(
        items: List[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        验证数据质量

        Args:
            items: 数据列表

        Returns:
            (有效数据列表, 无效数据列表)
        """
        valid_items = []
        invalid_items = []

        for item in items:
            issues = []

            # 检查必填字段
            if not item.get("title"):
                issues.append("缺少标题")
            if not item.get("content"):
                issues.append("缺少内容")
            if not item.get("source"):
                issues.append("缺少来源")

            # 检查字段格式
            if item.get("title") and len(item["title"]) > 500:
                issues.append("标题过长")
            if item.get("content") and len(item["content"]) < 10:
                issues.append("内容过短")

            # 计算质量分数
            quality_score = 1.0
            if issues:
                quality_score -= len(issues) * 0.2

            item["metadata"]["quality_score"] = max(0.0, quality_score)
            item["metadata"]["quality_issues"] = issues

            # 质量阈值：0.6
            if quality_score >= 0.6:
                valid_items.append(item)
            else:
                invalid_items.append(item)

        if invalid_items:
            logger.warning(f"发现 {len(invalid_items)} 条低质量数据")

        return valid_items, invalid_items
