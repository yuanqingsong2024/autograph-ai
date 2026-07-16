@echo off
chcp 65001 >nul

echo.
echo ==========================================
echo   停止 Autograph.ai 服务
echo ==========================================
echo.

REM 停止后端服务
echo [信息] 停止后端服务...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
    echo [成功] 后端服务已停止
)

REM 停止前端服务
echo [信息] 停止前端服务...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :4173 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
    echo [成功] 前端服务已停止
)

REM 停止 Docker 服务
echo [信息] 停止 Docker 服务...
docker compose down
if %errorlevel% equ 0 (
    echo [成功] Docker 服务已停止
)

echo.
echo [成功] 所有服务已停止
echo.

pause
