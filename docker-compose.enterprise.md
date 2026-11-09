# Autograph.ai 企业私有化部署说明

> **适用边界**：本文档说明**自托管（企业私有化）场景下仓库里真实存在什么、怎么起**。
> ⛔ **仓库中不存在企业版 Compose 编排文件**（本文件是说明文档，不是 compose 文件）；
> ⛔ **本文不使用任何 Compose profile**——`docker-compose.yml` 定义了 **0 个 profile**（实测 `docker compose config --profiles` 输出为空）。

## 1. 仓库里真实存在的 Compose 文件

| 文件 | 编排的服务 | 说明 |
|---|---|---|
| `docker-compose.yml` | `redis` + `minio` + `minio-init` | **默认使用**，统一编排本地依赖服务 |
| `docker-compose.minio.yml` | `minio` + `minio-init` | MinIO 单栈（不需要 Redis 时用），端口 `9000/9001` |

仓库中**不存在**下列内容，本文档不会让你执行它们：

- 企业版 Compose 编排文件（仓库中不存在，本文件是说明文档）
- 任何 **Compose profile**（`with-db` / `with-redis` / `with-nginx` 等一律无效）
- 任何 **Dockerfile**（应用镜像不在容器内构建）
- 反向代理 / Nginx 配置、生产应用编排文件

> **应用服务（前端 / 后端 / 数据库）不在 Docker 中。**
> 生产走 **Vercel（前端）+ Railway（后端 + PostgreSQL）**，见 [部署指南（docs/DEPLOYMENT.md）](docs/DEPLOYMENT.md)。
> 本地应用进程的启动方式见 [使用说明（docs/使用说明.md）](docs/使用说明.md)。

## 2. 前置要求

- Docker Engine 20.10+ / Docker Compose v2（`docker compose version` 查看）
- macOS / Windows：安装并启动 Docker Desktop
- Linux：`sudo apt-get install -y docker-ce docker-compose-plugin`，然后 `sudo systemctl start docker`

## 3. 环境变量

`docker-compose.yml` 对以下 3 个变量做 **fail-closed 插值**——**缺任何一个，所有 compose 命令立即失败**：

| 变量 | 说明 | 取值来源（仓库根 `.env.example`） |
|---|---|---|
| `MINIO_ROOT_USER` | MinIO 根用户 | `autograph`（**占位值**，自托管必须改） |
| `MINIO_ROOT_PASSWORD` | MinIO 根密码 | `autograph123`（**占位值**，自托管必须改） |
| `MINIO_BUCKET` | `minio-init` 自动创建的存储桶 | `autograph`（生效值） |

准备 `.env`：

```bash
cp .env.example .env
```

> `.env.example` 中 `MINIO_BUCKET` 出现两次（`autograph-ai` 与 `autograph`），docker compose 以文件内**后出现**的值为准，实际生效 = `autograph`。
> 完整的环境变量说明（`JWT_SECRET_KEY`、`STRIPE_*`、`MINIO_ENABLED` 等）见 [使用说明](docs/使用说明.md#环境变量配置) 与仓库根 [.env.example](.env.example)。

## 4. 启动

```bash
# 1) 从仓库根模板创建 .env
cp .env.example .env

# 2) 启动 Redis + MinIO + minio-init
docker compose -f docker-compose.yml up -d

# 3) 查看状态与服务列表
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml config --services   # minio / minio-init / redis
docker compose -f docker-compose.yml config --profiles   # 输出为空：本仓库没有 profile
```

`config --services` 的期望输出：

```
minio
minio-init
redis
```

> ⛔ 下面这类命令在本仓库**无效**（实测结果见括号）：
> - 给 `docker compose` 传 profile 开关——**本仓库的 profile 数量为 0**，`with-db` / `with-redis` / `with-nginx`
>   这些名字一律不存在。实测：docker compose 会**静默忽略**未知 profile，仍然只启动
>   `minio` / `minio-init` / `redis` 三个服务，**不会**报「no such service」，
>   也**不会**启动数据库 / Nginx——命令「看起来成功了」，实际什么也没多起。
> - 启动 `rsshub` 服务——实测报 `no such service: rsshub`（本地不再编排 RSSHub）。
> - 启动 `backend` / `frontend` / `db` / `nginx` 服务——应用服务不在容器内。

## 5. 服务与端口

| 服务 | 容器名 | 宿主端口 → 容器端口 | 用途 |
|---|---|---|---|
| `redis` | `autograph-redis` | `${REDIS_PORT:-8479}` → `6379` | 配额引擎 / 缓存 |
| `minio` | `autograph-minio` | `8400` → `9000` | S3 API（后端 `MINIO_ENDPOINT` 指向这里） |
| `minio` | `autograph-minio` | `8401` → `9001` | Web 控制台 |
| `minio-init` | `autograph-minio-init` | — | 建 bucket 后退出 |

- 宿主端口 `8479` 可用 `REDIS_PORT` 覆盖；`8400` / `8401` 为固定映射。
- `docker-compose.minio.yml` 是 **MinIO 单栈**，端口是 `9000:9000` / `9001:9001`——与 `docker-compose.yml` **不同**，两套端口不要混写。

## 6. 常用命令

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

## 7. 应用进程的启动（不在 Docker 中）

自托管时，**应用进程仍然在宿主机直接运行**：

```bash
# 后端
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8888

# 前端（新终端）
cd frontend
npm install --legacy-peer-deps
npm run dev
```

| 服务 | 地址 |
|------|------|
| 前端（Vite dev） | http://localhost:5173 |
| 后端 API | http://localhost:8888 |
| API 文档 | http://localhost:8888/docs |
| 健康检查 | http://localhost:8888/api/health |
| MinIO 控制台 | http://localhost:8401 |

数据库：本地默认 **SQLite**（`SQLITE_DATABASE_PATH`）；生产 PostgreSQL 由 Railway 托管。**仓库中没有数据库容器**。

## 8. 数据持久化

- 数据卷：`redis_data`（AOF 已开启）、`minio_data`。`down` 保留数据卷，`down -v` 会删除。
- MinIO 数据备份：备份 `minio_data` 卷，详见 [MinIO 生产部署建议](docs/deployment/minio-production-deployment.md) 的备份章节。

## 9. 故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| `required variable MINIO_ROOT_* is missing a value` | 根 `.env` 缺 3 个必填变量 | 按第 3 节从 `.env.example` 补齐 |
| `bind: address already in use` | `8479` / `8400` / `8401` 被占用 | `lsof -i :8400` 查占用；或 `REDIS_PORT=8480` 换 Redis 端口 |
| `no such service: with-db` | 用了不存在的服务名 | 本仓库只有 `redis` / `minio` / `minio-init`，见第 4 节 |
| 后端上传报 bucket 不存在 | `minio-init` 未成功执行 | 看 `minio-init` 日志，确认 minio 健康后重跑 |
| Redis 连不上 | 未启动或端口不符 | `docker exec autograph-redis redis-cli ping` 应返回 `PONG`；核对 `REDIS_PORT` |

## 10. 安全加固（自托管必须做）

- `.env.example` 里的 `autograph` / `autograph123` 只是**占位值**，自托管环境必须换成强随机值。
- MinIO 控制台（`8401`）与 API（`8400`）默认监听 `0.0.0.0`：建议把端口映射改为 `127.0.0.1:8400` / `127.0.0.1:8401`，或在前置反向代理上做 TLS 与访问控制。
- 仓库**不提供** Nginx / TLS 配置文件；如需 HTTPS，请自行在宿主机或云负载均衡上配置，并把 `MINIO_SECURE` / `MINIO_ENDPOINT` 指向对应地址。
- 不要把 `.env` 提交进版本库（`.gitignore` 已忽略）。

## 11. 相关文档

- [本地依赖服务（Redis + MinIO）部署指南](docs/deployment/docker-deployment.md)
- [MinIO 生产部署建议](docs/deployment/minio-production-deployment.md)
- [使用说明（本地启动与配置）](docs/使用说明.md)
- [部署指南（生产：Vercel + Railway）](docs/DEPLOYMENT.md)
