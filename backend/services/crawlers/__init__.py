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
    CollectionResult,
    SourceType,
    CrawlerHealthStatus,
)
from .image_extractor import (
    ImageExtractor,
    ImageInfo,
    extract_images_from_html,
    extract_image_urls,
)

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
    'CollectionResult',
    'SourceType',
    'CrawlerHealthStatus',
]
