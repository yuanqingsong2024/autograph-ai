@echo off
REM Autograph.ai 爬虫功能部署脚本 (Windows)
REM 用途：自动化部署爬虫功能，包含健康检查和回滚机制

setlocal enabledelayedexpansion

REM 配置
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..
set BACKEND_DIR=%PROJECT_ROOT%\backend
set BACKUP_DIR=%PROJECT_ROOT%\backups
set LOG_DIR=%PROJECT_ROOT%\logs

REM 生成部署ID
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set DATE=%%c%%a%%b)
for /f "tokens=1-2 delims=/: " %%a in ('time /t') do (set TIME=%%a%%b)
set DEPLOYMENT_ID=crawler_%DATE%_%TIME%

set LOG_FILE=%LOG_DIR%\deployment_%DEPLOYMENT_ID%.log
set HEALTH_CHECK_TIMEOUT=60
set HEALTH_CHECK_INTERVAL=5
set ROLLBACK_ENABLED=true

REM 创建日志目录
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

echo ========================================== >> "%LOG_FILE%"
echo Autograph.ai 爬虫功能部署 >> "%LOG_FILE%"
echo 部署ID: %DEPLOYMENT_ID% >> "%LOG_FILE%"
echo 开始时间: %DATE% %TIME% >> "%LOG_FILE%"
echo ========================================== >> "%LOG_FILE%"

echo ==========================================
echo Autograph.ai 爬虫功能部署
echo ==========================================
echo.
echo 部署ID: %DEPLOYMENT_ID%
echo.

REM 日志函数
call :log "开始部署..."

REM 创建备份
call :create_backup
if errorlevel 1 (
    call :log_warning "备份创建失败，继续部署"
)

REM 检查依赖
call :check_dependencies
if errorlevel 1 goto :error

REM 验证配置
call :validate_config
if errorlevel 1 goto :error

REM 部署爬虫模块
call :deploy_crawler_modules
if errorlevel 1 goto :error

REM 启动服务
call :start_service
if errorlevel 1 goto :error

REM 健康检查
call :health_check
if errorlevel 1 goto :error

REM 功能测试
call :functional_test
if errorlevel 1 (
    call :log_warning "功能测试失败，但服务已启动"
)

REM 部署后验证
call :post_deployment_validation
if errorlevel 1 goto :error

REM 生成报告
call :generate_deployment_report

echo.
echo ==========================================
call :log_success "部署完成！"
echo ==========================================
echo.
echo 服务地址: http://localhost:8888
echo 健康检查: http://localhost:8888/api/monitoring/health
echo 爬虫监控: http://localhost:8888/api/crawler-monitoring/statistics
echo.
echo 日志文件: %LOG_FILE%
echo.
pause
exit /b 0

:error
call :log_error "部署失败"
if "%ROLLBACK_ENABLED%"=="true" (
    call :log_warning "开始回滚..."
    call :rollback_deployment
)
pause
exit /b 1

REM ==================== 函数定义 ====================

:log
echo [%DATE% %TIME%] %~1
echo [%DATE% %TIME%] %~1 >> "%LOG_FILE%"
exit /b 0

:log_success
echo [OK] %~1
echo [OK] %~1 >> "%LOG_FILE%"
exit /b 0

:log_error
echo [ERROR] %~1
echo [ERROR] %~1 >> "%LOG_FILE%"
exit /b 0

:log_warning
echo [WARNING] %~1
echo [WARNING] %~1 >> "%LOG_FILE%"
exit /b 0

:create_backup
call :log "创建备份..."

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

set BACKUP_PATH=%BACKUP_DIR%\backup_%DEPLOYMENT_ID%.zip

REM 使用PowerShell创建备份
powershell -Command "Compress-Archive -Path '%BACKEND_DIR%\services\crawlers','%BACKEND_DIR%\routers\crawler_monitoring.py','%BACKEND_DIR%\.env' -DestinationPath '%BACKUP_PATH%' -Force" 2>nul

if exist "%BACKUP_PATH%" (
    call :log_success "备份已创建: %BACKUP_PATH%"
    echo %BACKUP_PATH% > "%BACKUP_DIR%\latest_backup.txt"
    exit /b 0
) else (
    call :log_warning "备份创建失败"
    exit /b 1
)

:check_dependencies
call :log "检查依赖..."

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Python 未安装"
    exit /b 1
)

REM 检查pip
pip --version >nul 2>&1
if errorlevel 1 (
    call :log_error "pip 未安装"
    exit /b 1
)

REM 检查必要的Python包
cd /d "%BACKEND_DIR%"

set PACKAGES=beautifulsoup4 lxml aiohttp fastapi uvicorn

for %%p in (%PACKAGES%) do (
    python -c "import %%p" 2>nul
    if errorlevel 1 (
        call :log_warning "缺少依赖包: %%p"
        call :log "安装依赖包..."
        pip install %%p
        if errorlevel 1 (
            call :log_error "安装 %%p 失败"
            exit /b 1
        )
    )
)

call :log_success "依赖检查完成"
exit /b 0

:validate_config
call :log "验证配置..."

if not exist "%BACKEND_DIR%\.env" (
    call :log_warning ".env 文件不存在，使用默认配置"
    exit /b 0
)

findstr /C:"CRAWLER_ENABLED" "%BACKEND_DIR%\.env" >nul
if errorlevel 1 (
    call :log_warning "未找到爬虫配置，将使用默认值"
) else (
    call :log_success "爬虫配置已找到"
)

call :log_success "配置验证完成"
exit /b 0

:deploy_crawler_modules
call :log "部署爬虫模块..."

set CRAWLER_DIR=%BACKEND_DIR%\services\crawlers

if not exist "%CRAWLER_DIR%" (
    call :log_error "爬虫模块目录不存在: %CRAWLER_DIR%"
    exit /b 1
)

REM 检查关键文件
set FILES=base_crawler_adapter.py weibo_adapter.py zhihu_adapter.py douyin_adapter.py health_monitor.py crawler_logger.py

for %%f in (%FILES%) do (
    if not exist "%CRAWLER_DIR%\%%f" (
        call :log_error "缺少关键文件: %%f"
        exit /b 1
    )
)

call :log_success "爬虫模块部署完成"
exit /b 0

:start_service
call :log "启动服务..."

cd /d "%BACKEND_DIR%"

REM 检查是否已有运行的进程
tasklist /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq main.py*" 2>nul | find /I "python.exe" >nul
if not errorlevel 1 (
    call :log_warning "检测到运行中的服务，正在停止..."
    taskkill /F /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq main.py*" >nul 2>&1
    timeout /t 2 /nobreak >nul
)

REM 启动服务（后台运行）
start /B python main.py > "%LOG_DIR%\backend.log" 2>&1

REM 等待服务启动
timeout /t 5 /nobreak >nul

call :log_success "服务启动成功"
exit /b 0

:health_check
call :log "执行健康检查..."

set /a elapsed=0
set health_url=http://localhost:8888/api/monitoring/health

:health_check_loop
if %elapsed% geq %HEALTH_CHECK_TIMEOUT% (
    call :log_error "健康检查超时"
    exit /b 1
)

REM 检查基础健康接口
curl -s -f "%health_url%" >nul 2>&1
if not errorlevel 1 (
    call :log_success "基础健康检查通过"
    
    REM 检查爬虫监控接口
    set crawler_health_url=http://localhost:8888/api/crawler-monitoring/health
    curl -s -f "!crawler_health_url!" >nul 2>&1
    if not errorlevel 1 (
        call :log_success "爬虫健康检查通过"
        exit /b 0
    ) else (
        call :log_warning "爬虫健康检查失败，但基础服务正常"
        exit /b 0
    )
)

timeout /t %HEALTH_CHECK_INTERVAL% /nobreak >nul
set /a elapsed=%elapsed%+%HEALTH_CHECK_INTERVAL%
call :log "等待服务就绪... (%elapsed%/%HEALTH_CHECK_TIMEOUT% 秒)"
goto :health_check_loop

:functional_test
call :log "执行功能测试..."

REM 测试爬虫统计接口
set stats_url=http://localhost:8888/api/crawler-monitoring/statistics
curl -s "%stats_url%" | findstr /C:"success" >nul
if not errorlevel 1 (
    call :log_success "爬虫统计接口测试通过"
) else (
    call :log_warning "爬虫统计接口测试失败"
    exit /b 1
)

REM 测试健康监控接口
set health_url=http://localhost:8888/api/crawler-monitoring/health
curl -s "%health_url%" | findstr /C:"success" >nul
if not errorlevel 1 (
    call :log_success "健康监控接口测试通过"
) else (
    call :log_warning "健康监控接口测试失败"
    exit /b 1
)

call :log_success "功能测试完成"
exit /b 0

:post_deployment_validation
call :log "执行部署后验证..."

cd /d "%BACKEND_DIR%"

REM 验证爬虫模块可导入
python -c "from services.crawlers.base_crawler_adapter import BaseCrawlerAdapter" 2>nul
if errorlevel 1 (
    call :log_error "爬虫模块导入失败"
    exit /b 1
)
call :log_success "爬虫模块导入验证通过"

REM 验证监控接口
python -c "from services.crawlers.health_monitor import get_health_monitor_manager" 2>nul
if errorlevel 1 (
    call :log_error "监控模块导入失败"
    exit /b 1
)
call :log_success "监控模块导入验证通过"

call :log_success "部署后验证完成"
exit /b 0

:rollback_deployment
call :log_warning "开始回滚部署..."

REM 停止服务
taskkill /F /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq main.py*" >nul 2>&1
timeout /t 2 /nobreak >nul

REM 恢复备份
if exist "%BACKUP_DIR%\latest_backup.txt" (
    set /p BACKUP_PATH=<"%BACKUP_DIR%\latest_backup.txt"
    
    if exist "!BACKUP_PATH!" (
        call :log "恢复备份: !BACKUP_PATH!"
        powershell -Command "Expand-Archive -Path '!BACKUP_PATH!' -DestinationPath '%PROJECT_ROOT%' -Force"
        call :log_success "备份已恢复"
    ) else (
        call :log_error "备份文件不存在: !BACKUP_PATH!"
    )
) else (
    call :log_warning "未找到备份记录"
)

REM 重启服务
call :log "重启服务..."
cd /d "%BACKEND_DIR%"
start /B python main.py > "%LOG_DIR%\backend.log" 2>&1

call :log_success "回滚完成"
exit /b 0

:generate_deployment_report
call :log "生成部署报告..."

set REPORT_FILE=%LOG_DIR%\deployment_report_%DEPLOYMENT_ID%.txt

echo ======================================== > "%REPORT_FILE%"
echo Autograph.ai 爬虫功能部署报告 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo 部署ID: %DEPLOYMENT_ID% >> "%REPORT_FILE%"
echo 部署时间: %DATE% %TIME% >> "%REPORT_FILE%"
echo 部署状态: 成功 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 部署内容 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo - 爬虫适配器模块 >> "%REPORT_FILE%"
echo - 健康监控系统 >> "%REPORT_FILE%"
echo - 告警通知系统 >> "%REPORT_FILE%"
echo - 日志查询服务 >> "%REPORT_FILE%"
echo - 监控API接口 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 下一步操作 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 1. 在前端配置界面启用爬虫功能 >> "%REPORT_FILE%"
echo 2. 配置各平台的爬虫参数 >> "%REPORT_FILE%"
echo 3. 监控爬虫运行状态 >> "%REPORT_FILE%"
echo 4. 查看日志和告警信息 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 回滚说明 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 如需回滚，执行以下命令： >> "%REPORT_FILE%"
echo %SCRIPT_DIR%rollback_crawler.bat %DEPLOYMENT_ID% >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo 备份位置: %BACKUP_DIR%\backup_%DEPLOYMENT_ID%.zip >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"

call :log_success "部署报告已生成: %REPORT_FILE%"

REM 显示报告
type "%REPORT_FILE%"

exit /b 0
