#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
统一数据库配置管理

支持PostgreSQL和SQLite两套数据库配置，通过环境变量选择使用哪个数据库
"""

import os
import json
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from dotenv import load_dotenv

import logging
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

# 数据库类型选择 (sqlite/postgresql)
# P0 修复（第二十八节）：与 alembic/env.py 共用单一事实源，避免 DATABASE_URL 被忽略——
# Railway 只注入 DATABASE_URL（无 DATABASE_TYPE）时，原逻辑 seeds 默认 'sqlite'，
# 应用侧连 SQLite、与迁移落库不一致（同 env.py 历史缺陷）。
from backend.core.db_url_resolution import resolve_db_url as _resolve_db_url

# BUG-QMARK-LITERAL-01：? → 命名占位符的引号感知转换（唯一事实源）
# 绝对导入 + fallback（与本文件既有的 `backend.core.db_url_resolution` 双路径兼容写法一致）
# —— 保证 qmark_params 在两条导入路径下都是**同一个模块对象**。
try:
    from backend.core.qmark_params import convert_qmarks, named_bindings
except ImportError:  # pragma: no cover - 兼容 core.* 导入路径
    from core.qmark_params import convert_qmarks, named_bindings

_db_resolved_url, _db_resolved_type = _resolve_db_url(
    database_type=os.getenv('DATABASE_TYPE'),
    database_url=os.getenv('DATABASE_URL', ''),
    sqlite_database_file=os.getenv('SQLITE_DATABASE_FILE', ''),
    repo_dir=str(Path(__file__).parent.parent.parent),
)
DATABASE_TYPE = _db_resolved_type

# SQLite配置（允许 SQLITE_DATABASE_FILE 环境变量覆盖，默认保持项目库路径）
_default_sqlite_path = Path(__file__).parent.parent.parent / "database" / "autograph_ai.db"
SQLITE_DATABASE_FILE = Path(os.getenv("SQLITE_DATABASE_FILE", str(_default_sqlite_path)))

# PostgreSQL配置（使用与迁移同一解析结果；sqlite 模式保留占位默认）
POSTGRESQL_DATABASE_URL = (
    _db_resolved_url
    if DATABASE_TYPE == 'postgresql'
    else os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/autograph')
)
POSTGRESQL_ASYNC_DATABASE_URL = POSTGRESQL_DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')

class DatabaseConfig:
    """数据库配置类"""
    
    def __init__(self):
        self.db_type = DATABASE_TYPE
        self.sqlite_path = str(SQLITE_DATABASE_FILE)
        self.postgresql_url = POSTGRESQL_DATABASE_URL
        self.postgresql_async_url = POSTGRESQL_ASYNC_DATABASE_URL
        
        logger.info(f"🗄️ 数据库类型: {self.db_type.upper()}")
        if self.db_type == 'sqlite':
            logger.info(f"📁 SQLite数据库路径: {self.sqlite_path}")
        else:
            logger.info(f"🐘 PostgreSQL数据库URL: {self.postgresql_url}")
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取当前数据库配置信息"""
        return {
            "type": self.db_type,
            "sqlite_path": self.sqlite_path if self.db_type == 'sqlite' else None,
            "postgresql_url": self.postgresql_url if self.db_type == 'postgresql' else None,
            "is_sqlite": self.db_type == 'sqlite',
            "is_postgresql": self.db_type == 'postgresql'
        }

class UnifiedDatabaseManager:
    """统一数据库管理器"""
    
    def __init__(self):
        self.config = DatabaseConfig()
        self.db_type = self.config.db_type
        
        if self.db_type == 'sqlite':
            self._init_sqlite()
        else:
            self._init_postgresql()
    
    def _init_sqlite(self):
        """初始化SQLite数据库"""
        self.sqlite_path = self.config.sqlite_path
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(self.sqlite_path), exist_ok=True)
        
        # 初始化SQLAlchemy for SQLite
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        
        sqlite_url = f"sqlite:///{self.sqlite_path}"
        async_url = f"sqlite+aiosqlite:///{self.sqlite_path}"
        
        self.engine = create_engine(
            sqlite_url, connect_args={"check_same_thread": False}
        )
        self.async_engine = create_async_engine(
            async_url, connect_args={"check_same_thread": False}
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.AsyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.async_engine, class_=AsyncSession)
    
    def _init_postgresql(self):
        """初始化PostgreSQL数据库"""
        from sqlalchemy import create_engine
        from sqlalchemy.ext.asyncio import create_async_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.ext.asyncio import AsyncSession
        
        # 同步引擎 - 统一命名为 engine
        # QA R9 BUG-047: 会话时区强制 UTC，CURRENT_TIMESTAMP/now() 写入 UTC（见 core/db_timezone.py）
        try:
            from backend.core.db_timezone import pg_utc_connect_args
        except ImportError:  # pragma: no cover
            from core.db_timezone import pg_utc_connect_args
        self.engine = create_engine(
            self.config.postgresql_url,
            connect_args=pg_utc_connect_args(self.config.postgresql_url),
            echo=False,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600
        )
        
        # 异步引擎 - 统一命名为 async_engine
        self.async_engine = create_async_engine(
            self.config.postgresql_async_url,
            connect_args=pg_utc_connect_args(self.config.postgresql_async_url),
            echo=False,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600
        )
        
        # 会话工厂 - 统一使用 self.engine 和 self.async_engine
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.AsyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.async_engine, class_=AsyncSession)
    
    def get_session(self):
        """获取SQLAlchemy会话 (通用)"""
        if hasattr(self, 'SessionLocal'):
            return self.SessionLocal()
        raise ValueError("数据库会话未初始化")
    
    def get_sqlite_connection(self):
        """获取SQLite连接"""
        if self.db_type != 'sqlite':
            raise ValueError("当前配置不是SQLite数据库")
        
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_postgresql_session(self):
        """获取PostgreSQL会话"""
        if self.db_type != 'postgresql':
            raise ValueError("当前配置不是PostgreSQL数据库")
        
        return self.SessionLocal()
    
    async def get_postgresql_async_session(self):
        """获取PostgreSQL异步会话"""
        if self.db_type != 'postgresql':
            raise ValueError("当前配置不是PostgreSQL数据库")
        
        async with self.AsyncSessionLocal() as session:
            try:
                yield session
            finally:
                await session.close()
    
    def execute_query(self, query: str, params: Union[tuple, list] = None) -> List[Dict]:
        """执行查询操作"""
        if self.db_type == 'sqlite':
            return self._execute_sqlite_query(query, params)
        else:
            return self._execute_postgresql_query(query, params)
    
    def execute_update(self, query: str, params: Union[tuple, list] = None) -> int:
        """执行更新操作"""
        if self.db_type == 'sqlite':
            return self._execute_sqlite_update(query, params)
        else:
            return self._execute_postgresql_update(query, params)
    
    def _execute_sqlite_query(self, query: str, params: Union[tuple, list] = None) -> List[Dict]:
        """执行SQLite查询（autocommit模式，确保能读到最新提交数据）"""
        conn = sqlite3.connect(self.sqlite_path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            columns = [description[0] for description in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))

            return results
        finally:
            conn.close()
    
    def _execute_sqlite_update(self, query: str, params: Union[tuple, list] = None) -> int:
        """执行SQLite更新"""
        with self.get_sqlite_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor.rowcount
    
    def _execute_postgresql_query(self, query: str, params: Union[tuple, list] = None) -> List[Dict]:
        """执行PostgreSQL查询。

        BUG-PGWRITE 修复：执行完毕后必须 commit。
        历史缺陷：本方法从不 commit ⇒ INSERT/UPDATE/DELETE 退出 with 时被回滚（静默丢失），
        而 SQLite 分支（autocommit）从不暴露。commit 与 SQLite autocommit 语义对齐，
        保证 execute_query 在两种方言下「执行即持久化」一致（不解析 SQL、不分方言分支）。

        BUG-QMARK-LITERAL-01 修复：`?` → 命名占位符的转换改为**引号感知**
        （backend/core/qmark_params.py，唯一事实源）。旧实现按字符位置逐个
        replace('?', ...) ⇒ SQL 字面量里的 `?`（排在真占位符之前时）会抢先被替换，
        真占位符残留为裸 `?`（PG 里是 JSONB 存在操作符）且字面量内容被污染。
        """
        from sqlalchemy import text

        with self.get_postgresql_session() as session:
            if params:
                # 转换参数格式
                if isinstance(params, (list, tuple)):
                    # 将位置参数转换为命名参数（引号感知转换）
                    formatted_query, _n = convert_qmarks(query, prefix="param_")
                    param_dict = named_bindings(params, prefix="param_")
                    result = session.execute(text(formatted_query), param_dict)
                else:
                    result = session.execute(text(query), params)
            else:
                result = session.execute(text(query))
            
            columns = result.keys()
            results = []
            for row in result.fetchall():
                results.append(dict(zip(columns, row)))
            
            # BUG-PGWRITE: 先取完结果再提交，与 SQLite autocommit 语义一致
            session.commit()
            
            return results
    
    def _execute_postgresql_update(self, query: str, params: Union[tuple, list] = None) -> int:
        """执行PostgreSQL更新。

        BUG-QMARK-LITERAL-01：`?` → 命名占位符的转换改为**引号感知**
        （backend/core/qmark_params.py，唯一事实源）—— 与 _execute_postgresql_query
        同一算法，避免两处口径分裂。
        """
        from sqlalchemy import text

        with self.get_postgresql_session() as session:
            if params:
                if isinstance(params, (list, tuple)):
                    formatted_query, _n = convert_qmarks(query, prefix="param_")
                    param_dict = named_bindings(params, prefix="param_")
                    result = session.execute(text(formatted_query), param_dict)
                else:
                    result = session.execute(text(query), params)
            else:
                result = session.execute(text(query))

            session.commit()
            return result.rowcount
    
    def execute_insert(self, query: str, params: Union[tuple, list] = None, id_column: str = "id"):
        """执行 INSERT 并在同一事务内返回新行主键（QA R5 BUG-027）。

        使用 ``INSERT ... RETURNING``（SQLite>=3.35 与 PostgreSQL 通用），替代 SQLite 专有且
        跨连接无效的 last_insert_rowid 查询。

        BUG-QMARK-LITERAL-01：`?` → 命名占位符的转换改为**引号感知**
        （backend/core/qmark_params.py，唯一事实源）—— 与 _execute_postgresql_query /
        _execute_postgresql_update 同一算法。
        """
        sql = query.rstrip().rstrip(";")
        if "RETURNING" not in sql.upper():
            sql = f"{sql} RETURNING {id_column}"
        if self.db_type == 'sqlite':
            with self.get_sqlite_connection() as conn:
                row = conn.execute(sql, params or []).fetchone()
                conn.commit()
                return row[0] if row else None
        from sqlalchemy import text
        with self.get_postgresql_session() as session:
            bind = {}
            if params:
                sql, _n = convert_qmarks(sql, prefix="param_")
                bind = named_bindings(params, prefix="param_")
            row = session.execute(text(sql), bind).fetchone()
            session.commit()
            return row[0] if row else None

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            if self.db_type == 'sqlite':
                result = self.execute_query("SELECT 1 as test")
                return len(result) > 0
            else:
                result = self.execute_query("SELECT 1 as test")
                return len(result) > 0
        except Exception as e:
            logger.error(f"❌ 数据库连接测试失败: {e}")
            return False

# 全局数据库管理器实例
db_manager = UnifiedDatabaseManager()

# 兼容性函数，保持原有接口
def get_db_connection():
    """获取数据库连接（兼容性函数）"""
    if db_manager.db_type == 'sqlite':
        return db_manager.get_sqlite_connection()
    else:
        return db_manager.get_postgresql_session()

def execute_query(query: str, params: Union[tuple, list] = None) -> List[Dict]:
    """执行查询操作（兼容性函数）"""
    return db_manager.execute_query(query, params)

def execute_update(query: str, params: Union[tuple, list] = None) -> int:
    """执行更新操作（兼容性函数）"""
    return db_manager.execute_update(query, params)

def test_database_connection() -> bool:
    """测试数据库连接（兼容性函数）"""
    return db_manager.test_connection()

def get_database_info() -> Dict[str, Any]:
    """获取数据库配置信息"""
    return db_manager.config.get_database_info()

if __name__ == "__main__":
    # 测试数据库配置
    logger.info("🧪 测试统一数据库配置...")
    
    # 显示配置信息
    info = get_database_info()
    logger.info(f"📊 数据库配置: {json.dumps(info, indent=2, ensure_ascii=False)}")
    
    # 测试连接
    if test_database_connection():
        logger.info("✅ 数据库连接测试成功")
        
        # 测试基本查询
        try:
            if info['is_sqlite']:
                result = execute_query("SELECT name FROM sqlite_master WHERE type='table'")  # sql-portability: sqlite-branch
                logger.info(f"📋 SQLite表数量: {len(result)}")
            else:
                result = execute_query("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                logger.info(f"📋 PostgreSQL表数量: {len(result)}")
        except Exception as e:
            logger.error(f"⚠️ 查询表信息失败: {e}")
    else:
        logger.error("❌ 数据库连接测试失败")
    
    logger.info("🎉 数据库配置测试完成")
