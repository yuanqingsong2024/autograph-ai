# Autograph.ai 后端环境安装指南

## 📋 系统要求

- Python 3.8+
- PostgreSQL 数据库（远程服务器）
- Redis 服务器（远程服务器）
- Windows/Linux/macOS

## 🚀 快速安装

### 1. 克隆项目
```bash
git clone <repository-url>
cd Autograph.ai/backend
```

### 2. 创建虚拟环境（推荐）
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python -m venv venv
source venv/bin/activate
```

### 3. 安装核心依赖
```bash
# 安装基础依赖
pip install fastapi uvicorn[standard] python-multipart pydantic sqlalchemy python-dotenv requests

# 安装PostgreSQL支持
pip install psycopg2-binary

# 安装其他必需依赖
pip install redis bcrypt httpx PyJWT beautifulsoup4 pandas numpy pillow markdown jinja2
```

### 4. 环境配置

#### 4.1 复制环境配置文件
```bash
cp .env.example .env
```

#### 4.2 编辑 `.env` 文件
```env
# JWT配置
JWT_SECRET_KEY=your-super-secret-jwt-key-here
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# GitHub OAuth配置
GITHUB_CLIENT_ID=your_github_client_id
GITHUB_CLIENT_SECRET=your_github_client_secret

# Google OAuth配置
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# 回调地址
REDIRECT_URI=http://localhost:8000/api/auth/callback

# 数据库配置 - PostgreSQL (远程服务器)
DATABASE_URL=postgresql://username:password@host:port/database_name

# PostgreSQL 数据库详细配置
DB_HOST=your_db_host
DB_PORT=5432
DB_NAME=your_database_name
DB_USER=your_username
DB_PASSWORD=your_password

# Redis配置
REDIS_HOST=your_redis_host
REDIS_PORT=6379
REDIS_PASSWORD=your_redis_password
REDIS_DB=8
```

### 5. 数据库连接测试
```bash
# 测试远程数据库连接
python test_remote_connection.py
```

预期输出：
```
🚀 开始测试远程数据库连接...
✅ PostgreSQL连接成功!
✅ Redis连接成功!
✅ SQLAlchemy连接成功!
🎉 所有连接测试通过!
```

## 📦 完整依赖列表

### 核心框架
- `fastapi` - Web框架
- `uvicorn[standard]` - ASGI服务器
- `python-multipart` - 文件上传支持
- `pydantic` - 数据验证

### 数据库相关
- `sqlalchemy` - ORM框架
- `psycopg2-binary` - PostgreSQL驱动
- `redis` - Redis客户端

### 认证与安全
- `bcrypt` - 密码加密
- `PyJWT` - JWT令牌处理
- `python-dotenv` - 环境变量管理

### HTTP客户端
- `httpx` - 异步HTTP客户端
- `requests` - HTTP请求库

### 数据处理
- `pandas` - 数据分析
- `numpy` - 数值计算
- `beautifulsoup4` - HTML解析

### 内容处理
- `pillow` - 图像处理
- `markdown` - Markdown处理
- `jinja2` - 模板引擎

## 🔧 故障排除

### 常见问题

#### 1. psycopg2 安装失败
```bash
# 使用二进制版本
pip install psycopg2-binary
```

#### 2. 数据库连接失败
- 检查 `.env` 文件中的数据库配置
- 确认远程数据库服务器可访问
- 验证用户名和密码正确

#### 3. Redis连接失败
- 检查Redis服务器状态
- 验证Redis配置参数
- 确认网络连接正常

#### 4. 端口占用
```bash
# 查看端口占用情况
netstat -ano | findstr :8000

# 使用不同端口启动
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

## 📝 开发环境配置

### IDE配置建议
- 推荐使用 VS Code 或 PyCharm
- 安装Python扩展
- 配置代码格式化工具（black, flake8）

### 调试配置
```json
// .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "FastAPI Debug",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/main.py",
            "console": "integratedTerminal",
            "env": {
                "PYTHONPATH": "${workspaceFolder}"
            }
        }
    ]
}
```

## 🌐 生产环境部署

### 使用Gunicorn（推荐）
```bash
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### 使用Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 📞 技术支持

如遇到问题，请检查：
1. Python版本是否符合要求
2. 所有依赖是否正确安装
3. 环境变量配置是否正确
4. 数据库和Redis服务是否正常运行