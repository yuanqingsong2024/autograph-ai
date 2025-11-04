# 系统监控指标文档

## 概述

本文档定义了 Autograph.ai 系统的关键监控指标、告警规则和监控策略。

## 1. 关键性能指标 (KPIs)

### 1.1 前端性能指标

| 指标 | 描述 | 良好 | 需改进 | 差 | 单位 |
|------|------|------|--------|-----|------|
| LCP | 最大内容绘制 | < 2.5 | 2.5-4 | > 4 | 秒 |
| FID | 首次输入延迟 | < 100 | 100-300 | > 300 | 毫秒 |
| CLS | 累积布局偏移 | < 0.1 | 0.1-0.25 | > 0.25 | 分数 |
| FCP | 首次内容绘制 | < 1.8 | 1.8-3 | > 3 | 秒 |
| TTFB | 首字节时间 | < 600 | 600-1500 | > 1500 | 毫秒 |
| TTI | 可交互时间 | < 3.8 | 3.8-7.3 | > 7.3 | 秒 |

### 1.2 后端性能指标

| 指标 | 描述 | 良好 | 警告 | 严重 | 单位 |
|------|------|------|------|------|------|
| API 响应时间 (P50) | 50% 请求响应时间 | < 200 | 200-500 | > 500 | 毫秒 |
| API 响应时间 (P95) | 95% 请求响应时间 | < 500 | 500-1000 | > 1000 | 毫秒 |
| API 响应时间 (P99) | 99% 请求响应时间 | < 1000 | 1000-3000 | > 3000 | 毫秒 |
| 请求成功率 | 成功请求占比 | > 99% | 95-99% | < 95% | 百分比 |
| 错误率 | 错误请求占比 | < 1% | 1-5% | > 5% | 百分比 |
| 吞吐量 | 每秒请求数 | > 100 | 50-100 | < 50 | RPS |

### 1.3 数据库性能指标

| 指标 | 描述 | 良好 | 警告 | 严重 | 单位 |
|------|------|------|------|------|------|
| 查询响应时间 | 平均查询时间 | < 100 | 100-500 | > 500 | 毫秒 |
| 慢查询数量 | 超过阈值的查询 | 0 | 1-10 | > 10 | 次/分钟 |
| 连接数 | 活跃连接数 | < 50 | 50-80 | > 80 | 个 |
| 连接池使用率 | 连接池占用率 | < 70% | 70-90% | > 90% | 百分比 |
| 死锁数量 | 数据库死锁 | 0 | 1-5 | > 5 | 次/小时 |

### 1.4 系统资源指标

| 指标 | 描述 | 良好 | 警告 | 严重 | 单位 |
|------|------|------|------|------|------|
| CPU 使用率 | 处理器使用率 | < 60% | 60-80% | > 80% | 百分比 |
| 内存使用率 | 内存占用率 | < 70% | 70-90% | > 90% | 百分比 |
| 磁盘使用率 | 磁盘空间占用 | < 70% | 70-85% | > 85% | 百分比 |
| 磁盘 I/O | 磁盘读写速率 | < 60% | 60-80% | > 80% | 百分比 |
| 网络带宽 | 网络使用率 | < 60% | 60-80% | > 80% | 百分比 |

### 1.5 业务指标

| 指标 | 描述 | 监控周期 | 单位 |
|------|------|----------|------|
| 活跃用户数 | 当前在线用户 | 实时 | 人 |
| 日活跃用户 (DAU) | 每日活跃用户 | 每日 | 人 |
| 月活跃用户 (MAU) | 每月活跃用户 | 每月 | 人 |
| 内容生成次数 | AI 生成内容数量 | 每小时 | 次 |
| 内容发布次数 | 发布到平台的次数 | 每小时 | 次 |
| 发布成功率 | 成功发布占比 | 每小时 | 百分比 |
| 用户留存率 | 用户留存比例 | 每周 | 百分比 |

## 2. 告警规则

### 2.1 性能告警

**严重告警**
```yaml
- name: API 响应时间过长
  condition: P99 > 3000ms
  duration: 5分钟
  action: 立即通知
  
- name: 错误率过高
  condition: 错误率 > 5%
  duration: 5分钟
  action: 立即通知

- name: 服务不可用
  condition: 健康检查失败
  duration: 1分钟
  action: 立即通知
```

**警告告警**
```yaml
- name: API 响应时间较慢
  condition: P95 > 1000ms
  duration: 10分钟
  action: 发送通知

- name: 错误率上升
  condition: 错误率 > 1%
  duration: 10分钟
  action: 发送通知

- name: 慢查询增多
  condition: 慢查询 > 10次/分钟
  duration: 5分钟
  action: 发送通知
```

### 2.2 资源告警

**严重告警**
```yaml
- name: CPU 使用率过高
  condition: CPU > 80%
  duration: 5分钟
  action: 立即通知

- name: 内存使用率过高
  condition: 内存 > 90%
  duration: 5分钟
  action: 立即通知

- name: 磁盘空间不足
  condition: 磁盘 > 85%
  duration: 1分钟
  action: 立即通知
```

**警告告警**
```yaml
- name: CPU 使用率较高
  condition: CPU > 60%
  duration: 10分钟
  action: 发送通知

- name: 内存使用率较高
  condition: 内存 > 70%
  duration: 10分钟
  action: 发送通知

- name: 磁盘空间紧张
  condition: 磁盘 > 70%
  duration: 5分钟
  action: 发送通知
```

### 2.3 业务告警

**严重告警**
```yaml
- name: 发布成功率过低
  condition: 成功率 < 80%
  duration: 10分钟
  action: 立即通知

- name: 用户登录失败率过高
  condition: 失败率 > 20%
  duration: 5分钟
  action: 立即通知
```

**警告告警**
```yaml
- name: 内容生成失败增多
  condition: 失败次数 > 10次/小时
  duration: 1小时
  action: 发送通知

- name: 用户活跃度下降
  condition: DAU 下降 > 20%
  duration: 1天
  action: 发送通知
```

## 3. 监控指标收集

### 3.1 前端指标收集

```javascript
// 性能指标收集
const performanceMetrics = {
  // Core Web Vitals
  lcp: getLCP(),
  fid: getFID(),
  cls: getCLS(),
  
  // 其他性能指标
  fcp: getFCP(),
  ttfb: getTTFB(),
  tti: getTTI(),
  
  // 资源加载
  resourceTiming: getResourceTiming(),
  
  // 自定义指标
  routeChangeTime: getRouteChangeTime(),
  componentLoadTime: getComponentLoadTime()
}

// 发送到监控服务
sendMetrics('performance', performanceMetrics)
```

### 3.2 后端指标收集

```python
# API 性能指标
api_metrics = {
    'endpoint': '/api/content/generate',
    'method': 'POST',
    'status_code': 200,
    'response_time': 234,  # 毫秒
    'request_size': 1024,  # 字节
    'response_size': 2048,  # 字节
    'timestamp': time.time()
}

# 数据库指标
db_metrics = {
    'query_time': 45,  # 毫秒
    'query_type': 'SELECT',
    'rows_affected': 10,
    'connection_pool_size': 20,
    'active_connections': 5,
    'timestamp': time.time()
}

# 系统资源指标
system_metrics = {
    'cpu_percent': 45.2,
    'memory_percent': 62.8,
    'disk_percent': 58.3,
    'network_in': 1024000,  # 字节/秒
    'network_out': 512000,  # 字节/秒
    'timestamp': time.time()
}
```

### 3.3 业务指标收集

```python
# 业务指标
business_metrics = {
    'active_users': 150,
    'content_generated': 45,
    'content_published': 38,
    'publish_success_rate': 0.95,
    'api_calls': 1250,
    'timestamp': time.time()
}
```

## 4. 监控数据存储

### 4.1 时序数据库

推荐使用时序数据库存储监控指标：

- InfluxDB
- Prometheus
- TimescaleDB
- OpenTSDB

### 4.2 数据保留策略

```yaml
retention_policies:
  # 原始数据
  raw_data:
    resolution: 1秒
    retention: 7天
  
  # 1分钟聚合
  minute_aggregation:
    resolution: 1分钟
    retention: 30天
  
  # 1小时聚合
  hour_aggregation:
    resolution: 1小时
    retention: 90天
  
  # 1天聚合
  day_aggregation:
    resolution: 1天
    retention: 1年
```

### 4.3 数据聚合

```python
# 计算聚合指标
def aggregate_metrics(metrics, window='1m'):
    """聚合监控指标"""
    aggregated = {
        'count': len(metrics),
        'min': min(metrics),
        'max': max(metrics),
        'avg': sum(metrics) / len(metrics),
        'p50': percentile(metrics, 50),
        'p95': percentile(metrics, 95),
        'p99': percentile(metrics, 99)
    }
    return aggregated
```

## 5. 监控可视化

### 5.1 仪表板布局

**系统概览仪表板**
- 系统健康状态
- 关键性能指标
- 错误率趋势
- 活跃用户数

**性能监控仪表板**
- API 响应时间分布
- 数据库查询性能
- 资源使用趋势
- 慢请求列表

**业务监控仪表板**
- 用户活跃度
- 内容生成统计
- 发布成功率
- 功能使用统计

### 5.2 图表类型

- 折线图：趋势分析
- 柱状图：对比分析
- 饼图：占比分析
- 热力图：分布分析
- 表格：详细数据

### 5.3 实时监控

```javascript
// WebSocket 实时数据推送
const ws = new WebSocket('ws://localhost:8080/metrics')

ws.onmessage = (event) => {
  const metrics = JSON.parse(event.data)
  updateDashboard(metrics)
}
```

## 6. 告警通知

### 6.1 通知渠道

- 邮件通知
- 短信通知
- Slack/钉钉/企业微信
- Webhook
- 电话告警（严重告警）

### 6.2 告警分级

**P0 - 严重**
- 服务完全不可用
- 数据丢失风险
- 安全漏洞
- 立即响应

**P1 - 紧急**
- 核心功能不可用
- 性能严重下降
- 错误率过高
- 30分钟内响应

**P2 - 重要**
- 部分功能异常
- 性能下降
- 资源使用过高
- 2小时内响应

**P3 - 一般**
- 非核心功能异常
- 性能轻微下降
- 资源使用较高
- 工作时间内响应

### 6.3 告警配置示例

```yaml
alerts:
  - name: 服务不可用
    severity: P0
    condition: health_check == false
    duration: 1m
    channels:
      - email
      - sms
      - phone
    recipients:
      - ops-team@example.com
      - +86-138-xxxx-xxxx
  
  - name: API 响应时间过长
    severity: P1
    condition: api_response_time_p99 > 3000
    duration: 5m
    channels:
      - email
      - slack
    recipients:
      - dev-team@example.com
      - #alerts-channel
  
  - name: 内存使用率较高
    severity: P2
    condition: memory_usage > 70%
    duration: 10m
    channels:
      - email
    recipients:
      - ops-team@example.com
```

## 7. 监控最佳实践

### 7.1 指标选择

1. 选择与业务目标相关的指标
2. 平衡指标数量和监控成本
3. 关注用户体验相关指标
4. 监控系统健康状态
5. 追踪业务关键流程

### 7.2 告警设置

1. 设置合理的告警阈值
2. 避免告警疲劳
3. 实施告警分级
4. 定期审查告警规则
5. 建立告警响应流程

### 7.3 数据分析

1. 定期分析监控数据
2. 识别性能瓶颈
3. 发现异常模式
4. 优化系统性能
5. 改进用户体验

## 8. 监控工具推荐

### 8.1 开源工具

- Prometheus + Grafana：指标监控
- ELK Stack：日志分析
- Jaeger：分布式追踪
- Netdata：实时监控

### 8.2 商业工具

- Datadog：全栈监控
- New Relic：应用性能监控
- Sentry：错误追踪
- Google Analytics：用户行为分析

## 9. 相关文档

- [前端监控](./frontend-monitoring.md)
- [后端监控](./backend-monitoring.md)
- [监控工具配置](./monitoring-tools.md)
