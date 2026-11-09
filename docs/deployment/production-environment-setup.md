# 生产环境配置指南

本文档详细说明如何配置Autograph.ai系统的生产环境。

## 目录

1. [环境变量配置](#环境变量配置)
2. [API密钥配置](#api密钥配置)
3. [成本告警配置](#成本告警配置)
4. [安全配置](#安全配置)
5. [性能优化](#性能优化)
6. [部署检查清单](#部署检查清单)

## 环境变量配置

### 1. 复制生产环境配置文件

```bash
# 复制生产环境配置模板（源文件是入库的去敏模板 .example；
# backend/.env.production 已解除 git 跟踪，仓库里不存在该文件）
cp backend/.env.production.example backend/.env

# 或者从示例文件开始
cp .env.example .env
```

### 2. 必需的环境变量

以下环境变量必须在生产环境中配置：

#### 数据库配置

```bash
# 使用PostgreSQL（推荐）
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://username:password@host:5432/autograph
```

#### Redis配置

```bash
REDIS_ENABLE=true
REDIS_HOST=your_redis_host
REDIS_PORT=6379
REDIS_PASSWORD=your_strong_password
```

#### 安全密钥

```bash
# 生成强随机密钥
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET_KEY=$(openssl rand -hex 32)
ENCRYPTION_MASTER_KEY=$(openssl rand -hex 32)
```

#### 应用配置

```bash
# 生产环境必须关闭调试模式
DEBUG=false
LOG_LEVEL=INFO
```

## API密钥配置

### 1. 数据采集API

#### 聚合数据API（JuheAPI）

1. 访问 [聚合数据官网](https://www.juhe.cn/)
2. 注册账号并申请以下API：
   - 微博热搜API
   - 知乎热榜API
   - 百度热搜API
3. 配置环境变量：

```bash
JUHE_API_KEY=your_actual_api_key
JUHE_API_ENABLED=true
```

#### Jina Reader API

1. 访问 [Jina AI官网](https://jina.ai/reader)
2. 注册账号并获取API密钥
3. 配置环境变量：

```bash
JINA_READER_API_KEY=your_actual_api_key
JINA_READER_ENABLED=true
```

#### Dify AI平台

1. 访问 [Dify官网](https://dify.ai/)
2. 创建智能体并获取API密钥和Agent ID
3. 配置环境变量：

```bash
DIFY_API_KEY=your_actual_api_key
DIFY_AGENT_ID=your_agent_id
DIFY_API_BASE_URL=https://api.dify.ai/v1
DIFY_ENABLED=true
```

### 2. AI模型API

根据需要配置以下AI模型API：

```bash
# 通义千问（推荐）
DASHSCOPE_API_KEY=your_dashscope_api_key
DEFAULT_AI_MODEL=qwen

# 文心一言
WENXIN_API_KEY=your_wenxin_api_key
WENXIN_SECRET_KEY=your_wenxin_secret_key

# 智谱AI
ZHIPU_API_KEY=your_zhipu_api_key

# OpenAI（备用）
OPENAI_API_KEY=your_openai_api_key
```

## 成本告警配置

### 1. 设置成本预算

```bash
# 月度成本预算（单位：元）
MAX_MONTHLY_COST=500.00

# 成本告警阈值（80%时触发告警）
COST_ALERT_THRESHOLD=80.00
```

### 2. 设置调用限制

```bash
# 单日最大采集次数
MAX_DAILY_COLLECTIONS=5000

# API调用速率限制（次/分钟）
API_RATE_LIMIT_PER_MINUTE=60
```

### 3. 配置告警通知

#### 邮件告警

```bash
ALERT_EMAIL_ENABLED=true
ALERT_EMAIL_SMTP_HOST=smtp.example.com
ALERT_EMAIL_SMTP_PORT=587
ALERT_EMAIL_USERNAME=your_email@example.com
ALERT_EMAIL_PASSWORD=your_email_password
ALERT_EMAIL_FROM=alerts@your-domain.com
ALERT_EMAIL_TO=admin@your-domain.com
```

#### Webhook告警

```bash
ALERT_WEBHOOK_ENABLED=true
ALERT_WEBHOOK_URL=https://your-webhook-url.com/alerts
```

## 安全配置

### 1. 密钥管理

- **永远不要**将生产环境的`.env`文件提交到版本控制系统
- 使用强随机字符串作为密钥
- 定期轮换API密钥和安全密钥
- 使用环境变量或密钥管理服务存储敏感信息

### 2. 数据库安全

```bash
# 使用强密码
DATABASE_URL=postgresql://user:strong_password@host:5432/db

# 限制数据库访问IP
# 在PostgreSQL配置中设置pg_hba.conf
```

### 3. CORS配置

```bash
# 只允许生产域名
CORS_ORIGINS=https://your-domain.com,https://www.your-domain.com
```

### 4. HTTPS配置

生产环境必须使用HTTPS：

```bash
# MinIO使用HTTPS
MINIO_SECURE=true

# OAuth回调使用HTTPS
REDIRECT_URI=https://your-domain.com/api/auth/callback
```

## 性能优化

### 1. 数据库连接池

```bash
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
```

### 2. 工作线程配置

```bash
MAX_WORKERS=4
REQUEST_TIMEOUT=30
```

### 3. Redis缓存

```bash
REDIS_ENABLE=true
REDIS_DB=0
```

### 4. 日志配置

```bash
# 生产环境使用INFO级别
LOG_LEVEL=INFO

# 启用日志文件
LOG_FILE_ENABLED=true
LOG_FILE_PATH=./logs/autograph.log
LOG_FILE_MAX_SIZE=100
LOG_FILE_BACKUP_COUNT=10
```

## 部署检查清单

### 部署前检查

- [ ] 所有必需的环境变量已配置
- [ ] API密钥已验证可用
- [ ] 数据库连接已测试
- [ ] Redis连接已测试
- [ ] 成本告警阈值已设置
- [ ] 日志目录已创建并有写权限
- [ ] 备份目录已创建并有写权限
- [ ] DEBUG模式已关闭
- [ ] HTTPS已配置
- [ ] CORS已正确配置

### 部署后验证

- [ ] 应用启动成功
- [ ] 数据库连接正常
- [ ] Redis连接正常
- [ ] API端点响应正常
- [ ] 数据采集功能正常
- [ ] 成本监控正常工作
- [ ] 日志正常输出
- [ ] 告警通知正常发送

### 监控检查

- [ ] API调用监控已启用
- [ ] 成本监控已启用
- [ ] 错误日志收集正常
- [ ] 性能指标收集正常

## 常见问题

### Q: 如何生成强随机密钥？

```bash
# Linux/Mac
openssl rand -hex 32

# Python
python -c "import secrets; print(secrets.token_hex(32))"
```

### Q: 如何验证API密钥是否有效？

访问系统设置页面，在API配置区域输入密钥后点击"验证"按钮。

### Q: 成本超出预算怎么办？

1. 检查成本统计报告，分析哪个API消耗最多
2. 调整采集策略，减少高成本API的使用
3. 增加预算或暂停部分采集功能
4. 考虑使用更经济的采集方式

### Q: 如何查看日志？

```bash
# 查看实时日志
tail -f logs/autograph.log

# 查看错误日志
grep ERROR logs/autograph.log

# 查看成本相关日志
grep "cost" logs/autograph.log
```

## 技术支持

如有问题，请参考：
- [系统架构文档](../architecture/system-design.md)
- [API文档](../api/README.md)
- [故障排查指南](./troubleshooting.md)
