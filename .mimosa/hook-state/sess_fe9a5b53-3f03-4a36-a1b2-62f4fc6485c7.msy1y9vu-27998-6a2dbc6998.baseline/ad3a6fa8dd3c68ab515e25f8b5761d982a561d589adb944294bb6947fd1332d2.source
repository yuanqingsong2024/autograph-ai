#!/bin/bash

# Autograph.ai 爬虫功能回滚脚本
# 用途：回滚到指定的部署版本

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
LOG_FILE="$PROJECT_ROOT/logs/rollback_$(date +%Y%m%d_%H%M%S).log"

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

# 显示用法
usage() {
    echo "用法: $0 [DEPLOYMENT_ID]"
    echo ""
    echo "参数:"
    echo "  DEPLOYMENT_ID  部署ID（可选，不指定则回滚到最新备份）"
    echo ""
    echo "示例:"
    echo "  $0                           # 回滚到最新备份"
    echo "  $0 crawler_20241116_143000   # 回滚到指定部署"
    echo ""
    exit 1
}

# 列出可用备份
list_backups() {
    log "可用的备份:"
    echo ""
    
    if [ ! -d "$BACKUP_DIR" ] || [ -z "$(ls -A $BACKUP_DIR/*.tar.gz 2>/dev/null)" ]; then
        log_warning "未找到任何备份"
        return 1
    fi
    
    local count=1
    for backup in "$BACKUP_DIR"/backup_*.tar.gz; do
        if [ -f "$backup" ]; then
            local filename=$(basename "$backup")
            local size=$(du -h "$backup" | cut -f1)
            local date=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$backup" 2>/dev/null || stat -c "%y" "$backup" 2>/dev/null | cut -d'.' -f1)
            echo "  $count. $filename"
            echo "     大小: $size"
            echo "     日期: $date"
            echo ""
            count=$((count + 1))
        fi
    done
    
    return 0
}

# 查找备份文件
find_backup() {
    local deployment_id=$1
    
    if [ -z "$deployment_id" ]; then
        # 使用最新备份
        if [ -f "$BACKUP_DIR/latest_backup.txt" ]; then
            BACKUP_PATH=$(cat "$BACKUP_DIR/latest_backup.txt")
        else
            # 查找最新的备份文件
            BACKUP_PATH=$(ls -t "$BACKUP_DIR"/backup_*.tar.gz 2>/dev/null | head -1)
        fi
    else
        # 使用指定的部署ID
        BACKUP_PATH="$BACKUP_DIR/backup_${deployment_id}.tar.gz"
    fi
    
    if [ -z "$BACKUP_PATH" ] || [ ! -f "$BACKUP_PATH" ]; then
        log_error "未找到备份文件"
        return 1
    fi
    
    log "找到备份: $BACKUP_PATH"
    return 0
}

# 停止服务
stop_service() {
    log "停止服务..."
    
    # 查找并停止Python进程
    if pgrep -f "python.*main.py" > /dev/null; then
        pkill -f "python.*main.py" || true
        sleep 2
        
        # 强制停止
        if pgrep -f "python.*main.py" > /dev/null; then
            pkill -9 -f "python.*main.py" || true
            sleep 1
        fi
        
        log_success "服务已停止"
    else
        log "服务未运行"
    fi
}

# 创建回滚前备份
create_pre_rollback_backup() {
    log "创建回滚前备份..."
    
    local pre_rollback_backup="$BACKUP_DIR/pre_rollback_$(date +%Y%m%d_%H%M%S).tar.gz"
    
    tar -czf "$pre_rollback_backup" \
        -C "$PROJECT_ROOT" \
        backend/services/crawlers \
        backend/routers/crawler_monitoring.py \
        backend/.env \
        2>/dev/null || true
    
    if [ -f "$pre_rollback_backup" ]; then
        log_success "回滚前备份已创建: $pre_rollback_backup"
        return 0
    else
        log_warning "回滚前备份创建失败"
        return 1
    fi
}

# 恢复备份
restore_backup() {
    log "恢复备份: $BACKUP_PATH"
    
    # 解压备份
    if tar -xzf "$BACKUP_PATH" -C "$PROJECT_ROOT"; then
        log_success "备份已恢复"
        return 0
    else
        log_error "备份恢复失败"
        return 1
    fi
}

# 启动服务
start_service() {
    log "启动服务..."
    
    cd "$BACKEND_DIR"
    
    # 启动服务（后台运行）
    nohup python3 main.py > "$PROJECT_ROOT/logs/backend.log" 2>&1 &
    SERVICE_PID=$!
    
    echo "$SERVICE_PID" > "$PROJECT_ROOT/logs/service.pid"
    
    log "服务已启动 (PID: $SERVICE_PID)"
    
    # 等待服务启动
    sleep 5
    
    # 检查进程是否还在运行
    if ! ps -p $SERVICE_PID > /dev/null; then
        log_error "服务启动失败"
        return 1
    fi
    
    log_success "服务启动成功"
    return 0
}

# 验证回滚
verify_rollback() {
    log "验证回滚..."
    
    local health_url="http://localhost:8888/api/monitoring/health"
    local max_attempts=12
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        if curl -s -f "$health_url" > /dev/null 2>&1; then
            log_success "服务健康检查通过"
            return 0
        fi
        
        sleep 5
        attempt=$((attempt + 1))
        log "等待服务就绪... ($attempt/$max_attempts)"
    done
    
    log_error "服务健康检查失败"
    return 1
}

# 生成回滚报告
generate_rollback_report() {
    log "生成回滚报告..."
    
    local report_file="$PROJECT_ROOT/logs/rollback_report_$(date +%Y%m%d_%H%M%S).txt"
    
    cat > "$report_file" << EOF
========================================
Autograph.ai 爬虫功能回滚报告
========================================

回滚时间: $(date +'%Y-%m-%d %H:%M:%S')
回滚状态: 成功

========================================
回滚详情
========================================
备份文件: $BACKUP_PATH
备份大小: $(du -h "$BACKUP_PATH" | cut -f1)

========================================
服务状态
========================================
EOF
    
    # 获取服务状态
    if pgrep -f "python.*main.py" > /dev/null; then
        echo "服务状态: 运行中" >> "$report_file"
        echo "进程ID: $(pgrep -f "python.*main.py")" >> "$report_file"
    else
        echo "服务状态: 未运行" >> "$report_file"
    fi
    
    cat >> "$report_file" << EOF

========================================
健康检查
========================================
EOF
    
    # 获取健康状态
    local health_response=$(curl -s "http://localhost:8888/api/monitoring/health" 2>/dev/null || echo "{}")
    echo "$health_response" | python3 -m json.tool >> "$report_file" 2>/dev/null || echo "健康检查数据获取失败" >> "$report_file"
    
    cat >> "$report_file" << EOF

========================================
下一步操作
========================================
1. 检查服务运行状态
2. 验证爬虫功能是否正常
3. 查看日志确认无错误
4. 如有问题，联系技术支持

========================================
EOF
    
    log_success "回滚报告已生成: $report_file"
    
    # 显示报告
    cat "$report_file"
}

# 主流程
main() {
    echo "=========================================="
    echo "Autograph.ai 爬虫功能回滚"
    echo "=========================================="
    echo ""
    
    # 创建日志目录
    mkdir -p "$PROJECT_ROOT/logs"
    
    # 解析参数
    local deployment_id=$1
    
    if [ "$deployment_id" = "-h" ] || [ "$deployment_id" = "--help" ]; then
        usage
    fi
    
    if [ "$deployment_id" = "-l" ] || [ "$deployment_id" = "--list" ]; then
        list_backups
        exit 0
    fi
    
    log "开始回滚..."
    
    # 列出可用备份
    list_backups
    
    # 查找备份文件
    if ! find_backup "$deployment_id"; then
        log_error "无法找到备份文件"
        exit 1
    fi
    
    # 确认回滚
    echo ""
    echo "即将回滚到: $(basename "$BACKUP_PATH")"
    read -p "确认继续? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log "回滚已取消"
        exit 0
    fi
    
    # 执行回滚
    stop_service
    create_pre_rollback_backup || log_warning "回滚前备份失败"
    
    if ! restore_backup; then
        log_error "回滚失败"
        exit 1
    fi
    
    if ! start_service; then
        log_error "服务启动失败"
        exit 1
    fi
    
    if ! verify_rollback; then
        log_warning "服务验证失败，但回滚已完成"
    fi
    
    # 生成报告
    generate_rollback_report
    
    echo ""
    echo "=========================================="
    log_success "回滚完成！"
    echo "=========================================="
    echo ""
    echo "服务地址: http://localhost:8888"
    echo "健康检查: http://localhost:8888/api/monitoring/health"
    echo ""
}

# 执行主流程
main "$@"
