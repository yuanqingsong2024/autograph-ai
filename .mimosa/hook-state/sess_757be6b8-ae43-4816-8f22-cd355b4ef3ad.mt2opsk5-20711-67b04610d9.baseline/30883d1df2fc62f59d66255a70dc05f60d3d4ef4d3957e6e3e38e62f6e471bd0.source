#!/bin/bash

# Autograph.ai 一键部署脚本
# 支持: macOS, Linux

set -e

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

# 初始化数据库
init_database() {
    print_info "初始化数据库..."
    
    cd backend
    source venv/bin/activate
    cd ..
    
    python scripts/init_database.py
    
    if [ $? -eq 0 ]; then
        print_success "数据库初始化完成"
    else
        print_warning "数据库初始化失败，可能已经初始化过"
    fi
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
    
    nohup uvicorn main:app --host 0.0.0.0 --port 8000 --reload > ../logs/backend.log 2>&1 &
    echo $! > ../logs/backend.pid
    
    print_success "后端服务已启动 (PID: $(cat ../logs/backend.pid))"
    print_info "后端日志: logs/backend.log"
    print_info "后端 API: http://localhost:8000"
    
    cd ..
}

# 启动前端服务
start_frontend() {
    print_info "启动前端服务..."
    
    cd frontend
    
    nohup npm run preview > ../logs/frontend.log 2>&1 &
    echo $! > ../logs/frontend.pid
    
    print_success "前端服务已启动 (PID: $(cat ../logs/frontend.pid))"
    print_info "前端日志: logs/frontend.log"
    print_info "前端应用: http://localhost:4173"
    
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
    echo "  - MinIO 控制台: http://localhost:9001 (minioadmin/minioadmin123)"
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
