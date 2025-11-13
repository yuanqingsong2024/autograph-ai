@echo off
REM Autograph.ai 生产环境配置脚本 (Windows)
REM 用途：自动化生产环境的初始配置

setlocal enabledelayedexpansion

echo ==========================================
echo Autograph.ai 生产环境配置向导
echo ==========================================
echo.

REM 检查是否已存在.env文件
if exist "backend\.env" (
    echo 警告: backend\.env 文件已存在
    set /p OVERWRITE="是否覆盖现有配置? (y/N): "
    if /i not "!OVERWRITE!"=="y" (
        echo 配置已取消
        exit /b 0
    )
)

REM 复制生产环境模板
echo 正在复制生产环境配置模板...
copy /Y backend\.env.production backend\.env >nul
echo [OK] 配置模板已复制
echo.

REM 生成安全密钥（使用PowerShell）
echo 正在生成安全密钥...
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set SECRET_KEY=%%i
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set JWT_SECRET_KEY=%%i
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set ENCRYPTION_KEY=%%i

REM 更新.env文件中的密钥
powershell -Command "(Get-Content backend\.env) -replace 'your_production_secret_key_here', '%SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'your_production_jwt_secret_key_here', '%JWT_SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'your_production_encryption_master_key_here', '%ENCRYPTION_KEY%' | Set-Content backend\.env"

echo [OK] 安全密钥已生成
echo.

REM 数据库配置
echo ==========================================
echo 数据库配置
echo ==========================================
set /p DB_TYPE="数据库类型 (postgresql/sqlite) [postgresql]: "
if "!DB_TYPE!"=="" set DB_TYPE=postgresql

if /i "!DB_TYPE!"=="postgresql" (
    set /p DB_HOST="数据库主机: "
    set /p DB_PORT="数据库端口 [5432]: "
    if "!DB_PORT!"=="" set DB_PORT=5432
    set /p DB_NAME="数据库名称: "
    set /p DB_USER="数据库用户名: "
    set /p DB_PASSWORD="数据库密码: "
    
    set DATABASE_URL=postgresql://!DB_USER!:!DB_PASSWORD!@!DB_HOST!:!DB_PORT!/!DB_NAME!
    powershell -Command "(Get-Content backend\.env) -replace 'DATABASE_TYPE=.*', 'DATABASE_TYPE=postgresql' | Set-Content backend\.env"
    powershell -Command "(Get-Content backend\.env) -replace 'DATABASE_URL=.*', 'DATABASE_URL=!DATABASE_URL!' | Set-Content backend\.env"
    echo [OK] PostgreSQL配置已保存
) else (
    powershell -Command "(Get-Content backend\.env) -replace 'DATABASE_TYPE=.*', 'DATABASE_TYPE=sqlite' | Set-Content backend\.env"
    echo [OK] SQLite配置已保存
)
echo.

REM Redis配置
echo ==========================================
echo Redis配置
echo ==========================================
set /p ENABLE_REDIS="启用Redis? (Y/n): "
if "!ENABLE_REDIS!"=="" set ENABLE_REDIS=y

if /i "!ENABLE_REDIS!"=="y" (
    set /p REDIS_HOST="Redis主机 [localhost]: "
    if "!REDIS_HOST!"=="" set REDIS_HOST=localhost
    set /p REDIS_PORT="Redis端口 [6379]: "
    if "!REDIS_PORT!"=="" set REDIS_PORT=6379
    set /p REDIS_PASSWORD="Redis密码 (可选): "
    
    powershell -Command "(Get-Content backend\.env) -replace 'REDIS_ENABLE=.*', 'REDIS_ENABLE=true' | Set-Content backend\.env"
    powershell -Command "(Get-Content backend\.env) -replace 'REDIS_HOST=.*', 'REDIS_HOST=!REDIS_HOST!' | Set-Content backend\.env"
    powershell -Command "(Get-Content backend\.env) -replace 'REDIS_PORT=.*', 'REDIS_PORT=!REDIS_PORT!' | Set-Content backend\.env"
    powershell -Command "(Get-Content backend\.env) -replace 'REDIS_PASSWORD=.*', 'REDIS_PASSWORD=!REDIS_PASSWORD!' | Set-Content backend\.env"
    echo [OK] Redis配置已保存
) else (
    powershell -Command "(Get-Content backend\.env) -replace 'REDIS_ENABLE=.*', 'REDIS_ENABLE=false' | Set-Content backend\.env"
    echo [WARNING] Redis已禁用
)
echo.

REM 成本控制配置
echo ==========================================
echo 成本控制配置
echo ==========================================
set /p MAX_COST="月度成本预算（元） [500]: "
if "!MAX_COST!"=="" set MAX_COST=500
set /p COST_THRESHOLD="成本告警阈值（%%） [80]: "
if "!COST_THRESHOLD!"=="" set COST_THRESHOLD=80

powershell -Command "(Get-Content backend\.env) -replace 'MAX_MONTHLY_COST=.*', 'MAX_MONTHLY_COST=!MAX_COST!.00' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'COST_ALERT_THRESHOLD=.*', 'COST_ALERT_THRESHOLD=!COST_THRESHOLD!.00' | Set-Content backend\.env"
echo [OK] 成本控制配置已保存
echo.

REM 创建必要的目录
echo 正在创建必要的目录...
if not exist "logs" mkdir logs
if not exist "backups" mkdir backups
if not exist "database" mkdir database
echo [OK] 目录已创建
echo.

REM 显示配置摘要
echo ==========================================
echo 配置摘要
echo ==========================================
echo 数据库类型: !DB_TYPE!
echo Redis: 已启用
echo 月度预算: ¥!MAX_COST!
echo 告警阈值: !COST_THRESHOLD!%%
echo.

REM 显示下一步操作
echo ==========================================
echo 下一步操作
echo ==========================================
echo 1. 编辑 backend\.env 文件，配置API密钥：
echo    - JUHE_API_KEY
echo    - JINA_READER_API_KEY
echo    - DIFY_API_KEY
echo    - AI模型API密钥
echo.
echo 2. 验证配置：
echo    python scripts\verify_config.py
echo.
echo 3. 初始化数据库：
echo    python scripts\init_database.py
echo.
echo 4. 启动应用：
echo    cd backend ^&^& python main.py
echo.
echo [OK] 配置完成！
echo.
pause
