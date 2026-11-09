# RSSHub 部署指南

本文档提供 RSSHub 服务在 Autograph AI 数据采集系统中的部署和配置说明。

## 目录

- [概述](#概述)
- [Docker 部署](#docker-部署)
- [配置说明](#配置说明)
- [健康检查](#健康检查)
- [支持的平台](#支持的平台)
- [故障排除](#故障排除)
- [性能优化](#性能优化)
- [安全配置](#安全配置)

## 概述

RSSHub 是一个开源的 RSS 生成器，支持 300+ 网站的内容订阅。在 Autograph AI 中，RSSHub 作为数据采集的降级数据源，当原生爬虫失败时自动切换到 RSSHub 获取数据。

### 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    Autograph AI 采集系统                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │ CollectorManager │───▶│ RSSHubAdapter   │                │
│  └────────┬────────┘    └────────┬────────┘                │
│           │                      │                          │
│           ▼                      ▼                          │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │ 原生爬虫适配器   │    │  RSS 解析器     │                │
│  │ (Weibo/Zhihu)   │    │  (feedparser)   │                │
│  └─────────────────┘    └────────┬────────┘                │
│                                  │                          │
└──────────────────────────────────┼──────────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────┐
                    │   RSSHub Docker 容器    │
                    │   (端口: 1200)          │
                    └─────────────────────────┘
```

### 主要特性

- 支持微博、知乎、抖音、B站、百度等主流平台
- 作为原生爬虫的降级数据源
- 自动健康检查和故障恢复
- 响应时间监控和性能告警

## Docker 部署

### 前置条件

- Docker 20.10+
- Docker Compose 2.0+
- 至少 512MB 可用内存
- 网络可访问目标平台

### 快速部署

1. **启动 RSSHub 服务**

```bash
# 进入项目根目录
cd autograph-ai

# 启动所有服务（包括 RSSHub）
docker-compose up -d rsshub

# 或启动所有服务
docker-compose up -d
```

2. **验证服务状态**

```bash
# 检查容器状态
docker ps | grep rsshub

# 查看容器日志
docker logs autograph-rsshub

# 测试服务可用性
curl http://localhost:1200/
```

3. **测试数据获取**

```bash
# 获取微博热搜
curl http://localhost:1200/weibo/search/hot

# 获取知乎热榜
curl http://localhost:1200/zhihu/hotlist

# 获取抖音热门
curl http://localhost:1200/douyin/trending
```

### Docker Compose 配置

RSSHub 服务在 `docker-compose.yml` 中的配置：

```yaml
services:
  rsshub:
    image: diygod/rsshub:latest
    container_name: autograph-rsshub
    ports:
      - "1200:1200"   # RSSHub API 端口
    environment:
      # 基础配置
      NODE_ENV: production
      PORT: 1200
      # 缓存配置
      CACHE_TYPE: memory
      CACHE_EXPIRE: 300
      # 请求配置
      REQUEST_TIMEOUT: 30000
      REQUEST_RETRY: 3
      # 访问控制（可选）
      ACCESS_KEY: ${RSSHUB_ACCESS_KEY:-}
      # 代理配置（可选）
      PROXY_URI: ${RSSHUB_PROXY_URI:-}
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:1200/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s
    networks:
      - autograph-network
    restart: unless-stopped
```

### 单独部署 RSSHub

如果需要单独部署 RSSHub：

```bash
# 拉取镜像
docker pull diygod/rsshub:latest

# 运行容器
docker run -d \
  --name rsshub \
  -p 1200:1200 \
  -e NODE_ENV=production \
  -e CACHE_TYPE=memory \
  -e CACHE_EXPIRE=300 \
  --restart unless-stopped \
  diygod/rsshub:latest
```

## 配置说明

### 环境变量

在 `.env` 文件中配置 RSSHub 相关参数：

```bash
# ========================================
# RSSHub 配置
# ========================================

# RSSHub 服务地址（Docker 部署默认为 http://localhost:1200）
RSSHUB_BASE_URL=http://localhost:1200

# RSSHub 访问密钥（可选，与 docker-compose.yml 中的 ACCESS_KEY 对应）
RSSHUB_ACCESS_KEY=

# RSSHub 代理配置（可选）
RSSHUB_PROXY_URI=

# RSSHub 请求超时时间（秒）
RSSHUB_TIMEOUT=30

# RSSHub 是否启用
RSSHUB_ENABLED=true
```

### RSSHub 容器环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `NODE_ENV` | `production` | 运行环境 |
| `PORT` | `1200` | 服务端口 |
| `CACHE_TYPE` | `memory` | 缓存类型（memory/redis） |
| `CACHE_EXPIRE` | `300` | 缓存过期时间（秒） |
| `REQUEST_TIMEOUT` | `30000` | 请求超时时间（毫秒） |
| `REQUEST_RETRY` | `3` | 请求重试次数 |
| `ACCESS_KEY` | - | 访问密钥（可选） |
| `PROXY_URI` | - | 代理地址（可选） |

### 使用 Redis 缓存

生产环境建议使用 Redis 缓存：

```yaml
services:
  rsshub:
    environment:
      CACHE_TYPE: redis
      REDIS_URL: redis://redis:6379/
    depends_on:
      - redis

  redis:
    image: redis:alpine
    container_name: autograph-redis
    networks:
      - autograph-network
```

## 健康检查

### 自动健康检查

RSSHub 适配器内置健康检查机制：

- **检查间隔**: 60 秒
- **响应时间阈值**: 5 秒（超过则记录警告）
- **失败阈值**: 连续 3 次失败标记为不可用
- **自动恢复**: 服务恢复后自动重新启用

### 手动健康检查

```bash
# 检查 Docker 容器健康状态
docker inspect --format='{{.State.Health.Status}}' autograph-rsshub

# 检查服务响应
curl -I http://localhost:1200/

# 检查特定路由
curl http://localhost:1200/weibo/search/hot
```

### 健康状态 API

通过后端 API 获取 RSSHub 健康状态：

```bash
# 获取采集器状态（包含 RSSHub）
curl http://localhost:8000/api/data-collection/status
```

返回示例：

```json
{
  "rsshub": {
    "is_healthy": true,
    "consecutive_failures": 0,
    "last_health_check": "2024-12-17T10:00:00",
    "last_response_time": 1.23,
    "base_url": "http://localhost:1200"
  }
}
```

## 支持的平台

RSSHub 适配器支持以下平台的热搜/热榜数据：

| 平台 | 路由 | 说明 |
|------|------|------|
| 微博 | `/weibo/search/hot` | 微博热搜榜 |
| 知乎 | `/zhihu/hotlist` | 知乎热榜 |
| 抖音 | `/douyin/trending` | 抖音热门 |
| B站 | `/bilibili/ranking/0/3/1` | B站排行榜 |
| 百度 | `/baidu/topwords/0` | 百度热搜 |

### 添加更多平台

如需支持更多平台，修改 `backend/services/collectors/rsshub_adapter.py` 中的 `PLATFORM_ROUTES`：

```python
PLATFORM_ROUTES: Dict[str, str] = {
    "weibo": "/weibo/search/hot",
    "zhihu": "/zhihu/hotlist",
    "douyin": "/douyin/trending",
    "bilibili": "/bilibili/ranking/0/3/1",
    "baidu": "/baidu/topwords/0",
    # 添加新平台
    "toutiao": "/toutiao/hot",
}
```

更多可用路由请参考 [RSSHub 官方文档](https://docs.rsshub.app/)。

## 故障排除

### 常见问题

#### 1. 容器启动失败

**症状**: `docker-compose up` 后容器无法启动

**排查步骤**:

```bash
# 查看容器日志
docker logs autograph-rsshub

# 检查端口占用
netstat -tlnp | grep 1200

# 检查 Docker 网络
docker network ls | grep autograph
```

**解决方案**:

- 确保端口 1200 未被占用
- 检查 Docker 网络配置
- 确保有足够的内存（至少 512MB）

#### 2. 无法获取数据

**症状**: 请求返回空数据或错误

**排查步骤**:

```bash
# 直接测试 RSSHub
curl -v http://localhost:1200/weibo/search/hot

# 检查网络连接
docker exec autograph-rsshub ping -c 3 weibo.com
```

**解决方案**:

- 检查目标平台是否可访问
- 配置代理（如果需要）
- 检查 RSSHub 路由是否正确

#### 3. 响应时间过长

**症状**: 健康检查日志显示响应时间超过 5 秒

**排查步骤**:

```bash
# 检查容器资源使用
docker stats autograph-rsshub

# 检查网络延迟
docker exec autograph-rsshub ping -c 3 weibo.com
```

**解决方案**:

- 增加容器内存限制
- 配置更近的代理服务器
- 启用 Redis 缓存减少重复请求

#### 4. 健康检查持续失败

**症状**: 日志显示连续失败，服务被标记为不可用

**排查步骤**:

```bash
# 检查容器状态
docker inspect autograph-rsshub

# 重启容器
docker restart autograph-rsshub

# 查看详细日志
docker logs --tail 100 autograph-rsshub
```

**解决方案**:

- 重启 RSSHub 容器
- 检查网络配置
- 检查目标平台是否有反爬限制

### 日志位置

- **Docker 日志**: `docker logs autograph-rsshub`
- **后端日志**: `backend/logs/autograph.log`
- **采集器日志**: `backend/logs/crawlers/`

### 重置健康状态

如果需要手动重置 RSSHub 健康状态：

```python
# 在 Python 中
from backend.services.collectors.rsshub_adapter import RSSHubAdapter

adapter = RSSHubAdapter()
adapter.reset_health_status()
```

## 性能优化

### 缓存配置

1. **内存缓存**（默认）

```yaml
environment:
  CACHE_TYPE: memory
  CACHE_EXPIRE: 300  # 5分钟
```

2. **Redis 缓存**（推荐生产环境）

```yaml
environment:
  CACHE_TYPE: redis
  REDIS_URL: redis://redis:6379/
  CACHE_EXPIRE: 600  # 10分钟
```

### 资源限制

```yaml
services:
  rsshub:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

### 请求优化

```yaml
environment:
  # 增加超时时间
  REQUEST_TIMEOUT: 60000
  # 增加重试次数
  REQUEST_RETRY: 5
  # 启用压缩
  GZIP: 'true'
```

## 安全配置

### 访问控制

1. **配置访问密钥**

```yaml
# docker-compose.yml
environment:
  ACCESS_KEY: your_secret_access_key
```

```bash
# .env
RSSHUB_ACCESS_KEY=your_secret_access_key
```

2. **使用访问密钥请求**

```bash
curl "http://localhost:1200/weibo/search/hot?key=your_secret_access_key"
```

### 网络隔离

```yaml
networks:
  autograph-network:
    driver: bridge
    internal: false  # 允许外部访问（获取数据需要）
  
  internal-network:
    driver: bridge
    internal: true   # 仅内部通信
```

### 代理配置

如果需要通过代理访问目标平台：

```yaml
environment:
  PROXY_URI: http://proxy.example.com:8080
  # 或 SOCKS5 代理
  # PROXY_URI: socks5://proxy.example.com:1080
```

## 相关文档

- [RSSHub 官方文档](https://docs.rsshub.app/)
- 本地依赖服务（Redis / MinIO）Docker 部署：[Docker 部署](./docker-deployment.md)
- ⚠️ 事实校正：RSSHub 当前**不在** `docker-compose.yml` 中（本地 Compose 不再启动 RSSHub，见 `docs/使用说明.md`）
- [数据采集配置](../guides/crawler-configuration.md)
- [故障排查指南](../guides/crawler-user-guide.md)
