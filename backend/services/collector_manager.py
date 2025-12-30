"""
采集管理器
统一管理所有数据采集适配器，实现策略选择、并发控制和成本追踪
支持API适配器和爬虫适配器的动态注册和管理
"""
import asyncio
from typing import List, Dict, Any, Optional, Type
from dataclasses import dataclass, field
from enum import Enum
import logging
from datetime import datetime

from backend.services.collectors.juhe_adapter import JuheAPIAdapter, JuheAPIError
from backend.services.collectors.jina_adapter import JinaReaderAdapter, JinaReaderError
from backend.services.collectors.dify_adapter import DifyAgentAdapter, DifyAPIError
from backend.services.collectors.rsshub_adapter import RSSHubAdapter, RSSHubError
from backend.services.config_manager import ConfigManager

# 导入爬虫适配器
from backend.services.crawlers.base_crawler_adapter import BaseCrawlerAdapter, CrawlerConfig, CrawlerError
from backend.services.crawlers.weibo_adapter import WeiboCrawlerAdapter
from backend.services.crawlers.zhihu_adapter import ZhihuCrawlerAdapter
from backend.services.crawlers.douyin_adapter import DouyinCrawlerAdapter
from backend.services.crawlers.rate_limiter import RateLimiter
from backend.services.crawlers.cache_manager import CacheManager as CrawlerCacheManager
from backend.services.crawlers.models import CollectedItem, CrawlerStatus, SourceType
from backend.services.crawlers.batch_processor import DatabaseBatchWriter, MemoryOptimizer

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
    # 搜索相关字段 - Requirements: 4.1
    search_keywords: Optional[List[str]] = None  # 搜索使用的关键词
    is_keyword_search: bool = False  # 是否为关键词搜索
    # 关键词搜索降级警告字段 - Requirements: 1.2
    keyword_search_supported: bool = True  # 是否支持关键词搜索
    fallback_warning: Optional[str] = None  # 降级警告信息


class CollectorManager:
    """采集管理器 - 支持API和爬虫适配器的统一管理"""
    
    def __init__(self, config_manager: ConfigManager, user_id: Optional[int] = None):
        """
        初始化管理器
        
        Args:
            config_manager: 配置管理器实例
            user_id: 用户ID（用于从数据库加载API配置）
        """
        self.config_manager = config_manager
        self.user_id = user_id
        
        # API适配器
        self.juhe_adapter = None
        self.jina_adapter = None
        self.dify_adapter = None
        
        # 爬虫适配器注册表 {platform_name: adapter_instance}
        self.crawler_adapters: Dict[str, BaseCrawlerAdapter] = {}
        
        # 爬虫状态跟踪 {platform_name: CrawlerStatus}
        self.crawler_status: Dict[str, CrawlerStatus] = {}
        
        # 共享的爬虫组件
        self.rate_limiter: Optional[RateLimiter] = None
        self.crawler_cache: Optional[CrawlerCacheManager] = None
        
        # 批量处理器
        self.batch_writer: Optional[DatabaseBatchWriter] = None
        
        # RSSHub 适配器 - Requirements: 2.1
        self.rsshub_adapter: Optional[RSSHubAdapter] = None
        
        # 成本追踪
        self.total_cost = 0.0
        self.call_stats = {
            "juhe": 0,
            "jina": 0,
            "dify": 0,
            "crawler": 0,
            "rsshub": 0
        }
    
    async def initialize(self, user_id: Optional[int] = None):
        """
        初始化所有适配器（API和爬虫）
        
        Args:
            user_id: 用户ID（用于从数据库加载API配置，优先级高于构造函数传入的user_id）
        """
        try:
            # 使用传入的user_id或构造函数中的user_id
            effective_user_id = user_id or self.user_id
            
            # 初始化共享组件（默认每分钟10个请求）
            self.rate_limiter = RateLimiter(max_requests_per_minute=10)
            self.crawler_cache = CrawlerCacheManager(enable_prewarming=True)
            self.batch_writer = DatabaseBatchWriter(batch_size=100)
            
            # 获取API配置（优先从数据库读取，如果提供了user_id）
            juhe_config = await self.config_manager.get_api_config("juhe", user_id=effective_user_id)
            jina_config = await self.config_manager.get_api_config("jina_reader", user_id=effective_user_id)
            dify_config = await self.config_manager.get_api_config("dify", user_id=effective_user_id)
            
            logger.info(f"加载API配置 - user_id: {effective_user_id}, "
                       f"juhe: {'已配置' if juhe_config.get('api_key') else '未配置'}, "
                       f"jina: {'已配置' if jina_config.get('api_key') else '未配置'}, "
                       f"dify: {'已配置' if dify_config.get('api_key') else '未配置'}")
            
            # 初始化API适配器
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
            
            # 注册默认爬虫适配器
            await self._register_default_crawlers()
            
            # 初始化 RSSHub 适配器 - Requirements: 2.1
            await self._initialize_rsshub_adapter()
                
        except Exception as e:
            logger.error(f"适配器初始化失败: {str(e)}")
            raise
    
    async def _initialize_rsshub_adapter(self):
        """
        初始化 RSSHub 适配器
        
        RSSHub 作为降级数据源，当原生爬虫失败时自动切换
        
        Requirements: 2.1
        """
        try:
            self.rsshub_adapter = RSSHubAdapter()
            await self.rsshub_adapter.__aenter__()
            
            # 测试连接
            is_healthy = await self.rsshub_adapter.test_connection()
            if is_healthy:
                logger.info("RSSHub 适配器初始化成功")
            else:
                logger.warning("RSSHub 适配器初始化成功，但服务连接测试失败")
                
        except Exception as e:
            logger.warning(f"RSSHub 适配器初始化失败: {str(e)}，将继续使用其他数据源")
            self.rsshub_adapter = None
    
    async def _register_default_crawlers(self):
        """注册默认的爬虫适配器（仅文章内容相关平台）"""
        # 创建默认爬虫配置
        default_config = CrawlerConfig(
            enabled=True,
            rate_limit=10,
            timeout=30,
            retry_times=3,
            cache_ttl=300
        )
        
        # 爬虫注册列表 - 仅保留文章内容相关的平台
        # 抖音等视频平台已移除，专注于文字内容采集
        crawlers_to_register = [
            ("weibo", WeiboCrawlerAdapter),
            ("zhihu", ZhihuCrawlerAdapter),
            # ("douyin", DouyinCrawlerAdapter),  # 已移除：视频平台，非文章内容
        ]
        
        # 逐个注册，失败不影响其他爬虫
        for platform, adapter_class in crawlers_to_register:
            try:
                await self.register_crawler(platform, adapter_class, default_config)
            except Exception as e:
                logger.warning(f"注册爬虫 {platform} 失败: {str(e)}，继续注册其他爬虫")
        
        logger.info(f"已注册 {len(self.crawler_adapters)} 个爬虫适配器")
    
    async def register_crawler(
        self,
        platform: str,
        adapter_class: Type[BaseCrawlerAdapter],
        config: CrawlerConfig
    ):
        """
        注册爬虫适配器
        
        Args:
            platform: 平台名称
            adapter_class: 爬虫适配器类
            config: 爬虫配置
        """
        try:
            # 创建适配器实例
            adapter = adapter_class(config)
            
            # 注入共享组件
            adapter._rate_limiter = self.rate_limiter
            adapter._cache = self.crawler_cache
            
            # 初始化适配器
            await adapter.__aenter__()
            
            # 注册到管理器
            self.crawler_adapters[platform] = adapter
            
            # 初始化状态
            self.crawler_status[platform] = CrawlerStatus(
                platform=platform,
                enabled=config.enabled
            )
            
            logger.info(f"爬虫适配器注册成功: {platform}")
            
        except Exception as e:
            logger.error(f"爬虫适配器注册失败 {platform}: {str(e)}")
            raise
    
    async def unregister_crawler(self, platform: str):
        """
        注销爬虫适配器
        
        Args:
            platform: 平台名称
        """
        if platform in self.crawler_adapters:
            adapter = self.crawler_adapters[platform]
            try:
                # 优先使用 close 方法，如果不存在则使用 __aexit__
                if hasattr(adapter, 'close'):
                    await adapter.close()
                else:
                    await adapter.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"关闭爬虫适配器失败 {platform}: {str(e)}")
            
            del self.crawler_adapters[platform]
            if platform in self.crawler_status:
                del self.crawler_status[platform]
            
            logger.info(f"爬虫适配器已注销: {platform}")
    
    def get_crawler_adapter(self, platform: str) -> Optional[BaseCrawlerAdapter]:
        """
        获取爬虫适配器
        
        Args:
            platform: 平台名称
            
        Returns:
            爬虫适配器实例，如果不存在返回None
        """
        return self.crawler_adapters.get(platform)
    
    def list_crawler_adapters(self) -> List[str]:
        """
        列出所有已注册的爬虫适配器
        
        Returns:
            平台名称列表
        """
        return list(self.crawler_adapters.keys())
    
    async def cleanup(self):
        """清理所有资源"""
        # 清理API适配器
        if self.juhe_adapter:
            try:
                await self.juhe_adapter.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"清理 Juhe 适配器失败: {str(e)}")
            finally:
                self.juhe_adapter = None
                
        if self.jina_adapter:
            try:
                await self.jina_adapter.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"清理 Jina 适配器失败: {str(e)}")
            finally:
                self.jina_adapter = None
                
        if self.dify_adapter:
            try:
                await self.dify_adapter.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"清理 Dify 适配器失败: {str(e)}")
            finally:
                self.dify_adapter = None
        
        # 清理爬虫适配器
        for platform in list(self.crawler_adapters.keys()):
            await self.unregister_crawler(platform)
        
        # 清理 RSSHub 适配器 - Requirements: 1.4
        if self.rsshub_adapter:
            try:
                # 先停止定期健康检查任务
                await self.rsshub_adapter.stop_periodic_health_check()
                # 然后关闭 session
                await self.rsshub_adapter.__aexit__(None, None, None)
                logger.info("RSSHub 适配器资源已清理")
            except Exception as e:
                logger.warning(f"清理 RSSHub 适配器失败: {str(e)}")
            finally:
                self.rsshub_adapter = None
        
        logger.info("所有适配器资源已清理")

    async def collect(
        self,
        platforms: List[str],
        keywords: List[str] = None,
        max_count: int = 10,
        use_ai_optimization: bool = False,
        strategy: CollectorStrategy = CollectorStrategy.AUTO,
        source_type: str = "auto",
        max_concurrent: int = 5
    ) -> CollectionResult:
        """
        采集数据（支持并发控制）
        
        Args:
            platforms: 平台列表
            keywords: 关键词列表
            max_count: 每个平台最大采集数量
            use_ai_optimization: 是否使用AI优化
            strategy: 采集策略
            source_type: 数据源类型 (api/crawler/ai/auto)
            max_concurrent: 最大并发数，默认5
            
        Returns:
            采集结果，包含method_used、keyword_search_supported、fallback_warning信息
        """
        all_items = []
        errors = []
        total_cost = 0.0
        start_time = datetime.now()
        
        # 记录各平台使用的采集方式
        per_platform_methods = {}
        fallback_used = False
        fallback_reasons = []
        
        # 关键词搜索支持状态跟踪 - Requirements: 1.2
        keyword_search_supported = True  # 默认支持，如果任何平台不支持则设为False
        keyword_fallback_warnings = []  # 收集所有平台的降级警告
        
        try:
            # 使用信号量限制并发数量
            semaphore = asyncio.Semaphore(max_concurrent)
            
            async def collect_with_semaphore(platform):
                """带信号量控制的采集任务"""
                async with semaphore:
                    return await self._collect_platform(
                        platform,
                        keywords,
                        max_count,
                        use_ai_optimization,
                        strategy,
                        source_type
                    )
            
            # 创建并发任务
            tasks = [collect_with_semaphore(platform) for platform in platforms]
            
            # 并发执行所有任务
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for i, result in enumerate(results):
                platform = platforms[i]
                if isinstance(result, Exception):
                    error_msg = f"平台 {platform} 采集失败: {str(result)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
                    per_platform_methods[platform] = "failed"
                else:
                    all_items.extend(result["items"])
                    total_cost += result["cost"]
                    per_platform_methods[platform] = result.get("method_used", source_type)
                    
                    # 记录故障转移信息
                    if result.get("fallback_used"):
                        fallback_used = True
                        if result.get("fallback_reason"):
                            fallback_reasons.append(f"{platform}: {result['fallback_reason']}")
                    
                    # 记录关键词搜索支持状态 - Requirements: 1.2
                    if not result.get("keyword_search_supported", True):
                        keyword_search_supported = False
                    if result.get("keyword_fallback_warning"):
                        keyword_fallback_warnings.append(result["keyword_fallback_warning"])
            
            # 更新统计
            self.total_cost += total_cost
            
            # 计算总耗时
            duration = (datetime.now() - start_time).total_seconds()
            
            # 确定主要采集方式
            method_counts = {}
            for method in per_platform_methods.values():
                if method != "failed":
                    method_counts[method] = method_counts.get(method, 0) + 1
            primary_method = max(method_counts, key=method_counts.get) if method_counts else source_type
            
            logger.info(
                f"并发采集完成: {len(platforms)}个平台, "
                f"{len(all_items)}条数据, 耗时{duration:.2f}秒, "
                f"并发数={max_concurrent}, 主要方式={primary_method}"
            )
            
            # 判断是否为关键词搜索 - Requirements: 4.1
            has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
            valid_keywords = [k.strip() for k in keywords if k and k.strip()] if has_keywords else None
            
            # 为采集项添加关键词匹配信息 - Requirements: 3.2
            if has_keywords:
                all_items = self._add_keyword_matching_info(all_items, valid_keywords)
            
            # 合并降级警告信息 - Requirements: 1.2
            combined_fallback_warning = None
            if keyword_fallback_warnings:
                combined_fallback_warning = "; ".join(keyword_fallback_warnings)
            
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
                    "timestamp": datetime.now().isoformat(),
                    "duration": duration,
                    "max_concurrent": max_concurrent,
                    "platforms_count": len(platforms),
                    "success_count": len(platforms) - len(errors),
                    "error_count": len(errors),
                    "method_used": {
                        "primary": primary_method,
                        "fallback_used": fallback_used,
                        "fallback_reasons": fallback_reasons,
                        "per_platform": per_platform_methods
                    }
                },
                search_keywords=valid_keywords,
                is_keyword_search=has_keywords,
                # 关键词搜索支持状态 - Requirements: 1.2
                keyword_search_supported=keyword_search_supported,
                fallback_warning=combined_fallback_warning
            )
            
        except Exception as e:
            logger.error(f"采集失败: {str(e)}")
            # 判断是否为关键词搜索 - Requirements: 4.1
            has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
            valid_keywords = [k.strip() for k in keywords if k and k.strip()] if has_keywords else None
            
            return CollectionResult(
                success=False,
                collected_count=0,
                items=[],
                cost=0.0,
                strategy_used=strategy.value,
                errors=[str(e)],
                metadata={
                    "method_used": {
                        "primary": source_type,
                        "fallback_used": False,
                        "per_platform": {}
                    }
                },
                search_keywords=valid_keywords,
                is_keyword_search=has_keywords,
                # 关键词搜索支持状态 - Requirements: 1.2
                keyword_search_supported=True,
                fallback_warning=None
            )
    
    async def _collect_platform(
        self,
        platform: str,
        keywords: List[str],
        max_count: int,
        use_ai_optimization: bool,
        strategy: CollectorStrategy,
        source_type: str = "auto"
    ) -> Dict[str, Any]:
        """
        采集单个平台数据（支持API、爬虫、AI智能采集及自动切换）
        
        Args:
            platform: 平台名称
            keywords: 关键词
            max_count: 最大数量
            use_ai_optimization: 是否AI优化
            strategy: 采集策略
            source_type: 数据源类型 (api/crawler/ai/auto)
            
        Returns:
            采集结果字典，包含items、cost、method_used、keyword_search_supported、fallback_warning信息
        """
        items = []
        cost = 0.0
        actual_source_type = "api"
        fallback_used = False
        fallback_reason = None
        # 关键词搜索支持状态 - Requirements: 1.2
        keyword_search_supported = True
        keyword_fallback_warning = None
        
        try:
            # 根据source_type决定采集方式
            if source_type == "crawler":
                # 使用爬虫，失败时自动降级到 RSSHub
                crawler_success = False
                if platform in self.crawler_adapters:
                    try:
                        crawler_result = await self._collect_from_crawler(platform, max_count, keywords)
                        crawler_items = crawler_result.get("items", [])
                        if crawler_items:
                            items.extend(crawler_items)
                            actual_source_type = "crawler"
                            self.call_stats["crawler"] += 1
                            crawler_success = True
                            # 记录关键词搜索支持状态 - Requirements: 1.2
                            keyword_search_supported = crawler_result.get("keyword_search_supported", True)
                            keyword_fallback_warning = crawler_result.get("fallback_warning")
                            logger.info(f"爬虫采集 {platform}: {len(crawler_items)} 条")
                    except CrawlerError as e:
                        fallback_reason = f"爬虫采集失败: {str(e)}"
                        logger.warning(f"{fallback_reason}，尝试降级到 RSSHub")
                
                # 爬虫失败或无数据时，降级到 RSSHub
                if not crawler_success and self.rsshub_adapter and self.rsshub_adapter.is_healthy():
                    if platform in self.rsshub_adapter.get_supported_platforms():
                        try:
                            rsshub_items = await self._collect_from_rsshub(platform, max_count, keywords)
                            if rsshub_items:
                                items.extend(rsshub_items)
                                actual_source_type = "rsshub"
                                fallback_used = True
                                self.call_stats["rsshub"] += 1
                                logger.info(f"RSSHub采集 {platform}: {len(rsshub_items)} 条 (爬虫降级)")
                        except (RSSHubError, CrawlerError) as e:
                            logger.error(f"RSSHub 降级采集也失败: {str(e)}")
                    else:
                        logger.warning(f"RSSHub 不支持平台 {platform}")
                elif not crawler_success:
                    logger.warning(f"平台 {platform} 爬虫采集失败且 RSSHub 不可用")
            
            elif source_type == "api":
                # 仅使用API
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
                        actual_source_type = "api"
                        logger.info(f"API采集 {platform}: {len(api_items)} 条")
                    except JuheAPIError as e:
                        logger.warning(f"API采集失败: {str(e)}")
                else:
                    logger.warning("API适配器未配置")
            
            elif source_type == "ai":
                # AI智能采集（使用Jina Reader）
                if self.jina_adapter:
                    try:
                        # 构建平台对应的URL
                        platform_urls = {
                            "weibo": "https://s.weibo.com/top/summary",
                            "zhihu": "https://www.zhihu.com/hot",
                            "baidu": "https://top.baidu.com/board?tab=realtime",
                            "douyin": "https://www.douyin.com/hot"
                        }
                        url = platform_urls.get(platform)
                        if url:
                            extracted = await self.jina_adapter.extract_content(url)
                            item = self.jina_adapter.convert_to_collected_item(extracted, platform)
                            items.append(item)
                            cost += self.jina_adapter.estimate_cost(1)
                            self.call_stats["jina"] += 1
                            actual_source_type = "ai"
                            logger.info(f"AI智能采集 {platform}: 1 条")
                        else:
                            logger.warning(f"平台 {platform} 不支持AI智能采集")
                    except JinaReaderError as e:
                        logger.warning(f"AI智能采集失败: {str(e)}")
                else:
                    logger.warning("Jina Reader适配器未配置")
            
            else:  # auto - 自动选择（带故障转移）
                # 优先尝试API
                api_success = False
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
                        api_success = True
                        actual_source_type = "api"
                        logger.info(f"API采集 {platform}: {len(api_items)} 条")
                    except JuheAPIError as e:
                        fallback_reason = f"API采集失败: {str(e)}"
                        logger.warning(f"{fallback_reason}，尝试切换到爬虫")
                
                # 如果API失败，自动切换到爬虫 - 传递关键词参数
                if not api_success and platform in self.crawler_adapters:
                    try:
                        crawler_result = await self._collect_from_crawler(
                            platform,
                            max_count,
                            keywords
                        )
                        crawler_items = crawler_result.get("items", [])
                        items.extend(crawler_items)
                        actual_source_type = "crawler"
                        fallback_used = True
                        # 记录关键词搜索支持状态 - Requirements: 1.2
                        keyword_search_supported = crawler_result.get("keyword_search_supported", True)
                        keyword_fallback_warning = crawler_result.get("fallback_warning")
                        self.call_stats["crawler"] += 1
                        logger.info(f"爬虫采集 {platform}: {len(crawler_items)} 条 (故障转移)")
                    except CrawlerError as e:
                        crawler_error = f"爬虫采集失败: {str(e)}"
                        logger.warning(f"{crawler_error}，尝试切换到RSSHub")
                        
                        # 如果爬虫也失败，尝试 RSSHub - Requirements: 4.1, 4.2
                        rsshub_success = False
                        if self.rsshub_adapter and self.rsshub_adapter.is_healthy():
                            try:
                                rsshub_items = await self._collect_from_rsshub(
                                    platform,
                                    max_count,
                                    keywords
                                )
                                if rsshub_items:
                                    items.extend(rsshub_items)
                                    actual_source_type = "rsshub"
                                    fallback_used = True
                                    fallback_reason = crawler_error
                                    self.call_stats["rsshub"] += 1
                                    rsshub_success = True
                                    logger.info(f"RSSHub采集 {platform}: {len(rsshub_items)} 条 (故障转移)")
                            except (RSSHubError, CrawlerError) as e:
                                logger.warning(f"RSSHub采集失败: {str(e)}，尝试切换到AI智能采集")
                        
                        # 如果 RSSHub 也失败，尝试AI智能采集
                        if not rsshub_success and self.jina_adapter:
                            try:
                                platform_urls = {
                                    "weibo": "https://s.weibo.com/top/summary",
                                    "zhihu": "https://www.zhihu.com/hot",
                                    "baidu": "https://top.baidu.com/board?tab=realtime",
                                    "douyin": "https://www.douyin.com/hot"
                                }
                                url = platform_urls.get(platform)
                                if url:
                                    extracted = await self.jina_adapter.extract_content(url)
                                    item = self.jina_adapter.convert_to_collected_item(extracted, platform)
                                    items.append(item)
                                    cost += self.jina_adapter.estimate_cost(1)
                                    self.call_stats["jina"] += 1
                                    actual_source_type = "ai"
                                    fallback_used = True
                                    fallback_reason = crawler_error
                                    logger.info(f"AI智能采集 {platform}: 1 条 (故障转移)")
                            except JinaReaderError as e:
                                logger.error(f"AI智能采集也失败: {str(e)}")
                
                # 如果API未配置，直接尝试爬虫 - 传递关键词参数
                if not api_success and not self.juhe_adapter and platform in self.crawler_adapters:
                    try:
                        crawler_result = await self._collect_from_crawler(
                            platform,
                            max_count,
                            keywords
                        )
                        crawler_items = crawler_result.get("items", [])
                        items.extend(crawler_items)
                        actual_source_type = "crawler"
                        # 记录关键词搜索支持状态 - Requirements: 1.2
                        keyword_search_supported = crawler_result.get("keyword_search_supported", True)
                        keyword_fallback_warning = crawler_result.get("fallback_warning")
                        self.call_stats["crawler"] += 1
                        logger.info(f"爬虫采集 {platform}: {len(crawler_items)} 条")
                    except CrawlerError as e:
                        logger.warning(f"爬虫采集失败: {str(e)}，尝试切换到RSSHub")
                        
                        # 爬虫失败，尝试 RSSHub - Requirements: 4.1, 4.2
                        if self.rsshub_adapter and self.rsshub_adapter.is_healthy():
                            try:
                                rsshub_items = await self._collect_from_rsshub(
                                    platform,
                                    max_count,
                                    keywords
                                )
                                if rsshub_items:
                                    items.extend(rsshub_items)
                                    actual_source_type = "rsshub"
                                    fallback_used = True
                                    fallback_reason = f"爬虫采集失败: {str(e)}"
                                    self.call_stats["rsshub"] += 1
                                    logger.info(f"RSSHub采集 {platform}: {len(rsshub_items)} 条 (故障转移)")
                            except (RSSHubError, CrawlerError) as rsshub_e:
                                logger.error(f"RSSHub采集也失败: {str(rsshub_e)}")
                
                # 如果没有爬虫但有 RSSHub，直接使用 RSSHub - Requirements: 4.1
                if not api_success and not self.juhe_adapter and platform not in self.crawler_adapters:
                    if self.rsshub_adapter and self.rsshub_adapter.is_healthy():
                        if platform in self.rsshub_adapter.get_supported_platforms():
                            try:
                                rsshub_items = await self._collect_from_rsshub(
                                    platform,
                                    max_count,
                                    keywords
                                )
                                if rsshub_items:
                                    items.extend(rsshub_items)
                                    actual_source_type = "rsshub"
                                    self.call_stats["rsshub"] += 1
                                    logger.info(f"RSSHub采集 {platform}: {len(rsshub_items)} 条")
                            except (RSSHubError, CrawlerError) as e:
                                logger.error(f"RSSHub采集失败: {str(e)}")
            
            # AI优化（如果启用）
            if use_ai_optimization and items and self.dify_adapter:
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
                "cost": cost,
                "method_used": actual_source_type,
                "fallback_used": fallback_used,
                "fallback_reason": fallback_reason,
                # 关键词搜索支持状态 - Requirements: 1.2
                "keyword_search_supported": keyword_search_supported,
                "keyword_fallback_warning": keyword_fallback_warning
            }
            
        except Exception as e:
            logger.error(f"平台 {platform} 采集失败: {str(e)}")
            raise
    
    async def _collect_from_crawler_legacy(
        self,
        platform: str,
        max_count: int,
        keywords: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        从爬虫采集数据（旧版方法，保留兼容性）
        
        根据是否提供关键词决定调用搜索还是热搜：
        - 如果提供了关键词且爬虫支持搜索，调用 search_by_keywords
        - 否则调用 fetch_trending 获取热搜数据
        
        Args:
            platform: 平台名称
            max_count: 最大数量
            keywords: 关键词列表（可选）
            
        Returns:
            采集的数据列表
            
        Requirements: 1.1, 1.3
        """
        adapter = self.crawler_adapters.get(platform)
        if not adapter:
            raise ValueError(f"不支持的平台: {platform}")
        
        # 检查是否启用
        status = self.crawler_status.get(platform)
        if status and not status.enabled:
            raise CrawlerError(f"平台 {platform} 的爬虫已禁用")
        
        try:
            # 记录开始时间
            start_time = datetime.now()
            
            # 检查是否有有效的关键词
            has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
            
            if has_keywords and adapter.supports_keyword_search():
                # 使用关键词搜索
                valid_keywords = [k.strip() for k in keywords if k and k.strip()]
                logger.info(f"爬虫关键词搜索 {platform}: keywords={valid_keywords}")
                raw_items = await adapter.search_by_keywords(valid_keywords, max_count)
            else:
                # 获取热搜数据
                if has_keywords and not adapter.supports_keyword_search():
                    logger.warning(f"平台 {platform} 不支持关键词搜索，将获取热搜数据")
                raw_items = await adapter.fetch_trending(max_count)
            
            # 记录响应时间
            response_time = (datetime.now() - start_time).total_seconds()
            
            # 更新状态
            if status:
                status.total_requests += 1
                status.success_count += 1
                status.last_success_time = datetime.now()
                status.average_response_time = (
                    (status.average_response_time * (status.success_count - 1) + response_time)
                    / status.success_count
                )
                status.update_health_status()
            
            # 转换为标准格式
            items = []
            for raw_item in raw_items:
                # 如果已经是字典格式，直接使用
                if isinstance(raw_item, dict):
                    items.append(raw_item)
                else:
                    # 否则转换为字典
                    items.append(self._item_to_dict(raw_item))
            
            logger.info(f"爬虫采集成功 {platform}: {len(items)} 条，耗时 {response_time:.2f}秒")
            return items
            
        except Exception as e:
            # 更新失败状态
            if status:
                status.total_requests += 1
                status.failure_count += 1
                status.last_failure_time = datetime.now()
                status.error_message = str(e)
                status.update_health_status()
            
            logger.error(f"爬虫采集失败 {platform}: {str(e)}")
            raise CrawlerError(f"爬虫采集失败: {str(e)}")
    
    async def collect_batch(
        self,
        batch_requests: List[Dict[str, Any]],
        max_concurrent: int = 5
    ) -> List[CollectionResult]:
        """
        批量采集数据（优化的批处理）
        
        Args:
            batch_requests: 批量请求列表，每个请求包含采集参数
                [
                    {
                        "platforms": ["weibo", "zhihu"],
                        "keywords": ["关键词"],
                        "max_count": 10,
                        "use_ai_optimization": False,
                        "source_type": "auto"
                    },
                    ...
                ]
            max_concurrent: 最大并发数
            
        Returns:
            采集结果列表
        """
        start_time = datetime.now()
        
        # 使用信号量限制并发
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def collect_single_request(request):
            """处理单个采集请求"""
            async with semaphore:
                return await self.collect(
                    platforms=request.get("platforms", []),
                    keywords=request.get("keywords"),
                    max_count=request.get("max_count", 10),
                    use_ai_optimization=request.get("use_ai_optimization", False),
                    strategy=CollectorStrategy(request.get("strategy", "auto")),
                    source_type=request.get("source_type", "auto"),
                    max_concurrent=1  # 单个请求内部不再并发
                )
        
        # 并发执行所有请求
        tasks = [collect_single_request(req) for req in batch_requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"批量请求 {i} 失败: {str(result)}")
                # 从原始请求中获取关键词信息 - Requirements: 4.1
                request = batch_requests[i]
                keywords = request.get("keywords")
                has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
                valid_keywords = [k.strip() for k in keywords if k and k.strip()] if has_keywords else None
                
                final_results.append(CollectionResult(
                    success=False,
                    collected_count=0,
                    items=[],
                    cost=0.0,
                    strategy_used="auto",
                    errors=[str(result)],
                    search_keywords=valid_keywords,
                    is_keyword_search=has_keywords
                ))
            else:
                final_results.append(result)
        
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(
            f"批量采集完成: {len(batch_requests)}个请求, "
            f"耗时{duration:.2f}秒, 并发数={max_concurrent}"
        )
        
        return final_results
    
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
            # 关键词匹配信息 - Requirements: 3.2
            "matched_keywords": getattr(item, 'matched_keywords', []) or [],
            "relevance_score": getattr(item, 'relevance_score', 0.0) or 0.0,
            "images": item.images or [],
            "created_at": item.created_at,
            "metadata": item.metadata or {},
            "ai_optimized": False
        }
    
    def _add_keyword_matching_info(
        self,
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
    
    async def get_performance_stats(self) -> Dict[str, Any]:
        """
        获取性能统计信息
        
        Returns:
            性能统计数据
        """
        stats = {
            "cost": self.get_cost_stats(),
            "timestamp": datetime.now().isoformat()
        }
        
        # 缓存统计
        if self.crawler_cache:
            stats["cache"] = await self.crawler_cache.get_statistics()
        
        # 批处理统计
        if self.batch_writer:
            stats["batch_processor"] = self.batch_writer.batch_processor.get_statistics()
        
        # 爬虫状态统计
        crawler_stats = []
        for platform, status in self.crawler_status.items():
            crawler_stats.append({
                "platform": platform,
                "enabled": status.enabled,
                "total_requests": status.total_requests,
                "success_count": status.success_count,
                "failure_count": status.failure_count,
                "success_rate": status.success_rate,
                "average_response_time": status.average_response_time,
                "health_status": status.health_status,
            })
        stats["crawlers"] = crawler_stats
        
        # RSSHub 统计 - Requirements: 2.1
        if self.rsshub_adapter:
            stats["rsshub"] = self.rsshub_adapter.get_health_status()
        
        # 内存使用情况
        try:
            stats["memory"] = MemoryOptimizer.get_memory_usage()
        except Exception as e:
            logger.warning(f"获取内存使用情况失败: {str(e)}")
            stats["memory"] = None
        
        return stats
    
    def reset_stats(self):
        """重置统计信息"""
        self.total_cost = 0.0
        self.call_stats = {
            "juhe": 0,
            "jina": 0,
            "dify": 0,
            "crawler": 0,
            "rsshub": 0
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
        
        # 测试 RSSHub - Requirements: 2.1
        if self.rsshub_adapter:
            try:
                results["rsshub"] = await self.rsshub_adapter.test_connection()
            except Exception as e:
                logger.error(f"RSSHub测试失败: {str(e)}")
                results["rsshub"] = False
        else:
            results["rsshub"] = False
        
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


    async def _collect_from_crawler(
        self,
        platform: str,
        max_count: int,
        keywords: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        使用爬虫采集数据
        
        根据是否提供关键词决定调用搜索还是热搜：
        - 如果提供了关键词且爬虫支持搜索，调用 search_by_keywords
        - 否则调用 fetch_trending 获取热搜数据
        
        Args:
            platform: 平台名称
            max_count: 最大数量
            keywords: 关键词列表（可选）
            
        Returns:
            采集结果字典，包含:
            - items: 采集的数据列表
            - keyword_search_supported: 是否支持关键词搜索
            - fallback_warning: 降级警告信息（如果有）
            
        Requirements: 1.1, 1.2, 1.3
        """
        crawler = self.crawler_adapters.get(platform)
        if not crawler:
            raise CrawlerError(f"平台 {platform} 的爬虫适配器未注册")
        
        # 初始化返回结果
        result = {
            "items": [],
            "keyword_search_supported": True,
            "fallback_warning": None
        }
        
        try:
            # 更新状态
            status = self.crawler_status.get(platform)
            if status:
                status.total_requests += 1
            
            # 执行爬取 - 使用统一的 collect 方法，根据关键词决定采集方式
            start_time = datetime.now()
            
            # 检查是否有有效的关键词
            has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
            valid_keywords = [k.strip() for k in keywords if k and k.strip()] if has_keywords else []
            
            # 检查爬虫是否支持关键词搜索 - Requirements: 1.2
            supports_keyword_search = crawler.supports_keyword_search()
            result["keyword_search_supported"] = supports_keyword_search
            
            if has_keywords:
                logger.info(f"[关键词传递] 平台 {platform}: 收到关键词 {valid_keywords}, 支持关键词搜索: {supports_keyword_search}")
            
            if has_keywords and supports_keyword_search:
                # 使用关键词搜索 - Requirements: 1.1
                logger.info(f"爬虫关键词搜索 {platform}: keywords={valid_keywords}")
                items = await crawler.search_by_keywords(valid_keywords, max_count)
                logger.info(f"[关键词传递] 平台 {platform}: 关键词搜索完成，返回 {len(items)} 条结果")
            else:
                # 获取热搜数据
                if has_keywords and not supports_keyword_search:
                    # 设置降级警告 - Requirements: 1.2
                    warning_msg = f"平台 {platform} 不支持关键词搜索，显示的是热门话题而非关键词相关内容"
                    result["fallback_warning"] = warning_msg
                    logger.warning(f"[关键词传递] {warning_msg}")
                items = await crawler.fetch_trending(count=max_count)
            
            result["items"] = items
            response_time = (datetime.now() - start_time).total_seconds()
            
            # 更新成功统计
            if status:
                status.success_count += 1
                status.last_success_time = datetime.now()
                status.average_response_time = (
                    (status.average_response_time * (status.success_count - 1) + response_time)
                    / status.success_count
                )
                status.update_health_status()
            
            self.call_stats["crawler"] += 1
            logger.info(f"爬虫采集 {platform}: {len(items)} 条")
            
            return result
            
        except Exception as e:
            # 更新失败统计
            if status:
                status.failure_count += 1
                status.last_failure_time = datetime.now()
                status.error_message = str(e)
                status.update_health_status()
            
            logger.error(f"爬虫采集失败 {platform}: {str(e)}")
            raise
    
    async def _collect_from_rsshub(
        self,
        platform: str,
        max_count: int,
        keywords: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        使用 RSSHub 采集数据
        
        作为原生爬虫的降级数据源，当原生爬虫失败时自动切换到 RSSHub
        
        注意：RSSHub 不支持真正的关键词搜索，只能获取热搜后进行过滤。
        如果关键词过滤后无结果，会返回该平台的热搜数据并标记为"无匹配关键词"。
        
        Args:
            platform: 平台名称
            max_count: 最大数量
            keywords: 关键词列表（可选）
            
        Returns:
            采集的数据列表
            
        Requirements: 4.1, 4.2
        """
        if not self.rsshub_adapter:
            raise RSSHubError("RSSHub 适配器未初始化")
        
        if not self.rsshub_adapter.is_healthy():
            raise RSSHubError("RSSHub 服务不健康")
        
        # 检查平台是否支持
        if platform not in self.rsshub_adapter.get_supported_platforms():
            raise RSSHubError(f"RSSHub 不支持平台: {platform}")
        
        try:
            start_time = datetime.now()
            
            # 检查是否有有效的关键词
            has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords if k)
            valid_keywords = [k.strip() for k in keywords if k and k.strip()] if has_keywords else []
            
            items = []
            keyword_matched = False
            
            if has_keywords:
                # 尝试使用关键词搜索（RSSHub 通过过滤实现）
                logger.info(f"RSSHub 关键词搜索 {platform}: keywords={valid_keywords}")
                
                # 先获取该平台的热搜数据
                platform_items = await self.rsshub_adapter.fetch_platform_data(platform, max_count * 3)
                
                # 在本地进行关键词过滤
                keywords_lower = [k.lower() for k in valid_keywords]
                for item in platform_items:
                    title = (item.get('title') or '').lower()
                    content = (item.get('content') or '').lower()
                    combined_text = f"{title} {content}"
                    
                    matched = [kw for kw in valid_keywords if kw.lower() in combined_text]
                    if matched:
                        item['matched_keywords'] = matched
                        item['relevance_score'] = len(matched) / len(valid_keywords)
                        items.append(item)
                        keyword_matched = True
                
                # 如果关键词过滤后无结果，返回热搜数据并标记
                # 限制为 5 条，避免返回过多无关数据
                if not items:
                    fallback_count = min(5, max_count)  # 无匹配时最多返回5条热搜
                    logger.warning(
                        f"RSSHub 关键词搜索 {platform} 无匹配结果 (keywords={valid_keywords})，"
                        f"返回 {fallback_count} 条热搜数据"
                    )
                    items = platform_items[:fallback_count]
                    # 标记为无匹配关键词
                    for item in items:
                        item['matched_keywords'] = []
                        item['relevance_score'] = 0.0
                        if 'metadata' not in item:
                            item['metadata'] = {}
                        item['metadata']['keyword_search_fallback'] = True
                        item['metadata']['original_keywords'] = valid_keywords
                else:
                    # 按相关度排序并限制数量
                    items.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
                    items = items[:max_count]
            else:
                # 获取热搜数据
                items = await self.rsshub_adapter.fetch_platform_data(platform, max_count)
            
            response_time = (datetime.now() - start_time).total_seconds()
            
            # 为每个项目添加 method_used 标记 - Requirements: 4.2
            for item in items:
                if 'metadata' not in item:
                    item['metadata'] = {}
                item['metadata']['method_used'] = 'rsshub'
                item['metadata']['source_type'] = 'rsshub'
                if has_keywords:
                    item['metadata']['search_keywords'] = valid_keywords
                    item['metadata']['is_keyword_search'] = True
                    item['metadata']['keyword_matched'] = keyword_matched
            
            logger.info(
                f"RSSHub 采集 {platform}: {len(items)} 条，耗时 {response_time:.2f}秒"
                f"{' (关键词匹配)' if keyword_matched else ' (热搜数据)' if has_keywords else ''}"
            )
            return items
            
        except Exception as e:
            logger.error(f"RSSHub 采集失败 {platform}: {str(e)}")
            raise RSSHubError(f"RSSHub 采集失败: {str(e)}")
    
    def _select_data_source(
        self,
        platform: str,
        strategy: CollectorStrategy
    ) -> CollectorStrategy:
        """
        选择数据源策略（API优先，失败自动切换到爬虫）
        
        Args:
            platform: 平台名称
            strategy: 请求的策略
            
        Returns:
            实际使用的策略
        """
        # 如果指定了策略，使用指定的策略
        if strategy != CollectorStrategy.AUTO:
            return strategy
        
        # 自动选择：API优先
        if self.juhe_adapter and platform in ["weibo", "zhihu", "baidu"]:
            # 如果有爬虫作为备份，使用混合模式
            if platform in self.crawler_adapters:
                return CollectorStrategy.HYBRID
            return CollectorStrategy.API_ONLY
        
        # 如果没有API，检查是否有爬虫
        if platform in self.crawler_adapters:
            return CollectorStrategy.HYBRID
        
        # 默认AI采集
        return CollectorStrategy.AI_ONLY
    
    def _standardize_data(
        self,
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
    
    def _deduplicate_data(
        self,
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
    
    def _validate_data_quality(
        self,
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
    
    def get_crawler_status(self, platform: str = None) -> Dict[str, Any]:
        """
        获取爬虫状态
        
        Args:
            platform: 平台名称，如果为None则返回所有平台状态
            
        Returns:
            状态信息
        """
        if platform:
            status = self.crawler_status.get(platform)
            if status:
                return status.to_dict()
            return {}
        
        # 返回所有平台状态
        return {
            platform: status.to_dict()
            for platform, status in self.crawler_status.items()
        }
    
    async def test_crawler(self, platform: str) -> bool:
        """
        测试爬虫连接
        
        Args:
            platform: 平台名称
            
        Returns:
            测试是否成功
        """
        crawler = self.crawler_adapters.get(platform)
        if not crawler:
            return False
        
        try:
            return await crawler.test_connection()
        except Exception as e:
            logger.error(f"爬虫测试失败 {platform}: {str(e)}")
            return False
    
    async def reinitialize_adapters(self, user_id: Optional[int] = None):
        """
        重新初始化API适配器（当配置变更时调用）
        
        Args:
            user_id: 用户ID（用于从数据库加载API配置）
            
        需求: 1.5 - 当API密钥配置发生变更时，下次采集使用更新后的配置
        """
        try:
            effective_user_id = user_id or self.user_id
            
            # 清理现有API适配器
            if self.juhe_adapter:
                await self.juhe_adapter.__aexit__(None, None, None)
                self.juhe_adapter = None
            if self.jina_adapter:
                await self.jina_adapter.__aexit__(None, None, None)
                self.jina_adapter = None
            if self.dify_adapter:
                await self.dify_adapter.__aexit__(None, None, None)
                self.dify_adapter = None
            
            # 重新加载API配置
            juhe_config = await self.config_manager.get_api_config("juhe", user_id=effective_user_id)
            jina_config = await self.config_manager.get_api_config("jina_reader", user_id=effective_user_id)
            dify_config = await self.config_manager.get_api_config("dify", user_id=effective_user_id)
            
            # 重新初始化API适配器
            if juhe_config and juhe_config.get("api_key"):
                self.juhe_adapter = JuheAPIAdapter(juhe_config["api_key"])
                await self.juhe_adapter.__aenter__()
                logger.info("JuheAPI适配器重新初始化成功")
            
            if jina_config and jina_config.get("api_key"):
                self.jina_adapter = JinaReaderAdapter(jina_config["api_key"])
                await self.jina_adapter.__aenter__()
                logger.info("JinaReader适配器重新初始化成功")
            
            if dify_config and dify_config.get("api_key"):
                self.dify_adapter = DifyAgentAdapter(
                    dify_config["api_key"],
                    dify_config.get("agent_id")
                )
                await self.dify_adapter.__aenter__()
                logger.info("Dify适配器重新初始化成功")
            
            logger.info(f"API适配器重新初始化完成 - user_id: {effective_user_id}")
            
        except Exception as e:
            logger.error(f"API适配器重新初始化失败: {str(e)}")
            raise
    
    def has_any_api_configured(self) -> bool:
        """
        检查是否有任何API服务已配置
        
        Returns:
            是否有至少一个API服务已配置
            
        需求: 1.4 - 未配置任何API密钥时显示配置引导提示
        """
        return (
            self.juhe_adapter is not None or
            self.jina_adapter is not None or
            self.dify_adapter is not None or
            len(self.crawler_adapters) > 0 or  # 爬虫也算作可用的采集方式
            (self.rsshub_adapter is not None and self.rsshub_adapter.is_healthy())  # RSSHub
        )
    
    def get_configured_services(self) -> Dict[str, bool]:
        """
        获取各服务的配置状态
        
        Returns:
            服务配置状态字典
        """
        return {
            "juhe": self.juhe_adapter is not None,
            "jina_reader": self.jina_adapter is not None,
            "dify": self.dify_adapter is not None,
            "crawler": len(self.crawler_adapters) > 0,
            "rsshub": self.rsshub_adapter is not None and self.rsshub_adapter.is_healthy()
        }


# 便捷函数
async def create_collector_manager(config_manager: ConfigManager, user_id: Optional[int] = None) -> CollectorManager:
    """
    创建采集管理器实例
    
    Args:
        config_manager: 配置管理器
        user_id: 用户ID（用于从数据库加载API配置）
        
    Returns:
        采集管理器实例
    """
    manager = CollectorManager(config_manager, user_id=user_id)
    await manager.initialize(user_id=user_id)
    return manager
