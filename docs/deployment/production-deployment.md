# 生产环境部署文档

## 概述

本文档详细说明如何将 Autograph.ai 部署到生产环境，包括前端部署、后端部署、Nginx 配置和安全加固。

## 部署架构

```
                    ┌─────────────┐
                    │   用户浏览器  │
                    └──────┬──────┘
                           │ HTTPS
                    ┌──────▼──────┐
                    │    Nginx    │
                    │  (反向代理)  │
                    └──┬───────┬──┘
                       │       │
            静态文件 ───┘       └─── API 请求
                       │               │
                ┌──────▼──────┐ ┌─────▼──────┐
                │  前端静态文件 │ │  后端服务   │
                │   (dist/)   │ │  (FastAPI) │
                └─────────────┘ └─────┬──────┘
                                      │
                               ┌──────▼──────┐
                               │   数据库     │
                               │ PostgreSQL  │
                               └─────────────┘
```

## 系统要求

### 硬件要求
- **CPU**: 4 核及以上
- **内存**: 8GB 及以上（推荐 16GB）
- **磁盘**: 50GB 及以上 SSD
- **网络**: 稳定的互联网连接

### 软件要求
- **操作系统**: Ubuntu 20.04 LTS 或更高版本（推荐）
- **Node.js**: 18.x LTS
- **Python**: 3.9+
- **Nginx**: 1.18+
- **PostgreSQL**: 14+（推荐）或 SQLite
- **SSL 证书**: Let's Encrypt 或商业证书

## 前端部署

### 1. 构建生产版本

在本地或 CI/CD 环境中构建：

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm ci --production=false

# 构建生产版本
npm run build

# 构建完成后，dist/ 目录包含所有静态文件
```

**构建优化配置**

`vite.config.js` 已配置生产优化：
```javascript
{
  build: {
    target: 'es2015',
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true
      }
    },
    rollupOptions: {
      output: {
        manualChunks: {
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
          'element-plus': ['element-plus'],
          'echarts': ['echarts']
        }
      }
    },
    chunkSizeWarningLimit: 1000
  }
}
```

### 2. 上传到服务器

```bash
# 使用 SCP 上传
scp -r dist/* user@your-server:/var/www/autograph-ai/

# 或使用 rsync（推荐）
rsync -avz --delete dist/ user@your-server:/var/www/autograph-ai/

# 或使用 FTP/SFTP 客户端
```

### 3. 设置文件权限

```bash
# SSH 连接到服务器
ssh user@your-server

# 设置目录权限
sudo chown -R www-data:www-data /var/www/autograph-ai
sudo chmod -R 755 /var/www/autograph-ai
```

### 4. 配置环境变量

生产环境的环境变量应在构建时注入：

创建 `.env.production` 文件：
```env
# API 基础 URL（生产环境）
VITE_API_BASE_URL=https://api.yourdomain.com/api

# 应用标题
VITE_APP_TITLE=Autograph.ai

# 生产模式
NODE_ENV=production
```

重新构建：
```bash
npm run build -- --mode production
```

## 后端部署

### 1. 准备服务器环境

```bash
# 更新系统
sudo apt-get update
sudo apt-get upgrade -y

# 安装 Python 和依赖
sudo apt-get install -y python3.9 python3.9-venv python3-pip
sudo apt-get install -y build-essential libpq-dev

# 安装 Supervisor（进程管理）
sudo apt-get install -y supervisor
```

### 2. 创建应用目录

```bash
# 创建应用目录
sudo mkdir -p /opt/autograph-ai/backend
sudo chown -R $USER:$USER /opt/autograph-ai

# 克隆或上传代码
cd /opt/autograph-ai
git clone https://github.com/your-org/autograph-ai.git .

# 或使用 rsync 上传
rsync -avz --exclude 'node_modules' --exclude '__pycache__' \
  backend/ user@your-server:/opt/autograph-ai/backend/
```

### 3. 创建虚拟环境

```bash
cd /opt/autograph-ai/backend

# 创建虚拟环境
python3.9 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 升级 pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt

# 安装生产服务器
pip install gunicorn
```

### 4. 配置生产环境变量

创建 `/opt/autograph-ai/backend/.env` 文件：
```env
# 数据库配置（PostgreSQL）
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://autograph_user:secure_password@localhost:5432/autograph

# JWT 配置
SECRET_KEY=your-very-secure-secret-key-change-this
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# CORS 配置（生产环境）
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# OpenAI 配置
OPENAI_API_KEY=sk-your-production-api-key
OPENAI_MODEL=gpt-4

# Claude 配置
ANTHROPIC_API_KEY=your-production-claude-api-key

# 日志配置
LOG_LEVEL=WARNING
LOG_FILE=/var/log/autograph-ai/backend.log

# 服务器配置
HOST=127.0.0.1
PORT=8888
WORKERS=4
```

**安全提示**：
- 使用强密码和密钥
- 不要将 `.env` 文件提交到版本控制
- 限制文件权限：`chmod 600 .env`

### 5. 配置 Gunicorn

创建 `/opt/autograph-ai/backend/gunicorn_config.py`：
```python
import multiprocessing

# 服务器绑定
bind = "127.0.0.1:8888"

# Worker 配置
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50

# 超时配置
timeout = 120
keepalive = 5

# 日志配置
accesslog = "/var/log/autograph-ai/access.log"
errorlog = "/var/log/autograph-ai/error.log"
loglevel = "warning"

# 进程命名
proc_name = "autograph-backend"

# 优雅重启
graceful_timeout = 30
```

### 6. 配置 Supervisor

创建 `/etc/supervisor/conf.d/autograph-backend.conf`：
```ini
[program:autograph-backend]
command=/opt/autograph-ai/backend/venv/bin/gunicorn -c gunicorn_config.py main:app
directory=/opt/autograph-ai/backend
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/autograph-ai/supervisor.log
stdout_logfile_maxbytes=50MB
stdout_logfile_backups=10
environment=PATH="/opt/autograph-ai/backend/venv/bin"
```

### 7. 启动后端服务

```bash
# 创建日志目录
sudo mkdir -p /var/log/autograph-ai
sudo chown -R www-data:www-data /var/log/autograph-ai

# 重新加载 Supervisor 配置
sudo supervisorctl reread
sudo supervisorctl update

# 启动服务
sudo supervisorctl start autograph-backend

# 查看状态
sudo supervisorctl status autograph-backend

# 查看日志
sudo tail -f /var/log/autograph-ai/supervisor.log
```

**Supervisor 常用命令**：
```bash
# 启动服务
sudo supervisorctl start autograph-backend

# 停止服务
sudo supervisorctl stop autograph-backend

# 重启服务
sudo supervisorctl restart autograph-backend

# 查看状态
sudo supervisorctl status

# 重新加载配置
sudo supervisorctl reload
```

## Nginx 配置

### 1. 安装 Nginx

```bash
# 安装 Nginx
sudo apt-get install -y nginx

# 启动 Nginx
sudo systemctl start nginx
sudo systemctl enable nginx

# 检查状态
sudo systemctl status nginx
```

### 2. 配置 SSL 证书

**使用 Let's Encrypt（推荐）**：
```bash
# 安装 Certbot
sudo apt-get install -y certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# 证书自动续期
sudo certbot renew --dry-run
```

**使用自签名证书（仅测试）**：
```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/nginx-selfsigned.key \
  -out /etc/ssl/certs/nginx-selfsigned.crt
```

### 3. 创建 Nginx 配置

创建 `/etc/nginx/sites-available/autograph-ai`：
```nginx
# HTTP 重定向到 HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Let's Encrypt 验证
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }
    
    # 重定向到 HTTPS
    location / {
        return 301 https://$server_name$request_uri;
    }
}

# HTTPS 主配置
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;
    
    # SSL 证书配置
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ssl_trusted_certificate /etc/letsencrypt/live/yourdomain.com/chain.pem;
    
    # SSL 安全配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_stapling on;
    ssl_stapling_verify on;
    
    # 安全头
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    
    # 前端静态文件
    root /var/www/autograph-ai;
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
        proxy_pass http://127.0.0.1:8888;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # 超时配置（AI 生成需要较长时间）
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
    
    # 禁止访问隐藏文件
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }
    
    # 日志配置
    access_log /var/log/nginx/autograph-access.log;
    error_log /var/log/nginx/autograph-error.log;
}
```

### 4. 启用配置

```bash
# 创建符号链接
sudo ln -s /etc/nginx/sites-available/autograph-ai /etc/nginx/sites-enabled/

# 测试配置
sudo nginx -t

# 重新加载 Nginx
sudo systemctl reload nginx
```

### 5. 配置防火墙

```bash
# 允许 HTTP 和 HTTPS
sudo ufw allow 'Nginx Full'

# 或单独配置
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# 启用防火墙
sudo ufw enable

# 查看状态
sudo ufw status
```

## 数据库部署

参见 [数据库部署文档](./database-deployment.md)。

## 安全加固

### 1. 系统安全

```bash
# 更新系统
sudo apt-get update && sudo apt-get upgrade -y

# 配置自动安全更新
sudo apt-get install -y unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades

# 配置 fail2ban（防止暴力破解）
sudo apt-get install -y fail2ban
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

### 2. SSH 安全

编辑 `/etc/ssh/sshd_config`：
```
# 禁用 root 登录
PermitRootLogin no

# 禁用密码登录（使用密钥）
PasswordAuthentication no

# 更改默认端口
Port 2222

# 限制用户
AllowUsers your-username
```

重启 SSH：
```bash
sudo systemctl restart sshd
```

### 3. 应用安全

**环境变量保护**：
```bash
# 限制 .env 文件权限
chmod 600 /opt/autograph-ai/backend/.env
chown www-data:www-data /opt/autograph-ai/backend/.env
```

**数据库安全**：
- 使用强密码
- 限制数据库访问（仅本地）
- 定期备份数据库
- 加密敏感数据

**API 安全**：
- 启用 HTTPS
- 配置 CORS 白名单
- 实施速率限制
- 使用 JWT 认证

### 4. 日志监控

```bash
# 配置日志轮转
sudo nano /etc/logrotate.d/autograph-ai
```

内容：
```
/var/log/autograph-ai/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        supervisorctl restart autograph-backend > /dev/null
    endscript
}
```

## 性能优化

### 1. Nginx 优化

编辑 `/etc/nginx/nginx.conf`：
```nginx
user www-data;
worker_processes auto;
worker_rlimit_nofile 65535;

events {
    worker_connections 4096;
    use epoll;
    multi_accept on;
}

http {
    # 基础配置
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 20M;
    
    # 缓冲区配置
    client_body_buffer_size 128k;
    client_header_buffer_size 1k;
    large_client_header_buffers 4 16k;
    
    # 包含其他配置
    include /etc/nginx/mime.types;
    include /etc/nginx/conf.d/*.conf;
    include /etc/nginx/sites-enabled/*;
}
```

### 2. 数据库优化

PostgreSQL 配置优化（`/etc/postgresql/14/main/postgresql.conf`）：
```
# 内存配置
shared_buffers = 2GB
effective_cache_size = 6GB
maintenance_work_mem = 512MB
work_mem = 16MB

# 连接配置
max_connections = 100

# 查询优化
random_page_cost = 1.1
effective_io_concurrency = 200

# 日志配置
log_min_duration_statement = 1000
```

### 3. 应用优化

**后端优化**：
- 使用连接池
- 启用查询缓存
- 配置合理的 Worker 数量
- 使用异步处理

**前端优化**：
- 启用 Gzip/Brotli 压缩
- 配置 CDN
- 使用浏览器缓存
- 代码分割和懒加载

## 监控和维护

### 1. 健康检查

创建健康检查脚本 `/opt/autograph-ai/scripts/health-check.sh`：
```bash
#!/bin/bash

# 检查后端服务
if curl -f http://localhost:8888/api/health > /dev/null 2>&1; then
    echo "Backend: OK"
else
    echo "Backend: FAILED"
    sudo supervisorctl restart autograph-backend
fi

# 检查 Nginx
if systemctl is-active --quiet nginx; then
    echo "Nginx: OK"
else
    echo "Nginx: FAILED"
    sudo systemctl restart nginx
fi

# 检查数据库
if sudo -u postgres psql -c "SELECT 1" > /dev/null 2>&1; then
    echo "Database: OK"
else
    echo "Database: FAILED"
fi
```

添加到 crontab：
```bash
# 每 5 分钟检查一次
*/5 * * * * /opt/autograph-ai/scripts/health-check.sh >> /var/log/autograph-ai/health-check.log 2>&1
```

### 2. 备份策略

创建备份脚本 `/opt/autograph-ai/scripts/backup.sh`：
```bash
#!/bin/bash

BACKUP_DIR="/backup/autograph-ai"
DATE=$(date +%Y%m%d_%H%M%S)

# 备份数据库
pg_dump -U autograph_user autograph > "$BACKUP_DIR/db_$DATE.sql"

# 备份应用文件
tar -czf "$BACKUP_DIR/app_$DATE.tar.gz" /opt/autograph-ai/backend

# 删除 30 天前的备份
find $BACKUP_DIR -name "*.sql" -mtime +30 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete
```

添加到 crontab：
```bash
# 每天凌晨 2 点备份
0 2 * * * /opt/autograph-ai/scripts/backup.sh
```

### 3. 日志监控

使用 `logwatch` 或 `fail2ban` 监控日志：
```bash
sudo apt-get install -y logwatch
sudo logwatch --detail high --mailto admin@yourdomain.com --service all
```

## 更新和回滚

### 更新应用

```bash
# 1. 备份当前版本
cd /opt/autograph-ai
tar -czf backup_$(date +%Y%m%d).tar.gz backend/

# 2. 拉取最新代码
git pull origin main

# 3. 更新依赖
cd backend
source venv/bin/activate
pip install -r requirements.txt

# 4. 重启服务
sudo supervisorctl restart autograph-backend

# 5. 清除前端缓存并重新部署
cd ../frontend
npm ci
npm run build
rsync -avz --delete dist/ /var/www/autograph-ai/

# 6. 重新加载 Nginx
sudo systemctl reload nginx
```

### 回滚

```bash
# 1. 停止服务
sudo supervisorctl stop autograph-backend

# 2. 恢复备份
cd /opt/autograph-ai
tar -xzf backup_YYYYMMDD.tar.gz

# 3. 启动服务
sudo supervisorctl start autograph-backend
```

## 故障排查

### 常见问题

**问题：502 Bad Gateway**
- 检查后端服务是否运行：`sudo supervisorctl status`
- 检查端口是否正确：`netstat -tlnp | grep 8888`
- 查看后端日志：`tail -f /var/log/autograph-ai/error.log`

**问题：静态文件 404**
- 检查文件路径：`ls -la /var/www/autograph-ai`
- 检查 Nginx 配置：`sudo nginx -t`
- 检查文件权限：`ls -la /var/www/autograph-ai`

**问题：数据库连接失败**
- 检查 PostgreSQL 状态：`sudo systemctl status postgresql`
- 检查连接字符串：`cat /opt/autograph-ai/backend/.env`
- 测试连接：`psql -U autograph_user -d autograph`

## 性能基准

预期性能指标：
- **API 响应时间**: < 200ms (P95)
- **页面加载时间**: < 2s (首次), < 500ms (缓存)
- **并发用户**: 100+ (单服务器)
- **数据库查询**: < 100ms (P95)

## 下一步

- 配置 [监控系统](../monitoring/backend-monitoring.md)
- 设置 [告警规则](../monitoring/alerting-rules.md)
- 阅读 [运维手册](../guides/operations-manual.md)
- 了解 [故障排查](../guides/troubleshooting.md)

## 获取帮助

- 查看 [常见问题](../guides/faq.md)
- 提交 [Issue](https://github.com/your-org/autograph-ai/issues)
- 联系运维团队
