# 数据库迁移指南

## 概述

Autograph.ai 支持 SQLite（开发）和 PostgreSQL（生产）两种数据库，统一使用 Alembic 进行数据库迁移管理。旧版 Python/SQL 迁移文件仅作历史参考，不应作为生产迁移入口。

## 数据库配置

### 环境变量

```env
# 数据库类型选择
DATABASE_TYPE=sqlite  # 或 postgresql

# SQLite 配置（开发环境）
SQLITE_DATABASE_PATH=./database/autograph_ai.db

# PostgreSQL 配置（生产环境）
DATABASE_URL=postgresql://user:password@host:5432/autograph
```

### 数据库切换

```python
# backend/database/db_manager.py

class DatabaseManager:
    def __init__(self):
        self.db_type = os.getenv("DATABASE_TYPE", "sqlite")
        
        if self.db_type == "sqlite":
            self.engine = create_engine(
                f"sqlite:///{os.getenv('SQLITE_DATABASE_PATH')}"
            )
        else:
            self.engine = create_engine(os.getenv("DATABASE_URL"))
```

## 正式迁移入口

从 `backend` 目录执行：

```bash
python -m alembic upgrade head
```

验证迁移状态：

```bash
python -m alembic heads
python -m alembic current
```

`backend/run_migrations.py` 仅是兼容包装器，会委托给上述 Alembic 命令并传播失败退出码；不要直接执行 `database/migrations/*.sql` 初始化生产数据库。

## 迁移文件结构

```
backend/migrations/
├── 001_initial_schema.py           # 初始表结构
├── 002_add_user_preferences.py     # 用户偏好
├── 003_content_versions.py         # 内容版本
├── 004_recommendation_system.py    # 推荐系统
├── 005_platform_configs.py         # 平台配置
├── 006_create_ai_model_configs.py  # AI 模型配置
├── 007_create_data_collection_api_configs.py  # 数据采集配置
├── 008_create_user_collection_preferences.py  # 采集偏好
├── 009_create_temp_collection_results.py      # 临时采集结果
├── migrate_ai_models_from_env.py   # 环境变量迁移脚本
├── migrate_ai_models_sqlite.py     # SQLite 专用迁移
├── README.md                       # 迁移说明
└── MIGRATION_GUIDE.md              # 迁移指南

database/migrations/
├── 002_content_versions.sql        # SQL 版本（参考）
├── 004_recommendation_system.sql
├── 006_ai_model_configs.sql
└── 006_ai_model_configs_postgresql.sql  # PostgreSQL 专用
```

## 编写迁移脚本

### 迁移脚本模板

```python
# backend/migrations/010_example_migration.py

"""
迁移说明：添加示例表
创建时间：2024-12-28
作者：Your Name
"""

import os
import sys
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import DatabaseManager

def upgrade(db: DatabaseManager):
    """升级迁移"""
    
    # SQLite 语法
    if db.db_type == "sqlite":
        db.execute("""
            CREATE TABLE IF NOT EXISTS example_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    
    # PostgreSQL 语法
    else:
        db.execute("""
            CREATE TABLE IF NOT EXISTS example_table (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
    
    # 创建索引
    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_example_name 
        ON example_table(name)
    """)
    
    print("✅ 迁移完成：创建 example_table 表")

def downgrade(db: DatabaseManager):
    """回滚迁移"""
    db.execute("DROP TABLE IF EXISTS example_table")
    print("✅ 回滚完成：删除 example_table 表")

def main():
    """执行迁移"""
    db = DatabaseManager()
    
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "down":
        downgrade(db)
    else:
        upgrade(db)

if __name__ == "__main__":
    main()
```

### 数据迁移脚本

```python
# backend/migrations/migrate_data_example.py

"""
数据迁移：从旧表迁移数据到新表
"""

def migrate_data(db: DatabaseManager):
    """迁移数据"""
    
    # 1. 读取旧数据
    old_data = db.execute("SELECT * FROM old_table").fetchall()
    
    # 2. 转换数据格式
    for row in old_data:
        new_data = {
            "name": row["old_name"],
            "description": row["old_desc"] or "",
            "created_at": row["create_time"]
        }
        
        # 3. 插入新表
        db.execute("""
            INSERT INTO new_table (name, description, created_at)
            VALUES (?, ?, ?)
        """, (new_data["name"], new_data["description"], new_data["created_at"]))
    
    print(f"✅ 迁移完成：{len(old_data)} 条数据")
```

## 运行迁移

### 单个迁移

```bash
# 运行特定迁移
python backend/migrations/006_create_ai_model_configs.py

# 回滚迁移
python backend/migrations/006_create_ai_model_configs.py down
```

### 批量迁移

```bash
# 运行所有迁移
python backend/run_migrations.py

# 运行到指定版本
python backend/run_migrations.py --target 006
```

### 迁移管理器

```python
# backend/run_migrations.py

import os
import glob
import importlib.util

def run_migrations(target=None):
    """运行所有迁移"""
    
    migrations_dir = os.path.dirname(__file__) + "/migrations"
    migration_files = sorted(glob.glob(f"{migrations_dir}/[0-9]*.py"))
    
    for file_path in migration_files:
        filename = os.path.basename(file_path)
        version = filename.split("_")[0]
        
        # 检查目标版本
        if target and int(version) > int(target):
            break
        
        # 检查是否已执行
        if is_migration_applied(version):
            print(f"⏭️  跳过：{filename}（已执行）")
            continue
        
        # 执行迁移
        print(f"🔄 执行：{filename}")
        spec = importlib.util.spec_from_file_location("migration", file_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        if hasattr(module, "upgrade"):
            module.upgrade(db)
        
        # 记录迁移
        record_migration(version)
        print(f"✅ 完成：{filename}")

def is_migration_applied(version: str) -> bool:
    """检查迁移是否已执行"""
    result = db.execute(
        "SELECT 1 FROM migrations WHERE version = ?", 
        (version,)
    ).fetchone()
    return result is not None

def record_migration(version: str):
    """记录迁移"""
    db.execute(
        "INSERT INTO migrations (version, applied_at) VALUES (?, ?)",
        (version, datetime.now())
    )
```

## SQLite vs PostgreSQL 差异

### 数据类型映射

| SQLite | PostgreSQL | 说明 |
|--------|------------|------|
| INTEGER PRIMARY KEY AUTOINCREMENT | SERIAL PRIMARY KEY | 自增主键 |
| TEXT | TEXT / VARCHAR | 文本 |
| REAL | DOUBLE PRECISION | 浮点数 |
| BLOB | BYTEA | 二进制 |
| DATETIME | TIMESTAMP | 时间戳 |

### 语法差异

```python
# SQLite
db.execute("""
    INSERT OR REPLACE INTO config (key, value) 
    VALUES (?, ?)
""", (key, value))

# PostgreSQL
db.execute("""
    INSERT INTO config (key, value) 
    VALUES (%s, %s)
    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
""", (key, value))
```

### 兼容性处理

```python
def get_upsert_sql(db_type: str, table: str, columns: list, conflict_column: str):
    """生成兼容的 UPSERT SQL"""
    
    placeholders = ", ".join(["?" if db_type == "sqlite" else "%s"] * len(columns))
    columns_str = ", ".join(columns)
    
    if db_type == "sqlite":
        return f"""
            INSERT OR REPLACE INTO {table} ({columns_str})
            VALUES ({placeholders})
        """
    else:
        update_str = ", ".join([f"{col} = EXCLUDED.{col}" for col in columns if col != conflict_column])
        return f"""
            INSERT INTO {table} ({columns_str})
            VALUES ({placeholders})
            ON CONFLICT ({conflict_column}) DO UPDATE SET {update_str}
        """
```

## 生产环境迁移

### 迁移前检查

```bash
# 1. 备份数据库
pg_dump -h host -U user -d autograph > backup_$(date +%Y%m%d).sql

# 2. 检查迁移脚本
python backend/migrations/xxx.py --dry-run

# 3. 在测试环境验证
DATABASE_URL=postgresql://test_db python backend/run_migrations.py
```

### 迁移步骤

```bash
# 1. 停止应用服务
systemctl stop autograph-backend

# 2. 执行迁移
python backend/run_migrations.py

# 3. 验证迁移
python scripts/verify_migration.py

# 4. 启动应用服务
systemctl start autograph-backend
```

### 回滚策略

```bash
# 1. 停止服务
systemctl stop autograph-backend

# 2. 回滚迁移
python backend/migrations/xxx.py down

# 3. 恢复备份（如需要）
psql -h host -U user -d autograph < backup_20241228.sql

# 4. 启动服务
systemctl start autograph-backend
```

## 常见问题

### 迁移失败

```python
# 添加事务支持
def upgrade(db: DatabaseManager):
    try:
        db.begin_transaction()
        
        # 迁移操作...
        
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
```

### 大表迁移

```python
# 分批处理
def migrate_large_table(db: DatabaseManager, batch_size: int = 1000):
    offset = 0
    while True:
        rows = db.execute(f"""
            SELECT * FROM old_table 
            LIMIT {batch_size} OFFSET {offset}
        """).fetchall()
        
        if not rows:
            break
        
        for row in rows:
            # 处理数据...
            pass
        
        offset += batch_size
        print(f"已处理 {offset} 条")
```

### 索引重建

```python
# 删除旧索引，创建新索引
def rebuild_indexes(db: DatabaseManager):
    db.execute("DROP INDEX IF EXISTS idx_old")
    db.execute("""
        CREATE INDEX idx_new ON table_name(column1, column2)
    """)
```

## 相关文件

- `backend/migrations/` - 迁移脚本目录
- `backend/run_migrations.py` - 迁移运行器
- `backend/database/db_manager.py` - 数据库管理器
- `database/migrations/` - SQL 迁移文件
- `docs/database/database-design.md` - 数据库设计文档
