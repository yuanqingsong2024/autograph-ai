#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由模块

将原 config.py 拆分为多个子模块，便于维护和扩展。
此 __init__.py 统一导出所有路由。

模块结构:
- ai_connection_tests.py: AI提供商连接测试函数
- 其他路由功能保留在原 config.py 中，后续逐步迁移
"""

# 导入原有的 router (暂时保持兼容)
# 后续会逐步将功能迁移到子模块
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../'))

# 从原 config.py 导入 router (重命名避免冲突)
# 注意：原 config.py 已移动到 _deprecated 目录，这里需要从当前目录的父目录导入
try:
    # 尝试使用备份的原文件
    from backend.routers._deprecated.config_backup import router
except ImportError:
    # 如果不存在备份，说明还没有迁移，不做任何处理
    # 这个模块主要用于未来的渐进式迁移
    router = None

# 导出连接测试函数供其他模块使用
from .ai_connection_tests import (
    test_ai_provider_connection,
    test_openai_connection,
    test_qwen_connection,
    test_wenxin_connection,
    test_deepseek_connection,
    test_zhipu_connection,
    test_moonshot_connection
)

__all__ = [
    'router',
    'test_ai_provider_connection',
    'test_openai_connection',
    'test_qwen_connection',
    'test_wenxin_connection',
    'test_deepseek_connection',
    'test_zhipu_connection',
    'test_moonshot_connection'
]
