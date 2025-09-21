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
from routers import data_collection, ai_generation, publishing, config, auth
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

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],  # Vue开发服务器
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(data_collection.router, prefix="/api/data-collection", tags=["数据采集"])
app.include_router(ai_generation.router, prefix="/api/ai-generation", tags=["AI生成"])
app.include_router(publishing.router, prefix="/api/content-publish", tags=["内容发布"])
app.include_router(config.router, prefix="/api/system-config", tags=["系统配置"])
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])

# 健康检查
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "Autograph AI API is running"}

# 根路径
@app.get("/")
async def root():
    return {"message": "Welcome to Autograph AI API"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )