#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由 - 聚合模块

提供系统配置相关的API接口，聚合了各个子模块的路由
"""

from fastapi import APIRouter
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

# 导入子模块
from backend.routers.config_modules import ai, system, platforms, generic

router = APIRouter()

# 包含子路由
# 注意顺序：具体路径路由在前，通用通配符路由在后

# 1. AI相关 (/ai, /ai/models)
router.include_router(ai.router, tags=["ai-config"])

# 2. 系统信息 (/system-info, /database-info, /health)
router.include_router(system.router, tags=["system-info"])

# 3. 平台配置 (/platform)
router.include_router(platforms.router, tags=["platform-config"])

# 4. 通用配置 (/, /user-config, /{config_type} 等)
# 通用路由必须最后注册，因为它包含 /{config_type} 这样的通配符
router.include_router(generic.router, tags=["generic-config"])
