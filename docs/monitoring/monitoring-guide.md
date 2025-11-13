# 监控系统使用指南

本文档介绍如何使用Autograph.ai的监控系统。

## 监控功能概述

系统提供以下监控功能：

1. **健康检查** - 系统整体健康状态
2. **性能监控** - API调用性能指标
3. **成本监控** - API调用成本追踪
4. **告警系统** - 自动告警通知
5. **系统信息** - 服务器资源使用情况

## API接口

### 1. 健康检查

**接口**: `GET /api/monitoring/health`

**响应示例**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "system": {
    "cpu_percent": 45.2,
    "memory_percent": 62.5,
    "memory_available_mb": 2048,
    "disk_percent": 55.0,
    "disk_free_gb": 50.5
  },
  "services": {
    "database": "healthy",
    "redis": "healthy"
  }
}
```

### 2. 监控指标

**接口**: `GET /api/monitoring/metrics?service=juhe`

**参数**:
- `service` (可选): 服务名称过滤

**响应示例**:
```json
{
  "success": true,
  "timestamp": "2024-01-01T12:00:00",
  "metrics": {
    "juhe:weibo": {
      "service_name": "juhe",
      "endpoint": "weibo",
      "total_calls": 150,
      "success_count": 148,
      "failure_count": 2,
      "success_rate": 98.67,
      "average_duration": 1.25,
      "total_cost": 15.00,
      "average_cost": 0.10
    }
  }
}
```

### 3. 成本摘要

**接口**: `GET /api/monitoring/cost-summary?period=month`

**参数**:
- `period`: 时间周期 (`day` 或 `month`)

**响应示例**:
```json
{
  "success": true,
  "summary": {
    "period": "monthly",
    "month": "2024-01",
    "total_cost": 320.50,
    "budget": 500.00,
    "percentage": 64.10,
    "remaining": 179.50
  }
}
```

### 4. 告警列表

**接口**: `GET /api/monitoring/alerts?limit=10`

**响应示例**:
```json
{
  "success": true,
  "alerts": [
    {
      "type": "threshold",
      "message": "月度成本已达到告警阈值 80%",
      "current_cost": 400.00,
      "threshold": 400.00,
      "timestamp": "2024-01-15T10:30:00"
    }
  ]
}
```

## 使用场景

### 场景1: 日常监控

每天检查系统健康状态和成本使用情况。

### 场景2: 性能分析

分析API调用性能，优化慢接口。

### 场景3: 成本控制

监控API调用成本，避免超出预算。

### 场景4: 故障排查

通过监控指标快速定位问题。

## 告警配置

在 `.env` 文件中配置告警：

```bash
# 邮件告警
ALERT_EMAIL_ENABLED=true
ALERT_EMAIL_SMTP_HOST=smtp.example.com
ALERT_EMAIL_TO=admin@example.com

# Webhook告警
ALERT_WEBHOOK_ENABLED=true
ALERT_WEBHOOK_URL=https://your-webhook.com/alerts
```

## 最佳实践

1. 定期检查健康状态
2. 设置合理的成本预算
3. 及时响应告警通知
4. 定期分析性能指标
5. 保留足够的日志历史
