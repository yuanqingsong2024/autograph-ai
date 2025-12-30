# 爬虫开发指南

## 概述

Autograph.ai 的数据采集系统支持多平台热点内容采集，采用适配器模式实现可扩展的爬虫架构。

## 架构设计

```
collector_manager.py          # 采集管理器（统一入口）
    ↓
┌─────────────────────────────────────────────┐
│           数据源选择策略                      │
│  auto → api → crawler → rsshub (降级链)     │
└─────────────────────────────────────────────┘
    ↓
┌─────────────┬─────────────┬─────────────┐
│  API 适配器  │  爬虫适配器  │  RSSHub     │
│  (付费)     │  (免费)     │  (备用)     │
├─────────────┼─────────────┼─────────────┤
│ juhe_adapter│weibo_adapter│ rsshub      │
│ jina_adapter│zhihu_adapter│             │
│ dify_adapter│douyin_adapter│            │
└─────────────┴─────────────┴─────────────┘
```

## 爬虫适配器基类

所有爬虫都继承自 `BaseCrawlerAdapter`：

```python
# backend/services/crawlers/base_crawler_adapter.py

class BaseCrawlerAdapter:
    """爬虫适配器基类"""
    
    def __init__(self):
        self.rate_limiter = RateLimiter()
        self.cache_manager = CacheManager()
        self.logger = CrawlerLogger()
    
    async def fetch_trending(self, limit: int = 50) -> List[dict]:
        """获取热榜数据（子类必须实现）"""
        raise NotImplementedError
    
    async def search_by_keyword(self, keyword: str, limit: int = 20) -> List[dict]:
        """关键词搜索（可选实现）"""
        raise NotImplementedError
    
    def transform_data(self, raw_data: dict) -> dict:
        """数据转换为统一格式"""
        return {
            "title": raw_data.get("title", ""),
            "content": raw_data.get("content", ""),
            "url": raw_data.get("url", ""),
            "hot_value": raw_data.get("hot", 0),
            "platform": self.platform_name,
            "collected_at": datetime.now().isoformat()
        }
```

## 添加新平台爬虫

### 步骤 1：创建适配器文件

```python
# backend/services/crawlers/xiaohongshu_adapter.py

from .base_crawler_adapter import BaseCrawlerAdapter
from .models import CrawlerResult

class XiaohongshuAdapter(BaseCrawlerAdapter):
    """小红书爬虫适配器"""
    
    platform_name = "xiaohongshu"
    base_url = "https://www.xiaohongshu.com"
    
    async def fetch_trending(self, limit: int = 50) -> List[CrawlerResult]:
        """获取小红书热门内容"""
        # 1. 检查缓存
        cached = await self.cache_manager.get(f"{self.platform_name}_trending")
        if cached:
            return cached
        
        # 2. 速率限制
        await self.rate_limiter.acquire(self.platform_name)
        
        # 3. 发起请求
        try:
            async with aiohttp.ClientSession() as session:
                headers = self._get_headers()
                async with session.get(self.trending_url, headers=headers) as resp:
                    data = await resp.json()
            
            # 4. 数据转换
            results = [self.transform_data(item) for item in data[:limit]]
            
            # 5. 缓存结果
            await self.cache_manager.set(
                f"{self.platform_name}_trending", 
                results, 
                ttl=300  # 5分钟缓存
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"小红书采集失败: {e}")
            raise
    
    def _get_headers(self) -> dict:
        """获取请求头"""
        return {
            "User-Agent": self.rate_limiter.get_random_ua(),
            "Referer": self.base_url
        }
```

### 步骤 2：注册到采集管理器

```python
# backend/services/collector_manager.py

from .crawlers.xiaohongshu_adapter import XiaohongshuAdapter

class CollectorManager:
    def __init__(self):
        self.adapters = {
            "weibo": WeiboAdapter(),
            "zhihu": ZhihuAdapter(),
            "douyin": DouyinAdapter(),
            "xiaohongshu": XiaohongshuAdapter(),  # 新增
        }
```

### 步骤 3：添加环境变量配置

```env
# .env
XIAOHONGSHU_CRAWLER_ENABLED=true
XIAOHONGSHU_CRAWLER_RATE_LIMIT=10
XIAOHONGSHU_CRAWLER_TIMEOUT=30
XIAOHONGSHU_CRAWLER_CACHE_TTL=300
```

## 降级策略

系统支持三级降级：

```python
# 数据源选择策略
DATA_SOURCE_STRATEGY = os.getenv("DATA_SOURCE_STRATEGY", "auto")

# auto 模式降级链：
# 1. 优先使用 API（如聚合数据）
# 2. API 失败或未配置 → 使用爬虫
# 3. 爬虫失败 → 使用 RSSHub
# 4. 全部失败 → 返回错误
```

**降级实现：**

```python
async def collect_with_fallback(self, platform: str, params: dict):
    """带降级的数据采集"""
    
    # 尝试 API
    if self.api_enabled(platform):
        try:
            return await self.api_adapters[platform].collect(params)
        except Exception as e:
            self.logger.warning(f"API 采集失败，降级到爬虫: {e}")
    
    # 尝试爬虫
    if self.crawler_enabled(platform):
        try:
            return await self.crawler_adapters[platform].fetch_trending()
        except Exception as e:
            self.logger.warning(f"爬虫采集失败，降级到 RSSHub: {e}")
    
    # 尝试 RSSHub
    if self.rsshub_enabled():
        try:
            return await self.rsshub_adapter.fetch(platform)
        except Exception as e:
            self.logger.error(f"RSSHub 采集失败: {e}")
    
    raise CollectionError(f"所有数据源均不可用: {platform}")
```

## 速率限制

```python
# backend/services/crawlers/rate_limiter.py

class RateLimiter:
    """速率限制器"""
    
    def __init__(self):
        self.limits = {
            "weibo": 10,      # 每分钟 10 次
            "zhihu": 10,
            "douyin": 10,
        }
        self.requests = defaultdict(list)
    
    async def acquire(self, platform: str):
        """获取请求许可"""
        limit = self.limits.get(platform, 10)
        now = time.time()
        
        # 清理过期记录
        self.requests[platform] = [
            t for t in self.requests[platform] 
            if now - t < 60
        ]
        
        # 检查是否超限
        if len(self.requests[platform]) >= limit:
            wait_time = 60 - (now - self.requests[platform][0])
            await asyncio.sleep(wait_time)
        
        self.requests[platform].append(now)
```

## 缓存策略

```python
# backend/services/crawlers/cache_manager.py

class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        self.redis = redis.Redis(...) if REDIS_ENABLED else None
        self.local_cache = {}
    
    async def get(self, key: str):
        """获取缓存"""
        if self.redis:
            data = await self.redis.get(key)
            return json.loads(data) if data else None
        return self.local_cache.get(key)
    
    async def set(self, key: str, value: any, ttl: int = 300):
        """设置缓存"""
        if self.redis:
            await self.redis.setex(key, ttl, json.dumps(value))
        else:
            self.local_cache[key] = {
                "value": value,
                "expires": time.time() + ttl
            }
```

## 关键词搜索 vs 热榜采集

| 功能 | 热榜采集 | 关键词搜索 |
|------|---------|-----------|
| 方法 | `fetch_trending()` | `search_by_keyword()` |
| 数据源 | 平台热榜页面 | 平台搜索接口 |
| 缓存 | 5分钟 | 不缓存 |
| 速率限制 | 宽松 | 严格 |

```python
# 关键词搜索示例
async def search_by_keyword(self, keyword: str, limit: int = 20):
    """关键词搜索（微博示例）"""
    
    # 关键词搜索不使用缓存
    await self.rate_limiter.acquire(f"{self.platform_name}_search")
    
    search_url = f"{self.base_url}/search?q={quote(keyword)}"
    # ... 搜索逻辑
```

## 合规性注意事项

### 必须遵守

1. **robots.txt** - 检查并遵守目标网站的 robots.txt
2. **速率限制** - 控制请求频率，避免对目标服务器造成压力
3. **User-Agent** - 使用真实的浏览器 User-Agent
4. **数据使用** - 仅用于个人学习和研究

### 推荐做法

```python
# 检查 robots.txt
async def check_robots_txt(self, url: str) -> bool:
    """检查是否允许爬取"""
    from urllib.robotparser import RobotFileParser
    
    rp = RobotFileParser()
    rp.set_url(f"{self.base_url}/robots.txt")
    rp.read()
    
    return rp.can_fetch("*", url)
```

### 环境变量控制

```env
# 爬虫全局开关
CRAWLER_ENABLED=true

# 单个平台开关
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=true
DOUYIN_CRAWLER_ENABLED=false  # 禁用抖音爬虫
```

## 测试爬虫

```bash
# 运行爬虫测试
python scripts/test_crawler.py

# 测试特定平台
python scripts/test_weibo_search.py

# 测试关键词搜索降级
python scripts/test_keyword_search_fallback.py
```

## 常见问题

### 请求被拦截

```python
# 解决方案：轮换 User-Agent
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...",
]

def get_random_ua(self):
    return random.choice(USER_AGENTS)
```

### 数据格式变化

```python
# 解决方案：使用 try-except 和默认值
def transform_data(self, raw_data: dict) -> dict:
    try:
        return {
            "title": raw_data.get("title", raw_data.get("name", "")),
            "content": raw_data.get("content", raw_data.get("desc", "")),
            # ...
        }
    except Exception as e:
        self.logger.warning(f"数据转换失败: {e}")
        return {"title": "解析失败", "content": str(raw_data)}
```

## 相关文件

- `backend/services/crawlers/` - 爬虫适配器目录
- `backend/services/collector_manager.py` - 采集管理器
- `docs/guides/crawler-developer-guide.md` - 详细开发文档
- `docs/guides/crawler-compliance-guide.md` - 合规指南
