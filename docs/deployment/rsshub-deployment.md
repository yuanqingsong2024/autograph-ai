# RSSHub 部署指南（自托管 RSSHub，可选）

本文档说明如何**自托管一个 RSSHub 实例**（RSS 生成器），以及它与 Autograph AI 的真实关系。

> ⚠️ **事实校正（先读这一段）**
>
> 1. **RSSHub 不在本仓库的 `docker-compose.yml` 中。**
>    实测：`docker compose -f docker-compose.yml config --services` ⇒ `minio` / `minio-init` / `redis`（无 `rsshub`）。
>    本仓库的 Compose **只编排依赖服务**（Redis 配额引擎 + MinIO 对象存储）。
> 2. **后端当前没有 RSSHub 适配器模块。** 仓库中不存在 `backend/services/collectors/rsshub_adapter.py`；
>    热点话题走的是统一适配器 `backend/services/collectors/unified_trending_adapter.py`
>    （数据源：`google_trends` / `reddit` / `weibo`），**不经过 RSSHub**。
> 3. 因此，本文档只提供**「你要自己跑一个 RSSHub 实例时怎么做」**的说明；
>    它**不是**本项目默认部署步骤的一部分。
>
> 本地默认启动方式见 [使用说明（docs/使用说明.md）](../使用说明.md)；
> 本地依赖服务（Redis / MinIO）见 [Docker 部署](./docker-deployment.md)。

## 目录

- [概述](#概述)
- [自托管 RSSHub](#自托管-rsshub)
- [与本项目的真实关系](#与本项目的真实关系)
- [健康检查](#健康检查)
- [支持的平台](#支持的平台)
- [故障排除](#故障排除)
- [性能优化](#性能优化)
- [安全配置](#安全配置)

## 概述

RSSHub 是一个开源的 RSS 生成器，支持 300+ 网站的内容订阅。

在本项目中，RSSHub 的定位是**可选的外部依赖**：

- 你自己部署的 RSSHub 实例（端口通常为 `1200`）可作为通用 RSS 抓取工具使用；
- 但**项目的热点话题功能默认不依赖它**——后端的热点适配器只有 `google_trends` / `reddit` / `weibo` 三个源。

### 架构关系

```
┌─────────────────────────────────────────────────────────────┐
│                    Autograph AI 采集系统                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │ CollectorManager │───▶│ 统一热点适配器    │                │
│  └────────┬────────┘    │ unified_trending │                │
│           │             │  _adapter.py     │                │
│           ▼             └────────┬────────┘                │
│  ┌─────────────────┐             │                         │
│  │ 采集适配器        │             │                         │
│  │ juhe / jina /    │             │                         │
│  │ dify / crawler   │             │                         │
│  └─────────────────┘             ▼                         │
│                        ┌────────────────────┐               │
│                        │ google_trends      │               │
│                        │ reddit (RSS)       │               │
│                        │ weibo              │               │
│                        └────────────────────┘               │
│                                                             │
│   ⚠️ 没有 RSSHub 适配器，也不从 compose 起 RSSHub             │
└─────────────────────────────────────────────────────────────┘
```

## 自托管 RSSHub

### 前置条件

- Docker 20.10+ / Docker Compose v2（若用容器方式运行）
- 至少 512MB 可用内存
- 网络可访问目标平台

### 方式一：用 `docker run` 单独运行（推荐）

仓库**不提供** RSSHub 的 Compose 服务定义；如果你要跑，用官方镜像单独起一个容器：

```bash
# 拉取镜像
docker pull diygod/rsshub:latest

# 运行容器（端口 1200）
docker run -d \
  --name rsshub \
  -p 1200:1200 \
  -e NODE_ENV=production \
  -e CACHE_TYPE=memory \
  -e CACHE_EXPIRE=300 \
  --restart unless-stopped \
  diygod/rsshub:latest
```

> ⚠️ 容器名 `autograph-rsshub`、网络 `autograph-network` 这类名字是**本仓库 compose 里并不存在**的服务；
> 上面的命令用的是独立的 `rsshub` 容器，不与仓库的 `docker-compose.yml` 发生关系。

### 方式二：自己写一个 Compose 文件

如果你希望用 Compose 管理 RSSHub，需要**自己新建**一个编排文件（例如放在你自己的部署目录里），
因为仓库中不存在这样的文件：

```yaml
services:
  rsshub:
    image: diygod/rsshub:latest
    container_name: rsshub
    ports:
      - "1200:1200"   # RSSHub API 端口
    environment:
      NODE_ENV: production
      PORT: 1200
      CACHE_TYPE: memory
      CACHE_EXPIRE: 300
      REQUEST_TIMEOUT: 30000
      REQUEST_RETRY: 3
      ACCESS_KEY: ${RSSHUB_ACCESS_KEY:-}
      PROXY_URI: ${RSSHUB_PROXY_URI:-}
    restart: unless-stopped
```

> 这份 YAML **不是仓库的一部分**，仅作参考；不要在仓库根目录新建 compose 文件来替代缺失的服务。

### 验证服务状态

```bash
# 检查容器状态
docker ps | grep rsshub

# 查看容器日志
docker logs rsshub

# 测试服务可用性
curl http://localhost:1200/

# 测试数据获取
curl http://localhost:1200/weibo/search/hot
curl http://localhost:1200/zhihu/hotlist
curl http://localhost:1200/douyin/trending
```

## 与本项目的真实关系

### 后端不读取 RSSHub

- 仓库中**不存在** `backend/services/collectors/rsshub_adapter.py`；
- 后端代码里**没有**任何 `RSSHUB_*` 环境变量的读取点；
- 根 `.env.example` / `backend/.env.example` 中**也没有** `RSSHUB_*` 条目。

因此，把 RSSHub 跑起来**不会**自动改变本项目的热点话题行为。

### 热点话题的真实数据源

统一热点适配器 `backend/services/collectors/unified_trending_adapter.py` 注册的源：

| 源 | 标识 | 说明 |
|---|---|---|
| Google Trends | `google_trends` | 内置 `pytrends`，无需额外配置 |
| Reddit | `reddit` | 直接请求 Reddit 公共 RSS |
| 微博 | `weibo` | 需配置 `WEIBO_HOT_API_KEY` / `TIANAPI_KEY`（第三方聚合 API）或 `WEIBO_COOKIE`（微博网页接口）；未配置时该源降级为空列表 |

查看当前各源是否启用：

```bash
# 数据源列表及启用状态
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/trending/sources

# 数据源健康检查
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/trending/health

# 采集服务配置状态（juhe / jina_reader / dify / crawler）
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/data-collection/services/status
```

详见 [使用说明 · API 接口说明](../使用说明.md#api-接口说明)。

## 健康检查

### RSSHub 实例自身

```bash
# 检查容器健康状态
docker inspect --format='{{.State.Health.Status}}' rsshub

# 检查服务响应
curl -I http://localhost:1200/

# 检查特定路由
curl http://localhost:1200/weibo/search/hot
```

### 本项目的数据源状态

后端的热点数据源健康状态由 `/api/v1/trending/health` 返回（`status` 为 `healthy` / `degraded`），
**不包含 RSSHub**。

## 支持的平台

你自托管的 RSSHub 实例支持以下路由（以 [RSSHub 官方文档](https://docs.rsshub.app/) 为准）：

| 平台 | 路由 | 说明 |
|------|------|------|
| 微博 | `/weibo/search/hot` | 微博热搜榜 |
| 知乎 | `/zhihu/hotlist` | 知乎热榜 |
| 抖音 | `/douyin/trending` | 抖音热门 |
| B站 | `/bilibili/ranking/0/3/1` | B站排行榜 |
| 百度 | `/baidu/topwords/0` | 百度热搜 |

> ⚠️ 这些是 **RSSHub 实例自己的路由**，供你自行调用；
> 本项目的热点适配器**没有**对应的 `PLATFORM_ROUTES` 常量，也不会去请求它们。

## 故障排除

### 1. 容器启动失败

**症状**: `docker run` 后容器无法启动

**排查步骤**:

```bash
# 查看容器日志
docker logs rsshub

# 检查端口占用
lsof -i :1200
```

**解决方案**:

- 确保端口 1200 未被占用
- 确保有足够的内存（至少 512MB）

### 2. 无法获取数据

**症状**: 请求返回空数据或错误

**排查步骤**:

```bash
# 直接测试 RSSHub
curl -v http://localhost:1200/weibo/search/hot

# 容器内测试网络连通性
docker exec rsshub ping -c 3 weibo.com
```

**解决方案**:

- 检查目标平台是否可访问
- 配置代理（如果需要，见下文「安全配置 → 代理配置」）
- 检查 RSSHub 路由是否正确

### 3. 响应时间过长

**症状**: 请求耗时明显偏高

**排查步骤**:

```bash
# 检查容器资源使用
docker stats rsshub
```

**解决方案**:

- 增加容器内存限制
- 配置更近的代理服务器
- 启用 Redis 缓存减少重复请求（见下文「性能优化 → 缓存配置」）

### 4. 本项目热点话题为空

**症状**: 前端热点话题返回空列表或 degraded

这与 RSSHub 无关——本项目热点走的是 `google_trends` / `reddit` / `weibo` 三个源：

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/trending/sources
```

- `weibo` 源默认未配置数据源（缺 `WEIBO_HOT_API_KEY` / `WEIBO_COOKIE`），会降级为空列表；
- `google_trends` / `reddit` 源在网络可达时通常无需额外配置。

排查见 [使用说明 · 常见问题排查](../使用说明.md#常见问题排查)。

## 性能优化

### 缓存配置

RSSHub 通过环境变量配置缓存（用 `docker run -e` 或自建 Compose 的 `environment` 传入）：

1. **内存缓存**（默认）

```bash
-e CACHE_TYPE=memory \
-e CACHE_EXPIRE=300 \   # 5 分钟
```

2. **Redis 缓存**（推荐生产环境）

把 `CACHE_TYPE` 设为 `redis`，并给出 `REDIS_URL`：

```bash
-e CACHE_TYPE=redis \
-e REDIS_URL=redis://<redis-host>:6379/ \
-e CACHE_EXPIRE=600      # 10 分钟
```

> 仓库的 `docker-compose.yml` 提供了一个 Redis（宿主端口 `8479`），可供自建 RSSHub 容器使用；
> 但**两个栈之间的网络需要你自己打通**（例如 `--network` 加入同一个网络，或用宿主机地址）。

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

```bash
-e REQUEST_TIMEOUT=60000 \   # 60 秒
-e REQUEST_RETRY=5 \
-e GZIP='true'
```

## 安全配置

### 访问控制

1. **配置访问密钥**

```bash
-e ACCESS_KEY=your_secret_access_key
```

2. **使用访问密钥请求**

```bash
curl "http://localhost:1200/weibo/search/hot?key=your_secret_access_key"
```

### 网络隔离

如果 RSSHub 只需要被内网访问，可以把它放在仅内网可达的网络里：

```yaml
networks:
  autograph-network:
    driver: bridge
    internal: false   # 允许外部访问（获取数据需要）

  internal-network:
    driver: bridge
    internal: true    # 仅内部通信
```

### 代理配置

如果需要通过代理访问目标平台：

```bash
-e PROXY_URI=http://proxy.example.com:8080
# 或 SOCKS5 代理
-e PROXY_URI=socks5://proxy.example.com:1080
```

## 相关文档

- [RSSHub 官方文档](https://docs.rsshub.app/)
- [使用说明（docs/使用说明.md）](../使用说明.md) — 本地真实启动方式与热点数据源说明
- 本地依赖服务（Redis / MinIO）Docker 部署：[Docker 部署](./docker-deployment.md)
- [爬虫配置说明](../guides/crawler-configuration.md)
- [爬虫功能使用指南](../guides/crawler-user-guide.md)
