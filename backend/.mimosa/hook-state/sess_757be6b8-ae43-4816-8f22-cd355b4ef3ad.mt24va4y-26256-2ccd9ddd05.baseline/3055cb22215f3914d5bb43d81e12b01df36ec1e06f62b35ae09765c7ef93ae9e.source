"""
采集管理器 - 类型定义

包含采集策略枚举和采集结果数据类，从 collector_manager 中提取，
供采集调度、成本统计等模块共用。
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class CollectorStrategy(Enum):
    """采集策略"""
    API_ONLY = "api_only"  # 仅使用API
    AI_ONLY = "ai_only"  # 仅使用AI采集
    HYBRID = "hybrid"  # 混合模式
    AUTO = "auto"  # 自动选择


@dataclass
class CollectionResult:
    """采集结果"""
    success: bool
    collected_count: int
    items: List[Dict[str, Any]]
    cost: float
    strategy_used: str
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    # 搜索相关字段 - Requirements: 4.1
    search_keywords: Optional[List[str]] = None  # 搜索使用的关键词
    is_keyword_search: bool = False  # 是否为关键词搜索
    # 关键词搜索降级警告字段 - Requirements: 1.2
    keyword_search_supported: bool = True  # 是否支持关键词搜索
    fallback_warning: Optional[str] = None  # 降级警告信息