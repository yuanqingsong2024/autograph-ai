"""
爬虫适配器基类
定义统一的爬虫接口，实现异步上下文管理和基础错误处理
支持统一的多级降级策略：搜索 API → 网页搜索
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
import aiohttp
import asyncio
import logging
import random
from datetime import datetime
import time
import re

logger = logging.getLogger(__name__)


# 错误类型定义
class CrawlerError(Exception):
    """爬虫基础错误"""
    pass


class RateLimitError(CrawlerError):
    """频率限制错误"""
    pass


class ParseError(CrawlerError):
    """解析错误"""
    pass


class AntiCrawlerError(CrawlerError):
    """反爬虫检测错误"""
    pass


class NetworkError(CrawlerError):
    """网络错误"""
    pass


@dataclass
class CrawlerConfig:
    """爬虫配置"""
    enabled: bool = True
    rate_limit: int = 10  # 每分钟请求数
    timeout: int = 30  # 超时时间(秒)
    retry_times: int = 3  # 重试次数
    cache_ttl: int = 300  # 缓存时间(秒)
    user_agents: List[str] = field(default_factory=lambda: [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ])
    random_delay_min: float = 1.0  # 最小随机延迟(秒)
    random_delay_max: float = 3.0  # 最大随机延迟(秒)


class BaseCrawlerAdapter(ABC):
    """
    爬虫适配器基类
    
    提供统一的反爬虫能力和多级降级策略：
    1. 搜索 API（带增强请求头）
    2. 网页搜索（带增强请求头）
    """
    
    # 共享的 User-Agent 池（所有平台使用）
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    ]
    
    def __init__(self, config: CrawlerConfig):
        """
        初始化爬虫适配器
        
        Args:
            config: 爬虫配置
        """
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self._rate_limiter = None  # 将在子类中注入
        self._cache = None  # 将在子类中注入
        self._crawler_logger = None  # 将在子类中注入
        self._health_monitor = None  # 将在子类中注入
        self._request_count = 0
        self._success_count = 0
        self._failure_count = 0
        self._total_response_time = 0.0
        self._last_fetch_time: Optional[datetime] = None
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    async def close(self):
        """关闭 session 并释放资源"""
        if self.session:
            try:
                if not self.session.closed:
                    await self.session.close()
            except Exception as e:
                logger.warning(f"关闭 session 时出错: {str(e)}")
            finally:
                self.session = None
    
    @abstractmethod
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """
        获取热搜数据（抽象方法，子类必须实现）
        
        Args:
            count: 获取数量
            
        Returns:
            热搜数据列表
        """
        pass
    
    async def search_by_keywords(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索内容（可选实现）
        
        默认返回空列表，子类可覆盖实现具体的关键词搜索逻辑。
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表，每个结果包含 title, content, source_url 等字段
        """
        return []
    
    def supports_keyword_search(self) -> bool:
        """
        是否支持关键词搜索
        
        默认返回 False，子类如果实现了 search_by_keywords 方法，
        应覆盖此方法返回 True。
        
        Returns:
            是否支持关键词搜索
        """
        return False
    
    async def collect(
        self,
        keywords: Optional[List[str]] = None,
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        统一采集入口方法
        
        根据是否提供关键词决定调用搜索还是热搜：
        - 如果提供了非空关键词且爬虫支持搜索，调用 search_by_keywords
        - 否则调用 fetch_trending 获取热搜数据
        
        Args:
            keywords: 关键词列表（可选）
            count: 最大返回数量
            
        Returns:
            采集结果列表
        """
        # 检查是否有有效的关键词
        has_keywords = keywords and len(keywords) > 0 and any(k.strip() for k in keywords)
        
        if has_keywords and self.supports_keyword_search():
            # 过滤空白关键词
            valid_keywords = [k.strip() for k in keywords if k.strip()]
            logger.info(f"{self.get_platform_name()} 使用关键词搜索: {valid_keywords}")
            return await self.search_by_keywords(valid_keywords, count)
        else:
            # 无关键词或不支持搜索，获取热搜数据
            if has_keywords and not self.supports_keyword_search():
                logger.warning(
                    f"{self.get_platform_name()} 不支持关键词搜索，将获取热搜数据"
                )
            logger.info(f"{self.get_platform_name()} 获取热搜数据")
            return await self.fetch_trending(count)
    
    @abstractmethod
    def get_platform_name(self) -> str:
        """
        获取平台名称（抽象方法，子类必须实现）
        
        Returns:
            平台名称
        """
        pass
    
    async def test_connection(self) -> bool:
        """
        测试连接
        
        Returns:
            连接是否成功
        """
        try:
            data = await self.fetch_trending(count=1)
            return len(data) > 0
        except Exception as e:
            logger.error(f"{self.get_platform_name()} 连接测试失败: {str(e)}")
            return False
    
    def _get_random_user_agent(self) -> str:
        """
        获取随机User-Agent
        
        Returns:
            随机选择的User-Agent
        """
        return random.choice(self.config.user_agents)
    
    async def _random_delay(self):
        """添加随机延迟，模拟人类访问行为"""
        delay = random.uniform(
            self.config.random_delay_min,
            self.config.random_delay_max
        )
        await asyncio.sleep(delay)
    
    # ========================================
    # 统一的反爬虫增强方法
    # ========================================
    
    def _get_enhanced_headers(self, referer: Optional[str] = None) -> Dict[str, str]:
        """
        获取增强的请求头（所有平台通用）- Requirements: 2.1, 2.2
        
        Args:
            referer: 引用页面 URL
            
        Returns:
            完整的请求头字典
        """
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Referer": referer or self._get_platform_referer(),
            "Cache-Control": "max-age=0",
        }
    
    def _get_platform_referer(self) -> str:
        """
        获取平台对应的 Referer（子类可覆盖）
        
        Returns:
            平台首页 URL
        """
        platform_referers = {
            "weibo": "https://weibo.com/",
            "zhihu": "https://www.zhihu.com/",
            "douyin": "https://www.douyin.com/",
        }
        return platform_referers.get(self.get_platform_name(), "https://www.google.com/")
    
    async def _apply_request_delay(self) -> float:
        """
        应用请求延迟（1-3秒随机延迟）
        
        Returns:
            实际延迟时间（秒）
        """
        delay = random.uniform(1.0, 3.0)
        await asyncio.sleep(delay)
        return delay
    
    # ========================================
    # 统一的策略级联逻辑
    # ========================================
    
    async def search_by_keywords_with_fallback(
        self,
        keywords: List[str],
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        根据关键词搜索内容（简化的多级降级策略）
        
        策略顺序:
        1. 搜索 API（带增强请求头）
        2. 网页搜索（带增强请求头）
        3. 返回空列表（所有策略失败）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        results = []
        strategies_tried: List[Tuple[str, str]] = []
        
        # Strategy 1: Search API with enhanced headers
        try:
            await self._apply_request_delay()
            results = await self._search_from_api(keywords, count)
            if results:
                logger.info(
                    f"[{self.get_platform_name()}] Strategy 1 (Search API) succeeded: "
                    f"{len(results)} results"
                )
                return results
            strategies_tried.append(("search_api", "no_results"))
        except Exception as e:
            error_info = self._extract_error_info(e)
            strategies_tried.append(("search_api", error_info))
            logger.warning(f"[{self.get_platform_name()}] Strategy 1 failed: {error_info}")
        
        # Strategy 2: Web search with enhanced headers
        try:
            await self._apply_request_delay()
            results = await self._search_from_web(keywords, count)
            if results:
                logger.info(
                    f"[{self.get_platform_name()}] Strategy 2 (Web Search) succeeded: "
                    f"{len(results)} results"
                )
                return results
            strategies_tried.append(("web_search", "no_results"))
        except Exception as e:
            error_info = self._extract_error_info(e)
            strategies_tried.append(("web_search", error_info))
            logger.warning(f"[{self.get_platform_name()}] Strategy 2 failed: {error_info}")
        
        # All strategies failed
        logger.error(
            f"[{self.get_platform_name()}] All search strategies failed for keywords {keywords}: "
            f"{strategies_tried}"
        )
        return []
    
    def _extract_error_info(self, error: Exception) -> str:
        """
        从异常中提取错误信息
        
        Args:
            error: 异常对象
            
        Returns:
            格式化的错误信息
        """
        http_code = None
        if hasattr(error, 'status_code'):
            http_code = error.status_code
        elif 'HTTP错误' in str(error):
            match = re.search(r'HTTP错误 \((\d+)\)', str(error))
            if match:
                http_code = int(match.group(1))
        
        if http_code:
            return f"HTTP {http_code}: {error}"
        return str(error)
    
    async def _search_from_api(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从搜索 API 获取结果（子类实现）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 默认实现返回空列表，子类应覆盖此方法
        return []
    
    async def _search_from_web(
        self,
        keywords: List[str],
        count: int
    ) -> List[Dict[str, Any]]:
        """
        从网页搜索获取结果（子类实现）
        
        Args:
            keywords: 关键词列表
            count: 最大返回数量
            
        Returns:
            搜索结果列表
        """
        # 默认实现返回空列表，子类应覆盖此方法
        return []
    
    async def _make_request(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        method: str = "GET"
    ) -> str:
        """
        发起HTTP请求（带重试和错误处理）
        
        Args:
            url: 请求URL
            headers: 请求头
            params: 请求参数
            method: 请求方法
            
        Returns:
            响应内容
            
        Raises:
            NetworkError: 网络请求失败
            AntiCrawlerError: 反爬虫检测
        """
        if not self.session:
            raise CrawlerError("Session未初始化，请使用async with语句")
        
        # 添加随机延迟
        await self._random_delay()
        
        # 默认headers
        if headers is None:
            headers = {}
        if 'User-Agent' not in headers:
            headers['User-Agent'] = self._get_random_user_agent()
        
        # 重试逻辑
        last_error = None
        for attempt in range(self.config.retry_times):
            try:
                start_time = datetime.now()
                self._request_count += 1
                
                async with self.session.request(
                    method,
                    url,
                    headers=headers,
                    params=params
                ) as response:
                    # 记录响应时间
                    response_time = (datetime.now() - start_time).total_seconds()
                    self._total_response_time += response_time
                    
                    # 检查反爬虫
                    if response.status == 403:
                        self._failure_count += 1
                        if self._crawler_logger:
                            self._crawler_logger.log_anti_crawler_detected(
                                f"HTTP 403: {url}"
                            )
                        if self._health_monitor:
                            self._health_monitor.record_failure(f"HTTP 403: {url}")
                        raise AntiCrawlerError(f"访问被拒绝 (403): {url}")
                    
                    if response.status == 429:
                        self._failure_count += 1
                        if self._crawler_logger:
                            self._crawler_logger.log_rate_limit(0)
                        if self._health_monitor:
                            self._health_monitor.record_failure(f"HTTP 429: {url}")
                        raise RateLimitError(f"请求过于频繁 (429): {url}")
                    
                    # 微博特有的反爬虫状态码 432
                    if response.status == 432:
                        self._failure_count += 1
                        if self._crawler_logger:
                            self._crawler_logger.log_anti_crawler_detected(
                                f"HTTP 432 (微博反爬虫): {url}"
                            )
                        if self._health_monitor:
                            self._health_monitor.record_failure(f"HTTP 432: {url}")
                        raise AntiCrawlerError(f"微博反爬虫检测 (432): {url}")
                    
                    # 检查其他错误状态码
                    if response.status >= 400:
                        self._failure_count += 1
                        if self._health_monitor:
                            self._health_monitor.record_failure(f"HTTP {response.status}: {url}")
                        raise NetworkError(
                            f"HTTP错误 ({response.status}): {url}"
                        )
                    
                    self._success_count += 1
                    
                    # 记录成功到健康监控
                    if self._health_monitor:
                        self._health_monitor.record_success(response_time)
                    
                    # 读取原始字节数据
                    raw_content = await response.read()
                    
                    # 尝试多种编码解码
                    content = None
                    encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'latin-1']
                    
                    # 首先尝试从响应头获取编码
                    content_type = response.headers.get('Content-Type', '')
                    if 'charset=' in content_type:
                        charset = content_type.split('charset=')[-1].split(';')[0].strip()
                        if charset:
                            encodings_to_try.insert(0, charset.lower())
                    
                    for encoding in encodings_to_try:
                        try:
                            content = raw_content.decode(encoding)
                            break
                        except (UnicodeDecodeError, LookupError):
                            continue
                    
                    # 如果所有编码都失败，使用 errors='replace' 模式
                    if content is None:
                        content = raw_content.decode('utf-8', errors='replace')
                        logger.warning(f"无法确定编码，使用 UTF-8 替换模式解码: {url}")
                    
                    return content
                    
            except aiohttp.ClientError as e:
                last_error = NetworkError(f"网络请求失败: {str(e)}")
                
                # 记录重试
                if self._crawler_logger:
                    self._crawler_logger.log_retry(
                        attempt + 1,
                        self.config.retry_times,
                        str(e)
                    )
                
                logger.warning(
                    f"请求失败 (尝试 {attempt + 1}/{self.config.retry_times}): {str(e)}"
                )
                
                # 指数退避
                if attempt < self.config.retry_times - 1:
                    await asyncio.sleep(2 ** attempt)
            
            except (AntiCrawlerError, RateLimitError) as e:
                # 这些错误不重试
                raise e
        
        # 所有重试都失败
        self._failure_count += 1
        
        # 记录失败到健康监控
        if self._health_monitor:
            error_msg = str(last_error) if last_error else "请求失败"
            self._health_monitor.record_failure(error_msg)
        
        raise last_error or NetworkError("请求失败")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计数据
        """
        success_rate = 0.0
        if self._request_count > 0:
            success_rate = (self._success_count / self._request_count) * 100
        
        avg_response_time = 0.0
        if self._success_count > 0:
            avg_response_time = self._total_response_time / self._success_count
        
        return {
            'platform': self.get_platform_name(),
            'total_requests': self._request_count,
            'success_count': self._success_count,
            'failure_count': self._failure_count,
            'success_rate': round(success_rate, 2),
            'average_response_time': round(avg_response_time, 2),
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self._request_count = 0
        self._success_count = 0
        self._failure_count = 0
        self._total_response_time = 0.0
