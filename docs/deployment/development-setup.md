# 开发环境部署文档

## 概述

本文档详细说明如何在本地搭建 Autograph.ai 开发环境，包括前端开发、后端开发和环境配置。

## 系统要求

### 硬件要求
- CPU: 双核及以上
- 内存: 8GB 及以上（推荐 16GB）
- 磁盘: 至少 10GB 可用空间

### 软件要求
- **Node.js**: 18.x 或更高版本
- **Python**: 3.9 或更高版本
- **Git**: 最新版本
- **操作系统**: Windows 10+, macOS 10.15+, Linux (Ubuntu 20.04+)

## 前端开发环境

### 1. 安装 Node.js

**Windows**
```bash
# 下载并安装 Node.js LTS 版本
# https://nodejs.org/

# 验证安装
node --version  # 应显示 v18.x.x 或更高
npm --version   # 应显示 9.x.x 或更高
```

**macOS**
```bash
# 使用 Homebrew 安装
brew install node@18

# 验证安装
node --version
npm --version
```

**Linux (Ubuntu/Debian)**
```bash
# 使用 NodeSource 仓库
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# 验证安装
node --version
npm --version
```

### 2. 克隆项目

```bash
# 克隆仓库
git clone https://github.com/your-org/autograph-ai.git
cd autograph-ai
```

### 3. 安装前端依赖

```bash
# 进入前端目录
cd frontend

# 安装依赖（推荐使用 npm）
npm install

# 或使用 yarn
yarn install

# 或使用 pnpm（更快）
pnpm install
```

**常见问题**

如果遇到依赖安装失败：
```bash
# 清除缓存
npm cache clean --force

# 删除 node_modules 和 package-lock.json
rm -rf node_modules package-lock.json

# 重新安装
npm install
```

### 4. 配置前端环境变量

创建 `.env` 文件：
```bash
# 复制环境变量模板
cp .env.example .env
```

编辑 `.env` 文件：
```env
# API 基础 URL
VITE_API_BASE_URL=http://localhost:8888/api

# 应用标题
VITE_APP_TITLE=Autograph.ai

# 开发模式
NODE_ENV=development

# 端口（可选，默认 5173）
VITE_PORT=5173
```

### 5. 启动前端开发服务器

```bash
# 启动开发服务器
npm run dev

# 或使用 Windows 批处理脚本
start_frontend.bat

# 或使用 Shell 脚本（macOS/Linux）
./start_frontend.sh
```

访问 http://localhost:5173 查看应用。

**开发服务器特性**
- 热模块替换（HMR）- 代码修改后自动刷新
- 快速冷启动 - Vite 提供极速的开发体验
- 源码映射 - 便于调试
- 错误覆盖 - 在浏览器中显示编译错误

### 6. 前端开发工具配置

**VS Code 推荐插件**
```json
{
  "recommendations": [
    "Vue.volar",
    "Vue.vscode-typescript-vue-plugin",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "bradlc.vscode-tailwindcss"
  ]
}
```

**ESLint 配置**
项目已配置 ESLint，运行检查：
```bash
npm run lint

# 自动修复
npm run lint:fix
```

**Prettier 配置**
格式化代码：
```bash
npm run format
```

## 后端开发环境

### 1. 安装 Python

**Windows**
```bash
# 下载并安装 Python 3.9+
# https://www.python.org/downloads/

# 验证安装
python --version  # 应显示 Python 3.9.x 或更高
pip --version
```

**macOS**
```bash
# 使用 Homebrew 安装
brew install python@3.9

# 验证安装
python3 --version
pip3 --version
```

**Linux (Ubuntu/Debian)**
```bash
# 安装 Python 3.9
sudo apt-get update
sudo apt-get install python3.9 python3.9-venv python3-pip

# 验证安装
python3 --version
pip3 --version
```

### 2. 创建虚拟环境

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 验证虚拟环境
which python  # 应指向 venv 中的 python
```

### 3. 安装后端依赖

```bash
# 确保虚拟环境已激活
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt

# 或使用 Windows 批处理脚本
install_dependencies.bat
```

**依赖说明**
- `fastapi` - Web 框架
- `uvicorn` - ASGI 服务器
- `sqlalchemy` - ORM
- `pydantic` - 数据验证
- `python-jose` - JWT 处理
- `passlib` - 密码哈希
- `openai` - OpenAI API 客户端
- `requests` - HTTP 客户端
- `beautifulsoup4` - HTML 解析
- `pandas` - 数据处理

### 4. 配置后端环境变量

创建 `.env` 文件：
```bash
# 复制环境变量模板
cp .env.example .env
```

编辑 `.env` 文件：
```env
# 数据库配置
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db

# JWT 配置
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# CORS 配置（开发环境）
CORS_ORIGINS=*

# OpenAI 配置（可选）
OPENAI_API_KEY=sk-your-api-key

# Claude 配置（可选）
ANTHROPIC_API_KEY=your-claude-api-key

# 日志级别
LOG_LEVEL=INFO

# 服务器配置
HOST=0.0.0.0
PORT=8888
```

### 5. 初始化数据库

```bash
# 创建数据库目录
mkdir -p database

# 运行数据库初始化脚本
python scripts/init_database.py

# 或使用数据库管理脚本
python scripts/db_manager.py
```

数据库文件将创建在 `database/autograph_ai.db`。

### 6. 启动后端开发服务器

```bash
# 确保虚拟环境已激活
# 启动服务器
python main.py

# 或使用 Uvicorn 直接启动
uvicorn main:app --reload --host 0.0.0.0 --port 8888

# 或使用 Windows 批处理脚本
start_backend.bat
```

访问 http://localhost:8888/docs 查看 API 文档（Swagger UI）。

**开发服务器特性**
- 自动重载 - 代码修改后自动重启
- 交互式 API 文档 - Swagger UI 和 ReDoc
- 详细日志 - 请求和错误日志
- 调试模式 - 详细的错误堆栈

### 7. 后端开发工具配置

**VS Code 推荐插件**
```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "ms-python.black-formatter",
    "ms-python.flake8"
  ]
}
```

**代码格式化**
```bash
# 使用 Black 格式化
black .

# 使用 isort 排序导入
isort .
```

**代码检查**
```bash
# 使用 flake8 检查
flake8 .

# 使用 mypy 类型检查
mypy .
```

## 环境配置

### 数据库配置

**SQLite（默认）**
```env
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db
```

优点：
- 零配置，开箱即用
- 轻量级，适合开发
- 易于备份和迁移

**PostgreSQL（可选）**
```env
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://username:password@localhost:5432/autograph
```

安装 PostgreSQL：
```bash
# Windows - 下载安装包
# https://www.postgresql.org/download/windows/

# macOS
brew install postgresql@14
brew services start postgresql@14

# Linux
sudo apt-get install postgresql-14
sudo systemctl start postgresql
```

创建数据库：
```bash
# 连接到 PostgreSQL
psql -U postgres

# 创建数据库和用户
CREATE DATABASE autograph;
CREATE USER autograph_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE autograph TO autograph_user;
\q
```

### AI 服务配置

**OpenAI API**
```env
OPENAI_API_KEY=sk-your-api-key
OPENAI_MODEL=gpt-4
OPENAI_MAX_TOKENS=2000
```

获取 API Key：https://platform.openai.com/api-keys

**Claude API**
```env
ANTHROPIC_API_KEY=your-claude-api-key
CLAUDE_MODEL=claude-3-sonnet-20240229
```

获取 API Key：https://console.anthropic.com/

### 代理配置（可选）

如果需要通过代理访问外部 API：
```env
HTTP_PROXY=http://proxy.example.com:8080
HTTPS_PROXY=http://proxy.example.com:8080
NO_PROXY=localhost,127.0.0.1
```

## 完整启动流程

### 方式一：手动启动

**终端 1 - 后端**
```bash
cd backend
source venv/bin/activate  # Windows: venv\Scripts\activate
python main.py
```

**终端 2 - 前端**
```bash
cd frontend
npm run dev
```

### 方式二：使用启动脚本

**Windows**
```bash
# 启动后端
cd backend
start_backend.bat

# 启动前端
cd frontend
start_frontend.bat
```

**macOS/Linux**
```bash
# 启动后端
cd backend
./start_backend.sh

# 启动前端
cd frontend
./start_frontend.sh
```

### 方式三：使用根目录脚本

```bash
# 同时启动前后端（如果有提供）
./start.bat  # Windows
./start.sh   # macOS/Linux
```

## 验证安装

### 1. 检查后端服务

访问 http://localhost:8888/docs，应该看到 Swagger UI 界面。

测试健康检查端点：
```bash
curl http://localhost:8888/api/health
```

预期响应：
```json
{
  "status": "ok",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 2. 检查前端应用

访问 http://localhost:5173，应该看到登录页面。

检查控制台是否有错误：
- 打开浏览器开发者工具（F12）
- 查看 Console 标签
- 确保没有红色错误信息

### 3. 测试前后端通信

在前端登录页面尝试登录：
- 用户名：`admin`（如果已创建）
- 密码：`admin123`

如果能成功登录并跳转到仪表盘，说明前后端通信正常。

## 常见问题

### 前端问题

**问题：端口 5173 已被占用**
```bash
# 修改端口
# 编辑 .env 文件
VITE_PORT=5174

# 或在启动时指定
npm run dev -- --port 5174
```

**问题：依赖安装失败**
```bash
# 清除缓存并重新安装
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

**问题：无法连接到后端 API**
- 检查后端服务是否启动
- 检查 `.env` 中的 `VITE_API_BASE_URL` 是否正确
- 检查浏览器控制台的网络请求

### 后端问题

**问题：端口 8888 已被占用**
```bash
# 修改端口
# 编辑 .env 文件
PORT=8889

# 同时修改前端 .env
VITE_API_BASE_URL=http://localhost:8889/api
```

**问题：依赖安装失败**
```bash
# 升级 pip
pip install --upgrade pip

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**问题：数据库连接失败**
- 检查数据库文件路径是否正确
- 检查数据库目录是否有写权限
- 如果使用 PostgreSQL，检查服务是否启动

**问题：虚拟环境激活失败**
```bash
# Windows PowerShell 执行策略问题
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 或使用 CMD 而不是 PowerShell
```

### 数据库问题

**问题：SQLite 数据库锁定**
```bash
# 关闭所有连接到数据库的进程
# 删除锁文件
rm database/autograph_ai.db-journal
```

**问题：PostgreSQL 连接被拒绝**
```bash
# 检查 PostgreSQL 服务状态
# Windows
sc query postgresql-x64-14

# macOS
brew services list

# Linux
sudo systemctl status postgresql
```

## 开发工作流

### 1. 创建新功能分支

```bash
git checkout -b feature/your-feature-name
```

### 2. 开发和测试

- 修改代码
- 在浏览器中测试
- 检查控制台错误
- 运行单元测试

### 3. 代码检查

```bash
# 前端
cd frontend
npm run lint
npm run format

# 后端
cd backend
black .
flake8 .
```

### 4. 提交代码

```bash
git add .
git commit -m "feat: add your feature description"
git push origin feature/your-feature-name
```

### 5. 创建 Pull Request

在 GitHub/GitLab 上创建 PR，等待代码审查。

## 调试技巧

### 前端调试

**使用 Vue DevTools**
- 安装 Vue DevTools 浏览器扩展
- 在开发者工具中查看组件树
- 检查 Pinia 状态
- 查看路由信息

**使用浏览器调试器**
```javascript
// 在代码中添加断点
debugger;

// 或使用 console.log
console.log('Debug info:', data);
```

### 后端调试

**使用 Python 调试器**
```python
# 在代码中添加断点
import pdb; pdb.set_trace()

# 或使用 breakpoint()（Python 3.7+）
breakpoint()
```

**使用 VS Code 调试**
创建 `.vscode/launch.json`：
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "main:app",
        "--reload",
        "--host", "0.0.0.0",
        "--port", "8888"
      ],
      "jinja": true,
      "justMyCode": true
    }
  ]
}
```

## 性能优化建议

### 开发环境优化

**前端**
- 使用 Vite 的预构建功能
- 启用 HMR（默认启用）
- 减少不必要的依赖

**后端**
- 使用 `--reload` 仅在开发时
- 配置合理的日志级别
- 使用 SQLite 而不是 PostgreSQL（开发时）

### 系统资源优化

- 关闭不必要的后台应用
- 使用 SSD 存储项目文件
- 增加系统内存（推荐 16GB）

## 下一步

- 阅读 [API 文档](../api/api-overview.md)
- 查看 [开发者指南](../guides/developer-guide.md)
- 了解 [代码规范](../guides/developer-guide.md#代码规范)
- 学习 [架构设计](../architecture/system-design.md)

## 获取帮助

- 查看 [常见问题](../guides/faq.md)
- 提交 [Issue](https://github.com/your-org/autograph-ai/issues)
- 加入开发者社区
