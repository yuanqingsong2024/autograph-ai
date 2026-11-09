# 部署和运维指南

## 概述

本指南涵盖 Autograph.ai 的部署配置，包括 Docker 部署、MinIO 对象存储、RSSHub 集成和生产环境配置。

## 部署架构

```
                    ┌─────────────────┐
                    │   Nginx 反向代理  │
                    │   (端口 80/443)  │
                    └─────────────────┘
                            │
            ┌───────────────┴───────────────┐
            ↓                               ↓
    ┌─────────────┐                 ┌─────────────┐
    │  前端静态文件  │                 │  后端 API   │
    │  (Nginx)    │                 │  (Uvicorn)  │
    │  :80/dist   │                 │  :8888      │
    └─────────────┘                 └─────────────┘
                                            │
            ┌───────────────┬───────────────┼───────────────┐
            ↓               ↓               ↓               ↓
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ PostgreSQL  │ │   Redis     │ │   MinIO     │ │   RSSHub    │
    │  :5432      │ │   :6379     │ │   :9000     │ │   :1200     │
    └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
```

## Docker 部署

### docker-compose.yml

```yaml
# docker-compose.yml
version: '3.8'

services:
  # 后端服务
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8888:8888"
    environment:
      - DATABASE_TYPE=postgresql
      - DATABASE_URL=postgresql://autograph:password@db:5432/autograph
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - MINIO_ENDPOINT=minio:9000
    depends_on:
      - db
      - redis
    volumes:
      - ./backend:/app
      - ./logs:/app/logs
    restart: unless-stopped

  # 前端服务
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

  # PostgreSQL 数据库
  db:
    image: postgres:14-alpine
    environment:
      - POSTGRES_DB=autograph
      - POSTGRES_USER=autograph
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped

  # Redis 缓存
  redis:
    image: redis:7-alpine
    command: redis-server --requirepass your_redis_password
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

### 后端 Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8888

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8888"]
```

### 前端 Dockerfile

```dockerfile
# frontend/Dockerfile
FROM node:18-alpine as builder

WORKDIR /app

# 安装依赖
COPY package*.json ./
RUN npm ci

# 构建
COPY . .
RUN npm run build

# 生产镜像
FROM nginx:alpine

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

### 启动命令

```bash
# 构建并启动所有服务
docker-compose up -d --build

# 查看日志
docker-compose logs -f backend

# 停止服务
docker-compose down

# 重启单个服务
docker-compose restart backend
```

## MinIO 对象存储

### MinIO Docker 配置

```yaml
# docker-compose.minio.yml
version: '3.8'

services:
  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    ports:
      - "9000:9000"   # API 端口
      - "9001:9001"   # 控制台端口
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin123
    volumes:
      - minio_data:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3
    restart: unless-stopped

volumes:
  minio_data:
```

### MinIO 环境变量

```env
# MinIO 配置
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123
MINIO_BUCKET=autograph
MINIO_SECURE=false  # 生产环境设为 true
```

### MinIO 存储服务

```python
# backend/services/storage/minio_storage.py

from minio import Minio
from minio.error import S3Error

class MinIOStorage:
    def __init__(self):
        self.client = Minio(
            os.getenv("MINIO_ENDPOINT"),
            access_key=os.getenv("MINIO_ACCESS_KEY"),
            secret_key=os.getenv("MINIO_SECRET_KEY"),
            secure=os.getenv("MINIO_SECURE", "false").lower() == "true"
        )
        self.bucket = os.getenv("MINIO_BUCKET", "autograph")
        self._ensure_bucket()
    
    def _ensure_bucket(self):
        """确保存储桶存在"""
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)
    
    async def upload_file(self, file_path: str, object_name: str) -> str:
        """上传文件"""
        self.client.fput_object(self.bucket, object_name, file_path)
        return f"{self.bucket}/{object_name}"
    
    async def get_file_url(self, object_name: str, expires: int = 3600) -> str:
        """获取文件访问 URL"""
        return self.client.presigned_get_object(
            self.bucket, 
            object_name, 
            expires=timedelta(seconds=expires)
        )
    
    async def delete_file(self, object_name: str):
        """删除文件"""
        self.client.remove_object(self.bucket, object_name)
```

### 存储降级策略

```python
# backend/services/storage/storage_manager.py

class StorageManager:
    def __init__(self):
        self.minio = MinIOStorage() if self._minio_available() else None
        self.local = LocalStorage()
    
    def _minio_available(self) -> bool:
        """检查 MinIO 是否可用"""
        try:
            return bool(os.getenv("MINIO_ENDPOINT"))
        except:
            return False
    
    async def upload(self, file_path: str, object_name: str) -> str:
        """上传文件（带降级）"""
        if self.minio:
            try:
                return await self.minio.upload_file(file_path, object_name)
            except Exception as e:
                logger.warning(f"MinIO 上传失败，降级到本地存储: {e}")
        
        return await self.local.upload_file(file_path, object_name)
```

## RSSHub 部署

### RSSHub Docker 配置

```yaml
# 添加到 docker-compose.yml
services:
  rsshub:
    image: diygod/rsshub:latest
    ports:
      - "1200:1200"
    environment:
      - NODE_ENV=production
      - CACHE_TYPE=redis
      - REDIS_URL=redis://redis:6379/
      - ACCESS_KEY=your_access_key  # 可选，访问密钥
    depends_on:
      - redis
    restart: unless-stopped
```

### RSSHub 环境变量

```env
# RSSHub 配置
RSSHUB_BASE_URL=http://localhost:1200
RSSHUB_ACCESS_KEY=your_access_key  # 可选
RSSHUB_TIMEOUT=30
RSSHUB_ENABLED=true
```

### RSSHub 使用示例

```python
# 获取微博热搜
GET http://localhost:1200/weibo/search/hot

# 获取知乎热榜
GET http://localhost:1200/zhihu/hotlist

# 获取抖音热点
GET http://localhost:1200/douyin/trending
```

## 生产环境配置

### Nginx 配置

```nginx
# /etc/nginx/conf.d/autograph.conf

upstream backend {
    server 127.0.0.1:8888;
}

server {
    listen 80;
    server_name your-domain.com;
    
    # 重定向到 HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    # SSL 证书
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    
    # SSL 配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
    ssl_prefer_server_ciphers off;
    
    # 前端静态文件
    location / {
        root /var/www/autograph/dist;
        try_files $uri $uri/ /index.html;
        
        # 缓存静态资源
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
    
    # API 代理
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # MinIO 代理（可选）
    location /storage {
        proxy_pass http://127.0.0.1:9000;
        proxy_set_header Host $host;
    }
    
    # 安全头
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
}
```

### 生产环境变量

```env
# backend/.env.production.example（入库的去敏模板来源）
# 部署时：cp backend/.env.production.example backend/.env 后再填入真实值

# 数据库
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://autograph:secure_password@db-host:5432/autograph

# Redis
REDIS_ENABLE=true
REDIS_HOST=redis-host
REDIS_PORT=6379
REDIS_PASSWORD=secure_redis_password

# 安全
SECRET_KEY=your-very-secure-secret-key-here
DEBUG=false
LOG_LEVEL=WARNING

# MinIO
MINIO_ENDPOINT=minio-host:9000
MINIO_ACCESS_KEY=your_access_key
MINIO_SECRET_KEY=your_secret_key
MINIO_SECURE=true

# AI 模型
DASHSCOPE_API_KEY=your_production_api_key
DEFAULT_AI_MODEL=qwen

# 成本控制
MAX_MONTHLY_COST=500.00
COST_ALERT_THRESHOLD=80.00
```

### Systemd 服务

```ini
# /etc/systemd/system/autograph-backend.service

[Unit]
Description=Autograph.ai Backend Service
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=autograph
Group=autograph
WorkingDirectory=/opt/autograph/backend
Environment="PATH=/opt/autograph/backend/venv/bin"
ExecStart=/opt/autograph/backend/venv/bin/gunicorn main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8888 \
    --access-logfile /var/log/autograph/access.log \
    --error-logfile /var/log/autograph/error.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# 启用并启动服务
sudo systemctl enable autograph-backend
sudo systemctl start autograph-backend

# 查看状态
sudo systemctl status autograph-backend

# 查看日志
sudo journalctl -u autograph-backend -f
```

## 部署检查清单

### 部署前

- [ ] 备份现有数据库
- [ ] 检查环境变量配置
- [ ] 验证 SSL 证书
- [ ] 测试数据库连接
- [ ] 测试 Redis 连接
- [ ] 测试 MinIO 连接

### 部署中

- [ ] 停止旧服务
- [ ] 运行数据库迁移
- [ ] 部署新代码
- [ ] 启动新服务
- [ ] 检查服务状态

### 部署后

- [ ] 验证 API 响应
- [ ] 验证前端页面
- [ ] 检查日志错误
- [ ] 测试核心功能
- [ ] 监控系统指标

## 监控和日志

### 日志配置

```python
# backend/core/logging_config.py

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        },
        "json": {
            "class": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "format": "%(asctime)s %(name)s %(levelname)s %(message)s"
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default"
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/app.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5,
            "formatter": "json"
        }
    },
    "root": {
        "level": os.getenv("LOG_LEVEL", "INFO"),
        "handlers": ["console", "file"]
    }
}
```

### 健康检查

```python
# backend/routers/monitoring.py

@router.get("/health")
async def health_check():
    """健康检查端点"""
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "minio": await check_minio(),
    }
    
    status = "healthy" if all(checks.values()) else "unhealthy"
    
    return {
        "status": status,
        "checks": checks,
        "timestamp": datetime.now().isoformat()
    }
```

## 常见问题

### 数据库连接失败

```bash
# 检查 PostgreSQL 状态
docker-compose logs db

# 检查连接
psql -h localhost -U autograph -d autograph
```

### Redis 连接失败

```bash
# 检查 Redis 状态
docker-compose logs redis

# 测试连接
redis-cli -h localhost -p 6379 ping
```

### MinIO 上传失败

```bash
# 检查 MinIO 状态
docker-compose logs minio

# 检查存储桶
mc ls minio/autograph
```

## 相关文件

- `docker-compose.yml` - Docker 编排配置
- `docker-compose.minio.yml` - MinIO 配置
- `docs/deployment/` - 部署文档目录
- `scripts/setup_production.sh` - 生产环境设置脚本
- `scripts/deploy_crawler.sh` - 爬虫部署脚本
