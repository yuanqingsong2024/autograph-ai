#!/bin/bash

# Autograph.ai 生产环境配置脚本
# 用途：自动化生产环境的初始配置

set -e

echo "=========================================="
echo "Autograph.ai 生产环境配置向导"
echo "=========================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查是否已存在.env文件
if [ -f "backend/.env" ]; then
    echo -e "${YELLOW}警告: backend/.env 文件已存在${NC}"
    read -p "是否覆盖现有配置? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "配置已取消"
        exit 0
    fi
fi

# 复制生产环境模板
echo "正在复制生产环境配置模板..."
cp backend/.env.production backend/.env
echo -e "${GREEN}✓ 配置模板已复制${NC}"
echo ""

# 生成安全密钥
echo "正在生成安全密钥..."
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET_KEY=$(openssl rand -hex 32)
ENCRYPTION_MASTER_KEY=$(openssl rand -hex 32)

# 更新.env文件中的密钥
sed -i "s/your_production_secret_key_here/$SECRET_KEY/" backend/.env
sed -i "s/your_production_jwt_secret_key_here/$JWT_SECRET_KEY/" backend/.env
sed -i "s/your_production_encryption_master_key_here/$ENCRYPTION_MASTER_KEY/" backend/.env

echo -e "${GREEN}✓ 安全密钥已生成${NC}"
echo ""

# 数据库配置
echo "=========================================="
echo "数据库配置"
echo "=========================================="
read -p "数据库类型 (postgresql/sqlite) [postgresql]: " DB_TYPE
DB_TYPE=${DB_TYPE:-postgresql}

if [ "$DB_TYPE" = "postgresql" ]; then
    read -p "数据库主机: " DB_HOST
    read -p "数据库端口 [5432]: " DB_PORT
    DB_PORT=${DB_PORT:-5432}
    read -p "数据库名称: " DB_NAME
    read -p "数据库用户名: " DB_USER
    read -sp "数据库密码: " DB_PASSWORD
    echo ""
    
    DATABASE_URL="postgresql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME"
    sed -i "s|DATABASE_TYPE=.*|DATABASE_TYPE=postgresql|" backend/.env
    sed -i "s|DATABASE_URL=.*|DATABASE_URL=$DATABASE_URL|" backend/.env
    echo -e "${GREEN}✓ PostgreSQL配置已保存${NC}"
else
    sed -i "s|DATABASE_TYPE=.*|DATABASE_TYPE=sqlite|" backend/.env
    echo -e "${GREEN}✓ SQLite配置已保存${NC}"
fi
echo ""

# Redis配置
echo "=========================================="
echo "Redis配置"
echo "=========================================="
read -p "启用Redis? (Y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
    read -p "Redis主机 [localhost]: " REDIS_HOST
    REDIS_HOST=${REDIS_HOST:-localhost}
    read -p "Redis端口 [6379]: " REDIS_PORT
    REDIS_PORT=${REDIS_PORT:-6379}
    read -sp "Redis密码 (可选): " REDIS_PASSWORD
    echo ""
    
    sed -i "s|REDIS_ENABLE=.*|REDIS_ENABLE=true|" backend/.env
    sed -i "s|REDIS_HOST=.*|REDIS_HOST=$REDIS_HOST|" backend/.env
    sed -i "s|REDIS_PORT=.*|REDIS_PORT=$REDIS_PORT|" backend/.env
    sed -i "s|REDIS_PASSWORD=.*|REDIS_PASSWORD=$REDIS_PASSWORD|" backend/.env
    echo -e "${GREEN}✓ Redis配置已保存${NC}"
else
    sed -i "s|REDIS_ENABLE=.*|REDIS_ENABLE=false|" backend/.env
    echo -e "${YELLOW}⚠ Redis已禁用${NC}"
fi
echo ""

# 成本控制配置
echo "=========================================="
echo "成本控制配置"
echo "=========================================="
read -p "月度成本预算（元） [500]: " MAX_COST
MAX_COST=${MAX_COST:-500}
read -p "成本告警阈值（%） [80]: " COST_THRESHOLD
COST_THRESHOLD=${COST_THRESHOLD:-80}

sed -i "s|MAX_MONTHLY_COST=.*|MAX_MONTHLY_COST=$MAX_COST.00|" backend/.env
sed -i "s|COST_ALERT_THRESHOLD=.*|COST_ALERT_THRESHOLD=$COST_THRESHOLD.00|" backend/.env
echo -e "${GREEN}✓ 成本控制配置已保存${NC}"
echo ""

# 创建必要的目录
echo "正在创建必要的目录..."
mkdir -p logs
mkdir -p backups
mkdir -p database
echo -e "${GREEN}✓ 目录已创建${NC}"
echo ""

# 设置文件权限
echo "正在设置文件权限..."
chmod 600 backend/.env
chmod 755 logs
chmod 755 backups
echo -e "${GREEN}✓ 文件权限已设置${NC}"
echo ""

# 显示配置摘要
echo "=========================================="
echo "配置摘要"
echo "=========================================="
echo "数据库类型: $DB_TYPE"
echo "Redis: $(grep REDIS_ENABLE backend/.env | cut -d'=' -f2)"
echo "月度预算: ¥$MAX_COST"
echo "告警阈值: $COST_THRESHOLD%"
echo ""

# 显示下一步操作
echo "=========================================="
echo "下一步操作"
echo "=========================================="
echo "1. 编辑 backend/.env 文件，配置API密钥："
echo "   - JUHE_API_KEY"
echo "   - JINA_READER_API_KEY"
echo "   - DIFY_API_KEY"
echo "   - AI模型API密钥"
echo ""
echo "2. 验证配置："
echo "   python scripts/verify_config.py"
echo ""
echo "3. 初始化数据库："
echo "   python scripts/init_database.py"
echo ""
echo "4. 启动应用："
echo "   cd backend && python main.py"
echo ""
echo -e "${GREEN}配置完成！${NC}"
