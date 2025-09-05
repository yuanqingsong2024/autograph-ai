# Autograph.ai 技术架构概览

## 系统架构图

```mermaid
graph TB
    subgraph "用户层"
        A[Web管理后台]
        B[移动端App]
        C[API客户端]
    end
    
    subgraph "网关层"
        D[Nginx负载均衡]
        E[API Gateway]
        F[认证服务]
    end
    
    subgraph "应用服务层"
        G[数据采集服务]
        H[AI内容生成服务]
        I[多平台发布服务]
        J[管理后台API]
        K[任务调度服务]
    end
    
    subgraph "数据层"
        L[PostgreSQL主库]
        M[Redis缓存]
        N[消息队列]
        O[文件存储]
    end
    
    subgraph "外部服务"
        P[OpenAI API]
        Q[微信公众号API]
        R[微博API]
        S[其他平台API]
        T[数据源网站]
    end
    
    subgraph "监控层"
        U[Prometheus监控]
        V[Grafana可视化]
        W[日志收集]
        X[告警系统]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    F --> I
    F --> J
    F --> K
    
    G --> L
    G --> M
    G --> N
    G --> T
    
    H --> L
    H --> M
    H --> P
    
    I --> L
    I --> M
    I --> N
    I --> Q
    I --> R
    I --> S
    
    J --> L
    J --> M
    
    K --> L
    K --> M
    K --> N
    
    G --> U
    H --> U
    I --> U
    J --> U
    K --> U
    
    U --> V
    U --> W
    U --> X
```

## 核心模块详解

### 1. 数据采集服务 (Data Collector)

**职责**: 从多个数据源自动采集热门内容和趋势信息

**技术栈**:
- **语言**: Python 3.9+
- **框架**: FastAPI + AsyncIO
- **爬虫**: Scrapy + Selenium
- **数据处理**: Pandas + NumPy

**核心功能**:
```python
# 数据采集器架构
class DataCollector:
    def __init__(self):
        self.scrapers = {
            'weibo': WeiboScraper(),
            'twitter': TwitterScraper(),
            'zhihu': ZhihuScraper(),
            'news': NewsAggregator()
        }
        self.filters = ContentFilter()
        self.storage = DataStorage()
    
    async def collect_trending_content(self, keywords: List[str]):
        # 并行采集多个平台数据
        tasks = []
        for platform, scraper in self.scrapers.items():
            task = scraper.scrape(keywords)
            tasks.append(task)
        
        raw_data = await asyncio.gather(*tasks)
        
        # 数据清洗和过滤
        filtered_data = self.filters.process(raw_data)
        
        # 存储到数据库
        await self.storage.save(filtered_data)
        
        return filtered_data
```

**数据流程**:
1. **关键词监控** → 根据配置的关键词定时采集
2. **多源采集** → 同时从微博、Twitter、知乎等平台获取数据
3. **内容过滤** → 去重、质量筛选、敏感词过滤
4. **数据存储** → 结构化存储到PostgreSQL
5. **趋势分析** → 识别热门话题和趋势

### 2. AI内容生成服务 (AI Engine)

**职责**: 基于采集的数据，使用AI模型生成高质量原创内容

**技术栈**:
- **语言**: Python 3.9+
- **框架**: FastAPI + Celery
- **AI模型**: OpenAI GPT-4, Claude-3, 本地Llama
- **NLP库**: spaCy, NLTK, jieba

**架构设计**:
```python
# AI引擎架构
class AIEngine:
    def __init__(self):
        self.models = {
            'primary': OpenAIModel(model='gpt-4'),
            'backup': ClaudeModel(model='claude-3'),
            'local': LlamaModel()
        }
        self.templates = TemplateManager()
        self.optimizer = ContentOptimizer()
    
    async def generate_article(self, 
                             source_data: List[ContentItem],
                             platform: str,
                             style: str) -> GeneratedContent:
        
        # 1. 内容分析和主题提取
        topics = await self.analyze_topics(source_data)
        
        # 2. 选择合适的模板
        template = self.templates.get_template(platform, style)
        
        # 3. 构建生成提示
        prompt = self.build_prompt(topics, template, platform)
        
        # 4. 多模型生成
        candidates = await self.generate_candidates(prompt)
        
        # 5. 选择最佳结果
        best_content = self.select_best_content(candidates)
        
        # 6. 内容优化
        optimized_content = await self.optimizer.optimize(best_content, platform)
        
        return optimized_content
```

**生成流程**:
1. **主题分析** → 从源数据中提取核心主题和关键信息
2. **模板匹配** → 根据平台和风格选择合适的内容模板
3. **提示构建** → 构建针对性的AI生成提示
4. **多模型生成** → 使用多个AI模型并行生成内容
5. **质量评估** → 评估生成内容的质量和相关性
6. **内容优化** → 针对特定平台优化格式和风格

### 3. 多平台发布服务 (Publisher)

**职责**: 将生成的内容自动发布到各个社交媒体平台

**技术栈**:
- **语言**: Python 3.9+ / Node.js 18+
- **框架**: FastAPI + Celery
- **消息队列**: Redis + RabbitMQ
- **任务调度**: Celery Beat

**平台适配器架构**:
```python
# 发布服务架构
class PublisherService:
    def __init__(self):
        self.platforms = {
            'wechat': WechatPublisher(),
            'weibo': WeiboPublisher(),
            'zhihu': ZhihuPublisher(),
            'xiaohongshu': XiaohongshuPublisher()
        }
        self.scheduler = TaskScheduler()
        self.formatter = ContentFormatter()
    
    async def publish_content(self, 
                            content: GeneratedContent,
                            platforms: List[str],
                            schedule_time: Optional[datetime] = None):
        
        # 1. 内容格式化
        formatted_content = {}
        for platform in platforms:
            formatted_content[platform] = self.formatter.format_for_platform(
                content, platform
            )
        
        # 2. 创建发布任务
        tasks = []
        for platform in platforms:
            task = PublishTask(
                platform=platform,
                content=formatted_content[platform],
                scheduled_time=schedule_time or datetime.now()
            )
            tasks.append(task)
        
        # 3. 调度任务
        if schedule_time:
            # 定时发布
            for task in tasks:
                self.scheduler.schedule_task(task)
        else:
            # 立即发布
            results = await self.execute_publish_tasks(tasks)
            return results
```

**发布流程**:
1. **内容适配** → 根据平台特性调整内容格式
2. **权限验证** → 验证平台API访问权限
3. **任务创建** → 创建发布任务并加入队列
4. **定时调度** → 根据设定时间执行发布
5. **状态监控** → 实时监控发布状态和结果
6. **错误处理** → 处理发布失败和重试机制

### 4. 管理后台服务 (Dashboard)

**职责**: 提供用户界面和管理功能

**前端技术栈**:
- **框架**: React 18 + TypeScript
- **UI库**: Ant Design 5.0
- **状态管理**: Zustand
- **构建工具**: Vite
- **图表库**: ECharts

**后端技术栈**:
- **语言**: Python 3.9+
- **框架**: FastAPI
- **ORM**: SQLAlchemy
- **认证**: JWT + OAuth2

**功能模块**:
```typescript
// 前端架构
interface DashboardModules {
  // 内容管理
  contentManagement: {
    contentList: ContentListPage;
    contentEditor: ContentEditorPage;
    templateManager: TemplateManagerPage;
  };
  
  // 任务管理
  taskManagement: {
    taskList: TaskListPage;
    taskScheduler: TaskSchedulerPage;
    taskMonitor: TaskMonitorPage;
  };
  
  // 平台管理
  platformManagement: {
    accountManager: AccountManagerPage;
    apiSettings: ApiSettingsPage;
    publishSettings: PublishSettingsPage;
  };
  
  // 数据分析
  analytics: {
    dashboard: AnalyticsDashboard;
    contentPerformance: PerformanceAnalytics;
    trendAnalysis: TrendAnalysisPage;
  };
  
  // 系统设置
  systemSettings: {
    userManagement: UserManagementPage;
    systemConfig: SystemConfigPage;
    logViewer: LogViewerPage;
  };
}
```

## 数据库设计

### 核心表结构

```sql
-- 内容表
CREATE TABLE contents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    source_platform VARCHAR(50),
    source_url VARCHAR(1000),
    keywords TEXT[],
    category VARCHAR(100),
    status VARCHAR(20) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 发布任务表
CREATE TABLE publish_tasks (
    id SERIAL PRIMARY KEY,
    content_id INTEGER REFERENCES contents(id),
    platform VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    scheduled_time TIMESTAMP,
    published_time TIMESTAMP,
    post_id VARCHAR(200),
    post_url VARCHAR(1000),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 平台账号表
CREATE TABLE platform_accounts (
    id SERIAL PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    account_name VARCHAR(200),
    credentials JSONB,
    status VARCHAR(20) DEFAULT 'active',
    last_used TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 数据源表
CREATE TABLE data_sources (
    id SERIAL PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    keywords TEXT[],
    filters JSONB,
    last_crawled TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW()
);

-- 内容模板表
CREATE TABLE content_templates (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    platform VARCHAR(50),
    template_content TEXT NOT NULL,
    variables JSONB,
    style VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);
```

### 索引优化

```sql
-- 性能优化索引
CREATE INDEX idx_contents_status ON contents(status);
CREATE INDEX idx_contents_created_at ON contents(created_at DESC);
CREATE INDEX idx_contents_keywords ON contents USING GIN(keywords);
CREATE INDEX idx_publish_tasks_status ON publish_tasks(status);
CREATE INDEX idx_publish_tasks_scheduled ON publish_tasks(scheduled_time);
CREATE INDEX idx_platform_accounts_platform ON platform_accounts(platform);
```

## 部署架构

### 容器化部署

```yaml
# docker-compose.production.yml
version: '3.8'

services:
  # 负载均衡
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - dashboard-frontend
      - api-gateway

  # API网关
  api-gateway:
    build: ./api-gateway
    environment:
      - ENVIRONMENT=production
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      - postgres
      - redis

  # 数据采集服务
  data-collector:
    build: ./data-collector
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    deploy:
      replicas: 2
    depends_on:
      - postgres
      - redis

  # AI引擎服务
  ai-engine:
    build: ./ai-engine
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - DATABASE_URL=${DATABASE_URL}
    deploy:
      replicas: 3
    depends_on:
      - postgres
      - redis

  # 发布服务
  publisher:
    build: ./publisher
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    deploy:
      replicas: 2
    depends_on:
      - postgres
      - redis
      - rabbitmq

  # 数据库
  postgres:
    image: postgres:13
    environment:
      - POSTGRES_DB=autograph_ai
      - POSTGRES_USER=${DB_USER}
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data

  # 缓存
  redis:
    image: redis:6-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data

  # 消息队列
  rabbitmq:
    image: rabbitmq:3-management
    environment:
      - RABBITMQ_DEFAULT_USER=${MQ_USER}
      - RABBITMQ_DEFAULT_PASS=${MQ_PASSWORD}
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq

volumes:
  postgres_data:
  redis_data:
  rabbitmq_data:
```

### Kubernetes部署

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-engine
  namespace: autograph-ai
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-engine
  template:
    metadata:
      labels:
        app: ai-engine
    spec:
      containers:
      - name: ai-engine
        image: autograph-ai/ai-engine:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: ai-secret
              key: openai-key
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5

---
apiVersion: v1
kind: Service
metadata:
  name: ai-engine-service
  namespace: autograph-ai
spec:
  selector:
    app: ai-engine
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP

---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ai-engine-hpa
  namespace: autograph-ai
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-engine
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

## 监控和运维

### 监控指标

```yaml
# prometheus/rules.yml
groups:
- name: autograph-ai-alerts
  rules:
  # 服务可用性
  - alert: ServiceDown
    expr: up{job="autograph-ai"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Service {{ $labels.instance }} is down"

  # API响应时间
  - alert: HighResponseTime
    expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High response time detected"

  # AI API调用失败率
  - alert: HighAIAPIFailureRate
    expr: rate(ai_api_requests_failed_total[5m]) / rate(ai_api_requests_total[5m]) > 0.1
    for: 3m
    labels:
      severity: critical
    annotations:
      summary: "AI API failure rate is high"

  # 发布任务失败
  - alert: PublishTasksFailing
    expr: increase(publish_tasks_failed_total[10m]) > 5
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "Multiple publish tasks are failing"
```

### 日志管理

```yaml
# filebeat/filebeat.yml
filebeat.inputs:
- type: container
  paths:
    - '/var/lib/docker/containers/*/*.log'
  processors:
  - add_docker_metadata:
      host: "unix:///var/run/docker.sock"

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  index: "autograph-ai-logs-%{+yyyy.MM.dd}"

logging.level: info
logging.to_files: true
logging.files:
  path: /var/log/filebeat
  name: filebeat
  keepfiles: 7
  permissions: 0644
```

## 安全架构

### 网络安全

```nginx
# nginx/security.conf
# 安全头设置
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:;" always;

# 限制请求大小
client_max_body_size 10M;

# 限制请求频率
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req zone=api burst=20 nodelay;

# 隐藏服务器信息
server_tokens off;
```

### 应用安全

```python
# security/auth.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import datetime, timedelta

class SecurityManager:
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
    
    def create_access_token(self, data: dict):
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str):
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            username: str = payload.get("sub")
            if username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not validate credentials"
                )
            return username
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
```

## 性能优化

### 缓存策略

```python
# cache/redis_cache.py
import redis
import json
from typing import Any, Optional

class CacheManager:
    def __init__(self, redis_url: str):
        self.redis_client = redis.from_url(redis_url)
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        try:
            data = self.redis_client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            print(f"Cache get error: {e}")
            return None
    
    async def set(self, key: str, value: Any, expire: int = 3600):
        """设置缓存数据"""
        try:
            data = json.dumps(value, ensure_ascii=False)
            self.redis_client.setex(key, expire, data)
        except Exception as e:
            print(f"Cache set error: {e}")
    
    async def delete(self, key: str):
        """删除缓存数据"""
        try:
            self.redis_client.delete(key)
        except Exception as e:
            print(f"Cache delete error: {e}")
    
    def cache_decorator(self, expire: int = 3600):
        """缓存装饰器"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                # 生成缓存键
                cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
                
                # 尝试从缓存获取
                cached_result = await self.get(cache_key)
                if cached_result is not None:
                    return cached_result
                
                # 执行函数并缓存结果
                result = await func(*args, **kwargs)
                await self.set(cache_key, result, expire)
                return result
            return wrapper
        return decorator
```

### 数据库优化

```sql
-- 分区表优化
CREATE TABLE contents_partitioned (
    id SERIAL,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    -- 其他字段...
) PARTITION BY RANGE (created_at);

-- 创建月度分区
CREATE TABLE contents_2024_01 PARTITION OF contents_partitioned
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

CREATE TABLE contents_2024_02 PARTITION OF contents_partitioned
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');

-- 自动创建分区的函数
CREATE OR REPLACE FUNCTION create_monthly_partition(table_name text, start_date date)
RETURNS void AS $$
DECLARE
    partition_name text;
    end_date date;
BEGIN
    partition_name := table_name || '_' || to_char(start_date, 'YYYY_MM');
    end_date := start_date + interval '1 month';
    
    EXECUTE format('CREATE TABLE IF NOT EXISTS %I PARTITION OF %I FOR VALUES FROM (%L) TO (%L)',
                   partition_name, table_name, start_date, end_date);
END;
$$ LANGUAGE plpgsql;
```

这个技术架构概览为 Autograph.ai 项目提供了完整的技术实现指导，涵盖了从系统设计到部署运维的各个方面。开发团队可以基于这个架构进行具体的实现和优化。