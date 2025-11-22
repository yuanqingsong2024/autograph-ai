# 爬虫日志查询API文档

## 概述

爬虫日志查询API提供了强大的日志查询、过滤和分析功能，帮助开发者和运维人员快速定位问题、分析性能和监控系统健康状态。

## API端点

### 1. 查询日志

**端点**: `GET /api/crawler-monitoring/logs/query`

**描述**: 查询爬虫日志，支持多种过滤条件和分页

**查询参数**:

| 参数 | 类型 | 必填 | 说明 | 示例 |
|------|------|------|------|------|
| platform | string | 否 | 平台名称 | weibo, zhihu, douyin |
| start_time | string | 否 | 开始时间 (ISO格式) | 2025-11-16T00:00:00 |
| end_time | string | 否 | 结束时间 (ISO格式) | 2025-11-16T23:59:59 |
| log_level | string | 否 | 日志级别 | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| action | string | 否 | 动作类型 | fetch, parse, validate, cache, all |
| status | string | 否 | 状态 | success, failure, warning |
| keyword | string | 否 | 关键词搜索 | 爬取失败, 超时 |
| limit | integer | 否 | 返回数量限制 (1-1000) | 100 |
| offset | integer | 否 | 偏移量 | 0 |

**响应示例**:

```json
{
  "success": true,
  "data": {
    "logs": [
      {
        "timestamp": "2025-11-16T13:02:07.642211",
        "level": "ERROR",
        "platform": "weibo",
        "action": "fetch",
        "status": "failure",
        "duration": 2.71,
        "count": 0,
        "message": "爬取失败: 'utf-8' codec can't decode byte...",
        "error": "'utf-8' codec can't decode byte 0xca...",
        "error_type": "UnicodeDecodeError",
        "stack_trace": "Traceback (most recent call last)...",
        "context": {}
      }
    ],
    "total": 24,
    "limit": 100,
    "offset": 0,
    "query_params": {
      "platform": "weibo",
      "start_time": null,
      "end_time": null,
      "log_level": null,
      "action": null,
      "status": null,
      "keyword": null,
      "limit": 100,
      "offset": 0
    }
  }
}
```

**使用示例**:

```bash
# 查询微博平台的所有日志
curl "http://localhost:8000/api/crawler-monitoring/logs/query?platform=weibo&limit=10"

# 查询最近24小时的错误日志
curl "http://localhost:8000/api/crawler-monitoring/logs/query?log_level=ERROR&start_time=2025-11-15T00:00:00&limit=50"

# 搜索包含"超时"关键词的日志
curl "http://localhost:8000/api/crawler-monitoring/logs/query?keyword=超时&limit=20"

# 组合查询：微博平台的fetch动作失败日志
curl "http://localhost:8000/api/crawler-monitoring/logs/query?platform=weibo&action=fetch&status=failure&limit=10"
```

---

### 2. 分析日志

**端点**: `GET /api/crawler-monitoring/logs/analyze`

**描述**: 分析日志数据，提供统计信息和趋势分析

**查询参数**: 与查询日志接口相同（除了limit和offset）

**响应示例**:

```json
{
  "success": true,
  "data": {
    "total_logs": 24,
    "time_range": {
      "start": "2025-11-16T13:00:40.973883",
      "end": "2025-11-16T13:02:07.642211"
    },
    "level_distribution": {
      "ERROR": 12,
      "INFO": 12
    },
    "action_distribution": {
      "fetch": 12
    },
    "status_distribution": {
      "failure": 12
    },
    "error_types": {
      "UnicodeDecodeError": 12
    },
    "average_duration": 2.26,
    "success_rate": 0.0,
    "top_errors": [
      {
        "error_type": "UnicodeDecodeError",
        "error_message": "'utf-8' codec can't decode byte 0xca...",
        "count": 12,
        "first_seen": "2025-11-16T13:00:42.938080",
        "last_seen": "2025-11-16T13:02:07.642211"
      }
    ]
  }
}
```

**使用示例**:

```bash
# 分析微博平台的所有日志
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?platform=weibo"

# 分析最近24小时的日志
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?start_time=2025-11-15T00:00:00"

# 分析特定动作类型的日志
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?action=fetch"
```

---

### 3. 获取最近错误

**端点**: `GET /api/crawler-monitoring/logs/recent-errors`

**描述**: 快速获取最近的错误日志

**查询参数**:

| 参数 | 类型 | 必填 | 说明 | 默认值 |
|------|------|------|------|--------|
| platform | string | 否 | 平台名称 | all |
| hours | integer | 否 | 时间范围（小时，1-168） | 24 |
| limit | integer | 否 | 返回数量限制 (1-500) | 50 |

**响应示例**:

```json
{
  "success": true,
  "data": {
    "errors": [
      {
        "timestamp": "2025-11-16T13:02:07.642211",
        "level": "ERROR",
        "platform": "weibo",
        "action": "fetch",
        "status": "failure",
        "duration": 2.71,
        "message": "爬取失败...",
        "error": "...",
        "error_type": "UnicodeDecodeError"
      }
    ],
    "count": 12,
    "time_range_hours": 24,
    "platform": "weibo"
  }
}
```

**使用示例**:

```bash
# 获取所有平台最近24小时的错误
curl "http://localhost:8000/api/crawler-monitoring/logs/recent-errors?hours=24&limit=50"

# 获取微博平台最近1小时的错误
curl "http://localhost:8000/api/crawler-monitoring/logs/recent-errors?platform=weibo&hours=1&limit=20"
```

---

### 4. 按错误类型搜索

**端点**: `GET /api/crawler-monitoring/logs/search-by-error-type`

**描述**: 按特定错误类型搜索日志

**查询参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| error_type | string | 是 | 错误类型 |
| platform | string | 否 | 平台名称 |
| limit | integer | 否 | 返回数量限制 (1-500) |

**响应示例**:

```json
{
  "success": true,
  "data": {
    "logs": [...],
    "count": 12,
    "error_type": "UnicodeDecodeError",
    "platform": "weibo"
  }
}
```

**使用示例**:

```bash
# 搜索所有UnicodeDecodeError
curl "http://localhost:8000/api/crawler-monitoring/logs/search-by-error-type?error_type=UnicodeDecodeError&limit=50"

# 搜索微博平台的HTTPError
curl "http://localhost:8000/api/crawler-monitoring/logs/search-by-error-type?error_type=HTTPError&platform=weibo&limit=20"
```

---

### 5. 获取性能统计

**端点**: `GET /api/crawler-monitoring/logs/performance-stats`

**描述**: 获取特定平台的性能统计信息

**查询参数**:

| 参数 | 类型 | 必填 | 说明 | 默认值 |
|------|------|------|------|--------|
| platform | string | 是 | 平台名称 | - |
| hours | integer | 否 | 时间范围（小时，1-168） | 24 |

**响应示例**:

```json
{
  "success": true,
  "data": {
    "platform": "weibo",
    "time_range_hours": 24,
    "total_requests": 12,
    "average_duration": 2.26,
    "min_duration": 2.21,
    "max_duration": 2.74,
    "success_rate": 0.0
  }
}
```

**使用示例**:

```bash
# 获取微博平台最近24小时的性能统计
curl "http://localhost:8000/api/crawler-monitoring/logs/performance-stats?platform=weibo&hours=24"

# 获取知乎平台最近1小时的性能统计
curl "http://localhost:8000/api/crawler-monitoring/logs/performance-stats?platform=zhihu&hours=1"
```

---

### 6. 获取平台列表

**端点**: `GET /api/crawler-monitoring/logs/platforms`

**描述**: 获取所有有日志记录的平台列表

**响应示例**:

```json
{
  "success": true,
  "data": {
    "platforms": ["weibo", "zhihu", "douyin", "test_platform"],
    "count": 4
  }
}
```

**使用示例**:

```bash
# 获取所有平台列表
curl "http://localhost:8000/api/crawler-monitoring/logs/platforms"
```

---

## 日志级别说明

| 级别 | 说明 | 使用场景 |
|------|------|----------|
| DEBUG | 调试信息 | 详细的执行流程、变量值等 |
| INFO | 一般信息 | 正常的操作记录、状态变化 |
| WARNING | 警告信息 | 潜在问题、降级操作 |
| ERROR | 错误信息 | 操作失败、异常情况 |
| CRITICAL | 严重错误 | 系统级错误、服务不可用 |

## 动作类型说明

| 动作 | 说明 |
|------|------|
| fetch | 数据爬取 |
| parse | 数据解析 |
| validate | 数据验证 |
| cache | 缓存操作 |
| all | 所有动作 |

## 状态说明

| 状态 | 说明 |
|------|------|
| success | 操作成功 |
| failure | 操作失败 |
| warning | 操作完成但有警告 |

## 常见错误类型

| 错误类型 | 说明 | 可能原因 |
|----------|------|----------|
| UnicodeDecodeError | 编码解码错误 | 网页编码不匹配 |
| HTTPError | HTTP请求错误 | 网络问题、服务器错误 |
| TimeoutError | 超时错误 | 网络延迟、服务器响应慢 |
| ParseError | 解析错误 | HTML结构变化、选择器失效 |
| RateLimitError | 频率限制错误 | 请求过于频繁 |
| AntiCrawlerError | 反爬虫检测 | 被目标网站识别为爬虫 |

## 使用场景示例

### 场景1: 排查爬虫失败问题

```bash
# 1. 查看最近的错误
curl "http://localhost:8000/api/crawler-monitoring/logs/recent-errors?platform=weibo&hours=1&limit=10"

# 2. 分析错误类型分布
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?platform=weibo&log_level=ERROR"

# 3. 查看特定错误类型的详细信息
curl "http://localhost:8000/api/crawler-monitoring/logs/search-by-error-type?error_type=UnicodeDecodeError&platform=weibo"
```

### 场景2: 性能分析

```bash
# 1. 查看性能统计
curl "http://localhost:8000/api/crawler-monitoring/logs/performance-stats?platform=weibo&hours=24"

# 2. 分析慢请求
curl "http://localhost:8000/api/crawler-monitoring/logs/query?platform=weibo&action=fetch&limit=100" | jq '.data.logs | sort_by(.duration) | reverse | .[0:10]'

# 3. 查看成功率趋势
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?platform=weibo"
```

### 场景3: 监控告警

```bash
# 1. 检查是否有新的错误类型
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?start_time=2025-11-16T00:00:00" | jq '.data.error_types'

# 2. 查看失败率是否超过阈值
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?platform=weibo&start_time=2025-11-16T00:00:00" | jq '.data.success_rate'

# 3. 获取Top错误列表
curl "http://localhost:8000/api/crawler-monitoring/logs/analyze?platform=weibo" | jq '.data.top_errors'
```

## 最佳实践

### 1. 日志查询优化

- 使用时间范围过滤减少查询数据量
- 合理设置limit和offset进行分页
- 使用具体的过滤条件（平台、级别、动作）提高查询效率

### 2. 错误排查流程

1. 使用 `recent-errors` 快速查看最近错误
2. 使用 `analyze` 了解错误分布和趋势
3. 使用 `search-by-error-type` 深入分析特定错误
4. 使用 `query` 查看详细的错误堆栈和上下文

### 3. 性能监控

- 定期查看 `performance-stats` 监控性能指标
- 关注平均响应时间和成功率变化
- 设置告警阈值，及时发现性能问题

### 4. 日志保留策略

- 结构化日志文件自动轮转（50MB/文件，保留5个备份）
- 错误日志单独存储（20MB/文件，保留3个备份）
- 建议定期归档历史日志

## 错误处理

所有API端点都遵循统一的错误响应格式：

```json
{
  "detail": "错误描述信息"
}
```

常见HTTP状态码：

- `200 OK`: 请求成功
- `400 Bad Request`: 请求参数错误
- `422 Unprocessable Entity`: 参数验证失败
- `500 Internal Server Error`: 服务器内部错误

## 技术实现

### 日志存储

- 使用JSONL格式存储结构化日志
- 每个平台独立的日志文件
- 支持日志轮转和自动清理

### 查询性能

- 基于文件的顺序读取
- 内存中过滤和排序
- 支持分页减少内存占用

### 扩展性

- 易于添加新的过滤条件
- 支持自定义分析维度
- 可集成外部日志系统（如ELK）

## 相关文档

- [爬虫监控系统文档](./MONITORING_IMPLEMENTATION.md)
- [爬虫日志记录器文档](./crawler_logger.py)
- [健康监控文档](./health_monitor.py)
- [告警通知文档](./alert_notifier.py)
