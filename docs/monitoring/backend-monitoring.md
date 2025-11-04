# 后端监控文档

## 概述

Autograph.ai 后端监控系统提供日志记录、请求追踪、数据库监控和系统健康检查功能。

## 1. 日志配置

### 1.1 日志级别

- DEBUG：调试信息
- INFO：一般信息
- WARNING：警告信息
- ERROR：错误信息
- CRITICAL：严重错误

### 1.2 日志配置示例

```python
import logging
from logging.handlers import RotatingFileHandler
import os

# 创建日志目录
os.makedirs('logs', exist_ok=True)

# 配置日志格式
log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
date_format = '%Y-%m-%d %H:%M:%S'

# 配置根日志记录器
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    datefmt=date_format
)

# 文件处理器（自动轮转）
file_handler = RotatingFileHandler(
    'logs/app.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=10,
    encoding='utf-8'
)
file_handler.setFormatter(logging.Formatter(log_format, date_format))

# 错误日志文件
error_handler = RotatingFileHandler(
    'logs/error.log',
    maxBytes=10*1024*1024,
    backupCount=10,
    encoding='utf-8'
)
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(logging.Formatter(log_format, date_format))

# 添加处理器
logger = logging.getLogger()
logger.addHandler(file_handler)
logger.addHandler(error_handler)
```

### 1.3 结构化日志

```python
import json
import logging

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            'timestamp': self.formatTime(record, self.datefmt),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # 添加异常信息
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # 添加自定义字段
        if hasattr(record, 'user_id'):
            log_data['user_id'] = record.user_id
        if hasattr(record, 'request_id'):
            log_data['request_id'] = record.request_id
            
        return json.dumps(log_data, ensure_ascii=False)

# 使用 JSON 格式化器
json_handler = RotatingFileHandler('logs/app.json', maxBytes=10*1024*1024, backupCount=10)
json_handler.setFormatter(JSONFormatter())
logger.addHandler(json_handler)
```

## 2. 请求日志

### 2.1 请求中间件

```python
from fastapi import Request
import time
import logging

logger = logging.getLogger(__name__)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    # 生成请求 ID
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    # 记录请求开始
    start_time = time.time()
    logger.info(
        f"Request started",
        extra={
            'request_id': request_id,
            'method': request.method,
            'url': str(request.url),
            'client_ip': request.client.host,
            'user_agent': request.headers.get('user-agent')
        }
    )
    
    # 处理请求
    try:
        response = await call_next(request)
        
        # 计算处理时间
        process_time = time.time() - start_time
        
        # 记录请求完成
        logger.info(
            f"Request completed",
            extra={
                'request_id': request_id,
                'status_code': response.status_code,
                'process_time': f"{process_time:.3f}s"
            }
        )
        
        # 添加响应头
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.3f}"
        
        return response
        
    except Exception as e:
        # 记录错误
        process_time = time.time() - start_time
        logger.error(
            f"Request failed: {str(e)}",
            extra={
                'request_id': request_id,
                'process_time': f"{process_time:.3f}s"
            },
            exc_info=True
        )
        raise
```

### 2.2 慢请求监控

```python
SLOW_REQUEST_THRESHOLD = 3.0  # 3秒

@app.middleware("http")
async def monitor_slow_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    if process_time > SLOW_REQUEST_THRESHOLD:
        logger.warning(
            f"Slow request detected",
            extra={
                'url': str(request.url),
                'method': request.method,
                'process_time': f"{process_time:.3f}s",
                'threshold': f"{SLOW_REQUEST_THRESHOLD}s"
            }
        )
    
    return response
```

## 3. 数据库监控

### 3.1 查询性能监控

```python
import time
import logging

logger = logging.getLogger(__name__)

class DatabaseMonitor:
    def __init__(self, slow_query_threshold=1.0):
        self.slow_query_threshold = slow_query_threshold
    
    def monitor_query(self, query, params=None):
        """监控数据库查询性能"""
        start_time = time.time()
        
        try:
            # 执行查询
            result = self.execute_query(query, params)
            
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # 记录慢查询
            if execution_time > self.slow_query_threshold:
                logger.warning(
                    f"Slow query detected",
                    extra={
                        'query': query[:200],  # 截断长查询
                        'execution_time': f"{execution_time:.3f}s",
                        'threshold': f"{self.slow_query_threshold}s"
                    }
                )
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                f"Query failed: {str(e)}",
                extra={
                    'query': query[:200],
                    'execution_time': f"{execution_time:.3f}s"
                },
                exc_info=True
            )
            raise
```

### 3.2 连接池监控

```python
from sqlalchemy import event, create_engine
from sqlalchemy.pool import Pool

@event.listens_for(Pool, "connect")
def receive_connect(dbapi_conn, connection_record):
    logger.debug("Database connection established")

@event.listens_for(Pool, "checkout")
def receive_checkout(dbapi_conn, connection_record, connection_proxy):
    logger.debug("Connection checked out from pool")

@event.listens_for(Pool, "checkin")
def receive_checkin(dbapi_conn, connection_record):
    logger.debug("Connection returned to pool")

def monitor_connection_pool(engine):
    """监控连接池状态"""
    pool = engine.pool
    
    metrics = {
        'pool_size': pool.size(),
        'checked_in': pool.checkedin(),
        'checked_out': pool.checkedout(),
        'overflow': pool.overflow(),
        'total_connections': pool.size() + pool.overflow()
    }
    
    logger.info("Connection pool status", extra=metrics)
    
    # 检查连接池是否接近上限
    if metrics['checked_out'] / metrics['pool_size'] > 0.8:
        logger.warning("Connection pool usage is high", extra=metrics)
    
    return metrics
```

### 3.3 数据库健康检查

```python
async def check_database_health():
    """检查数据库健康状态"""
    try:
        # 测试连接
        result = db_manager.test_connection()
        
        if not result:
            logger.error("Database health check failed: connection test failed")
            return {
                'status': 'unhealthy',
                'message': 'Database connection failed'
            }
        
        # 检查响应时间
        start_time = time.time()
        db_manager.execute_query("SELECT 1")
        response_time = time.time() - start_time
        
        if response_time > 1.0:
            logger.warning(f"Database response time is slow: {response_time:.3f}s")
        
        return {
            'status': 'healthy',
            'response_time': f"{response_time:.3f}s"
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}", exc_info=True)
        return {
            'status': 'unhealthy',
            'error': str(e)
        }
```

## 4. API 监控

### 4.1 端点性能监控

```python
from functools import wraps
import time

def monitor_endpoint(func):
    """装饰器：监控 API 端点性能"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        endpoint_name = func.__name__
        
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            logger.info(
                f"Endpoint executed successfully",
                extra={
                    'endpoint': endpoint_name,
                    'execution_time': f"{execution_time:.3f}s"
                }
            )
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                f"Endpoint failed: {str(e)}",
                extra={
                    'endpoint': endpoint_name,
                    'execution_time': f"{execution_time:.3f}s"
                },
                exc_info=True
            )
            raise
    
    return wrapper

# 使用示例
@app.post("/api/content/generate")
@monitor_endpoint
async def generate_content(request: ContentRequest):
    # 业务逻辑
    pass
```

### 4.2 错误率监控

```python
from collections import defaultdict
import threading

class ErrorRateMonitor:
    def __init__(self, window_size=60):
        self.window_size = window_size  # 时间窗口（秒）
        self.errors = defaultdict(list)
        self.requests = defaultdict(list)
        self.lock = threading.Lock()
    
    def record_request(self, endpoint):
        """记录请求"""
        with self.lock:
            current_time = time.time()
            self.requests[endpoint].append(current_time)
            self._cleanup_old_records(endpoint, current_time)
    
    def record_error(self, endpoint):
        """记录错误"""
        with self.lock:
            current_time = time.time()
            self.errors[endpoint].append(current_time)
            self._cleanup_old_records(endpoint, current_time)
    
    def _cleanup_old_records(self, endpoint, current_time):
        """清理过期记录"""
        cutoff_time = current_time - self.window_size
        self.requests[endpoint] = [t for t in self.requests[endpoint] if t > cutoff_time]
        self.errors[endpoint] = [t for t in self.errors[endpoint] if t > cutoff_time]
    
    def get_error_rate(self, endpoint):
        """获取错误率"""
        with self.lock:
            total_requests = len(self.requests[endpoint])
            total_errors = len(self.errors[endpoint])
            
            if total_requests == 0:
                return 0.0
            
            return total_errors / total_requests
    
    def check_error_rate(self, endpoint, threshold=0.05):
        """检查错误率是否超过阈值"""
        error_rate = self.get_error_rate(endpoint)
        
        if error_rate > threshold:
            logger.warning(
                f"High error rate detected",
                extra={
                    'endpoint': endpoint,
                    'error_rate': f"{error_rate:.2%}",
                    'threshold': f"{threshold:.2%}"
                }
            )
            return True
        
        return False

# 全局错误率监控器
error_rate_monitor = ErrorRateMonitor()
```

## 5. 系统监控

### 5.1 系统资源监控

```python
import psutil
import logging

logger = logging.getLogger(__name__)

def monitor_system_resources():
    """监控系统资源使用情况"""
    # CPU 使用率
    cpu_percent = psutil.cpu_percent(interval=1)
    
    # 内存使用情况
    memory = psutil.virtual_memory()
    memory_percent = memory.percent
    memory_available = memory.available / (1024 ** 3)  # GB
    
    # 磁盘使用情况
    disk = psutil.disk_usage('/')
    disk_percent = disk.percent
    disk_free = disk.free / (1024 ** 3)  # GB
    
    metrics = {
        'cpu_percent': cpu_percent,
        'memory_percent': memory_percent,
        'memory_available_gb': f"{memory_available:.2f}",
        'disk_percent': disk_percent,
        'disk_free_gb': f"{disk_free:.2f}"
    }
    
    logger.info("System resources", extra=metrics)
    
    # 检查资源使用是否过高
    if cpu_percent > 80:
        logger.warning(f"High CPU usage: {cpu_percent}%")
    
    if memory_percent > 90:
        logger.warning(f"High memory usage: {memory_percent}%")
    
    if disk_percent > 85:
        logger.warning(f"High disk usage: {disk_percent}%")
    
    return metrics
```

### 5.2 应用健康检查

```python
@app.get("/api/health")
async def health_check():
    """应用健康检查端点"""
    health_status = {
        'status': 'healthy',
        'timestamp': time.time(),
        'checks': {}
    }
    
    # 检查数据库
    db_health = await check_database_health()
    health_status['checks']['database'] = db_health
    
    # 检查系统资源
    system_resources = monitor_system_resources()
    health_status['checks']['system'] = system_resources
    
    # 检查外部服务（如果有）
    # external_health = await check_external_services()
    # health_status['checks']['external'] = external_health
    
    # 判断整体健康状态
    if db_health['status'] != 'healthy':
        health_status['status'] = 'unhealthy'
    
    return health_status
```

## 6. 告警配置

### 6.1 告警规则

```python
class AlertManager:
    def __init__(self):
        self.alert_rules = {
            'slow_request': {
                'threshold': 3.0,
                'action': self.send_slow_request_alert
            },
            'high_error_rate': {
                'threshold': 0.05,
                'action': self.send_error_rate_alert
            },
            'high_cpu': {
                'threshold': 80,
                'action': self.send_resource_alert
            },
            'high_memory': {
                'threshold': 90,
                'action': self.send_resource_alert
            }
        }
    
    def check_alerts(self, metric_name, value):
        """检查是否需要触发告警"""
        if metric_name in self.alert_rules:
            rule = self.alert_rules[metric_name]
            if value > rule['threshold']:
                rule['action'](metric_name, value, rule['threshold'])
    
    def send_slow_request_alert(self, metric, value, threshold):
        logger.critical(
            f"ALERT: Slow request detected",
            extra={
                'metric': metric,
                'value': value,
                'threshold': threshold
            }
        )
    
    def send_error_rate_alert(self, metric, value, threshold):
        logger.critical(
            f"ALERT: High error rate detected",
            extra={
                'metric': metric,
                'value': f"{value:.2%}",
                'threshold': f"{threshold:.2%}"
            }
        )
    
    def send_resource_alert(self, metric, value, threshold):
        logger.critical(
            f"ALERT: High resource usage detected",
            extra={
                'metric': metric,
                'value': f"{value}%",
                'threshold': f"{threshold}%"
            }
        )
```

## 7. 日志聚合

### 7.1 日志收集

推荐使用以下工具进行日志收集和分析：

- ELK Stack (Elasticsearch, Logstash, Kibana)
- Grafana Loki
- Fluentd
- Graylog

### 7.2 日志格式化

```python
# 为日志聚合工具格式化日志
class AggregationFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            '@timestamp': self.formatTime(record, '%Y-%m-%dT%H:%M:%S.%fZ'),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'service': 'autograph-backend',
            'environment': os.getenv('ENVIRONMENT', 'production')
        }
        
        # 添加标签
        if hasattr(record, 'tags'):
            log_data['tags'] = record.tags
        
        return json.dumps(log_data)
```

## 8. 最佳实践

### 8.1 日志记录最佳实践

1. 使用结构化日志格式
2. 包含足够的上下文信息
3. 使用适当的日志级别
4. 避免记录敏感信息
5. 实施日志轮转策略

### 8.2 监控最佳实践

1. 监控关键业务指标
2. 设置合理的告警阈值
3. 定期审查监控数据
4. 建立监控仪表板
5. 实施自动化响应

## 9. 相关文档

- [前端监控](./frontend-monitoring.md)
- [系统监控指标](./system-metrics.md)
- [监控工具配置](./monitoring-tools.md)
