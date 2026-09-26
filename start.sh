#!/bin/bash
# =============================================================================
# autograph.ai 一键启动脚本
# 用法: ./start.sh [选项]
#   ./start.sh          - 启动后端 + 前端
#   ./start.sh backend  - 仅后端
#   ./start.sh frontend - 仅前端
#   ./start.sh all      - 全部启动（后端 + 前端 + PostgreSQL Docker）
#   ./start.sh stop     - 停止所有服务
#   ./start.sh status   - 查看服务状态
# =============================================================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目根目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# 端口配置
BACKEND_PORT=8488
FRONTEND_PORT=8455
PG_PORT=5433
REDIS_PORT="${REDIS_PORT:-8479}"

# 数据库配置（与本地 Docker PostgreSQL 的宿主机端口保持一致）
DATABASE_TYPE="${DATABASE_TYPE:-postgresql}"
DATABASE_URL="${DATABASE_URL:-postgresql://autograph:autograph123@localhost:${PG_PORT}/autograph}"
export DATABASE_TYPE DATABASE_URL

# 开发热重载默认关闭；生产环境始终不启用
ENVIRONMENT="${ENVIRONMENT:-development}"
RELOAD="${RELOAD:-false}"

# 日志文件
BACKEND_LOG="$PROJECT_ROOT/logs/backend.log"
FRONTEND_LOG="$PROJECT_ROOT/logs/frontend.log"

# 创建日志目录
mkdir -p "$PROJECT_ROOT/logs"

# =============================================================================
# 工具函数
# =============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_port() {
    if lsof -Pi ":$1" -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "$1 未安装或不在 PATH 中"
        return 1
    fi
    return 0
}

# =============================================================================
# 前置检查
# =============================================================================

preflight_check() {
    log_info "执行前置检查..."

    # 检查 Python
    if ! check_command python3; then
        log_error "请安装 Python 3.12+"
        exit 1
    fi

    # 检查 Node.js
    if ! check_command node; then
        log_error "请安装 Node.js 18+"
        exit 1
    fi

    # 检查 Docker（可选）
    if check_command docker; then
        DOCKER_AVAILABLE=true
    else
        DOCKER_AVAILABLE=false
        log_warn "Docker 未安装，PostgreSQL Docker 模式不可用"
    fi

    log_success "前置检查完成"
}

# =============================================================================
# Python 虚拟环境
# =============================================================================

setup_python_venv() {
    local venv_dir="$BACKEND_DIR/venv"

    if [ ! -d "$venv_dir" ]; then
        log_info "创建 Python 虚拟环境..."
        python3 -m venv "$venv_dir"
    fi

    # 激活虚拟环境
    source "$venv_dir/bin/activate"

    # 安装依赖
    if [ -f "$BACKEND_DIR/requirements.txt" ]; then
        log_info "安装后端依赖..."
        pip install -q --upgrade pip
        (cd "$BACKEND_DIR" && pip install -q -r requirements.txt)
    fi

    log_success "Python 环境就绪"
}

# =============================================================================
# PostgreSQL Docker
# =============================================================================

start_postgres_docker() {
    if [ "$DOCKER_AVAILABLE" = false ]; then
        log_warn "跳过 PostgreSQL 启动（Docker 不可用）"
        return
    fi

    # 检查容器是否已存在
    if docker ps -a --format '{{.Names}}' | grep -q "^autograph-pg$"; then
        if docker ps --format '{{.Names}}' | grep -q "^autograph-pg$"; then
            log_info "PostgreSQL 容器已在运行"
        else
            log_info "启动已有 PostgreSQL 容器..."
            docker start autograph-pg
        fi
        return
    fi

    log_info "启动 PostgreSQL Docker 容器..."
    docker run -d \
        --name autograph-pg \
        -e POSTGRES_USER=autograph \
        -e POSTGRES_PASSWORD=autograph123 \
        -e POSTGRES_DB=autograph \
        -p $PG_PORT:5432 \
        postgres:16-alpine

    # 等待数据库就绪
    log_info "等待 PostgreSQL 启动..."
    local max_attempts=30
    local attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if docker exec autograph-pg pg_isready -U autograph >/dev/null 2>&1; then
            log_success "PostgreSQL 已就绪"
            return
        fi
        sleep 1
        ((attempt++))
    done

    log_error "PostgreSQL 启动超时"
}

stop_postgres_docker() {
    if docker ps --format '{{.Names}}' | grep -q "^autograph-pg$"; then
        log_info "停止 PostgreSQL 容器..."
        docker stop autograph-pg
        log_success "PostgreSQL 已停止"
    fi
}


# =============================================================================
# Redis Docker（配额引擎；AG-GAP-010）
# =============================================================================

start_redis_docker() {
    if [ "$DOCKER_AVAILABLE" = false ]; then
        log_warn "跳过 Redis 启动（Docker 不可用）；开发可 REDIS_ENABLE=false 使用内存配额回退"
        return
    fi

    if docker ps -a --format '{{.Names}}' | grep -q "^autograph-redis$"; then
        if docker ps --format '{{.Names}}' | grep -q "^autograph-redis$"; then
            log_info "Redis 容器已在运行"
        else
            log_info "启动已有 Redis 容器..."
            docker start autograph-redis
        fi
        return
    fi

    # 优先 compose；失败则 docker run
    if [ -f "$PROJECT_ROOT/docker-compose.yml" ]; then
        log_info "通过 docker compose 启动 Redis..."
        if (cd "$PROJECT_ROOT" && docker compose up -d redis); then
            log_success "Redis 已启动 (localhost:$REDIS_PORT)"
            return
        fi
        log_warn "docker compose 启动 Redis 失败，尝试 docker run..."
    fi

    log_info "启动 Redis Docker 容器..."
    docker run -d \
        --name autograph-redis \
        -p "$REDIS_PORT:6379" \
        redis:7-alpine

    log_info "等待 Redis 就绪..."
    local max_attempts=20
    local attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if docker exec autograph-redis redis-cli ping 2>/dev/null | grep -q PONG; then
            log_success "Redis 已就绪 (localhost:$REDIS_PORT)"
            return
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    log_warn "Redis 启动超时；可将 REDIS_ENABLE=false 使用内存配额回退"
}

# =============================================================================
# 后端服务
# =============================================================================

start_backend() {
    if check_port $BACKEND_PORT; then
        log_warn "后端服务已在运行 (端口 $BACKEND_PORT)"
        return
    fi

    log_info "启动后端服务..."

    # 激活虚拟环境并启动
    source "$BACKEND_DIR/venv/bin/activate"

    cd "$BACKEND_DIR"

    # 使用 nohup 后台运行；仅非 production 且 RELOAD=true 时启用热重载
    local -a uvicorn_args=(--host 0.0.0.0 --port "$BACKEND_PORT")
    if [ "$RELOAD" = "true" ] && [ "$ENVIRONMENT" != "production" ]; then
        uvicorn_args+=(--reload)
    fi
    nohup python -m uvicorn main:app "${uvicorn_args[@]}" \
        > "$BACKEND_LOG" 2>&1 &

    local backend_pid=$!
    echo $backend_pid > "$PROJECT_ROOT/logs/backend.pid"

    # 等待服务启动
    log_info "等待后端服务启动..."
    local max_attempts=30
    local attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if curl -s "http://localhost:$BACKEND_PORT/api/health" >/dev/null 2>&1; then
            log_success "后端服务已启动 (PID: $backend_pid)"
            log_info "API 文档: http://localhost:$BACKEND_PORT/docs"
            return
        fi
        sleep 1
        ((attempt++))
    done

    log_error "后端服务启动超时，查看日志: tail -f $BACKEND_LOG"
}

stop_backend() {
    local pid_file="$PROJECT_ROOT/logs/backend.pid"
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            log_info "停止后端服务 (PID: $pid)..."
            kill "$pid"
            rm -f "$pid_file"
            log_success "后端服务已停止"
        fi
    fi

    # 也尝试通过端口查找
    local pids=$(lsof -ti:$BACKEND_PORT 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo "$pids" | xargs kill 2>/dev/null || true
    fi
}

# =============================================================================
# 前端服务
# =============================================================================

start_frontend() {
    if check_port $FRONTEND_PORT; then
        log_warn "前端服务已在运行 (端口 $FRONTEND_PORT)"
        return
    fi

    log_info "启动前端服务..."

    cd "$FRONTEND_DIR"

    # 使用 nohup 后台运行
    nohup npm run dev \
        -- --host 0.0.0.0 \
        > "$FRONTEND_LOG" 2>&1 &

    local frontend_pid=$!
    echo $frontend_pid > "$PROJECT_ROOT/logs/frontend.pid"

    # 等待服务启动
    log_info "等待前端服务启动..."
    local max_attempts=60
    local attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if curl -s "http://localhost:$FRONTEND_PORT" >/dev/null 2>&1; then
            log_success "前端服务已启动 (PID: $frontend_pid)"
            log_info "访问地址: http://localhost:$FRONTEND_PORT"
            return
        fi
        sleep 1
        ((attempt++))
    done

    log_error "前端服务启动超时，查看日志: tail -f $FRONTEND_LOG"
}

stop_frontend() {
    local pid_file="$PROJECT_ROOT/logs/frontend.pid"
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            log_info "停止前端服务 (PID: $pid)..."
            kill "$pid"
            rm -f "$pid_file"
            log_success "前端服务已停止"
        fi
    fi

    # 也尝试通过端口查找
    local pids=$(lsof -ti:$FRONTEND_PORT 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo "$pids" | xargs kill 2>/dev/null || true
    fi
}

# =============================================================================
# 状态检查
# =============================================================================

show_status() {
    echo ""
    echo "========================================"
    echo "         服务状态"
    echo "========================================"
    echo ""

    # 后端状态
    if check_port $BACKEND_PORT; then
        local backend_response=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:$BACKEND_PORT/api/health" 2>/dev/null || echo "000")
        if [ "$backend_response" = "200" ]; then
            echo -e "后端 (FastAPI)  ${GREEN}● 运行中${NC}  http://localhost:$BACKEND_PORT"
            echo "  API 文档: http://localhost:$BACKEND_PORT/docs"
        else
            echo -e "后端 (FastAPI)  ${YELLOW}● 部分响应${NC}  http://localhost:$BACKEND_PORT"
        fi
    else
        echo -e "后端 (FastAPI)  ${RED}● 未运行${NC}"
    fi

    # 前端状态
    if check_port $FRONTEND_PORT; then
        echo -e "前端 (Vite)     ${GREEN}● 运行中${NC}  http://localhost:$FRONTEND_PORT"
    else
        echo -e "前端 (Vite)     ${RED}● 未运行${NC}"
    fi

    # PostgreSQL 状态
    if [ "$DOCKER_AVAILABLE" = true ]; then
        if docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^autograph-pg$"; then
            echo -e "PostgreSQL      ${GREEN}● 运行中${NC}  localhost:$PG_PORT"
        else
            echo -e "PostgreSQL      ${RED}● 未运行${NC}"
        fi
    fi

    echo ""
    echo "========================================"
    echo ""

    # 日志查看提示
    if [ -f "$BACKEND_LOG" ]; then
        echo "后端日志: tail -f $BACKEND_LOG"
    fi
    if [ -f "$FRONTEND_LOG" ]; then
        echo "前端日志: tail -f $FRONTEND_LOG"
    fi
}

# =============================================================================
# 停止所有服务
# =============================================================================

stop_all() {
    log_info "停止所有服务..."
    stop_frontend
    stop_backend
    # 不自动停止 PostgreSQL，因为它可能用于其他目的
    log_success "所有服务已停止"
}

# =============================================================================
# 主程序
# =============================================================================

main() {
    local mode="${1:-all}"

    case "$mode" in
        backend|frontend|all)
            preflight_check
            ;;
        all)
            log_info "========================================"
            log_info "    autograph.ai 一键启动"
            log_info "========================================"
            echo ""
            ;;
    esac

    case "$mode" in
        all)
            setup_python_venv
            start_postgres_docker
            start_redis_docker
            start_backend
            start_frontend
            echo ""
            show_status
            ;;

        backend)
            setup_python_venv
            start_postgres_docker
            start_redis_docker
            start_backend
            echo ""
            log_info "后端服务已启动"
            log_info "API 文档: http://localhost:$BACKEND_PORT/docs"
            ;;

        frontend)
            start_frontend
            echo ""
            log_info "前端服务已启动"
            log_info "访问地址: http://localhost:$FRONTEND_PORT"
            ;;

        pg)
            preflight_check
            start_postgres_docker
            ;;

        stop)
            stop_all
            ;;

        status)
            show_status
            ;;

        *)
            echo "用法: $0 [选项]"
            echo ""
            echo "选项:"
            echo "  all       启动全部服务（后端 + 前端 + PostgreSQL + Redis）[默认]"
            echo "  backend   仅启动后端"
            echo "  frontend  仅启动前端"
            echo "  pg        仅启动 PostgreSQL Docker"
            echo "  stop      停止所有服务"
            echo "  status    查看服务状态"
            echo ""
            echo "示例:"
            echo "  $0           # 启动所有服务"
            echo "  $0 backend   # 仅启动后端"
            echo "  $0 status    # 查看状态"
            echo "  $0 stop      # 停止所有服务"
            exit 1
            ;;
    esac
}

main "$@"
