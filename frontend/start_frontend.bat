@echo off
echo 启动 Autograph.ai 前端开发服务器...

cd /d "%~dp0"

REM 检查Node.js环境
node --version >nul 2>&1
if errorlevel 1 (
    echo 错误: Node.js未安装或未添加到PATH
    echo 请先运行 install_dependencies.bat 安装环境
    pause
    exit /b 1
)

REM 检查依赖是否已安装
if not exist "node_modules" (
    echo 错误: 依赖未安装
    echo 请先运行 install_dependencies.bat 安装依赖
    pause
    exit /b 1
)

REM 检测包管理器
set package_manager=npm
if exist "yarn.lock" set package_manager=yarn
if exist "pnpm-lock.yaml" set package_manager=pnpm

echo 使用包管理器: %package_manager%

REM 检查后端服务状态
echo 检查后端服务连接...
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost:8888/health' -TimeoutSec 5 -UseBasicParsing; if ($response.StatusCode -eq 200) { Write-Host '✅ 后端服务运行正常' } else { Write-Host '⚠️  后端服务状态异常' } } catch { Write-Host '❌ 后端服务未启动 (http://localhost:8888)' }"

REM 检查端口占用
echo 检查前端端口 (5173)...
netstat -an | findstr ":5173" >nul
if not errorlevel 1 (
    echo 警告: 端口5173已被占用
    echo 是否终止占用进程？(y/n)
    set /p kill_process=
    if /i "%kill_process%"=="y" (
        for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173"') do (
            taskkill /f /pid %%a >nul 2>&1
        )
        echo 已终止占用进程
    )
)

REM 显示启动信息
echo.
echo 🚀 启动前端开发服务器...
echo 📍 开发地址: http://localhost:5173
echo 🔗 API代理: http://localhost:5173/api -^> http://localhost:8888
echo 📱 网络地址: 将在启动后显示
echo.
echo 💡 提示:
echo - 按 Ctrl+C 停止服务器
echo - 修改代码后会自动热重载
echo - 确保后端服务已启动
echo.

REM 启动开发服务器
if "%package_manager%"=="npm" (
    npm run dev
) else if "%package_manager%"=="yarn" (
    yarn dev
) else if "%package_manager%"=="pnpm" (
    pnpm dev
)

if errorlevel 1 (
    echo.
    echo ❌ 启动失败！
    echo.
    echo 常见解决方案:
    echo 1. 检查依赖是否完整安装
    echo 2. 检查端口5173是否被占用
    echo 3. 检查后端服务是否正常运行
    echo 4. 重新安装依赖: %package_manager% install
    echo.
    pause
    exit /b 1
)

echo.
echo 前端服务已停止
pause