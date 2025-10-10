#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
启动统一配置系统
"""

import asyncio
import logging
import os
import sys
import uvicorn
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("统一配置系统")

# 导入迁移脚本
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from migrate_config_data import migrate_all_data
from routers.unified_config import router as config_router

# 创建FastAPI应用
app = FastAPI(title="统一配置系统")

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加路由
app.include_router(config_router, prefix="/api")

async def run_migration():
    """运行数据迁移"""
    logger.info("开始数据迁移...")
    success = await migrate_all_data()
    if success:
        logger.info("数据迁移完成")
    else:
        logger.error("数据迁移失败")
        sys.exit(1)

def start_server():
    """启动服务器"""
    logger.info("启动统一配置系统服务...")
    uvicorn.run(app, host="0.0.0.0", port=8000)

async def main():
    """主函数"""
    # 运行数据迁移
    await run_migration()
    
    # 启动服务器（非异步）
    start_server()

if __name__ == "__main__":
    # 运行主函数
    asyncio.run(main())