"""
爬虫模块
提供免费的多平台热搜数据采集能力
"""
from .base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
    CrawlerError,
    RateLimitError,
    ParseError,
    AntiCrawlerError,
    NetworkError,
)
from .rate_limiter import RateLimiter
from .cache_manager import CacheManager, CacheKey
from .models import (
    CrawlerStatus,
    CollectedItem,
    CrawlerMetrics,
    PlatformConfig,
    SourceType,  # 从 collector_types 统一导入
    CrawlerHealthStatus,
)
from .image_extractor import (
    ImageExtractor,
    ImageInfo,
    extract_images_from_html,
    extract_image_urls,
)
# CollectionResult 统一到 collector_types
from backend.services.collector_types import CollectionResult

__all__ = [
    # Base classes
    'BaseCrawlerAdapter',
    'CrawlerConfig',

    # Errors
    'CrawlerError',
    'RateLimitError',
    'ParseError',
    'AntiCrawlerError',
    'NetworkError',

    # Utilities
    'RateLimiter',
    'CacheManager',
    'CacheKey',

    # Image extraction
    'ImageExtractor',
    'ImageInfo',
    'extract_images_from_html',
    'extract_image_urls',

    # Models
    'CrawlerStatus',
    'CollectedItem',
    'CrawlerMetrics',
    'PlatformConfig',
    'CollectionResult',  # 统一来源
    'SourceType',  # 统一来源
    'CrawlerHealthStatus',
]
