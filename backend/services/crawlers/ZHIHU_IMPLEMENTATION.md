# 知乎热榜爬虫实现文档

## 概述

知乎热榜爬虫适配器 (`ZhihuCrawlerAdapter`) 实现了从知乎平台获取热榜数据的功能。该实现采用多层降级策略，确保在不同情况下都能尽可能获取数据。

## 实现特性

### 1. 多数据源支持

爬虫实现了三层数据获取策略：

1. **API接口（首选）**
   - URL: `https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total`
   - 返回JSON格式数据
   - 包含完整的热榜信息（标题、热度、回答数、摘要等）

2. **网页版（备用）**
   - URL: `https://www.zhihu.com/hot`
   - 从页面中的 `initialState` JSON数据提取
   - 数据结构与API接口相同

3. **HTML解析（最后备用）**
   - 直接解析HTML结构
   - 使用多种CSS选择器适配不同页面版本
   - 提取基本信息（标题、链接、热度）

### 2. 数据提取功能

#### 提取的字段

- **基础信息**
  - `title`: 问题标题
  - `content`: 问题摘要/描述
  - `source_url`: 问题链接
  - `rank`: 热榜排名

- **热度信息**
  - `hot_value`: 热度值（从"xxx万热度"中提取）
  - `answer_count`: 回答数量

- **扩展信息**
  - `author`: 作者信息（如果有）
  - `keywords`: 从标题提取的关键词
  - `images`: 问题配图
  - `metadata`: 元数据（问题ID、类型、摘要等）

#### 数据转换

```python
{
    'id': 1,
    'title': '如何看待某某事件？',
    'content': '这是问题的详细描述...',
    'source': 'zhihu',
    'source_type': 'crawler',
    'source_url': 'https://www.zhihu.com/question/12345678',
    'rank': 1,
    'hot_value': 1234567,
    'author': '张三',
    'keywords': ['事件', '看待'],
    'images': ['https://...'],
    'created_at': '2024-01-01T12:00:00',
    'collected_at': '2024-01-01T12:00:00',
    'metadata': {
        'question_id': 12345678,
        'question_type': 'question',
        'answer_count': 100,
        'excerpt': '这是问题的详细描述...',
        'detail_text': '1234567 万热度',
        'platform': 'zhihu'
    }
}
```

### 3. 反爬虫处理

#### 检测机制

- 检测安全验证页面（"安全验证"、"captcha"）
- 处理HTTP状态码（401未授权、403禁止访问）
- 自动降级到备用方案

#### 应对策略

1. **User-Agent轮换**
   - 使用多个真实浏览器User-Agent
   - 随机选择，模拟不同用户

2. **请求头伪装**
   - 添加Referer、Accept等标准浏览器请求头
   - 模拟真实浏览器行为

3. **频率限制**
   - 通过RateLimiter控制请求频率
   - 添加随机延迟（1-3秒）

4. **重试机制**
   - 网络错误自动重试3次
   - 指数退避策略

### 4. 缓存机制

- 默认缓存时间：5分钟（300秒）
- 缓存键格式：`zhihu_trending_{count}`
- 减少对知乎服务器的压力
- 提高响应速度

## 使用示例

### 基本使用

```python
from services.crawlers.zhihu_adapter import ZhihuCrawlerAdapter
from services.crawlers.base_crawler_adapter import CrawlerConfig
from services.crawlers.rate_limiter import RateLimiter
from services.crawlers.cache_manager import CacheManager

# 创建配置
config = CrawlerConfig(
    enabled=True,
    rate_limit=10,  # 每分钟10个请求
    timeout=30,
    retry_times=3,
    cache_ttl=300,
)

# 创建爬虫
crawler = ZhihuCrawlerAdapter(config)
crawler._rate_limiter = RateLimiter(config.rate_limit)
crawler._cache = CacheManager(config.cache_ttl)

# 获取热榜数据
async with crawler:
    data = await crawler.fetch_trending(count=20)
    for item in data:
        print(f"{item['rank']}. {item['title']}")
```

### 测试连接

```python
async with crawler:
    is_connected = await crawler.test_connection()
    if is_connected:
        print("连接成功")
```

### 获取统计信息

```python
stats = crawler.get_statistics()
print(f"成功率: {stats['success_rate']}%")
print(f"平均响应时间: {stats['average_response_time']}秒")
```

## 已知限制

### 1. 反爬虫限制

知乎有较强的反爬虫机制：

- **API接口限制**
  - 需要登录态（Cookie）
  - 未登录返回401错误
  - 可能需要实现Cookie管理

- **网页访问限制**
  - 频繁访问可能触发403错误
  - 可能需要验证码
  - IP可能被临时封禁

### 2. 数据完整性

- 未登录状态下，某些字段可能缺失
- 动态加载内容可能无法获取
- 图片链接可能需要登录才能访问

### 3. 性能考虑

- 首次请求较慢（需要尝试多个数据源）
- 建议使用缓存减少请求频率
- 并发请求需要控制频率

## 改进建议

### 短期改进

1. **Cookie管理**
   - 实现Cookie池
   - 支持登录态维护
   - 提高API接口成功率

2. **代理支持**
   - 添加代理池
   - 轮换IP地址
   - 降低被封禁风险

3. **错误恢复**
   - 实现验证码识别
   - 自动重新登录
   - 更智能的降级策略

### 长期改进

1. **数据增强**
   - 获取问题详情
   - 提取热门回答
   - 分析用户画像

2. **实时监控**
   - 监控热榜变化
   - 检测新增热点
   - 预测热度趋势

3. **智能调度**
   - 根据历史数据优化请求时机
   - 动态调整频率限制
   - 自适应降级策略

## 测试

运行测试脚本：

```bash
python backend/test_zhihu_crawler.py
```

测试内容：
- 连接测试
- 数据获取测试
- 缓存功能测试
- 错误处理测试
- 数据质量检查

## 合规性说明

1. **遵守robots.txt**
   - 检查知乎的robots.txt规则
   - 不爬取禁止访问的内容

2. **频率控制**
   - 默认每分钟10个请求
   - 添加随机延迟
   - 避免对服务器造成压力

3. **数据使用**
   - 仅用于内容推荐和分析
   - 不用于商业目的
   - 尊重原作者权益

4. **用户隐私**
   - 不收集用户个人信息
   - 不存储敏感数据
   - 遵守数据保护法规

## 维护日志

- **2024-01-01**: 初始实现
  - 实现基础爬虫功能
  - 支持API和网页两种数据源
  - 添加反爬虫处理

## 参考资料

- [知乎API文档](https://www.zhihu.com/api)
- [BeautifulSoup文档](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [aiohttp文档](https://docs.aiohttp.org/)
