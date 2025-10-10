#!/usr/bin/env python
# -*- coding: utf-8 -*-

import uvicorn
import logging
from datetime import datetime

def setup_logging():
    """设置日志格式，包含时间戳"""
    # 配置根日志记录器
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        force=True
    )
    
    # 获取uvicorn的日志记录器并设置格式
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_access_logger = logging.getLogger("uvicorn.access")
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 为所有处理器设置格式化器
    for logger in [uvicorn_logger, uvicorn_access_logger]:
        for handler in logger.handlers:
            handler.setFormatter(formatter)

if __name__ == "__main__":
    # 设置日志
    setup_logging()
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🚀 Starting Autograph AI Backend Server...")
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 📍 Server URL: http://localhost:8888")
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🔄 Auto-reload: Enabled")
    print("-" * 80)
    
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8888,
            reload=True,
            log_level="info",
            access_log=True,
            use_colors=True
        )
    except KeyboardInterrupt:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🛑 Server stopped")
    except Exception as e:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ❌ Error: {e}")