"""PostgreSQL 会话时区统一为 UTC（QA R9 BUG-047）。

库内时间列多为 `timestamp without time zone`，原始 SQL 里用 CURRENT_TIMESTAMP / now() 写入"现在"，
应用侧则按 UTC 计算区间（core/sql_time.utc_ago、/ai-generation/stats 的"今天"等）。
PG 的 CURRENT_TIMESTAMP 转成无时区时间时取决于**会话 timezone**；服务器/数据库若设为 Asia/Shanghai，
写入的就是本地时间，与应用的 UTC 区间错开 8 小时（今日计数为 0、按日趋势错一天）。

因此所有 PG 连接在建立时强制 `timezone=UTC`：
- psycopg2 / psycopg：libpq `options='-c timezone=UTC'`
- asyncpg：`server_settings={'timezone': 'UTC'}`
SQLite 的 CURRENT_TIMESTAMP 本身就是 UTC，无需处理。
"""
from __future__ import annotations

UTC_OPTION = "-c timezone=UTC"


def pg_utc_connect_args(url: str, connect_args: dict | None = None) -> dict:
    """为 PG URL 返回带 UTC 会话时区的 connect_args；非 PG URL 原样返回。"""
    args = dict(connect_args or {})
    u = str(url)
    if not u.startswith("postgresql"):
        return args
    if "+asyncpg" in u:
        settings = dict(args.get("server_settings") or {})
        settings.setdefault("timezone", "UTC")
        args["server_settings"] = settings
    else:
        opts = args.get("options", "")
        if "timezone" not in opts:
            args["options"] = f"{opts} {UTC_OPTION}".strip()
    return args
