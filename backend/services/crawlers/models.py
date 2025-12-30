"""
爬虫数据模型
定义爬虫配置、状态和采集数据的数据结构
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class SourceType(str, Enum):
    """数据源类型"""
    API = "api"
    CRAWLER = "crawler"
    MIXED = "mixed"


class CrawlerHealthStatus(str, Enum):
    """爬虫健康状态"""
    HEALTHY = "healthy"  # 健康
    DEGRADED = "degraded"  # 降级
    UNHEALTHY = "unhealthy"  # 不健康
    UNKNOWN = "unknown"  # 未知


@dataclass
class CrawlerStatus:
    """爬虫状态"""
    platform: str
    enabled: bool
    last_success_time: Optional[datetime] = None
    last_failure_time: Optional[datetime] = None
    total_requests: int = 0
    success_count: int = 0
    failure_count: int = 0
    average_response_time: float = 0.0
    health_status: CrawlerHealthStatus = CrawlerHealthStatus.UNKNOWN
    error_message: Optional[str] = None
    
    @property
    def success_rate(self) -> float:
        """
        成功率
        
        Returns:
            成功率百分比
        """
        if self.total_requests == 0:
            return 0.0
        return (self.success_count / self.total_requests) * 100
    
    @property
    def failure_rate(self) -> float:
        """
        失败率
        
        Returns:
            失败率百分比
        """
        if self.total_requests == 0:
            return 0.0
        return (self.failure_count / self.total_requests) * 100
    
    def update_health_status(self):
        """根据成功率更新健康状态"""
        if self.total_requests == 0:
            self.health_status = CrawlerHealthStatus.UNKNOWN
        elif self.success_rate >= 90:
            self.health_status = CrawlerHealthStatus.HEALTHY
        elif self.success_rate >= 50:
            self.health_status = CrawlerHealthStatus.DEGRADED
        else:
            self.health_status = CrawlerHealthStatus.UNHEALTHY
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'platform': self.platform,
            'enabled': self.enabled,
            'last_success_time': self.last_success_time.isoformat() if self.last_success_time else None,
            'last_failure_time': self.last_failure_time.isoformat() if self.last_failure_time else None,
            'total_requests': self.total_requests,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'success_rate': round(self.success_rate, 2),
            'failure_rate': round(self.failure_rate, 2),
            'average_response_time': round(self.average_response_time, 2),
            'health_status': self.health_status.value,
            'error_message': self.error_message,
        }


@dataclass
class CollectedItem:
    """采集的数据项（扩展支持爬虫数据）"""
    id: int
    title: str
    content: str
    source: str  # 平台名称: weibo, zhihu, douyin等
    source_type: str  # 数据源类型: api, crawler
    source_url: str
    rank: Optional[int] = None
    hot_value: Optional[int] = None
    author: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    created_at: Optional[str] = None
    collected_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化默认值"""
        if self.collected_at is None:
            self.collected_at = datetime.now().isoformat()
        
        # 确保列表和字典不为None
        if self.keywords is None:
            self.keywords = []
        if self.images is None:
            self.images = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'source': self.source,
            'source_type': self.source_type,
            'source_url': self.source_url,
            'rank': self.rank,
            'hot_value': self.hot_value,
            'author': self.author,
            'keywords': self.keywords,
            'images': self.images,
            'created_at': self.created_at,
            'collected_at': self.collected_at,
            'metadata': self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CollectedItem':
        """从字典创建实例"""
        return cls(
            id=data.get('id', 0),
            title=data.get('title', ''),
            content=data.get('content', ''),
            source=data.get('source', ''),
            source_type=data.get('source_type', 'crawler'),
            source_url=data.get('source_url', ''),
            rank=data.get('rank'),
            hot_value=data.get('hot_value'),
            author=data.get('author'),
            keywords=data.get('keywords', []),
            images=data.get('images', []),
            created_at=data.get('created_at'),
            collected_at=data.get('collected_at'),
            metadata=data.get('metadata', {}),
        )


@dataclass
class CrawlerMetrics:
    """爬虫指标"""
    platform: str
    timestamp: datetime
    response_time: float
    success: bool
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    items_collected: int = 0
    cache_hit: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'platform': self.platform,
            'timestamp': self.timestamp.isoformat(),
            'response_time': round(self.response_time, 3),
            'success': self.success,
            'error_type': self.error_type,
            'error_message': self.error_message,
            'items_collected': self.items_collected,
            'cache_hit': self.cache_hit,
        }


@dataclass
class PlatformConfig:
    """平台配置"""
    platform: str
    enabled: bool = True
    rate_limit: int = 10  # 每分钟请求数
    cache_ttl: int = 300  # 缓存时间（秒）
    timeout: int = 30  # 超时时间（秒）
    retry_times: int = 3  # 重试次数
    priority: int = 0  # 优先级（数字越大优先级越高）
    custom_headers: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'platform': self.platform,
            'enabled': self.enabled,
            'rate_limit': self.rate_limit,
            'cache_ttl': self.cache_ttl,
            'timeout': self.timeout,
            'retry_times': self.retry_times,
            'priority': self.priority,
            'custom_headers': self.custom_headers,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PlatformConfig':
        """从字典创建实例"""
        return cls(
            platform=data.get('platform', ''),
            enabled=data.get('enabled', True),
            rate_limit=data.get('rate_limit', 10),
            cache_ttl=data.get('cache_ttl', 300),
            timeout=data.get('timeout', 30),
            retry_times=data.get('retry_times', 3),
            priority=data.get('priority', 0),
            custom_headers=data.get('custom_headers', {}),
        )


@dataclass
class CollectionResult:
    """采集结果"""
    platform: str
    source_type: SourceType
    success: bool
    items: List[CollectedItem] = field(default_factory=list)
    error_message: Optional[str] = None
    response_time: float = 0.0
    cached: bool = False
    timestamp: datetime = field(default_factory=datetime.now)
    # 搜索相关字段 - Requirements: 4.1
    search_keywords: Optional[List[str]] = None  # 搜索使用的关键词
    is_keyword_search: bool = False  # 是否为关键词搜索
    
    @property
    def item_count(self) -> int:
        """获取采集的数据数量"""
        return len(self.items)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'platform': self.platform,
            'source_type': self.source_type.value,
            'success': self.success,
            'items': [item.to_dict() for item in self.items],
            'item_count': self.item_count,
            'error_message': self.error_message,
            'response_time': round(self.response_time, 3),
            'cached': self.cached,
            'timestamp': self.timestamp.isoformat(),
            'search_keywords': self.search_keywords,
            'is_keyword_search': self.is_keyword_search,
        }
