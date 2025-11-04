# 监控工具配置示例

## 概述

本文档提供 Autograph.ai 系统常用监控工具的配置示例和最佳实践。

## 1. Prometheus 配置

### 1.1 安装 Prometheus

```bash
# 下载 Prometheus
wget https://github.com/prometheus/prometheus/releases/download/v2.45.0/prometheus-2.45.0.linux-amd64.tar.gz

# 解压
tar xvfz prometheus-2.45.0.linux-amd64.tar.gz
cd prometheus-2.45.0.linux-amd64

# 启动
./prometheus --config.file=prometheus.yml
```

### 1.2 Prometheus 配置文件

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'autograph-ai'
    environment: 'production'

# 告警规则文件
rule_files:
  - 'alerts.yml'

# 抓取配置
scrape_configs:
  # 前端应用监控
  - job_name: 'frontend'
    static_configs:
      - targets: ['localhost:5173']
    metrics_path: '/metrics'
    
  # 后端 API 监控
  - job_name: 'backend'
    static_configs:
      - targets: ['localhost:8888']
    metrics_path: '/api/metrics'
    
  # 数据库监控
  - job_name: 'database'
    static_configs:
      - targets: ['localhost:9187']
    
  # 系统监控
  - job_name: 'node'
    static_configs:
      - targets: ['localhost:9100']

# Alertmanager 配置
alerting:
  alertmanagers:
    - static_configs:
        - targets: ['localhost:9093']
```

### 1.3 告警规则配置

```yaml
# alerts.yml
groups:
  - name: api_alerts
    interval: 30s
    rules:
      # API 响应时间告警
      - alert: HighAPIResponseTime
        expr: histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m])) > 3
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "API 响应时间过长"
          description: "{{ $labels.endpoint }} P99 响应时间 {{ $value }}s"
      
      # 错误率告警
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "API 错误率过高"
          description: "错误率 {{ $value | humanizePercentage }}"
      
      # 服务不可用告警
      - alert: ServiceDown
        expr: up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "服务不可用"
          description: "{{ $labels.job }} 服务已停止"

  - name: resource_alerts
    interval: 30s
    rules:
      # CPU 使用率告警
      - alert: HighCPUUsage
        expr: 100 - (avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "CPU 使用率过高"
          description: "{{ $labels.instance }} CPU 使用率 {{ $value }}%"
      
      # 内存使用率告警
      - alert: HighMemoryUsage
        expr: (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100 > 90
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "内存使用率过高"
          description: "{{ $labels.instance }} 内存使用率 {{ $value }}%"
      
      # 磁盘空间告警
      - alert: LowDiskSpace
        expr: (1 - (node_filesystem_avail_bytes / node_filesystem_size_bytes)) * 100 > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "磁盘空间不足"
          description: "{{ $labels.instance }} 磁盘使用率 {{ $value }}%"
```

## 2. Grafana 配置

### 2.1 安装 Grafana

```bash
# 使用 Docker 安装
docker run -d \
  --name=grafana \
  -p 3000:3000 \
  -v grafana-storage:/var/lib/grafana \
  grafana/grafana

# 访问 http://localhost:3000
# 默认用户名/密码: admin/admin
```

### 2.2 添加 Prometheus 数据源

```json
{
  "name": "Prometheus",
  "type": "prometheus",
  "url": "http://localhost:9090",
  "access": "proxy",
  "isDefault": true,
  "jsonData": {
    "timeInterval": "15s"
  }
}
```

### 2.3 仪表板配置示例

```json
{
  "dashboard": {
    "title": "Autograph.ai 系统监控",
    "panels": [
      {
        "title": "API 响应时间 (P99)",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "{{ endpoint }}"
          }
        ]
      },
      {
        "title": "请求成功率",
        "type": "stat",
        "targets": [
          {
            "expr": "sum(rate(http_requests_total{status=~\"2..\"}[5m])) / sum(rate(http_requests_total[5m])) * 100"
          }
        ]
      },
      {
        "title": "CPU 使用率",
        "type": "gauge",
        "targets": [
          {
            "expr": "100 - (avg(rate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)"
          }
        ]
      }
    ]
  }
}
```

## 3. ELK Stack 配置

### 3.1 Elasticsearch 配置

```yaml
# elasticsearch.yml
cluster.name: autograph-logs
node.name: node-1
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch
network.host: 0.0.0.0
http.port: 9200
discovery.type: single-node
```

### 3.2 Logstash 配置

```ruby
# logstash.conf
input {
  # 从文件读取日志
  file {
    path => "/var/log/autograph/*.log"
    start_position => "beginning"
    codec => json
  }
  
  # 从 HTTP 接收日志
  http {
    port => 5000
    codec => json
  }
}

filter {
  # 解析 JSON 日志
  json {
    source => "message"
  }
  
  # 添加时间戳
  date {
    match => ["timestamp", "ISO8601"]
    target => "@timestamp"
  }
  
  # 添加地理位置信息
  geoip {
    source => "client_ip"
  }
}

output {
  # 输出到 Elasticsearch
  elasticsearch {
    hosts => ["localhost:9200"]
    index => "autograph-logs-%{+YYYY.MM.dd}"
  }
  
  # 输出到控制台（调试用）
  stdout {
    codec => rubydebug
  }
}
```

### 3.3 Kibana 配置

```yaml
# kibana.yml
server.port: 5601
server.host: "0.0.0.0"
elasticsearch.hosts: ["http://localhost:9200"]
kibana.index: ".kibana"
```

## 4. Node Exporter 配置

### 4.1 安装 Node Exporter

```bash
# 下载
wget https://github.com/prometheus/node_exporter/releases/download/v1.6.0/node_exporter-1.6.0.linux-amd64.tar.gz

# 解压
tar xvfz node_exporter-1.6.0.linux-amd64.tar.gz
cd node_exporter-1.6.0.linux-amd64

# 启动
./node_exporter
```

### 4.2 Systemd 服务配置

```ini
# /etc/systemd/system/node_exporter.service
[Unit]
Description=Node Exporter
After=network.target

[Service]
Type=simple
User=prometheus
ExecStart=/usr/local/bin/node_exporter \
  --collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/) \
  --collector.netclass.ignored-devices=^(veth.*|docker.*|br-.*)$$

[Install]
WantedBy=multi-user.target
```

## 5. 前端监控集成

### 5.1 集成 Prometheus Client

```javascript
// 安装 prom-client
// npm install prom-client

import { register, Counter, Histogram, Gauge } from 'prom-client'

// 创建指标
const httpRequestsTotal = new Counter({
  name: 'http_requests_total',
  help: 'Total number of HTTP requests',
  labelNames: ['method', 'endpoint', 'status']
})

const httpRequestDuration = new Histogram({
  name: 'http_request_duration_seconds',
  help: 'HTTP request duration in seconds',
  labelNames: ['method', 'endpoint'],
  buckets: [0.1, 0.5, 1, 2, 5]
})

const activeUsers = new Gauge({
  name: 'active_users',
  help: 'Number of active users'
})

// 记录指标
function recordRequest(method, endpoint, status, duration) {
  httpRequestsTotal.inc({ method, endpoint, status })
  httpRequestDuration.observe({ method, endpoint }, duration)
}

// 暴露指标端点
app.get('/metrics', async (req, res) => {
  res.set('Content-Type', register.contentType)
  res.end(await register.metrics())
})
```

### 5.2 集成 Google Analytics

```javascript
// 安装 vue-gtag
// npm install vue-gtag-next

import VueGtag from 'vue-gtag-next'

app.use(VueGtag, {
  property: {
    id: 'G-XXXXXXXXXX'
  },
  config: {
    params: {
      send_page_view: true
    }
  }
})

// 追踪事件
import { event } from 'vue-gtag-next'

event('button_click', {
  event_category: 'engagement',
  event_label: 'generate_content',
  value: 1
})
```

## 6. 后端监控集成

### 6.1 FastAPI Prometheus 集成

```python
# 安装 prometheus-fastapi-instrumentator
# pip install prometheus-fastapi-instrumentator

from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

# 初始化 Prometheus 监控
Instrumentator().instrument(app).expose(app)

# 自定义指标
from prometheus_client import Counter, Histogram, Gauge

# 创建指标
content_generated = Counter(
    'content_generated_total',
    'Total number of content generated',
    ['content_type']
)

content_publish_duration = Histogram(
    'content_publish_duration_seconds',
    'Content publish duration in seconds',
    ['platform']
)

active_sessions = Gauge(
    'active_sessions',
    'Number of active user sessions'
)

# 使用指标
@app.post("/api/content/generate")
async def generate_content(request: ContentRequest):
    content_generated.labels(content_type=request.type).inc()
    # 业务逻辑
    return result
```

### 6.2 数据库监控集成

```python
# 安装 sqlalchemy-prometheus
# pip install sqlalchemy-prometheus

from sqlalchemy_prometheus import PrometheusMetrics

# 创建数据库引擎
engine = create_engine(DATABASE_URL)

# 启用 Prometheus 监控
metrics = PrometheusMetrics(engine)

# 监控查询性能
from contextlib import contextmanager
import time

@contextmanager
def monitor_query(query_name):
    start_time = time.time()
    try:
        yield
    finally:
        duration = time.time() - start_time
        query_duration.labels(query=query_name).observe(duration)

# 使用
with monitor_query('get_user'):
    user = db.query(User).filter(User.id == user_id).first()
```

## 7. Alertmanager 配置

### 7.1 Alertmanager 配置文件

```yaml
# alertmanager.yml
global:
  resolve_timeout: 5m
  smtp_smarthost: 'smtp.gmail.com:587'
  smtp_from: 'alerts@example.com'
  smtp_auth_username: 'alerts@example.com'
  smtp_auth_password: 'password'

# 路由配置
route:
  group_by: ['alertname', 'cluster']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'default'
  
  routes:
    # 严重告警
    - match:
        severity: critical
      receiver: 'critical-alerts'
      continue: true
    
    # 警告告警
    - match:
        severity: warning
      receiver: 'warning-alerts'

# 接收器配置
receivers:
  - name: 'default'
    email_configs:
      - to: 'team@example.com'
  
  - name: 'critical-alerts'
    email_configs:
      - to: 'oncall@example.com'
        send_resolved: true
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/xxx'
        channel: '#critical-alerts'
        title: '严重告警'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
  
  - name: 'warning-alerts'
    email_configs:
      - to: 'team@example.com'
        send_resolved: true

# 抑制规则
inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'instance']
```

## 8. Docker Compose 一键部署

### 8.1 完整监控栈

```yaml
# docker-compose.yml
version: '3.8'

services:
  # Prometheus
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - ./alerts.yml:/etc/prometheus/alerts.yml
      - prometheus-data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
    restart: unless-stopped

  # Grafana
  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3000:3000"
    volumes:
      - grafana-data:/var/lib/grafana
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    restart: unless-stopped

  # Alertmanager
  alertmanager:
    image: prom/alertmanager:latest
    container_name: alertmanager
    ports:
      - "9093:9093"
    volumes:
      - ./alertmanager.yml:/etc/alertmanager/alertmanager.yml
    command:
      - '--config.file=/etc/alertmanager/alertmanager.yml'
    restart: unless-stopped

  # Node Exporter
  node-exporter:
    image: prom/node-exporter:latest
    container_name: node-exporter
    ports:
      - "9100:9100"
    command:
      - '--path.rootfs=/host'
    volumes:
      - '/:/host:ro,rslave'
    restart: unless-stopped

  # Elasticsearch
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.8.0
    container_name: elasticsearch
    ports:
      - "9200:9200"
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    volumes:
      - elasticsearch-data:/usr/share/elasticsearch/data
    restart: unless-stopped

  # Kibana
  kibana:
    image: docker.elastic.co/kibana/kibana:8.8.0
    container_name: kibana
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch
    restart: unless-stopped

  # Logstash
  logstash:
    image: docker.elastic.co/logstash/logstash:8.8.0
    container_name: logstash
    ports:
      - "5000:5000"
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
    depends_on:
      - elasticsearch
    restart: unless-stopped

volumes:
  prometheus-data:
  grafana-data:
  elasticsearch-data:
```

### 8.2 启动监控栈

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 9. 监控工具访问地址

部署完成后，可以通过以下地址访问各个监控工具：

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)
- Alertmanager: http://localhost:9093
- Kibana: http://localhost:5601
- Elasticsearch: http://localhost:9200

## 10. 相关文档

- [前端监控](./frontend-monitoring.md)
- [后端监控](./backend-monitoring.md)
- [系统监控指标](./system-metrics.md)
