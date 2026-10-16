"""SQLite 数据库路径解析（轻量、无副作用，供直接使用 sqlite3 的模块复用）。

与 core/database_config.py 的规则一致：优先 SQLITE_DATABASE_FILE 环境变量，
否则使用项目根目录下 database/autograph_ai.db。调用时实时读取环境变量。
"""
import os
from pathlib import Path

_DEFAULT_SQLITE_PATH = Path(__file__).resolve().parent.parent.parent / "database" / "autograph_ai.db"


def get_sqlite_db_path() -> str:
    """返回当前配置的 SQLite 数据库文件路径。"""
    return os.getenv("SQLITE_DATABASE_FILE") or str(_DEFAULT_SQLITE_PATH)
