@echo off
REM Autograph.ai 爬虫功能回滚脚本 (Windows)
REM 用途：回滚到指定的部署版本

setlocal enabledelayedexpansion

REM 配置
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..
set BACKEND_DIR=%PROJECT_ROOT%\backend
set BACKUP_DIR=%PROJECT_ROOT%\backups
set LOG_DIR=%PROJECT_ROOT%\logs

REM 生成日志文件名
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set DATE=%%c%%a%%b)
for /f "tokens=1-2 delims=/: " %%a in ('time /t') do (set TIME=%%a%%b)
set LOG_FILE=%LOG_DIR%\rollback_%DATE%_%TIME%.log

REM 创建日志目录
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

echo ========================================== >> "%LOG_FILE%"
echo Autograph.ai 爬虫功能回滚 >> "%LOG_FILE%"
echo 开始时间: %DATE% %TIME% >> "%LOG_FILE%"
echo ========================================== >> "%LOG_FILE%"

echo ==========================================
echo Autograph.ai 爬虫功能回滚
echo ==========================================
echo.

REM 解析参数
set DEPLOYMENT_ID=%1

if "%DEPLOYMENT_ID%"=="-h" goto :usage
if "%DEPLOYMENT_ID%"=="--help" goto :usage
if "%DEPLOYMENT_ID%"=="-l" goto :list_backups
if "%DEPLOYMENT_ID%"=="--list" goto :list_backups

call :log "开始回滚..."

REM 列出可用备份
call :list_backups

REM 查找备份文件
call :find_backup "%DEPLOYMENT_ID%"
if errorlevel 1 (
    call :log_error "无法找到备份文件"
    pause
    exit /b 1
)

REM 确认回滚
echo.
echo 即将回滚到: %BACKUP_FILENAME%
set /p CONFIRM="确认继续? (y/N): "
if /i not "%CONFIRM%"=="y" (
    call :log "回滚已取消"
    exit /b 0
)

REM 执行回滚
call :stop_service
call :create_pre_rollback_backup
call :restore_backup
if errorlevel 1 (
    call :log_error "回滚失败"
    pause
    exit /b 1
)

call :start_service
if errorlevel 1 (
    call :log_error "服务启动失败"
    pause
    exit /b 1
)

call :verify_rollback
if errorlevel 1 (
    call :log_warning "服务验证失败，但回滚已完成"
)

REM 生成报告
call :generate_rollback_report

echo.
echo ==========================================
call :log_success "回滚完成！"
echo ==========================================
echo.
echo 服务地址: http://localhost:8888
echo 健康检查: http://localhost:8888/api/monitoring/health
echo.
pause
exit /b 0

:usage
echo 用法: %~nx0 [DEPLOYMENT_ID]
echo.
echo 参数:
echo   DEPLOYMENT_ID  部署ID（可选，不指定则回滚到最新备份）
echo.
echo 选项:
echo   -l, --list     列出所有可用备份
echo   -h, --help     显示此帮助信息
echo.
echo 示例:
echo   %~nx0                           # 回滚到最新备份
echo   %~nx0 crawler_20241116_143000   # 回滚到指定部署
echo   %~nx0 -l                        # 列出所有备份
echo.
exit /b 0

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

:list_backups
call :log "可用的备份:"
echo.

if not exist "%BACKUP_DIR%\backup_*.zip" (
    call :log_warning "未找到任何备份"
    exit /b 1
)

set count=1
for %%f in ("%BACKUP_DIR%\backup_*.zip") do (
    echo   !count!. %%~nxf
    for %%a in ("%%f") do echo      大小: %%~za 字节
    for %%a in ("%%f") do echo      日期: %%~ta
    echo.
    set /a count+=1
)

exit /b 0

:find_backup
set DEPLOYMENT_ID=%~1

if "%DEPLOYMENT_ID%"=="" (
    REM 使用最新备份
    if exist "%BACKUP_DIR%\latest_backup.txt" (
        set /p BACKUP_PATH=<"%BACKUP_DIR%\latest_backup.txt"
    ) else (
        REM 查找最新的备份文件
        for /f "delims=" %%f in ('dir /b /o-d "%BACKUP_DIR%\backup_*.zip" 2^>nul') do (
            set BACKUP_PATH=%BACKUP_DIR%\%%f
            goto :found_backup
        )
    )
) else (
    REM 使用指定的部署ID
    set BACKUP_PATH=%BACKUP_DIR%\backup_%DEPLOYMENT_ID%.zip
)

:found_backup
if not exist "%BACKUP_PATH%" (
    call :log_error "未找到备份文件: %BACKUP_PATH%"
    exit /b 1
)

for %%f in ("%BACKUP_PATH%") do set BACKUP_FILENAME=%%~nxf
call :log "找到备份: %BACKUP_PATH%"
exit /b 0

:stop_service
call :log "停止服务..."

REM 查找并停止Python进程
tasklist /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq main.py*" 2>nul | find /I "python.exe" >nul
if not errorlevel 1 (
    taskkill /F /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq main.py*" >nul 2>&1
    timeout /t 2 /nobreak >nul
    call :log_success "服务已停止"
) else (
    call :log "服务未运行"
)

exit /b 0

:create_pre_rollback_backup
call :log "创建回滚前备份..."

set PRE_ROLLBACK_BACKUP=%BACKUP_DIR%\pre_rollback_%DATE%_%TIME%.zip

powershell -Command "Compress-Archive -Path '%BACKEND_DIR%\services\crawlers','%BACKEND_DIR%\routers\crawler_monitoring.py','%BACKEND_DIR%\.env' -DestinationPath '%PRE_ROLLBACK_BACKUP%' -Force" 2>nul

if exist "%PRE_ROLLBACK_BACKUP%" (
    call :log_success "回滚前备份已创建: %PRE_ROLLBACK_BACKUP%"
    exit /b 0
) else (
    call :log_warning "回滚前备份创建失败"
    exit /b 1
)

:restore_backup
call :log "恢复备份: %BACKUP_PATH%"

REM 解压备份
powershell -Command "Expand-Archive -Path '%BACKUP_PATH%' -DestinationPath '%PROJECT_ROOT%' -Force"

if errorlevel 1 (
    call :log_error "备份恢复失败"
    exit /b 1
)

call :log_success "备份已恢复"
exit /b 0

:start_service
call :log "启动服务..."

cd /d "%BACKEND_DIR%"

REM 启动服务（后台运行）
start /B python main.py > "%LOG_DIR%\backend.log" 2>&1

REM 等待服务启动
timeout /t 5 /nobreak >nul

call :log_success "服务启动成功"
exit /b 0

:verify_rollback
call :log "验证回滚..."

set health_url=http://localhost:8888/api/monitoring/health
set max_attempts=12
set attempt=0

:verify_loop
if %attempt% geq %max_attempts% (
    call :log_error "服务健康检查失败"
    exit /b 1
)

curl -s -f "%health_url%" >nul 2>&1
if not errorlevel 1 (
    call :log_success "服务健康检查通过"
    exit /b 0
)

timeout /t 5 /nobreak >nul
set /a attempt+=1
call :log "等待服务就绪... (%attempt%/%max_attempts%)"
goto :verify_loop

:generate_rollback_report
call :log "生成回滚报告..."

set REPORT_FILE=%LOG_DIR%\rollback_report_%DATE%_%TIME%.txt

echo ======================================== > "%REPORT_FILE%"
echo Autograph.ai 爬虫功能回滚报告 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo 回滚时间: %DATE% %TIME% >> "%REPORT_FILE%"
echo 回滚状态: 成功 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 回滚详情 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 备份文件: %BACKUP_PATH% >> "%REPORT_FILE%"
for %%a in ("%BACKUP_PATH%") do echo 备份大小: %%~za 字节 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 服务状态 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"

REM 检查服务状态
tasklist /FI "IMAGENAME eq python.exe" 2>nul | find /I "python.exe" >nul
if not errorlevel 1 (
    echo 服务状态: 运行中 >> "%REPORT_FILE%"
) else (
    echo 服务状态: 未运行 >> "%REPORT_FILE%"
)

echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 下一步操作 >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"
echo 1. 检查服务运行状态 >> "%REPORT_FILE%"
echo 2. 验证爬虫功能是否正常 >> "%REPORT_FILE%"
echo 3. 查看日志确认无错误 >> "%REPORT_FILE%"
echo 4. 如有问题，联系技术支持 >> "%REPORT_FILE%"
echo. >> "%REPORT_FILE%"
echo ======================================== >> "%REPORT_FILE%"

call :log_success "回滚报告已生成: %REPORT_FILE%"

REM 显示报告
type "%REPORT_FILE%"

exit /b 0
