@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM Autograph.ai 一键部署脚本 (Windows)

echo.
echo ==========================================
echo   Autograph.ai 一键部署脚本
echo ==========================================
echo.

REM 检查 Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

REM 检查 Node.js
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 Node.js，请先安装 Node.js
    pause
    exit /b 1
)

REM 检查 Docker
where docker >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 Docker，请先安装 Docker Desktop
    pause
    exit /b 1
)

echo [信息] 依赖检查通过
echo.

REM 创建日志目录
if not exist logs mkdir logs

REM 配置环境变量
if not exist .env (
    if exist .env.example (
        copy .env.example .env >nul
        echo [成功] 已创建 .env 文件
        echo [警告] 请编辑 .env 文件配置必要的 API 密钥
        echo.
    ) else (
        echo [错误] .env.example 文件不存在
        pause
        exit /b 1
    )
) else (
    echo [信息] .env 文件已存在，跳过创建
    echo.
)

REM 启动 Docker 服务
echo [信息] 启动 Docker 服务 (MinIO, RSSHub, Browserless)...
docker compose up -d
if %errorlevel% neq 0 (
    echo [错误] Docker 服务启动失败
    pause
    exit /b 1
)
echo [成功] Docker 服务启动成功
echo [信息] MinIO 控制台: http://localhost:9001
echo [信息] RSSHub 服务: http://localhost:1200
echo.

REM 安装后端依赖
echo [信息] 安装后端依赖...
cd backend

if not exist venv (
    python -m venv venv
    echo [成功] 已创建 Python 虚拟环境
)

call venv\Scripts\activate.bat
pip install -r requirements.txt >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 后端依赖安装失败
    cd ..
    pause
    exit /b 1
)
echo [成功] 后端依赖安装完成
echo.

REM 初始化数据库
echo [信息] 初始化数据库...
cd ..
python scripts\init_database.py >nul 2>&1
if %errorlevel% equ 0 (
    echo [成功] 数据库初始化完成
) else (
    echo [警告] 数据库初始化失败，可能已经初始化过
)
echo.

REM 安装前端依赖
echo [信息] 安装前端依赖...
cd frontend
call npm install --legacy-peer-deps
if %errorlevel% neq 0 (
    echo [错误] 前端依赖安装失败
    cd ..
    pause
    exit /b 1
)
echo [成功] 前端依赖安装完成
echo.

REM 构建前端
echo [信息] 构建前端应用...
call npm run build
if %errorlevel% neq 0 (
    echo [错误] 前端构建失败
    cd ..
    pause
    exit /b 1
)
echo [成功] 前端构建完成
echo.

cd ..

REM 启动后端服务
echo [信息] 启动后端服务...
cd backend
call venv\Scripts\activate.bat
start /B cmd /c "uvicorn main:app --host 0.0.0.0 --port 8000 --reload > ..\logs\backend.log 2>&1"
timeout /t 2 /nobreak >nul
echo [成功] 后端服务已启动
echo [信息] 后端日志: logs\backend.log
echo [信息] 后端 API: http://localhost:8000
echo.
cd ..

REM 启动前端服务
echo [信息] 启动前端服务...
cd frontend
start /B cmd /c "npm run preview > ..\logs\frontend.log 2>&1"
timeout /t 2 /nobreak >nul
echo [成功] 前端服务已启动
echo [信息] 前端日志: logs\frontend.log
echo [信息] 前端应用: http://localhost:4173
echo.
cd ..

REM 显示部署信息
echo.
echo ==========================================
echo   Autograph.ai 部署完成！
echo ==========================================
echo.
echo 服务访问地址:
echo   - 前端应用: http://localhost:4173
echo   - 后端 API: http://localhost:8000
echo   - API 文档: http://localhost:8000/docs
echo   - MinIO 控制台: http://localhost:9001 (minioadmin/minioadmin123)
echo   - RSSHub 服务: http://localhost:1200
echo.
echo 日志文件:
echo   - 后端日志: logs\backend.log
echo   - 前端日志: logs\frontend.log
echo.
echo 进程管理:
echo   - 停止服务: stop.bat
echo   - 查看状态: status.bat
echo.
echo ==========================================
echo.

pause
