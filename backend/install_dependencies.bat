@echo off
echo 安装 Autograph.ai 后端依赖...

cd /d "%~dp0"

REM 检查Python版本
python --version
if errorlevel 1 (
    echo 错误: Python未安装或未添加到PATH
    pause
    exit /b 1
)

REM 创建虚拟环境（可选）
echo 是否创建虚拟环境？(y/n)
set /p create_venv=
if /i "%create_venv%"=="y" (
    echo 创建虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo 虚拟环境已创建并激活
)

REM 升级pip
echo 升级pip...
python -m pip install --upgrade pip

REM 安装核心依赖
echo 安装核心依赖...
pip install fastapi uvicorn[standard] python-multipart pydantic sqlalchemy python-dotenv requests

REM 安装PostgreSQL支持
echo 安装PostgreSQL支持...
pip install psycopg2-binary

REM 安装其他依赖
echo 安装其他依赖...
pip install redis bcrypt httpx PyJWT beautifulsoup4 pandas numpy pillow markdown jinja2

REM 检查安装结果
echo 检查安装结果...
python -c "import fastapi, uvicorn, psycopg2, redis; print('所有依赖安装成功!')"

REM 复制环境配置文件
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env
        echo 已复制 .env.example 到 .env，请编辑配置文件
    ) else (
        echo 警告: .env.example 文件不存在
    )
)

echo 安装完成！
echo 请编辑 .env 文件配置数据库连接信息
echo 然后运行 start_backend.bat 启动服务

pause