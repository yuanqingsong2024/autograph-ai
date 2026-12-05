#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
认证API路由 - 最小版本

提供基本的用户认证功能
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
import jwt
from jwt import PyJWTError as JWTError
import hashlib
import bcrypt
from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.core.settings import settings
from backend.models.schemas import BaseResponse

router = APIRouter()

logger = logging.getLogger(__name__)

# JWT 配置 — 统一从 settings 获取
SECRET_KEY = settings.jwt_secret_key
ALGORITHM = settings.jwt_algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.jwt_access_token_expire_minutes

# =============================================================================
# 账号启用态判定（AUTH-DEFECTS-01 / D-1 · A-2）
#
# 线上 `users.is_active` 是 `varchar(10)`，实际存 **字符串** `'true'` / `'false'`
# （不是布尔、不是整数）。⛔ 严禁用 Python truthiness 判断：
#   `'false'` 是**非空字符串** ⇒ 布尔上下文为 True ⇒ 会把禁用账号判成启用。
#
# 判据是**白名单**（fail-closed）：只有明确落在「启用态集合」里的取值算启用，
# 其余一切取值一律按禁用处理。这样既覆盖大小写/空白变体，也对未知取值保守。
#
#   启用态集合（判据前先 strip() + lower()）: "true" / "1" / "t" / "yes" / "y" / "on"
#   显式归入禁用态的取值:
#     'false' / 'False' / ' FALSE ' / ' false\t' / '0' / '' / '  ' /
#     'no' / 'n' / 'off' / None（SQL NULL）/ 布尔 False / 整数 0 / 未知取值（如 'unknown'）
# =============================================================================
ACTIVE_FLAG_TRUTHY_VALUES = frozenset({"true", "1", "t", "yes", "y", "on"})

# 登录失败统一文案（A-3）：账号不存在 / 密码错误 / 账号被禁用 三者**不可区分**
LOGIN_FAILED_DETAIL = "用户名或密码错误"


def is_active_flag(value: Any) -> bool:
    """判定 `users.is_active` 取值的「启用」语义（本仓库唯一判据）。

    Args:
        value: 数据库中取出的原始取值。线上是字符串 'true'/'false'；
               SQLite 里的布尔列可能以 0/1 或 True/False 返回，故一并兼容。

    Returns:
        True  —— 取值明确属于启用态集合（见 ACTIVE_FLAG_TRUTHY_VALUES）。
        False —— 其余一切取值（禁用态集合，见上方注释），含 None / '' / 'false'
                 / 'False' / '0' / 未知取值 —— fail-closed。
    """
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        # 布尔列在部分驱动下以 1/0 返回；其它数字取值不属于启用态集合 ⇒ 禁用
        return value == 1
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value).decode("utf-8", "ignore")
    if not isinstance(value, str):
        return False
    return value.strip().lower() in ACTIVE_FLAG_TRUTHY_VALUES


class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    username: str
    email: str
    password: str
    confirm_password: str

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建JWT访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def hash_password(password: str) -> str:
    """bcrypt密码哈希"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except (ValueError, TypeError):
        # 仅兼容明确格式的历史 SHA-256 哈希，拒绝其他损坏或未知格式。
        if len(hashed) != 64 or any(char not in "0123456789abcdefABCDEF" for char in hashed):
            return False
        return hashlib.sha256(password.encode()).hexdigest() == hashed.lower()


def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """从 Authorization 请求头解析当前用户"""
    if not authorization:
        raise HTTPException(status_code=401, detail="未提供认证令牌")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证令牌格式")

    token = authorization[7:]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(status_code=401, detail="无效的令牌")

        return {
            "id": int(user_id),
            "username": payload.get("username"),
            "email": payload.get("email"),
            "role": payload.get("role", "user"),
        }
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "message": "认证服务正常"}

@router.post("/login")
async def login(user_login: UserLogin):
    """用户登录"""
    try:
        # 查找用户（支持用户名或邮箱登录）
        # AUTH-DEFECTS-01 / D-1：必须一并取出 is_active（原实现从不读取该列 ⇒ 禁用形同虚设）
        user_query = """
            SELECT id, username, email, password_hash, is_admin, is_active, last_login 
            FROM users 
            WHERE username = ? OR email = ?
        """
        user_result = db_manager.execute_query(user_query, [user_login.username, user_login.username])
        
        # 验证用户存在
        if not user_result:
            raise HTTPException(status_code=401, detail=LOGIN_FAILED_DETAIL)
        
        user = user_result[0]
        
        # 验证密码
        if not verify_password(user_login.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail=LOGIN_FAILED_DETAIL)
        
        # 验证账号启用态（AUTH-DEFECTS-01 / D-1）
        # 放在密码校验之后、last_login 更新之前：禁用账号不得留下登录副作用。
        # ⛔ 文案与「账号不存在 / 密码错误」完全一致，不泄露账号是否存在（A-3）。
        raw_is_active = user.get("is_active")
        if not is_active_flag(raw_is_active):
            # 可观测性（OBS-2 根因）：对外仍返回与「密码错误」一致的同一句（A-3），
            # 但服务端必须留下可定位日志——否则「禁用/数据异常」表现得和「密码错误」
            # 一模一样，事后无法区分（12-04 两次拒登即为该盲区）。
            # ⛔ 只记 username 与原始取值，绝不记口令或 password_hash。
            logger.warning(
                "登录被拒：账号存在且口令正确，但 is_active 处于禁用态"
                "（username=%s, is_active=%r, is_admin=%r）",
                user.get("username"),
                raw_is_active,
                user.get("is_admin"),
            )
            raise HTTPException(status_code=401, detail=LOGIN_FAILED_DETAIL)
        
        # 更新最后登录时间
        update_query = "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?"
        db_manager.execute_update(update_query, [user["id"]])
        
        # 创建JWT令牌
        token_data = {
            "sub": str(user["id"]),
            "username": user["username"],
            "email": user["email"],
            "role": "admin" if user["is_admin"] == "true" else "user"
        }
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, expires_delta=access_token_expires
        )
        
        # 直接返回前端期望的格式
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "role": "admin" if user["is_admin"] == "true" else "user",
                "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"登录失败: {str(e)}")

@router.post("/register")
async def register(user_register: UserRegister):
    """用户注册"""
    try:
        # 验证密码确认
        if user_register.password != user_register.confirm_password:
            raise HTTPException(status_code=400, detail="两次输入的密码不一致")
        
        # 检查用户名是否已存在
        check_query = """
            SELECT id, username, email FROM users 
            WHERE username = ? OR email = ?
        """
        existing_result = db_manager.execute_query(check_query, [user_register.username, user_register.email])
        
        if existing_result:
            existing_user = existing_result[0]
            if existing_user["username"] == user_register.username:
                raise HTTPException(status_code=400, detail="用户名已存在")
            if existing_user["email"] == user_register.email:
                raise HTTPException(status_code=400, detail="邮箱已被注册")
        
        # 创建新用户
        password_hash = hash_password(user_register.password)
        
        # 插入新用户
        insert_query = """
            INSERT INTO users (username, email, password_hash, full_name, is_active, is_admin, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'true', 'false', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """
        db_manager.execute_update(insert_query, [
            user_register.username,
            user_register.email,
            password_hash,
            user_register.username
        ])
        
        # 获取新创建的用户
        user_query = "SELECT id, username, email, created_at FROM users WHERE username = ?"
        new_user_result = db_manager.execute_query(user_query, [user_register.username])
        
        if not new_user_result:
            raise HTTPException(status_code=500, detail="用户创建失败")
        
        new_user = new_user_result[0]
        
        # 创建JWT令牌
        token_data = {
            "sub": str(new_user["id"]),
            "username": new_user["username"],
            "email": new_user["email"],
            "role": "user"
        }
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, expires_delta=access_token_expires
        )
        
        # 直接返回前端期望的格式
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": new_user["id"],
                "username": new_user["username"],
                "email": new_user["email"],
                "role": "user",
                "permissions": ["read", "write"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"注册失败: {str(e)}")

@router.get("/verify-token")
async def verify_token(
    token: Optional[str] = None,
    authorization: Optional[str] = Header(None)
):
    """验证JWT令牌"""
    # 支持多种token传递方式
    actual_token = token
    
    # 如果没有查询参数token，尝试从Authorization header获取
    if not actual_token and authorization:
        if authorization.startswith("Bearer "):
            actual_token = authorization[7:]  # 移除 "Bearer " 前缀
        else:
            actual_token = authorization
    
    if not actual_token:
        raise HTTPException(
            status_code=422, 
            detail="缺少token参数，请通过查询参数?token=xxx或Authorization header传递"
        )
    
    try:
        payload = jwt.decode(actual_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="无效的令牌")
        
        # 从数据库获取用户信息
        user_query = "SELECT id, username, email, is_admin FROM users WHERE id = ?"
        user_result = db_manager.execute_query(user_query, [int(user_id)])
        
        if not user_result:
            raise HTTPException(status_code=401, detail="用户不存在")
        
        user = user_result[0]
        
        return BaseResponse(
            message="令牌验证成功",
            data={
                "valid": True,
                "user": {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "role": "admin" if user["is_admin"] == "true" else "user",
                    "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"]
                }
            }
        )
        
    except HTTPException:
        raise
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"令牌验证失败: {str(e)}")

@router.post("/verify-token")
async def verify_token_post(request: Dict[str, Any]):
    """验证JWT令牌 - POST方式"""
    token = request.get("token")
    
    if not token:
        raise HTTPException(status_code=422, detail="缺少token参数")
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="无效的令牌")
        
        # 从数据库获取用户信息
        user_query = "SELECT id, username, email, is_admin FROM users WHERE id = ?"
        user_result = db_manager.execute_query(user_query, [int(user_id)])
        
        if not user_result:
            raise HTTPException(status_code=401, detail="用户不存在")
        
        user = user_result[0]
        
        return BaseResponse(
            message="令牌验证成功",
            data={
                "valid": True,
                "user": {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "role": "admin" if user["is_admin"] == "true" else "user",
                    "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"]
                }
            }
        )
        
    except HTTPException:
        raise
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"令牌验证失败: {str(e)}")

@router.post("/logout")
async def logout():
    """用户登出"""
    # JWT是无状态的，客户端删除token即可
    return BaseResponse(
        message="登出成功",
        data={"success": True}
    )

@router.get("/user/profile")
async def get_user_profile(
    user_id: int,
    current_user: dict = Depends(get_current_user),
):
    """获取用户资料"""
    if user_id != current_user.get("id") and current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="无权查看该用户资料")
    try:
        user_query = """
            SELECT id, username, email, full_name, avatar_url,
                   is_admin, created_at, last_login
            FROM users 
            WHERE id = ?
        """
        user_result = db_manager.execute_query(user_query, [user_id])
        
        if not user_result:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        user = user_result[0]
        
        return BaseResponse(
            message="获取用户资料成功",
            data={
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "avatar_url": user["avatar_url"],
                "bio": user.get("bio"),
                "role": "admin" if user["is_admin"] == "true" else "user",
                "created_at": user["created_at"],
                "last_login": user["last_login"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户资料失败: {str(e)}")

@router.get("/user-info")
async def get_user_info(current_user: dict = Depends(get_current_user)):
    """获取用户信息 - 前端期望的路径"""
    try:
        # 从数据库获取完整的用户信息
        user_query = """
            SELECT id, username, email, full_name, avatar_url,
                   is_admin, created_at, last_login
            FROM users 
            WHERE id = ?
        """
        user_result = db_manager.execute_query(user_query, [current_user["id"]])
        
        if not user_result:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        user = user_result[0]
        
        return BaseResponse(
            message="获取用户信息成功",
            data={
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "avatar_url": user["avatar_url"],
                "bio": user.get("bio"),
                "role": "admin" if user["is_admin"] == "true" else "user",
                "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"],
                "created_at": user["created_at"],
                "last_login": user["last_login"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户信息失败: {str(e)}")
