"""
爬虫日志记录模块
提供爬虫专用的日志记录功能，包括详细的执行日志、错误堆栈和上下文信息
"""
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import json
import traceback
from dataclasses import dataclass, asdict


@dataclass
class CrawlerLogEntry:
    """爬虫日志条目"""
    timestamp: str
    platform: str
    action: str  # fetch, parse, validate, cache, etc.
    status: str  # success, failure, warning
    duration: float  # 执行时长（秒）
    count: int  # 数据条数
    message: str
    error: Optional[str] = None
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class CrawlerLogger:
    """爬虫日志记录器"""
    
    def __init__(
        self,
        platform: str,
        log_dir: str = "backend/logs/crawlers",
        log_level: str = "INFO"
    ):
        """
        初始化爬虫日志记录器
        
        Args:
            platform: 平台名称
            log_dir: 日志目录
            log_level: 日志级别
        """
        self.platform = platform
        self.log_dir = Path(log_dir)
        self.log_level = getattr(logging, log_level.upper())
        
        # 确保日志目录存在
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建平台专用的日志记录器
        self.logger = logging.getLogger(f"crawler.{platform}")
        self.logger.setLevel(self.log_level)
        
        # 避免重复添加处理器
        if not self.logger.handlers:
            self._setup_handlers()
    
    def _setup_handlers(self):
        """设置日志处理器"""
        # 1. 平台专用日志文件（详细日志）
        platform_log_file = self.log_dir / f"{self.platform}.log"
        platform_handler = logging.handlers.RotatingFileHandler(
            platform_log_file,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5,
            encoding='utf-8'
        )
        platform_handler.setLevel(logging.DEBUG)
        platform_formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        platform_handler.setFormatter(platform_formatter)
        self.logger.addHandler(platform_handler)
        
        # 2. 错误日志文件（只记录错误）
        error_log_file = self.log_dir / f"{self.platform}_errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=20 * 1024 * 1024,  # 20MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - [%(name)s:%(funcName)s:%(lineno)d]\n'
                '%(message)s\n'
                '%(exc_info)s\n',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        error_handler.setFormatter(error_formatter)
        self.logger.addHandler(error_handler)
        
        # 3. JSON格式日志文件（用于日志分析）
        json_log_file = self.log_dir / f"{self.platform}_structured.jsonl"
        json_handler = logging.handlers.RotatingFileHandler(
            json_log_file,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5,
            encoding='utf-8'
        )
        json_handler.setLevel(logging.INFO)
        json_handler.setFormatter(JSONLogFormatter())
        self.logger.addHandler(json_handler)
    
    def log_fetch_start(self, count: int, context: Optional[Dict[str, Any]] = None):
        """记录开始爬取"""
        self.logger.info(
            f"开始爬取 {self.platform} 热搜数据 (count={count})",
            extra={"context": context or {}}
        )
    
    def log_fetch_success(
        self,
        count: int,
        duration: float,
        context: Optional[Dict[str, Any]] = None
    ):
        """记录爬取成功"""
        entry = CrawlerLogEntry(
            timestamp=datetime.now().isoformat(),
            platform=self.platform,
            action="fetch",
            status="success",
            duration=duration,
            count=count,
            message=f"成功爬取 {count} 条数据，耗时 {duration:.2f}秒",
            context=context
        )
        
        self.logger.info(entry.message, extra={"log_entry": entry.to_dict()})
    
    def log_fetch_failure(
        self,
        error: Exception,
        duration: float,
        context: Optional[Dict[str, Any]] = None
    ):
        """记录爬取失败"""
        entry = CrawlerLogEntry(
            timestamp=datetime.now().isoformat(),
            platform=self.platform,
            action="fetch",
            status="failure",
            duration=duration,
            count=0,
            message=f"爬取失败: {str(error)}",
            error=str(error),
            error_type=type(error).__name__,
            stack_trace=traceback.format_exc(),
            context=context
        )
        
        self.logger.error(
            entry.message,
            exc_info=True,
            extra={"log_entry": entry.to_dict()}
        )
    
    def log_parse_start(self, html_size: int):
        """记录开始解析"""
        self.logger.debug(f"开始解析HTML数据 (size={html_size} bytes)")
    
    def log_parse_success(
        self,
        count: int,
        duration: float,
        context: Optional[Dict[str, Any]] = None
    ):
        """记录解析成功"""
        entry = CrawlerLogEntry(
            timestamp=datetime.now().isoformat(),
            platform=self.platform,
            action="parse",
            status="success",
            duration=duration,
            count=count,
            message=f"成功解析 {count} 条数据，耗时 {duration:.2f}秒",
            context=context
        )
        
        self.logger.info(entry.message, extra={"log_entry": entry.to_dict()})
    
    def log_parse_failure(
        self,
        error: Exception,
        duration: float,
        context: Optional[Dict[str, Any]] = None
    ):
        """记录解析失败"""
        entry = CrawlerLogEntry(
            timestamp=datetime.now().isoformat(),
            platform=self.platform,
            action="parse",
            status="failure",
            duration=duration,
            count=0,
            message=f"解析失败: {str(error)}",
            error=str(error),
            error_type=type(error).__name__,
            stack_trace=traceback.format_exc(),
            context=context
        )
        
        self.logger.error(
            entry.message,
            exc_info=True,
            extra={"log_entry": entry.to_dict()}
        )
    
    def log_validation_result(
        self,
        total: int,
        valid: int,
        invalid: int,
        issues: list
    ):
        """记录数据验证结果"""
        message = f"数据验证完成: 总数={total}, 有效={valid}, 无效={invalid}"
        
        if invalid > 0:
            self.logger.warning(
                message,
                extra={
                    "validation": {
                        "total": total,
                        "valid": valid,
                        "invalid": invalid,
                        "issues": issues[:5]  # 只记录前5个问题
                    }
                }
            )
        else:
            self.logger.info(message)
    
    def log_cache_hit(self, cache_key: str):
        """记录缓存命中"""
        self.logger.debug(f"缓存命中: {cache_key}")
    
    def log_cache_miss(self, cache_key: str):
        """记录缓存未命中"""
        self.logger.debug(f"缓存未命中: {cache_key}")
    
    def log_rate_limit(self, wait_time: float):
        """记录频率限制"""
        self.logger.warning(f"触发频率限制，等待 {wait_time:.2f}秒")
    
    def log_anti_crawler_detected(self, details: str):
        """记录反爬虫检测"""
        self.logger.error(f"检测到反爬虫机制: {details}")
    
    def log_retry(self, attempt: int, max_attempts: int, error: str):
        """记录重试"""
        self.logger.warning(
            f"请求失败，正在重试 ({attempt}/{max_attempts}): {error}"
        )
    
    def log_degraded_mode(self, reason: str):
        """记录降级模式"""
        self.logger.warning(f"进入降级模式: {reason}")
    
    def log_statistics(self, stats: Dict[str, Any]):
        """记录统计信息"""
        self.logger.info(
            f"爬虫统计: {json.dumps(stats, ensure_ascii=False)}",
            extra={"statistics": stats}
        )


class JSONLogFormatter(logging.Formatter):
    """JSON格式日志格式化器"""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # 添加额外字段
        if hasattr(record, "context"):
            log_data["context"] = record.context
        
        if hasattr(record, "log_entry"):
            log_data.update(record.log_entry)
        
        if hasattr(record, "validation"):
            log_data["validation"] = record.validation
        
        if hasattr(record, "statistics"):
            log_data["statistics"] = record.statistics
        
        return json.dumps(log_data, ensure_ascii=False)


# 全局日志记录器缓存
_logger_cache: Dict[str, CrawlerLogger] = {}


def get_crawler_logger(platform: str) -> CrawlerLogger:
    """
    获取爬虫日志记录器（单例模式）
    
    Args:
        platform: 平台名称
    
    Returns:
        CrawlerLogger: 爬虫日志记录器
    """
    if platform not in _logger_cache:
        _logger_cache[platform] = CrawlerLogger(platform)
    
    return _logger_cache[platform]
