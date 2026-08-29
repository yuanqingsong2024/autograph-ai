"""
RSSHub 数据源适配器
通过 RSSHub 获取各平台热搜数据，作为原生爬虫的降级数据源
"""
import os
import sys
import logging
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

# Python 3.13+ removed the cgi module, but feedparser depends on it
# Provide a shim to make feedparser work
if sys.version_info >= (3, 13):
    import html
    import re
    
    class _CGIShim:
        """Minimal shim for cgi module required by feedparser"""
        @staticmethod
        def escape(s, quote=True):
            return html.escape(s, quote=quote)
        
        @staticmethod
        def parse_header(line):
            """
            Parse a Content-type like header.
            Return the main content-type and a dictionary of options.
            """
            parts = line.split(';')
            key = parts[0].strip()
            pdict = {}
            for p in parts[1:]:
                i = p.find('=')
                if i >= 0:
                    name = p[:i].strip().lower()
                    value = p[i+1:].strip()
                    if len(value) >= 2 and value[0] == value[-1] == '"':
                        value = value[1:-1]
                        value = value.replace('\\\\', '\\').replace('\\"', '"')
                    pdict[name] = value
            return key, pdict
    
    sys.modules['cgi'] = _CGIShim()

import feedparser

from ..crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
    CrawlerError,
    NetworkError,
    ParseError
)

logger = logging.getLogger(__name__)


class RSSHubError(CrawlerError):
    """RSSHub 特定错误"""
    pass


class RSSHubAdapter(BaseCrawlerAdapter):
    """
    RSSHub 数据源适配器
    
    通过 RSSHub 获取各平台的热搜/热榜/文章数据，支持：
    - 微博热搜 (社交媒体)
    - 知乎热榜 (问答社区)
    - 百度热搜 (搜索引擎)
    - 36氪快讯 (科技资讯)
    - 虎嗅文章 (商业科技)
    - 少数派 (数字生活)
    - IT之家热榜 (科技新闻)
    - 华尔街见闻 (财经资讯)
    - 财联社电报 (财经快讯)
    - 澎湃新闻 (综合新闻)
    - 界面新闻 (商业新闻)
    - 掘金 (技术社区)
    - V2EX (技术社区)
    
    作为原生爬虫的降级数据源使用。
    """
    
    # 平台路由映射 - 专注于文章内容相关的平台
    # 注意：路由需要与 RSSHub 最新版本保持同步
    # 参考：https://docs.rsshub.app/
    # 
    # 状态说明（2024-12-30 测试）：
    # ✅ 稳定: weibo, zhihu, 36kr, huxiu, ithome, wallstreetcn, cls, v2ex
    # ⚠️ 慢: sspai (30-40秒)
    # ❌ 不可用: baidu, juejin, thepaper, jiemian
    #
    PLATFORM_ROUTES: Dict[str, str] = {
        # 社交媒体/问答 - 稳定
        "weibo": "/weibo/search/hot",       # 微博热搜
        "zhihu": "/zhihu/hot",              # 知乎热榜
        # 科技资讯 - 稳定
        "36kr": "/36kr/newsflashes",        # 36氪快讯
        "huxiu": "/huxiu/article",          # 虎嗅文章
        "sspai": "/sspai/index",            # 少数派首页（较慢但可用）
        "ithome": "/ithome/ranking/24h",    # IT之家24小时热榜
        "v2ex": "/v2ex/topics/hot",         # V2EX 热门
        # 财经资讯 - 稳定
        "wallstreetcn": "/wallstreetcn/news/global",  # 华尔街见闻全球
        "cls": "/cls/telegraph",            # 财联社电报
        # 以下路由暂时不可用，已注释
        # "baidu": "/baidu/realtime",       # 百度热搜 - NotFoundError
        # "juejin": "/juejin/trending/all/1", # 掘金 - TypeError
        # "thepaper": "/thepaper/channel/25950",  # 澎湃新闻 - cheerio错误
        # "jiemian": "/jiemian/list/4",     # 界面新闻 - NotFoundError
    }
    
    # 平台搜索路由映射（用于关键词搜索）
    PLATFORM_SEARCH_ROUTES: Dict[str, str] = {
        "weibo": "/weibo/search/hot",       # 微博热搜
        "zhihu": "/zhihu/hot",              # 知乎热榜
        "36kr": "/36kr/newsflashes",        # 36氪快讯
        "huxiu": "/huxiu/article",          # 虎嗅文章
        "sspai": "/sspai/index",            # 少数派
        "ithome": "/ithome/ranking/24h",    # IT之家
        "wallstreetcn": "/wallstreetcn/news/global",  # 华尔街见闻
        "cls": "/cls/telegraph",            # 财联社
    }
    
    def __init__(
        self,
        config: Optional[CrawlerConfig] = None,
        base_url: Optional[str] = None
    ):
        """
        初始化 RSSHub 适配器
        
        Args:
            config: 爬虫配置，如果为 None 则使用默认配置
            base_url: RSSHub 服务地址，如果为 None 则从环境变量读取
        """
        if config is None:
            config = CrawlerConfig(
                enabled=True,
                rate_limit=30,  # RSSHub 可以承受更高的请求频率
                timeout=10,
                retry_times=2,
                cache_ttl=300,
            )
        
        super().__init__(config)
        
        # 从环境变量或参数获取 RSSHub 服务地址
        self.base_url = base_url or os.getenv(
            "RSSHUB_BASE_URL",
            "http://localhost:1200"
        )
        
        # 健康状态 - Requirements: 5.1, 5.2, 5.3, 5.4
        self._is_healthy = True
        self._consecutive_failures = 0
        self._max_consecutive_failures = 3  # Requirements: 5.3 - 连续3次失败标记为不可用
        self._last_health_check: Optional[datetime] = None
        self._health_check_interval = 60  # Requirements: 5.1 - 60秒检查间隔
        self._response_time_warning_threshold = 5.0  # Requirements: 5.2 - 5秒响应时间警告阈值
        self._last_response_time: Optional[float] = None
        self._health_check_task: Optional[asyncio.Task] = None
        self._is_running = False
        
        # 状态变化回调（用于日志记录）
        self._previous_health_state: Optional[bool] = None
        
        logger.info(f"RSSHub 适配器初始化完成，服务地址: {self.base_url}")
    
    def get_platform_name(self) -> str:
        """
        获取平台名称
        
        Returns:
            平台名称
        """
        return "rsshub"
    
    def supports_keyword_search(self) -> bool:
        """
        是否支持关键词搜索
        
        RSSHub 本身不直接支持关键词搜索，但可以获取热搜后进行过滤
        
        Returns:
            True - 支持关键词搜索（通过过滤实现）
        """
        return True
    
    def get_supported_platforms(self) -> List[str]:
        """
        获取支持的平台列表
        
        Returns:
            支持的平台名称列表
        """
        return list(self.PLATFORM_ROUTES.keys())
    
    def get_route_for_platform(self, platform: str) -> Optional[str]:
        """
        获取指定平台的 RSSHub 路由
        
        Args:
            platform: 平台名称
            
        Returns:
            RSSHub 路由路径，如果平台不支持则返回 None
        """
        return self.PLATFORM_ROUTES.get(platform.lower())


    async def fetch_feed(self, route: str) -> str:
        """
        获取 RSS feed 原始数据
        
        Args:
            route: RSSHub 路由路径（如 /weibo/search/hot）
            
        Returns:
            RSS feed XML 内容
            
        Raises:
            NetworkError: 网络请求失败
            RSSHubError: RSSHub 服务错误
        """
        if not self.session:
            raise CrawlerError("Session 未初始化，请使用 async with 语句")
        
        url = f"{self.base_url}{route}"
        
        try:
            headers = {
                "User-Agent": self._get_random_user_agent(),
                "Accept": "application/rss+xml, application/xml, text/xml, */*",
            }
            
            platform = next(
                (name for name, platform_route in self.PLATFORM_ROUTES.items() if platform_route == route),
                None,
            )
            total_timeout = 8 if platform == "weibo" else 10
            request_timeout = aiohttp.ClientTimeout(
                total=total_timeout,
                connect=min(5, total_timeout),
                sock_read=total_timeout,
            )
            async with self.session.get(url, headers=headers, timeout=request_timeout) as response:
                if response.status == 404:
                    raise RSSHubError(f"路由不存在: {route}")
                
                if response.status >= 400:
                    raise NetworkError(f"RSSHub 请求失败 (HTTP {response.status}): {url}")
                
                content = await response.text()
                
                # 记录成功
                self._consecutive_failures = 0
                self._is_healthy = True
                
                return content
                
        except aiohttp.ClientError as e:
            self._consecutive_failures += 1
            if self._consecutive_failures >= self._max_consecutive_failures:
                self._is_healthy = False
                logger.warning(f"RSSHub 连续失败 {self._consecutive_failures} 次，标记为不健康")
            
            raise NetworkError(f"RSSHub 网络请求失败: {str(e)}")
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取热搜数据（默认获取微博热搜）
        
        Args:
            count: 获取数量
            
        Returns:
            热搜数据列表
        """
        return await self.fetch_platform_data("weibo", count)
    
    async def fetch_platform_data(
        self,
        platform: str,
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        获取指定平台的热搜/热榜数据
        
        Args:
            platform: 平台名称（weibo, zhihu, douyin, bilibili, baidu）
            count: 获取数量
            
        Returns:
            热搜数据列表
            
        Raises:
            RSSHubError: 平台不支持或获取失败
        """
        route = self.get_route_for_platform(platform)
        
        if not route:
            logger.warning(f"RSSHub 不支持平台: {platform}")
            return []
        
        try:
            # 获取 RSS feed
            feed_content = await self.fetch_feed(route)
            
            # 解析 feed
            items = self._parse_feed(feed_content, platform)
            
            # 转换为标准格式
            results = []
            for idx, item in enumerate(items[:count], 1):
                collected_item = self._convert_to_collected_item(item, platform, idx)
                results.append(collected_item)
            
            logger.info(f"RSSHub 获取 {platform} 数据成功: {len(results)} 条")
            return results
            
        except Exception as e:
            logger.error(f"RSSHub 获取 {platform} 数据失败: {str(e)}")
            raise
    
    async def search_by_keywords(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索内容
        
        RSSHub 不直接支持关键词搜索，通过获取热搜后过滤实现
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        if not keywords:
            return []
        
        # 获取所有支持平台的热搜数据
        all_items = []
        
        for platform in self.PLATFORM_SEARCH_ROUTES.keys():
            try:
                items = await self.fetch_platform_data(platform, count * 2)
                all_items.extend(items)
            except Exception as e:
                logger.warning(f"RSSHub 获取 {platform} 数据失败: {str(e)}")
                continue
        
        # 按关键词过滤
        filtered_items = self._filter_by_keywords(all_items, keywords)
        
        # 添加关键词匹配信息
        for item in filtered_items:
            item['matched_keywords'] = self._get_matched_keywords(
                f"{item.get('title', '')} {item.get('content', '')}",
                keywords
            )
            item['metadata']['search_keywords'] = keywords
            item['metadata']['is_keyword_search'] = True
        
        return filtered_items[:count]


    def _parse_feed(
        self,
        feed_content: str,
        platform: str
    ) -> List[Dict[str, Any]]:
        """
        解析 RSS feed 内容
        
        Args:
            feed_content: RSS feed XML 内容
            platform: 平台名称
            
        Returns:
            解析后的数据项列表
            
        Raises:
            ParseError: 解析失败
        """
        try:
            feed = feedparser.parse(feed_content)
            
            if feed.bozo and feed.bozo_exception:
                logger.warning(f"RSS feed 解析警告: {feed.bozo_exception}")
            
            items = []
            for entry in feed.entries:
                item = {
                    'title': entry.get('title', ''),
                    'link': entry.get('link', ''),
                    'description': entry.get('description', '') or entry.get('summary', ''),
                    'published': entry.get('published', '') or entry.get('updated', ''),
                    'author': entry.get('author', ''),
                }
                items.append(item)
            
            return items
            
        except Exception as e:
            logger.error(f"RSS feed 解析失败: {str(e)}")
            raise ParseError(f"RSS feed 解析失败: {str(e)}")
    
    def _convert_to_collected_item(
        self,
        item: Dict[str, Any],
        platform: str,
        rank: int
    ) -> Dict[str, Any]:
        """
        将 RSS 条目转换为标准的 CollectedItem 格式
        
        Args:
            item: RSS 条目数据
            rank: 排名
            platform: 平台名称
            
        Returns:
            标准格式的数据字典
        """
        title = item.get('title', '')
        description = item.get('description', '')
        link = item.get('link', '')
        published = item.get('published', '')
        author = item.get('author', '')
        
        # 清理 HTML 标签
        content = self._strip_html_tags(description) if description else title
        
        # 解析发布时间
        collected_at = datetime.now().isoformat()
        created_at = self._parse_date(published) if published else collected_at
        
        return {
            'id': rank,
            'title': title,
            'content': content,
            'source': platform,
            'source_type': 'rsshub',
            'source_url': link,
            'rank': rank,
            'hot_value': None,  # RSS 不提供热度值
            'author': author or None,
            'keywords': self._extract_keywords(title),
            'images': [],
            'created_at': created_at,
            'collected_at': collected_at,
            'metadata': {
                'platform': platform,
                'rsshub_route': self.PLATFORM_ROUTES.get(platform, ''),
                'source_type': 'rsshub',
            }
        }
    
    def _strip_html_tags(self, text: str) -> str:
        """
        移除 HTML 标签
        
        Args:
            text: 包含 HTML 标签的文本
            
        Returns:
            纯文本
        """
        import re
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text).strip()
    
    def _parse_date(self, date_str: str) -> str:
        """
        解析日期字符串为 ISO 格式
        
        Args:
            date_str: 日期字符串
            
        Returns:
            ISO 格式的日期字符串
        """
        try:
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(date_str)
            return dt.isoformat()
        except Exception:
            # 如果解析失败，返回当前时间
            return datetime.now().isoformat()
    
    def _extract_keywords(self, text: str) -> List[str]:
        """
        从文本中提取关键词
        
        Args:
            text: 文本内容
            
        Returns:
            关键词列表
        """
        if not text:
            return []
        
        # 简单的关键词提取：提取 # 标签
        import re
        hashtags = re.findall(r'#([^#\s]+)#?', text)
        
        # 如果没有标签，返回空列表
        return hashtags[:5] if hashtags else []
    
    def _filter_by_keywords(
        self,
        items: List[Dict[str, Any]],
        keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """
        按关键词过滤结果
        
        Args:
            items: 数据项列表
            keywords: 关键词列表
            
        Returns:
            过滤后的结果列表
        """
        if not keywords:
            return items
        
        filtered = []
        keywords_lower = [k.lower() for k in keywords]
        
        for item in items:
            title = (item.get('title') or '').lower()
            content = (item.get('content') or '').lower()
            combined_text = f"{title} {content}"
            
            if any(kw in combined_text for kw in keywords_lower):
                filtered.append(item)
        
        return filtered
    
    def _get_matched_keywords(
        self,
        text: str,
        keywords: List[str]
    ) -> List[str]:
        """
        获取文本中匹配的关键词
        
        Args:
            text: 文本内容
            keywords: 关键词列表
            
        Returns:
            匹配的关键词列表
        """
        if not text or not keywords:
            return []
        
        text_lower = text.lower()
        return [kw for kw in keywords if kw.lower() in text_lower]


    async def test_connection(self) -> bool:
        """
        测试 RSSHub 服务连接
        
        包含响应时间监控，超过5秒记录性能警告
        
        Requirements: 5.2
        
        Returns:
            连接是否成功
        """
        start_time = datetime.now()
        
        try:
            # 尝试获取微博热搜的第一条数据
            items = await self.fetch_platform_data("weibo", count=1)
            
            # 计算响应时间 - Requirements: 5.2
            response_time = (datetime.now() - start_time).total_seconds()
            self._last_response_time = response_time
            
            # 检查响应时间是否超过阈值 - Requirements: 5.2
            if response_time > self._response_time_warning_threshold:
                logger.warning(
                    f"RSSHub 响应时间过长: {response_time:.2f}秒 "
                    f"(阈值: {self._response_time_warning_threshold}秒)"
                )
            
            return len(items) > 0
        except Exception as e:
            # 计算响应时间（即使失败也记录）
            response_time = (datetime.now() - start_time).total_seconds()
            self._last_response_time = response_time
            
            logger.error(f"RSSHub 连接测试失败: {str(e)}")
            return False
    
    def is_healthy(self) -> bool:
        """
        检查 RSSHub 服务是否健康
        
        Returns:
            服务是否健康
        """
        return self._is_healthy
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        获取健康状态详情
        
        Returns:
            健康状态信息，包含：
            - is_healthy: 是否健康
            - consecutive_failures: 连续失败次数
            - max_consecutive_failures: 最大允许连续失败次数
            - last_health_check: 上次健康检查时间
            - last_response_time: 上次响应时间（秒）
            - response_time_warning_threshold: 响应时间警告阈值（秒）
            - health_check_interval: 健康检查间隔（秒）
            - is_periodic_check_running: 定期检查是否运行中
            - base_url: RSSHub 服务地址
        """
        return {
            'is_healthy': self._is_healthy,
            'consecutive_failures': self._consecutive_failures,
            'max_consecutive_failures': self._max_consecutive_failures,
            'last_health_check': self._last_health_check.isoformat() if self._last_health_check else None,
            'last_response_time': self._last_response_time,
            'response_time_warning_threshold': self._response_time_warning_threshold,
            'health_check_interval': self._health_check_interval,
            'is_periodic_check_running': self._is_running,
            'base_url': self.base_url,
        }
    
    async def health_check(self) -> bool:
        """
        执行健康检查
        
        包含状态变化检测和日志记录
        
        Requirements: 5.1, 5.3, 5.4
        
        Returns:
            健康检查是否通过
        """
        self._last_health_check = datetime.now()
        previous_state = self._is_healthy
        
        try:
            # 尝试获取一条数据来验证服务可用性
            result = await self.test_connection()
            
            if result:
                # 检查是否从不健康恢复 - Requirements: 5.4
                if not previous_state:
                    self._log_health_state_change(False, True)
                
                self._is_healthy = True
                self._consecutive_failures = 0
                logger.info(
                    f"RSSHub 健康检查通过 "
                    f"(响应时间: {self._last_response_time:.2f}秒)"
                )
            else:
                self._consecutive_failures += 1
                # Requirements: 5.3 - 连续3次失败标记为不可用
                if self._consecutive_failures >= self._max_consecutive_failures:
                    if previous_state:  # 状态变化时记录日志
                        self._log_health_state_change(True, False)
                    self._is_healthy = False
                logger.warning(
                    f"RSSHub 健康检查失败，连续失败次数: {self._consecutive_failures}/"
                    f"{self._max_consecutive_failures}"
                )
            
            return result
            
        except Exception as e:
            self._consecutive_failures += 1
            # Requirements: 5.3 - 连续3次失败标记为不可用
            if self._consecutive_failures >= self._max_consecutive_failures:
                if previous_state:  # 状态变化时记录日志
                    self._log_health_state_change(True, False)
                self._is_healthy = False
            logger.error(
                f"RSSHub 健康检查异常: {str(e)}，"
                f"连续失败次数: {self._consecutive_failures}/{self._max_consecutive_failures}"
            )
            return False
    
    def _log_health_state_change(self, from_healthy: bool, to_healthy: bool):
        """
        记录健康状态变化日志
        
        Requirements: 5.4
        
        Args:
            from_healthy: 之前的健康状态
            to_healthy: 当前的健康状态
        """
        if from_healthy and not to_healthy:
            logger.error(
                f"RSSHub 服务状态变化: 健康 -> 不可用 "
                f"(连续失败 {self._consecutive_failures} 次)"
            )
        elif not from_healthy and to_healthy:
            logger.info(
                f"RSSHub 服务状态变化: 不可用 -> 健康 "
                f"(服务已恢复)"
            )
    
    def reset_health_status(self):
        """
        重置健康状态（服务恢复时调用）
        
        Requirements: 5.4
        """
        previous_state = self._is_healthy
        self._is_healthy = True
        self._consecutive_failures = 0
        
        if not previous_state:
            self._log_health_state_change(False, True)
        
        logger.info("RSSHub 健康状态已重置")
    
    async def start_periodic_health_check(self):
        """
        启动定期健康检查任务
        
        每60秒执行一次健康检查
        
        Requirements: 5.1
        """
        if self._is_running:
            logger.warning("定期健康检查任务已在运行")
            return
        
        self._is_running = True
        logger.info(
            f"启动 RSSHub 定期健康检查，间隔: {self._health_check_interval}秒"
        )
        
        async def _periodic_check():
            while self._is_running:
                try:
                    await asyncio.sleep(self._health_check_interval)
                    if self._is_running:  # 再次检查，避免在停止后执行
                        await self.health_check()
                except asyncio.CancelledError:
                    logger.info("定期健康检查任务已取消")
                    break
                except Exception as e:
                    logger.error(f"定期健康检查异常: {str(e)}")
        
        self._health_check_task = asyncio.create_task(_periodic_check())
    
    async def stop_periodic_health_check(self):
        """
        停止定期健康检查任务
        """
        self._is_running = False
        
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
            self._health_check_task = None
            logger.info("定期健康检查任务已停止")


# 便捷函数
async def create_rsshub_adapter(
    base_url: Optional[str] = None
) -> RSSHubAdapter:
    """
    创建 RSSHub 适配器实例
    
    Args:
        base_url: RSSHub 服务地址（可选）
        
    Returns:
        适配器实例
    """
    adapter = RSSHubAdapter(base_url=base_url)
    await adapter.__aenter__()
    return adapter
