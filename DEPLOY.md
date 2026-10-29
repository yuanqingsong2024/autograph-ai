# Autograph.ai SEO SaaS MVP 部署指南

> 本文档为 **Railway 后端 + Vercel 前端** 部署的完整操作手册。
> 预计成本：~$10/月（Railway Hobby 计划 + Vercel Hobby 计划均为免费）

---

## 一、架构概览

```
                                    ┌─────────────────────────────┐
                                    │       Railway               │
                                    │  ┌───────────────────────┐  │
  用户浏览器 ───── HTTPS ──────►    │  │   FastAPI 后端        │  │
                                    │  │   (uvicorn :8000)     │  │
                                    │  └───────┬───────────────┘  │
                                    │          │                  │
                                    │  ┌───────▼───────────────┐  │
                                    │  │  PostgreSQL 插件      │  │
                                    │  │  (autograph_prod)     │  │
                                    │  └───────────────────────┘  │
                                    └─────────────────────────────┘
                                              ▲
                                              │ API /api/*
                                              │
                                    ┌─────────┴─────────────────────┐
                                    │       Vercel                  │
                                    │  ┌─────────────────────────┐   │
                                    │  │   Vue 3 前端 (dist/)    │   │
                                    │  │   vercel.json 重写到   │   │
                                    │  │   Railway 后端          │   │
                                    │  └─────────────────────────┘   │
                                    └───────────────────────────────┘
```

---

## 二、部署前准备

### 2.1 安装部署工具

```bash
# Railway CLI（基于 Nixpacks 构建，无需 Dockerfile）
npm install -g @railway/cli

# Vercel CLI
npm install -g vercel
```

### 2.2 登录账号

```bash
# Railway 登录（浏览器授权）
railway login

# Vercel 登录
vercel login
```

---

## 三、后端部署（Railway）

### 3.1 创建 Railway 项目

1. 打开 [railway.app](https://railway.app)，登录账号
2. 点击 **New Project** → **Deploy from GitHub repo**
3. 选择仓库 `autograph.ai`，选择 `feat/content-sdk-decouple` 分支（或先部署 master）
4. Railway 会自动检测 Nixpacks 并构建

### 3.2 添加 PostgreSQL 插件

1. 在 Railway 项目面板，点击 **New** → **Database** → **Add PostgreSQL**
2. 等待数据库创建完成
3. 点击 PostgreSQL 插件 → **Connection** → 复制 **Connection URL**
   - 格式：`postgresql://postgres:xxx@containers-us-west-xxx.railway.app:5432/railway`

> **数据库时区（QA R9 BUG-047）**：应用的所有 PostgreSQL 连接（同步引擎、asyncpg 异步引擎、Alembic 迁移）在建立时都会强制会话 `timezone=UTC`（实现见 `backend/core/db_timezone.py`），因此原始 SQL 中的 `CURRENT_TIMESTAMP` / `now()` 写入的都是 UTC。库内时间列大多是 `timestamp without time zone`，存的是**不带时区的 UTC 时间**；统计接口的"今天"、按日趋势都按 UTC 计算。
> - 无需修改服务器或数据库的 `timezone` 设置（即使是 `Asia/Shanghai` 也不影响应用写入）。
> - 用 psql / BI 工具直接查询时，请先 `SET timezone TO 'UTC'`，或把这些列视为 UTC 解读。
> - 如果前面有 PgBouncer：它默认不接受 `options` 启动参数，请改为在数据库侧设置 `ALTER ROLE <app_user> SET timezone TO 'UTC'`（或 `ALTER DATABASE ... SET timezone TO 'UTC'`）。
> - SQLite（开发环境）的 `CURRENT_TIMESTAMP` 本身就是 UTC，行为一致。

### 3.3 配置环境变量

在 Railway 项目面板 → **Settings** → **Environment Variables**，添加以下变量：

| 变量名 | 值（示例） | 说明 |
|--------|-----------|------|
| `DATABASE_TYPE` | `postgresql` | |
| `DATABASE_URL` | `postgresql://postgres:<password>@<host>.railway.app:<port>/<database>` | 从 PostgreSQL 插件复制 |
| `JWT_SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成 | 随机 32+ 字符 |
| `SECRET_KEY` | 同上 | 随机密钥 |
| `ENCRYPTION_MASTER_KEY` | 同上 | 随机密钥 |
| `ALLOWED_ORIGINS` | `https://your-app.vercel.app` | 部署后填入 |
| `API_BASE_URL` | `https://autograph-backend.<yourname>.up.railway.app` | 对外基址（GSC OAuth redirect_uri + cookie Secure 判定） |
| `GSC_STATE_HMAC_SECRET` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成 | GSC state HMAC 密钥（A 层，禁硬编码缺省即 A 层 fail-closed） |
| `GSC_FRONTEND_BASE` | `https://your-app.vercel.app` | GSC OAuth 完成后 302 落点前端基址（⛔ 缺省会跳后端域 404 + 显式告警） |
| `ENVIRONMENT` | `production` | |
| `DEBUG` | `false` | |
| `LOG_LEVEL` | `INFO` | |
| `LOG_FILE_ENABLED` | `false` | Railway 日志即可 |
| `MINIO_ENABLED` | `false` | |
| `REDIS_ENABLE` | `false` | |
| `SKIP_SCHEDULER` | `true` | |
| `DASHSCOPE_API_KEY` | `sk-xxxxxxxx` | Anthropic DashScope（Claude等） |

### 3.4 修改 railway.json（已有，跳过）

项目根目录已有 `railway.json`，指定了：
- Builder: Nixpacks + Python 3.12
- 工作目录：根目录 → `cd backend && uvicorn main:app`

### 3.5 执行数据库迁移

Railway 构建完成后，在项目面板打开 **Shell** 或本地执行：

```bash
# 本地连接 Railway 数据库（先获取 public URL）
railway run alembic upgrade head

# 或直接 SSH 到 Railway 容器
railway shell
cd backend && alembic upgrade head
```

**注意**：如果 Railway 构建失败，检查 `backend/requirements.txt` 是否包含所有依赖。
缺失项：`playwright_stealth` / `bs4` / `feedparser` 已安装到 `requirements-optional.txt`。

---

## 四、前端部署（Vercel）

### 4.1 在 Vercel 后台创建项目

1. 打开 [vercel.com](https://vercel.com)，登录账号
2. 点击 **Add New** → **Project**
3. 导入 `autograph.ai` 仓库
4. Framework Preset 自动检测为 **Vite**
5. Root Directory 设置为 `frontend`
6. Build Command：`npm run build`
7. Output Directory：`dist`

### 4.2 配置环境变量

在 Vercel 项目 Settings → Environment Variables：

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `VITE_API_BASE_URL` | `https://autograph-backend.<yourname>.up.railway.app` | Railway 后端地址 |
| `VITE_APP_TITLE` | `Autograph AI` | |
| `VITE_APP_VERSION` | `1.0.0` | |

### 4.3 配置 vercel.json（已有）

项目已有 `frontend/vercel.json`：
- API 代理：`/api/*` → Railway 后端
- WebSocket 代理：`/ws/*` → Railway 后端
- CORS 头允许 Railway 域名

**部署前修改** `frontend/vercel.json`，将 `your-backend-url.up.railway.app` 替换为实际 Railway 后端地址。

### 4.4 部署

```bash
cd frontend
vercel --prod
```

或 Vercel 后台点击 **Deploy**。

---

## 五、CORS 跨域配置

Railway 后端 CORS 配置通过环境变量 `ALLOWED_ORIGINS` 控制。

部署后需要更新两个地方：

1. **Railway 环境变量**：
   ```
   ALLOWED_ORIGINS=https://your-app.vercel.app
   ```

2. **前端 vercel.json** 中的 `Access-Control-Allow-Origin`：
   ```json
   "headers": [
     {
       "source": "/api/(.*)",
       "headers": [
         {
           "key": "Access-Control-Allow-Origin",
           "value": "https://your-app.vercel.app"
         }
       ]
     }
   ]
   ```

---

## 六、验证部署

### 6.1 健康检查

```
curl https://autograph-backend.<yourname>.up.railway.app/api/v1/health
```

### 6.2 检查数据库迁移

```
curl https://autograph-backend.<yourname>.up.railway.app/api/v1/seed-check
```

### 6.3 前端访问

```
https://your-app.vercel.app
```

### 6.4 常见问题

| 问题 | 解决方案 |
|------|---------|
| 502 Bad Gateway | Railway 后端启动失败，检查日志 |
| CORS 错误 | 确认 `ALLOWED_ORIGINS` 包含 Vercel 域名 |
| 数据库连接失败 | 检查 `DATABASE_URL` 格式和密码 |
| 迁移失败 | 本地 `railway run alembic upgrade head` |
| 前端 API 请求失败 | 检查 `VITE_API_BASE_URL` 是否正确 |
| 构建失败（Vercel） | 检查 `vercel.json` 和 Build Command |

---

## 七、成本估算

| 服务 | 计划 | 成本 |
|------|------|------|
| Railway | Hobby（1GB RAM, 2 CPUs, 100h/month） | **$5/月** 或免费 |
| Railway PostgreSQL | Hobby（1 row limit, 1GB storage） | **$5/月** 或免费 |
| Vercel | Hobby（100GB bandwidth, 100h deploy） | **免费** |
| 域名（可选） | 可绑定自定义域名 | ~$10/年 |
| **合计** | | **~$10/月**（使用付费计划时） |

Railway Hobby + Vercel Hobby 在限额内均免费。

---

## 八、快速命令汇总

```bash
# 安装工具
npm install -g @railway/cli vercel

# Railway
railway login
railway init
railway add postgresql
railway run alembic upgrade head
railway logs -f

# Vercel
cd frontend
vercel --prod
vercel logs
```
