@echo off
chcp 65001 >nul

echo.
echo ==========================================
echo   Autograph.ai 服务状态
echo ==========================================
echo.

REM 检查后端服务
echo 后端服务 (8000):
netstat -ano | findstr :8000 | findstr LISTENING >nul 2>&1
if %errorlevel% equ 0 (
    echo [运行中] http://localhost:8000
) else (
    echo [未运行]
)

echo.

REM 检查前端服务
echo 前端服务 (4173):
netstat -ano | findstr :4173 | findstr LISTENING >nul 2>&1
if %errorlevel% equ 0 (
    echo [运行中] http://localhost:4173
) else (
    echo [未运行]
)

echo.

REM 检查 Docker 服务
echo Docker 服务状态:
docker compose ps

echo.

pause
