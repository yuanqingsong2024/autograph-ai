# 生产环境部署检查清单

本文档提供详细的部署前后检查清单，确保系统安全、稳定地部署到生产环境。

## 部署前检查清单

### 1. 环境配置

- [ ] 已从 `.env.production.example` 复制并配置 `.env.production` 文件
- [ ] 已生成强随机密钥（SECRET_KEY, JWT_SECRET_KEY, ENCRYPTION_MASTER_KEY）
- [ ] DEBUG 模式已设置为 `false`
- [ ] LOG_LEVEL 已设置为 `INFO` 或更高级别
- [ ] 已配置正确的数据库连接字符串
- [ ] 已配置 Redis 连接信息（如果使用）
- [ ] 已配置 CORS 允许的域名列表

### 2. API密钥配置

- [ ] 已配置聚合数据API密钥（JUHE_API_KEY）
- [ ] 已配置 Jina Reader API密钥（JINA_READER_API_KEY）
- [ ] 已配置 Dify API密钥和Agent ID（DIFY_API_KEY, DIFY_AGENT_ID）
- [ ] 已配置至少一个AI模型API密钥
- [ ] 已验证所有API密钥的有效性
- [ ] 已设置API密钥的使用权限和配额

### 3. 成本控制配置

- [ ] 已设置月度成本预算（MAX_MONTHLY_COST）
- [ ] 已设置成本告警阈值（COST_ALERT_THRESHOLD）
- [ ] 已设置单日最大采集次数（MAX_DAILY_COLLECTIONS）
- [ ] 已设置API调用速率限制（API_RATE_LIMIT_PER_MINUTE）
- [ ] 已配置告警通知方式（邮件或Webhook）

### 4. 数据库准备

- [ ] 数据库已创建
- [ ] 数据库用户已创建并授权
- [ ] 数据库连接已测试成功
- [ ] 数据库迁移脚本已准备
- [ ] 数据库备份策略已制定

### 5. 安全配置

- [ ] 所有密钥使用强随机字符串
- [ ] `.env` 文件已添加到 `.gitignore`
- [ ] 数据库密码符合强密码要求
- [ ] API密钥已加密存储
- [ ] HTTPS 已配置（生产环境必需）
- [ ] 防火墙规则已配置
- [ ] 只开放必要的端口

### 6. 日志和监控

- [ ] 日志目录已创建（logs/）
- [ ] 日志目录有写权限
- [ ] 日志轮转已配置
- [ ] 监控系统已启用
- [ ] 告警通知已配置并测试

### 7. 备份配置

- [ ] 备份目录已创建（backups/）
- [ ] 备份目录有写权限
- [ ] 自动备份已配置
- [ ] 备份保留策略已设置
- [ ] 备份恢复流程已测试

### 8. 依赖安装

- [ ] Python 版本符合要求（3.8+）
- [ ] 所有依赖包已安装（requirements.txt）
- [ ] 系统依赖已安装（PostgreSQL客户端等）
- [ ] 虚拟环境已创建并激活

### 9. 性能优化

- [ ] 数据库连接池已配置
- [ ] Redis 缓存已启用（如果适用）
- [ ] 静态资源已优化
- [ ] 工作线程数已配置

### 10. 文档准备

- [ ] 部署文档已准备
- [ ] 运维手册已准备
- [ ] 故障排查指南已准备
- [ ] API文档已更新

## 部署步骤

### 1. 环境准备

```bash
# 克隆代码
git clone <repository-url>
cd autograph-ai

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r backend/requirements.txt
```

### 2. 配置环境

```bash
# 运行配置向导
bash scripts/setup_production.sh  # Linux/Mac
# 或
scripts\setup_production.bat  # Windows

# 手动编辑配置文件
nano backend/.env
```

### 3. 验证配置

```bash
# 运行配置验证脚本
python scripts/verify_config.py
```

### 4. 初始化数据库

```bash
# 运行数据库迁移
python scripts/init_database.py
```

### 5. 启动应用

```bash
# 开发模式
cd backend
python main.py

# 生产模式（使用 gunicorn）
gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.main:app --bind 0.0.0.0:8888
```

## 部署后验证清单

### 1. 基础功能验证

- [ ] 应用启动成功，无错误日志
- [ ] 健康检查接口正常（GET /api/monitoring/health）
- [ ] 系统信息接口正常（GET /api/monitoring/system-info）
- [ ] 数据库连接正常
- [ ] Redis 连接正常（如果启用）

### 2. API功能验证

- [ ] 用户认证功能正常
- [ ] 数据采集功能正常
- [ ] AI生成功能正常
- [ ] 内容发布功能正常
- [ ] 文件上传功能正常

### 3. 数据采集验证

- [ ] 聚合数据API调用成功
- [ ] Jina Reader API调用成功
- [ ] Dify智能体调用成功
- [ ] 采集数据格式正确
- [ ] 数据保存到数据库成功

### 4. 监控验证

- [ ] 监控指标正常收集（GET /api/monitoring/metrics）
- [ ] 成本统计正常（GET /api/monitoring/cost-summary）
- [ ] 告警功能正常（GET /api/monitoring/alerts）
- [ ] 日志正常输出到文件
- [ ] 日志轮转正常工作

### 5. 成本控制验证

- [ ] 成本追踪正常工作
- [ ] 成本告警正常触发
- [ ] 告警通知正常发送
- [ ] 成本报告正常生成

### 6. 性能验证

- [ ] API响应时间正常（< 2秒）
- [ ] 并发请求处理正常
- [ ] 内存使用正常（< 80%）
- [ ] CPU使用正常（< 80%）
- [ ] 数据库查询性能正常

### 7. 安全验证

- [ ] HTTPS 正常工作
- [ ] CORS 配置正确
- [ ] API密钥加密存储
- [ ] 敏感信息不在日志中
- [ ] 未授权访问被拒绝

### 8. 备份验证

- [ ] 自动备份正常执行
- [ ] 备份文件正常生成
- [ ] 备份恢复流程正常
- [ ] 备份文件可访问

## 监控指标

### 关键指标

1. **系统健康**
   - CPU使用率 < 80%
   - 内存使用率 < 80%
   - 磁盘使用率 < 80%

2. **API性能**
   - 平均响应时间 < 2秒
   - 成功率 > 99%
   - 错误率 < 1%

3. **成本控制**
   - 月度成本 < 预算
   - 日均成本稳定
   - 无异常成本峰值

4. **数据采集**
   - 采集成功率 > 95%
   - 数据质量合格率 > 90%
   - API调用成功率 > 95%

## 常见问题处理

### 应用无法启动

1. 检查日志文件：`tail -f logs/autograph.log`
2. 验证配置：`python scripts/verify_config.py`
3. 检查端口占用：`lsof -i :8888`
4. 检查数据库连接

### API调用失败

1. 检查API密钥配置
2. 验证API密钥有效性
3. 检查网络连接
4. 查看错误日志

### 成本异常

1. 检查成本统计报告
2. 分析API调用日志
3. 检查是否有异常调用
4. 调整成本控制策略

### 性能问题

1. 检查系统资源使用
2. 分析慢查询日志
3. 检查数据库索引
4. 优化API调用策略

## 回滚计划

如果部署出现严重问题，按以下步骤回滚：

1. 停止应用服务
2. 恢复数据库备份
3. 切换到上一个稳定版本
4. 重启应用服务
5. 验证功能正常
6. 通知相关人员

## 联系方式

- 技术支持：[技术支持邮箱]
- 紧急联系：[紧急联系电话]
- 文档地址：[文档链接]

## 更新记录

| 日期 | 版本 | 更新内容 | 更新人 |
|------|------|----------|--------|
| 2024-01-01 | 1.0 | 初始版本 | - |
