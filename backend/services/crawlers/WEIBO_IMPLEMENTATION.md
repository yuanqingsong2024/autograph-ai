# 微博热搜爬虫实现文档

## 概述

本文档描述了微博热搜爬虫的实现细节，包括数据提取、转换和验证逻辑。

## 实现的功能

### 1. WeiboCrawlerAdapter (微博爬虫适配器)

**文件**: `backend/services/crawlers/weibo_adapter.py`

**主要功能**:
- 爬取微博热搜榜单 (https://s.weibo.com/top/summary)
- 提取标题、热度值、链接、排名等信息
- 处理反爬虫机制（User-Agent轮换、随机延迟）
- 支持数据缓存（默认5分钟）
- 自动重试机制（默认3次）

**核心方法**:
- `fetch_trending(count)`: 获取指定数量的热搜数据
- `_parse_html(html, count)`: 解析HTML提取热搜列表
- `_parse_row(row, rank)`: 解析单个热搜条目
- `_extract_keywords(title)`: 从标题提取关键词
- `_validate_and_transform(raw_data)`: 验证和转换数据

**数据格式**:
```python
{
    'id': 1,
    'title': '热搜标题',
    'content': '热搜标题',
    'source': 'weibo',
    'source_type': 'crawler',
    'source_url': 'https://s.weibo.com/...',
    'rank': 1,
    'hot_value': 1234567,
    'author': None,
    'keywords': ['关键词1', '关键词2'],
    'images': [],
    'created_at': '2024-01-01T12:00:00',
    'collected_at': '2024-01-01T12:00:00',
    'metadata': {
        'category': '热',
        'platform': 'weibo'
    }
}
```

### 2. DataTransformer (数据转换器)

**文件**: `backend/services/crawlers/data_transformer.py`

**主要功能**:
- 将原始数据转换为统一的 `CollectedItem` 格式
- 数据验证（必填字段、格式检查）
- 数据清理（文本清理、去除控制字符）
- 去重处理（基于URL）
- 元数据丰富

**核心方法**:
- `transform_to_collected_item()`: 单条数据转换
- `transform_batch()`: 批量数据转换
- `validate_item()`: 验证数据完整性
- `deduplicate()`: 去重处理
- `_clean_text()`: 文本清理

### 3. DataValidator (数据验证器)

**主要功能**:
- 数据质量评分（0-1分）
- 批量验证
- 生成无效数据报告

**质量评分标准**:
- 标题长度 < 5: -0.3分
- 内容长度 < 5: -0.2分
- URL无效: -0.3分
- 排名异常: -0.1分
- 热度值异常: -0.1分

**默认质量阈值**: 0.6分

## 反爬虫策略

### 1. User-Agent 轮换
- 配置多个常见浏览器的 User-Agent
- 每次请求随机选择

### 2. 随机延迟
- 请求间隔：1-3秒随机延迟
- 模拟人类访问行为

### 3. 频率限制
- 默认：每分钟最多10个请求
- 自动排队等待

### 4. 请求头伪装
```python
headers = {
    "User-Agent": "...",
    "Referer": "https://weibo.com",
    "Accept": "text/html,application/xhtml+xml,...",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}
```

### 5. 错误处理
- 403错误: 抛出 `AntiCrawlerError`
- 429错误: 抛出 `RateLimitError`
- 网络错误: 自动重试（指数退避）

## 数据验证流程

```
原始HTML
    ↓
解析提取 (_parse_html)
    ↓
数据转换 (DataTransformer.transform_batch)
    ↓
去重处理 (DataTransformer.deduplicate)
    ↓
质量验证 (DataValidator.validate_batch)
    ↓
返回有效数据
```

## 使用示例

### 基本使用

```python
import asyncio
from services.crawlers.weibo_adapter import WeiboCrawlerAdapter
from services.crawlers.base_crawler_adapter import CrawlerConfig

async def main():
    # 创建配置
    config = CrawlerConfig(
        enabled=True,
        rate_limit=10,
        timeout=30,
        retry_times=3,
        cache_ttl=300
    )
    
    # 创建爬虫
    adapter = WeiboCrawlerAdapter(config)
    
    # 使用异步上下文管理器
    async with adapter:
        # 获取热搜数据
        data = await adapter.fetch_trending(count=20)
        
        # 处理数据
        for item in data:
            print(f"{item['rank']}. {item['title']}")

asyncio.run(main())
```

### 测试连接

```python
async with adapter:
    is_connected = await adapter.test_connection()
    if is_connected:
        print("连接成功")
```

### 获取统计信息

```python
stats = adapter.get_statistics()
print(f"成功率: {stats['success_rate']}%")
print(f"平均响应时间: {stats['average_response_time']}秒")
```

## 配置说明

### CrawlerConfig 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| enabled | bool | True | 是否启用爬虫 |
| rate_limit | int | 10 | 每分钟最大请求数 |
| timeout | int | 30 | 请求超时时间（秒） |
| retry_times | int | 3 | 失败重试次数 |
| cache_ttl | int | 300 | 缓存有效期（秒） |
| user_agents | List[str] | [...] | User-Agent列表 |
| random_delay_min | float | 1.0 | 最小随机延迟（秒） |
| random_delay_max | float | 3.0 | 最大随机延迟（秒） |

## 性能指标

- **响应时间**: 通常 2-5秒
- **成功率**: 目标 > 90%
- **缓存命中率**: 目标 > 80%
- **数据有效率**: 目标 > 95%

## 错误处理

### 常见错误

1. **NetworkError**: 网络请求失败
   - 自动重试3次
   - 指数退避策略

2. **ParseError**: HTML解析失败
   - 记录错误日志
   - 返回空结果

3. **AntiCrawlerError**: 反爬虫检测
   - 不重试
   - 立即抛出异常

4. **RateLimitError**: 频率限制
   - 不重试
   - 立即抛出异常

## 测试

运行测试脚本:
```bash
cd backend
python test_weibo_crawler.py
```

## 依赖项

- `aiohttp`: 异步HTTP客户端
- `beautifulsoup4`: HTML解析
- `lxml`: HTML解析器（可选，性能更好）

## 注意事项

1. **合规性**: 
   - 遵守微博的robots.txt规则
   - 控制爬取频率，避免对服务器造成压力
   - 仅用于个人学习和研究

2. **稳定性**:
   - 微博页面结构可能变化，需要定期维护
   - 建议配合API使用，爬虫作为备用方案

3. **性能**:
   - 使用缓存减少请求
   - 控制并发数量
   - 监控成功率和响应时间

## 未来改进

- [ ] 支持更多微博热搜类型（实时、小时榜等）
- [ ] 添加代理支持
- [ ] 实现更智能的反爬虫检测
- [ ] 优化关键词提取算法
- [ ] 添加更多数据字段（评论数、转发数等）
