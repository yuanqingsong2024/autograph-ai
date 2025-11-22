# 爬虫配置说明文档

## 概述

本文档说明 Autograph.ai 爬虫系统的配置选项和使用方法。爬虫系统提供免费的多平台热搜数据采集能力，作为付费API服务的补充。

## 配置项说明

### 全局配置

#### CRAWLER_ENABLED
- **类型**: Boolean
- **默认值**: true
- **说明**: 爬虫系统全局开关，设置为 false 将禁用所有爬虫功能
- **示例**: `CRAWLER_ENABLED=true`

#### DATA_SOURCE_STRATEGY
- **类型**: String
- **可选值**: auto, api, crawler
- **默认值**: auto
- **说明**: 数据源选择策略
  - `auto`: 自动选择，优先使用API，失败时切换到爬虫
  - `api`: 仅使用API数据源
  - `crawler`: 仅使用爬虫数据源
- **示例**: `DATA_SOURCE_STRATEGY=auto`

### 微博热搜爬虫配置

#### WEIBO_CRAWLER_ENABLED
- **类型**: Boolean
- **默认值**: true
- **说明**: 微博热搜爬虫开关
- **示例**: `WEIBO_CRAWLER_ENABLED=true`

#### WEIBO_CRAWLER_RATE_LIMIT
- **类型**: Integer
- **默认值**: 10
- **说明**: 每分钟最大请求次数，用于频率限制
- **建议值**: 5-15（避免触发反爬虫机制）
- **示例**: `WEIBO_CRAWLER_RATE_LIMIT=10`

#### WEIBO_CRAWLER_TIMEOUT
- **类型**: Integer
- **默认值**: 30
- **说明**: 请求超时时间（秒）
- **示例**: `WEIBO_CRAWLER_TIMEOUT=30`

#### WEIBO_CRAWLER_RETRY_TIMES
- **类型**: Integer
- **默认值**: 3
- **说明**: 请求失败后的重试次数
- **示例**: `WEIBO_CRAWLER_RETRY_TIMES=3`

#### WEIBO_CRAWLER_CACHE_TTL
- **类型**: Integer
- **默认值**: 300
- **说明**: 缓存过期时间（秒），建议5-10分钟
- **示例**: `WEIBO_CRAWLER_CACHE_TTL=300`

### 知乎热榜爬虫配置

#### ZHIHU_CRAWLER_ENABLED
- **类型**: Boolean
- **默认值**: true
- **说明**: 知乎热榜爬虫开关
- **示例**: `ZHIHU_CRAWLER_ENABLED=true`

#### ZHIHU_CRAWLER_RATE_LIMIT
- **类型**: Integer
- **默认值**: 10
- **说明**: 每分钟最大请求次数
- **示例**: `ZHIHU_CRAWLER_RATE_LIMIT=10`

#### ZHIHU_CRAWLER_TIMEOUT
- **类型**: Integer
- **默认值**: 30
- **说明**: 请求超时时间（秒）
- **示例**: `ZHIHU_CRAWLER_TIMEOUT=30`

#### ZHIHU_CRAWLER_RETRY_TIMES
- **类型**: Integer
- **默认值**: 3
- **说明**: 请求失败后的重试次数
- **示例**: `ZHIHU_CRAWLER_RETRY_TIMES=3`

#### ZHIHU_CRAWLER_CACHE_TTL
- **类型**: Integer
- **默认值**: 300
- **说明**: 缓存过期时间（秒）
- **示例**: `ZHIHU_CRAWLER_CACHE_TTL=300`

### 抖音热点爬虫配置

#### DOUYIN_CRAWLER_ENABLED
- **类型**: Boolean
- **默认值**: true
- **说明**: 抖音热点爬虫开关
- **示例**: `DOUYIN_CRAWLER_ENABLED=true`

#### DOUYIN_CRAWLER_RATE_LIMIT
- **类型**: Integer
- **默认值**: 10
- **说明**: 每分钟最大请求次数
- **示例**: `DOUYIN_CRAWLER_RATE_LIMIT=10`

#### DOUYIN_CRAWLER_TIMEOUT
- **类型**: Integer
- **默认值**: 30
- **说明**: 请求超时时间（秒）
- **示例**: `DOUYIN_CRAWLER_TIMEOUT=30`

#### DOUYIN_CRAWLER_RETRY_TIMES
- **类型**: Integer
- **默认值**: 3
- **说明**: 请求失败后的重试次数
- **示例**: `DOUYIN_CRAWLER_RETRY_TIMES=3`

#### DOUYIN_CRAWLER_CACHE_TTL
- **类型**: Integer
- **默认值**: 300
- **说明**: 缓存过期时间（秒）
- **示例**: `DOUYIN_CRAWLER_CACHE_TTL=300`

### 高级配置

#### CRAWLER_USER_AGENTS
- **类型**: String (逗号分隔)
- **默认值**: 包含多个常见浏览器的User-Agent
- **说明**: 爬虫使用的User-Agent列表，系统会随机选择使用
- **示例**: 
```
CRAWLER_USER_AGENTS=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36,Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36
```

#### CRAWLER_PROXY_URL
- **类型**: String
- **默认值**: 空（不使用代理）
- **说明**: HTTP代理服务器地址，用于需要代理访问的场景
- **格式**: `http://proxy_host:proxy_port`
- **示例**: `CRAWLER_PROXY_URL=http://127.0.0.1:7890`

## 配置最佳实践

### 1. 开发环境配置

开发环境建议使用较宽松的配置：

```env
CRAWLER_ENABLED=true
DATA_SOURCE_STRATEGY=auto

# 较高的频率限制
WEIBO_CRAWLER_RATE_LIMIT=15
ZHIHU_CRAWLER_RATE_LIMIT=15
DOUYIN_CRAWLER_RATE_LIMIT=15

# 较短的缓存时间
WEIBO_CRAWLER_CACHE_TTL=180
ZHIHU_CRAWLER_CACHE_TTL=180
DOUYIN_CRAWLER_CACHE_TTL=180
```

### 2. 生产环境配置

生产环境建议使用保守的配置：

```env
CRAWLER_ENABLED=true
DATA_SOURCE_STRATEGY=auto

# 较低的频率限制
WEIBO_CRAWLER_RATE_LIMIT=8
ZHIHU_CRAWLER_RATE_LIMIT=8
DOUYIN_CRAWLER_RATE_LIMIT=8

# 较长的缓存时间
WEIBO_CRAWLER_CACHE_TTL=600
ZHIHU_CRAWLER_CACHE_TTL=600
DOUYIN_CRAWLER_CACHE_TTL=600
```

### 3. 仅使用爬虫模式

如果不想使用付费API，可以配置为仅爬虫模式：

```env
CRAWLER_ENABLED=true
DATA_SOURCE_STRATEGY=crawler

# 禁用所有API
JUHE_API_ENABLED=false
JINA_READER_ENABLED=false
DIFY_ENABLED=false
```

### 4. 高频采集场景

如果需要频繁采集数据（如实时监控），建议：

```env
# 启用缓存减少实际请求
WEIBO_CRAWLER_CACHE_TTL=120
ZHIHU_CRAWLER_CACHE_TTL=120
DOUYIN_CRAWLER_CACHE_TTL=120

# 适当提高频率限制
WEIBO_CRAWLER_RATE_LIMIT=20
ZHIHU_CRAWLER_RATE_LIMIT=20
DOUYIN_CRAWLER_RATE_LIMIT=20
```

## 配置验证

配置完成后，可以通过以下方式验证：

### 1. 使用测试接口

```bash
# 测试微博爬虫
curl http://localhost:8888/api/data-collection/test/weibo

# 测试知乎爬虫
curl http://localhost:8888/api/data-collection/test/zhihu

# 测试抖音爬虫
curl http://localhost:8888/api/data-collection/test/douyin
```

### 2. 查看爬虫状态

```bash
# 获取所有爬虫状态
curl http://localhost:8888/api/crawler/status
```

### 3. 查看日志

检查后端日志文件中的爬虫相关日志：

```bash
tail -f backend/logs/crawler.log
```

## 故障排查

### 问题1: 爬虫无法获取数据

**可能原因**:
- 目标网站反爬虫机制升级
- 网络连接问题
- 频率限制过高触发封禁

**解决方案**:
1. 降低 `RATE_LIMIT` 值
2. 增加 `CACHE_TTL` 减少请求频率
3. 配置代理 `CRAWLER_PROXY_URL`
4. 检查网络连接

### 问题2: 响应时间过长

**可能原因**:
- 网络延迟
- 目标网站响应慢
- 超时时间设置过长

**解决方案**:
1. 适当降低 `TIMEOUT` 值
2. 启用缓存机制
3. 使用更快的网络环境

### 问题3: 频繁触发反爬虫

**可能原因**:
- 请求频率过高
- User-Agent 单一
- 未使用代理

**解决方案**:
1. 降低 `RATE_LIMIT`
2. 配置多个 `USER_AGENTS`
3. 使用代理服务器
4. 增加随机延迟

## 合规性说明

使用爬虫功能时，请遵守以下原则：

1. **遵守 robots.txt**: 系统会自动检查目标网站的爬虫规则
2. **控制频率**: 不要设置过高的请求频率
3. **合理使用**: 仅用于个人学习和研究目的
4. **尊重版权**: 不要用于商业用途或侵犯版权
5. **及时响应**: 如收到目标网站的停止请求，立即停止爬取

## 更新日志

- **2024-01-15**: 初始版本，支持微博、知乎、抖音三个平台
- **2024-01-16**: 添加代理配置支持
- **2024-01-17**: 优化频率限制和缓存机制

## 相关文档

- [爬虫用户使用指南](./crawler-user-guide.md)
- [爬虫开发者文档](./crawler-developer-guide.md)
- [爬虫合规性指南](./crawler-compliance-guide.md)
