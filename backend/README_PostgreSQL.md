# PostgreSQL 数据库迁移指南

## 📋 概述

本项目已成功从 SQLite 迁移到 PostgreSQL，提供更好的性能、并发支持和数据完整性。

## 🗄️ 数据库架构

### 核心表结构

#### 1. 用户表 (users)
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    avatar_url VARCHAR(255),
    is_active VARCHAR(10) DEFAULT 'true',
    is_admin VARCHAR(10) DEFAULT 'false',
    github_id VARCHAR(50),
    google_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);
```

#### 2. 数据采集表 (collected_data)
```sql
CREATE TABLE collected_data (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    platform VARCHAR(50),
    url VARCHAR(1000),
    engagement INTEGER DEFAULT 0,
    keywords TEXT,
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 3. 生成内容表 (generated_content)
```sql
CREATE TABLE generated_content (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    tags TEXT,
    platform VARCHAR(50),
    content_type VARCHAR(50),
    style VARCHAR(50),
    status VARCHAR(20) DEFAULT 'draft',
    source_data_ids TEXT,
    word_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 4. 发布记录表 (publish_records)
```sql
CREATE TABLE publish_records (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content_id INTEGER REFERENCES generated_content(id) ON DELETE CASCADE,
    platform VARCHAR(50),
    platform_post_id VARCHAR(100),
    status VARCHAR(20) DEFAULT 'pending',
    publish_time TIMESTAMP,
    response_data TEXT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 5. 用户配置表 (user_config)
```sql
CREATE TABLE user_config (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    config_key VARCHAR(100) NOT NULL,
    config_value TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🔧 安装和配置

### 1. 安装 PostgreSQL

#### Windows
```bash
# 下载并安装 PostgreSQL
# https://www.postgresql.org/download/windows/
```

#### macOS
```bash
brew install postgresql
brew services start postgresql
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### 2. 创建数据库和用户

```bash
# 连接到 PostgreSQL
sudo -u postgres psql

# 创建用户
CREATE USER autograph_user WITH PASSWORD 'autograph_pass';

# 创建数据库
CREATE DATABASE autograph_db OWNER autograph_user;

# 授予权限
GRANT ALL PRIVILEGES ON DATABASE autograph_db TO autograph_user;

# 退出
\q
```

### 3. 安装 Python 依赖

```bash
cd backend
pip install -r requirements.txt
```

### 4. 配置环境变量

更新 `.env` 文件：
```env
# 数据库配置 - PostgreSQL
DATABASE_URL=postgresql://autograph_user:autograph_pass@localhost:5432/autograph_db

# PostgreSQL 数据库详细配置
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=autograph_db
POSTGRES_USER=autograph_user
POSTGRES_PASSWORD=autograph_pass
```

## 🚀 数据库初始化

### 方法1: 使用 Python 脚本（推荐）

```bash
# 自动创建数据库和用户（需要超级用户权限）
python setup_postgresql.py

# 或者手动重置数据库
python reset_database.py
```

### 方法2: 使用 SQL 脚本

```bash
# 连接到数据库
psql -h localhost -U autograph_user -d autograph_db

# 执行建表脚本
\i create_postgresql_schema.sql
```

## 📊 性能优化

### 索引策略
- 所有外键都有索引
- 常用查询字段有单独索引
- 复合索引优化多条件查询

### 连接池配置
```python
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_size=10,          # 连接池大小
    max_overflow=20,       # 最大溢出连接
    pool_pre_ping=True,    # 连接前检查
    pool_recycle=3600      # 连接回收时间
)
```

## 🔐 数据隔离特性

### 用户级别隔离
- 所有数据表都有 `user_id` 外键约束
- API 层面强制用户身份验证
- 查询时自动过滤用户数据

### 安全特性
- 外键约束保证数据完整性
- 级联删除防止孤立数据
- 触发器自动更新时间戳

## 🛠️ 维护操作

### 备份数据库
```bash
pg_dump -h localhost -U autograph_user autograph_db > backup.sql
```

### 恢复数据库
```bash
psql -h localhost -U autograph_user autograph_db < backup.sql
```

### 查看数据库状态
```sql
-- 查看所有表
\dt

-- 查看表结构
\d table_name

-- 查看索引
\di

-- 查看数据库大小
SELECT pg_size_pretty(pg_database_size('autograph_db'));
```

## 🔄 从 SQLite 迁移

如果需要从现有 SQLite 数据迁移：

1. **导出 SQLite 数据**
```bash
sqlite3 autograph.db .dump > sqlite_data.sql
```

2. **转换 SQL 语法**
- 将 `INTEGER PRIMARY KEY AUTOINCREMENT` 改为 `SERIAL PRIMARY KEY`
- 调整数据类型映射
- 处理约束和索引

3. **导入到 PostgreSQL**
```bash
psql -h localhost -U autograph_user autograph_db < converted_data.sql
```

## 📈 监控和调优

### 查询性能监控
```sql
-- 查看慢查询
SELECT query, mean_time, calls 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;
```

### 连接监控
```sql
-- 查看当前连接
SELECT * FROM pg_stat_activity;
```

## ❓ 常见问题

### Q: 连接被拒绝
A: 检查 PostgreSQL 服务是否启动，防火墙设置，以及 `pg_hba.conf` 配置

### Q: 权限不足
A: 确保用户有足够权限，可能需要 `GRANT ALL PRIVILEGES`

### Q: 编码问题
A: 确保数据库使用 UTF-8 编码：`CREATE DATABASE ... WITH ENCODING 'UTF8'`

## 🎯 下一步

- [ ] 配置读写分离
- [ ] 设置主从复制
- [ ] 实现分区表
- [ ] 添加监控告警
- [ ] 优化查询性能