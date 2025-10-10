#!/bin/bash

echo "启动 Autograph.ai 前端开发服务器..."

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 检查Node.js环境
if ! command -v node &> /dev/null; then
    echo -e "${RED}错误: Node.js未安装或未添加到PATH${NC}"
    echo "请先运行 ./install_dependencies.sh 安装环境"
    exit 1
fi

# 检查依赖是否已安装
if [ ! -d "node_modules" ]; then
    echo -e "${RED}错误: 依赖未安装${NC}"
    echo "请先运行 ./install_dependencies.sh 安装依赖"
    exit 1
fi

# 检测包管理器
package_manager="npm"
if [ -f "yarn.lock" ]; then
    package_manager="yarn"
elif [ -f "pnpm-lock.yaml" ]; then
    package_manager="pnpm"
fi

echo -e "${GREEN}使用包管理器: $package_manager${NC}"

# 检查后端服务状态
echo "检查后端服务连接..."
if command -v curl &> /dev/null; then
    if curl -s --connect-timeout 5 http://localhost:8888/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 后端服务运行正常${NC}"
    else
        echo -e "${RED}❌ 后端服务未启动 (http://localhost:8888)${NC}"
    fi
elif command -v wget &> /dev/null; then
    if wget -q --timeout=5 --tries=1 --spider http://localhost:8888/health 2>/dev/null; then
        echo -e "${GREEN}✅ 后端服务运行正常${NC}"
    else
        echo -e "${RED}❌ 后端服务未启动 (http://localhost:8888)${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  无法检查后端服务状态 (缺少curl或wget)${NC}"
fi

# 检查端口占用
echo "检查前端端口 (5173)..."
if command -v lsof &> /dev/null; then
    if lsof -i :5173 &> /dev/null; then
        echo -e "${YELLOW}警告: 端口5173已被占用${NC}"
        read -p "是否终止占用进程？(y/n): " kill_process
        if [[ $kill_process =~ ^[Yy]$ ]]; then
            lsof -ti :5173 | xargs kill -9 2>/dev/null || true
            echo "已终止占用进程"
        fi
    fi
elif command -v netstat &> /dev/null; then
    if netstat -ln | grep ":5173" &> /dev/null; then
        echo -e "${YELLOW}警告: 端口5173已被占用${NC}"
        echo "请手动终止占用进程或使用其他端口"
    fi
fi

# 显示启动信息
echo ""
echo -e "${BLUE}🚀 启动前端开发服务器...${NC}"
echo -e "${BLUE}📍 开发地址: http://localhost:5173${NC}"
echo -e "${BLUE}🔗 API代理: http://localhost:5173/api -> http://localhost:8888${NC}"
echo -e "${BLUE}📱 网络地址: 将在启动后显示${NC}"
echo ""
echo -e "${YELLOW}💡 提示:${NC}"
echo "- 按 Ctrl+C 停止服务器"
echo "- 修改代码后会自动热重载"
echo "- 确保后端服务已启动"
echo ""

# 启动开发服务器
case $package_manager in
    "npm")
        npm run dev
        ;;
    "yarn")
        yarn dev
        ;;
    "pnpm")
        pnpm dev
        ;;
esac

if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}❌ 启动失败！${NC}"
    echo ""
    echo "常见解决方案:"
    echo "1. 检查依赖是否完整安装"
    echo "2. 检查端口5173是否被占用"
    echo "3. 检查后端服务是否正常运行"
    echo "4. 重新安装依赖: $package_manager install"
    echo ""
    exit 1
fi

echo ""
echo "前端服务已停止"