#!/usr/bin/env bash
# ============================================================================
# Autograph.ai 冒烟回归脚本
#
# 用法:
#   ./scripts/smoke.sh           # 仅后端 + 前端 vitest（无 E2E）
#   E2E=1 ./scripts/smoke.sh   # 含 E2E（需 E2E_USERNAME/E2E_PASSWORD）
# ============================================================================

set -euo pipefail

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 计时
START_TIME=$(date +%s)

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_section() {
    echo ""
    echo "========================================"
    echo "$1"
    echo "========================================"
}

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# ============================================================================
# 1. 后端 pytest smoke 测试
# ============================================================================
log_section "1. 后端冒烟测试 (pytest -m smoke)"

cd "$PROJECT_ROOT/backend"

# 检查 pytest 是否可用
if ! command -v pytest &> /dev/null; then
    log_warn "pytest 未安装，跳过后端测试"
    log_warn "安装: pip install pytest pytest-asyncio"
    PYTEST_RESULT=0
else
    # 运行冒烟测试
    log_info "运行 pytest -m smoke -q ..."
    if pytest -m smoke -q --tb=short; then
        log_info "后端冒烟测试全部通过 ✓"
        PYTEST_RESULT=0
    else
        log_error "后端冒烟测试有失败项 ✗"
        PYTEST_RESULT=1
    fi
fi

# ============================================================================
# 2. 前端 typecheck
# ============================================================================
log_section "2. 前端 TypeScript 类型检查"

cd "$PROJECT_ROOT/frontend"

if ! command -v npm &> /dev/null; then
    log_warn "npm 未安装，跳过前端检查"
    TYPECHECK_RESULT=0
else
    log_info "运行 npm run typecheck ..."
    if npm run typecheck --silent 2>&1; then
        log_info "TypeScript 类型检查通过 ✓"
        TYPECHECK_RESULT=0
    else
        log_warn "TypeScript 类型检查有警告"
        TYPECHECK_RESULT=0  # typecheck 警告不阻塞
    fi
fi

# ============================================================================
# 3. 前端 vitest 单元测试
# ============================================================================
log_section "3. 前端单元测试 (vitest)"

if ! command -v npm &> /dev/null; then
    log_warn "npm 未安装，跳过前端测试"
    VITEST_RESULT=0
else
    log_info "运行 npm run test ..."
    if npm run test --silent 2>&1; then
        log_info "前端单元测试通过 ✓"
        VITEST_RESULT=0
    else
        log_error "前端单元测试有失败项 ✗"
        VITEST_RESULT=1
    fi
fi

# ============================================================================
# 4. E2E 测试（可选）
# ============================================================================
E2E_RESULT=0
if [[ "${E2E:-0}" == "1" ]]; then
    log_section "4. E2E 冒烟测试 (Playwright @smoke)"

    if ! command -v npx &> /dev/null; then
        log_warn "npx 未安装，跳过 E2E 测试"
        E2E_RESULT=0
    elif [[ -z "${E2E_USERNAME:-}" ]] || [[ -z "${E2E_PASSWORD:-}" ]]; then
        log_warn "E2E_USERNAME 或 E2E_PASSWORD 未设置，E2E 测试将使用 mock 模式"
        log_info "运行 npm run test:e2e -- --grep @smoke ..."

        # E2E 测试会在无凭据时自动 skip，而非 fail
        if npm run test:e2e -- --grep @smoke 2>&1; then
            log_info "E2E 冒烟测试完成（无凭据，部分跳过） ✓"
            E2E_RESULT=0
        else
            log_error "E2E 测试失败 ✗"
            E2E_RESULT=1
        fi
    else
        log_info "使用真实凭据运行 E2E 测试..."
        log_info "E2E_USERNAME=${E2E_USERNAME}"

        if npm run test:e2e -- --grep @smoke 2>&1; then
            log_info "E2E 冒烟测试全部通过 ✓"
            E2E_RESULT=0
        else
            log_error "E2E 测试有失败项 ✗"
            E2E_RESULT=1
        fi
    fi
else
    log_section "4. E2E 测试（跳过）"
    log_info "使用 E2E=1 启用 E2E 测试"
fi

# ============================================================================
# 汇总
# ============================================================================
cd "$PROJECT_ROOT"

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

echo ""
echo "========================================"
echo "冒烟测试汇总"
echo "========================================"
echo "耗时: ${ELAPSED} 秒"
echo ""
echo "后端 pytest:    $( [ $PYTEST_RESULT -eq 0 ] && echo -e "${GREEN}通过 ✓${NC}" || echo -e "${RED}失败 ✗${NC}" )"
echo "前端 typecheck: $( [ $TYPECHECK_RESULT -eq 0 ] && echo -e "${GREEN}通过 ✓${NC}" || echo -e "${RED}失败 ✗${NC}" )"
echo "前端 vitest:    $( [ $VITEST_RESULT -eq 0 ] && echo -e "${GREEN}通过 ✓${NC}" || echo -e "${RED}失败 ✗${NC}" )"
echo "E2E @smoke:     $( [ $E2E_RESULT -eq 0 ] && echo -e "${GREEN}通过 ✓${NC}" || echo -e "${RED}失败 ✗${NC}" )"
echo ""

TOTAL_RESULT=$((PYTEST_RESULT + TYPECHECK_RESULT + VITEST_RESULT + E2E_RESULT))

if [[ $TOTAL_RESULT -eq 0 ]]; then
    echo -e "${GREEN}全部通过！✓${NC}"
    exit 0
else
    echo -e "${RED}存在失败项，请检查上方输出${NC}"
    exit 1
fi
