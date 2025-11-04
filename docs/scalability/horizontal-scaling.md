# Autograph.ai 水平扩展设计文档

## 概述

本文档描述 Autograph.ai 系统的水平扩展策略，包括负载均衡、数据库读写分离、缓存策略和分布式部署方案。水平扩展使系统能够通过增加服务器数量来提升处理能力和可用性。

## 1. 负载均衡

### 1.1 前端负载均衡

**Nginx 负载均衡配置**

```nginx
# upstream 定义后端服务器组
upstream backend_servers {
    # 负载均衡策略：轮询（默认）
    server backend1.example.com:8888 weight=3;
    server backend2.example.com:8888 weight=2;
    server backend3.example.com:8888 weight=1;
    
    # 健康检查
    keepalive 32;
}

server {
    listen 80;
    server_name api.autograph.ai;
    
    # API 请求负载均衡
    location /api {
        proxy_pass http://backend_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 120s;
        
        # 错误处理
        proxy_next_upstream error timeout invalid_header http_500 http_502 http_503;
    }
}
```

**负载均衡策略**

1. **轮询（Round Robin）** - 默认策略
   - 按顺序分配请求到各服务器
   - 适合服务器性能相近的场景

2. **加权轮询（Weighted Round Robin）**
   - 根据服务器性能分配不同权重
   - 性能强的服务器处理更多请求

3. **IP Hash**
   ```nginx
   upstream backend_servers {
       ip_hash;
       server backend1:8888;
       server backend2:8888;
   }
   ```
   - 根据客户端 IP 分配服务器
   - 保证同一客户端请求到同一服务器
   - 适合有会话状态的应用

4. **最少连接（Least Connections）**
   ```nginx
   upstream backend_servers {
       least_conn;
       server backend1:8888;
       server backend2:8888;
   }
   ```
   - 将请求分配给连接数最少的服务器
   - 适合请求处理时间差异大的场景

### 1.2 应用层负载均衡

**使用 HAProxy**

```haproxy
global
    maxconn 4096
    log 127.0.0.1 local0

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms

frontend http_front
    bind *:80
    default_backend backend_servers

backend backend_servers
    balance roundrobin
    option httpchk GET /api/health
    server backend1 10.0.1.10:8888 check
    server backend2 10.0.1.11:8888 check
    server backend3 10.0.1.12:8888 check
```

### 1.3 健康检查

**Nginx 健康检查**

```nginx
upstream backend_servers {
    server backend1:8888 max_fails=3 fail_timeout=30s;
    server backend2:8888 max_fails=3 fail_timeout=30s;
    
    # 主动健康检查（需要 nginx-plus 或第三方模块）
    check interval=3000 rise=2 fall=3 timeout=1000;
}
```

**应用层健康检查端点**

```python
# backend/routers/health.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

@router.get("/health/detailed")
async def detailed_health_check():
    """详细健康检查"""
    db_status = await check_database_connection()
    cache_status = await check_cache_connection()
    
    return {
        "status": "healthy" if all([db_status, cache_status]) else "unhealthy",
        "database": db_status,
        "cache": cache_status,
        "timestamp": datetime.now().isoformat()
    }
```

## 2. 数据库读写分离

### 2.1 主从复制架构

```
┌─────────────┐
│   应用服务   │
└──────┬──────┘
       │
       ├─────────────┐
       │             │
   写操作         读操作
       │             │
       ▼             ▼
┌──────────┐   ┌──────────┐
│ 主数据库  │──▶│ 从数据库1 │
│ (Master) │   │ (Slave1) │
└──────────┘   └──────────┘
       │             
       └──────────▶┌──────────┐
                   │ 从数据库2 │
                   │ (Slave2) │
                   └──────────┘
```

### 2.2 数据库配置

**PostgreSQL 主从配置**

主库配置 (`postgresql.conf`):
```ini
# 主库配置
wal_level = replica
max_wal_senders = 10
wal_keep_segments = 64
```

从库配置 (`recovery.conf`):
```ini
# 从库配置
standby_mode = on
primary_conninfo = 'host=master_host port=5432 user=replicator password=xxx'
trigger_file = '/tmp/postgresql.trigger'
```

### 2.3 应用层读写分离

**数据库管理器扩展**

```python
# backend/core/database_manager.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import random

class ReadWriteSplitDatabaseManager:
    def __init__(self):
        # 主库（写）
        self.master_engine = create_engine(MASTER_DB_URL)
        self.MasterSession = sessionmaker(bind=self.master_engine)
        
        # 从库（读）
        self.slave_engines = [
            create_engine(url) for url in SLAVE_DB_URLS
        ]
        self.SlaveSessions = [
            sessionmaker(bind=engine) for engine in self.slave_engines
        ]
    
    def get_write_session(self):
        """获取写会话（主库）"""
        return self.MasterSession()
    
    def get_read_session(self):
        """获取读会话（从库，随机选择）"""
        session_maker = random.choice(self.SlaveSessions)
        return session_maker()
    
    def execute_write(self, query, params=None):
        """执行写操作"""
        session = self.get_write_session()
        try:
            result = session.execute(query, params)
            session.commit()
            return result
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def execute_read(self, query, params=None):
        """执行读操作"""
        session = self.get_read_session()
        try:
            result = session.execute(query, params)
            return result.fetchall()
        finally:
            session.close()
```

**使用示例**

```python
# 写操作使用主库
db_manager.execute_write(
    "INSERT INTO users (username, email) VALUES (?, ?)",
    ["testuser", "test@example.com"]
)

# 读操作使用从库
users = db_manager.execute_read(
    "SELECT * FROM users WHERE status = ?",
    ["active"]
)
```

### 2.4 读写分离路由策略

**装饰器实现**

```python
from functools import wraps

def use_master_db(func):
    """使用主库装饰器"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # 设置使用主库
        db_context.use_master = True
        try:
            return await func(*args, **kwargs)
        finally:
            db_context.use_master = False
    return wrapper

def use_slave_db(func):
    """使用从库装饰器"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # 设置使用从库
        db_context.use_slave = True
        try:
            return await func(*args, **kwargs)
        finally:
            db_context.use_slave = False
    return wrapper

# 使用示例
@use_master_db
async def create_user(user_data):
    # 写操作，使用主库
    pass

@use_slave_db
async def get_users():
    # 读操作，使用从库
    pass
```

## 3. 缓存策略

### 3.1 Redis 缓存架构

```
┌─────────────┐
│   应用服务   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Redis 主节点 │
└──────┬──────┘
       │
       ├─────────────┐
       │             │
       ▼             ▼
┌──────────┐   ┌──────────┐
│Redis从节点│   │Redis从节点│
└──────────┘   └──────────┘
```

### 3.2 Redis 配置

**Redis 主从配置**

主节点配置:
```redis
# redis-master.conf
bind 0.0.0.0
port 6379
requirepass your_password
maxmemory 2gb
maxmemory-policy allkeys-lru
```

从节点配置:
```redis
# redis-slave.conf
bind 0.0.0.0
port 6379
replicaof master_host 6379
masterauth your_password
```

### 3.3 缓存实现

**Redis 缓存管理器**

```python
# backend/core/cache_manager.py
import redis
import json
from typing import Any, Optional

class CacheManager:
    def __init__(self):
        self.redis_client = redis.Redis(
            host='localhost',
            port=6379,
            db=0,
            decode_responses=True
        )
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        value = self.redis_client.get(key)
        if value:
            return json.loads(value)
        return None
    
    def set(self, key: str, value: Any, expire: int = 3600):
        """设置缓存"""
        self.redis_client.setex(
            key,
            expire,
            json.dumps(value)
        )
    
    def delete(self, key: str):
        """删除缓存"""
        self.redis_client.delete(key)
    
    def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        return self.redis_client.exists(key) > 0

# 全局缓存实例
cache = CacheManager()
```

**缓存装饰器**

```python
from functools import wraps

def cached(expire: int = 3600, key_prefix: str = ""):
    """缓存装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{key_prefix}:{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # 尝试从缓存获取
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # 执行函数
            result = await func(*args, **kwargs)
            
            # 存入缓存
            cache.set(cache_key, result, expire)
            
            return result
        return wrapper
    return decorator

# 使用示例
@cached(expire=1800, key_prefix="user")
async def get_user_by_id(user_id: int):
    # 从数据库查询用户
    return await db.query_user(user_id)
```

### 3.4 缓存策略

**1. Cache-Aside（旁路缓存）**

```python
async def get_content(content_id: int):
    # 1. 先查缓存
    cache_key = f"content:{content_id}"
    content = cache.get(cache_key)
    
    if content:
        return content
    
    # 2. 缓存未命中，查数据库
    content = await db.query_content(content_id)
    
    # 3. 写入缓存
    if content:
        cache.set(cache_key, content, expire=3600)
    
    return content

async def update_content(content_id: int, data: dict):
    # 1. 更新数据库
    await db.update_content(content_id, data)
    
    # 2. 删除缓存
    cache_key = f"content:{content_id}"
    cache.delete(cache_key)
```

**2. Write-Through（写穿）**

```python
async def save_content(content_id: int, data: dict):
    # 1. 同时写入缓存和数据库
    cache_key = f"content:{content_id}"
    
    # 写入数据库
    await db.save_content(content_id, data)
    
    # 写入缓存
    cache.set(cache_key, data, expire=3600)
```

**3. Write-Behind（写回）**

```python
import asyncio
from queue import Queue

write_queue = Queue()

async def save_content_async(content_id: int, data: dict):
    # 1. 立即写入缓存
    cache_key = f"content:{content_id}"
    cache.set(cache_key, data, expire=3600)
    
    # 2. 加入写队列
    write_queue.put((content_id, data))

async def flush_write_queue():
    """后台任务：批量写入数据库"""
    while True:
        batch = []
        while not write_queue.empty() and len(batch) < 100:
            batch.append(write_queue.get())
        
        if batch:
            await db.batch_save_contents(batch)
        
        await asyncio.sleep(5)
```

## 4. 会话管理

### 4.1 分布式会话

**Redis 会话存储**

```python
# backend/core/session_manager.py
import uuid
from datetime import datetime, timedelta

class SessionManager:
    def __init__(self, cache_manager):
        self.cache = cache_manager
        self.session_prefix = "session:"
        self.default_expire = 7 * 24 * 3600  # 7天
    
    def create_session(self, user_id: int, user_data: dict) -> str:
        """创建会话"""
        session_id = str(uuid.uuid4())
        session_key = f"{self.session_prefix}{session_id}"
        
        session_data = {
            "user_id": user_id,
            "user_data": user_data,
            "created_at": datetime.now().isoformat(),
            "last_active": datetime.now().isoformat()
        }
        
        self.cache.set(session_key, session_data, self.default_expire)
        return session_id
    
    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话"""
        session_key = f"{self.session_prefix}{session_id}"
        session_data = self.cache.get(session_key)
        
        if session_data:
            # 更新最后活跃时间
            session_data["last_active"] = datetime.now().isoformat()
            self.cache.set(session_key, session_data, self.default_expire)
        
        return session_data
    
    def delete_session(self, session_id: str):
        """删除会话"""
        session_key = f"{self.session_prefix}{session_id}"
        self.cache.delete(session_key)
```

### 4.2 JWT Token 无状态方案

```python
# 使用 JWT 实现无状态认证
# Token 中包含所有必要信息
# 不需要服务器端存储会话
# 天然支持水平扩展
```

## 5. 消息队列

### 5.1 异步任务处理

**使用 Celery + Redis**

```python
# backend/core/celery_app.py
from celery import Celery

celery_app = Celery(
    'autograph',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/1'
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
)

# 异步任务示例
@celery_app.task
def generate_content_async(content_id: int, params: dict):
    """异步生成内容"""
    # AI 内容生成逻辑
    result = ai_service.generate(params)
    
    # 保存结果
    db.save_content(content_id, result)
    
    return result

# 调用异步任务
task = generate_content_async.delay(123, {"title": "Test"})
```

### 5.2 消息队列架构

```
┌─────────────┐
│   生产者     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Redis/RabbitMQ│
└──────┬──────┘
       │
       ├─────────────┬─────────────┐
       │             │             │
       ▼             ▼             ▼
┌──────────┐   ┌──────────┐   ┌──────────┐
│ 消费者1   │   │ 消费者2   │   │ 消费者3   │
└──────────┘   └──────────┘   └──────────┘
```

## 6. 文件存储

### 6.1 对象存储

**使用 MinIO 分布式存储**

```python
# backend/core/storage_manager.py
from minio import Minio

class StorageManager:
    def __init__(self):
        self.client = Minio(
            "minio.example.com:9000",
            access_key="ACCESS_KEY",
            secret_key="SECRET_KEY",
            secure=True
        )
    
    def upload_file(self, bucket: str, object_name: str, file_path: str):
        """上传文件"""
        self.client.fput_object(bucket, object_name, file_path)
    
    def download_file(self, bucket: str, object_name: str, file_path: str):
        """下载文件"""
        self.client.fget_object(bucket, object_name, file_path)
    
    def get_presigned_url(self, bucket: str, object_name: str, expires: int = 3600):
        """获取预签名 URL"""
        return self.client.presigned_get_object(bucket, object_name, expires=timedelta(seconds=expires))
```

## 7. 监控和日志

### 7.1 分布式日志收集

**ELK Stack (Elasticsearch + Logstash + Kibana)**

```yaml
# docker-compose.yml
version: '3'
services:
  elasticsearch:
    image: elasticsearch:7.14.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"
  
  logstash:
    image: logstash:7.14.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
    ports:
      - "5000:5000"
  
  kibana:
    image: kibana:7.14.0
    ports:
      - "5601:5601"
```

### 7.2 分布式追踪

**使用 OpenTelemetry**

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter

# 配置追踪
trace.set_tracer_provider(TracerProvider())
jaeger_exporter = JaegerExporter(
    agent_host_name="localhost",
    agent_port=6831,
)
trace.get_tracer_provider().add_span_processor(
    BatchSpanProcessor(jaeger_exporter)
)

tracer = trace.get_tracer(__name__)

# 使用追踪
@tracer.start_as_current_span("generate_content")
async def generate_content(params):
    # 业务逻辑
    pass
```

## 8. 部署架构

### 8.1 多区域部署

```
┌─────────────────────────────────────────────────┐
│              全局负载均衡 (DNS/CDN)               │
└────────────┬────────────────────┬────────────────┘
             │                    │
    ┌────────▼────────┐  ┌────────▼────────┐
    │   区域 A (北京)  │  │   区域 B (上海)  │
    │                 │  │                 │
    │  ┌───────────┐  │  │  ┌───────────┐  │
    │  │ 负载均衡  │  │  │  │ 负载均衡  │  │
    │  └─────┬─────┘  │  │  └─────┬─────┘  │
    │        │        │  │        │        │
    │  ┌─────┴─────┐  │  │  ┌─────┴─────┐  │
    │  │应用服务器  │  │  │  │应用服务器  │  │
    │  │  x3台     │  │  │  │  x3台     │  │
    │  └───────────┘  │  │  └───────────┘  │
    │                 │  │                 │
    │  ┌───────────┐  │  │  ┌───────────┐  │
    │  │  数据库   │  │  │  │  数据库   │  │
    │  │  主从复制  │  │  │  │  主从复制  │  │
    │  └───────────┘  │  │  └───────────┘  │
    └─────────────────┘  └─────────────────┘
```

### 8.2 容器化部署

**Kubernetes 部署配置**

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: autograph-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: autograph-backend
  template:
    metadata:
      labels:
        app: autograph-backend
    spec:
      containers:
      - name: backend
        image: autograph/backend:latest
        ports:
        - containerPort: 8888
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: autograph-backend-service
spec:
  selector:
    app: autograph-backend
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8888
  type: LoadBalancer
```

## 9. 扩展性最佳实践

### 9.1 无状态设计

- 应用服务器不存储会话状态
- 使用 Redis 或 JWT 管理会话
- 任何服务器都可以处理任何请求

### 9.2 数据库优化

- 使用连接池
- 实施读写分离
- 添加适当索引
- 定期清理历史数据

### 9.3 缓存优化

- 缓存热点数据
- 设置合理的过期时间
- 使用缓存预热
- 防止缓存雪崩

### 9.4 异步处理

- 耗时操作使用消息队列
- 批量操作异步处理
- 定时任务分布式调度

### 9.5 监控告警

- 实时监控系统指标
- 设置合理的告警阈值
- 日志集中管理
- 分布式追踪

## 10. 性能指标

### 10.1 扩展性指标

| 指标 | 单机 | 3节点集群 | 目标 |
|------|------|----------|------|
| QPS | 1000 | 3000 | 线性扩展 |
| 响应时间 | 100ms | 100ms | 保持稳定 |
| 并发用户 | 500 | 1500 | 线性扩展 |
| 可用性 | 99% | 99.9% | 提升 |

### 10.2 容量规划

- 单台服务器支持 500 并发用户
- 数据库主库支持 1000 QPS 写入
- 从库支持 5000 QPS 读取
- Redis 支持 10000 QPS

## 总结

通过实施负载均衡、数据库读写分离、缓存策略和分布式部署，Autograph.ai 系统可以实现水平扩展，支持更高的并发和更大的数据量。关键是保持应用的无状态设计，合理使用缓存和异步处理，并建立完善的监控体系。
