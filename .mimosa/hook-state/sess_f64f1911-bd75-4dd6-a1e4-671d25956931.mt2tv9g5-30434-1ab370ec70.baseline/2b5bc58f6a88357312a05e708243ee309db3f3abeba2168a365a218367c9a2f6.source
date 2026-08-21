"""
异常处理模块测试

测试 backend/core/exceptions.py 中的自定义异常类
"""

import pytest
from backend.core.exceptions import (
    AppException,
    BadRequestError,
    UnauthorizedError,
    ForbiddenError,
    NotFoundError,
    ConflictError,
    ValidationError,
    InternalServerError,
    DatabaseError,
    ExternalServiceError,
    ServiceUnavailableError,
    RateLimitExceededError,
    QuotaExceededError,
    FileUploadError,
    AIServiceError,
)


class TestAppException:
    """测试基础异常类"""

    def test_default_values(self):
        """测试默认值"""
        exc = AppException("测试错误")
        assert exc.message == "测试错误"
        assert exc.code == "INTERNAL_ERROR"
        assert exc.status_code == 500

    def test_custom_values(self):
        """测试自定义值"""
        exc = AppException(
            message="自定义错误",
            code="CUSTOM_ERROR",
            status_code=418,
            details={"key": "value"}
        )
        assert exc.code == "CUSTOM_ERROR"
        assert exc.status_code == 418
        assert exc.details["key"] == "value"

    def test_to_dict_format(self):
        """测试 to_dict 输出格式"""
        exc = AppException("测试错误", code="TEST")
        result = exc.to_dict()
        
        assert result["success"] is False
        assert "error" in result
        assert result["error"]["code"] == "TEST"
        assert result["error"]["message"] == "测试错误"
        assert "timestamp" in result["error"]


class TestClientErrors:
    """测试客户端错误 (4xx)"""

    def test_bad_request_error(self):
        """测试 BadRequestError"""
        exc = BadRequestError("参数无效", {"field": "email"})
        assert exc.status_code == 400
        assert exc.code == "BAD_REQUEST"
        assert exc.details["field"] == "email"

    def test_unauthorized_error(self):
        """测试 UnauthorizedError"""
        exc = UnauthorizedError()
        assert exc.status_code == 401
        assert exc.code == "UNAUTHORIZED"
        assert "未授权" in exc.message

    def test_forbidden_error(self):
        """测试 ForbiddenError"""
        exc = ForbiddenError()
        assert exc.status_code == 403
        assert exc.code == "FORBIDDEN"

    def test_not_found_error(self):
        """测试 NotFoundError"""
        exc = NotFoundError("用户", 123)
        assert exc.status_code == 404
        assert exc.code == "NOT_FOUND"
        assert "用户" in exc.message
        assert exc.details["resource"] == "用户"
        assert exc.details["id"] == 123

    def test_not_found_error_without_id(self):
        """测试 NotFoundError 不带 ID"""
        exc = NotFoundError("文章")
        assert "文章" in exc.message
        assert "id" not in exc.details

    def test_conflict_error(self):
        """测试 ConflictError"""
        exc = ConflictError("资源已存在")
        assert exc.status_code == 409
        assert exc.code == "CONFLICT"

    def test_validation_error(self):
        """测试 ValidationError"""
        exc = ValidationError("验证失败", {"email": "格式错误", "password": "太短"})
        assert exc.status_code == 422
        assert exc.code == "VALIDATION_ERROR"
        assert exc.details["fields"]["email"] == "格式错误"


class TestServerErrors:
    """测试服务器错误 (5xx)"""

    def test_internal_server_error(self):
        """测试 InternalServerError"""
        original = ValueError("原始错误")
        exc = InternalServerError("服务器错误", original)
        assert exc.status_code == 500
        assert exc.code == "INTERNAL_ERROR"
        assert exc.original_error is original

    def test_database_error(self):
        """测试 DatabaseError"""
        exc = DatabaseError("查询失败", operation="SELECT")
        assert exc.status_code == 500
        assert exc.code == "DATABASE_ERROR"
        assert exc.details["operation"] == "SELECT"

    def test_external_service_error(self):
        """测试 ExternalServiceError"""
        exc = ExternalServiceError("OpenAI", "API调用失败")
        assert exc.status_code == 502
        assert exc.code == "EXTERNAL_SERVICE_ERROR"
        assert exc.details["service"] == "OpenAI"

    def test_service_unavailable_error(self):
        """测试 ServiceUnavailableError"""
        exc = ServiceUnavailableError("服务维护中", retry_after=60)
        assert exc.status_code == 503
        assert exc.code == "SERVICE_UNAVAILABLE"
        assert exc.details["retry_after"] == 60


class TestBusinessErrors:
    """测试业务异常"""

    def test_rate_limit_exceeded_error(self):
        """测试 RateLimitExceededError"""
        exc = RateLimitExceededError(100, "分钟")
        assert exc.status_code == 429
        assert exc.code == "RATE_LIMIT_EXCEEDED"
        assert exc.details["limit"] == 100
        assert "分钟" in exc.message

    def test_quota_exceeded_error(self):
        """测试 QuotaExceededError"""
        exc = QuotaExceededError("API调用", 1000, 1000)
        assert exc.status_code == 429
        assert exc.code == "QUOTA_EXCEEDED"
        assert exc.details["quota_type"] == "API调用"
        assert exc.details["limit"] == 1000

    def test_file_upload_error(self):
        """测试 FileUploadError"""
        exc = FileUploadError("上传失败", filename="test.jpg", reason="文件太大")
        assert exc.status_code == 400
        assert exc.code == "FILE_UPLOAD_ERROR"
        assert exc.details["filename"] == "test.jpg"
        assert exc.details["reason"] == "文件太大"

    def test_ai_service_error(self):
        """测试 AIServiceError"""
        exc = AIServiceError("GPT-4", "模型超时")
        assert exc.status_code == 502
        assert exc.code == "AI_SERVICE_ERROR"
        assert exc.details["provider"] == "GPT-4"
