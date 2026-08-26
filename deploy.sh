#!/bin/bash

# Autograph.ai 一键部署脚本
# 支持: macOS, Linux

set -e

# 部署环境默认不启用开发热重载；生产环境始终不追加 --reload
ENVIRONMENT="${ENVIRONMENT:-production}"
RELOAD="${RELOAD:-false}"

# 服务端口与 start.sh 保持一致；部署环境可通过环境变量覆盖
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-4173}"
PG_PORT="${PG_PORT:-5433}"
DATABASE_TYPE="${DATABASE_TYPE:-postgresql}"
DATABASE_URL="${DATABASE_URL:-postgresql://autograph:autograph123@localhost:${PG_PORT}/autograph}"
export ENVIRONMENT RELOAD BACKEND_PORT FRONTEND_PORT PG_PORT DATABASE_TYPE DATABASE_URL

# 颜色输出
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

print_error() {
    echo -e "${RED}[错误]${NC} $1"
}

# 检查依赖
check_dependencies() {
    print_info "检查系统依赖..."
    
    local missing_deps=()
    
    if ! command -v python3 &> /dev/null; then
        missing_deps+=("python3")
    fi
    
    if ! command -v node &> /dev/null; then
        missing_deps+=("node")
    fi
    
    if ! command -v docker &> /dev/null; then
        missing_deps+=("docker")
    fi
    
    if [ ${#missing_deps[@]} -ne 0 ]; then
        print_error "缺少依赖: ${missing_deps[*]}"
        print_info "请先安装缺少的依赖后再运行此脚本"
        exit 1
    fi
    
    print_success "依赖检查通过"
}

# 配置环境变量
setup_env() {
    print_info "配置环境变量..."
    
    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            cp .env.example .env
            print_success "已创建 .env 文件"
            print_warning "请编辑 .env 文件配置必要的 API 密钥"
        else
            print_error ".env.example 文件不存在"
            exit 1
        fi
    else
        print_info ".env 文件已存在，跳过创建"
    fi
}

# 启动 Docker 服务
start_docker_services() {
    print_info "启动 Docker 服务 (MinIO, RSSHub, Browserless)..."
    
    docker compose up -d
    
    if [ $? -eq 0 ]; then
        print_success "Docker 服务启动成功"
        print_info "MinIO 控制台: http://localhost:9001"
        print_info "RSSHub 服务: http://localhost:1200"
    else
        print_error "Docker 服务启动失败"
        exit 1
    fi
}

# 安装后端依赖
install_backend() {
    print_info "安装后端依赖..."
    
    cd backend
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "已创建 Python 虚拟环境"
    fi
    
    source venv/bin/activate
    pip install -r requirements.txt
    
    print_success "后端依赖安装完成"
    cd ..
}

# 数据库迁移
init_database() {
    print_warning "跳过自动数据库迁移；请在确认 DATABASE_URL 后手动执行迁移。"
}

# 安装前端依赖
install_frontend() {
    print_info "安装前端依赖..."
    
    cd frontend
    npm install --legacy-peer-deps
    
    if [ $? -eq 0 ]; then
        print_success "前端依赖安装完成"
    else
        print_error "前端依赖安装失败"
        exit 1
    fi
    
    cd ..
}

# 构建前端
build_frontend() {
    print_info "构建前端应用..."
    
    cd frontend
    npm run build
    
    if [ $? -eq 0 ]; then
        print_success "前端构建完成"
    else
        print_error "前端构建失败"
        exit 1
    fi
    
    cd ..
}

# 启动后端服务
start_backend() {
    print_info "启动后端服务..."
    
    cd backend
    source venv/bin/activate
    
    local -a uvicorn_args=(--host 0.0.0.0 --port "$BACKEND_PORT")
    if [ "$RELOAD" = "true" ] && [ "$ENVIRONMENT" != "production" ]; then
        uvicorn_args+=(--reload)
    fi
    nohup uvicorn main:app "${uvicorn_args[@]}" > ../logs/backend.log 2>&1 &
    echo $! > ../logs/backend.pid
    
    print_success "后端服务已启动 (PID: $(cat ../logs/backend.pid))"
    print_info "后端日志: logs/backend.log"
    print_info "后端 API: http://localhost:${BACKEND_PORT}"

    local attempt=0
    while [ "$attempt" -lt 30 ] && ! curl -fsS "http://localhost:${BACKEND_PORT}/api/health" >/dev/null 2>&1; do
        sleep 1
        attempt=$((attempt + 1))
    done
    if [ "$attempt" -ge 30 ]; then
        print_error "后端探活失败，请查看日志: logs/backend.log"
        exit 1
    fi
    cd ..
}

# 启动前端服务
start_frontend() {
    print_info "启动前端服务..."
    
    cd frontend
    
    nohup npm run preview -- --host 0.0.0.0 --port "$FRONTEND_PORT" > ../logs/frontend.log 2>&1 &
    echo $! > ../logs/frontend.pid
    
    print_success "前端服务已启动 (PID: $(cat ../logs/frontend.pid))"
    print_info "前端日志: logs/frontend.log"
    print_info "前端应用: http://localhost:${FRONTEND_PORT}"

    local attempt=0
    while [ "$attempt" -lt 30 ] && ! curl -fsS "http://localhost:${FRONTEND_PORT}" >/dev/null 2>&1; do
        sleep 1
        attempt=$((attempt + 1))
    done
    if [ "$attempt" -ge 30 ]; then
        print_error "前端探活失败，请查看日志: logs/frontend.log"
        exit 1
    fi
    cd ..
}

# 创建日志目录
create_log_dir() {
    if [ ! -d "logs" ]; then
        mkdir -p logs
        print_info "已创建日志目录"
    fi
}

# 显示部署信息
show_deploy_info() {
    echo ""
    echo "=========================================="
    echo -e "${GREEN}Autograph.ai 部署完成！${NC}"
    echo "=========================================="
    echo ""
    echo "服务访问地址:"
    echo "  - 前端应用: http://localhost:4173"
    echo "  - 后端 API: http://localhost:8000"
    echo "  - API 文档: http://localhost:8000/docs"
    echo "  - MinIO 控制台: http://localhost:9001 (凭据来自 MINIO_ROOT_USER/MINIO_ROOT_PASSWORD)"
    echo "  - RSSHub 服务: http://localhost:1200"
    echo ""
    echo "日志文件:"
    echo "  - 后端日志: logs/backend.log"
    echo "  - 前端日志: logs/frontend.log"
    echo ""
    echo "进程管理:"
    echo "  - 停止服务: ./stop.sh"
    echo "  - 查看状态: ./status.sh"
    echo ""
    echo "=========================================="
}

# 主流程
main() {
    echo ""
    echo "=========================================="
    echo "  Autograph.ai 一键部署脚本"
    echo "=========================================="
    echo ""
    
    check_dependencies
    create_log_dir
    setup_env
    start_docker_services
    install_backend
    init_database
    install_frontend
    build_frontend
    start_backend
    sleep 2
    start_frontend
    
    show_deploy_info
}

main
