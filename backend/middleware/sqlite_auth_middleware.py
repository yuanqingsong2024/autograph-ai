"""
SQLite适配的认证中间件
提供统一的用户认证处理，使用SQLite数据库
"""

from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import jwt
from jwt import PyJWTError as JWTError
import os
import sys

# 添加路径以正确导入
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager

# JWT配置
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"

security = HTTPBearer()

def get_current_user(request: Request):
    """
    获取当前用户信息（必须登录）
    如果未登录或token无效，统一返回"未登录，请先登录"错误
    """
    # 从请求头中获取Authorization
    authorization = request.headers.get("Authorization")
    if not authorization:
        raise HTTPException(status_code=401, detail="请先登录")
    
    # 检查Bearer格式
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录")
    
    token = authorization[7:]  # 去掉"Bearer "前缀
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="请先登录")
        
        # 从SQLite数据库中获取用户信息
        user_query = "SELECT * FROM users WHERE id = ?"
        user_result = db_manager.execute_query(user_query, [int(user_id)])
        
        if not user_result:
            raise HTTPException(status_code=401, detail="请先登录")
        
        user = user_result[0]
            
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": "admin" if user["is_admin"] == "true" else "user",
            "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"]
        }
    except JWTError as e:
        print(f"JWT错误: {str(e)}")
        raise HTTPException(status_code=401, detail="请先登录")
    except Exception as e:
        print(f"认证错误: {str(e)}")
        raise HTTPException(status_code=401, detail="请先登录")
    
def get_current_user_optional(request: Request) -> Optional[dict]:
    """
    可选的用户认证
    如果未登录返回None而不抛出异常，适用于可选登录的接口
    """
    try:
        return get_current_user(request)
    except HTTPException:
        return None