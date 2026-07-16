# SaaS MVP 部署方案：Vercel（前端）+ Railway（后端）

## 方案确认
- **前端**：Vercel 纯静态部署，前端 axios 直连 Railway 后端 URL（`VITE_API_BASE_URL` 环境变量注入）
- **后端**：Railway 部署 FastAPI，PostgreSQL add-on（$5/月）
- **存储**：MinIO 先禁用，文件上传功能暂不上线
- **认证**：JWT Bearer Token（header 方式，Vercel→Railway CORS 天然支持）
- **CORS**：Railway 设置 `ALLOWED_ORIGINS=https://xxx.vercel.app`
- **预算**：Vercel Hobby $0 + Railway Starter $5 + PostgreSQL $5 = **$10/月**

---

## 新建文件（6 个）

### 1. `railway.json` — Railway 部署配置
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS",
    "nixpacks": { "env": { "PYTHON_VERSION": "3.12" } }
  },
  "deploy": {
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```
- Railway 从 repo root 部署，`uvicorn backend.main:app` 已在 main.py 的 `if __name__ == "__main__"` 中配置
- `$PORT` 由 Railway 自动注入

### 2. `Procfile` — Railway 启动命令
```
web: cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```
- 工作目录切到 `backend/`，这样 `backend/main:app` 的相对路径引用生效
- 注意：原 `main.py:693` 硬编码 `"backend.main:app"`，Railway 从 repo root 运行时改为相对路径 `main:app`

### 3. `backend/.env.production.example` — 后端生产环境变量模板
```
ENVIRONMENT=production
DATABASE_TYPE=postgresql
DATABASE_URL=<Railway PostgreSQL 连接字符串>
JWT_SECRET_KEY=<生成 32+ 字符随机密钥>
SECRET_KEY=<随机密钥>
ENCRYPTION_MASTER_KEY=<随机密钥>
ALLOWED_ORIGINS=https://<your-app>.vercel.app,https://<your-app>-*.vercel.app
DEBUG=false
LOG_LEVEL=INFO
LOG_FILE_ENABLED=false
MINIO_ENABLED=false
REDIS_ENABLE=false
SKIP_SCHEDULER=true
```

### 4. `frontend/.env.example` — 前端环境变量模板
```
VITE_API_BASE_URL=https://<your-backend>.up.railway.app
VITE_APP_TITLE=Autograph AI
VITE_APP_VERSION=1.0.0
NODE_ENV=production
```

### 5. `docs/DEPLOYMENT.md` — 部署文档
涵盖：Railway 后端部署步骤（含 PostgreSQL add-on 创建）、Vercel 前端部署步骤（含环境变量配置）、本地验证流程。

### 6. 修改 `backend/main.py:693`
把 `"backend.main:app"` 改为 `sys.modules.get("__main__") and "backend.main:app" or "main:app"`，让 Railway 和本地都用同一行命令启动。

---

## Railway 环境变量（后台配置）
| 变量 | 值 |
|---|---|
| `ENVIRONMENT` | `production` |
| `DATABASE_TYPE` | `postgresql` |
| `DATABASE_URL` | Railway PostgreSQL add-on 连接字符串 |
| `ALLOWED_ORIGINS` | `https://xxx.vercel.app` |
| `JWT_SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `SECRET_KEY` | 同上 |
| `ENCRYPTION_MASTER_KEY` | 同上 |
| `DEBUG` | `false` |
| `LOG_FILE_ENABLED` | `false` |
| `MINIO_ENABLED` | `false` |
| `SKIP_SCHEDULER` | `true` |
| `REDIS_ENABLE` | `false` |

---

## Vercel 环境变量（后台配置）
| 变量 | 值 |
|---|---|
| `VITE_API_BASE_URL` | Railway 后端 URL（如 `https://autograph-backend.up.railway.app`） |
| `NODE_ENV` | `production` |

---

## Vercel 项目设置
- Root Directory: `frontend`
- Build Command: `npm install --legacy-peer-deps && npm run build`
- Output Directory: `dist`
- Install Command: `npm install --legacy-peer-deps`

---

## 本地开发兼容性
- `backend/.env.production.example` 不影响本地开发（本地仍读 `.env`）
- `railway.json` 不影响本地 `uvicorn main:app`
- 前端 `VITE_API_BASE_URL` 在 dev 环境 fallback 到 `/api/v1`（走 Vite proxy），prod 才用 Railway URL

---

## 实施步骤
1. 创建 `railway.json`
2. 创建 `Procfile` + 修正 `main.py` 启动命令路径
3. 创建 `backend/.env.production.example` + `frontend/.env.example`
4. 创建 `docs/DEPLOYMENT.md`
5. 提交
6. 指导用户在 Railway/Vercel 后台配置环境变量（AI API Key 等需手动填入）
7. Railway 首次部署后执行 `alembic upgrade head`（或通过 Railway init 脚本）
