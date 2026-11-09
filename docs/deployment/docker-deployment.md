# 本地依赖服务部署（Redis + MinIO）

> **适用边界**：本文档只覆盖**本地 / 自托管依赖服务**——Redis（配额引擎）与 MinIO（对象存储）——的 Docker 编排。
> **生产环境的应用服务（前端 / 后端 / 数据库）不在 Docker 中**：生产走 **Vercel（前端）+ Railway（后端 + PostgreSQL）**，
> 见 [部署指南（docs/DEPLOYMENT.md）](../DEPLOYMENT.md)。

> ⛔ **反指引：不要用本文档部署生产应用服务。**
> 本文只教你起本地依赖服务。生产部署的权威文档只有 [docs/DEPLOYMENT.md](../DEPLOYMENT.md)；
> 本地应用的启动与配置方式见 [docs/使用说明.md](../使用说明.md)。

## 1. 仓库里真实存在的 Docker 文件

| 文件 | 作用 |
|---|---|
| `docker-compose.yml` | 统一编排：`redis` + `minio` + `minio-init`（默认使用） |
| `docker-compose.minio.yml` | MinIO 单栈（`9000/9001`），不需要 Redis 时使用 |

以下内容在仓库中**不存在**，本文不会让你执行它们：应用镜像构建文件、反向代理配置、生产编排文件、镜像构建流水线。
应用服务不在容器内构建或运行。

## 2. 架构

```
┌──────────────────────────────┐          ┌────────────────────────────────┐
│ 应用进程（本地直接跑 / Railway）│          │  docker compose up -d          │
│  · 前端 Vue 3（本地 dev）      │          │                                │
│  · 后端 FastAPI                │  本机网络 │  ┌──────────┐  ┌──────────┐   │
│  · 数据库：本地 SQLite         │ ───────▶ │  │  redis   │  │  minio   │   │
│    或 Railway 托管 PostgreSQL │          │  │ 配额引擎  │  │ 对象存储  │   │
│                               │          │  │ 8479→6379│  │8400/8401 │   │
│  REDIS_ENABLE=true            │          │  └──────────┘  └──────────┘   │
│  MINIO_ENABLED=true           │          │      └── minio-init（建 bucket）│
└──────────────────────────────┘          └────────────────────────────────┘
```

## 3. 前置条件

- Docker Engine 20.10+ / Docker Compose v2（`docker compose version` 可查版本）
- macOS / Windows：安装并启动 Docker Desktop
- Linux：`sudo apt-get install -y docker-ce docker-compose-plugin`，然后 `sudo systemctl start docker`
- 验证：`docker --version && docker compose version`

## 4. 快速开始

```bash
# 1) 从仓库根模板创建 .env（compose 与后端共用同一份根 .env）
cp .env.example .env

# 2) 确认 3 个必填变量存在（见第 5 节）

# 3) 启动 Redis + MinIO + minio-init
docker compose -f docker-compose.yml up -d

# 4) 查看状态与服务列表
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml config --services   # minio / minio-init / redis
docker compose -f docker-compose.yml config --profiles   # 输出为空：本仓库没有 profile
```

`docker compose -f docker-compose.yml config --services` 的期望输出：

```
minio
minio-init
redis
```

## 5. 三个必填变量（fail-closed）

`docker-compose.yml` 对以下变量做 **fail-closed 插值**——**缺任何一个，所有 compose 命令立即失败**（包括 `ps`、`logs`、`up`）：

```
error while interpolating ...: required variable MINIO_ROOT_USER is missing a value
```

| 变量 | 说明 | 取值来源 |
|---|---|---|
| `MINIO_ROOT_USER` | MinIO 根用户 | 仓库根 `.env.example`（`autograph`，**占位值**） |
| `MINIO_ROOT_PASSWORD` | MinIO 根密码 | 仓库根 `.env.example`（`autograph123`，**占位值**） |
| `MINIO_BUCKET` | `minio-init` 自动创建的存储桶 | 仓库根 `.env.example`（生效值 `autograph`） |

注意：`.env.example` 中 `MINIO_BUCKET` 出现两次（`autograph-ai` 与 `autograph`），docker compose 以文件内**后出现**的值为准，实际生效 = `autograph`。

> 若根目录已存在 `.env`（例如早期从其它模板复制而来），它可能**不含** `MINIO_ROOT_*`——此时 compose 会直接报
> `required variable ... is missing a value`。把这 3 行补齐即可。

## 6. 服务与端口

| 服务 | 容器名 | 宿主端口 → 容器端口 | 用途 |
|---|---|---|---|
| `redis` | `autograph-redis` | `${REDIS_PORT:-8479}` → `6379` | 配额引擎 / 缓存 |
| `minio` | `autograph-minio` | `8400` → `9000` | S3 API（后端 `MINIO_ENDPOINT` 指向这里） |
| `minio` | `autograph-minio` | `8401` → `9001` | Web 控制台 |
| `minio-init` | `autograph-minio-init` | — | 建 bucket 后退出（依赖 minio 健康检查） |

- 宿主端口 `8479` 可用 `REDIS_PORT` 覆盖；`8400` / `8401` 为固定映射。
- `docker-compose.minio.yml` 是 **MinIO 单栈**，端口是 `9000:9000` / `9001:9001`——与 `docker-compose.yml` **不同**，两套端口不要混写。

## 7. 与后端联调

- `REDIS_ENABLE`（根 `.env`）：
  - `false`（默认）：走**进程内内存回退**，单实例可用，**非多实例安全**；
  - `true`：连接 `REDIS_HOST:REDIS_PORT`（用本 compose 时即 `localhost:8479`）。生产多实例必须启用 Redis；
    不可达时配额接口返回 `QUOTA_BACKEND_UNAVAILABLE`（503），不会静默放行。
- `MINIO_ENABLED`：置 `true` 才启用对象存储；`MINIO_ENDPOINT=localhost:8400` 与本 compose 的 `8400` 一致。
- 后端与 compose 的 `MINIO_BUCKET` 同源（同一份根 `.env`）；bucket 不存在时上传会失败，可查 `minio-init` 日志确认是否建桶成功。

## 8. 常用命令

```bash
docker compose -f docker-compose.yml up -d              # 启动全部服务
docker compose -f docker-compose.yml up -d redis        # 只起 Redis
docker compose -f docker-compose.yml ps                 # 状态
docker compose -f docker-compose.yml logs -f minio      # 跟踪日志
docker compose -f docker-compose.yml restart minio      # 重启单个服务
docker compose -f docker-compose.yml down               # 停止并删除容器（保留数据卷）
docker compose -f docker-compose.yml down -v            # 连数据卷一起删除（⚠️ 数据丢失）
docker compose -f docker-compose.minio.yml up -d        # 仅 MinIO 单栈
```

## 9. 数据持久化

- 数据卷：`redis_data`（AOF 已开启）、`minio_data`。`down` 保留数据卷，`down -v` 会删除。
- **本地数据库不在 Docker 中**：本地是 SQLite（`SQLITE_DATABASE_PATH`，默认 `./database/autograph_ai.db`）；
  生产 PostgreSQL 由 Railway 托管。因此本仓库没有数据库容器，也没有数据库的 Docker 备份/恢复步骤。
- MinIO 数据备份：备份 `minio_data` 卷，或用 mc 镜像做同步（可参考 [MinIO 生产部署建议](./minio-production-deployment.md) 的备份章节）。

## 10. 故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| `required variable MINIO_ROOT_* is missing a value` | 根 `.env` 缺 3 个必填变量 | 按第 5 节从 `.env.example` 补齐 |
| `bind: address already in use` | `8479` / `8400` / `8401` 被占用 | `lsof -i :8400` 查占用；或 `REDIS_PORT=8480` 换 Redis 端口 |
| 后端上传报 bucket 不存在 | `minio-init` 未成功执行 | 看 `minio-init` 日志，确认 minio 健康后重跑 |
| `minio-init` 一直等待 | minio 健康检查未通过 | 看 `minio` 日志，等待启动完成或排查端口 |
| Redis 连不上 | 未启动或端口不符 | `docker exec autograph-redis redis-cli ping` 应返回 `PONG`；核对 `REDIS_PORT` |

```bash
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml logs --tail=100 minio-init
docker system df           # 磁盘占用
docker system prune -a     # 清理未使用镜像/容器（⚠️ 会删除已停止的容器）
```

## 11. 安全加固（本地也要做）

- `.env.example` 里的 `autograph` / `autograph123` 只是**占位值**；任何可能被他人访问的环境都必须换成强随机值。
- MinIO 控制台（`8401`）与 API（`8400`）默认监听 `0.0.0.0`：仅本机使用时建议把端口映射改为 `127.0.0.1:8400` / `127.0.0.1:8401`。
- 不要把 `.env` 提交进版本库（`.gitignore` 已忽略）。
- 把 Redis / MinIO 暴露到本机之外前，先加防火墙或反向代理与 TLS。

## 12. 相关文档

- [部署指南（生产：Vercel + Railway）](../DEPLOYMENT.md)
- [使用说明（本地启动与配置）](../使用说明.md)
- [MinIO 生产部署建议](./minio-production-deployment.md)
