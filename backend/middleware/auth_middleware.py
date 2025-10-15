"""
统一认证中间件
提供统一的用户认证处理，避免在每个接口中重复处理未登录情况
"""

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional
import jwt
from jwt import PyJWTError as JWTError
import os
import sys

# 添加路径以正确导入
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))
sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))

from backend.core.database import get_async_db, User

# JWT配置
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"

security = HTTPBearer()

class AuthMiddleware:
    """认证中间件类"""
    
    @staticmethod
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_async_db)):
        """
        获取当前用户信息（必须登录）
        如果未登录或token无效，统一返回"未登录，请先登录"错误
        """
        if not credentials:
            raise HTTPException(status_code=401, detail="请先登录")
            
        token = credentials.credentials
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            username: str = payload.get("username")
            
            if user_id is None:
                raise HTTPException(status_code=401, detail="请先登录")
            
            # 从数据库中获取用户信息 - 修复SQL注入漏洞
            result = await db.execute(text("SELECT * FROM users WHERE id = :user_id"), {"user_id": int(user_id)})
            user = result.fetchone()
            
            if user is None:
                raise HTTPException(status_code=401, detail="请先登录")
                
            return {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": "admin" if user.is_admin == "true" else "user",
                "permissions": ["read", "write", "admin"] if user.is_admin == "true" else ["read", "write"]
            }
        except JWTError:
            raise HTTPException(status_code=401, detail="请先登录")
        except Exception as e:
            raise HTTPException(status_code=401, detail="请先登录")
    
    @staticmethod
    async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_async_db)) -> Optional[dict]:
        """
        可选的用户认证
        如果未登录返回None而不抛出异常，适用于可选登录的接口
        """
        try:
            return await AuthMiddleware.get_current_user(credentials, db)
        except HTTPException:
            return None

# 导出便捷的依赖函数
get_current_user = AuthMiddleware.get_current_user
get_current_user_optional = AuthMiddleware.get_current_user_optional