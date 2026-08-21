"""
Autograph.ai 统一异常处理模块

提供标准化的异常类和全局异常处理器，确保 API 响应格式一致。
"""

from typing import Optional, Dict, Any
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


# ==================== 基础异常类 ====================

class AppException(Exception):
    """
    应用程序基础异常类
    
    所有自定义异常都应继承此类，提供统一的错误格式和日志记录。
    """
    
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        """
        初始化异常
        
        Args:
            message: 用户友好的错误消息
            code: 错误代码（用于前端处理）
            status_code: HTTP 状态码
            details: 额外的错误详情
            original_error: 原始异常（用于调试）
        """
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        self.original_error = original_error
        self.timestamp = datetime.now().isoformat()
        
        super().__init__(message)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为 API 响应格式的字典"""
        return {
            "success": False,
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
                "timestamp": self.timestamp
            }
        }
    
    def log(self):
        """记录异常日志"""
        log_data = {
            "code": self.code,
            "message": self.message,
            "details": self.details
        }
        if self.original_error:
            log_data["cause"] = str(self.original_error)
        
        if self.status_code >= 500:
            logger.error(f"服务器错误: {log_data}")
        else:
            logger.warning(f"客户端错误: {log_data}")


# ==================== 客户端错误 (4xx) ====================

class BadRequestError(AppException):
    """请求参数错误 (400)"""
    def __init__(self, message: str = "请求参数错误", details: Optional[Dict] = None):
        super().__init__(message, "BAD_REQUEST", 400, details)


class UnauthorizedError(AppException):
    """未授权访问 (401)"""
    def __init__(self, message: str = "未授权访问", details: Optional[Dict] = None):
        super().__init__(message, "UNAUTHORIZED", 401, details)


class ForbiddenError(AppException):
    """禁止访问 (403)"""
    def __init__(self, message: str = "禁止访问", details: Optional[Dict] = None):
        super().__init__(message, "FORBIDDEN", 403, details)


class NotFoundError(AppException):
    """资源不存在 (404)"""
    def __init__(self, resource: str = "资源", resource_id: Any = None):
        details = {"resource": resource}
        if resource_id:
            details["id"] = resource_id
        super().__init__(f"{resource}不存在", "NOT_FOUND", 404, details)


class ConflictError(AppException):
    """资源冲突 (409)"""
    def __init__(self, message: str = "资源冲突", details: Optional[Dict] = None):
        super().__init__(message, "CONFLICT", 409, details)


class ValidationError(AppException):
    """数据验证失败 (422)"""
    def __init__(self, message: str = "数据验证失败", fields: Optional[Dict[str, str]] = None):
        super().__init__(message, "VALIDATION_ERROR", 422, {"fields": fields or {}})


# ==================== 服务器错误 (5xx) ====================

class InternalServerError(AppException):
    """内部服务器错误 (500)"""
    def __init__(self, message: str = "服务器内部错误", original_error: Optional[Exception] = None):
        super().__init__(message, "INTERNAL_ERROR", 500, original_error=original_error)


class DatabaseError(AppException):
    """数据库操作错误 (500)"""
    def __init__(self, message: str = "数据库操作失败", operation: str = None, original_error: Optional[Exception] = None):
        details = {"operation": operation} if operation else {}
        super().__init__(message, "DATABASE_ERROR", 500, details, original_error)


class ExternalServiceError(AppException):
    """外部服务调用错误 (502)"""
    def __init__(self, service: str, message: str = "外部服务调用失败", original_error: Optional[Exception] = None):
        super().__init__(message, "EXTERNAL_SERVICE_ERROR", 502, {"service": service}, original_error)


class ServiceUnavailableError(AppException):
    """服务不可用 (503)"""
    def __init__(self, message: str = "服务暂时不可用", retry_after: int = None):
        details = {"retry_after": retry_after} if retry_after else {}
        super().__init__(message, "SERVICE_UNAVAILABLE", 503, details)


# ==================== 业务异常 ====================

class RateLimitExceededError(AppException):
    """超出速率限制"""
    def __init__(self, limit: int, window: str = "分钟"):
        super().__init__(
            f"请求过于频繁，请{window}后重试",
            "RATE_LIMIT_EXCEEDED",
            429,
            {"limit": limit, "window": window}
        )


class QuotaExceededError(AppException):
    """超出配额限制"""
    def __init__(self, quota_type: str, limit: int, current: int):
        super().__init__(
            f"{quota_type}配额已用尽",
            "QUOTA_EXCEEDED",
            429,
            {"quota_type": quota_type, "limit": limit, "current": current}
        )


class FileUploadError(AppException):
    """文件上传错误"""
    def __init__(self, message: str = "文件上传失败", filename: str = None, reason: str = None):
        details = {}
        if filename:
            details["filename"] = filename
        if reason:
            details["reason"] = reason
        super().__init__(message, "FILE_UPLOAD_ERROR", 400, details)


class AIServiceError(AppException):
    """AI 服务调用错误"""
    def __init__(self, provider: str, message: str = "AI服务调用失败", original_error: Optional[Exception] = None):
        super().__init__(message, "AI_SERVICE_ERROR", 502, {"provider": provider}, original_error)


# ==================== 全局异常处理器 ====================

async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """
    处理 AppException 及其子类
    """
    exc.log()
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict()
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """
    处理 FastAPI 的 HTTPException，转换为统一格式
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "timestamp": datetime.now().isoformat()
            }
        }
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    处理未捕获的异常
    """
    logger.exception(f"未捕获的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "服务器内部错误，请稍后重试",
                "timestamp": datetime.now().isoformat()
            }
        }
    )


# ==================== 注册异常处理器 ====================

def register_exception_handlers(app):
    """
    注册全局异常处理器到 FastAPI 应用
    
    使用方法:
        from backend.core.exceptions import register_exception_handlers
        register_exception_handlers(app)
    """
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
    
    logger.info("全局异常处理器已注册")
