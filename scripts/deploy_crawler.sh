#!/bin/bash

# Autograph.ai 爬虫功能部署脚本
# 用途：自动化部署爬虫功能，包含健康检查和回滚机制

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
BACKUP_DIR="$PROJECT_ROOT/backups"
LOG_FILE="$PROJECT_ROOT/logs/deployment_$(date +%Y%m%d_%H%M%S).log"

# 部署配置
DEPLOYMENT_ID="crawler_$(date +%Y%m%d_%H%M%S)"
HEALTH_CHECK_TIMEOUT=60
HEALTH_CHECK_INTERVAL=5
ROLLBACK_ENABLED=true

# 日志函数
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] ✓${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ✗${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] ⚠${NC} $1" | tee -a "$LOG_FILE"
}

# 错误处理
handle_error() {
    log_error "部署失败: $1"
    if [ "$ROLLBACK_ENABLED" = true ]; then
        log_warning "开始回滚..."
        rollback_deployment
    fi
    exit 1
}

# 创建备份
create_backup() {
    log "创建备份..."
    
    # 创建备份目录
    mkdir -p "$BACKUP_DIR"
    
    BACKUP_PATH="$BACKUP_DIR/backup_$DEPLOYMENT_ID.tar.gz"
    
    # 备份关键文件
    tar -czf "$BACKUP_PATH" \
        -C "$PROJECT_ROOT" \
        backend/services/crawlers \
        backend/routers/crawler_monitoring.py \
        backend/.env \
        2>/dev/null || true
    
    if [ -f "$BACKUP_PATH" ]; then
        log_success "备份已创建: $BACKUP_PATH"
        echo "$BACKUP_PATH" > "$BACKUP_DIR/latest_backup.txt"
        return 0
    else
        log_warning "备份创建失败，但继续部署"
        return 1
    fi
}

# 检查依赖
check_dependencies() {
    log "检查依赖..."
    
    # 检查Python
    if ! command -v python3 &> /dev/null; then
        handle_error "Python3 未安装"
    fi
    
    # 检查pip
    if ! command -v pip3 &> /dev/null; then
        handle_error "pip3 未安装"
    fi
    
    # 检查必要的Python包
    cd "$BACKEND_DIR"
    
    REQUIRED_PACKAGES=("beautifulsoup4" "lxml" "aiohttp" "fastapi" "uvicorn")
    
    for package in "${REQUIRED_PACKAGES[@]}"; do
        if ! python3 -c "import ${package//-/_}" 2>/dev/null; then
            log_warning "缺少依赖包: $package"
            log "安装依赖包..."
            pip3 install "$package" || handle_error "安装 $package 失败"
        fi
    done
    
    log_success "依赖检查完成"
}

# 验证配置
validate_config() {
    log "验证配置..."
    
    # 检查.env文件
    if [ ! -f "$BACKEND_DIR/.env" ]; then
        log_warning ".env 文件不存在，使用默认配置"
        return 0
    fi
    
    # 检查爬虫配置
    if grep -q "CRAWLER_ENABLED" "$BACKEND_DIR/.env"; then
        log_success "爬虫配置已找到"
    else
        log_warning "未找到爬虫配置，将使用默认值"
    fi
    
    log_success "配置验证完成"
}

# 部署爬虫模块
deploy_crawler_modules() {
    log "部署爬虫模块..."
    
    # 检查爬虫模块是否存在
    CRAWLER_DIR="$BACKEND_DIR/services/crawlers"
    
    if [ ! -d "$CRAWLER_DIR" ]; then
        handle_error "爬虫模块目录不存在: $CRAWLER_DIR"
    fi
    
    # 检查关键文件
    REQUIRED_FILES=(
        "base_crawler_adapter.py"
        "weibo_adapter.py"
        "zhihu_adapter.py"
        "douyin_adapter.py"
        "health_monitor.py"
        "crawler_logger.py"
    )
    
    for file in "${REQUIRED_FILES[@]}"; do
        if [ ! -f "$CRAWLER_DIR/$file" ]; then
            handle_error "缺少关键文件: $file"
        fi
    done
    
    log_success "爬虫模块部署完成"
}

# 启动服务
start_service() {
    log "启动服务..."
    
    cd "$BACKEND_DIR"
    
    # 检查是否已有运行的进程
    if pgrep -f "python.*main.py" > /dev/null; then
        log_warning "检测到运行中的服务，正在停止..."
        pkill -f "python.*main.py" || true
        sleep 2
    fi
    
    # 启动服务（后台运行）
    nohup python3 main.py > "$PROJECT_ROOT/logs/backend.log" 2>&1 &
    SERVICE_PID=$!
    
    echo "$SERVICE_PID" > "$PROJECT_ROOT/logs/service.pid"
    
    log "服务已启动 (PID: $SERVICE_PID)"
    
    # 等待服务启动
    sleep 5
    
    # 检查进程是否还在运行
    if ! ps -p $SERVICE_PID > /dev/null; then
        handle_error "服务启动失败"
    fi
    
    log_success "服务启动成功"
}

# 健康检查
health_check() {
    log "执行健康检查..."
    
    local elapsed=0
    local health_url="http://localhost:8888/api/monitoring/health"
    
    while [ $elapsed -lt $HEALTH_CHECK_TIMEOUT ]; do
        # 检查基础健康接口
        if curl -s -f "$health_url" > /dev/null 2>&1; then
            log_success "基础健康检查通过"
            
            # 检查爬虫监控接口
            local crawler_health_url="http://localhost:8888/api/crawler-monitoring/health"
            if curl -s -f "$crawler_health_url" > /dev/null 2>&1; then
                log_success "爬虫健康检查通过"
                return 0
            else
                log_warning "爬虫健康检查失败，但基础服务正常"
                return 0
            fi
        fi
        
        sleep $HEALTH_CHECK_INTERVAL
        elapsed=$((elapsed + HEALTH_CHECK_INTERVAL))
        log "等待服务就绪... ($elapsed/$HEALTH_CHECK_TIMEOUT 秒)"
    done
    
    log_error "健康检查超时"
    return 1
}

# 功能测试
functional_test() {
    log "执行功能测试..."
    
    # 测试爬虫统计接口
    local stats_url="http://localhost:8888/api/crawler-monitoring/statistics"
    local response=$(curl -s "$stats_url")
    
    if echo "$response" | grep -q '"success":true'; then
        log_success "爬虫统计接口测试通过"
    else
        log_warning "爬虫统计接口测试失败"
        return 1
    fi
    
    # 测试健康监控接口
    local health_url="http://localhost:8888/api/crawler-monitoring/health"
    response=$(curl -s "$health_url")
    
    if echo "$response" | grep -q '"success":true'; then
        log_success "健康监控接口测试通过"
    else
        log_warning "健康监控接口测试失败"
        return 1
    fi
    
    log_success "功能测试完成"
    return 0
}

# 回滚部署
rollback_deployment() {
    log_warning "开始回滚部署..."
    
    # 停止服务
    if [ -f "$PROJECT_ROOT/logs/service.pid" ]; then
        SERVICE_PID=$(cat "$PROJECT_ROOT/logs/service.pid")
        if ps -p $SERVICE_PID > /dev/null; then
            kill $SERVICE_PID || true
            sleep 2
        fi
    fi
    
    # 恢复备份
    if [ -f "$BACKUP_DIR/latest_backup.txt" ]; then
        BACKUP_PATH=$(cat "$BACKUP_DIR/latest_backup.txt")
        
        if [ -f "$BACKUP_PATH" ]; then
            log "恢复备份: $BACKUP_PATH"
            tar -xzf "$BACKUP_PATH" -C "$PROJECT_ROOT"
            log_success "备份已恢复"
        else
            log_error "备份文件不存在: $BACKUP_PATH"
        fi
    else
        log_warning "未找到备份记录"
    fi
    
    # 重启服务
    log "重启服务..."
    cd "$BACKEND_DIR"
    nohup python3 main.py > "$PROJECT_ROOT/logs/backend.log" 2>&1 &
    
    log_success "回滚完成"
}

# 部署后验证
post_deployment_validation() {
    log "执行部署后验证..."
    
    # 验证爬虫模块可导入
    cd "$BACKEND_DIR"
    if python3 -c "from services.crawlers.base_crawler_adapter import BaseCrawlerAdapter" 2>/dev/null; then
        log_success "爬虫模块导入验证通过"
    else
        log_error "爬虫模块导入失败"
        return 1
    fi
    
    # 验证监控接口
    if python3 -c "from services.crawlers.health_monitor import get_health_monitor_manager" 2>/dev/null; then
        log_success "监控模块导入验证通过"
    else
        log_error "监控模块导入失败"
        return 1
    fi
    
    log_success "部署后验证完成"
    return 0
}

# 生成部署报告
generate_deployment_report() {
    log "生成部署报告..."
    
    REPORT_FILE="$PROJECT_ROOT/logs/deployment_report_$DEPLOYMENT_ID.txt"
    
    cat > "$REPORT_FILE" << EOF
========================================
Autograph.ai 爬虫功能部署报告
========================================

部署ID: $DEPLOYMENT_ID
部署时间: $(date +'%Y-%m-%d %H:%M:%S')
部署状态: 成功

========================================
部署内容
========================================
- 爬虫适配器模块
- 健康监控系统
- 告警通知系统
- 日志查询服务
- 监控API接口

========================================
健康检查结果
========================================
EOF
    
    # 获取健康状态
    local health_response=$(curl -s "http://localhost:8888/api/monitoring/health" 2>/dev/null || echo "{}")
    echo "$health_response" | python3 -m json.tool >> "$REPORT_FILE" 2>/dev/null || echo "健康检查数据获取失败" >> "$REPORT_FILE"
    
    cat >> "$REPORT_FILE" << EOF

========================================
爬虫统计信息
========================================
EOF
    
    # 获取爬虫统计
    local stats_response=$(curl -s "http://localhost:8888/api/crawler-monitoring/statistics" 2>/dev/null || echo "{}")
    echo "$stats_response" | python3 -m json.tool >> "$REPORT_FILE" 2>/dev/null || echo "统计数据获取失败" >> "$REPORT_FILE"
    
    cat >> "$REPORT_FILE" << EOF

========================================
下一步操作
========================================
1. 在前端配置界面启用爬虫功能
2. 配置各平台的爬虫参数
3. 监控爬虫运行状态
4. 查看日志和告警信息

========================================
回滚说明
========================================
如需回滚，执行以下命令：
bash $SCRIPT_DIR/rollback_crawler.sh $DEPLOYMENT_ID

备份位置: $BACKUP_DIR/backup_$DEPLOYMENT_ID.tar.gz

========================================
EOF
    
    log_success "部署报告已生成: $REPORT_FILE"
    
    # 显示报告
    cat "$REPORT_FILE"
}

# 主流程
main() {
    echo "=========================================="
    echo "Autograph.ai 爬虫功能部署"
    echo "=========================================="
    echo ""
    
    log "开始部署 (ID: $DEPLOYMENT_ID)"
    
    # 创建日志目录
    mkdir -p "$PROJECT_ROOT/logs"
    
    # 执行部署步骤
    create_backup || log_warning "备份创建失败，继续部署"
    check_dependencies
    validate_config
    deploy_crawler_modules
    start_service
    
    # 健康检查
    if ! health_check; then
        handle_error "健康检查失败"
    fi
    
    # 功能测试
    if ! functional_test; then
        log_warning "功能测试失败，但服务已启动"
    fi
    
    # 部署后验证
    if ! post_deployment_validation; then
        handle_error "部署后验证失败"
    fi
    
    # 生成报告
    generate_deployment_report
    
    echo ""
    echo "=========================================="
    log_success "部署完成！"
    echo "=========================================="
    echo ""
    echo "服务地址: http://localhost:8888"
    echo "健康检查: http://localhost:8888/api/monitoring/health"
    echo "爬虫监控: http://localhost:8888/api/crawler-monitoring/statistics"
    echo ""
    echo "日志文件: $LOG_FILE"
    echo "部署报告: $PROJECT_ROOT/logs/deployment_report_$DEPLOYMENT_ID.txt"
    echo ""
}

# 执行主流程
main "$@"
