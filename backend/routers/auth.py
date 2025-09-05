from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from authlib.integrations.requests_client import OAuth2Session
from authlib.common.security import generate_token
import httpx
import os
from typing import Optional
from jose import JWTError, jwt
from datetime import datetime, timedelta
import json

router = APIRouter()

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

@router.get("/github/login")
async def github_login():
    """GitHub OAuth登录"""
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="GitHub OAuth未配置")
    
    # 生成state参数用于防止CSRF攻击
    state = generate_token()
    
    # 构建GitHub OAuth授权URL
    github_auth_url = (
        f"https://github.com/login/oauth/authorize?"
        f"client_id={GITHUB_CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}/github&"
        f"scope=user:email&"
        f"state={state}"
    )
    
    return {"auth_url": github_auth_url, "state": state}

@router.get("/google/login")
async def google_login():
    """Google OAuth登录"""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth未配置")
    
    # 生成state参数用于防止CSRF攻击
    state = generate_token()
    
    # 构建Google OAuth授权URL
    google_auth_url = (
        f"https://accounts.google.com/o/oauth2/auth?"
        f"client_id={GOOGLE_CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}/google&"
        f"scope=openid email profile&"
        f"response_type=code&"
        f"state={state}"
    )
    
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

@router.post("/verify-token")
async def verify_token(token: str):
    """验证JWT令牌"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"valid": True, "user": payload}
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")

@router.get("/user")
async def get_current_user(token: str):
    """获取当前用户信息"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")