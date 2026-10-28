"""
统一API响应格式模块

定义标准化的API响应结构，确保所有接口返回格式一致。
符合 Requirements 4.1, 4.2, 4.4, 6.4
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional, List
from enum import Enum
from fastapi import HTTPException
import logging

# 双导入路径已收敛（件 3）：统一 backend.core.* —— core.* 在仓库根运行时
# 不可解析，且 backend/ 在 path 时 core.* 会加载成第二份模块对象（§114 实测）
from backend.core.exceptions import AppException

logger = logging.getLogger(__name__)


def _cn_plan_name_for_response(plan: str) -> str:
    """响应体层 data.plan 中文名（AC-29）。

    details.plan 保持机器码（§24）；此处仅响应体展示层转换——
    与 main.py quota_exceeded_handler 的 PLAN_NAMES_CN.get(plan, plan) 同语义。
    对已传中文名的调用方幂等（PLAN_NAMES_CN.get(中文名) 不存在 → 返回原名）。
    """
    if not plan:
        return plan
    try:
        from backend.services.resource_quota_service import PLAN_NAMES_CN
        return PLAN_NAMES_CN.get(plan, plan)
    except Exception:
        return plan


class ErrorCode(Enum):
    """
    统一错误码定义
    
    错误码分类：
    - CONFIG_*: 配置相关错误
    - API_KEY_*: API密钥相关错误
    - SERVICE_*: 服务相关错误
    - VALIDATION_*: 验证相关错误
    - AUTH_*: 权限相关错误
    - SYSTEM_*: 系统相关错误
    
    Validates: Requirements 4.2, 6.4
    """
    # 配置相关错误
    CONFIG_NOT_FOUND = "CONFIG_NOT_FOUND"
    CONFIG_VALIDATION_FAILED = "CONFIG_VALIDATION_FAILED"
    CONFIG_SAVE_FAILED = "CONFIG_SAVE_FAILED"
    CONFIG_DELETE_FAILED = "CONFIG_DELETE_FAILED"
    CONFIG_LOAD_FAILED = "CONFIG_LOAD_FAILED"
    
    # API密钥相关错误
    INVALID_API_KEY = "INVALID_API_KEY"
    API_KEY_REQUIRED = "API_KEY_REQUIRED"
    API_KEY_EXPIRED = "API_KEY_EXPIRED"
    
    # 服务相关错误
    SERVICE_NOT_FOUND = "SERVICE_NOT_FOUND"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    SERVICE_TIMEOUT = "SERVICE_TIMEOUT"
    SERVICE_CONNECTION_FAILED = "SERVICE_CONNECTION_FAILED"
    
    # 验证相关错误
    VALIDATION_FAILED = "VALIDATION_FAILED"
    REQUIRED_FIELD_MISSING = "REQUIRED_FIELD_MISSING"
    INVALID_FIELD_FORMAT = "INVALID_FIELD_FORMAT"
    INVALID_REQUEST = "INVALID_REQUEST"
    
    # 权限相关错误
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    
    # 系统相关错误
    DATABASE_ERROR = "DATABASE_ERROR"
    ENCRYPTION_ERROR = "ENCRYPTION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    NETWORK_ERROR = "NETWORK_ERROR"
    
    @classmethod
    def get_http_status(cls, code: "ErrorCode") -> int:
        """
        根据错误码获取对应的HTTP状态码
        
        Args:
            code: 错误码
            
        Returns:
            HTTP状态码
        """
        status_map = {
            # 400 Bad Request
            cls.VALIDATION_FAILED: 400,
            cls.REQUIRED_FIELD_MISSING: 400,
            cls.INVALID_FIELD_FORMAT: 400,
            cls.INVALID_REQUEST: 400,
            cls.CONFIG_VALIDATION_FAILED: 400,
            
            # 401 Unauthorized
            cls.UNAUTHORIZED: 401,
            cls.TOKEN_EXPIRED: 401,
            cls.INVALID_API_KEY: 401,
            cls.API_KEY_EXPIRED: 401,
            
            # 403 Forbidden
            cls.FORBIDDEN: 403,
            
            # 404 Not Found
            cls.CONFIG_NOT_FOUND: 404,
            cls.SERVICE_NOT_FOUND: 404,
            
            # 429 Too Many Requests
            cls.RATE_LIMIT_EXCEEDED: 429,
            
            # 500 Internal Server Error
            cls.INTERNAL_ERROR: 500,
            cls.DATABASE_ERROR: 500,
            cls.ENCRYPTION_ERROR: 500,
            cls.CONFIG_SAVE_FAILED: 500,
            cls.CONFIG_DELETE_FAILED: 500,
            cls.CONFIG_LOAD_FAILED: 500,
            
            # 502 Bad Gateway
            cls.SERVICE_CONNECTION_FAILED: 502,
            cls.NETWORK_ERROR: 502,
            
            # 503 Service Unavailable
            cls.SERVICE_UNAVAILABLE: 503,
            
            # 504 Gateway Timeout
            cls.SERVICE_TIMEOUT: 504,
        }
        return status_map.get(code, 500)
    
    @classmethod
    def get_user_message(cls, code: "ErrorCode") -> str:
        """
        根据错误码获取用户友好的错误消息
        
        Args:
            code: 错误码
            
        Returns:
            用户友好的错误消息
        """
        message_map = {
            cls.CONFIG_NOT_FOUND: "配置不存在",
            cls.CONFIG_VALIDATION_FAILED: "配置验证失败",
            cls.CONFIG_SAVE_FAILED: "配置保存失败",
            cls.CONFIG_DELETE_FAILED: "配置删除失败",
            cls.CONFIG_LOAD_FAILED: "配置加载失败",
            cls.INVALID_API_KEY: "API密钥无效",
            cls.API_KEY_REQUIRED: "缺少API密钥",
            cls.API_KEY_EXPIRED: "API密钥已过期",
            cls.SERVICE_NOT_FOUND: "服务不存在",
            cls.SERVICE_UNAVAILABLE: "服务暂时不可用",
            cls.SERVICE_TIMEOUT: "服务响应超时",
            cls.SERVICE_CONNECTION_FAILED: "服务连接失败",
            cls.VALIDATION_FAILED: "数据验证失败",
            cls.REQUIRED_FIELD_MISSING: "缺少必填字段",
            cls.INVALID_FIELD_FORMAT: "字段格式错误",
            cls.INVALID_REQUEST: "无效的请求",
            cls.UNAUTHORIZED: "未授权访问",
            cls.FORBIDDEN: "权限不足",
            cls.TOKEN_EXPIRED: "登录已过期",
            cls.DATABASE_ERROR: "数据库操作失败",
            cls.ENCRYPTION_ERROR: "加密/解密失败",
            cls.INTERNAL_ERROR: "服务器内部错误",
            cls.RATE_LIMIT_EXCEEDED: "请求过于频繁",
            cls.NETWORK_ERROR: "网络连接错误",
        }
        return message_map.get(code, "未知错误")


@dataclass
class APIResponse:
    """
    统一API响应格式
    
    Attributes:
        status: 响应状态 ("success" | "error" | "warning")
        message: 响应消息
        data: 响应数据（可选）
        error_code: 错误码（仅错误响应时使用）
        timestamp: ISO 8601格式时间戳
    
    符合 Requirements 4.1, 4.2, 4.4
    """
    status: str  # "success" | "error" | "warning"
    message: str
    data: Optional[Any] = None
    error_code: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = {
            "status": self.status,
            "message": self.message,
            "timestamp": self.timestamp
        }
        if self.data is not None:
            result["data"] = self.data
        if self.error_code:
            result["error_code"] = self.error_code
        return result
    
    @classmethod
    def success(
        cls, 
        message: str = "操作成功", 
        data: Optional[Any] = None
    ) -> "APIResponse":
        """创建成功响应"""
        return cls(status="success", message=message, data=data)
    
    @classmethod
    def error(
        cls, 
        message: str, 
        error_code: Optional[ErrorCode] = None,
        data: Optional[Any] = None
    ) -> "APIResponse":
        """创建错误响应"""
        code = error_code.value if error_code else None
        return cls(status="error", message=message, error_code=code, data=data)
    
    @classmethod
    def warning(
        cls, 
        message: str, 
        data: Optional[Any] = None
    ) -> "APIResponse":
        """创建警告响应"""
        return cls(status="warning", message=message, data=data)


@dataclass
class PaginatedResponse:
    """
    分页响应格式
    
    符合 Requirements 4.3
    """
    status: str
    message: str
    data: List[Any]
    total: int
    page: int
    page_size: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "status": self.status,
            "message": self.message,
            "data": self.data,
            "pagination": {
                "total": self.total,
                "page": self.page,
                "page_size": self.page_size,
                "total_pages": (self.total + self.page_size - 1) // self.page_size if self.page_size > 0 else 0
            },
            "timestamp": self.timestamp
        }
    
    @classmethod
    def create(
        cls,
        data: List[Any],
        total: int,
        page: int = 1,
        page_size: int = 20,
        message: str = "获取成功"
    ) -> "PaginatedResponse":
        """创建分页响应"""
        return cls(
            status="success",
            message=message,
            data=data,
            total=total,
            page=page,
            page_size=page_size
        )


class ConfigValidationError(Exception):
    """
    配置验证错误
    
    用于表单验证失败、字段格式错误等场景
    Validates: Requirements 6.4
    """
    def __init__(
        self, 
        message: str, 
        field: Optional[str] = None, 
        error_code: ErrorCode = ErrorCode.VALIDATION_FAILED
    ):
        self.message = message
        self.field = field
        self.error_code = error_code
        super().__init__(message)
    
    def to_response(self) -> "APIResponse":
        """转换为API响应"""
        data = {"field": self.field} if self.field else None
        return APIResponse.error(
            message=self.message,
            error_code=self.error_code,
            data=data
        )
    
    def get_http_status(self) -> int:
        """获取HTTP状态码"""
        return ErrorCode.get_http_status(self.error_code)


class ConfigError(Exception):
    """
    配置操作错误
    
    用于配置保存、删除、加载等操作失败的场景
    Validates: Requirements 4.2, 6.4
    """
    def __init__(
        self, 
        code: ErrorCode, 
        message: str, 
        details: Optional[Dict] = None
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)
        
        # 记录错误日志
        logger.error(f"ConfigError: {code.value} - {message}", extra={
            "error_code": code.value,
            "details": details
        })
    
    def to_response(self) -> "APIResponse":
        """转换为API响应"""
        return APIResponse.error(
            message=self.message,
            error_code=self.code,
            data=self.details if self.details else None
        )
    
    def get_http_status(self) -> int:
        """获取HTTP状态码"""
        return ErrorCode.get_http_status(self.code)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "status": "error",
            "error_code": self.code.value,
            "message": self.message,
            "details": self.details,
            "timestamp": datetime.now().isoformat()
        }


class ServiceError(Exception):
    """
    服务调用错误
    
    用于外部服务调用失败的场景（如API调用超时、连接失败等）
    Validates: Requirements 6.4
    """
    def __init__(
        self, 
        service: str,
        code: ErrorCode = ErrorCode.SERVICE_UNAVAILABLE,
        message: Optional[str] = None,
        details: Optional[Dict] = None
    ):
        self.service = service
        self.code = code
        self.message = message or f"服务 {service} 调用失败"
        self.details = details or {}
        super().__init__(self.message)
        
        # 记录错误日志
        logger.error(f"ServiceError: {service} - {code.value} - {self.message}", extra={
            "service": service,
            "error_code": code.value,
            "details": details
        })
    
    def to_response(self) -> "APIResponse":
        """转换为API响应"""
        return APIResponse.error(
            message=self.message,
            error_code=self.code,
            data={"service": self.service, **self.details}
        )
    
    def get_http_status(self) -> int:
        """获取HTTP状态码"""
        return ErrorCode.get_http_status(self.code)


class DatabaseError(Exception):
    """
    数据库操作错误

    用于数据库连接、查询、写入等操作失败的场景
    Validates: Requirements 6.4
    """
    def __init__(
        self,
        operation: str,
        message: Optional[str] = None,
        details: Optional[Dict] = None
    ):
        self.operation = operation
        self.code = ErrorCode.DATABASE_ERROR
        self.message = message or f"数据库操作失败: {operation}"
        self.details = details or {}
        super().__init__(self.message)

        logger.error(f"DatabaseError: {operation} - {self.message}", extra={
            "operation": operation,
            "details": details
        })

    def to_response(self) -> "APIResponse":
        return APIResponse.error(
            message="数据库操作失败，请稍后重试",
            error_code=self.code
        )

    def get_http_status(self) -> int:
        return 500


class RFC7807ProblemDetails:
    """
    RFC 7807 Problem Details 标准响应

    提供符合 RFC 7807 标准的错误响应格式
    https://www.rfc-editor.org/rfc/rfc7807
    """
    def __init__(
        self,
        error_code: str,
        title: str,
        detail: Optional[str] = None,
        status: int = 500,
        instance: Optional[str] = None,
        correlation_id: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None
    ):
        self.type = f"https://autograph.ai/errors/{error_code}"
        self.title = title
        self.status = status
        self.detail = detail or title
        self.instance = instance
        self.error_code = error_code
        self.correlation_id = correlation_id
        self.extra = extra or {}

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "type": self.type,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
            "error_code": self.error_code,
        }
        if self.instance:
            result["instance"] = self.instance
        if self.correlation_id:
            result["correlation_id"] = self.correlation_id
        result.update(self.extra)
        return result

    @classmethod
    def from_error(cls, error: Exception, instance: str, correlation_id: str = None) -> "RFC7807ProblemDetails":
        """从异常创建 Problem Details"""
        if isinstance(error, ConfigError):
            return cls(
                error_code=error.code.value,
                title=error.message,
                detail=error.message,
                status=error.get_http_status(),
                instance=instance,
                correlation_id=correlation_id,
                extra={"details": error.details}
            )
        elif isinstance(error, ServiceError):
            return cls(
                error_code=error.code.value,
                title=error.message,
                detail=error.message,
                status=error.get_http_status(),
                instance=instance,
                correlation_id=correlation_id,
                extra={"service": error.service}
            )
        elif isinstance(error, DatabaseError):
            return cls(
                error_code=error.code.value,
                title="数据库错误",
                detail="数据库操作失败，请稍后重试",
                status=500,
                instance=instance,
                correlation_id=correlation_id
            )
        elif isinstance(error, HTTPException):
            status_code_map = {
                400: ("BAD_REQUEST", "无效请求"),
                401: ("UNAUTHORIZED", "未授权"),
                403: ("FORBIDDEN", "权限不足"),
                404: ("NOT_FOUND", "资源不存在"),
                429: ("RATE_LIMIT", "请求过于频繁"),
                500: ("INTERNAL_ERROR", "服务器内部错误"),
            }
            code, title = status_code_map.get(error.status_code, ("INTERNAL_ERROR", "服务器错误"))
            return cls(
                error_code=code,
                title=title,
                detail=str(error.detail) if error.detail else title,
                status=error.status_code,
                instance=instance,
                correlation_id=correlation_id
            )
        elif isinstance(error, AppException):
            # AppException 及其子类（如 PlanLimitExceededError）自带 code/status/details，
            # 需原样透出（P1a 错误契约：PLAN_LIMIT_EXCEEDED 403 / PLAN_FREEZED 403 /
            # PLAN_NO_ORG 403 / PLAN_IDENTITY_MISSING 401 等）。
            # P1a 追加：顶层补 message/data 对齐 429 形态（前端 error-handler 统一读
            # data?.message + data.<plan_id|upgrade_url>；保留 title/detail/details 兼容）。
            _details = getattr(error, "details", None) or {}
            _msg = getattr(error, "message", "请求失败")
            # §59.5：data.plan_id 兜底 free（identity/noorg 等无套餐上下文的档）；
            # data.plan 由 plan_id 转中文名（§24 两层契约）
            _plan_id = _details.get("plan_id") or _details.get("plan") or "free"
            return cls(
                error_code=getattr(error, "code", "INTERNAL_ERROR"),
                title=_msg,
                detail=_msg,
                status=getattr(error, "status_code", 500),
                instance=instance,
                correlation_id=correlation_id,
                extra={
                    "details": _details,
                    "message": _msg,
                    "data": {
                        "quota_type": _details.get("quota_type", ""),
                        "limit": _details.get("limit", 0),
                        "current": _details.get("current", 0),
                        "reset_at": _details.get("reset_at", ""),
                        # AC-29 响应体层：data.plan 中文名（details 保持机器码 §24，
                        # 与 quota_exceeded_handler 的 PLAN_NAMES_CN 转换同语义）
                        "plan": _cn_plan_name_for_response(_plan_id),
                        "plan_id": _plan_id,
                        "upgrade_url": _details.get("upgrade_url", "/pricing"),
                        "contact_sales": _details.get("contact_sales"),
                    },
                },
            )
        else:
            return cls(
                error_code="INTERNAL_ERROR",
                title="服务器内部错误",
                detail="发生未知错误，请稍后重试",
                status=500,
                instance=instance,
                correlation_id=correlation_id
            )
