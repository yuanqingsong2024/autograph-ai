# Autograph.ai 部署指南

> 本项目采用 **Vercel（前端）+ Railway（后端）** 架构部署。
> 预估成本：**$10/月**（Vercel Hobby $0 + Railway Starter $5 + PostgreSQL $5）
> 前置工具：**Railway CLI**（执行数据库迁移必需）：`npm install -g @railway/cli`

---

## 目录

1. [架构概览](#架构概览)
2. [Railway 后端部署](#railway-后端部署)
3. [Vercel 前端部署](#vercel-前端部署)
4. [本地开发](#本地开发)
5. [域名绑定（可选）](#域名绑定可选)
6. [故障排查](#故障排查)

---

## 架构概览

```
用户浏览器
     │
     ▼
┌─────────────────────────┐
│   Vercel (前端)         │   静态文件托管，Vue 3 SPA
│   *.vercel.app          │   axios 直连 Railway 后端
└─────────┬───────────────┘
          │ HTTP (API 请求)
          ▼
┌─────────────────────────┐
│   Railway (后端)         │   FastAPI + uvicorn
│   *.up.railway.app      │   PostgreSQL 数据库
│   (PostgreSQL add-on)   │   JWT 认证
└─────────────────────────┘
```

**通信方式**：前端 axios 携带 `Authorization: Bearer <token>` 直接请求 Railway 后端 URL（无需 API 代理）。

---

## Railway 后端部署

### 步骤 1：创建 Railway 项目

1. 登录 [Railway](https://railway.app)（推荐用 GitHub 账号登录）
2. 点击 **New Project** → **Deploy from GitHub repo** → 选择 `autograph.ai` 仓库
3. Railway 会自动检测到 `railway.json`，使用 **NIXPACKS** 构建

### 步骤 2：添加 PostgreSQL 数据库

1. 在 Railway 项目中，点击 **Add a Plugin** → **PostgreSQL**
2. Railway 会自动创建 PostgreSQL 实例并注入 `DATABASE_URL` 环境变量
3. 记下生成的连接字符串（格式：`postgresql://user:pass@host.railway.app:port/db`）

### 步骤 3：配置环境变量

在 Railway 项目 **Settings → Environment Variables** 中添加以下变量：

| 变量名 | 值 | 说明 |
|--------|----|------|
| `ENVIRONMENT` | `production` | 开启生产模式 CORS |
| `DATABASE_TYPE` | `postgresql` | 使用 PostgreSQL |
| `DATABASE_URL` | *(Railway 自动注入)* | PostgreSQL 连接字符串 |
| `ALLOWED_ORIGINS` | `https://your-app.vercel.app` | CORS 白名单（部署前端后填入） |
| `JWT_SECRET_KEY` | *(生成命令见下)* | JWT 签名密钥 |
| `SECRET_KEY` | *(同 JWT_SECRET_KEY)* | 会话加密密钥 |
| `ENCRYPTION_MASTER_KEY` | *(同 JWT_SECRET_KEY)* | API Key 加密密钥 |
| `DEBUG` | `false` | 关闭调试模式 |
| `LOG_LEVEL` | `INFO` | 日志级别 |
| `LOG_FILE_ENABLED` | `false` | 关闭文件日志 |
| `MINIO_ENABLED` | `false` | 禁用 MinIO（文件上传暂不支持） |
| `REDIS_ENABLE` | `false` | 开发可 false（内存配额回退）；生产多实例必须 `true` + Redis（compose `redis` 服务或外部实例）。超额错误码 `QUOTA_EXCEEDED`；生产 Redis 宕机为 `QUOTA_BACKEND_UNAVAILABLE`（AG-GAP-010） |
| `SKIP_SCHEDULER` | `true` | 禁用后台调度器 |

**生成 JWT_SECRET_KEY**：
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 步骤 4：填入 AI API Key

| 变量名 | 值 |
|--------|----|
| `DASHSCOPE_API_KEY` | 你的Claude API Key |
| `OPENAI_API_KEY` | 你的 OpenAI API Key（可选） |
| `ZHIPUAI_API_KEY` | 你的智谱 AI API Key（可选） |

> **至少配置一个**，否则 AI 功能（内容生成/优化/分析）无法使用。

### 步骤 5：运行数据库迁移（重要！首次部署必须执行）

Railway 部署完成后，必须执行一次 Alembic 迁移来创建所有数据库表：

**方式 A：通过 Railway 控制台 Shell（推荐）**

1. Railway 项目 → **Deployments** → 等待最新部署状态变为 `SUCCESSFUL`
2. 点击该部署 → **Runtime Logs** 面板右上角 → **Shell**
3. 在 Shell 中执行：
   ```bash
   cd backend && alembic upgrade head
   ```
   预期输出：`Running migration xxx_initial_schema ... done`

**方式 B：通过 Railway CLI**

```bash
# 安装 Railway CLI
npm install -g @railway/cli

# 登录
railway login

# 关联项目（首次需要）
railway link

# 在 Railway 环境中运行迁移
railway run alembic upgrade head
```

> ⚠️ **如果不执行此步骤**，数据库将没有表，所有 API 请求都会返回 500 错误。

### 步骤 6：验证后端

部署完成后，访问 `https://<your-app>.up.railway.app/docs` 查看 Swagger 文档。

健康检查：`https://<your-app>.up.railway.app/api/health`

---

## Vercel 前端部署

### 步骤 1：创建 Vercel 项目

1. 登录 [Vercel](https://vercel.com)（推荐用 GitHub 账号登录）
2. 点击 **Add New → Project** → 导入 `autograph.ai` 仓库
3. 配置 **Root Directory**：`frontend`
4. **Build Command**：`npm install --legacy-peer-deps && npm run build`
5. **Output Directory**：`dist`
6. **Install Command**：`npm install --legacy-peer-deps`

### 步骤 2：配置环境变量

在 Vercel 项目 **Settings → Environment Variables** 中添加：

| 变量名 | 值 | 运行环境 |
|--------|----|----------|
| `VITE_API_BASE_URL` | `https://<your-railway-app>.up.railway.app` | Production, Preview, Development |
| `NODE_ENV` | `production` | Production |

> 填入 Railway 后端部署后分配的域名，例如：
> `VITE_API_BASE_URL=https://autograph-backend-johndoe.up.railway.app`

### 步骤 3：部署

点击 **Deploy**，Vercel 会自动构建并部署。

部署完成后，访问 `https://<your-app>.vercel.app`。

### 步骤 4：更新 Railway CORS

回到 Railway 后台，将 Vercel 分配的域名填入 `ALLOWED_ORIGINS`：

```
ALLOWED_ORIGINS=https://your-app.vercel.app
```

如果是预览部署（branch deploy），还需加上：
```
ALLOWED_ORIGINS=https://your-app.vercel.app,https://your-app-git-branch.vercel.app
```

---

## 本地开发

本地开发仍然使用原有的 `deploy.sh` / `deploy.bat` 脚本，或手动启动：

```bash
# 后端
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8888

# 前端（新窗口）
cd frontend
npm run dev
```

本地开发不受 `.env.production.example` 影响（后端仍读取 `.env`，前端 Vite dev server 使用 proxy 转发 `/api` 到 `localhost:8888`）。

---

## 域名绑定（可选）

### Railway 自定义域名

1. Railway 项目 → **Settings → Domains**
2. 添加你的域名，按提示配置 DNS（CNAME 指向 `lb.railway.app`）
3. Railway 自动提供免费 HTTPS

### Vercel 自定义域名

1. Vercel 项目 → **Settings → Domains**
2. 添加你的域名，Vercel 自动配置 HTTPS 和重定向

### 更新 CORS

绑定自定义域名后，在 Railway 的 `ALLOWED_ORIGINS` 中加入：
```
ALLOWED_ORIGINS=https://your-custom-domain.com
```

---

## 故障排查

### 1. CORS 错误

**症状**：`Access-Control-Allow-Origin` 错误

**解决**：
- 确认 Railway 的 `ENVIRONMENT=production` 且 `ALLOWED_ORIGINS` 包含 Vercel 域名
- 确认 `ALLOWED_ORIGINS` 中没有尾随空格

### 2. 401 Unauthorized

**症状**：登录后 API 请求返回 401

**解决**：
- 检查 JWT_SECRET_KEY 在 Railway 和本地开发环境是否一致（登录 token 由后端签发）
- 确认前端 `VITE_API_BASE_URL` 指向正确的 Railway 后端地址

### 3. 500 内部错误

**症状**：API 返回 500

**解决**：
- 查看 Railway 部署日志：`Deployments → Logs`
- 确认数据库迁移已执行：`alembic upgrade head`
- 确认 `DATABASE_URL` 格式正确

### 4. SQLite 数据丢失

**症状**：数据库表消失

**原因**：使用了 SQLite 而非 PostgreSQL

**解决**：创建 PostgreSQL add-on，删除旧的 `DATABASE_TYPE=sqlite` 和 `SQLITE_DATABASE_PATH` 变量，重新执行 `alembic upgrade head`。

### 5. AI 功能不工作

**症状**：内容生成/优化返回错误

**解决**：
- 确认 Railway 环境变量中有至少一个 `*_API_KEY`（`DASHSCOPE_API_KEY` 等）
- 检查 Railway 日志中的具体错误信息

---

## 部署检查清单（上线前必查）

> 按以下顺序逐项核对，全部 ✅ 后方可宣布上线就绪。

### Railway 后端

- [ ] `ENVIRONMENT=production`
- [ ] `DATABASE_TYPE=postgresql`
- [ ] `DATABASE_URL` 已由 Railway PostgreSQL add-on 自动注入（无需手动填写）
- [ ] `JWT_SECRET_KEY` / `SECRET_KEY` / `ENCRYPTION_MASTER_KEY` 已生成并填入（长度 ≥ 32 位）
- [ ] `ALLOWED_ORIGINS` 已填入 Vercel 域名（首次部署后补填）
- [ ] `DEBUG=false`
- [ ] `LOG_LEVEL=INFO`
- [ ] `LOG_FILE_ENABLED=false`
- [ ] `MINIO_ENABLED=false`
- [ ] `REDIS_ENABLE=false`
- [ ] `SKIP_SCHEDULER=true`
- [ ] 至少一个 `*_API_KEY` 已配置（DASHSCOPE_API_KEY 等）
- [ ] **alembic upgrade head 已执行**（首次部署最关键步骤）

### Vercel 前端

- [ ] Root Directory = `frontend`
- [ ] Build Command = `npm install --legacy-peer-deps && npm run build`
- [ ] Output Directory = `dist`
- [ ] `VITE_API_BASE_URL` 已填入 Railway 后端域名
- [ ] 首次部署后已将 Vercel 域名回填到 Railway `ALLOWED_ORIGINS`

### 验证测试

- [ ] `https://<railway>.up.railway.app/docs` Swagger 可访问
- [ ] `https://<railway>.up.railway.app/api/health` 返回 200
- [ ] 前端注册/登录流程正常（JWT 认证链路验证）
- [ ] AI 内容生成功能正常（至少一个 provider 可用）
- [ ] CORS 无报错（浏览器控制台 clean）

### 相关文件

| 文件 | 用途 |
|------|------|
| `railway.json` | Railway 部署配置 |
| `Procfile` | Railway 启动命令 |
| `backend/.env.production.example` | 后端生产环境变量模板 |
| `frontend/.env.example` | 前端生产环境变量模板 |
| `DEVELOPMENT_PLAN.md` | 开发规划总览 |
