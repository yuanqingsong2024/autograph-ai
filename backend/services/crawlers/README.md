# 爬虫基础组件

本模块提供免费的多平台热搜数据采集能力，作为付费API服务的补充。

## 组件概述

### 1. BaseCrawlerAdapter (基础爬虫适配器)

所有平台爬虫的基类，提供统一的接口和基础功能。

**主要功能：**
- 异步上下文管理器支持
- 统一的错误处理机制
- 请求重试和指数退避
- 随机User-Agent轮换
- 随机延迟模拟人类行为
- 统计信息收集

**使用示例：**

```python
from services.crawlers import BaseCrawlerAdapter, CrawlerConfig

class WeiboCrawlerAdapter(BaseCrawlerAdapter):
    def get_platform_name(self) -> str:
        return "weibo"
    
    async def fetch_trending(self, count: int = 20):
        # 实现具体的爬取逻辑
        pass

# 使用
config = CrawlerConfig(rate_limit=10, timeout=30)
async with WeiboCrawlerAdapter(config) as crawler:
    data = await crawler.fetch_trending(count=20)
```

### 2. RateLimiter (频率限制器)

控制爬虫请求频率，避免对目标网站造成压力。

**主要功能：**
- 每分钟请求数限制
- 自动延迟机制
- 配额查询
- 统计信息

**使用示例：**

```python
from services.crawlers import RateLimiter

# 创建限制器：每分钟最多10个请求
limiter = RateLimiter(max_requests_per_minute=10)

# 获取请求许可（会自动等待）
await limiter.acquire()

# 尝试获取许可（非阻塞）
can_proceed = await limiter.try_acquire(timeout=0)

# 查询剩余配额
remaining = limiter.get_remaining_quota()
```

### 3. CacheManager (缓存管理器)

实现基于时间的缓存过期机制，减少重复请求。

**主要功能：**
- 基于TTL的缓存过期
- LRU淘汰策略
- 容量限制
- 缓存命中率统计

**使用示例：**

```python
from services.crawlers import CacheManager, CacheKey

# 创建缓存管理器：TTL=300秒，最大1000条
cache = CacheManager(ttl=300, max_size=1000)

# 生成缓存键
key = CacheKey.generate("weibo", count=20)

# 检查缓存
cached_data = await cache.get(key)
if cached_data:
    return cached_data

# 设置缓存
await cache.set(key, data)

# 获取统计信息
stats = await cache.get_statistics()
print(f"命中率: {stats['hit_rate']}%")
```

### 4. 数据模型

#### CrawlerConfig
爬虫配置类，定义爬虫行为参数。

```python
config = CrawlerConfig(
    enabled=True,
    rate_limit=10,  # 每分钟请求数
    timeout=30,  # 超时时间（秒）
    retry_times=3,  # 重试次数
    cache_ttl=300,  # 缓存时间（秒）
)
```

#### CrawlerStatus
爬虫状态类，记录运行状态和统计信息。

```python
status = CrawlerStatus(
    platform="weibo",
    enabled=True,
    total_requests=100,
    success_count=95,
    failure_count=5,
)
print(f"成功率: {status.success_rate}%")
```

#### CollectedItem
采集数据项，统一的数据格式。

```python
item = CollectedItem(
    id=1,
    title="热搜标题",
    content="热搜内容",
    source="weibo",
    source_type="crawler",
    source_url="https://weibo.com/...",
    rank=1,
    hot_value=100000,
)
```

## 错误处理

模块定义了以下错误类型：

- `CrawlerError`: 基础错误类
- `NetworkError`: 网络请求错误
- `RateLimitError`: 频率限制错误
- `ParseError`: 数据解析错误
- `AntiCrawlerError`: 反爬虫检测错误

**错误处理示例：**

```python
from services.crawlers import CrawlerError, AntiCrawlerError

try:
    data = await crawler.fetch_trending()
except AntiCrawlerError as e:
    # 降低频率或暂停
    logger.warning(f"检测到反爬虫: {e}")
except CrawlerError as e:
    # 通用错误处理
    logger.error(f"爬虫错误: {e}")
```

## 架构设计

```
BaseCrawlerAdapter (基类)
├── RateLimiter (频率控制)
├── CacheManager (缓存管理)
└── 具体平台适配器
    ├── WeiboCrawlerAdapter
    ├── ZhihuCrawlerAdapter
    └── DouyinCrawlerAdapter
```

## 最佳实践

1. **使用异步上下文管理器**
   ```python
   async with CrawlerAdapter(config) as crawler:
       data = await crawler.fetch_trending()
   ```

2. **配置合理的频率限制**
   - 建议每分钟不超过10个请求
   - 根据目标网站调整

3. **启用缓存**
   - 热搜数据建议缓存5分钟
   - 减少重复请求

4. **监控统计信息**
   ```python
   stats = crawler.get_statistics()
   if stats['success_rate'] < 80:
       # 触发告警
       pass
   ```

5. **错误处理**
   - 捕获特定错误类型
   - 实现降级策略
   - 记录详细日志

## 测试

运行测试脚本验证组件功能：

```bash
python backend/test_crawler_components.py
```

## 下一步

- 实现具体平台爬虫适配器（微博、知乎、抖音）
- 集成到 CollectorManager
- 添加前端配置界面
- 实现监控和告警

## 参考

- 设计文档: `.kiro/specs/bettafish-crawler-integration/design.md`
- 需求文档: `.kiro/specs/bettafish-crawler-integration/requirements.md`
- 任务列表: `.kiro/specs/bettafish-crawler-integration/tasks.md`
