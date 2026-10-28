"""
统一认证中间件
提供统一的用户认证处理，避免在每个接口中重复处理未登录情况
"""

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.core.database_config import db_manager
from backend.core.settings import settings
from typing import Optional
import jwt
from jwt import PyJWTError as JWTError

# JWT 配置 — 统一从 settings 获取
SECRET_KEY = settings.jwt_secret_key
ALGORITHM = settings.jwt_algorithm

# auto_error=False 让无 token 时返回 None 而不是抛异常
security = HTTPBearer(auto_error=False)

class AuthMiddleware:
    """认证中间件类"""
    
    @staticmethod
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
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
            
            # 使用统一数据库管理器查询用户信息
            user_query = "SELECT id, username, email, is_admin FROM users WHERE id = ?"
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
        except JWTError:
            raise HTTPException(status_code=401, detail="请先登录")
        except Exception as e:
            raise HTTPException(status_code=401, detail="请先登录")
    
    @staticmethod
    async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
        """
        可选的用户认证
        如果未登录返回None而不抛出异常，适用于可选登录的接口
        """
        try:
            return await AuthMiddleware.get_current_user(credentials)
        except (HTTPException, Exception):
            return None


# 导出便捷的依赖函数
get_current_user = AuthMiddleware.get_current_user
get_current_user_optional = AuthMiddleware.get_current_user_optional


# 管理员权限守卫（⚠️ 移出类体：类体内 Depends(get_current_user) 引用的是
# staticmethod 描述器对象而非绑定函数 → FastAPI 拿到未 await 的 coroutine →
# AttributeError: 'coroutine' object has no attribute 'get'（读-E C1 500 根因，
# content-optimization/admin/users）。模块级定义后 Depends 引用模块全局的
# get_current_user（AuthMiddleware.get_current_user 绑定函数）→ FastAPI 正确 await。
async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """
    管理员权限守卫 — 当前用户必须是 admin 角色，否则 403。
    用法：current_user: dict = Depends(require_admin)
    """
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user