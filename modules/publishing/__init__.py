"""发布管理模块

提供多平台内容发布功能：
- 支持微信、微博、知乎、小红书、抖音等平台
- 自动化发布调度
- 平台适配和格式转换
- 发布效果监控
- 发布历史管理
"""

# 注意：publisher.py文件可能需要从utils目录移动过来
# 如果文件存在，则导入相关类
try:
    from .publisher import (
        Publisher,
        PublishConfig,
        PlatformAdapter,
        PublishResult
    )
    __all__ = [
        "Publisher",
        "PublishConfig",
        "PlatformAdapter",
        "PublishResult"
    ]
except ImportError:
    # 如果publisher.py不存在，提供空的导出列表
    __all__ = []