"""
GEO 工作流错误重试机制

提供：
- 指数退避重试装饰器
- 错误分类与处理策略
- 自动恢复机制
"""

from __future__ import annotations

import asyncio
import logging
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any, Callable, Optional, Type

logger = logging.getLogger(__name__)


class ErrorSeverity(str, Enum):
    """错误严重程度"""
    TRANSIENT = "transient"      # 临时错误，可重试
    RESOURCE = "resource"        # 资源相关，可重试
    CONFIG = "config"            # 配置错误，不可重试
    PERMANENT = "permanent"      # 永久错误，不可重试


class GEOWorkflowError(Exception):
    """GEO 工作流错误基类"""
    
    def __init__(
        self,
        message: str,
        stage: str,
        severity: ErrorSeverity = ErrorSeverity.TRANSIENT,
        recoverable: bool = True,
        context: Optional[dict] = None
    ):
        self.message = message
        self.stage = stage
        self.severity = severity
        self.recoverable = recoverable
        self.context = context or {}
        self.timestamp = datetime.now()
        super().__init__(message)


class RetryableError(GEOWorkflowError):
    """可重试错误"""
    
    def __init__(self, message: str, stage: str, context: Optional[dict] = None):
        super().__init__(message, stage, ErrorSeverity.TRANSIENT, recoverable=True, context=context)


class NonRetryableError(GEOWorkflowError):
    """不可重试错误"""
    
    def __init__(self, message: str, stage: str, severity: ErrorSeverity = ErrorSeverity.PERMANENT, context: Optional[dict] = None):
        super().__init__(message, stage, severity, recoverable=False, context=context)


# 可重试的错误类型映射
RETRYABLE_ERRORS: dict[Type[Exception], ErrorSeverity] = {
    TimeoutError: ErrorSeverity.TRANSIENT,
    ConnectionError: ErrorSeverity.TRANSIENT,
    asyncio.TimeoutError: ErrorSeverity.TRANSIENT,
}


def classify_error(error: Exception) -> ErrorSeverity:
    """分类错误类型"""
    if isinstance(error, GEOWorkflowError):
        return error.severity
    
    for error_type, severity in RETRYABLE_ERRORS.items():
        if isinstance(error, error_type):
            return severity
    
    # 根据错误消息判断
    error_msg = str(error).lower()
    if "timeout" in error_msg or "timed out" in error_msg:
        return ErrorSeverity.TRANSIENT
    if "connection" in error_msg or "network" in error_msg:
        return ErrorSeverity.TRANSIENT
    if "quota" in error_msg or "limit" in error_msg:
        return ErrorSeverity.RESOURCE
    if "config" in error_msg or "not found" in error_msg:
        return ErrorSeverity.CONFIG
    
    return ErrorSeverity.PERMANENT


@dataclass
class RetryConfig:
    """重试配置"""
    max_attempts: int = 3
    base_delay: float = 1.0       # 基础延迟（秒）
    max_delay: float = 30.0       # 最大延迟（秒）
    exponential_base: float = 2.0 # 指数退避基数
    jitter: bool = True            # 添加随机抖动
    
    def get_delay(self, attempt: int) -> float:
        """计算延迟时间"""
        delay = min(
            self.base_delay * (self.exponential_base ** (attempt - 1)),
            self.max_delay
        )
        if self.jitter:
            delay *= (0.5 + random.random() * 0.5)  # 0.5-1.0 倍抖动
        return delay


@dataclass
class RetryState:
    """重试状态"""
    attempt: int = 0
    last_error: Optional[Exception] = None
    history: list[dict] = field(default_factory=list)
    
    def record_attempt(self, error: Optional[Exception] = None):
        self.attempt += 1
        self.last_error = error
        self.history.append({
            "attempt": self.attempt,
            "error": str(error) if error else None,
            "timestamp": datetime.now().isoformat()
        })


def with_retry(
    config: Optional[RetryConfig] = None,
    retryable_errors: Optional[list[Type[Exception]]] = None
):
    """
    重试装饰器
    
    使用示例：
        @with_retry(RetryConfig(max_attempts=3, base_delay=2.0))
        async def risky_operation():
            ...
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            state = RetryState()
            
            while state.attempt < config.max_attempts:
                state.record_attempt()
                
                try:
                    return await func(*args, **kwargs)
                    
                except Exception as e:
                    state.last_error = e
                    
                    # 判断是否可重试
                    severity = classify_error(e)
                    
                    # 如果明确标记为不可重试
                    if isinstance(e, NonRetryableError) or severity == ErrorSeverity.PERMANENT:
                        logger.error(f"不可重试的错误: {e}")
                        raise
                    
                    # 如果是最后一次尝试
                    if state.attempt >= config.max_attempts:
                        logger.error(f"重试次数用尽: {e}")
                        raise
                    
                    # 计算延迟
                    delay = config.get_delay(state.attempt)
                    logger.warning(
                        f"重试 {state.attempt}/{config.max_attempts} 次，"
                        f"等待 {delay:.1f}s，错误: {e}"
                    )
                    
                    await asyncio.sleep(delay)
            
            raise state.last_error
        
        return wrapper
    return decorator


class WorkflowRecoveryManager:
    """
    工作流恢复管理器
    
    提供：
    - 断点保存与恢复
    - 自动补偿逻辑
    - 状态回溯
    """
    
    def __init__(self):
        self._checkpoints: dict[str, dict] = {}
    
    def save_checkpoint(
        self,
        workflow_id: str,
        stage: str,
        data: dict[str, Any]
    ):
        """保存检查点"""
        self._checkpoints[workflow_id] = {
            "stage": stage,
            "data": data,
            "saved_at": datetime.now().isoformat()
        }
        logger.info(f"检查点已保存: workflow={workflow_id}, stage={stage}")
    
    def get_checkpoint(self, workflow_id: str) -> Optional[dict]:
        """获取检查点"""
        return self._checkpoints.get(workflow_id)
    
    def clear_checkpoint(self, workflow_id: str):
        """清除检查点"""
        if workflow_id in self._checkpoints:
            del self._checkpoints[workflow_id]
    
    def can_resume(self, workflow_id: str) -> bool:
        """检查是否可以恢复"""
        checkpoint = self.get_checkpoint(workflow_id)
        if not checkpoint:
            return False
        
        # 检查是否超时（超过 24 小时）
        saved_at = datetime.fromisoformat(checkpoint["saved_at"])
        if datetime.now() - saved_at > timedelta(hours=24):
            self.clear_checkpoint(workflow_id)
            return False
        
        return True


# 全局恢复管理器
_recovery_manager: Optional[WorkflowRecoveryManager] = None


def get_recovery_manager() -> WorkflowRecoveryManager:
    """获取恢复管理器单例"""
    global _recovery_manager
    if _recovery_manager is None:
        _recovery_manager = WorkflowRecoveryManager()
    return _recovery_manager
