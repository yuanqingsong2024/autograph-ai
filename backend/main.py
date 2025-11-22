#!/usr/bin/env python
# -*- coding: utf-8 -*-

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

# 添加项目根目录到路径（在导入之前）
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 初始化日志系统
try:
    from backend.core.logging_config import setup_logging
    from backend.core.monitoring import get_monitoring_service
except ImportError:
    from core.logging_config import setup_logging
    from core.monitoring import get_monitoring_service

setup_logging(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file_path=os.getenv("LOG_FILE_PATH", "./logs/autograph.log"),
    log_file_enabled=os.getenv("LOG_FILE_ENABLED", "true").lower() == "true",
    log_json_format=os.getenv("LOG_JSON_FORMAT", "false").lower() == "true",
    max_file_size=int(os.getenv("LOG_FILE_MAX_SIZE", "100")),
    backup_count=int(os.getenv("LOG_FILE_BACKUP_COUNT", "10"))
)

# 初始化监控系统
monitoring_service = get_monitoring_service()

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
    from routers import templates
    from routers import versions
    from routers import recommendations
    from routers import ai_models
    from routers import ai_model_config
    from routers import api_keys
    from routers import usage_stats
    from routers import content_optimization
    from routers import content_rewriting
    from routers import batch_operations
    from routers import api_config
    from routers import cost_stats
    from routers import monitoring
    from routers import crawler_monitoring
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
    from backend.routers import templates
    from backend.routers import versions
    from backend.routers import recommendations
    from backend.routers import ai_models
    from backend.routers import ai_model_config
    from backend.routers import api_keys
    from backend.routers import usage_stats
    from backend.routers import content_optimization
    from backend.routers import content_rewriting
    from backend.routers import batch_operations
    from backend.routers import api_config
    from backend.routers import cost_stats
    from backend.routers import monitoring
    from backend.routers import crawler_monitoring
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
# 重要：前端 axios baseURL="/api"，后端需要配置为实际路径（不含/api）
# 例如：前端调用 /configs -> 实际请求 /api/configs -> 后端路由 /api/configs
app.include_router(config.router, prefix="/api/configs", tags=["系统配置"])
# 添加不带/api前缀的路由别名，兼容直接访问
app.include_router(config.router, prefix="/configs", tags=["系统配置-兼容路径"])
app.include_router(publishing.router, prefix="/api/publishing", tags=["内容发布"])
app.include_router(ai_generation.router, prefix="/api/ai-generation", tags=["AI生成"])
app.include_router(ai_generation.router, prefix="/api/aiGeneration", tags=["AI生成-前端路径"])
app.include_router(data_collection.router, prefix="/api/data-collection", tags=["数据采集"])
app.include_router(statistics.router, prefix="/api/statistics", tags=["用户统计"])
app.include_router(notification.router, prefix="/api/notification", tags=["通知消息"])
app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
app.include_router(templates.router, tags=["内容模板"])
app.include_router(versions.router, tags=["版本控制"])  # 已有 /api/versions
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["智能推荐"])
app.include_router(ai_models.router, tags=["AI模型"])  # 已有 /api/ai
app.include_router(ai_model_config.router, tags=["AI模型配置"])  # AI模型CRUD配置 /api/ai/models
app.include_router(api_keys.router, tags=["API密钥"])  # 已有 /api/keys
app.include_router(usage_stats.router, tags=["使用统计"])  # 已有 /api/usage
app.include_router(content_optimization.router, tags=["内容优化"])  # 已有 /api/content-optimization
app.include_router(content_rewriting.router, tags=["内容改写"])  # 已有 /api/content-rewriting
app.include_router(batch_operations.router, prefix="/api", tags=["批量操作"])  # 已有 /batch
app.include_router(api_config.router, prefix="/api/api-config", tags=["API配置"])
app.include_router(cost_stats.router, prefix="/api/cost-stats", tags=["成本统计"])
app.include_router(monitoring.router, tags=["系统监控"])  # 监控和健康检查
app.include_router(crawler_monitoring.router, tags=["爬虫监控"])  # 爬虫监控和告警

# 导入排序路由
from routers import sort_order
app.include_router(sort_order.router, tags=["排序管理"])

# 其他路由暂时注释掉，等修复后再启用
# app.include_router(content_stats.router, tags=["内容统计"])
# app.include_router(unified_config.router, prefix="/api", tags=["统一配置管理"])
# app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
# app.include_router(file_storage.router, prefix="/api", tags=["文件存储"])

# 健康检查
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "Autograph AI API is running"}

# 系统信息
@app.get("/api/system/info")
async def get_system_info():
    """获取系统信息"""
    import platform
    from datetime import datetime, timedelta
    
    # 获取数据库类型
    try:
        db_type = db_manager.db_type if hasattr(db_manager, 'db_type') else 'SQLite'
    except:
        db_type = 'SQLite'
    
    # 获取运行环境
    environment = os.getenv('ENVIRONMENT', 'Production')
    
    # 计算启动时间和运行时长（简化版本）
    start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    uptime = '运行中'
    
    return {
        "success": True,
        "data": {
            "backend_version": "1.0.0",
            "database_type": db_type,
            "environment": environment,
            "start_time": start_time,
            "uptime": uptime,
            "python_version": platform.python_version(),
            "platform": platform.system()
        }
    }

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