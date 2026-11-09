# 爬虫功能灰度发布测试指南

## 概述

本文档描述爬虫功能的灰度发布流程，通过逐步启用各平台爬虫，监控运行状态，确保系统稳定性。

## 灰度发布策略

### 阶段划分

1. **阶段1**: 单平台测试（微博）
2. **阶段2**: 双平台测试（微博 + 知乎）
3. **阶段3**: 全平台测试（微博 + 知乎 + 抖音）
4. **阶段4**: 生产环境全量发布

### 每个阶段的标准

- 成功率 > 95%
- 平均响应时间 < 5秒
- 无严重错误
- 运行稳定 24 小时

## 阶段1: 单平台测试（微博）

### 1.1 配置环境

编辑 `backend/.env` 文件：

```env
# 启用爬虫系统
CRAWLER_ENABLED=true

# 仅启用微博爬虫
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=false
DOUYIN_CRAWLER_ENABLED=false

# 保守的频率限制
WEIBO_CRAWLER_RATE_LIMIT=8
WEIBO_CRAWLER_TIMEOUT=30
WEIBO_CRAWLER_RETRY_TIMES=3
WEIBO_CRAWLER_CACHE_TTL=600

# 数据源策略
DATA_SOURCE_STRATEGY=auto
```

### 1.2 启动服务

```bash
cd backend
python main.py
```

### 1.3 测试爬虫功能

```bash
# 测试微博爬虫连接
curl http://localhost:8888/api/data-collection/test/weibo

# 采集微博热搜数据
curl http://localhost:8888/api/data-collection/collect?platform=weibo&count=20

# 查看爬虫状态
curl http://localhost:8888/api/crawler/status
```

### 1.4 监控指标

监控以下指标至少 24 小时：

```bash
# 查看爬虫统计
curl http://localhost:8888/api/crawler/stats/weibo

# 查看健康度
curl http://localhost:8888/api/crawler/health

# 查看最近的日志
tail -f backend/logs/crawler.log | grep "weibo"
```

### 1.5 验收标准

- [ ] 成功率 > 95%
- [ ] 平均响应时间 < 5秒
- [ ] 无反爬虫封禁
- [ ] 缓存命中率 > 80%
- [ ] 无内存泄漏
- [ ] 稳定运行 24 小时

### 1.6 问题处理

如果出现问题：

1. **成功率低**: 降低频率限制，增加重试次数
2. **响应慢**: 检查网络，优化解析逻辑
3. **被封禁**: 降低频率，增加延迟，使用代理
4. **内存泄漏**: 检查缓存清理，优化资源释放

## 阶段2: 双平台测试（微博 + 知乎）

### 2.1 配置环境

编辑 `backend/.env` 文件：

```env
# 启用微博和知乎爬虫
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=true
DOUYIN_CRAWLER_ENABLED=false

# 知乎爬虫配置
ZHIHU_CRAWLER_RATE_LIMIT=8
ZHIHU_CRAWLER_TIMEOUT=30
ZHIHU_CRAWLER_RETRY_TIMES=3
ZHIHU_CRAWLER_CACHE_TTL=600
```

### 2.2 重启服务

```bash
# 重启后端服务
cd backend
python main.py
```

### 2.3 测试知乎爬虫

```bash
# 测试知乎爬虫连接
curl http://localhost:8888/api/data-collection/test/zhihu

# 采集知乎热榜数据
curl http://localhost:8888/api/data-collection/collect?platform=zhihu&count=20

# 测试并发采集
curl http://localhost:8888/api/data-collection/collect-batch?platforms=weibo,zhihu
```

### 2.4 监控指标

监控两个平台至少 24 小时：

```bash
# 查看所有爬虫状态
curl http://localhost:8888/api/crawler/status

# 查看系统健康度
curl http://localhost:8888/api/crawler/health

# 监控日志
tail -f backend/logs/crawler.log
```

### 2.5 验收标准

- [ ] 两个平台成功率均 > 95%
- [ ] 并发采集时间 < 10秒
- [ ] 无资源竞争问题
- [ ] 系统负载正常
- [ ] 稳定运行 24 小时

## 阶段3: 全平台测试（微博 + 知乎 + 抖音）

### 3.1 配置环境

编辑 `backend/.env` 文件：

```env
# 启用所有爬虫
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=true
DOUYIN_CRAWLER_ENABLED=true

# 抖音爬虫配置
DOUYIN_CRAWLER_RATE_LIMIT=8
DOUYIN_CRAWLER_TIMEOUT=30
DOUYIN_CRAWLER_RETRY_TIMES=3
DOUYIN_CRAWLER_CACHE_TTL=600
```

### 3.2 重启服务

```bash
cd backend
python main.py
```

### 3.3 测试抖音爬虫

```bash
# 测试抖音爬虫连接
curl http://localhost:8888/api/data-collection/test/douyin

# 采集抖音热点数据
curl http://localhost:8888/api/data-collection/collect?platform=douyin&count=20

# 测试全平台并发采集
curl http://localhost:8888/api/data-collection/collect-batch?platforms=weibo,zhihu,douyin
```

### 3.4 压力测试

```bash
# 使用 Apache Bench 进行压力测试
ab -n 100 -c 10 http://localhost:8888/api/data-collection/collect?platform=weibo

# 或使用 Python 脚本
python scripts/crawler_stress_test.py
```

### 3.5 监控指标

监控所有平台至少 48 小时：

```bash
# 实时监控
watch -n 5 'curl -s http://localhost:8888/api/crawler/health | jq'

# 查看详细统计
curl http://localhost:8888/api/crawler/stats
```

### 3.6 验收标准

- [ ] 三个平台成功率均 > 95%
- [ ] 全平台并发采集 < 15秒
- [ ] 压力测试通过（100并发无错误）
- [ ] CPU使用率 < 50%
- [ ] 内存使用 < 500MB
- [ ] 稳定运行 48 小时

## 阶段4: 生产环境发布

### 4.1 准备工作

1. **备份数据库**
```bash
# SQLite备份
cp backend/autograph.db backend/autograph.db.backup

# PostgreSQL备份
pg_dump -U postgres autograph > autograph_backup.sql
```

2. **更新依赖**
```bash
cd backend
pip install -r requirements.txt
```

3. **配置生产环境变量**
```bash
cp backend/.env.production.example backend/.env
```

### 4.2 部署步骤

1. **停止服务**
```bash
# 停止后端服务
pkill -f "python main.py"

# 停止前端服务
pkill -f "npm run dev"
```

2. **更新代码**
```bash
git pull origin main
```

3. **启动服务**
```bash
# 启动后端
cd backend
nohup python main.py > logs/backend.log 2>&1 &

# 启动前端
cd frontend
nohup npm run dev > logs/frontend.log 2>&1 &
```

### 4.3 验证部署

```bash
# 健康检查
curl http://your-domain.com/api/health

# 测试爬虫功能
curl http://your-domain.com/api/data-collection/test/weibo
curl http://your-domain.com/api/data-collection/test/zhihu
curl http://your-domain.com/api/data-collection/test/douyin
```

### 4.4 监控告警

配置监控告警：

```python
# backend/core/monitoring.py
ALERT_CONFIG = {
    "crawler_failure_rate": {
        "threshold": 0.05,  # 失败率 > 5% 告警
        "window": 3600,     # 1小时窗口
    },
    "crawler_response_time": {
        "threshold": 10,    # 响应时间 > 10秒告警
        "window": 300,      # 5分钟窗口
    }
}
```

### 4.5 回滚计划

如果出现严重问题，执行回滚：

```bash
# 1. 停止服务
pkill -f "python main.py"

# 2. 恢复代码
git reset --hard HEAD~1

# 3. 恢复数据库
cp backend/autograph.db.backup backend/autograph.db

# 4. 重启服务
cd backend
nohup python main.py > logs/backend.log 2>&1 &
```

## 监控仪表板

### 关键指标

1. **成功率**: 每个平台的采集成功率
2. **响应时间**: 平均响应时间和P95、P99
3. **请求量**: 每小时/每天的请求数
4. **错误率**: 各类错误的分布
5. **缓存命中率**: 缓存的有效性

### 查看方式

```bash
# 命令行查看
curl http://localhost:8888/api/crawler/dashboard

# Web界面查看
# 访问 http://localhost:5173/api-config
# 查看"免费爬虫"配置区域的统计信息
```

## 常见问题

### Q1: 如何判断是否可以进入下一阶段？

A: 必须满足当前阶段的所有验收标准，且稳定运行指定时间。

### Q2: 如果某个平台失败率高怎么办？

A: 
1. 暂时禁用该平台
2. 分析失败原因（查看日志）
3. 调整配置（降低频率、增加超时）
4. 重新测试

### Q3: 如何快速回滚？

A: 
1. 修改 `.env` 文件禁用爬虫
2. 重启服务
3. 验证API数据源正常工作

### Q4: 生产环境建议的配置是什么？

A:
```env
CRAWLER_ENABLED=true
DATA_SOURCE_STRATEGY=auto

WEIBO_CRAWLER_RATE_LIMIT=6
ZHIHU_CRAWLER_RATE_LIMIT=6
DOUYIN_CRAWLER_RATE_LIMIT=6

WEIBO_CRAWLER_CACHE_TTL=600
ZHIHU_CRAWLER_CACHE_TTL=600
DOUYIN_CRAWLER_CACHE_TTL=600
```

## 测试检查清单

### 功能测试
- [ ] 单平台采集正常
- [ ] 多平台并发采集正常
- [ ] 数据格式正确
- [ ] 缓存机制有效
- [ ] 频率限制生效
- [ ] 错误重试正常
- [ ] 超时处理正确

### 性能测试
- [ ] 响应时间达标
- [ ] 并发处理能力达标
- [ ] 内存使用正常
- [ ] CPU使用正常
- [ ] 无内存泄漏

### 稳定性测试
- [ ] 长时间运行稳定
- [ ] 异常恢复正常
- [ ] 日志记录完整
- [ ] 监控告警有效

### 兼容性测试
- [ ] API数据源正常
- [ ] 数据源切换正常
- [ ] 前端界面正常
- [ ] 配置管理正常

## 总结

灰度发布是确保爬虫功能稳定上线的关键步骤。通过逐步启用各平台，持续监控，及时发现和解决问题，可以最大程度降低上线风险。

记住：**稳定性优先于功能完整性**。如果某个平台不稳定，宁可暂时禁用，也不要影响整体系统。
