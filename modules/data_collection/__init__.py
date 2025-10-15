"""数据收集模块

提供多源数据收集和处理功能：
- 支持微博、知乎、新闻、百度等多个数据源
- 并行数据收集和去重
- 趋势分析和热点发现
- 数据清洗和预处理
"""

from .data_collector import (
    DataCollector
)

# 暂时注释掉enhanced_data_collector的导入，避免feedparser兼容性问题
# from .enhanced_data_collector import (
#     DataSource,
#     EnhancedDataCollector,
#     TrendAnalyzer
# )

__all__ = [
    "DataCollector",
    # "DataSource",
    # "EnhancedDataCollector",
    # "TrendAnalyzer"
]