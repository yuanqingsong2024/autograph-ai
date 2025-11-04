# Docker 部署文档

## 概述

本文档详细说明如何使用 Docker 和 Docker Compose 部署 Autograph.ai，包括开发环境和生产环境的配置。

## Docker 架构

```
┌─────────────────────────────────────────┐
│         Docker Compose 编排              │
├─────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐      │
│  │   Nginx     │  │  Frontend   │      │
│  │  (反向代理)  │  │  (静态文件)  │      │
│  └──────┬──────┘  └─────────────┘      │
│         │                               │
│  ┌──────▼──────┐  ┌─────────────┐      │
│  │   Backend   │──│ PostgreSQL  │      │
│  │  (FastAPI)  │  │  (数据库)    │      │
│  └─────────────┘  └─────────────┘      │
│                                         │
│  ┌─────────────┐  ┌─────────────┐      │
│  │    Redis    │  │   Volume    │      │
│  │   (缓存)     │  │  (持久化)    │      │
│  └─────────────┘  └─────────────┘      │
└─────────────────────────────────────────┘
```

## 系统要求

### 硬件要求
- **CPU**: 2 核及以上
- **内存**: 4GB 及以上（推荐 8GB）
- **磁盘**: 20GB 可用空间

### 软件要求
- **Docker**: 20.10+ 或更高版本
- **Docker Compose**: 2.0+ 或更高版本
- **操作系统**: Linux, macOS, Windows 10/11 (with WSL2)

## 安装 Docker

### Linux (Ubuntu/Debian)

```bash
# 更新包索引
sudo apt-get update

# 安装依赖
sudo apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release

# 添加 Docker 官方 GPG 密钥
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 添加 Docker 仓库
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker Engine
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 启动 Docker
sudo systemctl start docker
sudo systemctl enable docker

# 验证安装
sudo docker --version
sudo docker compose version

# 将当前用户添加到 docker 组（可选）
sudo usermod -aG docker $USER
newgrp docker
```

### macOS

```bash
# 下载并安装 Docker Desktop
# https://www.docker.com/products/docker-desktop

# 或使用 Homebrew
brew install --cask docker

# 启动 Docker Desktop
open /Applications/Docker.app

# 验证安装
docker --version
docker compose version
```

### Windows

```powershell
# 下载并安装 Docker Desktop
# https://www.docker.com/products/docker-desktop

# 确保启用 WSL2
wsl --install

# 验证安装
docker --version
docker compose version
```

## 项目结构

```
autograph-ai/
├── docker/
│   ├── backend/
│   │   └── Dockerfile
│   ├── frontend/
│   │   └── Dockerfile
│   └── nginx/
│       ├── Dockerfile
│       └── nginx.conf
├── docker-compose.yml
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── .dockerignore
└── .env.docker
```

## Dockerfile 配置

### 后端 Dockerfile

创建 `docker/backend/Dockerfile`：
```dockerfile
# 使用官方 Python 镜像
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY backend/requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY backend/ .

# 创建数据库目录
RUN mkdir -p /app/database

# 暴露端口
EXPOSE 8888

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8888/api/health')"

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8888"]
```

### 前端 Dockerfile

创建 `docker/frontend/Dockerfile`：
```dockerfile
# 构建阶段
FROM node:18-alpine AS builder

WORKDIR /app

# 复制依赖文件
COPY frontend/package*.json ./

# 安装依赖
RUN npm ci --production=false

# 复制源代码
COPY frontend/ .

# 构建生产版本
RUN npm run build

# 生产阶段
FROM nginx:alpine

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY docker/nginx/nginx.conf /etc/nginx/conf.d/default.conf

# 暴露端口
EXPOSE 80

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s \
    CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1

# 启动 Nginx
CMD ["nginx", "-g", "daemon off;"]
```

### Nginx 配置

创建 `docker/nginx/nginx.conf`：
```nginx
server {
    listen 80;
    server_name localhost;
    
    # 前端静态文件
    root /usr/share/nginx/html;
    index index.html;
    
    # Gzip 压缩
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/xml+rss application/json;
    
    # 前端路由（SPA）
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # API 代理
    location /api {
        proxy_pass http://backend:8888;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # 超时配置
        proxy_connect_timeout 120s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }
    
    # 静态资源缓存
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
        access_log off;
    }
}
```

## Docker Compose 配置

### 开发环境配置

创建 `docker-compose.dev.yml`：
```yaml
version: '3.8'

services:
  # 后端服务
  backend:
    build:
      context: .
      dockerfile: docker/backend/Dockerfile
    container_name: autograph-backend-dev
    ports:
      - "8888:8888"
    environment:
      - DATABASE_TYPE=postgresql
      - DATABASE_URL=postgresql://autograph_user:autograph_pass@db:5432/autograph
      - SECRET_KEY=dev-secret-key-change-in-production
      - CORS_ORIGINS=*
      - LOG_LEVEL=DEBUG
    volumes:
      - ./backend:/app
      - backend-data:/app/database
    depends_on:
      - db
    networks:
      - autograph-network
    restart: unless-stopped
    command: uvicorn main:app --host 0.0.0.0 --port 8888 --reload

  # 前端服务（开发模式）
  frontend:
    build:
      context: .
      dockerfile: docker/frontend/Dockerfile
      target: builder
    container_name: autograph-frontend-dev
    ports:
      - "5173:5173"
    environment:
      - VITE_API_BASE_URL=http://localhost:8888/api
    volumes:
      - ./frontend:/app
      - /app/node_modules
    networks:
      - autograph-network
    restart: unless-stopped
    command: npm run dev -- --host 0.0.0.0

  # PostgreSQL 数据库
  db:
    image: postgres:14-alpine
    container_name: autograph-db-dev
    environment:
      - POSTGRES_DB=autograph
      - POSTGRES_USER=autograph_user
      - POSTGRES_PASSWORD=autograph_pass
    volumes:
      - postgres-data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    networks:
      - autograph-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U autograph_user -d autograph"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis 缓存（可选）
  redis:
    image: redis:7-alpine
    container_name: autograph-redis-dev
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    networks:
      - autograph-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

volumes:
  postgres-data:
  backend-data:
  redis-data:

networks:
  autograph-network:
    driver: bridge
```

### 生产环境配置

创建 `docker-compose.prod.yml`：
```yaml
version: '3.8'

services:
  # Nginx 反向代理
  nginx:
    build:
      context: .
      dockerfile: docker/nginx/Dockerfile
    container_name: autograph-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./docker/nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
      - nginx-logs:/var/log/nginx
    depends_on:
      - backend
    networks:
      - autograph-network
    restart: always

  # 后端服务
  backend:
    build:
      context: .
      dockerfile: docker/backend/Dockerfile
    container_name: autograph-backend
    expose:
      - "8888"
    environment:
      - DATABASE_TYPE=postgresql
      - DATABASE_URL=postgresql://autograph_user:${DB_PASSWORD}@db:5432/autograph
      - SECRET_KEY=${SECRET_KEY}
      - CORS_ORIGINS=${CORS_ORIGINS}
      - LOG_LEVEL=WARNING
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
    volumes:
      - backend-data:/app/database
      - backend-logs:/app/logs
    depends_on:
      - db
      - redis
    networks:
      - autograph-network
    restart: always
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G

  # PostgreSQL 数据库
  db:
    image: postgres:14-alpine
    container_name: autograph-db
    environment:
      - POSTGRES_DB=autograph
      - POSTGRES_USER=autograph_user
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres-data:/var/lib/postgresql/data
      - ./backups:/backups
    networks:
      - autograph-network
    restart: always
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G

  # Redis 缓存
  redis:
    image: redis:7-alpine
    container_name: autograph-redis
    command: redis-server --appendonly yes --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis-data:/data
    networks:
      - autograph-network
    restart: always

volumes:
  postgres-data:
  backend-data:
  backend-logs:
  redis-data:
  nginx-logs:

networks:
  autograph-network:
    driver: bridge
```

### 简化配置

创建 `docker-compose.yml`（默认配置）：
```yaml
version: '3.8'

services:
  backend:
    build:
      context: .
      dockerfile: docker/backend/Dockerfile
    ports:
      - "8888:8888"
    environment:
      - DATABASE_TYPE=sqlite
      - DATABASE_URL=sqlite:///database/autograph_ai.db
    volumes:
      - ./backend:/app
      - backend-data:/app/database
    restart: unless-stopped

  frontend:
    build:
      context: .
      dockerfile: docker/frontend/Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  backend-data:
```

## 环境变量配置

创建 `.env.docker`：
```env
# 数据库配置
DB_PASSWORD=your-secure-database-password

# 应用配置
SECRET_KEY=your-very-secure-secret-key-change-this
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Redis 配置
REDIS_PASSWORD=your-redis-password

# AI 服务配置
OPENAI_API_KEY=sk-your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key

# 应用版本
APP_VERSION=1.0.0
```

## .dockerignore 配置

创建 `.dockerignore`：
```
# Git
.git
.gitignore
.gitattributes

# Docker
docker-compose*.yml
Dockerfile
.dockerignore

# 文档
*.md
docs/
README.md

# IDE
.vscode/
.idea/
*.swp
*.swo

# 前端
frontend/node_modules/
frontend/dist/
frontend/.env*

# 后端
backend/venv/
backend/__pycache__/
backend/*.pyc
backend/.pytest_cache/
backend/database/*.db

# 日志
*.log
logs/

# 临时文件
*.tmp
*.temp
.DS_Store
Thumbs.db
```

## 使用指南

### 开发环境

**启动服务**：
```bash
# 使用开发配置启动
docker compose -f docker-compose.dev.yml up -d

# 查看日志
docker compose -f docker-compose.dev.yml logs -f

# 查看特定服务日志
docker compose -f docker-compose.dev.yml logs -f backend
```

**停止服务**：
```bash
docker compose -f docker-compose.dev.yml down

# 同时删除数据卷
docker compose -f docker-compose.dev.yml down -v
```

**重启服务**：
```bash
docker compose -f docker-compose.dev.yml restart

# 重启特定服务
docker compose -f docker-compose.dev.yml restart backend
```

### 生产环境

**首次部署**：
```bash
# 1. 配置环境变量
cp .env.docker .env
nano .env  # 修改配置

# 2. 构建镜像
docker compose -f docker-compose.prod.yml build

# 3. 启动服务
docker compose -f docker-compose.prod.yml up -d

# 4. 查看状态
docker compose -f docker-compose.prod.yml ps

# 5. 查看日志
docker compose -f docker-compose.prod.yml logs -f
```

**更新部署**：
```bash
# 1. 拉取最新代码
git pull origin main

# 2. 重新构建镜像
docker compose -f docker-compose.prod.yml build

# 3. 重启服务
docker compose -f docker-compose.prod.yml up -d

# 4. 清理旧镜像
docker image prune -f
```

**扩展服务**：
```bash
# 扩展后端服务到 3 个实例
docker compose -f docker-compose.prod.yml up -d --scale backend=3
```

## 常用命令

### Docker 命令

```bash
# 查看运行中的容器
docker ps

# 查看所有容器
docker ps -a

# 查看镜像
docker images

# 进入容器
docker exec -it autograph-backend bash

# 查看容器日志
docker logs autograph-backend

# 查看容器资源使用
docker stats

# 清理未使用的资源
docker system prune -a
```

### Docker Compose 命令

```bash
# 启动服务
docker compose up -d

# 停止服务
docker compose down

# 重启服务
docker compose restart

# 查看服务状态
docker compose ps

# 查看服务日志
docker compose logs -f

# 构建镜像
docker compose build

# 拉取镜像
docker compose pull

# 执行命令
docker compose exec backend python manage.py migrate
```

## 数据管理

### 备份数据

**备份数据库**：
```bash
# PostgreSQL 备份
docker compose exec db pg_dump -U autograph_user autograph > backup_$(date +%Y%m%d).sql

# 或使用 docker cp
docker compose exec db pg_dump -U autograph_user autograph -F c -f /backups/backup.dump
docker cp autograph-db:/backups/backup.dump ./backups/
```

**备份数据卷**：
```bash
# 备份 PostgreSQL 数据卷
docker run --rm \
  -v autograph_postgres-data:/data \
  -v $(pwd)/backups:/backup \
  alpine tar czf /backup/postgres-data-$(date +%Y%m%d).tar.gz -C /data .
```

### 恢复数据

**恢复数据库**：
```bash
# 从 SQL 文件恢复
docker compose exec -T db psql -U autograph_user autograph < backup_20240101.sql

# 从 dump 文件恢复
docker cp ./backups/backup.dump autograph-db:/tmp/
docker compose exec db pg_restore -U autograph_user -d autograph -c /tmp/backup.dump
```

## 监控和日志

### 日志管理

**配置日志驱动**：
```yaml
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**查看日志**：
```bash
# 实时查看所有服务日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f backend

# 查看最近 100 行日志
docker compose logs --tail=100 backend

# 查看带时间戳的日志
docker compose logs -f --timestamps backend
```

### 健康检查

在 docker-compose.yml 中配置：
```yaml
services:
  backend:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8888/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

查看健康状态：
```bash
docker compose ps
docker inspect --format='{{.State.Health.Status}}' autograph-backend
```

## 性能优化

### 镜像优化

**多阶段构建**：
```dockerfile
# 构建阶段
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# 生产阶段
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
```

**减小镜像大小**：
- 使用 Alpine 基础镜像
- 清理不必要的文件
- 使用 .dockerignore
- 合并 RUN 命令

### 资源限制

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

### 网络优化

```yaml
networks:
  autograph-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.28.0.0/16
```

## 安全加固

### 使用非 root 用户

```dockerfile
# 创建非 root 用户
RUN addgroup -g 1001 appgroup && \
    adduser -D -u 1001 -G appgroup appuser

# 切换用户
USER appuser
```

### 扫描漏洞

```bash
# 使用 Trivy 扫描镜像
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image autograph-backend:latest
```

### 密钥管理

使用 Docker Secrets：
```yaml
services:
  backend:
    secrets:
      - db_password
      - secret_key

secrets:
  db_password:
    file: ./secrets/db_password.txt
  secret_key:
    file: ./secrets/secret_key.txt
```

## 故障排查

### 常见问题

**问题：容器无法启动**
```bash
# 查看容器日志
docker compose logs backend

# 查看容器详细信息
docker inspect autograph-backend

# 检查端口占用
netstat -tlnp | grep 8888
```

**问题：数据库连接失败**
```bash
# 检查数据库容器状态
docker compose ps db

# 测试数据库连接
docker compose exec backend python -c "from core.database import test_connection; test_connection()"

# 进入数据库容器
docker compose exec db psql -U autograph_user -d autograph
```

**问题：磁盘空间不足**
```bash
# 查看磁盘使用
docker system df

# 清理未使用的资源
docker system prune -a --volumes

# 清理特定资源
docker volume prune
docker image prune -a
```

## CI/CD 集成

### GitHub Actions 示例

创建 `.github/workflows/docker-build.yml`：
```yaml
name: Docker Build and Push

on:
  push:
    branches: [ main ]
    tags: [ 'v*' ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Login to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}
      
      - name: Build and push backend
        uses: docker/build-push-action@v4
        with:
          context: .
          file: docker/backend/Dockerfile
          push: true
          tags: |
            yourorg/autograph-backend:latest
            yourorg/autograph-backend:${{ github.sha }}
      
      - name: Build and push frontend
        uses: docker/build-push-action@v4
        with:
          context: .
          file: docker/frontend/Dockerfile
          push: true
          tags: |
            yourorg/autograph-frontend:latest
            yourorg/autograph-frontend:${{ github.sha }}
```

## 下一步

- 阅读 [生产环境部署](./production-deployment.md)
- 了解 [数据库部署](./database-deployment.md)
- 查看 [监控配置](../monitoring/backend-monitoring.md)
- 学习 [Kubernetes 部署](./kubernetes-deployment.md)（如果需要）

## 参考资源

- [Docker 官方文档](https://docs.docker.com/)
- [Docker Compose 文档](https://docs.docker.com/compose/)
- [Docker 最佳实践](https://docs.docker.com/develop/dev-best-practices/)
- [Docker 安全指南](https://docs.docker.com/engine/security/)
