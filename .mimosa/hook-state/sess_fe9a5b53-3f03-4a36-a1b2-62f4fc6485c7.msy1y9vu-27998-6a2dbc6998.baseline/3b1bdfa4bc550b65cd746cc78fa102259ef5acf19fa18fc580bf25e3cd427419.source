#!/bin/bash

# Autograph.ai 服务状态检查脚本

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo "=========================================="
echo "  Autograph.ai 服务状态"
echo "=========================================="
echo ""

# 检查后端服务
echo -n "后端服务 (8000): "
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}运行中${NC}"
else
    echo -e "${RED}未运行${NC}"
fi

# 检查前端服务
echo -n "前端服务 (4173): "
if curl -s http://localhost:4173 > /dev/null 2>&1; then
    echo -e "${GREEN}运行中${NC}"
else
    echo -e "${RED}未运行${NC}"
fi

# 检查 Docker 服务
echo ""
echo "Docker 服务状态:"
docker compose ps

echo ""
