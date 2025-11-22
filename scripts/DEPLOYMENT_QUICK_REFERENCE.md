# 爬虫部署快速参考

## 快速开始

### 一键部署（推荐）

```bash
# Linux/Mac
bash scripts/deploy_crawler.sh

# Windows
scripts\deploy_crawler.bat

# Python（跨平台）
python scripts/deploy_crawler_auto.py
```

## 常用命令

### 部署

```bash
# 标准部署
python scripts/deploy_crawler_auto.py

# 模拟运行（测试）
python scripts/deploy_crawler_auto.py --dry-run

# 灰度发布
python scripts/deploy_orchestrator.py --strategy gray --platforms weibo

# 金丝雀发布
python scripts/deploy_orchestrator.py --strategy canary --traffic 10
```

### 健康检查

```bash
# 完整健康检查
python scripts/health_check_crawler.py

# 快速检查
curl http://localhost:8888/api/monitoring/health
curl http://localhost:8888/api/crawler-monitoring/health
```

### 回滚

```bash
# 回滚到最新备份
bash scripts/rollback_crawler.sh  # Linux/Mac
scripts\rollback_crawler.bat      # Windows

# 回滚到指定版本
bash scripts/rollback_crawler.sh crawler_20241116_143000

# 列出所有备份
bash scripts/rollback_crawler.sh --list
```

### 监控

```bash
# 实时监控
python scripts/crawler_monitor.py

# 查看日志
tail -f logs/deployment_*.log
tail -f logs/backend.log
tail -f logs/crawler_*.log
```

## 部署策略选择

| 策略 | 适用场景 | 风险 | 回滚速度 |
|------|---------|------|---------|
| 全量部署 | 开发环境、小更新 | 高 | 快 |
| 灰度发布 | 新功能验证 | 中 | 中 |
| 金丝雀发布 | 生产环境 | 低 | 慢 |
| 蓝绿部署 | 零停机要求 | 低 | 快 |

## 故障排查

### 部署失败

```bash
# 1. 查看日志
tail -f logs/deployment_*.log

# 2. 检查服务
ps aux | grep python
netstat -tulpn | grep 8888

# 3. 手动回滚
bash scripts/rollback_crawler.sh
```

### 健康检查失败

```bash
# 1. 测试API
curl http://localhost:8888/api/monitoring/health

# 2. 查看错误日志
tail -f logs/backend.log

# 3. 重启服务
cd backend && python main.py
```

### 服务无响应

```bash
# 1. 检查进程
ps aux | grep "python.*main.py"

# 2. 检查端口
netstat -tulpn | grep 8888

# 3. 重启服务
pkill -f "python.*main.py"
cd backend && python main.py
```

## 退出码

| 退出码 | 含义 |
|-------|------|
| 0 | 成功 |
| 1 | 部署失败或服务降级 |
| 2 | 服务不健康 |
| 3 | 检查失败 |

## 文件位置

```
scripts/
├── deploy_crawler.sh              # Linux/Mac部署脚本
├── deploy_crawler.bat             # Windows部署脚本
├── deploy_crawler_auto.py         # Python自动化部署
├── deploy_orchestrator.py         # 部署编排器
├── health_check_crawler.py        # 健康检查
├── rollback_crawler.sh            # Linux/Mac回滚脚本
├── rollback_crawler.bat           # Windows回滚脚本
└── crawler_monitor.py             # 监控脚本

logs/
├── deployment_*.log               # 部署日志
├── rollback_*.log                 # 回滚日志
├── backend.log                    # 服务日志
└── crawler_*.log                  # 爬虫日志

backups/
├── backup_*.tar.gz                # 备份文件
└── latest_backup.txt              # 最新备份记录
```

## 环境变量

```bash
# API地址
export API_BASE_URL=http://localhost:8888

# 部署配置
export DEPLOYMENT_ENV=production
export ROLLBACK_ENABLED=true
export HEALTH_CHECK_TIMEOUT=60
```

## 最佳实践

1. **部署前**
   - 运行测试
   - 创建备份
   - 通知团队

2. **部署中**
   - 监控日志
   - 检查指标
   - 准备回滚

3. **部署后**
   - 健康检查
   - 功能验证
   - 监控告警

## 紧急联系

- 技术支持: support@autograph.ai
- 开发团队: dev@autograph.ai
- 紧急热线: emergency@autograph.ai

## 更多信息

详细文档: `docs/deployment/crawler-deployment-automation.md`
