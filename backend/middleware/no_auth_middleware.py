"""
临时无认证中间件
用于测试API功能，暂时跳过认证检查
"""

from fastapi import Request

def get_current_user(request: Request = None):
    """
    临时返回默认用户，跳过认证检查
    """
    return {
        "id": 1,
        "username": "admin",
        "email": "admin@autograph.ai",
        "role": "admin",
        "permissions": ["read", "write", "admin"]
    }

def get_current_user_optional(request: Request = None):
    """
    可选的用户认证，返回默认用户
    """
    return get_current_user(request)