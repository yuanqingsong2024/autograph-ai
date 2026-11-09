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
REM ⚠️ 源文件必须是入库的去敏模板 .example（backend\.env.production 已解除 git 跟踪，
REM    仓库里【不存在】该文件 ⇒ 从它复制会因源文件缺失而失败）
echo 正在复制生产环境配置模板...
copy /Y backend\.env.production.example backend\.env >nul
echo [OK] 配置模板已复制
echo.

REM 生成安全密钥（使用PowerShell）
echo 正在生成安全密钥...
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set SECRET_KEY=%%i
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set JWT_SECRET_KEY=%%i
for /f %%i in ('powershell -Command "[System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))"') do set ENCRYPTION_KEY=%%i

REM 更新.env文件中的密钥
REM ⚠️ 每个键做【两次】字面量替换：
REM    ① your_production_*_here —— 模板里的规范占位符（与 backend\core\settings.py、
REM       backend\scripts\check_security.py 的不安全默认值登记表一致）
REM    ② placeholder_* —— 上游去敏模板的占位符形态
REM    两种形态都替换 ⇒ 模板占位符形态演进时不会退化成【静默 no-op】。
REM    （replace 找不到目标时【不报错】⇒ 密钥保持占位符原样 ⇒ 弱密钥直接上线）
powershell -Command "(Get-Content backend\.env) -replace 'your_production_secret_key_here', '%SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'placeholder_app_secret_key', '%SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'your_production_jwt_secret_key_here', '%JWT_SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'placeholder_jwt_secret_key', '%JWT_SECRET_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'your_production_encryption_master_key_here', '%ENCRYPTION_KEY%' | Set-Content backend\.env"
powershell -Command "(Get-Content backend\.env) -replace 'placeholder_encryption_master_key', '%ENCRYPTION_KEY%' | Set-Content backend\.env"

REM ⚠️ 校验密钥替换确实生效
REM    replace 找不到目标时【不报错】⇒ 密钥保持占位符原样 ⇒ 弱密钥直接上线（静默失效）。
REM    这里显式 fail-fast：三个键必须都已是本次生成的 Base64 密钥（44 字符、含 '=' 结尾），
REM    且不得残留任何占位符形态。
powershell -Command "$names='SECRET_KEY','JWT_SECRET_KEY','ENCRYPTION_MASTER_KEY'; $bad=@(); foreach($n in $names){ $m=Select-String -Path 'backend\.env' -Pattern ('^'+$n+'=(.*)$') | Select-Object -First 1; if(-not $m){ $bad+=$n+' 缺失'; continue }; $v=$m.Matches[0].Groups[1].Value; if($v -like 'your_production_*' -or $v -like 'placeholder_*'){ $bad+=$n+' 仍为占位符('+$v+')' } elseif($v.Length -ne 44 -or -not $v.EndsWith('=')){ $bad+=$n+' 不是本次生成的 Base64 密钥(len='+$v.Length+')' } }; if($bad.Count -gt 0){ Write-Output ('[ERROR] 密钥替换失败: '+($bad -join '; ')); exit 1 } else { Write-Output '[OK] 密钥替换校验通过' }"
if errorlevel 1 (
    echo [ERROR] 请确认 backend\.env.production.example 中三个密钥键的占位符形态未变
    exit /b 1
)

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
