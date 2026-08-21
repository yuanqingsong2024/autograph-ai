#!/bin/bash

echo "安装 Autograph.ai 前端依赖..."

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 检查Node.js版本
echo -e "${BLUE}检查Node.js环境...${NC}"
if ! command -v node &> /dev/null; then
    echo -e "${RED}错误: Node.js未安装${NC}"
    echo "请从 https://nodejs.org/ 下载并安装 Node.js 18.0+"
    echo "或使用包管理器安装:"
    echo "  Ubuntu/Debian: sudo apt install nodejs npm"
    echo "  CentOS/RHEL: sudo yum install nodejs npm"
    echo "  macOS: brew install node"
    exit 1
fi

# 显示Node.js和npm版本
echo -e "${GREEN}Node.js版本:${NC}"
node --version
echo -e "${GREEN}npm版本:${NC}"
npm --version

# 检查Node.js版本是否符合要求
NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 16 ]; then
    echo -e "${YELLOW}警告: Node.js版本过低，推荐使用18.0+版本${NC}"
    echo "当前版本可能导致兼容性问题"
fi

# 选择包管理器
echo ""
echo "选择包管理器:"
echo "1. npm (默认)"
echo "2. yarn"
echo "3. pnpm (推荐，更快)"
read -p "请选择 (1-3, 默认为1): " pm_choice

case $pm_choice in
    2)
        package_manager="yarn"
        if ! command -v yarn &> /dev/null; then
            echo "安装yarn..."
            npm install -g yarn
        fi
        ;;
    3)
        package_manager="pnpm"
        if ! command -v pnpm &> /dev/null; then
            echo "安装pnpm..."
            npm install -g pnpm
        fi
        ;;
    *)
        package_manager="npm"
        ;;
esac

echo -e "${GREEN}使用包管理器: $package_manager${NC}"

# 清理旧的安装
if [ -d "node_modules" ]; then
    echo "发现已存在的node_modules目录"
    read -p "是否清理重新安装？(y/n): " clean_install
    if [[ $clean_install =~ ^[Yy]$ ]]; then
        echo "清理旧的安装..."
        rm -rf node_modules
        rm -f package-lock.json yarn.lock pnpm-lock.yaml
    fi
fi

# 升级包管理器
echo "升级包管理器..."
case $package_manager in
    "npm")
        npm install -g npm@latest
        ;;
    "yarn")
        yarn set version stable 2>/dev/null || true
        ;;
    "pnpm")
        pnpm add -g pnpm@latest
        ;;
esac

# 安装依赖
echo ""
echo -e "${BLUE}正在安装项目依赖...${NC}"
echo "这可能需要几分钟时间，请耐心等待..."

case $package_manager in
    "npm")
        npm install
        ;;
    "yarn")
        yarn install
        ;;
    "pnpm")
        pnpm install
        ;;
esac

if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}错误: 依赖安装失败${NC}"
    echo "尝试解决方案:"
    echo "1. 检查网络连接"
    echo "2. 清除缓存: npm cache clean --force"
    echo "3. 删除node_modules重新安装"
    echo "4. 使用国内镜像源"
    echo ""
    echo "设置npm国内镜像源:"
    echo "npm config set registry https://registry.npmmirror.com/"
    exit 1
fi

# 验证安装
echo ""
echo "验证安装结果..."
case $package_manager in
    "npm")
        npm list --depth=0
        ;;
    "yarn")
        yarn list --depth=0
        ;;
    "pnpm")
        pnpm list --depth=0
        ;;
esac

# 检查关键依赖
echo ""
echo "检查关键依赖..."
node -e "
try {
  require('vue');
  require('vite');
  require('element-plus');
  console.log('✅ 核心依赖检查通过');
} catch (e) {
  console.log('❌ 核心依赖缺失:', e.message);
  process.exit(1);
}
"

if [ $? -ne 0 ]; then
    echo -e "${RED}错误: 核心依赖检查失败${NC}"
    exit 1
fi

# 设置脚本执行权限
echo ""
echo "设置启动脚本权限..."
chmod +x start_frontend.sh 2>/dev/null || true

# 显示后续步骤
echo ""
echo -e "${GREEN}✅ 前端依赖安装完成！${NC}"
echo ""
echo "后续步骤:"
echo "1. 确保后端服务已启动 (http://localhost:8000)"
echo "2. 运行 ./start_frontend.sh 启动前端开发服务器"
echo "3. 或手动运行: $package_manager run dev"
echo ""
echo -e "${BLUE}开发服务器地址: http://localhost:5173${NC}"
echo -e "${BLUE}API代理地址: http://localhost:5173/api${NC}"
echo ""
echo "其他可用命令:"
echo "- $package_manager run build    (构建生产版本)"
echo "- $package_manager run preview  (预览构建结果)"
echo "- $package_manager run lint     (代码检查)"
echo "- $package_manager run format   (代码格式化)"
echo ""