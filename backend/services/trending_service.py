
"""
热门话题服务
从数据库读取热门话题，后台任务从 RSSHub 更新数据库

Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 3.1, 3.2, 4.1, 4.2, 4.3
Feature: hot-topics-database-cache
"""
import asyncio
import logging
import hashlib
import json
from typing import List, Dict, Any, Optional, TYPE_CHECKING
from datetime import datetime, timedelta
from dataclasses import dataclass, field

# Redis 缓存已禁用，直接从数据库查询

if TYPE_CHECKING:
    from backend.repositories.trending_repository import TrendingRepository

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    """
    并发获取结果数据类
    
    **Feature: hot-topics-preload-optimization, Property 3: Independent platform fetch results**
    每个平台的成功/失败独立记录，不影响其他平台
    """
    topics: List[Dict[str, Any]] = field(default_factory=list)
    success_platforms: List[str] = field(default_factory=list)
    failed_platforms: List[str] = field(default_factory=list)
    is_partial_success: bool = False
    is_all_failed: bool = False
    fetch_time: datetime = field(default_factory=datetime.now)
    duration: float = 0.0  # 秒


class TrendingService:
    """
    热门话题服务
    
    **Feature: hot-topics-database-cache**
    
    从数据库读取热门话题数据（<100ms 响应），后台任务负责从 RSSHub 更新数据库。
    
    核心功能：
    - 从数据库读取话题（毫秒级响应）
    - 后台刷新数据库（从 RSSHub 获取）
    - 平台过滤
    - 降级处理
    """
    
    # 支持的平台列表
    # 注意: baidu 已从列表中移除，因为 RSSHub 不支持该路由
    SUPPORTED_PLATFORMS = [
        'weibo', 'zhihu', '36kr', 
        'huxiu', 'sspai', 'ithome', 'wallstreetcn', 'cls'
    ]
    
    # 数据过期时间（分钟）
    DATA_STALE_MINUTES = 30
    
    def __init__(
        self, 
        rsshub_adapter=None, 
        repository: "TrendingRepository" = None,
        cache_ttl: int = 300
    ):
        """
        初始化热门话题服务
        
        Args:
            rsshub_adapter: RSSHub 适配器实例
            repository: TrendingRepository 数据库仓库实例
            cache_ttl: 已废弃，保留参数兼容性
        """
        self.rsshub = rsshub_adapter
        self.repository = repository
        self.cache_ttl = cache_ttl
        self._scheduler = None  # 后台调度器引用
        self._refresh_locks = {platform: asyncio.Lock() for platform in self.SUPPORTED_PLATFORMS}
        self._last_fetch_result: Optional[FetchResult] = None
        
        logger.info("TrendingService 初始化完成，使用数据库作为主存储")
    
    def set_rsshub_adapter(self, adapter):
        """设置 RSSHub 适配器"""
        self.rsshub = adapter
    
    def set_repository(self, repository: "TrendingRepository"):
        """设置数据库仓库"""
        self.repository = repository
        logger.info("TrendingService 已关联数据库仓库")
    
    def set_scheduler(self, scheduler):
        """
        设置调度器引用
        
        Args:
            scheduler: BackgroundScheduler 实例
        """
        self._scheduler = scheduler
        logger.info("TrendingService 已关联调度器")
    
    async def fetch_all_platforms_concurrent(self, limit: int = 20) -> FetchResult:
        """
        并发获取所有平台数据
        
        使用 asyncio.gather 并发获取所有平台，每个平台独立处理成功/失败。
        
        **Feature: hot-topics-preload-optimization, Property 3: Independent platform fetch results**
        每个平台的获取结果独立，一个平台失败不影响其他平台。
        
        Args:
            limit: 每个平台返回的数量限制
            
        Returns:
            FetchResult 包含：
            - topics: 所有成功获取的话题
            - success_platforms: 成功的平台列表
            - failed_platforms: 失败的平台列表
            - is_partial_success: 是否部分成功
            - is_all_failed: 是否全部失败
            - fetch_time: 获取时间
            - duration: 耗时（秒）
        """
        start_time = datetime.now()
        
        if not self.rsshub:
            logger.error("RSSHub 适配器未初始化")
            return FetchResult(
                is_all_failed=True,
                fetch_time=start_time,
                duration=0.0
            )
        
        platforms = self.SUPPORTED_PLATFORMS
        logger.info(f"开始并发获取 {len(platforms)} 个平台的热门话题")
        
        # 创建所有平台的获取任务
        async def fetch_single_platform(platform: str) -> tuple:
            """获取单个平台数据，返回 (platform, topics, error)"""
            try:
                items = await self.rsshub.fetch_platform_data(platform, count=limit)
                topics = []
                for idx, item in enumerate(items, 1):
                    topic = self._convert_to_topic(item, platform, idx)
                    topics.append(topic)
                return (platform, topics, None)
            except Exception as e:
                logger.warning(f"获取 {platform} 数据失败: {str(e)}")
                return (platform, [], str(e))
        
        # 并发执行所有平台的获取任务
        tasks = [fetch_single_platform(p) for p in platforms]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        all_topics = []
        success_platforms = []
        failed_platforms = []
        
        for result in results:
            if isinstance(result, Exception):
                # asyncio.gather 捕获的异常
                logger.error(f"平台获取任务异常: {str(result)}")
                continue
            
            platform, topics, error = result
            if error is None and topics:
                success_platforms.append(platform)
                all_topics.extend(topics)
                logger.debug(f"平台 {platform} 获取成功，{len(topics)} 条话题")
            else:
                failed_platforms.append(platform)
                if error:
                    logger.debug(f"平台 {platform} 获取失败: {error}")
        
        # 按热度排序
        all_topics = self._sort_by_heat(all_topics)
        
        # 计算耗时
        duration = (datetime.now() - start_time).total_seconds()
        
        # 判断成功状态
        total_platforms = len(platforms)
        success_count = len(success_platforms)
        is_all_failed = success_count == 0
        is_partial_success = 0 < success_count < total_platforms
        
        logger.info(
            f"并发获取完成: 成功 {success_count}/{total_platforms} 个平台, "
            f"共 {len(all_topics)} 条话题, 耗时 {duration:.2f}秒"
        )
        
        fetch_result = FetchResult(
            topics=all_topics,
            success_platforms=success_platforms,
            failed_platforms=failed_platforms,
            is_partial_success=is_partial_success,
            is_all_failed=is_all_failed,
            fetch_time=start_time,
            duration=duration
        )
        self._last_fetch_result = fetch_result
        return fetch_result
    
    async def get_trending_topics(
        self,
        platform: Optional[str] = None,
        limit: int = 20,
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        获取热门话题
        
        **Feature: hot-topics-database-cache, Property 1: Database read returns immediately**
        优先从数据库读取，响应时间 <100ms
        
        **Feature: hot-topics-preload-optimization, Property 4: Partial success returns only successful data**
        部分成功时只返回成功数据，不包含 warning/error 字段。
        
        **Feature: hot-topics-preload-optimization, Property 5: All-fail returns error**
        全部失败时返回错误响应。
        
        Args:
            platform: 平台名称，None 表示获取所有平台
            limit: 返回数量限制
            force_refresh: 是否强制刷新（触发后台刷新，但仍返回数据库数据）
            
        Returns:
            包含话题列表和元数据的字典：
            - 成功: {'topics': [...], 'lastUpdated': '...', 'source': 'database', 'isStale': bool}
            - 无数据: {'topics': [], 'lastUpdated': '...', 'source': 'none', 'error': '...'}
        """
        start_time = datetime.now()
        
        # 如果强制刷新，触发后台刷新任务（非阻塞）
        if force_refresh and self._scheduler:
            logger.info("触发后台刷新任务")
            asyncio.create_task(self._scheduler.trigger_refresh())
        
        # 优先从数据库读取
        if self.repository:
            try:
                # 从数据库获取数据
                if platform:
                    topics = await self.repository.get_topics_by_platform(platform, limit)
                else:
                    topics = await self.repository.get_all_topics(limit)
                
                # 获取最后更新时间
                last_update = await self.repository.get_last_update_time()
                last_updated = last_update.isoformat() if last_update else datetime.now().isoformat()
                
                # 检查数据是否过期
                is_stale = await self.repository.is_data_stale(self.DATA_STALE_MINUTES)
                
                # 计算响应时间
                duration_ms = (datetime.now() - start_time).total_seconds() * 1000
                logger.debug(f"数据库读取耗时: {duration_ms:.2f}ms, 返回 {len(topics)} 条话题")
                
                if topics:
                    return {
                        'status': 'success' if not is_stale else 'degraded',
                        'topics': topics[:limit], 'lastUpdated': last_updated,
                        'last_success_at': last_updated, 'source': 'cache' if is_stale else 'database',
                        'is_stale': is_stale, 'failed_platforms': [],
                        'warning': '数据已过期' if is_stale else None,
                        'isStale': is_stale
                    }
                
                # 数据库为空
                logger.info("数据库无数据，尝试从 RSSHub 获取")
                
            except Exception as e:
                logger.error(f"从数据库读取失败: {str(e)}")
        
        cache_key = self._get_cache_key(platform)
        
        # 如果没有数据库和缓存，尝试直接从 RSSHub 获取（兼容旧逻辑）
        if self.rsshub:
            return await self._fetch_and_return(platform, limit, cache_key)
        
        # 无数据可用
        logger.warning("无可用数据源")
        return {
                'status': 'degraded', 'topics': [],
                'lastUpdated': datetime.now().isoformat(), 'last_success_at': None,
                'source': 'none', 'is_stale': True, 'failed_platforms': [],
                'warning': '暂无数据，请等待后台刷新', 'isStale': True,
                'error': '暂无数据，请等待后台刷新'
            }
    
    async def _fetch_and_return(
        self, 
        platform: Optional[str], 
        limit: int, 
        cache_key: str
    ) -> Dict[str, Any]:
        """
        从 RSSHub 获取数据并返回（兼容旧逻辑）
        """
        # 使用并发获取方法
        if platform is None:
            # 获取所有平台 - 使用并发方法
            fetch_result = await self.fetch_all_platforms_concurrent(limit)
            
            if fetch_result.is_all_failed:
                # 全部失败：尝试返回过期缓存
                # 注意：Redis中的数据因为TTL机制，可能已自动删除，
                # 但如果还没删我们仍尝试获取（ignore_ttl对于Redis来说意味着我们可能需要另一个持久key，
                # 但这里简化为只要Redis里有就返回，或者我们可以设置较长的TTL）
                # 这里我们假设Redis key存在即有效，或者Redis已过期则返回None
                cached = await self._get_from_cache(cache_key)
                if cached:
                    logger.info("所有平台获取失败，返回可能过期的缓存数据")
                    return {
                        'topics': cached['topics'][:limit],
                        'lastUpdated': cached['lastUpdated'],
                        'source': 'cache',
                        'isStale': True,
                        'warning': 'RSSHub 服务暂时不可用，显示缓存数据'
                    }
                
                # 无缓存时返回错误
                logger.warning("所有平台获取失败且无缓存数据")
                return {
                    'status': 'degraded', 'topics': [],
                    'lastUpdated': datetime.now().isoformat(), 'last_success_at': None,
                    'source': 'none', 'is_stale': True, 'failed_platforms': fetch_result.failed_platforms,
                    'warning': 'RSSHub 服务不可用，暂无数据', 'isStale': True,
                    'error': 'RSSHub 服务不可用，暂无数据'
                }
            
            # 成功或部分成功：只返回成功数据，不包含 warning/error
            last_updated = fetch_result.fetch_time.isoformat()
            topics = fetch_result.topics[:limit]
            
            # 更新缓存
            await self._save_to_cache(cache_key, {
                'topics': fetch_result.topics,
                'lastUpdated': last_updated
            })
            
            return {
                'status': 'success' if not fetch_result.is_partial_success else 'degraded',
                'topics': topics, 'lastUpdated': last_updated, 'last_success_at': last_updated,
                'source': 'rsshub', 'is_stale': False,
                'failed_platforms': fetch_result.failed_platforms,
                'warning': ('部分平台不可用' if fetch_result.is_partial_success else None), 'isStale': False
            }
        
        # 获取单个平台 - 使用原有逻辑
        try:
            topics = await self._fetch_from_rsshub(platform, limit)
            last_updated = datetime.now().isoformat()
            
            # 更新缓存
            await self._save_to_cache(cache_key, {
                'topics': topics,
                'lastUpdated': last_updated
            })
            
            return {
                'topics': topics[:limit],
                'lastUpdated': last_updated,
                'source': 'rsshub',
                'isStale': False
            }
            
        except Exception as e:
            logger.error(f"从 RSSHub 获取热门话题失败: {str(e)}")
            
            # 降级处理：尝试返回缓存数据
            cached = await self._get_from_cache(cache_key)
            if cached:
                logger.info("RSSHub 不可用，返回缓存数据")
                return {
                    'topics': cached['topics'][:limit],
                    'lastUpdated': cached['lastUpdated'],
                    'source': 'cache',
                    'isStale': True,
                    'warning': 'RSSHub 服务暂时不可用，显示缓存数据'
                }
            
            # 无缓存时返回空列表
            logger.warning("RSSHub 不可用且无缓存数据")
            return {
                'topics': [],
                'lastUpdated': datetime.now().isoformat(),
                'source': 'none',
                'isStale': True,
                'error': 'RSSHub 服务不可用，暂无数据'
            }
    
    async def _fetch_from_rsshub(
        self,
        platform: Optional[str],
        limit: int
    ) -> List[Dict[str, Any]]:
        """
        从 RSSHub 获取数据
        
        Args:
            platform: 平台名称
            limit: 数量限制
            
        Returns:
            话题列表
            
        Raises:
            RuntimeError: 当所有平台都获取失败时
        """
        if not self.rsshub:
            raise RuntimeError("RSSHub 适配器未初始化")
        
        all_topics = []
        failed_platforms = []
        
        # 确定要获取的平台
        platforms = [platform] if platform else self.SUPPORTED_PLATFORMS
        
        for plat in platforms:
            if plat not in self.SUPPORTED_PLATFORMS:
                logger.warning(f"不支持的平台: {plat}")
                continue
            
            try:
                items = await self.rsshub.fetch_platform_data(plat, count=limit)
                
                for idx, item in enumerate(items, 1):
                    topic = self._convert_to_topic(item, plat, idx)
                    all_topics.append(topic)
                    
            except Exception as e:
                logger.warning(f"获取 {plat} 数据失败: {str(e)}")
                failed_platforms.append(plat)
                continue
        
        # 如果所有平台都失败，抛出异常触发降级
        if len(failed_platforms) == len(platforms) and len(platforms) > 0:
            raise RuntimeError(f"所有平台数据获取失败: {', '.join(failed_platforms)}")
        
        # 按热度排序（热度为 None 的排在最后）
        all_topics = self._sort_by_heat(all_topics)
        
        return all_topics
    
    def _convert_to_topic(
        self,
        item: Dict[str, Any],
        platform: str,
        rank: int
    ) -> Dict[str, Any]:
        """
        将 RSSHub 数据转换为统一的话题格式
        
        Args:
            item: RSSHub 返回的数据项
            platform: 平台名称
            rank: 排名
            
        Returns:
            标准化的话题数据
        """
        title = item.get('title', '')
        url = (item.get('source_url', '') or item.get('link', ''))[:2048]  # TrendingTopic.url 上限
        # 获取内容/描述（分别截断到 DTO 契约上限：description 4000 / content 8000）
        content = (item.get('content', '') or item.get('description', ''))[:8000]
        description = content[:4000]
        
        # 生成唯一 ID
        topic_id = self._generate_topic_id(platform, title, url)
        
        # 提取热度值
        heat_index = item.get('hot_value')
        if heat_index is None:
            # 尝试从 rank 推算热度
            heat_index = max(10000 - (rank - 1) * 100, 100)
        
        # 确定趋势（目前 RSSHub 不提供趋势数据，默认为 stable）
        trend = item.get('trend', 'stable')
        
        return {
            'id': topic_id,
            'title': title,
            'platform': platform,
            'heatIndex': heat_index,
            'trend': trend,
            'url': url,
            'rank': rank,
            'description': description,  # 已截断到 4000
            'content': content  # 已截断到 8000
        }
    
    def _sort_by_heat(self, topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        按热度降序排序，None 值排在最后
        
        Args:
            topics: 话题列表
            
        Returns:
            排序后的列表
        """
        def sort_key(topic):
            heat = topic.get('heatIndex')
            if heat is None:
                return (1, 0)  # None 排在最后
            return (0, -heat)  # 按热度降序
        
        return sorted(topics, key=sort_key)
    
    def _generate_topic_id(self, platform: str, title: str, url: str) -> str:
        """
        生成话题唯一 ID
        
        Args:
            platform: 平台
            title: 标题
            url: URL
            
        Returns:
            唯一 ID
        """
        content = f"{platform}:{title}:{url}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def _get_cache_key(self, platform: Optional[str]) -> str:
        """生成缓存键"""
        return f"trending:{platform or 'all'}"
    
    async def _get_from_cache(
        self,
        key: str
    ) -> Optional[Dict[str, Any]]:
        """
        缓存功能已禁用，始终返回 None
        
        Args:
            key: 缓存键
            
        Returns:
            始终返回 None
        """
        # Redis 缓存已禁用
        return None
    
    async def _save_to_cache(self, key: str, data: Dict[str, Any]):
        """
        缓存功能已禁用，不执行任何操作
        
        Args:
            key: 缓存键
            data: 缓存数据
        """
        # Redis 缓存已禁用，不执行保存操作
        pass
    
    async def get_cache_info(self, key: str) -> Optional[Dict[str, Any]]:
        """
        缓存功能已禁用，返回禁用状态
        
        Args:
            key: 缓存键
            
        Returns:
            缓存信息字典（显示禁用状态）
        """
        return {
            'exists': False,
            'is_valid': False,
            'disabled': True,
            'message': 'Redis 缓存已禁用'
        }
    
    async def refresh_topics_from_rsshub(self) -> Dict[str, Any]:
        """
        从 RSSHub 获取数据并更新数据库
        
        **Feature: hot-topics-database-cache, Property 4: Partial success saves only successful data**
        部分成功时只保存成功平台的数据
        
        **Feature: hot-topics-database-cache, Property 5: All-fail preserves existing data**
        全部失败时保持数据库现有数据不变
        
        Returns:
            {
                'success_platforms': [...],
                'failed_platforms': [...],
                'topics_count': int,
                'duration': float
            }
        """
        start_time = datetime.now()
        
        if not self.rsshub:
            logger.error("RSSHub 适配器未初始化，无法刷新")
            return {
                'success_platforms': [],
                'failed_platforms': self.SUPPORTED_PLATFORMS.copy(),
                'topics_count': 0,
                'duration': 0.0,
                'error': 'RSSHub 适配器未初始化'
            }
        
        # 使用并发获取所有平台数据
        locks = [self._refresh_locks.setdefault(p, asyncio.Lock()) for p in self.SUPPORTED_PLATFORMS]
        if any(lock.locked() for lock in locks):
            return {'success_platforms': [], 'failed_platforms': [], 'topics_count': 0, 'duration': 0.0, 'skipped': True}
        async with asyncio.Lock():
            for lock in locks:
                await lock.acquire()
            try:
                fetch_result = await self.fetch_all_platforms_concurrent(limit=30)
            finally:
                for lock in locks:
                    lock.release()
        
        # 计算耗时
        duration = (datetime.now() - start_time).total_seconds()
        
        # 如果全部失败，保持现有数据不变
        if fetch_result.is_all_failed:
            logger.warning("所有平台获取失败，保持数据库现有数据")
            return {
                'success_platforms': [],
                'failed_platforms': fetch_result.failed_platforms,
                'topics_count': 0,
                'duration': duration,
                'error': '所有平台获取失败'
            }
        
        # 有成功数据，更新数据库
        if self.repository and fetch_result.topics:
            try:
                # 只保存成功获取的数据
                saved_count = await self.repository.upsert_topics(fetch_result.topics)
                logger.info(
                    f"数据库更新完成: 保存 {saved_count} 条话题, "
                    f"成功平台: {fetch_result.success_platforms}"
                )
            except Exception as e:
                logger.error(f"保存到数据库失败: {str(e)}")
        
        return {
            'success_platforms': fetch_result.success_platforms,
            'failed_platforms': fetch_result.failed_platforms,
            'topics_count': len(fetch_result.topics),
            'duration': duration
        }
    
    async def clear_cache(self, platform: Optional[str] = None):
        """
        缓存功能已禁用，不执行任何操作
        
        Args:
            platform: 指定平台，None 表示清除所有
        """
        # Redis 缓存已禁用
        logger.debug(f"缓存清除请求已忽略（Redis 已禁用）: {platform or 'all'}")
    
    def get_supported_platforms(self) -> List[str]:
        """获取支持的平台列表"""
        return self.SUPPORTED_PLATFORMS.copy()


# 全局服务实例
_trending_service: Optional[TrendingService] = None


def get_trending_service() -> TrendingService:
    """获取热门话题服务实例"""
    global _trending_service
    if _trending_service is None:
        _trending_service = TrendingService()
    return _trending_service


def init_trending_service(
    rsshub_adapter=None, 
    repository: "TrendingRepository" = None,
    cache_ttl: int = 300
) -> TrendingService:
    """
    初始化热门话题服务
    
    Args:
        rsshub_adapter: RSSHub 适配器
        repository: TrendingRepository 数据库仓库
        cache_ttl: 缓存 TTL
        
    Returns:
        服务实例
    """
    global _trending_service
    _trending_service = TrendingService(rsshub_adapter, repository, cache_ttl)
    return _trending_service
