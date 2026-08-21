"""
频率限制器
控制爬虫请求频率，避免对目标网站造成压力并规避反爬虫
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List
from collections import deque

logger = logging.getLogger(__name__)


class RateLimiter:
    """频率限制器"""
    
    def __init__(self, max_requests_per_minute: int):
        """
        初始化频率限制器
        
        Args:
            max_requests_per_minute: 每分钟最大请求数
        """
        self.max_requests = max_requests_per_minute
        self.requests: deque = deque()  # 使用deque提高性能
        self.lock = asyncio.Lock()
        self._total_delays = 0
        self._delay_count = 0
        
        logger.info(f"频率限制器初始化: 每分钟最多 {max_requests_per_minute} 个请求")
    
    async def acquire(self):
        """
        获取请求许可（如果超过限制则等待）
        
        这个方法会阻塞直到获得请求许可
        """
        async with self.lock:
            now = datetime.now()
            
            # 清理1分钟前的请求记录
            cutoff_time = now - timedelta(minutes=1)
            while self.requests and self.requests[0] < cutoff_time:
                self.requests.popleft()
            
            # 检查是否超过限制
            if len(self.requests) >= self.max_requests:
                # 计算需要等待的时间
                oldest = self.requests[0]
                wait_time = 60 - (now - oldest).total_seconds()
                
                if wait_time > 0:
                    logger.info(
                        f"达到频率限制 ({len(self.requests)}/{self.max_requests})，"
                        f"等待 {wait_time:.2f} 秒"
                    )
                    self._total_delays += wait_time
                    self._delay_count += 1
                    await asyncio.sleep(wait_time)
                    
                    # 重新清理过期记录
                    now = datetime.now()
                    cutoff_time = now - timedelta(minutes=1)
                    while self.requests and self.requests[0] < cutoff_time:
                        self.requests.popleft()
            
            # 记录本次请求时间
            self.requests.append(now)
    
    async def try_acquire(self, timeout: float = 0) -> bool:
        """
        尝试获取请求许可（非阻塞或带超时）
        
        Args:
            timeout: 超时时间（秒），0表示立即返回
            
        Returns:
            是否成功获取许可
        """
        try:
            if timeout > 0:
                await asyncio.wait_for(self.acquire(), timeout=timeout)
            else:
                # 非阻塞检查
                async with self.lock:
                    now = datetime.now()
                    cutoff_time = now - timedelta(minutes=1)
                    
                    # 清理过期记录
                    while self.requests and self.requests[0] < cutoff_time:
                        self.requests.popleft()
                    
                    # 检查是否可以立即获取
                    if len(self.requests) < self.max_requests:
                        self.requests.append(now)
                        return True
                    else:
                        return False
            
            return True
            
        except asyncio.TimeoutError:
            logger.warning(f"获取请求许可超时 ({timeout}秒)")
            return False
    
    def get_current_rate(self) -> int:
        """
        获取当前1分钟内的请求数
        
        Returns:
            当前请求数
        """
        now = datetime.now()
        cutoff_time = now - timedelta(minutes=1)
        
        # 清理过期记录
        while self.requests and self.requests[0] < cutoff_time:
            self.requests.popleft()
        
        return len(self.requests)
    
    def get_remaining_quota(self) -> int:
        """
        获取剩余配额
        
        Returns:
            剩余可用请求数
        """
        current = self.get_current_rate()
        return max(0, self.max_requests - current)
    
    def get_statistics(self) -> dict:
        """
        获取统计信息
        
        Returns:
            统计数据
        """
        avg_delay = 0.0
        if self._delay_count > 0:
            avg_delay = self._total_delays / self._delay_count
        
        return {
            'max_requests_per_minute': self.max_requests,
            'current_requests': self.get_current_rate(),
            'remaining_quota': self.get_remaining_quota(),
            'total_delays': round(self._total_delays, 2),
            'delay_count': self._delay_count,
            'average_delay': round(avg_delay, 2),
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self._total_delays = 0
        self._delay_count = 0
    
    async def wait_for_quota(self, required: int = 1) -> bool:
        """
        等待直到有足够的配额
        
        Args:
            required: 需要的配额数量
            
        Returns:
            是否成功获取配额
        """
        if required > self.max_requests:
            logger.error(
                f"请求配额 ({required}) 超过最大限制 ({self.max_requests})"
            )
            return False
        
        # 等待直到有足够配额
        while self.get_remaining_quota() < required:
            await asyncio.sleep(1)
        
        return True
    
    def update_limit(self, new_limit: int):
        """
        更新频率限制
        
        Args:
            new_limit: 新的每分钟最大请求数
        """
        if new_limit <= 0:
            raise ValueError("频率限制必须大于0")
        
        old_limit = self.max_requests
        self.max_requests = new_limit
        logger.info(f"频率限制已更新: {old_limit} -> {new_limit} 请求/分钟")
