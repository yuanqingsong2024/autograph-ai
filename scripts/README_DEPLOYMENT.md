# 爬虫部署脚本使用指南

本目录包含爬虫功能的自动化部署、回滚和健康检查脚本。

## 脚本列表

### 部署脚本

| 脚本 | 平台 | 用途 |
|------|------|------|
| `deploy_crawler.sh` | Linux/Mac | 自动化部署爬虫功能 |
| `deploy_crawler.bat` | Windows | 自动化部署爬虫功能 |

### 回滚脚本

| 脚本 | 平台 | 用途 |
|------|------|------|
| `rollback_crawler.sh` | Linux/Mac | 回滚到指定版本 |
| `rollback_crawler.bat` | Windows | 回滚到指定版本 |

### 健康检查脚本

| 脚本 | 平台 | 用途 |
|------|------|------|
| `health_check_crawler.py` | 跨平台 | 检查爬虫系统健康状态 |

## 快速开始

### 部署爬虫功能

**Linux/Mac:**
```bash
cd scripts
chmod +x deploy_crawler.sh
./deploy_crawler.sh
```

**Windows:**
```cmd
cd scripts
deploy_crawler.bat
```

### 回滚到最新备份

**Linux/Mac:**
```bash
./rollback_crawler.sh
```

**Windows:**
```cmd
rollback_crawler.bat
```

### 回滚到指定版本

**Linux/Mac:**
```bash
./rollback_crawler.sh crawler_20241116_143000
```

**Windows:**
```cmd
rollback_crawler.bat crawler_20241116_143000
```

### 列出所有备份

**Linux/Mac:**
```bash
./rollback_crawler.sh --list
```

**Windows:**
```cmd
rollback_crawler.bat -l
```

### 执行健康检查

```bash
python3 health_check_crawler.py
```

## 部署流程

### 1. 部署前准备

- ✅ 检查系统要求（Python 3.8+, pip）
- ✅ 确认依赖已安装
- ✅ 验证配置文件
- ✅ 备份当前数据

### 2. 执行部署

部署脚本会自动执行以下步骤：

1. **创建备份** - 备份关键文件到 `backups/` 目录
2. **检查依赖** - 验证所需 Python 包
3. **验证配置** - 检查 `.env` 配置文件
4. **部署模块** - 部署爬虫相关模块
5. **启动服务** - 启动后端服务
6. **健康检查** - 验证服务健康状态
7. **功能测试** - 测试爬虫功能
8. **生成报告** - 生成部署报告

### 3. 部署后验证

- ✅ 查看部署报告
- ✅ 执行健康检查
- ✅ 测试爬虫功能
- ✅ 监控系统指标

## 回滚流程

### 自动回滚

如果部署失败，脚本会自动触发回滚：

1. 停止服务
2. 恢复备份文件
3. 重启服务
4. 验证回滚结果

### 手动回滚

如果需要手动回滚：

1. **停止服务**
2. **选择备份版本**
3. **执行回滚脚本**
4. **验证回滚结果**

## 健康检查

### 检查项目

健康检查工具会检查以下项目：

1. **基础健康检查**
   - 系统状态
   - CPU/内存/磁盘使用率
   - 服务可用性

2. **爬虫健康检查**
   - 各平台健康状态
   - 成功率和响应时间
   - 问题和建议

3. **统计信息**
   - 平台数量
   - 状态分布
   - 活跃告警

4. **活跃告警**
   - 告警级别
   - 告警消息
   - 告警时间

5. **最近错误**
   - 错误数量
   - 错误详情
   - 错误趋势

### 退出代码

健康检查脚本的退出代码：

- `0` - 健康 (healthy)
- `1` - 降级 (degraded)
- `2` - 不健康 (unhealthy)
- `3` - 检查失败

可用于监控系统集成：

```bash
python3 health_check_crawler.py
if [ $? -eq 0 ]; then
    echo "系统健康"
else
    echo "系统异常，需要关注"
fi
```

## 日志和报告

### 日志位置

- 部署日志：`logs/deployment_*.log`
- 回滚日志：`logs/rollback_*.log`
- 服务日志：`logs/backend.log`
- 爬虫日志：`logs/crawler_*.log`

### 报告位置

- 部署报告：`logs/deployment_report_*.txt`
- 回滚报告：`logs/rollback_report_*.txt`

### 备份位置

- 备份目录：`backups/`
- 备份格式：`backup_crawler_YYYYMMDD_HHMMSS.tar.gz` (Linux/Mac)
- 备份格式：`backup_crawler_YYYYMMDD_HHMMSS.zip` (Windows)

## 配置选项

### 部署配置

在脚本中可以修改以下配置：

```bash
# 健康检查超时时间（秒）
HEALTH_CHECK_TIMEOUT=60

# 健康检查间隔（秒）
HEALTH_CHECK_INTERVAL=5

# 是否启用自动回滚
ROLLBACK_ENABLED=true
```

### 环境变量

可以通过环境变量覆盖默认配置：

```bash
# 设置 API 基础 URL
export API_BASE_URL=http://localhost:8888

# 执行健康检查
python3 health_check_crawler.py
```

## 故障排查

### 部署失败

1. **检查日志**
   ```bash
   tail -f logs/deployment_*.log
   ```

2. **验证依赖**
   ```bash
   pip list | grep -E "beautifulsoup4|lxml|aiohttp"
   ```

3. **检查端口**
   ```bash
   lsof -i :8888  # Linux/Mac
   netstat -ano | findstr :8888  # Windows
   ```

### 回滚失败

1. **检查备份**
   ```bash
   ls -la backups/
   ```

2. **手动恢复**
   ```bash
   tar -xzf backups/backup_*.tar.gz -C .
   ```

3. **重启服务**
   ```bash
   cd backend
   python main.py
   ```

### 健康检查失败

1. **检查服务状态**
   ```bash
   ps aux | grep python
   ```

2. **测试 API**
   ```bash
   curl http://localhost:8888/api/monitoring/health
   ```

3. **查看错误日志**
   ```bash
   tail -f logs/backend.log | grep -i error
   ```

## 最佳实践

### 部署前

1. ✅ 在测试环境验证
2. ✅ 备份当前配置
3. ✅ 通知相关人员
4. ✅ 选择低峰时段

### 部署中

1. ✅ 监控部署日志
2. ✅ 注意错误信息
3. ✅ 验证每个步骤
4. ✅ 准备回滚方案

### 部署后

1. ✅ 执行健康检查
2. ✅ 测试关键功能
3. ✅ 监控系统指标
4. ✅ 保留部署报告

### 定期维护

1. **清理旧备份**（保留最近7天）
   ```bash
   find backups/ -name "backup_*.tar.gz" -mtime +7 -delete
   ```

2. **清理旧日志**（保留最近30天）
   ```bash
   find logs/ -name "*.log" -mtime +30 -delete
   ```

3. **定期健康检查**
   ```bash
   # 添加到 crontab
   0 */6 * * * /path/to/scripts/health_check_crawler.py
   ```

## 监控集成

### Cron 定时任务

```bash
# 每6小时执行一次健康检查
0 */6 * * * cd /path/to/project && python3 scripts/health_check_crawler.py >> logs/health_check.log 2>&1

# 每天凌晨清理旧日志
0 0 * * * find /path/to/project/logs -name "*.log" -mtime +30 -delete
```

### 告警通知

可以将健康检查结果发送到监控系统：

```bash
#!/bin/bash
python3 health_check_crawler.py
EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
    # 发送告警通知
    curl -X POST https://your-alert-system.com/api/alert \
        -H "Content-Type: application/json" \
        -d '{"message": "爬虫系统健康检查失败", "level": "error"}'
fi
```

## 安全建议

1. **限制脚本权限**
   ```bash
   chmod 750 deploy_crawler.sh
   chmod 750 rollback_crawler.sh
   ```

2. **保护备份文件**
   ```bash
   chmod 600 backups/*.tar.gz
   ```

3. **加密敏感配置**
   - 不要在脚本中硬编码密钥
   - 使用环境变量或密钥管理系统

4. **审计日志**
   - 定期检查部署和回滚日志
   - 监控异常操作

## 相关文档

- [爬虫部署指南](../docs/deployment/crawler-deployment-guide.md)
- [爬虫用户指南](../docs/guides/crawler-user-guide.md)
- [爬虫开发者指南](../docs/guides/crawler-developer-guide.md)
- [合规性指南](../docs/guides/crawler-compliance-guide.md)

## 获取帮助

如果遇到问题：

1. 查看日志文件
2. 阅读相关文档
3. 执行健康检查
4. 联系技术支持

---

**注意**：在生产环境部署前，请务必在测试环境充分验证！
