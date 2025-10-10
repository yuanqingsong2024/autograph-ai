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
uvicorn main:app --host 0.0.0.0 --port 8888 --reload

pause