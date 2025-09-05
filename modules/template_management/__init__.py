"""模板管理模块

提供智能模板管理功能：
- 多平台内容模板
- 动态模板选择
- 模板个性化定制
- 模板效果分析
- 模板版本管理
"""

from .template_manager import (
    TemplateManager,
    ContentTemplate,
    TemplateCategory,
    Platform,
    ContentStyle,
    TemplateVariable
)

__all__ = [
    "TemplateManager",
    "ContentTemplate",
    "TemplateCategory",
    "Platform",
    "ContentStyle",
    "TemplateVariable"
]