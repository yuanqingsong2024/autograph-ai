@echo off
echo 安装 Autograph.ai 前端依赖...

cd /d "%~dp0"

REM 检查Node.js版本
echo 检查Node.js环境...
node --version >nul 2>&1
if errorlevel 1 (
    echo 错误: Node.js未安装或未添加到PATH
    echo 请从 https://nodejs.org/ 下载并安装 Node.js 18.0+
    pause
    exit /b 1
)

REM 显示Node.js和npm版本
echo Node.js版本:
node --version
echo npm版本:
npm --version

REM 检查Node.js版本是否符合要求
for /f "tokens=1 delims=." %%a in ('node --version') do set major_version=%%a
set major_version=%major_version:v=%
if %major_version% LSS 16 (
    echo 警告: Node.js版本过低，推荐使用18.0+版本
    echo 当前版本可能导致兼容性问题
)

REM 选择包管理器
echo.
echo 选择包管理器:
echo 1. npm (默认)
echo 2. yarn
echo 3. pnpm (推荐，更快)
set /p pm_choice=请选择 (1-3, 默认为1): 

if "%pm_choice%"=="" set pm_choice=1
if "%pm_choice%"=="2" (
    set package_manager=yarn
    yarn --version >nul 2>&1
    if errorlevel 1 (
        echo 安装yarn...
        npm install -g yarn
    )
) else if "%pm_choice%"=="3" (
    set package_manager=pnpm
    pnpm --version >nul 2>&1
    if errorlevel 1 (
        echo 安装pnpm...
        npm install -g pnpm
    )
) else (
    set package_manager=npm
)

echo 使用包管理器: %package_manager%

REM 清理旧的安装
if exist "node_modules" (
    echo 发现已存在的node_modules目录
    echo 是否清理重新安装？(y/n)
    set /p clean_install=
    if /i "%clean_install%"=="y" (
        echo 清理旧的安装...
        rmdir /s /q node_modules
        if exist "package-lock.json" del package-lock.json
        if exist "yarn.lock" del yarn.lock
        if exist "pnpm-lock.yaml" del pnpm-lock.yaml
    )
)

REM 升级包管理器
echo 升级包管理器...
if "%package_manager%"=="npm" (
    npm install -g npm@latest
) else if "%package_manager%"=="yarn" (
    yarn set version stable
) else if "%package_manager%"=="pnpm" (
    pnpm add -g pnpm@latest
)

REM 安装依赖
echo.
echo 正在安装项目依赖...
echo 这可能需要几分钟时间，请耐心等待...

if "%package_manager%"=="npm" (
    npm install
) else if "%package_manager%"=="yarn" (
    yarn install
) else if "%package_manager%"=="pnpm" (
    pnpm install
)

if errorlevel 1 (
    echo.
    echo 错误: 依赖安装失败
    echo 尝试解决方案:
    echo 1. 检查网络连接
    echo 2. 清除缓存: npm cache clean --force
    echo 3. 删除node_modules重新安装
    echo 4. 使用国内镜像源
    echo.
    echo 设置npm国内镜像源:
    echo npm config set registry https://registry.npmmirror.com/
    pause
    exit /b 1
)

REM 验证安装
echo.
echo 验证安装结果...
if "%package_manager%"=="npm" (
    npm list --depth=0
) else if "%package_manager%"=="yarn" (
    yarn list --depth=0
) else if "%package_manager%"=="pnpm" (
    pnpm list --depth=0
)

REM 检查关键依赖
echo.
echo 检查关键依赖...
node -e "
try {
  require('vue');
  require('vite');
  require('element-plus');
  console.log('✅ 核心依赖检查通过');
} catch (e) {
  console.log('❌ 核心依赖缺失:', e.message);
  process.exit(1);
}
"

if errorlevel 1 (
    echo 错误: 核心依赖检查失败
    pause
    exit /b 1
)

REM 创建启动脚本快捷方式
echo.
echo 创建启动脚本...
if not exist "start_frontend.bat" (
    echo 创建 start_frontend.bat...
)

REM 显示后续步骤
echo.
echo ✅ 前端依赖安装完成！
echo.
echo 后续步骤:
echo 1. 确保后端服务已启动 (http://localhost:8000)
echo 2. 运行 start_frontend.bat 启动前端开发服务器
echo 3. 或手动运行: %package_manager% run dev
echo.
echo 开发服务器地址: http://localhost:5173
echo API代理地址: http://localhost:5173/api
echo.
echo 其他可用命令:
echo - %package_manager% run build    (构建生产版本)
echo - %package_manager% run preview  (预览构建结果)
echo - %package_manager% run lint     (代码检查)
echo - %package_manager% run format   (代码格式化)
echo.

pause