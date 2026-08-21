"""
缓存管理器
实现基于时间的缓存过期机制，减少重复请求
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CacheManager:
    """缓存管理器（优化版，支持智能预热和统计）"""
    
    def __init__(self, ttl: int = 300, max_size: int = 1000, enable_prewarming: bool = True):
        """
        初始化缓存管理器
        
        Args:
            ttl: 缓存生存时间（秒），默认5分钟
            max_size: 最大缓存条目数，默认1000
            enable_prewarming: 是否启用智能预热
        """
        self.ttl = ttl
        self.max_size = max_size
        self.enable_prewarming = enable_prewarming
        self.cache: OrderedDict = OrderedDict()  # 使用OrderedDict实现LRU
        self.timestamps: Dict[str, datetime] = {}
        self.access_counts: Dict[str, int] = {}  # 访问计数，用于预热决策
        self.lock = asyncio.Lock()
        
        # 统计信息
        self._hit_count = 0
        self._miss_count = 0
        self._eviction_count = 0
        self._prewarm_count = 0
        
        # 预热任务
        self._prewarm_task = None
        
        logger.info(
            f"缓存管理器初始化: TTL={ttl}秒, 最大容量={max_size}, "
            f"智能预热={'启用' if enable_prewarming else '禁用'}"
        )
    
    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存（优化版，支持访问计数）
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，如果不存在或已过期则返回None
        """
        async with self.lock:
            if key not in self.cache:
                self._miss_count += 1
                return None
            
            # 检查是否过期
            if self._is_expired(key):
                self._remove(key)
                self._miss_count += 1
                return None
            
            # 命中缓存，移到末尾（LRU）
            self.cache.move_to_end(key)
            self._hit_count += 1
            
            # 更新访问计数（用于预热决策）
            self.access_counts[key] = self.access_counts.get(key, 0) + 1
            
            logger.debug(f"缓存命中: {key} (访问次数: {self.access_counts[key]})")
            return self.cache[key]
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """
        设置缓存（优化版，支持自定义TTL）
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 自定义TTL（秒），如果为None则使用默认TTL
        """
        async with self.lock:
            # 如果已存在，先删除旧的
            if key in self.cache:
                self._remove(key)
            
            # 检查容量限制
            if len(self.cache) >= self.max_size:
                # 使用LFU策略：删除访问次数最少的条目
                if self.access_counts:
                    # 找到访问次数最少的键
                    lfu_key = min(self.access_counts, key=self.access_counts.get)
                    self._remove(lfu_key)
                    logger.debug(f"缓存已满，驱逐访问次数最少的条目: {lfu_key}")
                else:
                    # 如果没有访问计数，使用LRU策略
                    oldest_key = next(iter(self.cache))
                    self._remove(oldest_key)
                    logger.debug(f"缓存已满，驱逐最旧条目: {oldest_key}")
                self._eviction_count += 1
            
            # 添加新缓存
            self.cache[key] = value
            self.timestamps[key] = datetime.now()
            
            # 如果指定了自定义TTL，记录它
            if ttl is not None:
                # 存储自定义过期时间
                if not hasattr(self, 'custom_ttls'):
                    self.custom_ttls = {}
                self.custom_ttls[key] = ttl
            
            # 初始化访问计数
            self.access_counts[key] = 0
            
            logger.debug(f"缓存已设置: {key} (TTL: {ttl or self.ttl}秒)")
    
    async def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功删除
        """
        async with self.lock:
            if key in self.cache:
                self._remove(key)
                logger.debug(f"缓存已删除: {key}")
                return True
            return False
    
    async def clear(self):
        """清空所有缓存"""
        async with self.lock:
            count = len(self.cache)
            self.cache.clear()
            self.timestamps.clear()
            logger.info(f"缓存已清空: 删除了 {count} 个条目")
    
    async def cleanup_expired(self) -> int:
        """
        清理过期缓存
        
        Returns:
            清理的条目数
        """
        async with self.lock:
            expired_keys = [
                key for key in self.cache.keys()
                if self._is_expired(key)
            ]
            
            for key in expired_keys:
                self._remove(key)
            
            if expired_keys:
                logger.info(f"清理了 {len(expired_keys)} 个过期缓存")
            
            return len(expired_keys)
    
    def _is_expired(self, key: str) -> bool:
        """
        检查缓存是否过期（支持自定义TTL）
        
        Args:
            key: 缓存键
            
        Returns:
            是否过期
        """
        if key not in self.timestamps:
            return True
        
        age = (datetime.now() - self.timestamps[key]).total_seconds()
        
        # 检查是否有自定义TTL
        if hasattr(self, 'custom_ttls') and key in self.custom_ttls:
            return age > self.custom_ttls[key]
        
        return age > self.ttl
    
    def _remove(self, key: str):
        """
        移除缓存条目（内部方法，不加锁）
        
        Args:
            key: 缓存键
        """
        if key in self.cache:
            del self.cache[key]
        if key in self.timestamps:
            del self.timestamps[key]
        if key in self.access_counts:
            del self.access_counts[key]
        if hasattr(self, 'custom_ttls') and key in self.custom_ttls:
            del self.custom_ttls[key]
    
    async def get_size(self) -> int:
        """
        获取当前缓存大小
        
        Returns:
            缓存条目数
        """
        async with self.lock:
            return len(self.cache)
    
    async def get_statistics(self) -> Dict[str, Any]:
        """
        获取缓存统计信息（增强版）
        
        Returns:
            统计数据
        """
        async with self.lock:
            total_requests = self._hit_count + self._miss_count
            hit_rate = 0.0
            if total_requests > 0:
                hit_rate = (self._hit_count / total_requests) * 100
            
            # 计算平均访问次数
            avg_access_count = 0.0
            if self.access_counts:
                avg_access_count = sum(self.access_counts.values()) / len(self.access_counts)
            
            # 找出最热门的缓存键
            hot_keys = []
            if self.access_counts:
                sorted_keys = sorted(
                    self.access_counts.items(),
                    key=lambda x: x[1],
                    reverse=True
                )
                hot_keys = [
                    {"key": k, "access_count": v}
                    for k, v in sorted_keys[:5]
                ]
            
            return {
                'ttl': self.ttl,
                'max_size': self.max_size,
                'current_size': len(self.cache),
                'hit_count': self._hit_count,
                'miss_count': self._miss_count,
                'total_requests': total_requests,
                'hit_rate': round(hit_rate, 2),
                'eviction_count': self._eviction_count,
                'prewarm_count': self._prewarm_count,
                'avg_access_count': round(avg_access_count, 2),
                'hot_keys': hot_keys,
                'enable_prewarming': self.enable_prewarming,
            }
    
    async def reset_statistics(self):
        """重置统计信息"""
        async with self.lock:
            self._hit_count = 0
            self._miss_count = 0
            self._eviction_count = 0
            self._prewarm_count = 0
    
    async def prewarm(self, keys: List[str], fetch_func):
        """
        智能预热缓存
        
        Args:
            keys: 需要预热的缓存键列表
            fetch_func: 获取数据的异步函数，接收key作为参数
        """
        if not self.enable_prewarming:
            logger.debug("缓存预热已禁用")
            return
        
        logger.info(f"开始预热缓存: {len(keys)} 个键")
        
        for key in keys:
            try:
                # 检查是否已存在且未过期
                cached = await self.get(key)
                if cached is not None:
                    logger.debug(f"缓存已存在，跳过预热: {key}")
                    continue
                
                # 获取数据
                data = await fetch_func(key)
                if data is not None:
                    await self.set(key, data)
                    self._prewarm_count += 1
                    logger.debug(f"预热成功: {key}")
                
            except Exception as e:
                logger.warning(f"预热失败 {key}: {str(e)}")
        
        logger.info(f"缓存预热完成: 成功 {self._prewarm_count} 个")
    
    async def get_hot_keys(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """
        获取最热门的缓存键（访问次数最多）
        
        Args:
            top_n: 返回前N个
            
        Returns:
            热门键列表
        """
        async with self.lock:
            if not self.access_counts:
                return []
            
            sorted_keys = sorted(
                self.access_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            return [
                {
                    "key": k,
                    "access_count": v,
                    "is_cached": k in self.cache,
                    "age": (datetime.now() - self.timestamps.get(k, datetime.now())).total_seconds()
                    if k in self.timestamps else None
                }
                for k, v in sorted_keys[:top_n]
            ]
    
    async def get_keys(self) -> list:
        """
        获取所有缓存键
        
        Returns:
            缓存键列表
        """
        async with self.lock:
            return list(self.cache.keys())
    
    async def has_key(self, key: str) -> bool:
        """
        检查缓存键是否存在且未过期
        
        Args:
            key: 缓存键
            
        Returns:
            是否存在
        """
        async with self.lock:
            if key not in self.cache:
                return False
            return not self._is_expired(key)
    
    def update_ttl(self, new_ttl: int):
        """
        更新TTL配置
        
        Args:
            new_ttl: 新的TTL（秒）
        """
        if new_ttl <= 0:
            raise ValueError("TTL必须大于0")
        
        old_ttl = self.ttl
        self.ttl = new_ttl
        logger.info(f"缓存TTL已更新: {old_ttl}秒 -> {new_ttl}秒")
    
    def update_max_size(self, new_max_size: int):
        """
        更新最大容量
        
        Args:
            new_max_size: 新的最大容量
        """
        if new_max_size <= 0:
            raise ValueError("最大容量必须大于0")
        
        old_max_size = self.max_size
        self.max_size = new_max_size
        logger.info(f"缓存最大容量已更新: {old_max_size} -> {new_max_size}")


class CacheKey:
    """缓存键生成器"""
    
    @staticmethod
    def generate(platform: str, count: int, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            platform: 平台名称
            count: 数据数量
            **kwargs: 其他参数
            
        Returns:
            缓存键
        """
        parts = [platform, str(count)]
        
        # 添加其他参数
        for key, value in sorted(kwargs.items()):
            if value is not None:
                parts.append(f"{key}={value}")
        
        return ":".join(parts)
