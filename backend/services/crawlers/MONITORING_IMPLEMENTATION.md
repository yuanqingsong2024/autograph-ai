# 爬虫监控和日志系统实现总结

## 概述

本文档总结了爬虫监控和日志系统的实现，包括日志记录、健康度监控和告警通知三个核心模块。

## 实现的功能

### 1. 爬虫日志记录 (crawler_logger.py)

#### 核心功能
- **多级日志记录**: 支持 DEBUG、INFO、WARNING、ERROR、CRITICAL 五个级别
- **多文件输出**: 
  - 平台专用日志文件 (`{platform}.log`)
  - 错误专用日志文件 (`{platform}_errors.log`)
  - JSON结构化日志文件 (`{platform}_structured.jsonl`)
- **日志轮转**: 自动轮转日志文件，防止文件过大
- **详细上下文**: 记录错误堆栈、执行时长、数据条数等详细信息

#### 主要类和方法

**CrawlerLogEntry**: 日志条目数据类
- 包含时间戳、平台、操作、状态、时长、错误信息等字段
- 支持转换为字典和JSON格式

**CrawlerLogger**: 爬虫日志记录器
- `log_fetch_start()`: 记录开始爬取
- `log_fetch_success()`: 记录爬取成功
- `log_fetch_failure()`: 记录爬取失败
- `log_parse_start()`: 记录开始解析
- `log_parse_success()`: 记录解析成功
- `log_parse_failure()`: 记录解析失败
- `log_validation_result()`: 记录数据验证结果
- `log_cache_hit()`: 记录缓存命中
- `log_cache_miss()`: 记录缓存未命中
- `log_rate_limit()`: 记录频率限制
- `log_anti_crawler_detected()`: 记录反爬虫检测
- `log_retry()`: 记录重试
- `log_degraded_mode()`: 记录降级模式
- `log_statistics()`: 记录统计信息

#### 使用示例

```python
from services.crawlers.crawler_logger import get_crawler_logger

# 获取日志记录器
logger = get_crawler_logger("weibo")

# 记录爬取开始
logger.log_fetch_start(count=20, context={"url": "https://..."})

# 记录爬取成功
logger.log_fetch_success(count=18, duration=2.5, context={...})

# 记录爬取失败
logger.log_fetch_failure(error=Exception("..."), duration=1.2, context={...})
```

### 2. 健康度监控 (health_monitor.py)

#### 核心功能
- **实时指标统计**: 成功率、失败率、平均响应时间
- **滑动窗口监控**: 记录最近N次请求，计算趋势
- **异常检测**: 检测连续失败、响应时间异常等
- **健康状态评估**: 自动评估为 healthy、degraded、unhealthy
- **响应时间分析**: 计算 P50、P90、P95、P99 百分位数

#### 主要类和方法

**HealthMetrics**: 健康度指标数据类
- 总请求数、成功数、失败数
- 总响应时间、最后成功/失败时间
- 计算属性: success_rate、failure_rate、average_response_time

**HealthStatus**: 健康状态数据类
- 状态 (healthy/degraded/unhealthy)
- 指标数据
- 问题列表和建议列表

**HealthMonitor**: 健康度监控器
- `record_success()`: 记录成功请求
- `record_failure()`: 记录失败请求
- `get_health_status()`: 获取健康状态
- `get_response_time_percentiles()`: 获取响应时间百分位数
- `is_anomaly_detected()`: 检测是否有异常
- `reset_metrics()`: 重置指标
- `get_summary()`: 获取监控摘要

**HealthMonitorManager**: 健康度监控管理器
- 管理多个平台的监控器
- 获取所有平台的健康状态和摘要
- 获取不健康和降级的平台列表

#### 健康度阈值

- **健康 (Healthy)**: 成功率 >= 80%
- **降级 (Degraded)**: 50% <= 成功率 < 80%
- **不健康 (Unhealthy)**: 成功率 < 50%
- **响应时间警告**: > 5秒
- **响应时间严重**: > 10秒

#### 使用示例

```python
from services.crawlers.health_monitor import get_health_monitor

# 获取健康度监控器
monitor = get_health_monitor("weibo")

# 记录成功请求
monitor.record_success(response_time=2.3)

# 记录失败请求
monitor.record_failure(error="HTTP 403")

# 获取健康状态
status = monitor.get_health_status()
print(f"状态: {status.status}")
print(f"成功率: {status.metrics.success_rate}%")
print(f"问题: {status.issues}")
print(f"建议: {status.recommendations}")
```

### 3. 告警通知 (alert_notifier.py)

#### 核心功能
- **多种告警类型**: 高失败率、响应时间过长、连续失败、异常检测、服务不可用
- **告警级别**: INFO、WARNING、ERROR、CRITICAL
- **告警规则引擎**: 可配置的触发条件和冷却时间
- **多通知渠道**: 支持控制台、日志、自定义处理器
- **告警历史**: 记录所有告警历史，支持查询和过滤

#### 主要类和方法

**Alert**: 告警信息数据类
- 告警ID、平台、类型、级别
- 标题、消息、详细信息
- 时间戳、解决状态

**AlertRule**: 告警规则
- 规则ID、告警类型、告警级别
- 触发条件函数
- 标题和消息模板
- 冷却时间

**AlertNotifier**: 告警通知器
- `add_rule()`: 添加告警规则
- `add_notification_handler()`: 添加通知处理器
- `check_and_notify()`: 检查规则并发送通知
- `resolve_alert()`: 解决告警
- `get_active_alerts()`: 获取活跃告警
- `get_alert_history()`: 获取告警历史

**AlertNotifierManager**: 告警通知管理器
- 管理多个平台的通知器
- 全局通知处理器
- 批量检查所有平台

#### 默认告警规则

1. **高失败率告警** (ERROR级别)
   - 触发条件: 成功率 < 50%
   - 冷却时间: 30分钟

2. **响应时间过长告警** (WARNING级别)
   - 触发条件: 平均响应时间 > 10秒
   - 冷却时间: 60分钟

3. **连续失败告警** (CRITICAL级别)
   - 触发条件: 连续失败 >= 5次
   - 冷却时间: 15分钟

4. **异常检测告警** (WARNING级别)
   - 触发条件: 检测到异常行为
   - 冷却时间: 30分钟

5. **服务不可用告警** (CRITICAL级别)
   - 触发条件: 成功率 = 0% 且请求数 >= 3
   - 冷却时间: 10分钟

#### 使用示例

```python
from services.crawlers.alert_notifier import get_alert_notifier

# 获取告警通知器
notifier = get_alert_notifier("weibo")

# 添加自定义通知处理器
async def email_handler(alert):
    # 发送邮件通知
    send_email(alert.title, alert.message)

notifier.add_notification_handler(email_handler)

# 检查并发送告警
metrics = {
    'success_rate': 45.0,
    'failure_rate': 55.0,
    'average_response_time': 3.2,
    'consecutive_failures': 0,
    'anomaly_detected': False,
    'total_requests': 100
}
await notifier.check_and_notify(metrics)

# 获取活跃告警
active_alerts = notifier.get_active_alerts()
for alert in active_alerts:
    print(f"{alert.title}: {alert.message}")
```

### 4. API接口 (crawler_monitoring.py)

提供了完整的REST API接口用于查询监控数据和管理告警。

#### 接口列表

1. **GET /api/crawler-monitoring/health**
   - 获取爬虫健康状态
   - 参数: platform (可选)

2. **GET /api/crawler-monitoring/metrics**
   - 获取爬虫监控指标
   - 参数: platform (可选)

3. **GET /api/crawler-monitoring/alerts/active**
   - 获取活跃的告警
   - 参数: platform (可选)

4. **GET /api/crawler-monitoring/alerts/history**
   - 获取告警历史
   - 参数: platform, limit, alert_level

5. **POST /api/crawler-monitoring/alerts/{alert_id}/resolve**
   - 解决告警
   - 参数: alert_id

6. **GET /api/crawler-monitoring/statistics**
   - 获取爬虫统计信息

7. **POST /api/crawler-monitoring/reset**
   - 重置监控指标
   - 参数: platform (可选)

#### 使用示例

```bash
# 获取所有平台的健康状态
curl http://localhost:8888/api/crawler-monitoring/health

# 获取微博平台的监控指标
curl http://localhost:8888/api/crawler-monitoring/metrics?platform=weibo

# 获取活跃告警
curl http://localhost:8888/api/crawler-monitoring/alerts/active

# 获取告警历史
curl http://localhost:8888/api/crawler-monitoring/alerts/history?platform=weibo&limit=50

# 解决告警
curl -X POST http://localhost:8888/api/crawler-monitoring/alerts/weibo_high_failure_rate_1234567890/resolve

# 获取统计信息
curl http://localhost:8888/api/crawler-monitoring/statistics

# 重置指标
curl -X POST http://localhost:8888/api/crawler-monitoring/reset?platform=weibo
```

## 集成方式

### 在爬虫适配器中集成

所有爬虫适配器（如 `WeiboCrawlerAdapter`）已经集成了日志记录和健康度监控：

```python
from .crawler_logger import get_crawler_logger
from .health_monitor import get_health_monitor

class WeiboCrawlerAdapter(BaseCrawlerAdapter):
    def __init__(self, config: CrawlerConfig):
        super().__init__(config)
        self._crawler_logger = get_crawler_logger("weibo")
        self._health_monitor = get_health_monitor("weibo")
```

### 自动记录和监控

在 `BaseCrawlerAdapter` 的 `_make_request()` 方法中：
- 自动记录每次请求的成功/失败
- 自动更新健康度指标
- 自动触发告警检查

## 日志文件位置

所有日志文件存储在 `backend/logs/crawlers/` 目录下：

```
backend/logs/crawlers/
├── weibo.log                    # 微博详细日志
├── weibo_errors.log             # 微博错误日志
├── weibo_structured.jsonl       # 微博结构化日志
├── zhihu.log                    # 知乎详细日志
├── zhihu_errors.log             # 知乎错误日志
├── zhihu_structured.jsonl       # 知乎结构化日志
├── douyin.log                   # 抖音详细日志
├── douyin_errors.log            # 抖音错误日志
└── douyin_structured.jsonl      # 抖音结构化日志
```

## 监控数据示例

### 健康状态响应

```json
{
  "success": true,
  "data": {
    "platform": "weibo",
    "status": "healthy",
    "metrics": {
      "platform": "weibo",
      "total_requests": 100,
      "success_count": 95,
      "failure_count": 5,
      "total_response_time": 285.5,
      "success_rate": 95.0,
      "failure_rate": 5.0,
      "average_response_time": 3.005,
      "last_success_time": "2024-01-15T10:30:45.123456",
      "last_failure_time": "2024-01-15T10:25:30.654321",
      "last_error": "HTTP 403"
    },
    "issues": [],
    "recommendations": [],
    "timestamp": "2024-01-15T10:30:50.000000"
  }
}
```

### 告警响应

```json
{
  "success": true,
  "data": [
    {
      "alert_id": "weibo_high_failure_rate_1705294250",
      "platform": "weibo",
      "alert_type": "high_failure_rate",
      "alert_level": "error",
      "title": "weibo 爬虫失败率过高",
      "message": "weibo 爬虫失败率达到 55.00%，成功率仅为 45.00%。请立即检查爬虫状态和目标网站可用性。",
      "details": {
        "success_rate": 45.0,
        "failure_rate": 55.0,
        "average_response_time": 3.2
      },
      "timestamp": "2024-01-15T10:30:50.000000",
      "resolved": false,
      "resolved_at": null
    }
  ]
}
```

## 性能影响

- **日志记录**: 异步写入，对性能影响极小
- **健康度监控**: 内存中计算，开销可忽略
- **告警检查**: 异步执行，不阻塞主流程
- **滑动窗口**: 使用 deque，内存占用固定

## 扩展性

### 添加自定义告警规则

```python
from services.crawlers.alert_notifier import get_alert_notifier, AlertRule, AlertType, AlertLevel

notifier = get_alert_notifier("weibo")

# 添加自定义规则
custom_rule = AlertRule(
    rule_id="custom_rule",
    alert_type=AlertType.ANOMALY_DETECTED,
    alert_level=AlertLevel.WARNING,
    condition=lambda m: m.get('custom_metric', 0) > 100,
    title_template="{platform} 自定义告警",
    message_template="检测到自定义指标异常: {custom_metric}",
    cooldown_minutes=20
)

notifier.add_rule(custom_rule)
```

### 添加自定义通知渠道

```python
from services.crawlers.alert_notifier import get_alert_notifier_manager

manager = get_alert_notifier_manager()

# 添加全局通知处理器
async def slack_handler(alert):
    # 发送到 Slack
    await send_to_slack(alert.to_dict())

manager.add_global_handler(slack_handler)
```

## 总结

本监控和日志系统提供了：

1. ✅ **完整的日志记录**: 详细记录每次爬虫执行的全过程
2. ✅ **实时健康监控**: 自动计算成功率、响应时间等关键指标
3. ✅ **智能告警通知**: 自动检测异常并发送告警
4. ✅ **灵活的扩展性**: 支持自定义规则和通知渠道
5. ✅ **完善的API接口**: 方便前端展示和管理
6. ✅ **低性能开销**: 异步处理，不影响爬虫性能

系统已完全集成到现有的爬虫适配器中，无需额外配置即可使用。
