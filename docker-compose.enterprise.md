# Autograph.ai 企业版 Docker 部署

## 快速开始

### 前置要求
- Docker 20.10+
- Docker Compose 2.0+
- 域名（可选，用于 HTTPS）

### 环境变量

创建 `.env` 文件：

```bash
# 数据库
POSTGRES_PASSWORD=your-secure-password

# JWT 密钥（生成：python -c "import secrets; print(secrets.token_urlsafe(32)"）
JWT_SECRET_KEY=your-jwt-secret

# Stripe（可选，用于支付）
STRIPE_SECRET_KEY=sk_live_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx
STRIPE_PRICE_PRO=price_xxx
STRIPE_PRICE_AGENCY=price_xxx

# Sentry（可选，用于监控）
SENTRY_DSN=https://xxx@sentry.io/xxx
```

### 启动

```bash
# 仅启动核心服务（使用 SQLite）
docker-compose up -d

# 启动完整服务（PostgreSQL + Redis）
POSTGRES_PASSWORD=secret docker-compose --profile with-db --profile with-redis up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

### 访问

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:3000 |
| 后端 API | http://localhost:8888 |
| API 文档 | http://localhost:8888/docs |

### HTTPS 配置

1. 获取 SSL 证书
2. 创建 `certs/` 目录并放入证书
3. 使用 `with-nginx` profile 启动

```bash
mkdir -p certs && cp your-cert.crt certs/fullchain.pem && cp your-cert.key certs/privkey.pem
docker-compose --profile with-nginx up -d
```
