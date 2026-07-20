# autograph.ai 快速参考

## 一键启动

```bash
./start.sh              # 启动全部服务（后端 + 前端 + PostgreSQL）
./start.sh backend      # 仅后端
./start.sh frontend     # 仅前端
./start.sh status       # 查看状态
./start.sh stop         # 停止所有服务
```

## 手动启动

### 后端
```bash
cd backend
source venv/bin/activate
python -m uvicorn main:app --reload --port 8000
```

### 前端
```bash
cd frontend
npm run dev
```

### PostgreSQL (Docker)
```bash
docker run -d --name autograph-pg \
  -e POSTGRES_USER=autograph \
  -e POSTGRES_PASSWORD=autograph123 \
  -e POSTGRES_DB=autograph \
  -p 5433:5432 \
  postgres:16-alpine
```

## 数据库迁移

```bash
# SQLite (默认)
cd backend
source venv/bin/activate
alembic upgrade head

# PostgreSQL
DATABASE_URL=postgresql://autograph:autograph123@localhost:5433/autograph \
  alembic upgrade head
```

## 测试

```bash
# 后端测试
cd backend
source venv/bin/activate
pytest -q

# 前端类型检查
cd frontend
npx vue-tsc --noEmit

# 前端构建
cd frontend
npm run build
```

## 服务地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:5173 |
| 后端 API | http://localhost:8000 |
| API 文档 | http://localhost:8000/docs |
| PostgreSQL | localhost:5433 |

## 环境变量

```bash
# .env 文件位置
backend/.env          # 后端配置
.env.production.example  # 生产环境模板

# 常用配置
DATABASE_TYPE=sqlite          # sqlite | postgresql
DATABASE_URL=...              # PostgreSQL 连接串
MINIO_ENABLED=false
SKIP_SCHEDULER=1
```
