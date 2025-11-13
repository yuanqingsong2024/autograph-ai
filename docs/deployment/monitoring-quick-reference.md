# 监控系统快速参考

## 快速检查命令

### 1. 健康检查
```bash
curl http://localhost:8888/api/monitoring/health
```

### 2. 查看监控指标
```bash
# 所有服务
curl http://localhost:8888/api/monitoring/metrics

# 特定服务
curl http://localhost:8888/api/monitoring/metrics?service=juhe
```

### 3. 查看成本摘要
```bash
# 月度成本
curl http://localhost:8888/api/monitoring/cost-summary?period=month

# 日度成本
curl http://localhost:8888/api/monitoring/cost-summary?period=day
```

### 4. 查看告警
```bash
curl http://localhost:8888/api/monitoring/alerts?limit=10
```

### 5. 系统信息
```bash
curl http://localhost:8888/api/monitoring/system-info
```

## 日志查看

### 查看实时日志
```bash
tail -f logs/autograph.log
```

### 查看错误日志
```bash
grep ERROR logs/autograph.log
```

### 查看成本相关日志
```bash
grep "cost" logs/autograph.log
```

### 查看API调用日志
```bash
grep "API调用" logs/autograph.log
```

## 常用监控指标

| 指标 | 正常范围 | 告警阈值 |
|------|----------|----------|
| CPU使用率 | < 70% | > 80% |
| 内存使用率 | < 70% | > 80% |
| 磁盘使用率 | < 70% | > 80% |
| API成功率 | > 95% | < 90% |
| 平均响应时间 | < 2s | > 5s |
| 月度成本 | < 预算 | > 80%预算 |

## 告警处理流程

1. **收到告警** → 查看告警详情
2. **分析原因** → 检查日志和监控指标
3. **采取措施** → 根据问题类型处理
4. **验证恢复** → 确认问题已解决
5. **记录总结** → 更新运维文档

## 紧急情况处理

### CPU/内存过高
```bash
# 查看进程资源使用
top -p $(pgrep -f "python.*main.py")

# 重启服务
systemctl restart autograph
```

### 成本超标
1. 检查成本统计报告
2. 暂停非必要的采集任务
3. 调整API调用频率
4. 联系管理员增加预算

### API调用失败
1. 检查API密钥配置
2. 验证网络连接
3. 查看API服务状态
4. 切换备用采集方式
