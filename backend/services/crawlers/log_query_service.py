"""
爬虫日志查询服务
提供日志查询、过滤、分析功能
"""
import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogAction(str, Enum):
    """日志动作类型"""
    FETCH = "fetch"
    PARSE = "parse"
    VALIDATE = "validate"
    CACHE = "cache"
    ALL = "all"


@dataclass
class LogQueryParams:
    """日志查询参数"""
    platform: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    log_level: Optional[LogLevel] = None
    action: Optional[LogAction] = None
    status: Optional[str] = None  # success, failure, warning
    keyword: Optional[str] = None
    limit: int = 100
    offset: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        # 转换datetime为ISO格式字符串
        if self.start_time:
            data['start_time'] = self.start_time.isoformat()
        if self.end_time:
            data['end_time'] = self.end_time.isoformat()
        # 转换枚举为字符串
        if self.log_level:
            data['log_level'] = self.log_level.value
        if self.action:
            data['action'] = self.action.value
        return data


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: str
    level: str
    platform: str
    action: Optional[str] = None
    status: Optional[str] = None
    duration: Optional[float] = None
    count: Optional[int] = None
    message: str = ""
    error: Optional[str] = None
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    def matches_filters(self, params: LogQueryParams) -> bool:
        """检查是否匹配过滤条件"""
        # 时间范围过滤
        if params.start_time or params.end_time:
            try:
                log_time = datetime.fromisoformat(self.timestamp)
                if params.start_time and log_time < params.start_time:
                    return False
                if params.end_time and log_time > params.end_time:
                    return False
            except (ValueError, TypeError):
                pass
        
        # 日志级别过滤
        if params.log_level and self.level != params.log_level.value:
            return False
        
        # 动作类型过滤
        if params.action and params.action != LogAction.ALL:
            if self.action != params.action.value:
                return False
        
        # 状态过滤
        if params.status and self.status != params.status:
            return False
        
        # 关键词过滤
        if params.keyword:
            keyword_lower = params.keyword.lower()
            searchable_text = f"{self.message} {self.error or ''} {self.error_type or ''}".lower()
            if keyword_lower not in searchable_text:
                return False
        
        return True


@dataclass
class LogAnalysis:
    """日志分析结果"""
    total_logs: int
    time_range: Dict[str, str]
    level_distribution: Dict[str, int]
    action_distribution: Dict[str, int]
    status_distribution: Dict[str, int]
    error_types: Dict[str, int]
    average_duration: float
    success_rate: float
    top_errors: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


class LogQueryService:
    """日志查询服务"""
    
    def __init__(self, log_dir: str = "backend/logs/crawlers"):
        """
        初始化日志查询服务
        
        Args:
            log_dir: 日志目录路径
        """
        self.log_dir = Path(log_dir)
        
        # 确保日志目录存在
        if not self.log_dir.exists():
            logger.warning(f"日志目录不存在: {self.log_dir}")
            self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def query_logs(self, params: LogQueryParams) -> Tuple[List[LogEntry], int]:
        """
        查询日志
        
        Args:
            params: 查询参数
        
        Returns:
            (日志条目列表, 总数)
        """
        all_logs = []
        
        # 确定要查询的平台
        platforms = [params.platform] if params.platform else self._get_all_platforms()
        
        # 从每个平台的结构化日志文件中读取
        for platform in platforms:
            platform_logs = self._read_platform_logs(platform)
            all_logs.extend(platform_logs)
        
        # 应用过滤条件
        filtered_logs = [log for log in all_logs if log.matches_filters(params)]
        
        # 按时间倒序排序
        filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 应用分页
        total = len(filtered_logs)
        start = params.offset
        end = start + params.limit
        paginated_logs = filtered_logs[start:end]
        
        return paginated_logs, total
    
    def _get_all_platforms(self) -> List[str]:
        """获取所有平台名称"""
        platforms = set()
        
        # 从日志文件名中提取平台名称
        for log_file in self.log_dir.glob("*_structured.jsonl"):
            platform = log_file.stem.replace("_structured", "")
            platforms.add(platform)
        
        return list(platforms)
    
    def _read_platform_logs(self, platform: str) -> List[LogEntry]:
        """
        读取平台的结构化日志
        
        Args:
            platform: 平台名称
        
        Returns:
            日志条目列表
        """
        log_file = self.log_dir / f"{platform}_structured.jsonl"
        
        if not log_file.exists():
            logger.warning(f"日志文件不存在: {log_file}")
            return []
        
        logs = []
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        log_data = json.loads(line)
                        log_entry = self._parse_log_entry(log_data, platform)
                        if log_entry:
                            logs.append(log_entry)
                    except json.JSONDecodeError as e:
                        logger.warning(f"解析日志行失败: {e}")
                        continue
        
        except Exception as e:
            logger.error(f"读取日志文件失败 {log_file}: {e}")
        
        return logs
    
    def _parse_log_entry(self, log_data: Dict[str, Any], platform: str) -> Optional[LogEntry]:
        """
        解析日志条目
        
        Args:
            log_data: 日志数据字典
            platform: 平台名称
        
        Returns:
            LogEntry对象
        """
        try:
            return LogEntry(
                timestamp=log_data.get('timestamp', ''),
                level=log_data.get('level', 'INFO'),
                platform=platform,
                action=log_data.get('action'),
                status=log_data.get('status'),
                duration=log_data.get('duration'),
                count=log_data.get('count'),
                message=log_data.get('message', ''),
                error=log_data.get('error'),
                error_type=log_data.get('error_type'),
                stack_trace=log_data.get('stack_trace'),
                context=log_data.get('context')
            )
        except Exception as e:
            logger.warning(f"解析日志条目失败: {e}")
            return None
    
    def analyze_logs(self, params: LogQueryParams) -> LogAnalysis:
        """
        分析日志
        
        Args:
            params: 查询参数
        
        Returns:
            日志分析结果
        """
        # 查询所有匹配的日志（不分页）
        params_copy = LogQueryParams(
            platform=params.platform,
            start_time=params.start_time,
            end_time=params.end_time,
            log_level=params.log_level,
            action=params.action,
            status=params.status,
            keyword=params.keyword,
            limit=999999,  # 获取所有日志
            offset=0
        )
        
        logs, total = self.query_logs(params_copy)
        
        if not logs:
            return LogAnalysis(
                total_logs=0,
                time_range={},
                level_distribution={},
                action_distribution={},
                status_distribution={},
                error_types={},
                average_duration=0.0,
                success_rate=0.0,
                top_errors=[]
            )
        
        # 时间范围
        timestamps = [log.timestamp for log in logs if log.timestamp]
        time_range = {
            "start": min(timestamps) if timestamps else "",
            "end": max(timestamps) if timestamps else ""
        }
        
        # 日志级别分布
        level_distribution = {}
        for log in logs:
            level_distribution[log.level] = level_distribution.get(log.level, 0) + 1
        
        # 动作类型分布
        action_distribution = {}
        for log in logs:
            if log.action:
                action_distribution[log.action] = action_distribution.get(log.action, 0) + 1
        
        # 状态分布
        status_distribution = {}
        for log in logs:
            if log.status:
                status_distribution[log.status] = status_distribution.get(log.status, 0) + 1
        
        # 错误类型统计
        error_types = {}
        for log in logs:
            if log.error_type:
                error_types[log.error_type] = error_types.get(log.error_type, 0) + 1
        
        # 平均执行时长
        durations = [log.duration for log in logs if log.duration is not None]
        average_duration = sum(durations) / len(durations) if durations else 0.0
        
        # 成功率
        success_count = status_distribution.get('success', 0)
        failure_count = status_distribution.get('failure', 0)
        total_with_status = success_count + failure_count
        success_rate = (success_count / total_with_status * 100) if total_with_status > 0 else 0.0
        
        # Top错误
        error_logs = [log for log in logs if log.error]
        error_summary = {}
        for log in error_logs:
            key = f"{log.error_type}: {log.error[:100]}"  # 截取前100字符
            if key not in error_summary:
                error_summary[key] = {
                    "error_type": log.error_type,
                    "error_message": log.error,
                    "count": 0,
                    "first_seen": log.timestamp,
                    "last_seen": log.timestamp
                }
            error_summary[key]["count"] += 1
            error_summary[key]["last_seen"] = log.timestamp
        
        # 按出现次数排序，取前10
        top_errors = sorted(
            error_summary.values(),
            key=lambda x: x["count"],
            reverse=True
        )[:10]
        
        return LogAnalysis(
            total_logs=total,
            time_range=time_range,
            level_distribution=level_distribution,
            action_distribution=action_distribution,
            status_distribution=status_distribution,
            error_types=error_types,
            average_duration=round(average_duration, 2),
            success_rate=round(success_rate, 2),
            top_errors=top_errors
        )
    
    def get_recent_errors(
        self,
        platform: Optional[str] = None,
        hours: int = 24,
        limit: int = 50
    ) -> List[LogEntry]:
        """
        获取最近的错误日志
        
        Args:
            platform: 平台名称（可选）
            hours: 时间范围（小时）
            limit: 返回数量限制
        
        Returns:
            错误日志列表
        """
        params = LogQueryParams(
            platform=platform,
            start_time=datetime.now() - timedelta(hours=hours),
            log_level=LogLevel.ERROR,
            limit=limit,
            offset=0
        )
        
        logs, _ = self.query_logs(params)
        return logs
    
    def search_by_error_type(
        self,
        error_type: str,
        platform: Optional[str] = None,
        limit: int = 50
    ) -> List[LogEntry]:
        """
        按错误类型搜索日志
        
        Args:
            error_type: 错误类型
            platform: 平台名称（可选）
            limit: 返回数量限制
        
        Returns:
            日志列表
        """
        params = LogQueryParams(
            platform=platform,
            keyword=error_type,
            log_level=LogLevel.ERROR,
            limit=limit,
            offset=0
        )
        
        logs, _ = self.query_logs(params)
        
        # 进一步过滤，只返回error_type匹配的
        filtered = [log for log in logs if log.error_type == error_type]
        return filtered
    
    def get_performance_stats(
        self,
        platform: str,
        hours: int = 24
    ) -> Dict[str, Any]:
        """
        获取性能统计
        
        Args:
            platform: 平台名称
            hours: 时间范围（小时）
        
        Returns:
            性能统计信息
        """
        params = LogQueryParams(
            platform=platform,
            start_time=datetime.now() - timedelta(hours=hours),
            action=LogAction.FETCH,
            limit=999999,
            offset=0
        )
        
        logs, _ = self.query_logs(params)
        
        if not logs:
            return {
                "platform": platform,
                "time_range_hours": hours,
                "total_requests": 0,
                "average_duration": 0.0,
                "min_duration": 0.0,
                "max_duration": 0.0,
                "success_rate": 0.0
            }
        
        durations = [log.duration for log in logs if log.duration is not None]
        success_count = len([log for log in logs if log.status == 'success'])
        
        return {
            "platform": platform,
            "time_range_hours": hours,
            "total_requests": len(logs),
            "average_duration": round(sum(durations) / len(durations), 2) if durations else 0.0,
            "min_duration": round(min(durations), 2) if durations else 0.0,
            "max_duration": round(max(durations), 2) if durations else 0.0,
            "success_rate": round(success_count / len(logs) * 100, 2) if logs else 0.0
        }


# 全局服务实例
_log_query_service: Optional[LogQueryService] = None


def get_log_query_service() -> LogQueryService:
    """
    获取日志查询服务实例（单例模式）
    
    Returns:
        LogQueryService实例
    """
    global _log_query_service
    
    if _log_query_service is None:
        _log_query_service = LogQueryService()
    
    return _log_query_service
