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


def _utc_next_month_first_iso() -> str:
    """下一个 UTC 自然月 1 日（ISO 日期串）。

    与 quota_engine._get_reset_date() 同基准（UTC 自然月），避免配额引擎给的
    reset_at 与异常兜底的 reset_at 在月初/月末相差一个月。
    """
    try:
        from backend.core.month_window import utc_next_month_first

        n = utc_next_month_first()
        return n.strftime("%Y-%m-%d")
    except Exception:  # pragma: no cover - 兜底路径，month_window 不可用时退回本地
        from datetime import date

        today = date.today()
        nxt = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
        return nxt.isoformat()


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
    """频次配额超限（429 QUOTA_EXCEEDED）—— 本月额度用完（契约第 4 档文案）。

    P1b T2：message 用中文资源名 + 中文套餐名（不得含英文 feature 名）；
    data.plan / data.plan_id 非空（前端 planNames.ts 映射需要），由配额引擎传入真实套餐。
    """

    def __init__(
        self,
        quota_type: str,
        limit: int,
        current: int,
        plan: str = "",
        plan_id: str = "",
        reset_at: Optional[str] = None,
    ):
        from backend.services.resource_quota_service import FEATURE_NAMES_CN, PLAN_NAMES_CN

        cn_feature = FEATURE_NAMES_CN.get(str(quota_type), "额度")
        cn_plan = PLAN_NAMES_CN.get(plan, plan) or "当前"
        # 机器码（quota_type/plan/plan_id）保留英文；文案（message）用中文
        # P2 批次2 丁：reset_at 填真实下月 1 日（不再恒为空串假字段）
        # BE-R2b / B-S5：优先采用调用方传入的 reset_at（quota_engine.get_usage()
        # 已返回该值，基准为 UTC 自然月，与 quota_usage 表口径同源）；仅当未传时
        # 才本地兜底 —— 兜底也必须走 UTC 自然月，否则月初/月末在 UTC+8 会差一个月。
        reset_at = reset_at or _utc_next_month_first_iso()
        # B-S5：文案必须与 data.reset_at 说同一个日期（此前写死「下月1日」，
        # 与 details 里的具体日期可能不一致 ⇒ 走查「额度用尽时未明示重置时间」）。
        message = (
            f"您的{cn_plan}本月 {limit} 次{cn_feature}额度已用完（已用 {current}/{limit}）。"
            f"额度将于 {reset_at} 重置，或升级套餐立即提升。"
        )
        details = {
            "quota_type": quota_type,
            "limit": limit,
            "current": current,
            "plan": plan or "free",
            "plan_id": plan_id or plan or "free",
            "upgrade_url": "/pricing",
            "contact_sales": None,
            "reset_at": reset_at,
        }
        super().__init__(message, "QUOTA_EXCEEDED", 429, details)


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
