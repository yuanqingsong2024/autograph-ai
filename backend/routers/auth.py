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
import logging
import re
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


# ── SEC-2：服务端注册校验常量 ───────────────────────────────────────────────
# 判据来源：frontend/src/utils/auth-feedback.ts 的 REGISTER_RULES（注册弹窗同一口径）。
# 前端只要求：四个字段必填 + 邮箱格式 + 密码长度 >= PASSWORD_MIN_LENGTH(6)。
# 服务端必须 ≥ 前端口径（否则绕过前端直调 API 仍能创建空/弱口令账号）。
PASSWORD_MIN_LENGTH = 6
# 纯数字/纯字母口令无字符多样性，属最常见弱口令形态（卡片验收明确点名「纯数字 6 位」）。
# ⚠️ 本项**比前端更严**（前端仅限长度），差异已隔离在 _password_is_weak 单函数，
#    便于 orchestrator 裁决后一键回退（详见 workspace/t_r8_residual/SEC-2-report.md）。
PASSWORD_REQUIRE_MIXED = True
# 邮箱格式：宽松校验（要求「非空本地部分@域名.顶级域」）。刻意**宽于**常见严格正则，
# 保证凡前端 element-plus「邮箱格式不正确」能放行的地址，服务端绝不误拒（A1/A4 不回退）。
_EMAIL_SIMPLE_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_blank(value: Optional[str]) -> bool:
    """判定文本字段是否为「空值」：None 或纯空白（含全角空格）一律视为空。"""
    if value is None:
        return True
    return not value.strip()


def _password_is_weak(password: str) -> bool:
    """判定弱口令形态。当前规则：全部字符为数字（纯数字口令）。

    为什么不做「必须含字母+数字」这类更强组合要求：前端 registerRules 并无该规则，
    服务端擅自收紧会造成「前端能过、后端拒」的口径漂移（卡片红线）。
    """
    if not PASSWORD_REQUIRE_MIXED:
        return False
    return password.isdigit()


def _require_text(value: Optional[str], message: str) -> str:
    """校验字段非空，返回原始值（**不 strip**，避免改变已入库数据的语义）；空则 400。"""
    if _is_blank(value):
        raise HTTPException(status_code=400, detail=message)
    assert value is not None  # 上面 _is_blank 已排除 None
    return value


def validate_registration_payload(
    username: Optional[str],
    email: Optional[str],
    password: Optional[str],
    confirm_password: Optional[str],
) -> None:
    """服务端注册校验：空值 → 邮箱格式 → 密码强度 → 两次密码一致。

    所有失败一律 HTTP 400 + 明确中文原因（与既有「用户名已存在」/「两次输入的密码不一致」
    同一响应形态，前端 resolveLoginErrorMessage 可直接渲染 detail）。
    ⚠️ 必须在任何 DB 写入之前执行，确保非法请求**不新增 users 行**。
    """
    username = _require_text(username, "用户名不能为空")
    email = _require_text(email, "邮箱不能为空")
    if not _EMAIL_SIMPLE_RE.match(email.strip()):
        raise HTTPException(status_code=400, detail="邮箱格式不正确")
    password = _require_text(password, "密码不能为空")
    confirm_password = _require_text(confirm_password, "确认密码不能为空")
    if len(password) < PASSWORD_MIN_LENGTH:
        raise HTTPException(
            status_code=400, detail=f"密码至少 {PASSWORD_MIN_LENGTH} 个字符"
        )
    if _password_is_weak(password):
        raise HTTPException(
            status_code=400, detail="密码强度不足：不能为纯数字，请包含字母或其他字符"
        )
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="两次输入的密码不一致")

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
        # SEC-2：服务端校验（空值/邮箱格式/密码强度/两次一致），先校验再触碰 DB。
        # 判据来源见 validate_registration_payload 的文档与 frontend REGISTER_RULES。
        validate_registration_payload(
            user_register.username,
            user_register.email,
            user_register.password,
            user_register.confirm_password,
        )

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


# =============================================================================
# 密码重置链路（OBS-1）
#
# 设计要点：
# - 一次性 token：随机生成，**只存 sha256 哈希**（PasswordResetToken.token_hash），
#   明文 token 仅出现在重置邮件链接里；带有效期，重置成功后立即作废。
# - `/forgot-password` 对**存在/不存在的邮箱返回完全相同的成功响应**（不泄露账号存在性，
#   与登录失败文案口径 A-3 一致）；只有邮箱真实存在才投递邮件。
# - 邮件层经模块级 `send_password_reset_email`（backend/services/password_reset_mailer.py）
#   发送，可注入（测试 monkeypatch 该引用）。SMTP 未配置时该层抛 EmailNotConfiguredError，
#   ⛔ 不静默假成功：对外仍返回统一成功（不泄露存在性），但记录 error 日志说明未投递。
# - ⛔ 密码存储复用既有 hash_password / verify_password（不改动其逻辑）。
# =============================================================================

import secrets

from backend.services import password_reset_mailer
from backend.services.password_reset_mailer import EmailNotConfiguredError


def _hash_token(token: str) -> str:
    """token 明文 → sha256 hex（库存哈希，不存明文）。"""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_password: str


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    """申请密码重置：生成一次性 token、投递重置邮件。

    对存在/不存在的邮箱返回**同样的成功响应**（不泄露账号是否存在）。
    """
    email = (req.email or "").strip()
    if not email:
        raise HTTPException(status_code=400, detail="请输入邮箱")

    # 统一成功响应（无论账号是否存在）
    success = BaseResponse(message="如果该邮箱已注册，重置链接已发送，请查收邮件", data=None)

    user_rows = db_manager.execute_query(
        "SELECT id, email FROM users WHERE email = ?", [email]
    )
    if not user_rows:
        # 账号不存在：不投递、不泄露存在性，返回与存在时一致的成功响应
        return success

    user = user_rows[0]
    plain_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(plain_token)
    expire_minutes = settings.password_reset_token_expire_minutes
    expires_at = (datetime.utcnow() + timedelta(minutes=expire_minutes)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    db_manager.execute_insert(
        "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
        [user["id"], token_hash, expires_at],
        id_column="id",
    )

    reset_link = password_reset_mailer.build_reset_link(plain_token)

    # ⛔ SEC-1：reset_link 内含明文 token（唯一凭证，持有即可接管账号），
    #   绝不允许进日志/上报通道。日志只记 token 哈希前若干位用于关联排障。
    token_hash_prefix = token_hash[:12]
    if settings.password_reset_debug_log_token:
        # 仅在显式 DEBUG 开关（PASSWORD_RESET_DEBUG_LOG_TOKEN）开启时才输出明文链接，
        # 默认关闭（settings 中 default=False）；生产环境禁止开启。
        print(f"[DEBUG] 密码重置链接（含明文 token，仅排障）: {reset_link}")

    try:
        await password_reset_mailer.send_password_reset_email(email, reset_link, expire_minutes)
    except EmailNotConfiguredError as e:
        # ⛔ 未配置不得静默假成功：对外统一成功（不泄露存在性），日志记录未投递原因，
        #   但绝不记录 reset_link / 明文 token（SEC-1）
        logger.error(
            f"密码重置邮件未投递（邮件服务未配置）: {e}; "
            f"to={email}; token_hash_prefix={token_hash_prefix}; "
            f"有效期={expire_minutes} 分钟（链接已生成但未投递，明文 token 不落日志）"
        )
    except Exception as e:  # noqa: BLE001
        logger.error(
            f"密码重置邮件投递失败: {type(e).__name__}: {e}; "
            f"to={email}; token_hash_prefix={token_hash_prefix}; "
            f"有效期={expire_minutes} 分钟（明文 token 不落日志）"
        )

    return success


@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest):
    """用一次性 token 设置新密码：校验有效性/未使用/未过期 → 改密 → token 立即作废。"""
    token = (req.token or "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="重置链接无效")
    if req.new_password != req.confirm_password:
        raise HTTPException(status_code=400, detail="两次输入的密码不一致")
    if len(req.new_password) < 8:
        raise HTTPException(status_code=400, detail="密码长度至少 8 位")

    token_hash = _hash_token(token)
    rows = db_manager.execute_query(
        "SELECT id, user_id, expires_at, used_at FROM password_reset_tokens WHERE token_hash = ?",
        [token_hash],
    )
    if not rows:
        raise HTTPException(status_code=400, detail="重置链接无效或已过期，请重新申请")

    row = rows[0]
    if row.get("used_at"):
        raise HTTPException(status_code=400, detail="重置链接已使用，请重新申请")

    expires_at = row.get("expires_at")
    if expires_at:
        exp_dt = expires_at if isinstance(expires_at, datetime) else _parse_dt(str(expires_at))
        if exp_dt and datetime.utcnow() > exp_dt:
            raise HTTPException(status_code=400, detail="重置链接已过期，请重新申请")

    # 设新密码（复用既有 hash_password）+ token 立即作废
    new_hash = hash_password(req.new_password)
    db_manager.execute_update(
        "UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        [new_hash, row["user_id"]],
    )
    db_manager.execute_update(
        "UPDATE password_reset_tokens SET used_at = CURRENT_TIMESTAMP WHERE id = ?",
        [row["id"]],
    )

    return BaseResponse(message="密码重置成功，请使用新密码登录", data=None)


def _parse_dt(value: str) -> Optional[datetime]:
    """把 DB 取出的时间字符串解析为 datetime（兼容 SQLite/PG 常见格式）。"""
    value = value.strip().replace("T", " ").split(".")[0].split("+")[0]
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None
