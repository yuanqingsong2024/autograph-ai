# 爬虫开发者指南

## 概述

本文档面向开发者，介绍 Autograph.ai 爬虫系统的架构设计、扩展方法和 API 接口。如果您想要添加新的平台爬虫或深入了解系统实现，请阅读本文档。

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (Vue.js)                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          APIConfig.vue (配置界面)                     │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  Backend API (FastAPI)                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         data_collection.py (路由层)                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                            │                                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │      CollectorManager (采集管理器)                    │  │
│  └──────────────────────────────────────────────────────┘  │
│                            │                                 │
│         ┌──────────────────┴──────────────────┐            │
│         ▼                                      ▼            │
│  ┌─────────────┐                      ┌─────────────┐     │
│  │ API Adapters│                      │   Crawlers  │     │
│  │ - JuheAdapter                      │ - WeiboAdapter    │
│  │ - JinaAdapter                      │ - ZhihuAdapter    │
│  │ - DifyAdapter                      │ - DouyinAdapter   │
│  └─────────────┘                      └─────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

### 核心组件

#### 1. BaseCrawlerAdapter (基础适配器)

所有爬虫适配器的基类，定义了统一的接口和通用功能。

**位置**: `backend/services/crawlers/base_crawler_adapter.py`

**核心方法**:
- `fetch_trending()`: 获取热搜数据（抽象方法）
- `get_platform_name()`: 获取平台名称（抽象方法）
- `test_connection()`: 测试连接
- `_get_random_user_agent()`: 获取随机 User-Agent
- `_handle_error()`: 统一错误处理

#### 2. RateLimiter (频率限制器)

控制请求频率，避免对目标网站造成压力。

**位置**: `backend/services/crawlers/rate_limiter.py`

**功能**:
- 滑动窗口算法
- 异步等待机制
- 可配置的限流参数

#### 3. CacheManager (缓存管理器)

管理爬虫数据缓存，减少重复请求。

**位置**: `backend/services/crawlers/cache_manager.py`

**功能**:
- 基于时间的缓存过期
- 内存缓存实现
- 缓存统计功能

#### 4. CollectorManager (采集管理器)

统一管理 API 和爬虫数据源，实现智能切换。

**位置**: `backend/services/collector_manager.py`

**功能**:
- 数据源注册和管理
- 自动切换逻辑
- 数据标准化

## 添加新平台爬虫

### 步骤 1: 创建适配器类

在 `backend/services/crawlers/` 目录下创建新文件，例如 `baidu_adapter.py`:

```python
from typing import List, Dict, Any
from .base_crawler_adapter import BaseCrawlerAdapter, CrawlerConfig
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class BaiduCrawlerAdapter(BaseCrawlerAdapter):
    """百度热搜爬虫适配器"""
    
    def __init__(self, config: CrawlerConfig):
        super().__init__(config)
        self.base_url = "https://top.baidu.com/board?tab=realtime"
    
    def get_platform_name(self) -> str:
        """返回平台名称"""
        return "baidu"
    
    async def fetch_trending(self, count: int = 20) -> List[Dict[str, Any]]:
        """获取百度热搜数据"""
        # 1. 检查缓存
        cache_key = f"baidu_trending_{count}"
        cached = self._cache.get(cache_key)
        if cached:
            logger.info(f"从缓存返回百度热搜数据")
            return cached
        
        # 2. 频率限制
        await self._rate_limiter.acquire()
        
        # 3. 发起请求
        headers = {
            "User-Agent": self._get_random_user_agent(),
            "Referer": "https://www.baidu.com"
        }
        
        try:
            async with self.session.get(
                self.base_url,
                headers=headers
            ) as response:
                response.raise_for_status()
                html = await response.text()
                
                # 4. 解析数据
                data = self._parse_html(html, count)
                
                # 5. 缓存结果
                self._cache.set(cache_key, data)
                
                logger.info(f"成功获取 {len(data)} 条百度热搜")
                return data
                
        except Exception as e:
            logger.error(f"获取百度热搜失败: {e}")
            raise
    
    def _parse_html(self, html: str, count: int) -> List[Dict[str, Any]]:
        """解析 HTML 提取热搜数据"""
        soup = BeautifulSoup(html, 'html.parser')
        items = []
        
        # 根据百度热搜页面结构解析
        # 这里需要根据实际页面结构调整选择器
        for item in soup.select('.category-wrap_iQLoo .c-single-text-ellipsis')[:count]:
            try:
                title = item.text.strip()
                url = item.get('href', '')
                
                items.append({
                    "id": len(items) + 1,
                    "title": title,
                    "url": url if url.startswith('http') else f"https://www.baidu.com{url}",
                    "source": "baidu",
                    "rank": len(items) + 1,
                    "created_at": self._get_current_time()
                })
            except Exception as e:
                logger.warning(f"解析百度热搜项失败: {e}")
                continue
        
        return items
```

### 步骤 2: 注册适配器

在 `backend/services/collector_manager.py` 中注册新适配器:

```python
from .crawlers.baidu_adapter import BaiduCrawlerAdapter

class CollectorManager:
    def __init__(self):
        # ... 现有代码 ...
        
        # 注册百度爬虫
        self.register_crawler(
            "baidu",
            BaiduCrawlerAdapter(CrawlerConfig(
                enabled=True,
                rate_limit=10,
                timeout=30
            ))
        )
```

### 步骤 3: 添加配置

在前端配置文件中添加平台信息:

```javascript
// frontend/src/config/platformConfig.js
export const CRAWLER_PLATFORMS = [
  // ... 现有平台 ...
  {
    id: 'baidu',
    name: '百度热搜',
    icon: 'baidu-icon',
    description: '百度实时热搜榜单',
    enabled: false
  }
]
```

### 步骤 4: 添加测试

创建测试文件 `backend/test_baidu_crawler.py`:

```python
import pytest
import asyncio
from backend.services.crawlers.baidu_adapter import BaiduCrawlerAdapter
from backend.services.crawlers.models import CrawlerConfig

@pytest.mark.asyncio
async def test_baidu_crawler():
    """测试百度爬虫"""
    config = CrawlerConfig(
        enabled=True,
        rate_limit=10,
        timeout=30
    )
    
    async with BaiduCrawlerAdapter(config) as crawler:
        # 测试获取数据
        data = await crawler.fetch_trending(count=10)
        
        assert len(data) > 0
        assert data[0]['source'] == 'baidu'
        assert 'title' in data[0]
        assert 'url' in data[0]

@pytest.mark.asyncio
async def test_baidu_crawler_connection():
    """测试百度爬虫连接"""
    config = CrawlerConfig()
    
    async with BaiduCrawlerAdapter(config) as crawler:
        result = await crawler.test_connection()
        assert result is True
```

## API 接口文档

### 1. 获取热搜数据

**端点**: `POST /api/data-collection/collect`

**请求参数**:
```json
{
  "platform": "weibo",
  "count": 20,
  "source_type": "auto"
}
```

**参数说明**:
- `platform`: 平台名称（weibo, zhihu, douyin, baidu）
- `count`: 返回数据条数（默认 20）
- `source_type`: 数据源类型
  - `auto`: 自动选择（API 优先）
  - `api`: 仅使用 API
  - `crawler`: 仅使用爬虫

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "title": "热搜标题",
      "content": "热搜内容",
      "source": "weibo",
      "source_type": "crawler",
      "source_url": "https://...",
      "rank": 1,
      "hot_value": 1234567,
      "created_at": "2024-01-01T12:00:00",
      "collected_at": "2024-01-01T12:00:00"
    }
  ],
  "total": 20,
  "source_used": "crawler"
}
```

### 2. 测试爬虫连接

**端点**: `POST /api/data-collection/test-crawler`

**请求参数**:
```json
{
  "platform": "weibo"
}
```

**响应示例**:
```json
{
  "success": true,
  "platform": "weibo",
  "connected": true,
  "sample_data": [
    {
      "title": "测试数据",
      "url": "https://..."
    }
  ],
  "response_time": 2.5
}
```

### 3. 获取爬虫状态

**端点**: `GET /api/data-collection/crawler-status`

**响应示例**:
```json
{
  "success": true,
  "crawlers": [
    {
      "platform": "weibo",
      "enabled": true,
      "last_success_time": "2024-01-01T12:00:00",
      "total_requests": 100,
      "success_count": 95,
      "failure_count": 5,
      "success_rate": 95.0,
      "average_response_time": 3.2
    }
  ]
}
```

### 4. 更新爬虫配置

**端点**: `PUT /api/data-collection/crawler-config`

**请求参数**:
```json
{
  "platform": "weibo",
  "enabled": true,
  "rate_limit": 10,
  "timeout": 30,
  "cache_ttl": 300
}
```

**响应示例**:
```json
{
  "success": true,
  "message": "配置更新成功"
}
```

## 数据模型

### CrawlerConfig

爬虫配置模型：

```python
@dataclass
class CrawlerConfig:
    enabled: bool = True              # 是否启用
    rate_limit: int = 10              # 每分钟请求数
    timeout: int = 30                 # 超时时间(秒)
    retry_times: int = 3              # 重试次数
    cache_ttl: int = 300              # 缓存时间(秒)
    user_agents: List[str] = None     # User-Agent列表
```

### CrawlerStatus

爬虫状态模型：

```python
@dataclass
class CrawlerStatus:
    platform: str                           # 平台名称
    enabled: bool                           # 是否启用
    last_success_time: Optional[datetime]   # 最后成功时间
    total_requests: int                     # 总请求数
    success_count: int                      # 成功次数
    failure_count: int                      # 失败次数
    average_response_time: float            # 平均响应时间
    
    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_requests == 0:
            return 0.0
        return self.success_count / self.total_requests * 100
```

### CollectedItem

采集数据模型：

```python
@dataclass
class CollectedItem:
    id: int                           # 数据ID
    title: str                        # 标题
    content: str                      # 内容
    source: str                       # 来源平台
    source_type: str                  # 数据源类型(api/crawler)
    source_url: str                   # 原始链接
    rank: Optional[int] = None        # 排名
    hot_value: Optional[int] = None   # 热度值
    author: Optional[str] = None      # 作者
    keywords: List[str] = None        # 关键词
    images: List[str] = None          # 图片
    created_at: str = None            # 创建时间
    collected_at: str = None          # 采集时间
    metadata: Dict[str, Any] = None   # 元数据
```

## 错误处理

### 错误类型

```python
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
```

### 错误处理策略

```python
async def fetch_with_retry(self, url: str, max_retries: int = 3):
    """带重试的请求"""
    for attempt in range(max_retries):
        try:
            async with self.session.get(url) as response:
                return await response.text()
        except asyncio.TimeoutError:
            if attempt == max_retries - 1:
                raise NetworkError("请求超时")
            await asyncio.sleep(2 ** attempt)  # 指数退避
        except Exception as e:
            logger.error(f"请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt == max_retries - 1:
                raise
```

## 性能优化

### 1. 异步并发

使用 `asyncio` 实现并发采集：

```python
async def collect_multiple_platforms(platforms: List[str]):
    """并发采集多个平台"""
    tasks = [
        collector.collect_data(platform)
        for platform in platforms
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results
```

### 2. 连接池

复用 HTTP 连接：

```python
# 使用 aiohttp.ClientSession 的连接池
connector = aiohttp.TCPConnector(
    limit=100,              # 总连接数限制
    limit_per_host=10,      # 每个主机的连接数限制
    ttl_dns_cache=300       # DNS 缓存时间
)
session = aiohttp.ClientSession(connector=connector)
```

### 3. 智能缓存

实现多级缓存策略：

```python
class SmartCache:
    def __init__(self):
        self.memory_cache = {}      # 内存缓存
        self.disk_cache = {}        # 磁盘缓存（可选）
    
    def get(self, key: str):
        # 先查内存
        if key in self.memory_cache:
            return self.memory_cache[key]
        
        # 再查磁盘
        if key in self.disk_cache:
            data = self.disk_cache[key]
            self.memory_cache[key] = data  # 提升到内存
            return data
        
        return None
```

## 测试指南

### 单元测试

测试单个爬虫适配器：

```python
@pytest.mark.asyncio
async def test_crawler_fetch():
    """测试数据获取"""
    config = CrawlerConfig()
    async with WeiboCrawlerAdapter(config) as crawler:
        data = await crawler.fetch_trending(count=10)
        assert len(data) == 10
        assert all('title' in item for item in data)
```

### 集成测试

测试完整的采集流程：

```python
@pytest.mark.asyncio
async def test_collector_manager():
    """测试采集管理器"""
    manager = CollectorManager()
    
    # 测试自动切换
    data = await manager.collect_data(
        platform="weibo",
        source_type="auto"
    )
    assert len(data) > 0
```

### 性能测试

测试响应时间和并发能力：

```python
@pytest.mark.asyncio
async def test_performance():
    """测试性能"""
    import time
    
    start = time.time()
    data = await crawler.fetch_trending(count=20)
    elapsed = time.time() - start
    
    assert elapsed < 5.0  # 应在5秒内完成
    assert len(data) == 20
```

## 日志和监控

### 日志配置

```python
import logging

# 配置爬虫日志
logger = logging.getLogger('crawler')
logger.setLevel(logging.INFO)

handler = logging.FileHandler('logs/crawler.log')
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)
```

### 监控指标

关键监控指标：

- **成功率**: `success_count / total_requests`
- **平均响应时间**: `sum(response_times) / len(response_times)`
- **缓存命中率**: `cache_hits / total_requests`
- **错误率**: `failure_count / total_requests`

## 最佳实践

### 1. 遵守 robots.txt

```python
from urllib.robotparser import RobotFileParser

def check_robots_txt(url: str) -> bool:
    """检查是否允许爬取"""
    rp = RobotFileParser()
    rp.set_url(f"{url}/robots.txt")
    rp.read()
    return rp.can_fetch("*", url)
```

### 2. 实现降级策略

```python
async def fetch_with_fallback(platform: str):
    """带降级的采集"""
    try:
        # 尝试完整数据
        return await fetch_full_data(platform)
    except Exception:
        # 降级到基础数据
        return await fetch_basic_data(platform)
```

### 3. 数据验证

```python
def validate_item(item: Dict) -> bool:
    """验证数据完整性"""
    required_fields = ['title', 'url', 'source']
    return all(field in item and item[field] for field in required_fields)
```

## 故障排查

### 常见问题

1. **解析失败**: 目标网站更新了页面结构
   - 解决：更新选择器，适配新结构

2. **频繁超时**: 网络不稳定或目标网站响应慢
   - 解决：增加超时时间，添加重试逻辑

3. **反爬虫拦截**: 被识别为爬虫
   - 解决：降低频率，轮换 User-Agent

### 调试技巧

```python
# 启用详细日志
logging.basicConfig(level=logging.DEBUG)

# 保存响应内容用于调试
async def debug_fetch(url: str):
    async with session.get(url) as response:
        html = await response.text()
        with open('debug.html', 'w', encoding='utf-8') as f:
            f.write(html)
        return html
```

## 贡献指南

欢迎贡献新的平台爬虫！请遵循以下步骤：

1. Fork 项目仓库
2. 创建特性分支
3. 实现爬虫适配器
4. 添加测试用例
5. 更新文档
6. 提交 Pull Request

## 参考资源

- [aiohttp 文档](https://docs.aiohttp.org/)
- [BeautifulSoup 文档](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [asyncio 文档](https://docs.python.org/3/library/asyncio.html)
- [FastAPI 文档](https://fastapi.tiangolo.com/)

## 联系方式

- GitHub Issues: [项目地址]
- 技术讨论: [讨论区地址]
- 邮件: [联系邮箱]
