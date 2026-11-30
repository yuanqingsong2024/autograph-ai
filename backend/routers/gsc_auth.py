"""
Google Search Console OAuth 认证路由

提供 GSC OAuth 授权流程的 API 端点。
"""
import logging
import json
import os
import time
import hashlib
import hmac as hmac_mod
from typing import Optional
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Response, Request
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
# OAuth 状态管理（契约 b7f0d48e 候选甲：Redis + TTL + 原子消费 + 降级）
# ============================================================================

# Redis 优先（key=gsc:oauth:state:{state}，value={user_id, issued_at}，TTL=10min）
# Redis 不可用 → fail-open 进程内存（同 quota_engine 语义）＋ 显著缩短 TTL ＋ 明确日志
_oauth_states: dict[str, dict] = {}  # 降级专用：进程内存
_OAUTH_STATE_TTL_SECONDS = 600  # Redis TTL：10 分钟（契约 §2.1⑧）
_OAUTH_STATE_MEMORY_TTL_SECONDS = 60  # 降级：进程内存 TTL 显著缩短（10min → 60s）


def _state_redis_key(state: str) -> str:
    return f"gsc:oauth:state:{state}"


def _extract_code_verifier(flow) -> Optional[str]:
    """取出 Flow 上的 PKCE code_verifier（⛔ 不写日志、不回显、不进异常消息）。

    google_auth_oauthlib 1.5.0 在 `Flow.authorization_url()` 内生成 128 字符
    verifier 并挂到 `flow.code_verifier`（flow.py:244-257）。测试替身可能给出
    非字符串对象，一律视为「无」，交由 `_assert_pkce_verifier_consistent` 判定。
    """
    verifier = getattr(flow, "code_verifier", None)
    return verifier if isinstance(verifier, str) and verifier else None


def _assert_pkce_verifier_consistent(auth_url: str, code_verifier: Optional[str]) -> None:
    """fail-closed：授权 URL 声明了 `code_challenge` 就必然要拿到 verifier。

    二者不一致（库行为变化 / 误关 PKCE / verifier 生成被绕过）⇒ 立刻拒绝发起
    授权。否则用户走完 Google 授权后 token 交换必然 `invalid_grant`——把故障
    提前到 /connect 并显式报错，⛔ 不静默放行一个注定失败的授权链。
    """
    params = parse_qs(urlparse(auth_url).query)
    if params.get("code_challenge") and not code_verifier:
        raise RuntimeError(
            "GSC PKCE 不一致：授权 URL 含 code_challenge 但 Flow 未生成 code_verifier"
        )


async def _store_oauth_state(
    state: str, user_id: int, code_verifier: Optional[str] = None
) -> None:
    """写入 OAuth state：Redis 优先；不可用 → fail-open 进程内存降级

    GSC-PKCE-01：PKCE `code_verifier` 与 state **同生命周期**落库——
    同 payload、同 TTL、同原子消费。回调时随 payload 一并原子取出，
    交给 `Flow(..., code_verifier=...)`；否则授权 URL 已声明
    `code_challenge`(S256) 但 token 交换不带 `code_verifier` ⇒ Google 拒
    （`invalid_grant`）。verifier 是短生命周期秘密：⛔ 不写日志、不回显。
    """
    payload = {"user_id": user_id, "issued_at": time.time()}
    if code_verifier:
        payload["code_verifier"] = code_verifier
    try:
        from backend.core.redis_config import get_redis
        r = await get_redis()
        await r.setex(_state_redis_key(state), _OAUTH_STATE_TTL_SECONDS, json.dumps(payload))
        return
    except Exception as e:
        logger.warning(f"GSC OAuth: Redis 不可用，降级进程内存存储（TTL 缩短至 {_OAUTH_STATE_MEMORY_TTL_SECONDS}s）: {e}")
    _oauth_states[state] = payload


_CONSUME_OAUTH_STATE_LUA = """
local v = redis.call('GET', KEYS[1])
if v then redis.call('DEL', KEYS[1]) end
return v
"""


async def _consume_oauth_state(state: str) -> Optional[dict]:
    """原子消费 OAuth state（Redis Lua GET+DEL 一次性，防重放）；Redis 不可用 → 内存降级"""
    try:
        from backend.core.redis_config import get_redis
        r = await get_redis()
        # Redis 服务端版本未知，使用 Lua 保证 GET+DEL 在 Redis 内原子执行；
        # 不使用应用层 GET 后 DEL，避免并发 callback 在两命令间窗口内双成功。
        raw = await r.eval(_CONSUME_OAUTH_STATE_LUA, 1, _state_redis_key(state))
        if raw is None:
            return None
        payload = json.loads(raw)
        if time.time() - float(payload["issued_at"]) > _OAUTH_STATE_TTL_SECONDS:
            return None
        return payload
    except Exception as e:
        logger.warning(f"GSC OAuth: Redis 不可用，降级进程内存消费: {e}")
    payload = _oauth_states.pop(state, None)
    if payload is None:
        return None
    if time.time() - float(payload["issued_at"]) > _OAUTH_STATE_MEMORY_TTL_SECONDS:
        return None
    return payload


# ============================================================================
# A 层：state 绑定浏览器会话（§233 契约 3.5.1，HMAC(server_secret, state)）
# ============================================================================
#
# A 层口径登记（契约 §3.5.6「三处同步登记」之代码注释，2026-10-30）：
# 1. 绑定值 = HMAC(server_secret, state)——⛔ 不得用 SHA256(state)（state 的
#    确定性函数，攻击者持 state 即可自算 ⇒ A 层恒成立失效）。
# 2. gsc_state_hmac_secret 缺失 ⇒ _gsc_state_fingerprint 抛 RuntimeError
#    （fail-closed，⛔ 禁硬编码进仓库、⛔ 禁进前端 bundle；生产经环境变量注入）。
# 3. cookie 通道未就绪 ⇒ ⛔ 禁止 A 层上线（§3.5.6），不得以「跳过 A 层校验」
#    作降级实现；当前 A 层已闭合（编排方 2026-10-29 终核通过），本注释为
#    口径记录，供后来者评估改动时知悉。

def _gsc_settings():
    """获取设置（统一入口）"""
    try:
        from backend.core.settings import get_settings
        return get_settings()
    except ImportError:
        from backend.core.settings import get_settings
        return get_settings()


def _resolve_credentials_path(settings=None) -> str:
    """解析 GSC OAuth 客户端凭据文件路径（只做路径解析，不校验存在性）。

    ⛔ 过去用 getattr(settings, 'gsc_credentials_path', 'credentials.json')，
    但该字段【从未在 Settings 里声明】⇒ extra="ignore" 下环境变量被静默丢弃、
    getattr 恒回落相对路径 "credentials.json"（相对进程 cwd /app）。
    后果：凭据文件放哪都找不到；且 FileNotFoundError 被上层 except Exception
    吞成通用 500「GSC 连接配置失败」，运维看不出是【文件路径】问题。

    现在：
      1. 字段已在 Settings 显式声明（settings.py）；
      2. 路径做 expanduser，~ 展开到容器内 HOME（/home/autograph）。

    ⛔ 本函数【不】校验文件是否存在：
      - 存在性校验属于调用点职责（谁真正要读文件谁负责），
        否则单元测试里 mock 掉 Flow.from_client_secrets_file 的场景会被误伤
        （测试故意不提供真实凭据文件）。
      - 真正的读取方 Flow.from_client_secrets_file 自身会抛 FileNotFoundError，
        上层已有 except FileNotFoundError 分支能转成明确中文提示。
    """
    s = settings or _gsc_settings()
    raw = (getattr(s, "gsc_credentials_path", "") or "").strip()
    if not raw:
        raw = "~/.autograph/gsc_credentials.json"
    return os.path.abspath(os.path.expanduser(raw))


def _assert_credentials_file_exists(path: str) -> None:
    """断言凭据文件存在，不存在时抛 FileNotFoundError（附可操作提示）。

    与 _resolve_credentials_path 分开：路径解析是纯函数（便于测试与复用），
    存在性校验只在真正需要读文件前调用。
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"GSC OAuth 客户端凭据文件不存在：{path}（请把 Google Cloud Console "
            f"下载的 client_secret JSON 放到该路径，或设置 GSC_CREDENTIALS_PATH）"
        )


def _resolve_api_base(settings=None) -> str:
    """解析对外 API 基址（契约 3.5.1：redirect_uri 与 cookie Secure 共用）。

    ⛔ 不用 request.url.scheme 判 Secure：Railway/Vercel 终止 TLS 后转发，
    FastAPI 看到的可能是 http ⇒ 生产会误判 Secure=False。用 api_base_url
    （真实对外基址）的 scheme 才可靠。字段由部署环境注入。
    返回带 scheme 的基址（尾部无 /）。

    fail-closed（契约 3.5.1 + 0b85a0bd + 8474f326 实拍证伪）：
    必须**显式区分**「合法 http/https」与「缺失/非法」——⛔ 不能只靠
    `urlparse("").scheme == "https"` 判 False（空串/非法 scheme 会零报错
    静默回落 ⇒ 生产 cookie 不带 Secure ⇒ 可被中间人读取 + redirect_uri
    变成无 host 的 `/api/v1/gsc/callback` ⇒ Google 拒绝）。缺失/非法
    ⇒ 抛 ValueError（禁止启用 A 层）；dev/testing 本地 http(://localhost)
    是合法值 ⇒ 返回 localhost 回退（Secure=False 正确）。
    """
    s = settings or _gsc_settings()
    base = (getattr(s, "api_base_url", "") or "").strip().rstrip("/")
    if base:
        # 校验 scheme 合法性（fail-closed：非 http/https 一律拒绝）
        scheme = (urlparse(base).scheme or "").lower()
        if scheme not in ("http", "https"):
            raise ValueError(f"api_base_url scheme 非法: {scheme!r}（GSC A 层 fail-closed）")
        return base
    if getattr(s, "is_production", False):
        raise ValueError("api_base_url 未配置（GSC A 层 fail-closed：禁止静默回落 localhost）")
    return "http://localhost:8000"  # dev/testing 本地回退：Secure=False 正确


# ============================================================================
# 配置就绪自检（GSC-CONFIG-01）：路径/解析口径一律复用上面的既有函数
# ============================================================================

# GSC A 层 HMAC 密钥最短长度。与部署门禁同口径（scripts/p1a_deploy_preflight_check.py
# `_MIN_SECRET_LEN = 32` ← DEPLOY.md `secrets.token_urlsafe(32)`），⛔ 不另立数字。
_GSC_HMAC_SECRET_MIN_LEN = 32

_HTTP_BASE_SCHEMES = ("http", "https")


def _parse_http_base(raw: str) -> Optional[str]:
    """把「显式声明的对外基址」规范化（去空白/尾斜杠），非法返回 None。

    只接受 http/https + 必须有 netloc——与 `_resolve_api_base` 同口径。

    ⛔ 额外拒绝 query / fragment / userinfo（`user:pass@host`）：
      1. 落点由 `f"{base}/settings?tab=gsc"` 拼接，基址自带 query/fragment
         必然拼出畸形 URL（`https://x/?a=b/settings?tab=gsc`）；
      2. 这类值多半是误粘贴（把带 token 的回调地址贴进了基址），
         而原因字符串会进日志 ⇒ 放行即等于把 secret 写进日志。
      判定为非法后由调用方 fail-loud 并安全回退，且不回显原始值。
    """
    value = (raw or "").strip().rstrip("/")
    if not value:
        return None
    parsed = urlparse(value)
    if (parsed.scheme or "").lower() not in _HTTP_BASE_SCHEMES:
        return None
    if not parsed.netloc:
        return None
    if parsed.query or parsed.fragment or parsed.username or parsed.password:
        return None
    return value


def _resolve_frontend_landing(
    settings=None, api_base: Optional[str] = None
) -> tuple[str, int, str]:
    """决定 OAuth 成功后 302 的前端落点，返回 (落点基址, 日志级别, 原因)。

    ★ 为什么按「是否显式声明」分层，而不是按 host 是否等于 API 域判死：

    1. `gsc_frontend_base`（env `GSC_FRONTEND_BASE`）是**运维对前端基址的显式声明**。
       一旦显式设置且合法，「该域是否承载前端」就不再是代码能/该推断的问题，
       代码按声明执行即可：同域部署（同一 nginx 同时挂前端与 API）与分离部署
       （Vercel 前端域）都是合法拓扑 ⇒ 两者都只记 info。
       ⛔ 不得因为「与 API 同 host」就报 error：编排方 2026-11-30 线上实测
       `https://geoautograph.top/settings?tab=gsc` 在同域部署下可达；
       历史脚本 p1a_deploy_expectation_check.py 的「同 host 必红」是**分离部署
       假设**下的部署门禁口径，不应反向决定运行时代码的日志级别。
    2. 未声明 ⇒ 代码只能回退 api_base_url，且**无法判断该域是否承载前端**
       （分离部署会 404、同域部署恰好可用）⇒ 分不清时 fail-loud（error），
       要求部署侧显式声明（同域部署也请显式写成 API 基址，声明即消音）。
    3. 声明了但非法（非 http/https / 无 netloc）⇒ error，并安全回退 API 基址
       ——⛔ 不把用户 302 到畸形地址，也⛔ 不回显畸形值原文（可能是误粘贴的 secret）。
    """
    s = settings or _gsc_settings()
    base = api_base or _resolve_api_base(s)
    declared_raw = (getattr(s, "gsc_frontend_base", "") or "").strip()

    if not declared_raw:
        return base, logging.ERROR, (
            f"GSC_FRONTEND_BASE 未声明：OAuth 302 将落到 API 域 {base}；"
            "代码无法判断该域是否同时承载前端（分离部署会 404）⇒ 请部署侧显式声明"
            "前端基址（同域部署也请显式写成 API 基址，声明后不再告警）"
        )

    declared = _parse_http_base(declared_raw)
    if declared is None:
        scheme = (urlparse(declared_raw).scheme or "").lower()
        return base, logging.ERROR, (
            f"GSC_FRONTEND_BASE 非法：scheme={scheme!r}（仅接受 http/https 绝对基址），"
            f"已回退 API 域 {base}（⛔ 实际值不回显）"
        )

    fe_host = (urlparse(declared).netloc or "").lower()
    api_host = (urlparse(base).netloc or "").lower()
    if fe_host == api_host:
        return declared, logging.INFO, (
            f"GSC_FRONTEND_BASE 显式声明为同域部署（host={fe_host}），302 落点 {declared}"
        )
    return declared, logging.INFO, (
        f"GSC_FRONTEND_BASE 显式声明为分离部署（前端 host={fe_host}），302 落点 {declared}"
    )


def _credentials_file_ready(path: str) -> bool:
    """凭据文件是否**存在且可被解析为可用的 OAuth 客户端配置**。

    判定标准对齐 `Flow.from_client_secrets_file` 的真实要求：合法 JSON 字典，
    含 `installed` 或 `web` 段，且该段里 client_id / client_secret 均非空字符串。
    ——只判「文件存在」不够：解析失败/结构不对时 /connect 仍会失败，
    前端会看到「已配置」却点不动，正是本卡要消除的误导。

    ⛔ 本函数只返回布尔：
      · 不返回、不记录文件内容、client_id、client_secret（连长度都不记）；
      · 不抛异常（凭据缺失/损坏是**正常状态**，调用方据此返回 200 + false）。
    """
    try:
        if not path or not os.path.isfile(path):
            return False
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError, UnicodeDecodeError):
        # ValueError 覆盖 json.JSONDecodeError（其子类）
        return False

    if not isinstance(data, dict):
        return False
    section = data.get("installed") or data.get("web")
    if not isinstance(section, dict):
        return False
    client_id = section.get("client_id")
    client_secret = section.get("client_secret")
    return bool(
        isinstance(client_id, str)
        and client_id.strip()
        and isinstance(client_secret, str)
        and client_secret.strip()
    )


def _display_path_for_status(path: str) -> str:
    """把凭据路径压成**可对外展示**的形式（⛔ 不泄露宿主机用户名/目录结构）。

    规则：位于用户 HOME 之下 ⇒ 折叠成 `~/<相对路径>`；其余绝对路径 ⇒ 只留文件名
    （外层目录属于宿主/容器的私有布局）。空路径 ⇒ 空串。

    为什么仍要返回路径：这是运维唯一能确认「读的是哪个文件」的信息，
    折叠后 `~/.autograph/gsc_credentials.json` 已足够定位，且不含用户名。
    """
    if not path:
        return ""
    home = os.path.expanduser("~")
    if home and home not in ("/", os.sep) and (
        path == home or path.startswith(home + os.sep)
    ):
        rel = os.path.relpath(path, home)
        return "~" if rel == "." else f"~/{rel}"
    return os.path.basename(path)


def _gsc_state_fingerprint(state: str, settings=None) -> str:
    """A 层绑定值：HMAC(server_secret, state)（⛔ 不得用 SHA256(state)）。

    铁律：绑定值必须满足「state 泄露 ⇒ 绑定值仍保密」——SHA256(state) 是
    state 的确定性函数，攻击者持 state 即可自算 ⇒ A 层恒成立失效（§233
    追加缺陷 A 实锤）。HMAC 含服务器秘密，攻击者无秘密无法推导。
    """
    s = settings or _gsc_settings()
    secret = getattr(s, "gsc_state_hmac_secret", "") or ""
    if not secret:
        raise RuntimeError("GSC A 层未配置 gsc_state_hmac_secret（禁硬编码，生产环境变量注入）")
    return hmac_mod.new(secret.encode("utf-8"), state.encode("utf-8"), hashlib.sha256).hexdigest()


def _gsc_cookie_secure(settings=None) -> bool:
    """cookie Secure 取值（契约 3.5.1）：api_base_url/redirect_uri 的 scheme == https。

    ⛔ 不要照字面取 request.url.scheme（反代后可能恒 http ⇒ 生产漏 Secure）。
    生产 Railway 绝对地址 = https ⇒ True；本地 http://localhost ⇒ False。
    """
    s = settings or _gsc_settings()
    base = _resolve_api_base(s)
    return urlparse(base).scheme == "https"


def _set_state_cookie(response: Response, state: str, settings=None) -> None:
    """/connect 种 A 层 cookie（契约 3.5.1 属性）：
    gsc_state_fp = HMAC(server_secret, state)；HttpOnly=True；SameSite=Lax；
    Secure=(api_base_url scheme==https)；Path=/api/v1/gsc；Max-Age=600。
    """
    s = settings or _gsc_settings()
    fp = _gsc_state_fingerprint(state, s)
    response.set_cookie(
        key="gsc_state_fp",
        value=fp,
        httponly=True,
        samesite="lax",
        secure=_gsc_cookie_secure(s),
        path="/api/v1/gsc",
        max_age=600,
    )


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
    """GSC 配置（历史遗留模型：从未被任何端点使用，保留避免误改既有符号）。

    ⚠️ 对外配置状态请用 `GSCConfigStatus`（含就绪布尔，且不返回 token 路径）。
    """
    credentials_path: str
    token_path: str


class GSCConfigStatus(BaseModel):
    """GSC 配置就绪状态（GSC-CONFIG-01，只读、⛔ 不含任何敏感值）。

    用途：让前端区分「后端没配 Google OAuth 凭据」与「用户还没授权 Google 账号」——
    前者是本对象里的 credentials_configured=False，后者是 /status 的 connected=False。

    字段语义：
      · credentials_configured：凭据文件存在**且可解析**为可用 OAuth 客户端配置
        （installed/web 段 + client_id + client_secret 非空）。
      · credentials_path：**脱敏后的**可展示路径（HOME 折叠为 `~`；其余只留文件名）。
        ⛔ 不含文件内容、client_id、client_secret，也不含宿主机用户名/目录结构。
      · state_hmac_configured：gsc_state_hmac_secret 非空且长度 ≥ 32（A 层可用）。
      · api_base_configured：api_base_url 可解析（非法/生产缺失 ⇒ False，⛔ 不 500）。
    """
    credentials_configured: bool
    credentials_path: str
    state_hmac_configured: bool
    api_base_configured: bool


# ============================================================================
# OAuth 授权端点
# ============================================================================

# §230 读-G P0 修复：删除假依赖 get_current_user_id（恒返 1 ⇒ 匿名可写
# .gsc_token_1.json、state 校验形同虚设）。身份改由真实鉴权/state 提供：
#   - /connect 挂 Depends(get_current_user)（真实 user_id 存 state）
#   - /callback 不挂强制鉴权（OAuth 回调由浏览器跳转，无 Authorization 头），
#     身份【只来自 state】（PM 决策 50 裁 4）

@router.get("/config", response_model=GSCConfigStatus)
async def gsc_config_status(
    current_user: dict = Depends(get_current_user),
):
    """GSC 配置就绪状态（只读）。

    与 `/status` 同级的「登录即可读」端点：**不要求用户已授权 GSC**
    （授权状态由 /status 回答，问题域不同）。

    契约要点（GSC-CONFIG-01）：
      · 凭据缺失/损坏是**正常状态** ⇒ 200 + credentials_configured=false，
        ⛔ 绝不 500（旧 /connect 在缺凭据时 500，前端因此无法区分两类未就绪）。
      · ⛔ 不返回任何敏感值：client_secret / client_id / token 内容 / HMAC 密钥
        的值一律不出现在响应体与日志里；路径做 HOME 折叠后展示。
      · 路径解析复用 `_resolve_credentials_path`（唯一口径，⛔ 不另写拼接）。
    """
    settings = _gsc_settings()
    credentials_configured = False
    credentials_path_display = ""
    state_hmac_configured = False
    api_base_configured = False

    try:
        # 唯一路径口径：_resolve_credentials_path（内部负责 ~ 展开与仓库外默认路径）
        credentials_path = _resolve_credentials_path(settings)
        credentials_configured = _credentials_file_ready(credentials_path)
        credentials_path_display = _display_path_for_status(credentials_path)

        secret = getattr(settings, "gsc_state_hmac_secret", "") or ""
        state_hmac_configured = len(secret.strip()) >= _GSC_HMAC_SECRET_MIN_LEN

        try:
            _resolve_api_base(settings)
            api_base_configured = True
        except (ValueError, RuntimeError):
            # 缺失/非法 ⇒ fail-closed 返回 false（⛔ 不 500：这是「未配置」不是「故障」）
            api_base_configured = False
    except HTTPException:
        # 显式 HTTP 语义（401/403/…）必须向上冒泡：兜底只负责「自检自身出错」，
        # ⛔ 不得把显式状态码吞成 200，否则调用方无法区分「未配置」与「鉴权/故障」。
        raise
    except Exception as exc:  # pragma: no cover - 兜底：状态自检永不 500
        # 只记异常类型，⛔ 不记异常消息（可能携带路径/配置值）
        logger.warning("GSC 配置状态自检异常（%s），按未就绪返回", type(exc).__name__)
        return GSCConfigStatus(
            credentials_configured=False,
            credentials_path="",
            state_hmac_configured=False,
            api_base_configured=False,
        )

    return GSCConfigStatus(
        credentials_configured=credentials_configured,
        credentials_path=credentials_path_display,
        state_hmac_configured=state_hmac_configured,
        api_base_configured=api_base_configured,
    )


@router.get("/connect")
async def gsc_connect(
    current_user: dict = Depends(get_current_user),
    response: Response = None,
):
    """
    获取 GSC OAuth 授权 URL

    返回 OAuth 授权 URL，用户需要在浏览器中访问此 URL 进行授权。
    §233 A 层：种 gsc_state_fp = HMAC(secret, state) cookie 绑定浏览器会话。
    """
    import secrets

    user_id = int(current_user["id"])

    # 生成状态码防止 CSRF
    state = secrets.token_urlsafe(32)

    # GSC-PKCE-01：state 的落库延后到拿到 PKCE code_verifier 之后（见下方
    # authorization_url 之后的一次写入）——verifier 只在 authorization_url() 内
    # 生成，早写会把「无 verifier 的 state」落库、回调必然 invalid_grant。
    # 仍然只写一次（同 payload 同 TTL），保持 B 层原子消费语义不变。

    # §233 A 层：种浏览器会话绑定 cookie（HMAC；HttpOnly/SameSite=Lax/
    # Secure=api_base_url scheme/Path=/api/v1/gsc/Max-Age=600）
    settings = _gsc_settings()
    try:
        _base = _resolve_api_base(settings)
    except (ValueError, RuntimeError) as exc:
        # 生产 api_base_url 缺失/非法：fail-closed，禁止 A 层（⛔ 不静默回落 localhost）
        raise HTTPException(status_code=500, detail=f"GSC OAuth 配置错误：{exc}")
    try:
        _set_state_cookie(response, state, settings)
    except (ValueError, RuntimeError) as exc:
        # gsc_state_hmac_secret 缺失 / api_base_url 非法：fail-closed
        raise HTTPException(
            status_code=500,
            detail=f"GSC OAuth 配置错误：{exc}",
            headers={"Referrer-Policy": "no-referrer"},
        )

    # 构建授权 URL
    from google_auth_oauthlib.flow import Flow

    try:
        from backend.core.settings import get_settings
    except ImportError:
        from backend.core.settings import get_settings  # fallback
    
    try:
        settings = get_settings()
        credentials_path = _resolve_credentials_path(settings)

        flow = Flow.from_client_secrets_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/webmasters.readonly']
        )

        # 重定向 URI（契约 3.5.1：api_base_url 显式字段，与 cookie Secure 共用；
        # ⛔ 不得用未声明的 getattr 回落 localhost——extra=ignore 会静默丢环境变量）
        base = _resolve_api_base(settings)
        redirect_uri = f"{base}/api/v1/gsc/callback"

        flow.redirect_uri = redirect_uri

        # ⛔ GSC-STATE-01 缺陷修复：必须显式传 state=state。
        #
        # 不传 state 时，google_auth_oauthlib 会把这个 kwargs 原样透传给
        # requests_oauthlib.OAuth2Session.authorization_url(url, state=None, **kwargs)，
        # 而那行 `state = state or self.new_state()`（oauth2_session.py:183）会
        # 自己造一个全新的随机 state 塞进授权 URL。于是 URL 里是库自造的 state、
        # Redis 里是我们生成的 state、gsc_state_fp cookie 里是
        # HMAC(secret, 我们生成的 state) —— 三者互不相干：
        #   · 回调带回库自造的 state ⇒ 算出的 HMAC ≠ cookie ⇒ A 层 400
        #   · 即使绕过 A 层，Redis 也只有我们的 state ⇒ B 层 400
        # 整条授权链对任何用户都必然失败（编排方线上实测 SAME: False）。
        # 显式传入后：URL 的 state == 本函数 state 变量 == Redis key
        # gsc:oauth:state:{state} == _set_state_cookie 里 HMAC 的输入，完全一致。
        #
        # A-4 结论（state 与 PKCE code_verifier 不冲突，实测确认）：
        #   google_auth_oauthlib/flow.py:244-257 在调用 session 之前【独立】生成
        #   code_verifier 并算出 code_challenge（S256），塞进 kwargs；state 直到
        #   flow.py:258 才作为 **kwargs 的一项透传下去，二者在库内是两条互不影响
        #   的路径（oauth2_session.py:183 处理 state，184-190 处理 PKCE）。
        #   实测：显式传 state 后 URL 仍带 code_challenge_method=S256 与
        #   正确的 code_challenge，state 也等于传入值。
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            prompt='consent',
            include_granted_scopes='true',
            state=state,
        )

        # ⛔ GSC-PKCE-01 缺陷修复：code_verifier 必须与 state 同生命周期落库。
        #
        # PKCE 在这里才真正生成：authorization_url() 内 flow.py:244-257 造出
        # 128 字符 code_verifier 并算出 code_challenge(S256) 塞进授权 URL。
        # 回调端是**全新 Flow**（HTTP 无状态），它的 code_verifier 恒为 None ⇒
        # flow.py:288 kwargs.setdefault("code_verifier", None) ⇒ oauthlib 请求体
        # 不含该参数 ⇒ 授权 URL 声明了 code_challenge 却不带 verifier，
        # Google 以 invalid_grant 拒绝（实测：请求体只有 code/grant_type/redirect_uri）。
        # 因此：拿到 verifier 后【一次】写入 state payload（Redis / 内存降级同源），
        # 回调 B 层原子消费时随 payload 一并取出再传给新 Flow。
        code_verifier = _extract_code_verifier(flow)
        _assert_pkce_verifier_consistent(auth_url, code_verifier)
        await _store_oauth_state(state, user_id, code_verifier)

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
        # §233 泄露缓解①：500 不回显内部异常（防异常消息携带 URL/state 回显）
        raise HTTPException(status_code=500, detail="GSC 连接配置失败，请联系管理员检查服务器日志")


@router.get("/callback")
async def gsc_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(...),
):
    """
    OAuth 回调处理

    处理 Google OAuth 授权回调，交换授权码获取访问令牌。
    §230 读-G P0：身份来自 state（PM 决策 50 裁 4），不再与请求头假依赖比对。
    §233 A 层：先校验 gsc_state_fp cookie == HMAC(secret, state)（会话绑定），
    再 B 层原子消费；任一不过 ⇒ 400（绝不静默 success）。
    """
    # ══ A 层：state 绑定浏览器会话（先 A 后 B，契约 3.5.2）══
    settings = _gsc_settings()
    got_fp = request.cookies.get("gsc_state_fp")
    expect_fp = None
    try:
        _base = _resolve_api_base(settings)
        expect_fp = _gsc_state_fingerprint(state, settings)
    except (ValueError, RuntimeError):
        # api_base_url / hmac secret 配置缺失或非法：fail-closed → 400（⛔ 不静默 success）
        expect_fp = None
    # 任一缺失/不符（含 SHA256(state) 伪造、改字符、跨 state 挪用）→ 400
    if got_fp is None or expect_fp is None or not hmac_mod.compare_digest(got_fp, expect_fp):
        # §233 泄露缓解②：400 响应同样带 Referrer-Policy（防 Referer 携带 state）
        raise HTTPException(
            status_code=400,
            detail="无效的 OAuth 状态",
            headers={"Referrer-Policy": "no-referrer"},
        )

    # ══ B 层：state 原子消费（防重放；Redis Lua / 降级内存）══
    stored_state = await _consume_oauth_state(state)
    if stored_state is None:
        raise HTTPException(
            status_code=400,
            detail="无效的 OAuth 状态",
            headers={"Referrer-Policy": "no-referrer"},
        )

    user_id = int(stored_state["user_id"])
    # GSC-PKCE-01：verifier 与 state 同 payload 原子取出（⛔ 不二次读取，
    # 避免重放窗口；⛔ 不写日志）。缺失时保持 None（等价旧行为，不静默改用其它值）。
    _stored_verifier = stored_state.get("code_verifier")
    stored_code_verifier: Optional[str] = (
        _stored_verifier if isinstance(_stored_verifier, str) and _stored_verifier else None
    )

    try:
        from google_auth_oauthlib.flow import Flow
        try:
            from backend.core.settings import get_settings
        except ImportError:
            from backend.core.config import get_settings

        settings = get_settings()
        credentials_path = _resolve_credentials_path(settings)
        base = _resolve_api_base(settings)
        redirect_uri = f"{base}/api/v1/gsc/callback"

        # GSC-PKCE-01：把 /connect 时生成的 code_verifier 交给新 Flow。
        # 不传 ⇒ fetch_token 请求体不含 code_verifier ⇒ Google invalid_grant
        # （授权 URL 已声明 code_challenge=S256，PKCE 已在生效，verifier 必须回传）。
        flow = Flow.from_client_secrets_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/webmasters.readonly'],
            code_verifier=stored_code_verifier,
        )
        flow.redirect_uri = redirect_uri

        # 交换授权码
        flow.fetch_token(code=code)

        # 保存凭证（GSC-TOKEN-SEC-01）：加密落盘 + 文件 0600，
        # ⛔ 明文 refresh_token / client_secret 不再落盘（client_secret 由服务器端
        # 凭据文件在读取时注入，不再逐用户重复存一份）。
        from backend.services.google_search_console import save_gsc_user_credentials

        credentials = flow.credentials
        save_gsc_user_credentials(user_id, credentials)

        # 验证连接（§230 读-G P0：禁 init_gsc_client 写全局单例 →
        # 改 get_gsc_client_for_user 纯新建 per-user，不碰 _gsc_client 单例）
        from backend.services.google_search_console import get_gsc_client_for_user
        client = get_gsc_client_for_user(user_id)

        sites = await client.list_sites()

        # §233 泄露缓解②/③：成功后 302 到干净前端 URL（不带 code/state；
        # 编排方 09:44 裁定落点 = /settings?tab=gsc）+ Referrer-Policy 防下游 Referer)
        base = _resolve_api_base(settings)
        # GSC-CONFIG-01：落点与告警级别由「GSC_FRONTEND_BASE 是否显式声明」决定
        # （显式合法 ⇒ info；未声明/非法 ⇒ error + 安全回退 API 域）。
        # ⛔ 不再用「frontend_base == base 且 os.getenv 为空」判死：同域部署（同一
        # nginx 同时承载前端与 API）是合法拓扑，线上实测该落点可达，历史 error 属误报噪音。
        frontend_base, log_level, landing_reason = _resolve_frontend_landing(settings, base)
        if log_level >= logging.ERROR:
            logger.error("GSC OAuth 302 前端落点告警：%s", landing_reason)
        else:
            logger.info("GSC OAuth 302 前端落点：%s", landing_reason)
        landing = f"{frontend_base}/settings?tab=gsc"
        response = RedirectResponse(url=landing, status_code=302)
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    except Exception as e:
        logger.error(f"GSC OAuth 回调处理失败: {e}")
        # §233 泄露缓解①：500 不回显内部异常（防异常消息携带 URL/state/code 回显）
        raise HTTPException(
            status_code=500,
            detail="GSC OAuth 回调处理失败",
            headers={"Referrer-Policy": "no-referrer"},
        )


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
    from backend.services.google_search_console import resolve_gsc_token_path
    token_path = resolve_gsc_token_path(user_id)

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

    try:
        # 决策 49 串号 P0：get_gsc_client_safe 按用户取凭据 + 未连接返回 None
        # （禁 get_gsc_client() 全局默认凭据；与 /status 完全同构）
        # 未连接 → 干净空列表（⛔ 不是 500）
        from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if client is None:
            return []

        sites = await client.list_sites()

        return [GSCSite(**site) for site in sites]

    except Exception as e:
        logger.error(f"列出 GSC 网站失败: {e}")
        # §233 泄露缓解①：500 不回显内部异常（防异常消息携带 URL/state 回显）
        raise HTTPException(status_code=500, detail="获取 GSC 网站列表失败，请稍后重试")


@router.post("/test")
async def test_gsc_connection(
    current_user: dict = Depends(get_current_user),
):
    """
    测试 GSC 连接

    验证 GSC API 连接是否正常工作。
    """
    user_id = int(current_user["id"])

    try:
        # 决策 49 串号 P0：get_gsc_client_safe 按用户取凭据 + 未连接返回 None
        # （禁 get_gsc_client() 全局默认凭据；与 /sites、/status 同构）
        # 未连接 → 未连接信息（⛔ 不测全局凭据、不 500）
        from backend.services.google_search_console import get_gsc_client_safe

        client = get_gsc_client_safe(user_id)
        if client is None:
            return {
                "success": False,
                "message": "GSC 未连接",
                "site_count": 0,
            }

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
