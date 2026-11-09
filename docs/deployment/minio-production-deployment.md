# MinIO 生产部署建议

本文档提供 MinIO 对象存储在生产环境中的部署最佳实践和建议。

## 目录

- [架构设计](#架构设计)
- [安全加固](#安全加固)
- [高可用配置](#高可用配置)
- [性能优化](#性能优化)
- [监控和告警](#监控和告警)
- [备份和恢复](#备份和恢复)
- [容量规划](#容量规划)
- [部署检查清单](#部署检查清单)

## 架构设计

### 推荐架构

```
                    ┌─────────────┐
                    │   用户请求   │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  负载均衡器  │
                    │   (Nginx)   │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼─────┐ ┌───▼────┐ ┌────▼─────┐
        │  MinIO 1  │ │ MinIO 2│ │ MinIO 3  │
        │  (Node 1) │ │(Node 2)│ │ (Node 3) │
        └─────┬─────┘ └───┬────┘ └────┬─────┘
              │            │            │
              └────────────┼────────────┘
                           │
                    ┌──────▼──────┐
                    │  共享存储    │
                    │  (NFS/SAN)  │
                    └─────────────┘
```

### 单节点部署（小规模）

适用场景：
- 用户数 < 1000
- 存储需求 < 1TB
- 可接受短暂停机

配置建议：
- CPU: 4 核心
- 内存: 8GB
- 磁盘: SSD，至少 500GB
- 网络: 1Gbps

### 多节点集群（中大规模）

适用场景：
- 用户数 > 1000
- 存储需求 > 1TB
- 需要高可用性

配置建议：
- 节点数: 至少 4 个（推荐偶数）
- CPU: 8 核心/节点
- 内存: 16GB/节点
- 磁盘: SSD，至少 1TB/节点
- 网络: 10Gbps

### 云服务部署

#### AWS S3 兼容

使用 AWS S3 替代自建 MinIO：

```bash
# 配置 AWS S3
MINIO_ENDPOINT=s3.amazonaws.com
MINIO_ACCESS_KEY=your-aws-access-key
MINIO_SECRET_KEY=your-aws-secret-key
MINIO_BUCKET=autograph-prod
MINIO_SECURE=true
```

优势：
- 无需维护基础设施
- 自动扩展
- 高可用性保证
- 按使用付费

#### 阿里云 OSS

```bash
MINIO_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
MINIO_ACCESS_KEY=your-aliyun-access-key
MINIO_SECRET_KEY=your-aliyun-secret-key
MINIO_BUCKET=autograph-prod
MINIO_SECURE=true
```

#### 腾讯云 COS

```bash
MINIO_ENDPOINT=cos.ap-guangzhou.myqcloud.com
MINIO_ACCESS_KEY=your-tencent-secret-id
MINIO_SECRET_KEY=your-tencent-secret-key
MINIO_BUCKET=autograph-prod
MINIO_SECURE=true
```

## 安全加固

### 1. 启用 HTTPS

#### 生成 SSL 证书

使用 Let's Encrypt：

```bash
# 安装 certbot
apt-get install certbot

# 生成证书
certbot certonly --standalone -d minio.example.com

# 证书位置
# /etc/letsencrypt/live/minio.example.com/fullchain.pem
# /etc/letsencrypt/live/minio.example.com/privkey.pem
```

#### 配置 MinIO 使用证书

```yaml
services:
  minio:
    volumes:
      - /etc/letsencrypt/live/minio.example.com:/root/.minio/certs:ro
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}
```

#### 更新应用配置

```bash
MINIO_ENDPOINT=minio.example.com:443
MINIO_SECURE=true
```

### 2. 强化访问凭证

#### 生成强密钥

```bash
# 生成随机访问密钥（20 字符）
openssl rand -base64 20

# 生成随机秘密密钥（40 字符）
openssl rand -base64 40
```

#### 使用密钥管理服务

AWS Secrets Manager 示例：

```python
import boto3
from botocore.exceptions import ClientError

def get_minio_credentials():
    secret_name = "prod/minio/credentials"
    region_name = "us-east-1"
    
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )
    
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except ClientError as e:
        raise e
```

### 3. 网络隔离

#### 使用私有网络

```yaml
networks:
  minio-private:
    driver: bridge
    internal: true  # 不允许外部访问
  
  app-network:
    driver: bridge

services:
  minio:
    networks:
      - minio-private
  
  backend:
    networks:
      - minio-private
      - app-network
```

#### 配置防火墙

```bash
# UFW (Ubuntu)
ufw allow from 10.0.0.0/8 to any port 9000
ufw deny 9000

# iptables
iptables -A INPUT -s 10.0.0.0/8 -p tcp --dport 9000 -j ACCEPT
iptables -A INPUT -p tcp --dport 9000 -j DROP
```

### 4. 访问控制

#### 创建只读用户

```bash
# 创建只读策略
cat > readonly-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::autograph-prod/*",
        "arn:aws:s3:::autograph-prod"
      ]
    }
  ]
}
EOF

# 创建用户并应用策略
mc admin user add myminio readonly-user strong-password
mc admin policy add myminio readonly readonly-policy.json
mc admin policy set myminio readonly user=readonly-user
```

#### 配置存储桶策略

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"AWS": ["*"]},
      "Action": ["s3:GetObject"],
      "Resource": ["arn:aws:s3:::autograph-prod/public/*"]
    },
    {
      "Effect": "Deny",
      "Principal": {"AWS": ["*"]},
      "Action": ["s3:*"],
      "Resource": ["arn:aws:s3:::autograph-prod/private/*"],
      "Condition": {
        "StringNotEquals": {
          "aws:username": ["admin-user"]
        }
      }
    }
  ]
}
```

### 5. 审计日志

启用审计日志：

```yaml
services:
  minio:
    environment:
      MINIO_AUDIT_WEBHOOK_ENABLE: "on"
      MINIO_AUDIT_WEBHOOK_ENDPOINT: "https://audit.example.com/webhook"
    volumes:
      - ./audit-logs:/var/log/minio
```

## 高可用配置

### 分布式 MinIO 集群

#### 4 节点配置

```yaml
version: '3.8'

services:
  minio1:
    image: minio/minio:latest
    hostname: minio1
    volumes:
      - data1:/data
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}
    command: server http://minio{1...4}/data --console-address ":9001"
    networks:
      - minio-cluster

  minio2:
    image: minio/minio:latest
    hostname: minio2
    volumes:
      - data2:/data
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}
    command: server http://minio{1...4}/data --console-address ":9001"
    networks:
      - minio-cluster

  minio3:
    image: minio/minio:latest
    hostname: minio3
    volumes:
      - data3:/data
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}
    command: server http://minio{1...4}/data --console-address ":9001"
    networks:
      - minio-cluster

  minio4:
    image: minio/minio:latest
    hostname: minio4
    volumes:
      - data4:/data
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY}
    command: server http://minio{1...4}/data --console-address ":9001"
    networks:
      - minio-cluster

volumes:
  data1:
  data2:
  data3:
  data4:

networks:
  minio-cluster:
    driver: bridge
```

### 负载均衡

#### Nginx 配置

```nginx
upstream minio_backend {
    least_conn;
    server minio1:9000 max_fails=3 fail_timeout=30s;
    server minio2:9000 max_fails=3 fail_timeout=30s;
    server minio3:9000 max_fails=3 fail_timeout=30s;
    server minio4:9000 max_fails=3 fail_timeout=30s;
}

server {
    listen 443 ssl http2;
    server_name minio.example.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;

    # 增加上传大小限制
    client_max_body_size 100M;

    # 增加超时时间
    proxy_connect_timeout 300;
    proxy_send_timeout 300;
    proxy_read_timeout 300;

    location / {
        proxy_pass http://minio_backend;
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 故障转移

配置自动故障转移：

```python
class FailoverStorageManager:
    def __init__(self):
        self.primary_storage = MinIOStorage(
            endpoint='minio-primary.example.com:9000'
        )
        self.backup_storage = MinIOStorage(
            endpoint='minio-backup.example.com:9000'
        )
        self.local_storage = LocalStorage()
    
    def upload_file(self, file_data, file_path):
        storages = [
            self.primary_storage,
            self.backup_storage,
            self.local_storage
        ]
        
        for storage in storages:
            try:
                return storage.upload_file(file_data, file_path)
            except Exception as e:
                logger.warning(f"Storage {storage} failed: {e}")
                continue
        
        raise StorageException("All storages failed")
```

## 性能优化

### 1. 硬件优化

#### 存储

- 使用 SSD 而非 HDD
- RAID 10 配置提供冗余和性能
- NVMe SSD 用于高性能场景

#### 网络

- 使用 10Gbps 网络
- 启用 Jumbo Frames（MTU 9000）
- 使用专用存储网络

#### 内存

- 至少 16GB RAM
- 为操作系统缓存预留内存
- 监控内存使用情况

### 2. MinIO 配置优化

```yaml
services:
  minio:
    environment:
      # 增加 API 请求限制
      MINIO_API_REQUESTS_MAX: "10000"
      
      # 启用压缩
      MINIO_COMPRESS: "on"
      MINIO_COMPRESS_EXTENSIONS: ".txt,.log,.csv,.json"
      
      # 缓存配置
      MINIO_CACHE: "on"
      MINIO_CACHE_DRIVES: "/cache"
      MINIO_CACHE_QUOTA: "80"
      
    volumes:
      - cache:/cache
```

### 3. 应用层优化

#### 连接池

```python
from urllib3 import PoolManager

http_client = PoolManager(
    maxsize=50,  # 增加连接池大小
    block=True,
    timeout=30,
    retries=3
)

client = Minio(
    endpoint=endpoint,
    access_key=access_key,
    secret_key=secret_key,
    http_client=http_client
)
```

#### 批量操作

```python
def batch_upload(files):
    """批量上传文件"""
    results = []
    
    for file_batch in chunk_list(files, 10):
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [
                executor.submit(upload_file, f)
                for f in file_batch
            ]
            results.extend([f.result() for f in futures])
    
    return results
```

#### 缓存策略

```python
from functools import lru_cache
from datetime import datetime, timedelta

class CachedStorageManager:
    def __init__(self):
        self._url_cache = {}
        self._cache_ttl = timedelta(hours=1)
    
    def get_file_url(self, file_path):
        cache_key = file_path
        cached = self._url_cache.get(cache_key)
        
        if cached and cached['expires'] > datetime.now():
            return cached['url']
        
        url = self.storage.get_file_url(file_path)
        self._url_cache[cache_key] = {
            'url': url,
            'expires': datetime.now() + self._cache_ttl
        }
        
        return url
```

## 监控和告警

### 1. 健康检查

```python
from prometheus_client import Gauge, Counter

# 定义指标
minio_health = Gauge('minio_health', 'MinIO health status')
upload_success = Counter('upload_success_total', 'Total successful uploads')
upload_failure = Counter('upload_failure_total', 'Total failed uploads')

def monitor_health():
    """监控 MinIO 健康状态"""
    while True:
        try:
            is_healthy = health_monitor.is_minio_healthy(force_check=True)
            minio_health.set(1 if is_healthy else 0)
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            minio_health.set(0)
        
        time.sleep(30)
```

### 2. 性能指标

监控关键指标：

- 请求延迟（P50, P95, P99）
- 吞吐量（请求/秒）
- 错误率
- 存储使用率
- 网络带宽使用

### 3. 告警规则

```yaml
# Prometheus 告警规则
groups:
  - name: minio_alerts
    rules:
      - alert: MinIODown
        expr: minio_health == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "MinIO is down"
          description: "MinIO has been down for more than 5 minutes"
      
      - alert: HighErrorRate
        expr: rate(upload_failure_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High upload error rate"
          description: "Upload error rate is above 10%"
      
      - alert: HighStorageUsage
        expr: minio_storage_usage_percent > 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Storage usage is high"
          description: "Storage usage is above 80%"
```

### 4. 日志聚合

使用 ELK Stack：

```yaml
services:
  minio:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        labels: "service=minio"
  
  filebeat:
    image: docker.elastic.co/beats/filebeat:7.15.0
    volumes:
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - ./filebeat.yml:/usr/share/filebeat/filebeat.yml:ro
```

## 备份和恢复

### 1. 定期备份

#### 使用 mc mirror

```bash
#!/bin/bash
# backup-minio.sh

BACKUP_DIR="/backup/minio/$(date +%Y%m%d)"
SOURCE="myminio/autograph-prod"

# 创建备份目录
mkdir -p "$BACKUP_DIR"

# 镜像备份
mc mirror "$SOURCE" "$BACKUP_DIR"

# 压缩备份
tar -czf "$BACKUP_DIR.tar.gz" "$BACKUP_DIR"

# 删除 30 天前的备份
find /backup/minio -name "*.tar.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_DIR.tar.gz"
```

#### 定时任务

```bash
# 添加到 crontab
0 2 * * * /path/to/backup-minio.sh >> /var/log/minio-backup.log 2>&1
```

### 2. 跨区域复制

```bash
# 配置复制规则
mc replicate add myminio/autograph-prod \
  --remote-bucket backup-bucket \
  --priority 1 \
  --replicate "delete,delete-marker"
```

### 3. 灾难恢复

#### 恢复流程

```bash
#!/bin/bash
# restore-minio.sh

BACKUP_FILE="/backup/minio/20240101.tar.gz"
RESTORE_DIR="/tmp/minio-restore"

# 解压备份
tar -xzf "$BACKUP_FILE" -C "$RESTORE_DIR"

# 恢复到 MinIO
mc mirror "$RESTORE_DIR" myminio/autograph-prod

echo "Restore completed"
```

### 4. 版本控制

启用对象版本控制：

```bash
# 启用版本控制
mc version enable myminio/autograph-prod

# 查看对象版本
mc ls --versions myminio/autograph-prod/file.txt

# 恢复特定版本
mc cp --version-id VERSION_ID \
  myminio/autograph-prod/file.txt \
  myminio/autograph-prod/file.txt
```

## 容量规划

### 存储容量估算

```python
def estimate_storage_needs(
    users: int,
    avg_avatar_size_mb: float = 0.5,
    avg_files_per_user: int = 10,
    avg_file_size_mb: float = 2.0,
    growth_rate: float = 0.2,
    years: int = 3
):
    """估算存储需求"""
    
    # 当前需求
    avatar_storage = users * avg_avatar_size_mb
    file_storage = users * avg_files_per_user * avg_file_size_mb
    current_total = avatar_storage + file_storage
    
    # 未来需求（考虑增长率）
    future_total = current_total * ((1 + growth_rate) ** years)
    
    # 添加 30% 缓冲
    recommended = future_total * 1.3
    
    return {
        'current_gb': current_total / 1024,
        'future_gb': future_total / 1024,
        'recommended_gb': recommended / 1024
    }

# 示例：10000 用户
result = estimate_storage_needs(users=10000)
print(f"推荐存储容量: {result['recommended_gb']:.2f} GB")
```

### 带宽需求

```python
def estimate_bandwidth(
    daily_uploads: int,
    avg_upload_size_mb: float = 2.0,
    daily_downloads: int = None,
    avg_download_size_mb: float = 0.5
):
    """估算带宽需求"""
    
    if daily_downloads is None:
        daily_downloads = daily_uploads * 5  # 假设下载是上传的 5 倍
    
    # 每日数据传输（MB）
    daily_upload_mb = daily_uploads * avg_upload_size_mb
    daily_download_mb = daily_downloads * avg_download_size_mb
    daily_total_mb = daily_upload_mb + daily_download_mb
    
    # 转换为 Mbps（假设 8 小时高峰期）
    peak_hours = 8
    peak_mbps = (daily_total_mb * 8) / (peak_hours * 3600)
    
    # 添加 50% 缓冲
    recommended_mbps = peak_mbps * 1.5
    
    return {
        'daily_gb': daily_total_mb / 1024,
        'peak_mbps': peak_mbps,
        'recommended_mbps': recommended_mbps
    }

# 示例：每天 1000 次上传
result = estimate_bandwidth(daily_uploads=1000)
print(f"推荐带宽: {result['recommended_mbps']:.2f} Mbps")
```

## 部署检查清单

### 部署前

- [ ] 硬件资源满足要求
- [ ] 网络配置正确
- [ ] SSL 证书已准备
- [ ] 访问凭证已生成
- [ ] 备份策略已制定
- [ ] 监控系统已配置
- [ ] 告警规则已设置
- [ ] 文档已更新

### 部署中

- [ ] MinIO 服务正常启动
- [ ] 存储桶已创建
- [ ] 访问策略已配置
- [ ] HTTPS 连接正常
- [ ] 负载均衡器配置正确
- [ ] 防火墙规则已应用
- [ ] 日志记录正常

### 部署后

- [ ] 功能测试通过
- [ ] 性能测试通过
- [ ] 安全扫描通过
- [ ] 备份恢复测试通过
- [ ] 监控数据正常
- [ ] 告警测试通过
- [ ] 文档已交付
- [ ] 团队已培训

### 持续运维

- [ ] 定期检查健康状态
- [ ] 定期审查日志
- [ ] 定期测试备份恢复
- [ ] 定期更新证书
- [ ] 定期审查访问权限
- [ ] 定期优化性能
- [ ] 定期更新文档

## 成本优化

### 1. 存储分层

```bash
# 配置生命周期规则
mc ilm add myminio/autograph-prod \
  --transition-days 30 \
  --storage-class GLACIER \
  --prefix "archive/"

# 自动删除旧文件
mc ilm add myminio/autograph-prod \
  --expiry-days 90 \
  --prefix "temp/"
```

### 2. 压缩

启用对象压缩：

```yaml
environment:
  MINIO_COMPRESS: "on"
  MINIO_COMPRESS_EXTENSIONS: ".txt,.log,.csv,.json,.xml"
  MINIO_COMPRESS_MIME_TYPES: "text/*,application/json,application/xml"
```

### 3. 去重

实现文件去重：

```python
import hashlib

def upload_with_dedup(file_data, file_path):
    """上传文件并去重"""
    
    # 计算文件哈希
    file_hash = hashlib.sha256(file_data).hexdigest()
    
    # 检查是否已存在
    existing_path = f"dedup/{file_hash}"
    if storage.file_exists(existing_path):
        # 创建引用而非重复存储
        return create_reference(existing_path, file_path)
    
    # 上传新文件
    storage.upload_file(file_data, existing_path)
    return create_reference(existing_path, file_path)
```

## 相关文档

- [MinIO 存储集成文档索引](./MINIO_DOCUMENTATION_INDEX.md)
- [本地依赖服务（Redis + MinIO）部署指南](./docker-deployment.md)
- [使用说明（docs/使用说明.md）](../使用说明.md)
- [MinIO 官方文档](https://min.io/docs/minio/linux/index.html)
