import os
import redis.asyncio as redis
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# 凭据脱敏占位符（日志里不得出现真实密码）
_REDACTED = "***"
# 解析不出结构时的兜底占位符：绝不回退打印原始 URL（宁可丢可读性也不泄露）
_UNPARSABLE = "<redis-url-unparsable>"


def _resolve_redis_url() -> str:
    """解析 Redis 连接 URL。

    ⛔ 过去只读 REDIS_URL，缺失时静默回落到 "redis://localhost:6379/0"。
    线上 compose 只设了 REDIS_HOST=redis / REDIS_PORT=6379（没设 REDIS_URL）⇒
    GSC OAuth 实际连的是【容器自己】的 localhost:6379 ⇒ 必然 Connection refused，
    于是所有 OAuth state 降级到进程内存（TTL 60s），多副本部署时回调必失败。
    同仓库 quota_engine._url_from_env() 早已按 REDIS_HOST/PORT/DB/PASSWORD 组装，
    此处对齐该口径：REDIS_URL 优先，其次按分项环境变量组装。

    ⚠️ 本函数是仓库内 Redis URL 的【唯一事实源】：core.settings.redis_url 也委托到这里，
    不得再新增第三份拼装逻辑。
    """
    url = (os.getenv("REDIS_URL") or "").strip()
    if url:
        return url

    host = (os.getenv("REDIS_HOST") or "localhost").strip() or "localhost"
    port = (os.getenv("REDIS_PORT") or "6379").strip() or "6379"
    db = (os.getenv("REDIS_DB") or "0").strip() or "0"
    password = (os.getenv("REDIS_PASSWORD") or "").strip()
    if password:
        return f"redis://:{password}@{host}:{port}/{db}"
    return f"redis://{host}:{port}/{db}"


def redact_redis_url(url: str) -> str:
    """把 Redis URL 抹成可安全写日志的形态：`scheme://***@host:port/db`。

    为什么必须脱敏：URL 可能由 REDIS_PASSWORD 拼装（redis://:<password>@host:port/db），
    整串写 INFO 日志 ⇒ 进日志文件/日志采集系统 ⇒ 违反项目铁律「禁把 secret 写入任何输出」。
    保留 host:port/db 是为了出故障时仍能一眼看出连的是哪个实例、哪个库。

    为什么按文本定位 userinfo（`://` 之后、最后一个 `@` 之前）而不是 `urlsplit`：
    `urlsplit` 对畸形串不抛异常而是尽力解析，一旦走进「解析失败」分支就只剩两个选择——
    打印原串（泄露）或整串丢弃（丢定位信息）。文本定位不依赖解析是否成功：
    只要 URL 里存在 userinfo，就一定会被抹掉。
    """
    if not isinstance(url, str) or not url:
        return _UNPARSABLE

    scheme_end = url.find("://")
    at_pos = url.rfind("@")
    if scheme_end >= 0 and at_pos > scheme_end:
        return f"{url[: scheme_end + 3]}{_REDACTED}@{url[at_pos + 1 :]}"
    # 无 userinfo ⇒ URL 本身不含凭据，可原样（这是排查所需的 host:port/db）
    return url


def _password_from_url(url: str) -> Optional[str]:
    """从 URL 文本里取出密码（不依赖 urlsplit，畸形串也能取到）。"""
    if not isinstance(url, str) or not url:
        return None
    scheme_end = url.find("://")
    at_pos = url.rfind("@")
    if scheme_end < 0 or at_pos <= scheme_end:
        return None
    userinfo = url[scheme_end + 3 : at_pos]
    if ":" not in userinfo:
        return None
    return userinfo.split(":", 1)[1] or None


def redact_message(message: str, url: str) -> str:
    """从任意日志文本里抹掉 Redis 凭据（URL 整体 + 裸密码）。

    用途：redis 客户端的异常消息可能带上连接串（各版本行为不一致），
    异常也必须脱敏后才能落日志——否则只是把泄露点从 info 挪到了 error。
    """
    if not message:
        return message

    text = message.replace(url, redact_redis_url(url)) if url else message
    password = _password_from_url(url)
    if password:
        # 先抹 userinfo 形态；裸密码只在长度 >= 4 时全局替换——
        # 过短的串全局替换会把正常文本打烂（例如密码恰好是 "0"）
        text = text.replace(f":{password}@", f":{_REDACTED}@")
        if len(password) >= 4:
            text = text.replace(password, _REDACTED)
    return text


class RedisManager:
    _instance: Optional[redis.Redis] = None
    
    @classmethod
    async def get_instance(cls) -> redis.Redis:
        if cls._instance is None:
            redis_url = _resolve_redis_url()
            try:
                cls._instance = redis.from_url(
                    redis_url, 
                    encoding="utf-8", 
                    decode_responses=True,
                    socket_timeout=5.0
                )
                await cls._instance.ping()
                # 只打印脱敏后的 host:port/db —— 连接判定/异常/重试语义保持不变
                logger.info("Connected to Redis at %s", redact_redis_url(redis_url))
            except Exception as e:
                logger.error(
                    "Failed to connect to Redis at %s: %s",
                    redact_redis_url(redis_url),
                    redact_message(str(e), redis_url),
                )
                raise e
        return cls._instance

    @classmethod
    async def close(cls):
        if cls._instance:
            await cls._instance.close()
            cls._instance = None
            logger.info("Redis connection closed")

async def get_redis() -> redis.Redis:
    return await RedisManager.get_instance()
