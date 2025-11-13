"""
采集管理器
统一管理所有数据采集适配器，实现策略选择、并发控制和成本追踪
"""
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging
from datetime import datetime

from backend.services.collectors.juhe_adapter import JuheAPIAdapter, JuheAPIError
from backend.services.collectors.jina_adapter import JinaReaderAdapter, JinaReaderError
from backend.services.collectors.dify_adapter import DifyAgentAdapter, DifyAPIError
from backend.services.config_manager import ConfigManager

logger = logging.getLogger(__name__)


class CollectorStrategy(Enum):
    """采集策略"""
    API_ONLY = "api_only"  # 仅使用API
    AI_ONLY = "ai_only"  # 仅使用AI采集
    HYBRID = "hybrid"  # 混合模式
    AUTO = "auto"  # 自动选择


@dataclass
class CollectionResult:
    """采集结果"""
    success: bool
    collected_count: int
    items: List[Dict[str, Any]]
    cost: float
    strategy_used: str
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class CollectorManager:
    """采集管理器"""
    
    def __init__(self, config_manager: ConfigManager):
        """
        初始化管理器
        
        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager
        self.juhe_adapter = None
        self.jina_adapter = None
        self.dify_adapter = None
        
        # 成本追踪
        self.total_cost = 0.0
        self.call_stats = {
            "juhe": 0,
            "jina": 0,
            "dify": 0
        }
    
    async def initialize(self):
        """初始化所有适配器"""
        try:
            # 获取API配置
            juhe_config = await self.config_manager.get_api_config("juhe")
            jina_config = await self.config_manager.get_api_config("jina")
            dify_config = await self.config_manager.get_api_config("dify")
            
            # 初始化适配器
            if juhe_config and juhe_config.get("api_key"):
                self.juhe_adapter = JuheAPIAdapter(juhe_config["api_key"])
                await self.juhe_adapter.__aenter__()
                logger.info("JuheAPI适配器初始化成功")
            
            if jina_config and jina_config.get("api_key"):
                self.jina_adapter = JinaReaderAdapter(jina_config["api_key"])
                await self.jina_adapter.__aenter__()
                logger.info("JinaReader适配器初始化成功")
            
            if dify_config and dify_config.get("api_key"):
                self.dify_adapter = DifyAgentAdapter(
                    dify_config["api_key"],
                    dify_config.get("agent_id")
                )
                await self.dify_adapter.__aenter__()
                logger.info("Dify适配器初始化成功")
                
        except Exception as e:
            logger.error(f"适配器初始化失败: {str(e)}")
            raise
    
    async def cleanup(self):
        """清理资源"""
        if self.juhe_adapter:
            await self.juhe_adapter.__aexit__(None, None, None)
        if self.jina_adapter:
            await self.jina_adapter.__aexit__(None, None, None)
        if self.dify_adapter:
            await self.dify_adapter.__aexit__(None, None, None)

    async def collect(
        self,
        platforms: List[str],
        keywords: List[str] = None,
        max_count: int = 10,
        use_ai_optimization: bool = False,
        strategy: CollectorStrategy = CollectorStrategy.AUTO
    ) -> CollectionResult:
        """
        采集数据
        
        Args:
            platforms: 平台列表
            keywords: 关键词列表
            max_count: 每个平台最大采集数量
            use_ai_optimization: 是否使用AI优化
            strategy: 采集策略
            
        Returns:
            采集结果
        """
        all_items = []
        errors = []
        total_cost = 0.0
        
        try:
            # 并发采集多个平台
            tasks = []
            for platform in platforms:
                task = self._collect_platform(
                    platform,
                    keywords,
                    max_count,
                    use_ai_optimization,
                    strategy
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_msg = f"平台 {platforms[i]} 采集失败: {str(result)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
                else:
                    all_items.extend(result["items"])
                    total_cost += result["cost"]
            
            # 更新统计
            self.total_cost += total_cost
            
            return CollectionResult(
                success=len(all_items) > 0,
                collected_count=len(all_items),
                items=all_items,
                cost=total_cost,
                strategy_used=strategy.value,
                errors=errors,
                metadata={
                    "platforms": platforms,
                    "use_ai_optimization": use_ai_optimization,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"采集失败: {str(e)}")
            return CollectionResult(
                success=False,
                collected_count=0,
                items=[],
                cost=0.0,
                strategy_used=strategy.value,
                errors=[str(e)]
            )
    
    async def _collect_platform(
        self,
        platform: str,
        keywords: List[str],
        max_count: int,
        use_ai_optimization: bool,
        strategy: CollectorStrategy
    ) -> Dict[str, Any]:
        """
        采集单个平台数据
        
        Args:
            platform: 平台名称
            keywords: 关键词
            max_count: 最大数量
            use_ai_optimization: 是否AI优化
            strategy: 采集策略
            
        Returns:
            采集结果字典
        """
        items = []
        cost = 0.0
        
        try:
            # 选择采集策略
            actual_strategy = self._get_optimal_strategy(platform, False, strategy)
            
            # 使用API采集
            if actual_strategy in [CollectorStrategy.API_ONLY, CollectorStrategy.HYBRID]:
                if self.juhe_adapter:
                    try:
                        api_items = await self.juhe_adapter.fetch_platform_data(
                            platform,
                            max_count,
                            keywords
                        )
                        items.extend([self._item_to_dict(item) for item in api_items])
                        cost += self.juhe_adapter.calculate_cost(1)
                        self.call_stats["juhe"] += 1
                        logger.info(f"API采集 {platform}: {len(api_items)} 条")
                    except JuheAPIError as e:
                        logger.warning(f"API采集失败，尝试降级: {str(e)}")
                        # 降级到AI采集
                        if actual_strategy == CollectorStrategy.HYBRID:
                            actual_strategy = CollectorStrategy.AI_ONLY
            
            # AI优化
            if use_ai_optimization and self.dify_adapter and items:
                try:
                    for item in items:
                        optimized = await self.dify_adapter.optimize_content(
                            item.get("content", "")
                        )
                        item["keywords"] = optimized.keywords
                        item["summary"] = optimized.summary
                        item["sentiment"] = optimized.sentiment
                        item["ai_optimized"] = True
                    
                    cost += self.dify_adapter.estimate_cost(len(items))
                    self.call_stats["dify"] += len(items)
                    logger.info(f"AI优化完成: {len(items)} 条")
                except DifyAPIError as e:
                    logger.warning(f"AI优化失败: {str(e)}")
            
            return {
                "items": items,
                "cost": cost
            }
            
        except Exception as e:
            logger.error(f"平台 {platform} 采集失败: {str(e)}")
            raise
    
    async def collect_from_url(
        self,
        url: str,
        use_ai_optimization: bool = False
    ) -> CollectionResult:
        """
        从URL采集数据
        
        Args:
            url: 目标URL
            use_ai_optimization: 是否使用AI优化
            
        Returns:
            采集结果
        """
        try:
            if not self.jina_adapter:
                return CollectionResult(
                    success=False,
                    collected_count=0,
                    items=[],
                    cost=0.0,
                    strategy_used="ai_only",
                    errors=["Jina Reader未配置"]
                )
            
            # 验证URL
            if not self.jina_adapter.validate_url(url):
                return CollectionResult(
                    success=False,
                    collected_count=0,
                    items=[],
                    cost=0.0,
                    strategy_used="ai_only",
                    errors=["无效的URL格式"]
                )
            
            # 提取内容
            extracted = await self.jina_adapter.extract_content(url)
            item = self.jina_adapter.convert_to_collected_item(extracted, "custom")
            
            cost = self.jina_adapter.estimate_cost(1)
            self.call_stats["jina"] += 1
            
            # AI优化
            if use_ai_optimization and self.dify_adapter:
                try:
                    optimized = await self.dify_adapter.optimize_content(
                        item.get("content", "")
                    )
                    item["keywords"] = optimized.keywords
                    item["summary"] = optimized.summary
                    item["sentiment"] = optimized.sentiment
                    item["ai_optimized"] = True
                    
                    cost += self.dify_adapter.estimate_cost(1)
                    self.call_stats["dify"] += 1
                except DifyAPIError as e:
                    logger.warning(f"AI优化失败: {str(e)}")
            
            self.total_cost += cost
            
            return CollectionResult(
                success=True,
                collected_count=1,
                items=[item],
                cost=cost,
                strategy_used="ai_only",
                metadata={
                    "url": url,
                    "use_ai_optimization": use_ai_optimization,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except JinaReaderError as e:
            logger.error(f"URL采集失败: {str(e)}")
            return CollectionResult(
                success=False,
                collected_count=0,
                items=[],
                cost=0.0,
                strategy_used="ai_only",
                errors=[str(e)]
            )
        except Exception as e:
            logger.error(f"URL采集异常: {str(e)}")
            return CollectionResult(
                success=False,
                collected_count=0,
                items=[],
                cost=0.0,
                strategy_used="ai_only",
                errors=[str(e)]
            )

    def _get_optimal_strategy(
        self,
        platform: str,
        is_custom_url: bool,
        requested_strategy: CollectorStrategy
    ) -> CollectorStrategy:
        """
        获取最优采集策略
        
        Args:
            platform: 平台名称
            is_custom_url: 是否自定义URL
            requested_strategy: 请求的策略
            
        Returns:
            实际使用的策略
        """
        # 如果是自定义URL，只能使用AI采集
        if is_custom_url:
            return CollectorStrategy.AI_ONLY
        
        # 如果指定了策略，使用指定的策略
        if requested_strategy != CollectorStrategy.AUTO:
            return requested_strategy
        
        # 自动选择策略
        # 优先使用API（成本低、速度快）
        if self.juhe_adapter and platform in ["weibo", "zhihu", "baidu"]:
            return CollectorStrategy.API_ONLY
        
        # 如果API不可用，使用AI采集
        if self.jina_adapter:
            return CollectorStrategy.AI_ONLY
        
        # 默认混合模式
        return CollectorStrategy.HYBRID
    
    def _item_to_dict(self, item) -> Dict[str, Any]:
        """
        将CollectedItem转换为字典
        
        Args:
            item: CollectedItem实例
            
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
            "images": item.images or [],
            "created_at": item.created_at,
            "metadata": item.metadata or {},
            "ai_optimized": False
        }
    
    def get_cost_stats(self) -> Dict[str, Any]:
        """
        获取成本统计
        
        Returns:
            成本统计信息
        """
        return {
            "total_cost": round(self.total_cost, 4),
            "call_stats": self.call_stats.copy(),
            "timestamp": datetime.now().isoformat()
        }
    
    def reset_stats(self):
        """重置统计信息"""
        self.total_cost = 0.0
        self.call_stats = {
            "juhe": 0,
            "jina": 0,
            "dify": 0
        }
        logger.info("统计信息已重置")
    
    async def test_adapters(self) -> Dict[str, bool]:
        """
        测试所有适配器连接
        
        Returns:
            测试结果
        """
        results = {}
        
        if self.juhe_adapter:
            try:
                results["juhe"] = await self.juhe_adapter.test_connection()
            except Exception as e:
                logger.error(f"JuheAPI测试失败: {str(e)}")
                results["juhe"] = False
        else:
            results["juhe"] = False
        
        if self.jina_adapter:
            try:
                results["jina"] = await self.jina_adapter.test_connection()
            except Exception as e:
                logger.error(f"JinaReader测试失败: {str(e)}")
                results["jina"] = False
        else:
            results["jina"] = False
        
        if self.dify_adapter:
            try:
                results["dify"] = await self.dify_adapter.test_connection()
            except Exception as e:
                logger.error(f"Dify测试失败: {str(e)}")
                results["dify"] = False
        else:
            results["dify"] = False
        
        return results
    
    def get_available_platforms(self) -> List[str]:
        """
        获取可用的平台列表
        
        Returns:
            平台列表
        """
        platforms = []
        
        if self.juhe_adapter:
            platforms.extend(self.juhe_adapter.get_supported_platforms())
        
        return list(set(platforms))  # 去重
    
    def estimate_collection_cost(
        self,
        platform_count: int,
        items_per_platform: int,
        use_ai_optimization: bool
    ) -> float:
        """
        估算采集成本
        
        Args:
            platform_count: 平台数量
            items_per_platform: 每个平台采集数量
            use_ai_optimization: 是否使用AI优化
            
        Returns:
            估算成本（元）
        """
        cost = 0.0
        
        # API成本
        if self.juhe_adapter:
            cost += self.juhe_adapter.calculate_cost(platform_count)
        
        # AI优化成本
        if use_ai_optimization and self.dify_adapter:
            total_items = platform_count * items_per_platform
            cost += self.dify_adapter.estimate_cost(total_items)
        
        return round(cost, 4)


# 便捷函数
async def create_collector_manager(config_manager: ConfigManager) -> CollectorManager:
    """
    创建采集管理器实例
    
    Args:
        config_manager: 配置管理器
        
    Returns:
        采集管理器实例
    """
    manager = CollectorManager(config_manager)
    await manager.initialize()
    return manager
