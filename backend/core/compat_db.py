"""DB-API 风格的兼容连接，底层走应用配置的 SQLAlchemy 引擎（QA R4 BUG-024）。

历史上 agent 服务 / 若干仓储直接 ``sqlite3.connect(path)``，在 PostgreSQL 部署下会读写本地
SQLite 文件、与主库割裂。本模块提供与 sqlite3 用法兼容的最小接口，便于小改动迁移：

- ``connect()``：使用应用当前数据库（SQLite 或 PostgreSQL，取自 db_manager.engine）。
- ``connect(db_path)``：显式指定 SQLite 文件（测试/工具用），行为与原来一致。
- 支持 ``?`` 位置参数与 ``:name`` 命名参数、``cursor()/execute/executemany/fetch*``、
  ``rowcount``、``lastrowid``（PG 上用 ``lastval()``）、``commit/rollback/close``，
  ``with conn:`` 语义与 sqlite3 相同（提交/回滚，不关闭）。
- 结果行同时支持下标与列名访问（同 sqlite3.Row）；为保持既有解析逻辑，datetime/date 值
  转为 ISO 字符串（与 SQLite 文本存储一致），bool 转为 0/1。
"""
from __future__ import annotations

import datetime as _dt
import re
import threading
from typing import Any, Iterable, Optional, Sequence

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# BUG-QMARK-LITERAL-01：? → 命名占位符的引号感知转换（唯一事实源）
# 绝对导入 + fallback（与本模块既有的 `backend.core.database_config` / `core.database_config`
# 双路径兼容写法一致）—— 保证 qmark_params 在两条导入路径下都是**同一个模块对象**。
try:
    from backend.core.qmark_params import convert_qmarks
except ImportError:  # pragma: no cover - 兼容 core.* 导入路径
    from core.qmark_params import convert_qmarks

_engines: dict[str, Engine] = {}
_lock = threading.Lock()


def _sqlite_engine(path: str) -> Engine:
    with _lock:
        eng = _engines.get(path)
        if eng is None:
            eng = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
            _engines[path] = eng
        return eng


def get_app_engine() -> Engine:
    """应用配置的同步引擎（SQLite 或 PostgreSQL）。"""
    try:
        from backend.core.database_config import db_manager
    except ImportError:  # pragma: no cover - 兼容 core.* 导入路径
        from core.database_config import db_manager
    return db_manager.engine


def _convert_qmarks(sql: str) -> tuple[str, int]:
    """把 ? 占位符替换为 :_p0.. （跳过引号内的字面量）。

    BUG-QMARK-LITERAL-01：唯一事实源已收敛到 ``backend/core/qmark_params.py``
    （引号感知 + 注释感知）。本函数保留为兼容薄封装（占位符名前缀 ``_p``）。
    """
    return convert_qmarks(sql, prefix="_p")


def _norm(v: Any) -> Any:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, _dt.datetime):
        return v.isoformat(sep=" ")
    if isinstance(v, _dt.date):
        return v.isoformat()
    return v


class Row(tuple):
    """同时支持下标与列名访问的行（兼容 sqlite3.Row）。"""

    def __new__(cls, keys: Sequence[str], values: Iterable[Any]):
        obj = super().__new__(cls, tuple(_norm(v) for v in values))
        obj._keys = list(keys)
        return obj

    def __getitem__(self, key):  # type: ignore[override]
        if isinstance(key, str):
            try:
                return tuple.__getitem__(self, self._keys.index(key))
            except ValueError:
                raise IndexError(f"No item with that key: {key}") from None
        return tuple.__getitem__(self, key)

    def keys(self):
        return list(self._keys)

    def get(self, key, default=None):
        return self[key] if key in self._keys else default


class Cursor:
    def __init__(self, conn: "Connection"):
        self._conn = conn
        self._result = None
        self._rows: Optional[list] = None
        self.rowcount = -1
        self._lastrowid = None
        self.description = None

    def _bind(self, sql: str, params):
        if params is None:
            return sql, {}
        if isinstance(params, dict):
            return sql, params
        sql2, n = _convert_qmarks(sql)
        params = list(params)
        if n != len(params):
            raise ValueError(f"参数数量不匹配: 占位符 {n} 个, 参数 {len(params)} 个")
        return sql2, {f"_p{i}": v for i, v in enumerate(params)}

    def execute(self, sql: str, params=None) -> "Cursor":
        stmt, bind = self._bind(sql, params)
        res = self._conn._sa.execute(text(stmt), bind)
        self.rowcount = res.rowcount
        self._lastrowid = None
        self._is_insert = sql.lstrip().upper().startswith("INSERT")
        if res.returns_rows:
            keys = list(res.keys())
            self.description = [(k, None, None, None, None, None, None) for k in keys]
            self._rows = [Row(keys, r) for r in res.fetchall()]
        else:
            self.description = None
            self._rows = []
            # psycopg2 的 lastrowid 是 OID（通常为 0），PG 上改用 lastval()
            if self._is_insert and self._conn.dialect != "postgresql":
                try:
                    self._lastrowid = res.lastrowid
                except Exception:
                    self._lastrowid = None
        return self

    def executemany(self, sql: str, seq_of_params) -> "Cursor":
        total = 0
        for p in seq_of_params:
            self.execute(sql, p)
            total += max(self.rowcount, 0)
        self.rowcount = total
        return self

    @property
    def lastrowid(self):
        if self._lastrowid is None and getattr(self, "_is_insert", False) and self._conn.dialect == "postgresql":
            self._lastrowid = self._conn._sa.execute(text("SELECT lastval()")).scalar()
        return self._lastrowid

    def fetchone(self):
        if not self._rows:
            return None
        return self._rows.pop(0)

    def fetchall(self):
        rows, self._rows = self._rows or [], []
        return rows

    def fetchmany(self, size: int = 1):
        rows, self._rows = (self._rows or [])[:size], (self._rows or [])[size:]
        return rows

    def __iter__(self):
        return iter(self.fetchall())

    def close(self):
        self._rows = []


class Connection:
    row_factory = None  # 兼容 sqlite3 写法；行对象始终支持列名访问

    def __init__(self, engine: Engine):
        self._engine = engine
        self._sa = engine.connect()
        self.dialect = engine.dialect.name

    def cursor(self) -> Cursor:
        return Cursor(self)

    def execute(self, sql: str, params=None) -> Cursor:
        return self.cursor().execute(sql, params)

    def executemany(self, sql: str, seq) -> Cursor:
        return self.cursor().executemany(sql, seq)

    def commit(self):
        self._sa.commit()

    def rollback(self):
        self._sa.rollback()

    def close(self):
        try:
            self._sa.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        return False


def connect(db_path: Optional[str] = None) -> Connection:
    """db_path 为空时使用应用配置的引擎；否则打开指定 SQLite 文件。"""
    engine = _sqlite_engine(str(db_path)) if db_path else get_app_engine()
    return Connection(engine)


def is_postgres(conn: Connection) -> bool:
    return conn.dialect == "postgresql"


def app_db_type() -> str:
    try:
        from backend.core.database_config import db_manager
    except ImportError:  # pragma: no cover
        from core.database_config import db_manager
    return getattr(db_manager, "db_type", "sqlite")


def resolve_db_path(explicit: Optional[str] = None) -> Optional[str]:
    """显式路径优先；应用为 SQLite 时返回当前 SQLite 文件路径；PostgreSQL 时返回 None（走应用引擎）。"""
    if explicit:
        return explicit
    if app_db_type() == "sqlite":
        from backend.core.db_path import get_sqlite_db_path
        return get_sqlite_db_path()
    return None
