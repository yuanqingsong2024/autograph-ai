"""
爬虫适配器基类
定义统一的爬虫接口，实现异步上下文管理和基础错误处理
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import aiohttp
import asyncio
import logging
import random
from datetime import datetime
import time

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
    """爬虫适配器基类"""
    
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
        if self.session:
            await self.session.close()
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
                    
                    content = await response.text()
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
