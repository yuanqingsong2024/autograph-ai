# Autograph.ai 一键部署指南

本项目提供了完整的一键部署脚本，支持 Windows、macOS 和 Linux 系统。

## 📋 前置要求

部署前请确保已安装以下软件：

- **Python 3.9+**
- **Node.js 16+**
- **Docker Desktop**（用于 MinIO、RSSHub 等服务）

## 🚀 快速部署

### Windows 系统

双击运行 `deploy.bat` 或在命令行执行：

```cmd
deploy.bat
```

### macOS/Linux 系统

在终端执行：

```bash
chmod +x deploy.sh
./deploy.sh
```

## 📝 部署流程

脚本会自动完成以下步骤：

1. ✅ **检查系统依赖**（Python、Node.js、Docker）
2. 📄 **配置环境变量**（从 `.env.example` 创建 `.env`）
3. 🐳 **启动 Docker 服务**（MinIO、RSSHub、Browserless）
4. 🔧 **安装后端依赖**（创建虚拟环境、安装 Python 包）
5. 💾 **初始化数据库**（创建 SQLite 数据库表）
6. 🎨 **安装前端依赖**（npm install）
7. 🏗️ **构建前端应用**（npm run build）
8. 🚀 **启动后端服务**（FastAPI on port 8000）
9. 🌐 **启动前端服务**（Vite preview on port 4173）

## 🌐 访问地址

部署成功后，可以通过以下地址访问：

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端应用 | http://localhost:4173 | Vue 3 应用界面 |
| 后端 API | http://localhost:8000 | FastAPI 接口 |
| API 文档 | http://localhost:8000/docs | Swagger 文档 |
| MinIO 控制台 | http://localhost:9001 | 对象存储管理（minioadmin/minioadmin123） |
| RSSHub 服务 | http://localhost:1200 | RSS 聚合服务 |

## 🔧 环境配置

首次部署后，请编辑 `.env` 文件配置以下关键参数：

### 必需配置

```bash
# 数据库类型（sqlite 或 postgresql）
DATABASE_TYPE=sqlite

# AI 模型配置（至少配置一个）
DASHSCOPE_API_KEY=your_dashscope_api_key_here  # 通义千问
OPENAI_API_KEY=your_openai_api_key_here         # OpenAI
ZHIPU_API_KEY=your_zhipu_api_key_here           # 智谱AI
```

### 可选配置

```bash
# Redis 缓存（提升性能）
REDIS_ENABLE=true
REDIS_HOST=localhost
REDIS_PORT=6379

# 数据采集 API
JUHE_API_KEY=your_juhe_api_key_here
JINA_READER_API_KEY=your_jina_reader_api_key_here

# RSSHub 配置
RSSHUB_BASE_URL=http://localhost:1200
RSSHUB_ENABLED=true
```

## 🛠️ 管理命令

### 停止服务

**Windows:**
```cmd
stop.bat
```

**macOS/Linux:**
```bash
./stop.sh
```

### 查看状态

**Windows:**
```cmd
status.bat
```

**macOS/Linux:**
```bash
./status.sh
```

### 查看日志

部署后日志文件位于 `logs/` 目录：

- `logs/backend.log` - 后端服务日志
- `logs/frontend.log` - 前端服务日志

**Windows:**
```cmd
type logs\backend.log
type logs\frontend.log
```

**macOS/Linux:**
```bash
tail -f logs/backend.log
tail -f logs/frontend.log
```

## 🐛 常见问题

### 1. 端口被占用

如果遇到端口冲突，可以修改以下配置：

- **后端端口**: 编辑 `deploy.sh/deploy.bat`，修改 `--port 8000`
- **前端端口**: 编辑 `frontend/vite.config.ts` 的 `preview.port`
- **Docker 端口**: 编辑 `docker-compose.yml`

### 2. Python 虚拟环境问题

如果虚拟环境创建失败，可手动创建：

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate.bat
pip install -r requirements.txt
```

### 3. Docker 服务启动失败

确保 Docker Desktop 正在运行：

```bash
docker ps  # 检查 Docker 是否运行
docker compose up -d  # 手动启动服务
```

### 4. 数据库初始化失败

手动初始化数据库：

```bash
cd backend
source venv/bin/activate
python -c "from core.database import init_db; init_db()"
```

### 5. 前端构建失败

检查 Node.js 版本并清理缓存：

```bash
node --version  # 确保 >= 16
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

## 🔄 重新部署

如果需要重新部署，按以下顺序操作：

1. 停止所有服务：`./stop.sh` 或 `stop.bat`
2. 清理构建文件（可选）：
   ```bash
   rm -rf backend/venv frontend/node_modules frontend/dist
   ```
3. 重新运行部署脚本：`./deploy.sh` 或 `deploy.bat`

## 📦 生产环境部署

生产环境建议：

1. **使用 PostgreSQL** 代替 SQLite
2. **配置 Nginx** 反向代理
3. **启用 HTTPS**
4. **配置防火墙规则**
5. **设置进程守护** (systemd/supervisor)
6. **定期备份数据库**

详细的生产环境部署指南请参考项目文档。

## 📞 技术支持

如遇问题，请：

1. 查看日志文件：`logs/backend.log` 和 `logs/frontend.log`
2. 检查服务状态：运行 `status.sh` 或 `status.bat`
3. 提交 Issue 到项目仓库

---

⭐ **提示**: 首次部署完成后，请访问系统配置页面配置 AI API 密钥，才能正常使用内容生成功能。
