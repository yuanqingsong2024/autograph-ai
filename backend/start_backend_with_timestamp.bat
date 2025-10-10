@echo off
echo [%date% %time%] Starting Autograph AI Backend with Timestamp Logging...
echo.

cd /d "%~dp0"

REM 激活虚拟环境（如果存在）
if exist "venv\Scripts\activate.bat" (
    echo [%date% %time%] Activating virtual environment...
    call venv\Scripts\activate.bat
)

REM 启动服务器
echo [%date% %time%] Starting server with timestamp logging...
python start_server.py

pause