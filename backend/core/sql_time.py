"""跨 SQLite / PostgreSQL 的 SQL 时间参数辅助（QA R4 BUG-021）。

SQLite 的 datetime('now', ...) 在 PostgreSQL 上不存在。原始 SQL 中“现在”统一写 CURRENT_TIMESTAMP，
相对时间改为绑定参数：以 UTC、'YYYY-MM-DD HH:MM:SS' 文本传入，与 SQLite CURRENT_TIMESTAMP 存储格式一致，
PostgreSQL 会把该字面量隐式转换为 timestamp。
"""
from datetime import datetime, timedelta, timezone


def utc_ago(**delta) -> str:
    """返回 UTC 当前时间减去 timedelta(**delta) 的 'YYYY-MM-DD HH:MM:SS' 字符串。"""
    return (datetime.now(timezone.utc) - timedelta(**delta)).strftime("%Y-%m-%d %H:%M:%S")
