"""
数据转换器
将爬虫原始数据转换为统一的 CollectedItem 格式，并进行数据验证
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from .models import CollectedItem, SourceType

logger = logging.getLogger(__name__)


class DataTransformer:
    """数据转换器"""
    
    @staticmethod
    def transform_to_collected_item(
        raw_data: Dict[str, Any],
        source: str,
        source_type: str = "crawler"
    ) -> Optional[CollectedItem]:
        """
        将原始数据转换为 CollectedItem
        
        Args:
            raw_data: 原始数据字典
            source: 数据源平台名称
            source_type: 数据源类型 (api/crawler)
            
        Returns:
            CollectedItem 实例，验证失败返回 None
        """
        try:
            # 验证必填字段
            if not DataTransformer._validate_required_fields(raw_data):
                logger.warning(f"数据验证失败，缺少必填字段: {raw_data}")
                return None
            
            # 提取并清理数据
            item = CollectedItem(
                id=raw_data.get('id', 0),
                title=DataTransformer._clean_text(raw_data.get('title', '')),
                content=DataTransformer._clean_text(raw_data.get('content', '')),
                source=source,
                source_type=source_type,
                source_url=raw_data.get('source_url', ''),
                rank=raw_data.get('rank'),
                hot_value=raw_data.get('hot_value'),
                author=raw_data.get('author'),
                keywords=raw_data.get('keywords', []),
                images=raw_data.get('images', []),
                created_at=raw_data.get('created_at'),
                collected_at=raw_data.get('collected_at', datetime.now().isoformat()),
                metadata=raw_data.get('metadata', {})
            )
            
            return item
            
        except Exception as e:
            logger.error(f"数据转换失败: {str(e)}", exc_info=True)
            return None
    
    @staticmethod
    def transform_batch(
        raw_data_list: List[Dict[str, Any]],
        source: str,
        source_type: str = "crawler"
    ) -> List[CollectedItem]:
        """
        批量转换数据
        
        Args:
            raw_data_list: 原始数据列表
            source: 数据源平台名称
            source_type: 数据源类型
            
        Returns:
            CollectedItem 列表
        """
        items = []
        
        for raw_data in raw_data_list:
            item = DataTransformer.transform_to_collected_item(
                raw_data,
                source,
                source_type
            )
            if item:
                items.append(item)
        
        logger.info(
            f"批量转换完成: {len(items)}/{len(raw_data_list)} 条数据有效"
        )
        
        return items
    
    @staticmethod
    def _validate_required_fields(data: Dict[str, Any]) -> bool:
        """
        验证必填字段
        
        Args:
            data: 数据字典
            
        Returns:
            是否通过验证
        """
        required_fields = ['title', 'source_url']
        
        for field in required_fields:
            if field not in data or not data[field]:
                logger.debug(f"缺少必填字段: {field}")
                return False
        
        # 验证标题长度
        title = data.get('title', '')
        if len(title) < 2 or len(title) > 500:
            logger.debug(f"标题长度不合法: {len(title)}")
            return False
        
        # 验证URL格式
        url = data.get('source_url', '')
        if not url.startswith('http'):
            logger.debug(f"URL格式不合法: {url}")
            return False
        
        return True
    
    @staticmethod
    def _clean_text(text: str) -> str:
        """
        清理文本内容
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text:
            return ''
        
        # 去除首尾空白
        text = text.strip()
        
        # 替换多个空白字符为单个空格
        import re
        text = re.sub(r'\s+', ' ', text)
        
        # 移除控制字符
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
        
        return text
    
    @staticmethod
    def validate_item(item: CollectedItem) -> bool:
        """
        验证 CollectedItem 的完整性
        
        Args:
            item: CollectedItem 实例
            
        Returns:
            是否通过验证
        """
        try:
            # 验证必填字段
            if not item.title or not item.source_url:
                return False
            
            # 验证数据类型
            if item.rank is not None and not isinstance(item.rank, int):
                return False
            
            if item.hot_value is not None and not isinstance(item.hot_value, int):
                return False
            
            # 验证列表字段
            if not isinstance(item.keywords, list):
                return False
            
            if not isinstance(item.images, list):
                return False
            
            # 验证字典字段
            if not isinstance(item.metadata, dict):
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"数据验证异常: {str(e)}")
            return False
    
    @staticmethod
    def deduplicate(items: List[CollectedItem]) -> List[CollectedItem]:
        """
        去重处理
        
        Args:
            items: CollectedItem 列表
            
        Returns:
            去重后的列表
        """
        seen_urls = set()
        unique_items = []
        
        for item in items:
            if item.source_url not in seen_urls:
                seen_urls.add(item.source_url)
                unique_items.append(item)
            else:
                logger.debug(f"发现重复数据: {item.title}")
        
        if len(unique_items) < len(items):
            logger.info(
                f"去重完成: {len(items)} -> {len(unique_items)} 条"
            )
        
        return unique_items
    
    @staticmethod
    def enrich_metadata(
        item: CollectedItem,
        additional_data: Dict[str, Any]
    ) -> CollectedItem:
        """
        丰富元数据
        
        Args:
            item: CollectedItem 实例
            additional_data: 额外的元数据
            
        Returns:
            更新后的 CollectedItem
        """
        if item.metadata is None:
            item.metadata = {}
        
        item.metadata.update(additional_data)
        
        return item
    
    @staticmethod
    def renumber_trending_ranks(
        items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """权威榜单路径：按返回顺序重编号，保证对外 rank 为 1..N 连续唯一单调。

        R1-2: 质量校验可能剔除条目，而上游 _fetch_from_hot_band 已按 idx 预分配
        rank，剔除后会出现「首位缺失 + 中途跳号」（2,3,...12,14,...）。榜单对外
        rank 必须严格 1..N；平台原始 rank 降为参考字段 metadata.platform_rank
        保留（与对外 rank 区分，不得混淆），且平台自身 rank 重复也不影响对外唯一性。

        仅在条目自带 platform_rank（或原 rank 与重排后不一致）时回填 platform_rank，
        避免把降级/占位条目误标成「平台原始排名」。
        """
        for new_rank, it in enumerate(items, 1):
            if not isinstance(it, dict):
                continue
            original_rank = it.get("rank")
            it["rank"] = new_rank
            metadata = it.get("metadata")
            if isinstance(metadata, dict) and metadata.get("platform_rank") is None:
                if original_rank is not None:
                    metadata["platform_rank"] = original_rank
        return items

    @staticmethod
    def to_dict_list(items: List[CollectedItem]) -> List[Dict[str, Any]]:
        """
        将 CollectedItem 列表转换为字典列表
        
        Args:
            items: CollectedItem 列表
            
        Returns:
            字典列表
        """
        return [item.to_dict() for item in items]
    
    @staticmethod
    def from_dict_list(
        data_list: List[Dict[str, Any]]
    ) -> List[CollectedItem]:
        """
        从字典列表创建 CollectedItem 列表
        
        Args:
            data_list: 字典列表
            
        Returns:
            CollectedItem 列表
        """
        items = []
        
        for data in data_list:
            try:
                item = CollectedItem.from_dict(data)
                if DataTransformer.validate_item(item):
                    items.append(item)
                else:
                    logger.warning(f"数据验证失败: {data.get('title', 'Unknown')}")
            except Exception as e:
                logger.error(f"数据转换失败: {str(e)}")
        
        return items


class DataValidator:
    """数据验证器"""
    
    @staticmethod
    def validate_batch(
        items: List[CollectedItem],
        min_quality_score: float = 0.7,
        is_trending_list: bool = False
    ) -> tuple[List[CollectedItem], List[Dict[str, Any]]]:
        """
        批量验证数据质量

        Args:
            items: CollectedItem 列表
            min_quality_score: 最低质量分数 (0-1)
            is_trending_list: 是否为权威榜单路径（热搜榜/热榜）。

        Returns:
            (有效数据列表, 无效数据报告列表)
        """
        valid_items = []
        invalid_reports = []

        for item in items:
            score, issues = DataValidator._calculate_quality_score(
                item, is_trending_list=is_trending_list
            )
            
            if score >= min_quality_score:
                valid_items.append(item)
            else:
                invalid_reports.append({
                    'item': item.to_dict(),
                    'quality_score': score,
                    'issues': issues
                })
        
        logger.info(
            f"数据质量验证完成: {len(valid_items)}/{len(items)} 条通过 "
            f"(阈值: {min_quality_score})"
        )
        
        return valid_items, invalid_reports
    
    @staticmethod
    def _calculate_quality_score(
        item: CollectedItem,
        is_trending_list: bool = False
    ) -> tuple[float, List[str]]:
        """
        计算数据质量分数

        Args:
            item: CollectedItem 实例
            is_trending_list: 是否为权威榜单路径（热搜榜/热榜）

        Returns:
            (质量分数, 问题列表)
        """
        score = 1.0
        issues = []

        # 检查标题质量
        # R1-2: 权威榜单语义下，短标题是常态（「北京下雪」4字、「故宫」2字），
        # 热度排序即权威性，不得因标题短而丢条（曾致官方榜第 1 名被误杀）。
        # 故榜单路径跳过「标题/内容过短」扣分；通用内容采集路径仍保留该规则。
        if not is_trending_list:
            if not item.title or len(item.title) < 5:
                score -= 0.3
                issues.append("标题过短")

            # 检查内容质量
            if not item.content or len(item.content) < 5:
                score -= 0.2
                issues.append("内容过短")
        
        # 检查URL有效性
        if not item.source_url or not item.source_url.startswith('http'):
            score -= 0.3
            issues.append("URL无效")
        
        # 检查排名
        if item.rank is not None and (item.rank < 1 or item.rank > 1000):
            score -= 0.1
            issues.append("排名异常")
        
        # 检查热度值
        if item.hot_value is not None and item.hot_value < 0:
            score -= 0.1
            issues.append("热度值异常")
        
        return max(0.0, score), issues
