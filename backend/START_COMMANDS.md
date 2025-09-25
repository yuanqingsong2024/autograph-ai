# Autograph.ai 后端启动命令指南

## 🚀 快速启动

### 基本启动命令
```bash
# 进入后端目录
cd backend

# 激活虚拟环境（如果使用）
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

# 启动开发服务器
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 📋 启动命令详解

### 1. 开发环境启动

#### 标准开发模式
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

#### 参数说明
- `main:app` - 指定应用入口（main.py文件中的app对象）
- `--host 0.0.0.0` - 监听所有网络接口
- `--port 8000` - 指定端口号
- `--reload` - 文件变更时自动重载（仅开发环境使用）

#### 自定义端口启动
```bash
# 使用8001端口
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# 使用8080端口
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### 2. 生产环境启动

#### 使用Uvicorn（单进程）
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

#### 使用Gunicorn（多进程，推荐）
```bash
# 安装Gunicorn
pip install gunicorn

# 启动4个工作进程
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# 后台运行
nohup gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 > server.log 2>&1 &
```

### 3. 调试模式启动

#### 启用详细日志
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-level debug
```

#### 指定日志配置
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-config logging.conf
```

## 🔧 启动前检查清单

### 1. 环境检查
```bash
# 检查Python版本
python --version

# 检查虚拟环境
which python  # Linux/macOS
where python   # Windows

# 检查依赖安装
pip list | grep fastapi
pip list | grep uvicorn
```

### 2. 配置文件检查
```bash
# 检查.env文件是否存在
ls -la .env  # Linux/macOS
dir .env     # Windows

# 验证数据库连接
python test_remote_connection.py
```

### 3. 端口检查
```bash
# 检查端口占用
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/macOS

# 杀死占用进程（如需要）
taskkill /PID <PID> /F        # Windows
kill -9 <PID>                 # Linux/macOS
```

## 📝 启动脚本

### Windows批处理脚本 (start_backend.bat)
```batch
@echo off
echo 启动 Autograph.ai 后端服务...

cd /d "%~dp0"

REM 激活虚拟环境
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo 虚拟环境已激活
)

REM 检查依赖
python -c "import fastapi, uvicorn" 2>nul
if errorlevel 1 (
    echo 错误: 缺少必要依赖，请先运行安装脚本
    pause
    exit /b 1
)

REM 检查配置文件
if not exist ".env" (
    echo 错误: .env 配置文件不存在
    echo 请复制 .env.example 并配置相关参数
    pause
    exit /b 1
)

REM 启动服务
echo 正在启动后端服务...
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

pause
```

### Linux/macOS Shell脚本 (start_backend.sh)
```bash
#!/bin/bash

echo "启动 Autograph.ai 后端服务..."

# 进入脚本所在目录
cd "$(dirname "$0")"

# 激活虚拟环境
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "虚拟环境已激活"
fi

# 检查依赖
python -c "import fastapi, uvicorn" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "错误: 缺少必要依赖，请先运行安装脚本"
    exit 1
fi

# 检查配置文件
if [ ! -f ".env" ]; then
    echo "错误: .env 配置文件不存在"
    echo "请复制 .env.example 并配置相关参数"
    exit 1
fi

# 启动服务
echo "正在启动后端服务..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 赋予执行权限（Linux/macOS）
```bash
chmod +x start_backend.sh
```

## 🐳 Docker启动

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/autograph
      - REDIS_HOST=redis
    depends_on:
      - db
      - redis
    volumes:
      - .:/app
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

  db:
    image: postgres:16
    environment:
      POSTGRES_DB: autograph
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:8-alpine
    command: redis-server --requirepass yourpassword

volumes:
  postgres_data:
```

### Docker启动命令
```bash
# 构建并启动
docker-compose up --build

# 后台运行
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 停止服务
docker-compose down
```

## 🔍 启动状态检查

### 服务健康检查
```bash
# 检查服务是否启动
curl http://localhost:8000/

# 检查API文档
curl http://localhost:8000/docs

# 检查健康状态
curl http://localhost:8000/health
```

### 日志监控
```bash
# 实时查看日志
tail -f server.log

# 查看错误日志
grep -i error server.log

# 查看最近100行日志
tail -n 100 server.log
```

## ⚠️ 常见启动问题

### 1. 端口被占用
```bash
# 解决方案1: 更换端口
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# 解决方案2: 杀死占用进程
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### 2. 模块导入错误
```bash
# 检查当前目录
pwd

# 检查Python路径
python -c "import sys; print(sys.path)"

# 设置PYTHONPATH
export PYTHONPATH=$PYTHONPATH:$(pwd)  # Linux/macOS
set PYTHONPATH=%PYTHONPATH%;%cd%      # Windows
```

### 3. 数据库连接失败
```bash
# 测试数据库连接
python test_remote_connection.py

# 检查环境变量
python -c "import os; print(os.getenv('DATABASE_URL'))"
```

### 4. 权限问题
```bash
# Linux/macOS权限问题
sudo chown -R $USER:$USER .
chmod +x start_backend.sh
```

## 📊 性能监控

### 启动时间监控
```bash
time uvicorn main:app --host 0.0.0.0 --port 8000
```

### 内存使用监控
```bash
# Linux
ps aux | grep uvicorn

# 使用htop
htop -p $(pgrep uvicorn)
```

### 请求监控
```bash
# 使用ab进行压力测试
ab -n 1000 -c 10 http://localhost:8000/

# 使用wrk进行性能测试
wrk -t12 -c400 -d30s http://localhost:8000/
```

## 🎯 最佳实践

1. **开发环境**: 使用 `--reload` 参数
2. **生产环境**: 使用 Gunicorn 多进程部署
3. **日志管理**: 配置适当的日志级别和轮转
4. **监控**: 设置健康检查和性能监控
5. **安全**: 使用HTTPS和适当的安全头
6. **备份**: 定期备份数据库和配置文件