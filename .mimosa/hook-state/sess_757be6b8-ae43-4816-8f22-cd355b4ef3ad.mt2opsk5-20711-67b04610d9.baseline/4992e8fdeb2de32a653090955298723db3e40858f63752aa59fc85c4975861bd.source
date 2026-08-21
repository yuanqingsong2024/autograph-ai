"""
异常定义
"""
from __future__ import annotations


class AutographContentError(Exception):
    """SDK 基础异常"""
    pass


class AIModelError(AutographContentError):
    """AI 模型错误基类"""
    pass


class APIKeyError(AIModelError):
    """API 密钥错误"""
    pass


class QuotaExceededError(AIModelError):
    """配额超限错误"""
    pass


class ModelNotFoundError(AIModelError):
    """模型不存在错误"""
    pass


class RateLimitError(AIModelError):
    """请求频率限制错误"""
    pass


class AnalysisError(AutographContentError):
    """分析过程错误"""
    pass
