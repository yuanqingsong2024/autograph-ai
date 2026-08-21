"""
采集管理器 - 类型定义

包含采集策略枚举和采集结果数据类，从 collector_manager 中提取，
供采集调度，成本统计等模块共用。
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class CollectorStrategy(Enum):
    """采集策略"""
    API_ONLY = "api_only"  # 仅使用API
    AI_ONLY = "ai_only"  # 仅使用AI采集
    HYBRID = "hybrid"  # 混合模式
    AUTO = "auto"  # 自动选择


class SourceType(str, Enum):
    """数据来源类型"""
    API = "api"  # API 调用
    CRAWLER = "crawler"  # 爬虫采集
    RSS = "rss"  # RSS 订阅
    HYBRID = "hybrid"  # 混合模式


@dataclass
class CollectionResult:
    """采集结果（统一格式）

    支持 API 和爬虫两种采集方式的统一返回格式。
    """
    success: bool
    items: List[Dict[str, Any]] = field(default_factory=list)

    # 通用字段
    cost: float = 0.0  # 成本
    strategy_used: str = "auto"  # 使用的策略
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # 兼容字段（从 collected_count 派生）
    @property
    def collected_count(self) -> int:
        return len(self.items)

    # 搜索相关字段 - Requirements: 4.1
    search_keywords: Optional[List[str]] = None
    is_keyword_search: bool = False
    keyword_search_supported: bool = True
    fallback_warning: Optional[str] = None

    # 爬虫专用字段
    platform: Optional[str] = None  # 平台名称
    source_type: Optional[SourceType] = None  # 来源类型
    error_message: Optional[str] = None  # 错误信息
    response_time: float = 0.0  # 响应时间（秒）
    cached: bool = False  # 是否来自缓存
    timestamp: datetime = field(default_factory=datetime.now)  # 采集时间

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'success': self.success,
            'items': self.items,
            'collected_count': self.collected_count,
            'cost': self.cost,
            'strategy_used': self.strategy_used,
            'errors': self.errors,
            'metadata': self.metadata,
            'search_keywords': self.search_keywords,
            'is_keyword_search': self.is_keyword_search,
            'keyword_search_supported': self.keyword_search_supported,
            'fallback_warning': self.fallback_warning,
            'platform': self.platform,
            'source_type': self.source_type.value if self.source_type else None,
            'error_message': self.error_message,
            'response_time': round(self.response_time, 3),
            'cached': self.cached,
            'timestamp': self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp,
        }