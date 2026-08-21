"""
数据采集器和爬虫单元测试

测试数据采集、RSS解析、缓存机制、爬虫基类功能
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, Mock
from datetime import datetime, timedelta
import aiohttp
from collections import OrderedDict

# 导入爬虫基类和错误
from backend.services.crawlers.base_crawler_adapter import (
    BaseCrawlerAdapter,
    CrawlerConfig,
    CrawlerError,
    RateLimitError,
    ParseError,
    AntiCrawlerError,
    NetworkError
)

# 导入缓存管理器
from backend.services.crawlers.cache_manager import CacheManager


# ==================== 爬虫配置测试 ====================

class TestCrawlerConfig:
    """测试爬虫配置"""
    
    def test_default_config(self):
        """测试默认配置"""
        config = CrawlerConfig()
        
        assert config.enabled is True
        assert config.rate_limit == 10
        assert config.timeout == 30
        assert config.retry_times == 3
        assert config.cache_ttl == 300
        assert len(config.user_agents) > 0
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = CrawlerConfig(
            enabled=False,
            rate_limit=20,
            timeout=60,
            retry_times=5,
            cache_ttl=600
        )
        
        assert config.enabled is False
        assert config.rate_limit == 20
        assert config.timeout == 60
        assert config.retry_times == 5
        assert config.cache_ttl == 600


# ==================== 爬虫错误类型测试 ====================

class TestCrawlerErrors:
    """测试爬虫错误类型"""
    
    def test_crawler_error(self):
        """测试基础爬虫错误"""
        error = CrawlerError("基础错误")
        assert str(error) == "基础错误"
        assert isinstance(error, Exception)
    
    def test_rate_limit_error(self):
        """测试频率限制错误"""
        error = RateLimitError("超过频率限制")
        assert str(error) == "超过频率限制"
        assert isinstance(error, CrawlerError)
    
    def test_parse_error(self):
        """测试解析错误"""
        error = ParseError("解析失败")
        assert str(error) == "解析失败"
        assert isinstance(error, CrawlerError)
    
    def test_anti_crawler_error(self):
        """测试反爬虫错误"""
        error = AntiCrawlerError("检测到反爬虫")
        assert str(error) == "检测到反爬虫"
        assert isinstance(error, CrawlerError)
    
    def test_network_error(self):
        """测试网络错误"""
        error = NetworkError("网络连接失败")
        assert str(error) == "网络连接失败"
        assert isinstance(error, CrawlerError)


# ==================== 缓存管理器测试 ====================

class TestCacheManager:
    """测试缓存管理器"""
    
    @pytest.mark.asyncio
    async def test_init(self):
        """测试初始化"""
        cache = CacheManager(ttl=300, max_size=1000)
        
        assert cache.ttl == 300
        assert cache.max_size == 1000
        assert isinstance(cache.cache, OrderedDict)
        assert cache._hit_count == 0
        assert cache._miss_count == 0
    
    @pytest.mark.asyncio
    async def test_set_and_get(self):
        """测试设置和获取缓存"""
        cache = CacheManager(ttl=300)
        
        # 设置缓存
        await cache.set("key1", "value1")
        
        # 获取缓存
        value = await cache.get("key1")
        assert value == "value1"
        assert cache._hit_count == 1
        assert cache._miss_count == 0
    
    @pytest.mark.asyncio
    async def test_get_nonexistent(self):
        """测试获取不存在的缓存"""
        cache = CacheManager(ttl=300)
        
        value = await cache.get("nonexistent")
        assert value is None
        assert cache._miss_count == 1
    
    @pytest.mark.asyncio
    async def test_cache_expiration(self):
        """测试缓存过期"""
        cache = CacheManager(ttl=1)  # 1秒过期
        
        await cache.set("key1", "value1")
        
        # 立即获取应该成功
        value = await cache.get("key1")
        assert value == "value1"
        
        # 等待过期
        import asyncio
        await asyncio.sleep(1.1)
        
        # 再次获取应该失败
        value = await cache.get("key1")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_cache_update(self):
        """测试缓存更新"""
        cache = CacheManager(ttl=300)
        
        await cache.set("key1", "value1")
        assert await cache.get("key1") == "value1"
        
        # 更新缓存
        await cache.set("key1", "value2")
        assert await cache.get("key1") == "value2"
    
    @pytest.mark.asyncio
    async def test_max_size_limit(self):
        """测试最大容量限制"""
        cache = CacheManager(ttl=300, max_size=3)
        
        # 添加3个缓存项
        await cache.set("key1", "value1")
        await cache.set("key2", "value2")
        await cache.set("key3", "value3")
        
        # 再添加一个应该驱逐最少使用的
        await cache.set("key4", "value4")
        
        # 缓存大小不应超过max_size
        assert len(cache.cache) <= 3
    
    @pytest.mark.asyncio
    async def test_clear_cache(self):
        """测试清空缓存"""
        cache = CacheManager(ttl=300)
        
        await cache.set("key1", "value1")
        await cache.set("key2", "value2")
        
        await cache.clear()
        
        assert len(cache.cache) == 0
        assert await cache.get("key1") is None
    
    @pytest.mark.asyncio
    async def test_cache_statistics(self):
        """测试缓存统计"""
        cache = CacheManager(ttl=300)
        
        await cache.set("key1", "value1")
        await cache.get("key1")  # 命中
        await cache.get("key2")  # 未命中
        
        # 验证统计计数
        assert cache._hit_count >= 1
        assert cache._miss_count >= 1
    
    @pytest.mark.asyncio
    async def test_custom_ttl(self):
        """测试自定义TTL"""
        cache = CacheManager(ttl=300)
        
        # 设置短TTL
        await cache.set("key1", "value1", ttl=1)
        
        # 立即获取成功
        assert await cache.get("key1") == "value1"
        
        # 等待过期
        import asyncio
        await asyncio.sleep(1.1)
        
        # 过期后获取失败
        assert await cache.get("key1") is None


# ==================== 爬虫基类测试 ====================

class TestBaseCrawlerAdapter:
    """测试爬虫基类"""
    
    @pytest.fixture
    def crawler_config(self):
        """创建爬虫配置"""
        return CrawlerConfig(
            enabled=True,
            rate_limit=10,
            timeout=30,
            retry_times=3
        )
    
    @pytest.fixture
    def mock_crawler(self, crawler_config):
        """创建模拟爬虫适配器"""
        class MockCrawler(BaseCrawlerAdapter):
            def get_platform_name(self):
                """模拟平台名"""
                return "mock_platform"
            
            async def fetch_trending(self):
                """模拟fetch_trending方法"""
                return [{"title": "Trending item"}]
            
            async def fetch_data(self, keyword: str):
                """模拟fetch方法"""
                return [{"title": f"Result for {keyword}"}]
        
        return MockCrawler(crawler_config)
    
    def test_init(self, mock_crawler, crawler_config):
        """测试初始化"""
        assert mock_crawler.config == crawler_config
        assert mock_crawler._request_count == 0
        assert mock_crawler._success_count == 0
        assert mock_crawler._failure_count == 0
    
    def test_user_agents_available(self, mock_crawler):
        """测试User-Agent池"""
        assert len(BaseCrawlerAdapter.USER_AGENTS) > 0
        assert all(isinstance(ua, str) for ua in BaseCrawlerAdapter.USER_AGENTS)
    
    @pytest.mark.asyncio
    async def test_context_manager(self, mock_crawler):
        """测试异步上下文管理器"""
        async with mock_crawler as crawler:
            assert crawler.session is not None
            assert isinstance(crawler.session, aiohttp.ClientSession)
        
        # 退出后session应该被关闭
        assert crawler.session is None or crawler.session.closed


# ==================== RSS解析测试 ====================

class TestRSSParsing:
    """测试RSS解析功能"""
    
    @pytest.mark.asyncio
    async def test_parse_rss_structure(self):
        """测试RSS数据结构解析"""
        # 模拟已解析的RSS数据结构
        mock_parsed_feed = {
            'entries': [
                {
                    'title': '测试标题1',
                    'link': 'https://example.com/1',
                    'description': '测试描述1'
                },
                {
                    'title': '测试标题2',
                    'link': 'https://example.com/2',
                    'description': '测试描述2'
                }
            ]
        }
        
        # 验证数据结构
        assert 'entries' in mock_parsed_feed
        assert len(mock_parsed_feed['entries']) == 2
        assert mock_parsed_feed['entries'][0]['title'] == '测试标题1'
        assert mock_parsed_feed['entries'][1]['title'] == '测试标题2'


# ==================== 数据转换测试 ====================

class TestDataTransformation:
    """测试数据转换功能"""
    
    def test_normalize_data_structure(self):
        """测试数据结构标准化"""
        # 原始数据
        raw_data = {
            "title": "测试标题",
            "url": "https://example.com",
            "author": "测试作者"
        }
        
        # 标准化后的数据应该包含所有必需字段
        normalized = self._normalize(raw_data)
        
        assert "title" in normalized
        assert "url" in normalized
        assert "author" in normalized
    
    def _normalize(self, data):
        """模拟数据标准化"""
        return {
            "title": data.get("title", ""),
            "url": data.get("url", ""),
            "author": data.get("author", ""),
            "created_at": datetime.now().isoformat()
        }


# ==================== 反爬虫测试 ====================

class TestAntiCrawler:
    """测试反爬虫机制"""
    
    def test_random_user_agent(self):
        """测试随机User-Agent"""
        import random
        
        user_agents = BaseCrawlerAdapter.USER_AGENTS
        selected_ua = random.choice(user_agents)
        
        assert selected_ua in user_agents
        assert len(selected_ua) > 0
    
    def test_request_headers(self):
        """测试请求头构造"""
        import random
        
        headers = {
            "User-Agent": random.choice(BaseCrawlerAdapter.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }
        
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert headers["Accept-Language"].startswith("zh-CN")


# ==================== 边界条件测试 ====================

class TestEdgeCases:
    """测试边界条件"""
    
    @pytest.mark.asyncio
    async def test_empty_cache_key(self):
        """测试空缓存键"""
        cache = CacheManager()
        
        await cache.set("", "value")
        value = await cache.get("")
        
        assert value == "value"
    
    @pytest.mark.asyncio
    async def test_none_cache_value(self):
        """测试None缓存值"""
        cache = CacheManager()
        
        await cache.set("key", None)
        value = await cache.get("key")
        
        assert value is None
    
    @pytest.mark.asyncio
    async def test_large_cache_value(self):
        """测试大数据缓存"""
        cache = CacheManager()
        
        large_value = "x" * 10000  # 10KB数据
        await cache.set("key", large_value)
        value = await cache.get("key")
        
        assert value == large_value
        assert len(value) == 10000
