"""Autograph.ai 模块包

这个包包含了Autograph.ai系统的所有核心模块：
- ai_models: AI模型管理
- content_generation: 内容生成
- data_collection: 数据收集
- quality_evaluation: 质量评估
- template_management: 模板管理
- publishing: 发布管理
- core: 核心系统组件
- ui: 用户界面
"""

__version__ = "1.0.0"
__author__ = "Autograph.ai Team"

# 导入核心模块
from .core import *
from .ai_models import *
from .content_generation import *
from .data_collection import *
from .quality_evaluation import *
from .template_management import *
from .publishing import *
from .ui import *

__all__ = [
    "ai_models",
    "content_generation", 
    "data_collection",
    "quality_evaluation",
    "template_management",
    "publishing",
    "core",
    "ui"
]