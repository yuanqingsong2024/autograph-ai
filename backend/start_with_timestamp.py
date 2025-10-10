#!/usr/bin/env python
# -*- coding: utf-8 -*-

import uvicorn
import logging
import sys
from datetime import datetime

# 配置根日志记录器
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# 自定义日志配置
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(levelname)s - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
        "access": {
            "format": "%(asctime)s - %(levelname)s - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
        "access": {
            "formatter": "access",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
    },
    "loggers": {
        "uvicorn": {
            "handlers": ["default"],
            "level": "INFO",
            "propagate": False
        },
        "uvicorn.error": {
            "handlers": ["default"],
            "level": "INFO",
            "propagate": False
        },
        "uvicorn.access": {
            "handlers": ["access"],
            "level": "INFO",
            "propagate": False
        },
    },
    "root": {
        "level": "INFO",
        "handlers": ["default"]
    }
}

if __name__ == "__main__":
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🚀 Starting Autograph AI Backend Server...")
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 📍 Server will be available at: http://0.0.0.0:8888")
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🔄 Auto-reload enabled")
    print("-" * 80)
    
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8888,
            reload=True,
            log_level="info",
            log_config=LOGGING_CONFIG,
            access_log=True
        )
    except KeyboardInterrupt:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🛑 Server stopped by user")
    except Exception as e:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ❌ Server error: {e}")