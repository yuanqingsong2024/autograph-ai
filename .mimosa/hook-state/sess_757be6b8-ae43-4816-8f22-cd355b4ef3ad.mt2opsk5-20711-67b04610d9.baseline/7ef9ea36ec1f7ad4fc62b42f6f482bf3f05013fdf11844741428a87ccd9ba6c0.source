#!/bin/bash

# Autograph.ai 停止服务脚本

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[成功]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[警告]${NC} $1"
}

echo ""
echo "=========================================="
echo "  停止 Autograph.ai 服务"
echo "=========================================="
echo ""

# 停止后端
if [ -f logs/backend.pid ]; then
    PID=$(cat logs/backend.pid)
    if kill -0 $PID 2>/dev/null; then
        kill $PID
        print_success "后端服务已停止 (PID: $PID)"
    else
        print_warning "后端服务未运行"
    fi
    rm logs/backend.pid
else
    print_warning "未找到后端进程ID文件"
fi

# 停止前端
if [ -f logs/frontend.pid ]; then
    PID=$(cat logs/frontend.pid)
    if kill -0 $PID 2>/dev/null; then
        kill $PID
        print_success "前端服务已停止 (PID: $PID)"
    else
        print_warning "前端服务未运行"
    fi
    rm logs/frontend.pid
else
    print_warning "未找到前端进程ID文件"
fi

# 停止 Docker 服务
print_info "停止 Docker 服务..."
docker compose down

print_success "所有服务已停止"
echo ""
