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

# 导入路由
from routers import data_collection, ai_generation, publishing, config, auth, notification, statistics, file_storage, unified_config
from core.database import init_database

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库
    init_database()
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
app.include_router(data_collection.router, prefix="/api/data-collection", tags=["数据采集"])
app.include_router(ai_generation.router, prefix="/api/ai-generation", tags=["AI生成"])
app.include_router(publishing.router, prefix="/api/publishing", tags=["内容发布"])
# 使用新的统一配置API路由
app.include_router(unified_config.router, prefix="/api", tags=["统一配置管理"])
# 保留旧路由以保持兼容性，使用不同的前缀避免冲突
app.include_router(config.router, prefix="/api/legacy-config", tags=["系统配置"])
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(notification.router, prefix="/api", tags=["通知消息"])
app.include_router(statistics.router, tags=["用户统计"])
app.include_router(file_storage.router, prefix="/api", tags=["文件存储"])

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