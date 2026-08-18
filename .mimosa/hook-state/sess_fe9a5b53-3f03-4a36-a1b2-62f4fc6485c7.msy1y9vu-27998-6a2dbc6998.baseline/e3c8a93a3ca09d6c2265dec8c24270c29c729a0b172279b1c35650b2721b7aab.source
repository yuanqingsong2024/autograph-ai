"""
MCP 认证模块

处理 MCP 连接的 JWT 认证。
"""
from typing import Optional
import jwt
from jwt import PyJWTError
from fastapi import HTTPException, Request


class MCPAuth:
    """MCP 认证处理器"""

    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm

    def verify_token(self, token: str) -> Optional[dict]:
        """
        验证 JWT token 并返回用户信息

        Args:
            token: JWT token 字符串

        Returns:
            用户信息字典，验证失败返回 None
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            return {
                "user_id": payload.get("sub"),
                "username": payload.get("username"),
                "role": payload.get("role", "user"),
            }
        except PyJWTError:
            return None

    async def get_current_user(self, request: Request) -> dict:
        """
        从请求中提取并验证用户

        Args:
            request: FastAPI 请求对象

        Returns:
            用户信息字典

        Raises:
            HTTPException: 认证失败时抛出
        """
        # 从 Authorization header 获取 token
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            raise HTTPException(
                status_code=401,
                detail="Missing Authorization header"
            )

        # 支持 Bearer token 格式
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise HTTPException(
                status_code=401,
                detail="Invalid Authorization header format"
            )

        token = parts[1]
        user = self.verify_token(token)

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token"
            )

        return user

    def create_token(self, user_id: int, username: str, role: str = "user") -> str:
        """
        创建 JWT token

        Args:
            user_id: 用户 ID
            username: 用户名
            role: 用户角色

        Returns:
            JWT token 字符串
        """
        import time
        payload = {
            "sub": str(user_id),
            "username": username,
            "role": role,
            "exp": int(time.time()) + 3600 * 24 * 7,  # 7 天过期
            "iat": int(time.time()),
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)


# 全局实例
_mcp_auth: Optional[MCPAuth] = None


def get_mcp_auth() -> MCPAuth:
    """获取 MCP 认证实例"""
    global _mcp_auth
    if _mcp_auth is None:
        from backend.core.settings import settings
        _mcp_auth = MCPAuth(
            secret_key=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm
        )
    return _mcp_auth
