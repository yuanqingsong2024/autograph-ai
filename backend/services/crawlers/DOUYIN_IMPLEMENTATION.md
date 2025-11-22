# 抖音热点爬虫实现文档

## 概述

抖音热点爬虫适配器 (`DouyinCrawlerAdapter`) 实现了从抖音平台获取热点话题和视频数据的功能。由于抖音的动态加载特性和登录限制，该适配器实现了多层降级策略以确保数据采集的可靠性。

## 实现特性

### 1. 多层数据获取策略

#### 策略1: 网页版爬取
- 访问抖音热点榜单页面 (`https://www.douyin.com/hot`)
- 从页面中的 JavaScript 数据提取热点信息
- 解析嵌入的 JSON 数据结构

#### 策略2: HTML结构解析
- 当无法从 script 标签提取数据时
- 尝试解析 HTML DOM 结构
- 使用多种 CSS 选择器定位热点列表

#### 策略3: 降级模式
- 当前两种策略都失败时自动启用
- 返回通用的热点话题类型
- 确保系统始终能返回有效数据

### 2. 数据提取功能

#### 提取的数据字段
- **标题** (title): 热点话题或视频标题
- **内容** (content): 话题描述或视频简介
- **热度值** (hot_value): 播放量、热度值
- **排名** (rank): 热点排名
- **作者** (author): 发布者昵称
- **URL** (source_url): 话题或视频链接
- **关键词** (keywords): 从标题提取的关键词
- **图片** (images): 封面图片URL

#### 元数据 (metadata)
- `platform`: 平台标识 (douyin)
- `view_count`: 播放量
- `like_count`: 点赞数
- `comment_count`: 评论数
- `share_count`: 分享数
- `degraded`: 是否为降级数据
- `note`: 降级说明

### 3. 反爬虫处理

#### 检测机制
- 检测验证码页面
- 检测登录要求页面
- 识别反爬虫拦截

#### 应对策略
- 随机 User-Agent 轮换
- 随机延迟请求
- 自动重试机制
- 降级到公开数据

### 4. 降级模式详解

当遇到以下情况时自动启用降级模式：
- 检测到登录验证页面
- 无法解析页面数据
- 网络请求失败
- 反爬虫拦截

降级模式提供的通用热点话题：
1. 今日热点 (热点)
2. 搞笑视频 (娱乐)
3. 美食推荐 (美食)
4. 旅游攻略 (旅游)
5. 时尚穿搭 (时尚)
6. 科技数码 (科技)
7. 运动健身 (运动)
8. 音乐舞蹈 (音乐)
9. 宠物日常 (宠物)
10. 生活技巧 (生活)
11. 情感故事 (情感)
12. 教育学习 (教育)
13. 游戏解说 (游戏)
14. 汽车资讯 (汽车)
15. 母婴育儿 (母婴)
16. 财经资讯 (财经)
17. 影视剧集 (影视)
18. 明星动态 (明星)
19. 创意手工 (手工)
20. 知识科普 (知识)

## 使用示例

### 基本使用

```python
from services.crawlers.douyin_adapter import DouyinCrawlerAdapter
from services.crawlers.base_crawler_adapter import CrawlerConfig
from services.crawlers.rate_limiter import RateLimiter
from services.crawlers.cache_manager import CacheManager

# 创建配置
config = CrawlerConfig(
    enabled=True,
    rate_limit=10,  # 每分钟10次请求
    timeout=30,
    retry_times=3,
    cache_ttl=300,  # 缓存5分钟
)

# 创建爬虫实例
crawler = DouyinCrawlerAdapter(config)

# 注入依赖
crawler._rate_limiter = RateLimiter(config.rate_limit)
crawler._cache = CacheManager(config.cache_ttl)

# 使用爬虫
async with crawler:
    # 获取热点数据
    items = await crawler.fetch_trending(count=20)
    
    for item in items:
        print(f"标题: {item['title']}")
        print(f"热度: {item.get('hot_value', 'N/A')}")
        print(f"URL: {item['source_url']}")
        
        # 检查是否为降级数据
        if item['metadata'].get('degraded'):
            print("⚠️ 降级模式数据")
```

### 测试连接

```python
async with crawler:
    is_connected = await crawler.test_connection()
    if is_connected:
        print("✓ 连接成功")
    else:
        print("✗ 连接失败")
```

### 获取统计信息

```python
stats = crawler.get_statistics()
print(f"总请求数: {stats['total_requests']}")
print(f"成功率: {stats['success_rate']}%")
print(f"平均响应时间: {stats['average_response_time']}秒")
```

## 数据格式

### 标准数据项格式

```json
{
  "id": 1,
  "title": "#热门话题",
  "content": "话题描述内容",
  "source": "douyin",
  "source_type": "crawler",
  "source_url": "https://www.douyin.com/search/热门话题",
  "rank": 1,
  "hot_value": 1000000,
  "author": "用户昵称",
  "keywords": ["热门", "话题"],
  "images": ["https://example.com/cover.jpg"],
  "created_at": "2024-01-01T12:00:00",
  "collected_at": "2024-01-01T12:00:00",
  "metadata": {
    "platform": "douyin",
    "view_count": 1000000,
    "like_count": 50000,
    "comment_count": 10000,
    "share_count": 5000
  }
}
```

### 降级模式数据格式

```json
{
  "id": 1,
  "title": "#今日热点",
  "content": "今日热点 - 抖音热门话题",
  "source": "douyin",
  "source_type": "crawler",
  "source_url": "https://www.douyin.com/search/今日热点",
  "rank": 1,
  "hot_value": null,
  "author": null,
  "keywords": ["今日热点", "热点"],
  "images": [],
  "created_at": "2024-01-01T12:00:00",
  "collected_at": "2024-01-01T12:00:00",
  "metadata": {
    "category": "热点",
    "platform": "douyin",
    "degraded": true,
    "note": "由于抖音动态加载限制，此为通用热点话题"
  }
}
```

## 技术实现细节

### 1. 数据解析流程

```
fetch_trending()
    ↓
检查缓存
    ↓
频率限制
    ↓
_fetch_from_web()
    ↓
_parse_html()
    ↓
尝试从 script 提取 JSON
    ↓ (失败)
尝试解析 HTML 结构
    ↓ (失败)
_fetch_degraded() (降级模式)
    ↓
_validate_and_transform()
    ↓
返回数据
```

### 2. JSON 数据提取

支持多种 JSON 数据模式：
- `hotList: [...]`
- `hot_list: [...]`
- `data: { list: [...] }`

### 3. HTML 结构解析

支持多种 CSS 选择器：
- `[class*="hot-list"]`
- `[class*="hotList"]`
- `[class*="hot-item"]`
- `[class*="hotItem"]`
- `[class*="rank-item"]`

### 4. 数据验证

使用 `DataValidator` 进行质量验证：
- 必填字段完整性检查
- 数据格式验证
- 质量评分计算
- 降级模式使用较低的质量阈值 (0.4 vs 0.6)

## 配置选项

### CrawlerConfig 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| enabled | bool | True | 是否启用爬虫 |
| rate_limit | int | 10 | 每分钟请求数限制 |
| timeout | int | 30 | 请求超时时间（秒） |
| retry_times | int | 3 | 失败重试次数 |
| cache_ttl | int | 300 | 缓存有效期（秒） |
| user_agents | List[str] | [...] | User-Agent 列表 |
| random_delay_min | float | 1.0 | 最小随机延迟（秒） |
| random_delay_max | float | 3.0 | 最大随机延迟（秒） |

## 错误处理

### 异常类型

- `NetworkError`: 网络请求失败
- `ParseError`: 数据解析失败
- `AntiCrawlerError`: 反爬虫检测
- `RateLimitError`: 频率限制错误

### 错误处理策略

1. **网络错误**: 自动重试3次，指数退避
2. **解析错误**: 记录日志，尝试降级策略
3. **反爬虫**: 启用降级模式
4. **超时**: 取消请求，记录失败

## 性能优化

### 1. 缓存机制
- 默认缓存5分钟
- 避免频繁请求
- 提高响应速度

### 2. 频率限制
- 默认每分钟10次请求
- 自动延迟机制
- 保护目标服务器

### 3. 随机延迟
- 1-3秒随机延迟
- 模拟人类访问
- 降低被检测风险

## 限制和注意事项

### 1. 动态加载限制
- 抖音使用 JavaScript 动态渲染
- 无法获取完整的动态内容
- 需要浏览器环境才能完全解析

### 2. 登录限制
- 部分内容需要登录才能访问
- 降级模式提供通用话题
- 无法获取实时热度数据

### 3. 反爬虫机制
- 抖音有较强的反爬虫措施
- 可能触发验证码
- 建议降低请求频率

### 4. 数据准确性
- 降级模式数据为通用话题
- 不代表实时热点
- 仅供参考使用

## 测试

运行测试脚本：

```bash
cd backend
python test_douyin_crawler.py
```

测试内容：
1. 连接测试
2. 数据采集测试
3. 数据格式验证
4. 统计信息验证
5. 缓存机制测试
6. 降级模式测试

## 未来改进

### 1. 浏览器自动化
- 使用 Selenium 或 Playwright
- 完整渲染 JavaScript 内容
- 获取更准确的数据

### 2. API 接口
- 寻找官方或非官方 API
- 提高数据获取稳定性
- 减少反爬虫问题

### 3. 智能降级
- 根据历史数据生成降级内容
- 提供更有价值的通用话题
- 结合其他数据源

### 4. 代理支持
- 添加代理池支持
- 轮换 IP 地址
- 提高爬取成功率

## 相关文件

- `douyin_adapter.py`: 抖音爬虫适配器实现
- `base_crawler_adapter.py`: 爬虫基类
- `data_transformer.py`: 数据转换器
- `rate_limiter.py`: 频率限制器
- `cache_manager.py`: 缓存管理器
- `test_douyin_crawler.py`: 测试脚本

## 参考资料

- [抖音开放平台](https://open.douyin.com/)
- [BettaFish 项目](https://github.com/BettaFish/BettaFish)
- [反爬虫策略最佳实践](https://example.com)

## 更新日志

### v1.0.0 (2024-01-01)
- ✅ 实现基本的抖音热点爬虫功能
- ✅ 支持多层数据获取策略
- ✅ 实现降级模式
- ✅ 添加数据验证和转换
- ✅ 实现缓存和频率限制
- ✅ 完成测试脚本

## 维护者

Autograph.ai 开发团队

## 许可证

MIT License
