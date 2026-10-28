"""
Google Search Console OAuth 认证路由

提供 GSC OAuth 授权流程的 API 端点。
"""
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from backend.middleware.auth_middleware import get_current_user
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

try:
    from backend.core.database import get_db
    from backend.models.db_models import User
except ImportError:
    from backend.core.database import get_db
    from models.db_models import User


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/gsc", tags=["Google Search Console"])

# ============================================================================
# OAuth 状态管理
# ============================================================================

# 简单的内存存储，生产环境应使用 Redis
_oauth_states: dict[str, dict] = {}


class GSCSite(BaseModel):
    """GSC 网站模型"""
    site_url: str
    permission_level: str


class GSCConnectionStatus(BaseModel):
    """GSC 连接状态"""
    connected: bool
    email: Optional[str] = None
    sites: list[GSCSite] = []
    default_site: Optional[str] = None


class GSCConfig(BaseModel):
    """GSC 配置"""
    credentials_path: str
    token_path: str


# ============================================================================
# 依赖项
# ============================================================================

async def get_current_user_id() -> int:
    """获取当前用户 ID（从请求上下文）"""
    # 在实际实现中，这应该从 JWT token 中解析
    # 这里简化处理，从 header 中获取
    from fastapi import Request
    # 这个函数在路由中调用时会自动注入
    return 1  # 默认用户 ID


# ============================================================================
# OAuth 授权端点
# ============================================================================

@router.get("/connect")
async def gsc_connect(
    user_id: int = Depends(get_current_user_id),
):
    """
    获取 GSC OAuth 授权 URL

    返回 OAuth 授权 URL，用户需要在浏览器中访问此 URL 进行授权。
    """
    import secrets

    # 生成状态码防止 CSRF
    state = secrets.token_urlsafe(32)

    # 存储状态
    _oauth_states[state] = {
        "user_id": user_id,
        "created_at": datetime.now().isoformat(),
    }

    # 构建授权 URL
    from google_auth_oauthlib.flow import Flow

    try:
        from backend.core.settings import get_settings
    except ImportError:
        from backend.core.settings import get_settings  # fallback
    
    try:
        settings = get_settings()
        credentials_path = getattr(settings, 'gsc_credentials_path', 'credentials.json')

        flow = Flow.from_client_secrets_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/webmasters.readonly']
        )

        # 本地重定向 URI
        redirect_uri = f"{getattr(settings, 'api_base_url', 'http://localhost:8000')}/api/v1/gsc/callback"

        flow.redirect_uri = redirect_uri

        auth_url, _ = flow.authorization_url(
            access_type='offline',
            prompt='consent',
            include_granted_scopes='true'
        )

        return {
            "success": True,
            "auth_url": auth_url,
            "state": state,
            "redirect_uri": redirect_uri,
            "message": "请在浏览器中访问 auth_url 进行授权"
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="GSC credentials 文件未找到。请先配置 Google OAuth 客户端凭证。"
        )
    except Exception as e:
        logger.error(f"GSC OAuth 连接失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/callback")
async def gsc_callback(
    code: str = Query(...),
    state: str = Query(...),
    user_id: int = Depends(get_current_user_id),
):
    """
    OAuth 回调处理

    处理 Google OAuth 授权回调，交换授权码获取访问令牌。
    """
    # 验证 state
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="无效的 OAuth 状态")

    stored_state = _oauth_states.pop(state)
    if stored_state["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="用户不匹配")

    try:
        from google_auth_oauthlib.flow import Flow
        try:
            from backend.core.settings import get_settings
        except ImportError:
            from backend.core.config import get_settings

        settings = get_settings()
        credentials_path = getattr(settings, 'gsc_credentials_path', 'credentials.json')
        redirect_uri = f"{getattr(settings, 'api_base_url', 'http://localhost:8000')}/api/v1/gsc/callback"

        flow = Flow.from_client_secrets_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/webmasters.readonly']
        )
        flow.redirect_uri = redirect_uri

        # 交换授权码
        flow.fetch_token(code=code)

        # 保存凭证
        credentials = flow.credentials
        token_path = f".gsc_token_{user_id}.json"

        import json
        import os
        os.makedirs("backend/data", exist_ok=True)

        token_data = {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes,
        }

        with open(token_path, 'w') as f:
            json.dump(token_data, f)

        # 验证连接
        from backend.services.google_search_console import init_gsc_client
        client = init_gsc_client(token_path=token_path)

        sites = await client.list_sites()

        return {
            "success": True,
            "message": "GSC 连接成功",
            "sites_count": len(sites),
            "sites": sites,
        }

    except Exception as e:
        logger.error(f"GSC OAuth 回调处理失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status", response_model=GSCConnectionStatus)
async def gsc_status(
    current_user: dict = Depends(get_current_user),
):
    """
    获取 GSC 连接状态

    检查用户是否已连接 Google Search Console。
    """
    user_id = int(current_user["id"])
    try:
        # 决策 49 串号 P0 修复：禁 init_gsc_client（写全局单例 → 污染其他用户）
        # 改 get_gsc_client_safe（按用户取凭据，未连接返回 None）
        from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if client is None:
            return GSCConnectionStatus(connected=False)

        sites = await client.list_sites()

        return GSCConnectionStatus(
            connected=True,
            sites=[GSCSite(**site) for site in sites],
            default_site=sites[0]["site_url"] if sites else None,
        )

    except Exception as e:
        logger.error(f"GSC 状态检查失败: {e}")
        return GSCConnectionStatus(connected=False)


@router.post("/disconnect")
async def gsc_disconnect(
    current_user: dict = Depends(get_current_user),
):
    """
    断开 GSC 连接

    删除保存的 OAuth 凭证。
    """
    import os
    user_id = int(current_user["id"])
    token_path = f".gsc_token_{user_id}.json"

    if os.path.exists(token_path):
        os.remove(token_path)

    return {
        "success": True,
        "message": "GSC 连接已断开"
    }


@router.get("/sites", response_model=list[GSCSite])
async def list_gsc_sites(
    current_user: dict = Depends(get_current_user),
):
    """
    列出 GSC 中的网站

    返回用户在 Google Search Console 中验证的所有网站。
    """
    user_id = int(current_user["id"])
    # 未连接（无该用户 token）→ 返回 [] 而非 500（决策 49 口径）
    import os
    if not os.path.exists(f".gsc_token_{user_id}.json"):
        return []

    try:
        # 决策 49 串号 P0 修复：get_gsc_client() 读全局默认凭据 → 改
        # get_gsc_client_for_user（按用户取凭据，全仓既有正确范式供调用）
        from backend.services.google_search_console import get_gsc_client_for_user

        client = get_gsc_client_for_user(user_id)

        sites = await client.list_sites()

        return [GSCSite(**site) for site in sites]

    except Exception as e:
        logger.error(f"列出 GSC 网站失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_gsc_connection(
    current_user: dict = Depends(get_current_user),
):
    """
    测试 GSC 连接

    验证 GSC API 连接是否正常工作。
    """
    user_id = int(current_user["id"])
    # 未连接（无该用户 token）→ 返回未连接信息（决策 49 口径：不因全局凭据误判）
    import os
    if not os.path.exists(f".gsc_token_{user_id}.json"):
        return {
            "success": False,
            "message": "GSC 未连接",
            "site_count": 0,
        }

    try:
        # 决策 49 串号 P0 修复：get_gsc_client() 读全局默认凭据 → 改
        # get_gsc_client_for_user（按用户取凭据，与 sites/status 同批）
        from backend.services.google_search_console import get_gsc_client_for_user

        client = get_gsc_client_for_user(user_id)

        # 尝试列出网站
        sites = await client.list_sites()

        if sites:
            # 获取一个网站的数据验证权限
            site_url = sites[0]["site_url"]
            from datetime import datetime, timedelta

            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

            data = await client.get_searchanalytics(
                site_url=site_url,
                start_date=start_date,
                end_date=end_date,
                dimensions=['date'],
                row_limit=10
            )

            return {
                "success": True,
                "message": "GSC 连接正常",
                "site_count": len(sites),
                "test_data_rows": len(data),
            }
        else:
            return {
                "success": True,
                "message": "已连接但没有验证的网站",
                "site_count": 0,
            }

    except Exception as e:
        logger.error(f"GSC 连接测试失败: {e}")
        return {
            "success": False,
            "error": str(e),
        }
