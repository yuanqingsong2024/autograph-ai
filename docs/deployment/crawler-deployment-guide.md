# 爬虫功能部署指南

本文档提供 Autograph.ai 爬虫功能的完整部署指南，包括部署步骤、健康检查和回滚机制。

## 目录

- [部署前准备](#部署前准备)
- [部署步骤](#部署步骤)
- [健康检查](#健康检查)
- [回滚机制](#回滚机制)
- [监控和维护](#监控和维护)
- [故障排查](#故障排查)

## 部署前准备

### 系统要求

- Python 3.8+
- pip 包管理器
- 至少 2GB 可用内存
- 至少 1GB 可用磁盘空间

### 依赖检查

确保以下 Python 包已安装：

```bash
pip install beautifulsoup4 lxml aiohttp fastapi uvicorn
```

### 配置检查

1. 检查 `.env` 文件是否存在
2. 确认爬虫相关配置项：

```env
# 爬虫配置
CRAWLER_ENABLED=true
CRAWLER_RATE_LIMIT=10
CRAWLER_TIMEOUT=30
CRAWLER_RETRY_TIMES=3
CRAWLER_CACHE_TTL=300
```

## 部署步骤

### Linux/Mac 部署

1. **执行部署脚本**

```bash
cd scripts
chmod +x deploy_crawler.sh
./deploy_crawler.sh
```

2. **查看部署日志**

```bash
tail -f ../logs/deployment_*.log
```

3. **验证部署**

部署脚本会自动执行以下步骤：
- 创建备份
- 检查依赖
- 验证配置
- 部署爬虫模块
- 启动服务
- 执行健康检查
- 运行功能测试
- 生成部署报告

### Windows 部署

1. **执行部署脚本**

```cmd
cd scripts
deploy_crawler.bat
```

2. **查看部署日志**

```cmd
type ..\logs\deployment_*.log
```

### 部署输出

成功部署后，您将看到：

```
==========================================
部署完成！
==========================================

服务地址: http://localhost:8888
健康检查: http://localhost:8888/api/monitoring/health
爬虫监控: http://localhost:8888/api/crawler-monitoring/statistics

日志文件: /path/to/logs/deployment_*.log
部署报告: /path/to/logs/deployment_report_*.txt
```

## 健康检查

### 自动健康检查

部署脚本会自动执行健康检查，包括：

1. **基础健康检查**
   - 检查服务是否启动
   - 验证 API 响应
   - 检查系统资源

2. **爬虫健康检查**
   - 验证爬虫模块加载
   - 检查监控接口
   - 测试统计功能

### 手动健康检查

使用健康检查工具：

```bash
# Linux/Mac
python3 scripts/health_check_crawler.py

# Windows
python scripts\health_check_crawler.py
```

健康检查工具会检查：
- 基础系统健康
- 爬虫健康状态
- 统计信息
- 活跃告警
- 最近错误

### 健康检查 API

您也可以通过 API 进行健康检查：

```bash
# 基础健康检查
curl http://localhost:8888/api/monitoring/health

# 爬虫健康检查
curl http://localhost:8888/api/crawler-monitoring/health

# 爬虫统计信息
curl http://localhost:8888/api/crawler-monitoring/statistics
```

## 回滚机制

### 自动回滚

如果部署过程中出现错误，脚本会自动触发回滚：

1. 停止服务
2. 恢复备份文件
3. 重启服务
4. 验证回滚结果

### 手动回滚

#### 回滚到最新备份

```bash
# Linux/Mac
./scripts/rollback_crawler.sh

# Windows
scripts\rollback_crawler.bat
```

#### 回滚到指定版本

```bash
# Linux/Mac
./scripts/rollback_crawler.sh crawler_20241116_143000

# Windows
scripts\rollback_crawler.bat crawler_20241116_143000
```

#### 列出所有备份

```bash
# Linux/Mac
./scripts/rollback_crawler.sh --list

# Windows
scripts\rollback_crawler.bat -l
```

### 回滚验证

回滚完成后，脚本会：
1. 验证服务启动
2. 执行健康检查
3. 生成回滚报告

## 监控和维护

### 日常监控

1. **查看爬虫统计**

访问监控面板：
```
http://localhost:8888/api/crawler-monitoring/statistics
```

2. **查看活跃告警**

```bash
curl http://localhost:8888/api/crawler-monitoring/alerts/active
```

3. **查看最近错误**

```bash
curl "http://localhost:8888/api/crawler-monitoring/logs/recent-errors?hours=24&limit=50"
```

### 定期维护

1. **清理旧备份**

```bash
# 保留最近7天的备份
find backups/ -name "backup_*.tar.gz" -mtime +7 -delete
```

2. **清理旧日志**

```bash
# 保留最近30天的日志
find logs/ -name "*.log" -mtime +30 -delete
```

3. **重置监控指标**

```bash
curl -X POST http://localhost:8888/api/crawler-monitoring/reset
```

### 性能监控

监控以下指标：
- 成功率 (应 > 80%)
- 平均响应时间 (应 < 5秒)
- 内存使用 (应 < 100MB)
- CPU使用率 (应 < 50%)

## 故障排查

### 常见问题

#### 1. 部署失败：依赖缺失

**症状**：部署脚本报告缺少 Python 包

**解决方案**：
```bash
pip install -r backend/requirements.txt
```

#### 2. 健康检查超时

**症状**：健康检查一直等待，最终超时

**解决方案**：
1. 检查服务是否启动：`ps aux | grep python`
2. 查看服务日志：`tail -f logs/backend.log`
3. 检查端口占用：`lsof -i :8888`

#### 3. 爬虫功能不可用

**症状**：爬虫接口返回错误

**解决方案**：
1. 检查爬虫模块是否存在：
   ```bash
   ls -la backend/services/crawlers/
   ```
2. 验证模块导入：
   ```bash
   cd backend
   python -c "from services.crawlers.base_crawler_adapter import BaseCrawlerAdapter"
   ```
3. 查看错误日志：
   ```bash
   tail -f logs/backend.log | grep -i error
   ```

#### 4. 回滚失败

**症状**：回滚脚本报告备份不存在

**解决方案**：
1. 列出所有备份：
   ```bash
   ls -la backups/
   ```
2. 手动恢复备份：
   ```bash
   tar -xzf backups/backup_*.tar.gz -C .
   ```
3. 重启服务：
   ```bash
   cd backend
   python main.py
   ```

### 日志位置

- 部署日志：`logs/deployment_*.log`
- 回滚日志：`logs/rollback_*.log`
- 服务日志：`logs/backend.log`
- 爬虫日志：`logs/crawler_*.log`

### 获取支持

如果遇到无法解决的问题：

1. 收集以下信息：
   - 部署日志
   - 服务日志
   - 错误截图
   - 系统信息

2. 查看文档：
   - [爬虫用户指南](../guides/crawler-user-guide.md)
   - [爬虫开发者指南](../guides/crawler-developer-guide.md)
   - [合规性指南](../guides/crawler-compliance-guide.md)

3. 联系技术支持

## 最佳实践

### 部署前

1. ✅ 在测试环境先验证
2. ✅ 备份当前配置和数据
3. ✅ 通知相关人员
4. ✅ 选择低峰时段部署

### 部署中

1. ✅ 监控部署日志
2. ✅ 注意错误和警告信息
3. ✅ 验证每个步骤的输出
4. ✅ 准备好回滚方案

### 部署后

1. ✅ 执行完整的健康检查
2. ✅ 测试关键功能
3. ✅ 监控系统指标
4. ✅ 保留部署报告

### 灰度发布

建议采用灰度发布策略：

1. **第一阶段**：启用单个平台（如微博）
   ```bash
   # 在前端配置界面只启用微博爬虫
   ```

2. **第二阶段**：监控24小时，确认稳定

3. **第三阶段**：逐步启用其他平台

4. **第四阶段**：全量发布

## 安全注意事项

1. **备份管理**
   - 定期清理旧备份
   - 加密敏感配置
   - 限制备份访问权限

2. **日志管理**
   - 不记录敏感信息
   - 定期轮转日志
   - 限制日志访问权限

3. **访问控制**
   - 限制部署脚本执行权限
   - 使用防火墙保护监控接口
   - 定期审计访问日志

## 总结

本指南提供了爬虫功能的完整部署流程，包括：

- ✅ 自动化部署脚本
- ✅ 完整的健康检查
- ✅ 可靠的回滚机制
- ✅ 详细的监控指南
- ✅ 故障排查方案

遵循本指南可以确保爬虫功能的安全、稳定部署。
