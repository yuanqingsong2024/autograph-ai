#!/usr/bin/env python
# -*- coding: utf-8 -*-

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目根目录到路径
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入路由
try:
    # 尝试相对导入（在backend目录下运行）
    from routers import config
    from routers import publishing_minimal as publishing
    from routers import ai_generation_minimal as ai_generation
    from routers import data_collection_minimal as data_collection
    from routers import statistics_minimal as statistics
    from routers import notification_minimal as notification
    from routers import auth_minimal as auth
    from core.database_config import db_manager
    print("✅ 使用相对导入")
except ImportError:
    # 尝试绝对导入（在项目根目录下运行）
    from backend.routers import config
    from backend.routers import publishing_minimal as publishing
    from backend.routers import ai_generation_minimal as ai_generation
    from backend.routers import data_collection_minimal as data_collection
    from backend.routers import statistics_minimal as statistics
    from backend.routers import notification_minimal as notification
    from backend.routers import auth_minimal as auth
    from backend.core.database_config import db_manager
    print("✅ 使用绝对导入")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时测试数据库连接
    if db_manager.test_connection():
        print("✅ 数据库连接正常")
    else:
        print("❌ 数据库连接失败")
    yield
    # 关闭时的清理工作
    pass

# 创建FastAPI应用
app = FastAPI(
    title="Autograph AI API",
    description="微信公众号自动发文系统 API",
    version="1.0.0",
    lifespan=lifespan
)

"""
测试阶段放开跨域限制，允许所有来源访问。
注意：生产环境请恢复为白名单以确保安全。
"""
# 配置CORS（测试阶段）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(config.router, prefix="/api/configs", tags=["系统配置"])
app.include_router(publishing.router, prefix="/api/publishing", tags=["内容发布"])
app.include_router(ai_generation.router, prefix="/api/ai-generation", tags=["AI生成"])
app.include_router(ai_generation.router, prefix="/api/aiGeneration", tags=["AI生成-前端路径"])  # 前端期望的路径
app.include_router(data_collection.router, prefix="/api/data-collection", tags=["数据采集"])
app.include_router(statistics.router, prefix="/api/statistics", tags=["用户统计"])
app.include_router(notification.router, prefix="/api/notification", tags=["通知消息"])
app.include_router(notification.router, prefix="/api/notifications", tags=["通知消息-前端路径"])  # 前端期望的路径
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])

# 其他路由暂时注释掉，等修复后再启用
# app.include_router(content_stats.router, tags=["内容统计"])
# app.include_router(unified_config.router, prefix="/api", tags=["统一配置管理"])
# app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
# app.include_router(file_storage.router, prefix="/api", tags=["文件存储"])

# 健康检查
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "Autograph AI API is running"}

# 根路径
@app.get("/")
async def root():
    return {"message": "Welcome to Autograph AI API"}

if __name__ == "__main__":
    import logging
    from datetime import datetime
    
    # 配置日志格式，添加时间戳
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "()": "uvicorn.logging.DefaultFormatter",
                "fmt": "%(asctime)s - %(levelprefix)s %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
            "access": {
                "()": "uvicorn.logging.AccessFormatter",
                "fmt": '%(asctime)s - %(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s',
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
            "access": {
                "formatter": "access",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
            },
        },
        "loggers": {
            "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
            "uvicorn.error": {"level": "INFO"},
            "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
        },
    }
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting Autograph AI Backend Server...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8888,
        reload=True,
        log_level="info",
        log_config=log_config
    )