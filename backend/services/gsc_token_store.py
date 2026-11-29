"""
GSC 用户 token 安全落盘（GSC-TOKEN-SEC-01）

缺陷原形态：OAuth 回调端点把 token 明文 `json.dump` 到
`~/.autograph/gsc_tokens/.gsc_token_{user_id}.json`，文件里含
  · refresh_token —— 长期有效，拿到即可在用户离线时反复换 access token，
    等同用户 GSC 账号的持续访问权
  · client_secret —— 服务端 OAuth 客户端凭据，逐用户重复存一份只是风险放大
且默认 umask 下文件是 644 ⇒ 同机其他用户可读。

本模块的两条不变式：
  1. 落盘内容是 Fernet 密文信封（`{"v":2,"alg":...,"ciphertext":...}`），
     密钥由 HKDF-SHA256 从「已注入的密钥」派生（域分离：state HMAC 用的密钥
     与 token 加密派生出的子密钥互不可推导）：
        GSC_TOKEN_ENCRYPTION_KEY  >  settings.gsc_state_hmac_secret
        >  settings.encryption_key
     ⛔ 三者皆缺 ⇒ fail-closed 抛 RuntimeError，绝不退回明文落盘。
  2. client_secret 根本不落盘；读回时从服务器端凭据文件注入
     （`settings.gsc_credentials_path`，支持 installed/web/扁平三种格式）。

文件权限恒为 0600；写入走「同目录临时文件 + os.replace」原子替换，
避免进程中断留下半截 token 文件。
"""

import json
import logging
import os
from typing import Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

try:
    from backend.core.settings import get_settings
except ImportError:  # pragma: no cover - 兼容 `from core.settings import ...` 的旧布局
    from core.settings import get_settings


logger = logging.getLogger(__name__)

TOKEN_STORE_VERSION = 2
TOKEN_STORE_ALGORITHM = "fernet-hkdf-sha256-v2"
TOKEN_FILE_MODE = 0o600
DEFAULT_TOKEN_URI = "https://oauth2.googleapis.com/token"
DEFAULT_SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]

# HKDF 的 salt/info：同一把根密钥按用途做域分离
_SALT = b"autograph.gsc.token-store"
_INFO = b"fernet-key.v2"
_TMP_SUFFIX = ".tmp"


def _secret_material() -> bytes:
    """取 token 加密的根密钥（⛔ 不打印、不落盘、不进异常消息）。"""
    settings = get_settings()
    candidates = (
        ("GSC_TOKEN_ENCRYPTION_KEY", os.getenv("GSC_TOKEN_ENCRYPTION_KEY", "")),
        ("GSC_STATE_HMAC_SECRET", getattr(settings, "gsc_state_hmac_secret", "")),
        ("ENCRYPTION_KEY", getattr(settings, "encryption_key", "")),
    )
    for _name, value in candidates:
        value = (value or "").strip()
        if value:
            return value.encode("utf-8")
    # fail-closed：⛔ 宁可不写，也不写明文
    raise RuntimeError(
        "GSC token 加密密钥缺失（需注入 GSC_TOKEN_ENCRYPTION_KEY 或 "
        "GSC_STATE_HMAC_SECRET / ENCRYPTION_KEY）；拒绝以明文落盘用户 token"
    )


def build_fernet() -> Fernet:
    """按 HKDF 派生子密钥构造 Fernet（每次新建，不缓存密钥对象）。"""
    import base64

    derived = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_SALT,
        info=_INFO,
    ).derive(_secret_material())
    return Fernet(base64.urlsafe_b64encode(derived))


def client_credentials_material() -> tuple[str, str]:
    """从服务器端 OAuth 客户端凭据文件读取 (client_id, client_secret)。

    ⛔ 只返回值，绝不打日志；异常消息只带路径与异常类型——
    JSON 解析异常的消息会回显文件片段，因此统一不透传原始异常。
    """
    settings = get_settings()
    raw_path = (getattr(settings, "gsc_credentials_path", "") or "").strip()
    path = os.path.abspath(
        os.path.expanduser(raw_path or "~/.autograph/gsc_credentials.json")
    )
    if not os.path.exists(path):
        raise RuntimeError(f"GSC 客户端凭据文件不存在：{path}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as exc:  # noqa: BLE001 - 统一转成不含内容的错误
        raise RuntimeError(
            f"GSC 客户端凭据文件无法解析：{path}（{type(exc).__name__}）"
        ) from None
    node = {}
    if isinstance(raw, dict):
        node = raw.get("installed") or raw.get("web") or raw
    if not isinstance(node, dict):
        node = {}
    client_id = str(node.get("client_id") or "")
    client_secret = str(node.get("client_secret") or "")
    if not client_id or not client_secret:
        raise RuntimeError(f"GSC 客户端凭据文件缺少 client_id/client_secret：{path}")
    return client_id, client_secret


def save_token_info(token_path: str, info: dict) -> dict:
    """把 token 信息加密落盘（0600），返回真正写盘的明文字段集合。

    ⛔ 落盘前显式剔除 client_secret（逐用户重复存服务端凭据是纯粹的风险放大）。
    """
    payload = {
        "token": info.get("token"),
        "refresh_token": info.get("refresh_token"),
        "token_uri": info.get("token_uri") or DEFAULT_TOKEN_URI,
        "client_id": info.get("client_id"),
        "scopes": list(info.get("scopes") or DEFAULT_SCOPES),
    }
    ciphertext = build_fernet().encrypt(json.dumps(payload).encode("utf-8")).decode("ascii")
    envelope = {
        "v": TOKEN_STORE_VERSION,
        "alg": TOKEN_STORE_ALGORITHM,
        "ciphertext": ciphertext,
    }

    directory = os.path.dirname(token_path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp_path = f"{token_path}{_TMP_SUFFIX}"
    # os.open 直接给 0600：同机其他用户抢在 chmod 之前也读不到
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, TOKEN_FILE_MODE)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(envelope, f)
        os.replace(tmp_path, token_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:  # pragma: no cover - 清理失败不影响主流程
                pass
    os.chmod(token_path, TOKEN_FILE_MODE)
    return payload


def load_token_info(token_path: str, migrate_legacy: bool = True) -> Optional[dict]:
    """读回 token 信息（解密）并注入 client_id/client_secret；None = 不可用。

    旧格式兼容策略（A-8，⛔ 不静默失败、⛔ 不静默丢弃已授权连接）：
      · 新格式：`{"v":2,"ciphertext":...}` → 解密
      · 旧明文格式（顶层就有 refresh_token / token）→ 照常读入（连接可用），
        并就地迁移为加密格式；迁移失败只打 ERROR（不含凭据内容），
        本次仍按已读到的内容返回，用户不必重新授权
      · 密文不可解（密钥轮换 / 文件被篡改）→ 打 ERROR 并返回 None，
        上层表现为「未连接、需重新授权」，绝不静默当成功
    """
    if not os.path.exists(token_path):
        return None

    try:
        with open(token_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as exc:  # noqa: BLE001
        # JSON 解析异常消息会回显文件片段（可能含 token）⇒ 只打异常类型
        logger.error(
            "GSC token 文件无法解析（路径 %s，%s）：请让该用户重新授权",
            token_path,
            type(exc).__name__,
        )
        return None

    legacy = False
    if isinstance(raw, dict) and raw.get("v") == TOKEN_STORE_VERSION and raw.get("ciphertext"):
        try:
            plain = json.loads(
                build_fernet().decrypt(str(raw["ciphertext"]).encode("ascii")).decode("utf-8")
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "GSC token 文件解密失败（路径 %s，%s）：密钥可能已轮换或文件被篡改，"
                "该用户需重新授权",
                token_path,
                type(exc).__name__,
            )
            return None
    elif isinstance(raw, dict) and ("refresh_token" in raw or "token" in raw):
        plain = raw
        legacy = True
    else:
        logger.error(
            "GSC token 文件格式不可识别（路径 %s）：请让该用户重新授权", token_path
        )
        return None

    if not isinstance(plain, dict):
        logger.error("GSC token 文件内容结构非法（路径 %s）：请重新授权", token_path)
        return None

    info = dict(plain)
    try:
        client_id, client_secret = client_credentials_material()
    except Exception as exc:  # noqa: BLE001
        if info.get("client_id") and info.get("client_secret"):
            # 旧格式文件自带 client_secret：允许继续用，但明确告警
            logger.warning(
                "无法从服务器端凭据文件取 client 凭据（%s），暂用 token 文件内的旧值",
                type(exc).__name__,
            )
        else:
            logger.error(
                "GSC token 可用但缺少 client 凭据来源（路径 %s）：%s", token_path, exc
            )
            return None
    else:
        info["client_id"] = info.get("client_id") or client_id
        info["client_secret"] = client_secret

    if legacy and migrate_legacy:
        try:
            save_token_info(token_path, info)
            logger.warning(
                "GSC token 文件为旧明文格式，已就地迁移为加密格式（路径 %s）", token_path
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "GSC token 文件旧明文格式迁移失败（路径 %s，%s）：请检查 token 加密密钥配置",
                token_path,
                type(exc).__name__,
            )

    return info
