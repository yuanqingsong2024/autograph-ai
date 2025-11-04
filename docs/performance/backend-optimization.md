# 后端性能优化文档

## 概述

本文档详细说明 Autograph.ai 后端 API 的性能优化策略，涵盖数据库优化、异步处理、缓存策略和 API 优化等关键领域。

## 1. 数据库优化

### 1.1 索引优化

**创建合适的索引**
```python
# models/user.py
from sqlalchemy import Index

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100), unique=True, index=True)
    created_at = Column(DateTime, index=True)
    
    # 复合索引
    __table_args__ = (
        Index('idx_user_status_created', 'status', 'created_at'),
    )
```

**索引使用原则**
- 为经常查询的字段创建索引
- 为外键创建索引
- 避免过多索引（影响写入性能）
- 使用复合索引优化多条件查询
- 定期分析索引使用情况

**查询索引使用情况**
```sql
-- SQLite
EXPLAIN QUERY PLAN SELECT * FROM users WHERE username = 'test';

-- PostgreSQL
EXPLAIN ANALYZE SELECT * FROM users WHERE username = 'test';
```

### 1.2 查询优化

**使用 select 指定字段**
```python
# 不好：查询所有字段
users = db.query(User).all()

# 好：只查询需要的字段
users = db.query(User.id, User.username, User.email).all()
```

**避免 N+1 查询问题**
```python
# 不好：N+1 查询
users = db.query(User).all()
for user in users:
    posts = user.posts  # 每次都查询数据库

# 好：使用 joinedload
from sqlalchemy.orm import joinedload

users = db.query(User).options(joinedload(User.posts)).all()
for user in users:
    posts = user.posts  # 已经加载，不再查询
```

**使用分页**
```python
# routers/content.py
@router.get("/contents")
async def get_contents(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    offset = (page - 1) * page_size
    
    contents = db.query(Content)\
        .offset(offset)\
        .limit(page_size)\
        .all()
    
    total = db.query(Content).count()
    
    return {
        "data": contents,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size
        }
    }
```

**批量操作**
```python
# 不好：逐条插入
for item in items:
    db.add(Content(**item))
    db.commit()

# 好：批量插入
db.bulk_insert_mappings(Content, items)
db.commit()
```

### 1.3 连接池配置

**SQLAlchemy 连接池**
```python
# database/connection.py
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,          # 连接池大小
    max_overflow=20,       # 最大溢出连接数
    pool_timeout=30,       # 获取连接超时时间
    pool_recycle=3600,     # 连接回收时间（秒）
    pool_pre_ping=True,    # 连接前检查
    echo=False             # 不打印 SQL（生产环境）
)
```

**连接池监控**
```python
# utils/db_monitor.py
def monitor_connection_pool(engine):
    pool = engine.pool
    return {
        "size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "total": pool.size() + pool.overflow()
    }
```

### 1.4 数据库缓存

**查询结果缓存**
```python
# utils/query_cache.py
from functools import lru_cache
import hashlib
import json

class QueryCache:
    def __init__(self):
        self.cache = {}
        self.ttl = 300  # 5分钟
    
    def get_cache_key(self, query, params):
        key_str = f"{query}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, query, params):
        key = self.get_cache_key(query, params)
        if key in self.cache:
            data, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl:
                return data
            else:
                del self.cache[key]
        return None
    
    def set(self, query, params, data):
        key = self.get_cache_key(query, params)
        self.cache[key] = (data, time.time())

query_cache = QueryCache()
```

## 2. 异步处理

### 2.1 异步路由

**使用 async/await**
```python
# routers/ai_generation.py
from fastapi import APIRouter
import asyncio

router = APIRouter()

@router.post("/generate")
async def generate_content(request: GenerateRequest):
    # 异步调用 AI API
    content = await call_ai_api(request.prompt)
    
    # 异步保存到数据库
    await save_content_async(content)
    
    return {"data": content}

async def call_ai_api(prompt: str):
    async with aiohttp.ClientSession() as session:
        async with session.post(AI_API_URL, json={"prompt": prompt}) as resp:
            return await resp.json()
```

**并发处理**
```python
@router.post("/batch-generate")
async def batch_generate(requests: List[GenerateRequest]):
    # 并发生成多个内容
    tasks = [generate_single(req) for req in requests]
    results = await asyncio.gather(*tasks)
    
    return {"data": results}

async def generate_single(request: GenerateRequest):
    return await call_ai_api(request.prompt)
```

### 2.2 后台任务

**FastAPI BackgroundTasks**
```python
from fastapi import BackgroundTasks

@router.post("/publish")
async def publish_content(
    content_id: int,
    background_tasks: BackgroundTasks
):
    # 立即返回响应
    background_tasks.add_task(publish_to_platform, content_id)
    background_tasks.add_task(send_notification, content_id)
    
    return {"message": "发布任务已提交"}

def publish_to_platform(content_id: int):
    # 耗时的发布操作
    content = get_content(content_id)
    platform_api.publish(content)
    
def send_notification(content_id: int):
    # 发送通知
    user = get_user_by_content(content_id)
    send_email(user.email, "内容已发布")
```

### 2.3 任务队列（可选）

**Celery 集成**
```python
# celery_app.py
from celery import Celery

celery_app = Celery(
    'autograph',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/1'
)

@celery_app.task
def generate_content_task(prompt: str):
    """异步生成内容任务"""
    content = call_ai_api_sync(prompt)
    save_content(content)
    return content

@celery_app.task
def publish_content_task(content_id: int, platform: str):
    """异步发布任务"""
    content = get_content(content_id)
    result = publish_to_platform(content, platform)
    update_publish_status(content_id, result)
    return result
```

**使用任务队列**
```python
@router.post("/generate-async")
async def generate_async(request: GenerateRequest):
    # 提交任务到队列
    task = generate_content_task.delay(request.prompt)
    
    return {
        "task_id": task.id,
        "status": "pending"
    }

@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    task = celery_app.AsyncResult(task_id)
    
    return {
        "task_id": task_id,
        "status": task.status,
        "result": task.result if task.ready() else None
    }
```

## 3. 缓存策略

### 3.1 内存缓存

**使用 functools.lru_cache**
```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_user_permissions(user_id: int):
    """缓存用户权限"""
    return db.query(Permission).filter_by(user_id=user_id).all()

@lru_cache(maxsize=256)
def get_platform_config(platform: str):
    """缓存平台配置"""
    return db.query(PlatformConfig).filter_by(platform=platform).first()
```

**自定义缓存装饰器**
```python
# utils/cache_decorator.py
import time
from functools import wraps

def cache_result(ttl=300):
    """缓存函数结果装饰器"""
    def decorator(func):
        cache = {}
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            key = str(args) + str(kwargs)
            
            # 检查缓存
            if key in cache:
                result, timestamp = cache[key]
                if time.time() - timestamp < ttl:
                    return result
                else:
                    del cache[key]
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache[key] = (result, time.time())
            
            return result
        
        return wrapper
    return decorator

# 使用示例
@cache_result(ttl=600)
def get_statistics():
    return db.query(Content).count()
```

### 3.2 Redis 缓存

**Redis 配置**
```python
# utils/redis_client.py
import redis
import json

class RedisCache:
    def __init__(self):
        self.client = redis.Redis(
            host='localhost',
            port=6379,
            db=0,
            decode_responses=True
        )
    
    def get(self, key: str):
        value = self.client.get(key)
        return json.loads(value) if value else None
    
    def set(self, key: str, value, ttl: int = 300):
        self.client.setex(key, ttl, json.dumps(value))
    
    def delete(self, key: str):
        self.client.delete(key)
    
    def exists(self, key: str):
        return self.client.exists(key)

redis_cache = RedisCache()
```

**API 响应缓存**
```python
# middleware/cache_middleware.py
from fastapi import Request, Response
from utils.redis_client import redis_cache
import hashlib

async def cache_middleware(request: Request, call_next):
    # 只缓存 GET 请求
    if request.method != "GET":
        return await call_next(request)
    
    # 生成缓存键
    cache_key = f"api:{request.url.path}:{request.url.query}"
    
    # 检查缓存
    cached_response = redis_cache.get(cache_key)
    if cached_response:
        return Response(
            content=cached_response,
            media_type="application/json",
            headers={"X-Cache": "HIT"}
        )
    
    # 执行请求
    response = await call_next(request)
    
    # 缓存响应（仅成功响应）
    if response.status_code == 200:
        redis_cache.set(cache_key, response.body, ttl=300)
    
    return response
```

### 3.3 缓存失效策略

**主动失效**
```python
@router.post("/contents")
async def create_content(content: ContentCreate):
    # 创建内容
    new_content = Content(**content.dict())
    db.add(new_content)
    db.commit()
    
    # 清除相关缓存
    redis_cache.delete("api:/api/contents")
    redis_cache.delete(f"content:{new_content.id}")
    
    return {"data": new_content}

@router.put("/contents/{content_id}")
async def update_content(content_id: int, content: ContentUpdate):
    # 更新内容
    db.query(Content).filter_by(id=content_id).update(content.dict())
    db.commit()
    
    # 清除缓存
    redis_cache.delete(f"content:{content_id}")
    redis_cache.delete("api:/api/contents")
    
    return {"message": "更新成功"}
```

## 4. API 优化

### 4.1 响应压缩

**Gzip 压缩**
```python
# main.py
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI()

# 添加 Gzip 压缩中间件
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

### 4.2 请求限流

**速率限制**
```python
# middleware/rate_limit.py
from fastapi import Request, HTTPException
from collections import defaultdict
import time

class RateLimiter:
    def __init__(self, requests: int = 100, window: int = 60):
        self.requests = requests
        self.window = window
        self.clients = defaultdict(list)
    
    def is_allowed(self, client_id: str) -> bool:
        now = time.time()
        
        # 清理过期记录
        self.clients[client_id] = [
            req_time for req_time in self.clients[client_id]
            if now - req_time < self.window
        ]
        
        # 检查请求数
        if len(self.clients[client_id]) >= self.requests:
            return False
        
        # 记录请求
        self.clients[client_id].append(now)
        return True

rate_limiter = RateLimiter(requests=100, window=60)

async def rate_limit_middleware(request: Request, call_next):
    client_id = request.client.host
    
    if not rate_limiter.is_allowed(client_id):
        raise HTTPException(status_code=429, detail="请求过于频繁")
    
    return await call_next(request)
```

### 4.3 数据分页和过滤

**高效分页**
```python
# utils/pagination.py
from typing import Generic, TypeVar, List
from pydantic import BaseModel

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    data: List[T]
    page: int
    page_size: int
    total: int
    total_pages: int

def paginate(query, page: int, page_size: int):
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return PaginatedResponse(
        data=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=(total + page_size - 1) // page_size
    )

# 使用示例
@router.get("/contents")
async def get_contents(
    page: int = 1,
    page_size: int = 20,
    status: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Content)
    
    # 过滤
    if status:
        query = query.filter(Content.status == status)
    
    # 排序
    query = query.order_by(Content.created_at.desc())
    
    # 分页
    return paginate(query, page, page_size)
```

### 4.4 批量操作 API

**批量查询**
```python
@router.post("/contents/batch")
async def get_contents_batch(content_ids: List[int], db: Session = Depends(get_db)):
    contents = db.query(Content).filter(Content.id.in_(content_ids)).all()
    return {"data": contents}
```

**批量创建**
```python
@router.post("/contents/bulk-create")
async def bulk_create_contents(
    contents: List[ContentCreate],
    db: Session = Depends(get_db)
):
    # 批量插入
    content_dicts = [content.dict() for content in contents]
    db.bulk_insert_mappings(Content, content_dicts)
    db.commit()
    
    return {"message": f"成功创建 {len(contents)} 条内容"}
```

### 4.5 字段选择

**动态字段选择**
```python
@router.get("/contents/{content_id}")
async def get_content(
    content_id: int,
    fields: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Content).filter_by(id=content_id)
    
    # 如果指定了字段，只查询这些字段
    if fields:
        field_list = fields.split(',')
        columns = [getattr(Content, f) for f in field_list if hasattr(Content, f)]
        query = db.query(*columns).filter_by(id=content_id)
    
    content = query.first()
    
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")
    
    return {"data": content}
```

## 5. 性能监控

### 5.1 请求日志

**详细请求日志**
```python
# middleware/logging_middleware.py
import time
import logging

logger = logging.getLogger(__name__)

async def logging_middleware(request: Request, call_next):
    start_time = time.time()
    
    # 记录请求信息
    logger.info(f"Request: {request.method} {request.url}")
    
    # 执行请求
    response = await call_next(request)
    
    # 计算处理时间
    process_time = time.time() - start_time
    
    # 记录响应信息
    logger.info(
        f"Response: {response.status_code} - "
        f"{process_time:.3f}s - "
        f"{request.method} {request.url.path}"
    )
    
    # 添加响应头
    response.headers["X-Process-Time"] = str(process_time)
    
    return response
```

### 5.2 慢查询监控

**数据库查询监控**
```python
# utils/db_monitor.py
import time
import logging
from sqlalchemy import event
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    conn.info.setdefault('query_start_time', []).append(time.time())

@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    total_time = time.time() - conn.info['query_start_time'].pop()
    
    # 记录慢查询（超过 1 秒）
    if total_time > 1.0:
        logger.warning(
            f"Slow query detected: {total_time:.3f}s\n"
            f"SQL: {statement}\n"
            f"Params: {parameters}"
        )
```

### 5.3 性能指标

**API 性能指标**
```python
# utils/metrics.py
from collections import defaultdict
import time

class PerformanceMetrics:
    def __init__(self):
        self.request_count = defaultdict(int)
        self.response_times = defaultdict(list)
        self.error_count = defaultdict(int)
    
    def record_request(self, endpoint: str, duration: float, status_code: int):
        self.request_count[endpoint] += 1
        self.response_times[endpoint].append(duration)
        
        if status_code >= 400:
            self.error_count[endpoint] += 1
    
    def get_stats(self, endpoint: str):
        times = self.response_times[endpoint]
        if not times:
            return None
        
        times_sorted = sorted(times)
        count = len(times)
        
        return {
            "count": self.request_count[endpoint],
            "avg_time": sum(times) / count,
            "p50": times_sorted[count // 2],
            "p95": times_sorted[int(count * 0.95)],
            "p99": times_sorted[int(count * 0.99)],
            "error_rate": self.error_count[endpoint] / self.request_count[endpoint]
        }

metrics = PerformanceMetrics()
```

## 6. 最佳实践

### 6.1 数据库最佳实践

**使用连接上下文管理器**
```python
from contextlib import contextmanager

@contextmanager
def get_db_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# 使用
with get_db_session() as db:
    user = db.query(User).first()
```

**避免在循环中查询**
```python
# 不好
for user_id in user_ids:
    user = db.query(User).filter_by(id=user_id).first()
    process_user(user)

# 好
users = db.query(User).filter(User.id.in_(user_ids)).all()
for user in users:
    process_user(user)
```

### 6.2 API 设计最佳实践

**使用合适的 HTTP 方法**
- GET: 查询数据（幂等）
- POST: 创建数据
- PUT: 完整更新数据（幂等）
- PATCH: 部分更新数据
- DELETE: 删除数据（幂等）

**返回合适的状态码**
```python
@router.post("/contents")
async def create_content(content: ContentCreate):
    new_content = Content(**content.dict())
    db.add(new_content)
    db.commit()
    
    return JSONResponse(
        status_code=201,  # Created
        content={"data": new_content}
    )

@router.delete("/contents/{content_id}")
async def delete_content(content_id: int):
    content = db.query(Content).filter_by(id=content_id).first()
    
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")
    
    db.delete(content)
    db.commit()
    
    return Response(status_code=204)  # No Content
```

### 6.3 错误处理最佳实践

**统一错误响应**
```python
# utils/error_handler.py
from fastapi import Request
from fastapi.responses import JSONResponse

async def error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": str(exc),
                "type": type(exc).__name__,
                "path": request.url.path
            }
        }
    )

# 注册错误处理器
app.add_exception_handler(Exception, error_handler)
```

**自定义异常**
```python
class BusinessException(Exception):
    def __init__(self, message: str, code: int = 400):
        self.message = message
        self.code = code

@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    return JSONResponse(
        status_code=exc.code,
        content={"error": {"message": exc.message}}
    )
```

## 7. 性能基准

### 7.1 当前性能指标

**API 响应时间**
- 简单查询: < 50ms
- 复杂查询: < 200ms
- 写入操作: < 100ms
- AI 生成: < 3s

**数据库性能**
- 查询响应时间: < 100ms
- 连接池利用率: < 70%
- 慢查询数量: < 1%

**系统资源**
- CPU 使用率: < 60%
- 内存使用率: < 70%
- 数据库连接数: < 50

### 7.2 优化目标

**响应时间优化**
- 简单查询: < 30ms
- 复杂查询: < 150ms
- 写入操作: < 80ms
- AI 生成: < 2s

**并发能力**
- 支持 1000+ 并发请求
- 99% 请求在 500ms 内完成
- 错误率 < 0.1%

## 8. 总结

通过实施以上优化策略，Autograph.ai 后端 API 可以实现：

- **响应速度提升 40%+**：通过数据库优化和缓存策略
- **并发能力提升 3-5 倍**：通过异步处理和连接池优化
- **资源利用率降低 30%+**：通过查询优化和批量操作
- **系统稳定性显著提升**：通过限流和错误处理

持续监控性能指标，根据实际负载情况调整优化策略，确保系统始终保持最佳性能状态。
