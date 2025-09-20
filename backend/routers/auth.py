from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
from jwt import PyJWTError as JWTError
import bcrypt
from fastapi import APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from core.database import get_db, User
from models.schemas import UserLogin, LoginResponse, UserResponse, UserRegister
import httpx
import os
import logging
import secrets
from urllib.parse import urlencode

router = APIRouter()
security = HTTPBearer()

# JWT配置
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# OAuth配置
GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

# 重定向URI
REDIRECT_URI = os.getenv("REDIRECT_URI", "http://localhost:8000/api/auth/callback")

# 模拟用户数据库（实际项目中应该使用真实数据库）
MOCK_USERS = {
    "admin": {
        "id": 1,
        "username": "admin",
        "email": "admin@example.com",
        "password": "admin123",  # 实际项目中应该使用哈希密码
        "role": "admin",
        "permissions": ["read", "write", "admin"],
        "created_at": datetime.now()
    },
    "user": {
        "id": 2,
        "username": "user",
        "email": "user@example.com", 
        "password": "user123",
        "role": "user",
        "permissions": ["read", "write"],
        "created_at": datetime.now()
    }
}

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建JWT访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def generate_token():
    """生成随机token用于state参数"""
    return secrets.token_urlsafe(32)

def get_current_user_from_token(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """从JWT token中获取当前用户信息"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        
        print(f"Token解码成功: user_id={user_id}, username={username}")
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="无效的令牌")
        
        # 从数据库中获取用户信息
        user = db.query(User).filter(User.id == int(user_id)).first()
        
        if user is None:
            print(f"用户不存在: user_id={user_id}")
            raise HTTPException(status_code=401, detail="用户不存在")
            
        print(f"找到用户: {user.username}")
        
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": "admin" if user.is_admin == "true" else "user",
            "permissions": ["read", "write", "admin"] if user.is_admin == "true" else ["read", "write"]
        }
    except JWTError as e:
        print(f"JWT解码失败: {e}")
        raise HTTPException(status_code=401, detail="无效的令牌")

@router.get("/github/login")
async def github_login(redirect_uri: Optional[str] = None):
    """GitHub OAuth登录"""
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="GitHub OAuth未配置")
    
    # 使用传入的redirect_uri或默认值
    callback_uri = redirect_uri or f"{REDIRECT_URI}/github"
    
    # 生成state参数用于防止CSRF攻击
    state = generate_token()
    
    # 构建GitHub OAuth授权URL（对参数进行URL编码）
    github_params = {
        "client_id": GITHUB_CLIENT_ID,
        "redirect_uri": callback_uri,
        "scope": "user:email",
        "state": state,
    }
    github_auth_url = f"https://github.com/login/oauth/authorize?{urlencode(github_params)}"
    
    return {"auth_url": github_auth_url, "state": state}

@router.get("/google/login")
async def google_login(redirect_uri: Optional[str] = None):
    """Google OAuth登录"""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth未配置")
    
    # 使用传入的redirect_uri或默认值
    callback_uri = redirect_uri or f"{REDIRECT_URI}/google"
    
    # 生成state参数用于防止CSRF攻击
    state = generate_token()
    
    # 构建Google OAuth授权URL（使用v2端点并对参数进行URL编码，避免scope中的空格导致invalid_request）
    google_params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": callback_uri,
        "scope": "openid email profile",
        "response_type": "code",
        "state": state,
        # 下面可选参数有助于获取刷新令牌并改进体验
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
    }
    google_auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(google_params)}"
    
    return {"auth_url": google_auth_url, "state": state}

@router.get("/callback/github")
async def github_callback(code: str, state: str):
    """GitHub OAuth回调处理"""
    try:
        # 交换授权码获取访问令牌
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://github.com/login/oauth/access_token",
                data={
                    "client_id": GITHUB_CLIENT_ID,
                    "client_secret": GITHUB_CLIENT_SECRET,
                    "code": code,
                },
                headers={"Accept": "application/json"}
            )
            
            token_data = token_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(status_code=400, detail="获取访问令牌失败")
            
            # 获取用户信息
            user_response = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": f"token {access_token}"}
            )
            
            user_data = user_response.json()
            
            # 获取用户邮箱
            email_response = await client.get(
                "https://api.github.com/user/emails",
                headers={"Authorization": f"token {access_token}"}
            )
            
            emails = email_response.json()
            primary_email = next((email["email"] for email in emails if email["primary"]), None)
            
            # 创建JWT令牌
            token_data = {
                "sub": str(user_data["id"]),
                "email": primary_email,
                "name": user_data["name"] or user_data["login"],
                "avatar": user_data["avatar_url"],
                "provider": "github"
            }
            
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            jwt_token = create_access_token(
                data=token_data, expires_delta=access_token_expires
            )
            
            # 重定向到前端，携带JWT令牌
            return RedirectResponse(
                url=f"http://localhost:5173/auth/success?token={jwt_token}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"GitHub登录失败: {str(e)}")

@router.get("/callback/google")
async def google_callback(code: str, state: str):
    """Google OAuth回调处理"""
    try:
        # 交换授权码获取访问令牌
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": f"{REDIRECT_URI}/google",
                }
            )
            
            token_data = token_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                raise HTTPException(status_code=400, detail="获取访问令牌失败")
            
            # 获取用户信息
            user_response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            user_data = user_response.json()
            
            # 创建JWT令牌
            token_data = {
                "sub": user_data["id"],
                "email": user_data["email"],
                "name": user_data["name"],
                "avatar": user_data["picture"],
                "provider": "google"
            }
            
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            jwt_token = create_access_token(
                data=token_data, expires_delta=access_token_expires
            )
            
            # 重定向到前端，携带JWT令牌
            return RedirectResponse(
                url=f"http://localhost:5173/auth/success?token={jwt_token}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google登录失败: {str(e)}")

@router.post("/register", response_model=LoginResponse)
async def register(user_register: UserRegister, db: Session = Depends(get_db)):
    """用户注册"""
    try:
        # 验证密码确认
        if user_register.password != user_register.confirm_password:
            raise HTTPException(status_code=400, detail="两次输入的密码不一致")
        
        # 检查用户名是否已存在
        existing_user = db.query(User).filter(
            (User.username == user_register.username) | 
            (User.email == user_register.email)
        ).first()
        
        if existing_user:
            if existing_user.username == user_register.username:
                raise HTTPException(status_code=400, detail="用户名已存在")
            if existing_user.email == user_register.email:
                raise HTTPException(status_code=400, detail="邮箱已被注册")
        
        # 创建新用户
        password_hash = bcrypt.hashpw(user_register.password.encode('utf-8'), bcrypt.gensalt())
        new_user = User(
            username=user_register.username,
            email=user_register.email,
            password_hash=password_hash.decode('utf-8'),
            full_name=user_register.username,  # 默认使用用户名作为全名
            is_active='true',
            is_admin='false'
        )
        
        # 保存到数据库
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # 创建JWT令牌
        token_data = {
            "sub": str(new_user.id),
            "username": new_user.username,
            "email": new_user.email,
            "role": "user"
        }
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, expires_delta=access_token_expires
        )
        
        # 构建用户响应
        user_response = UserResponse(
            id=new_user.id,
            username=new_user.username,
            email=new_user.email,
            role="user",
            permissions=["read", "write"],
            created_at=new_user.created_at
        )
        
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"注册失败: {str(e)}")

@router.post("/login", response_model=LoginResponse)
async def login(user_login: UserLogin, db: Session = Depends(get_db)):
    """用户名密码登录"""
    try:
        # 查找用户（支持用户名或邮箱登录）
        user = db.query(User).filter(
            (User.username == user_login.username) | 
            (User.email == user_login.username)
        ).first()
        
        # 验证用户存在
        if not user:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        # 验证密码
        if not bcrypt.checkpw(user_login.password.encode('utf-8'), user.password_hash.encode('utf-8')):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        # 更新最后登录时间
        user.last_login = datetime.utcnow()
        db.commit()
        
        # 创建JWT令牌
        token_data = {
            "sub": str(user.id),
            "username": user.username,
            "email": user.email,
            "role": "admin" if user.is_admin == "true" else "user"
        }
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, expires_delta=access_token_expires
        )
        
        # 构建用户响应
        user_response = UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role="admin" if user.is_admin == "true" else "user",
            permissions=["read", "write", "admin"] if user.is_admin == "true" else ["read", "write"],
            created_at=user.created_at
        )
        
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"登录失败: {str(e)}")

@router.post("/github/callback")
async def github_token_exchange(request: dict):
    """GitHub授权码换取token"""
    try:
        code = request.get("code")
        if not code:
            raise HTTPException(status_code=400, detail="缺少授权码")
        
        # 允许客户端传入redirect_uri，以与授权阶段保持完全一致（尤其是Electron本地回调）
        client_redirect_uri = request.get("redirect_uri")
        effective_redirect_uri = client_redirect_uri or f"{REDIRECT_URI}/github"
        
        # 交换授权码获取访问令牌
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://github.com/login/oauth/access_token",
                data={
                    "client_id": GITHUB_CLIENT_ID,
                    "client_secret": GITHUB_CLIENT_SECRET,
                    "code": code,
                },
                headers={"Accept": "application/json"}
            )
            
            token_data = token_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                # 记录错误信息，便于排查问题
                error_desc = token_data.get("error_description") or token_data.get("error") or token_response.text
                logging.warning(
                    "GitHub token exchange failed: status=%s redirect_uri=%s error=%s",
                    token_response.status_code,
                    effective_redirect_uri,
                    error_desc,
                )
                raise HTTPException(status_code=400, detail=f"获取访问令牌失败: {error_desc}")
            
            # 获取用户信息
            user_response = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": f"token {access_token}"}
            )
            
            user_data = user_response.json()
            
            # 获取用户邮箱
            email_response = await client.get(
                "https://api.github.com/user/emails",
                headers={"Authorization": f"token {access_token}"}
            )
            
            emails = email_response.json()
            primary_email = next((email["email"] for email in emails if email["primary"]), None)
            
            # 创建JWT令牌
            token_data = {
                "sub": str(user_data["id"]),
                "email": primary_email,
                "name": user_data["name"] or user_data["login"],
                "avatar": user_data["avatar_url"],
                "provider": "github"
            }
            
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            jwt_token = create_access_token(
                data=token_data, expires_delta=access_token_expires
            )
            
            return {
                "access_token": jwt_token,
                "token_type": "bearer",
                "user": {
                    "id": user_data["id"],
                    "email": primary_email,
                    "name": user_data["name"] or user_data["login"],
                    "avatar": user_data["avatar_url"],
                    "provider": "github"
                }
            }
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"GitHub登录失败: {str(e)}")

@router.post("/google/callback")
async def google_token_exchange(request: dict):
    """Google授权码换取token"""
    try:
        code = request.get("code")
        if not code:
            raise HTTPException(status_code=400, detail="缺少授权码")
        
        # 允许客户端传入redirect_uri，以与授权阶段保持完全一致（尤其是Electron本地回调 http://localhost:3000/oauth/callback/google）
        client_redirect_uri = request.get("redirect_uri")
        effective_redirect_uri = client_redirect_uri or f"{REDIRECT_URI}/google"
        
        # 交换授权码获取访问令牌
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": effective_redirect_uri,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            token_data = token_response.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                # 记录错误信息与使用的redirect_uri，便于排查redirect_uri_mismatch
                error_desc = token_data.get("error_description") or token_data.get("error") or token_response.text
                logging.warning(
                    "Google token exchange failed: status=%s redirect_uri=%s error=%s",
                    token_response.status_code,
                    effective_redirect_uri,
                    error_desc,
                )
                raise HTTPException(status_code=400, detail=f"获取访问令牌失败: {error_desc}")
            
            # 获取用户信息
            user_response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            user_data = user_response.json()
            
            # 创建JWT令牌
            token_data = {
                "sub": user_data["id"],
                "email": user_data["email"],
                "name": user_data["name"],
                "avatar": user_data["picture"],
                "provider": "google"
            }
            
            access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            jwt_token = create_access_token(
                data=token_data, expires_delta=access_token_expires
            )
            
            return {
                "access_token": jwt_token,
                "token_type": "bearer",
                "user": {
                    "id": user_data["id"],
                    "email": user_data["email"],
                    "name": user_data["name"],
                    "avatar": user_data["picture"],
                    "provider": "google"
                }
            }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google登录失败: {str(e)}")

@router.get("/verify-token")
async def verify_token(current_user: dict = Depends(get_current_user_from_token)):
    """验证JWT令牌并返回用户信息"""
    return {"valid": True, "user": current_user}

@router.get("/user")
async def get_current_user(token: str):
    """获取当前用户信息"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")