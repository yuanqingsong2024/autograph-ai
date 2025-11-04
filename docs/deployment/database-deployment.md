# 数据库部署文档

## 概述

Autograph.ai 支持两种数据库：SQLite 和 PostgreSQL。本文档详细说明如何部署和配置这两种数据库。

## 数据库选择指南

### SQLite

**适用场景**：
- 开发环境
- 单机部署
- 小规模使用（< 100 用户）
- 快速原型开发
- 桌面应用（Electron）

**优点**：
- 零配置，开箱即用
- 轻量级，无需独立服务器
- 易于备份（单文件）
- 适合嵌入式应用

**缺点**：
- 并发写入性能较差
- 不支持网络访问
- 功能相对有限
- 不适合大规模部署

### PostgreSQL

**适用场景**：
- 生产环境
- 多用户并发访问
- 大规模数据（> 10GB）
- 需要高级功能（全文搜索、JSON 支持等）
- 分布式部署

**优点**：
- 高性能，支持高并发
- 功能丰富，符合 SQL 标准
- 强大的事务支持
- 优秀的扩展性
- 活跃的社区支持

**缺点**：
- 需要独立服务器
- 配置相对复杂
- 资源占用较多

## SQLite 部署

### 1. 基础配置

SQLite 是嵌入式数据库，无需安装独立服务器。

**环境变量配置**：
```env
# .env 文件
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db
```

### 2. 创建数据库

```bash
# 创建数据库目录
mkdir -p database

# 数据库文件会在首次运行时自动创建
# 位置：database/autograph_ai.db
```

### 3. 初始化数据库

使用提供的初始化脚本：

```bash
cd backend

# 激活虚拟环境
source venv/bin/activate  # Windows: venv\Scripts\activate

# 运行初始化脚本
python scripts/init_database.py
```

或使用数据库管理脚本：

```bash
python scripts/db_manager.py
```

### 4. 验证数据库

```bash
# 使用 SQLite 命令行工具
sqlite3 database/autograph_ai.db

# 查看表结构
.tables

# 查看用户表
.schema users

# 查询数据
SELECT * FROM users;

# 退出
.quit
```

### 5. 备份和恢复

**备份**：
```bash
# 简单复制文件
cp database/autograph_ai.db database/autograph_ai_backup_$(date +%Y%m%d).db

# 或使用 SQLite 备份命令
sqlite3 database/autograph_ai.db ".backup database/backup.db"

# 导出为 SQL
sqlite3 database/autograph_ai.db .dump > backup.sql
```

**恢复**：
```bash
# 从备份文件恢复
cp database/autograph_ai_backup_20240101.db database/autograph_ai.db

# 从 SQL 文件恢复
sqlite3 database/autograph_ai.db < backup.sql
```

### 6. 性能优化

**SQLite 配置优化**：

在应用代码中设置 PRAGMA：
```python
# backend/core/database_config.py
def optimize_sqlite(connection):
    connection.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
    connection.execute("PRAGMA synchronous=NORMAL")  # 平衡性能和安全
    connection.execute("PRAGMA cache_size=10000")  # 增加缓存
    connection.execute("PRAGMA temp_store=MEMORY")  # 临时表存储在内存
    connection.execute("PRAGMA mmap_size=30000000000")  # 内存映射
```

**索引优化**：
```sql
-- 为常用查询字段创建索引
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_collected_data_user_id ON collected_data(user_id);
CREATE INDEX idx_collected_data_platform ON collected_data(platform);
CREATE INDEX idx_generated_contents_user_id ON generated_contents(user_id);
CREATE INDEX idx_publish_records_user_id ON publish_records(user_id);
CREATE INDEX idx_publish_records_content_id ON publish_records(content_id);
```

### 7. 维护任务

**清理和优化**：
```bash
# 清理数据库（回收空间）
sqlite3 database/autograph_ai.db "VACUUM;"

# 分析和优化查询计划
sqlite3 database/autograph_ai.db "ANALYZE;"

# 检查数据库完整性
sqlite3 database/autograph_ai.db "PRAGMA integrity_check;"
```

**定期维护脚本**：
```bash
#!/bin/bash
# maintenance.sh

DB_PATH="database/autograph_ai.db"

echo "Starting database maintenance..."

# 备份
echo "Creating backup..."
cp $DB_PATH "${DB_PATH}.backup"

# 清理
echo "Running VACUUM..."
sqlite3 $DB_PATH "VACUUM;"

# 分析
echo "Running ANALYZE..."
sqlite3 $DB_PATH "ANALYZE;"

# 完整性检查
echo "Checking integrity..."
sqlite3 $DB_PATH "PRAGMA integrity_check;"

echo "Maintenance complete!"
```

## PostgreSQL 部署

### 1. 安装 PostgreSQL

**Ubuntu/Debian**：
```bash
# 添加 PostgreSQL 官方仓库
sudo sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo apt-key add -

# 更新并安装
sudo apt-get update
sudo apt-get install -y postgresql-14 postgresql-contrib-14

# 启动服务
sudo systemctl start postgresql
sudo systemctl enable postgresql

# 检查状态
sudo systemctl status postgresql
```

**CentOS/RHEL**：
```bash
# 安装仓库
sudo yum install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-8-x86_64/pgdg-redhat-repo-latest.noarch.rpm

# 安装 PostgreSQL
sudo yum install -y postgresql14-server postgresql14-contrib

# 初始化数据库
sudo /usr/pgsql-14/bin/postgresql-14-setup initdb

# 启动服务
sudo systemctl start postgresql-14
sudo systemctl enable postgresql-14
```

**macOS**：
```bash
# 使用 Homebrew
brew install postgresql@14

# 启动服务
brew services start postgresql@14
```

**Windows**：
- 下载安装包：https://www.postgresql.org/download/windows/
- 运行安装程序
- 记住设置的 postgres 用户密码

### 2. 创建数据库和用户

```bash
# 切换到 postgres 用户
sudo -u postgres psql

# 或直接执行命令
sudo -u postgres psql -c "CREATE DATABASE autograph;"
```

在 PostgreSQL 命令行中：
```sql
-- 创建数据库
CREATE DATABASE autograph;

-- 创建用户
CREATE USER autograph_user WITH PASSWORD 'your_secure_password';

-- 授予权限
GRANT ALL PRIVILEGES ON DATABASE autograph TO autograph_user;

-- 授予 schema 权限（PostgreSQL 15+）
\c autograph
GRANT ALL ON SCHEMA public TO autograph_user;

-- 退出
\q
```

### 3. 配置 PostgreSQL

**编辑 postgresql.conf**：
```bash
sudo nano /etc/postgresql/14/main/postgresql.conf
```

关键配置：
```conf
# 连接配置
listen_addresses = 'localhost'  # 仅本地访问（生产环境）
# listen_addresses = '*'  # 允许远程访问（需配合 pg_hba.conf）
port = 5432
max_connections = 100

# 内存配置
shared_buffers = 2GB  # 系统内存的 25%
effective_cache_size = 6GB  # 系统内存的 50-75%
maintenance_work_mem = 512MB
work_mem = 16MB

# 查询优化
random_page_cost = 1.1  # SSD 使用较低值
effective_io_concurrency = 200  # SSD 使用较高值

# WAL 配置
wal_buffers = 16MB
checkpoint_completion_target = 0.9
max_wal_size = 2GB
min_wal_size = 1GB

# 日志配置
logging_collector = on
log_directory = 'log'
log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'
log_rotation_age = 1d
log_rotation_size = 100MB
log_min_duration_statement = 1000  # 记录慢查询（> 1 秒）
log_line_prefix = '%t [%p]: [%l-1] user=%u,db=%d,app=%a,client=%h '
```

**编辑 pg_hba.conf**（访问控制）：
```bash
sudo nano /etc/postgresql/14/main/pg_hba.conf
```

配置示例：
```conf
# TYPE  DATABASE        USER            ADDRESS                 METHOD

# 本地连接
local   all             postgres                                peer
local   all             all                                     md5

# IPv4 本地连接
host    all             all             127.0.0.1/32            md5

# IPv6 本地连接
host    all             all             ::1/128                 md5

# 允许特定 IP 访问（如果需要）
# host    autograph       autograph_user  192.168.1.0/24          md5
```

**重启 PostgreSQL**：
```bash
sudo systemctl restart postgresql
```

### 4. 配置应用连接

**环境变量配置**：
```env
# .env 文件
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://autograph_user:your_secure_password@localhost:5432/autograph

# 连接池配置
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600
```

### 5. 初始化数据库

```bash
cd backend
source venv/bin/activate

# 运行迁移脚本
python scripts/run_postgresql_migration.py

# 或使用初始化脚本
python scripts/init_database.py
```

### 6. 验证连接

```bash
# 使用 psql 连接
psql -U autograph_user -d autograph -h localhost

# 查看表
\dt

# 查看表结构
\d users

# 查询数据
SELECT * FROM users;

# 退出
\q
```

### 7. 创建索引

```sql
-- 连接到数据库
\c autograph

-- 用户表索引
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_status ON users(status);

-- 采集数据表索引
CREATE INDEX idx_collected_data_user_id ON collected_data(user_id);
CREATE INDEX idx_collected_data_platform ON collected_data(platform);
CREATE INDEX idx_collected_data_status ON collected_data(status);
CREATE INDEX idx_collected_data_created_at ON collected_data(created_at);

-- 生成内容表索引
CREATE INDEX idx_generated_contents_user_id ON generated_contents(user_id);
CREATE INDEX idx_generated_contents_status ON generated_contents(status);
CREATE INDEX idx_generated_contents_content_type ON generated_contents(content_type);
CREATE INDEX idx_generated_contents_created_at ON generated_contents(created_at);

-- 发布记录表索引
CREATE INDEX idx_publish_records_user_id ON publish_records(user_id);
CREATE INDEX idx_publish_records_content_id ON publish_records(content_id);
CREATE INDEX idx_publish_records_platform ON publish_records(platform);
CREATE INDEX idx_publish_records_status ON publish_records(status);
CREATE INDEX idx_publish_records_published_at ON publish_records(published_at);

-- 系统配置表索引
CREATE INDEX idx_system_configs_user_id ON system_configs(user_id);
CREATE INDEX idx_system_configs_config_type ON system_configs(config_type);

-- 通知表索引
CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_is_read ON notifications(is_read);
CREATE INDEX idx_notifications_created_at ON notifications(created_at);

-- 全文搜索索引（可选）
CREATE INDEX idx_collected_data_content_fts ON collected_data USING gin(to_tsvector('english', content));
CREATE INDEX idx_generated_contents_content_fts ON generated_contents USING gin(to_tsvector('english', content));
```

### 8. 备份和恢复

**备份**：

```bash
# 备份单个数据库
pg_dump -U autograph_user -d autograph -F c -f autograph_backup_$(date +%Y%m%d).dump

# 备份为 SQL 文件
pg_dump -U autograph_user -d autograph > autograph_backup_$(date +%Y%m%d).sql

# 备份所有数据库
pg_dumpall -U postgres > all_databases_$(date +%Y%m%d).sql

# 仅备份 schema
pg_dump -U autograph_user -d autograph --schema-only > schema_backup.sql

# 仅备份数据
pg_dump -U autograph_user -d autograph --data-only > data_backup.sql
```

**自动备份脚本**：
```bash
#!/bin/bash
# backup_postgresql.sh

BACKUP_DIR="/backup/postgresql"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="autograph"
DB_USER="autograph_user"

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据库
pg_dump -U $DB_USER -d $DB_NAME -F c -f "$BACKUP_DIR/${DB_NAME}_${DATE}.dump"

# 压缩备份
gzip "$BACKUP_DIR/${DB_NAME}_${DATE}.dump"

# 删除 30 天前的备份
find $BACKUP_DIR -name "*.dump.gz" -mtime +30 -delete

echo "Backup completed: ${DB_NAME}_${DATE}.dump.gz"
```

添加到 crontab：
```bash
# 每天凌晨 2 点备份
0 2 * * * /opt/autograph-ai/scripts/backup_postgresql.sh >> /var/log/postgresql_backup.log 2>&1
```

**恢复**：

```bash
# 从自定义格式恢复
pg_restore -U autograph_user -d autograph -c autograph_backup_20240101.dump

# 从 SQL 文件恢复
psql -U autograph_user -d autograph < autograph_backup_20240101.sql

# 恢复到新数据库
createdb -U postgres autograph_new
pg_restore -U autograph_user -d autograph_new autograph_backup_20240101.dump
```

### 9. 性能优化

**查询优化**：
```sql
-- 分析表统计信息
ANALYZE users;
ANALYZE collected_data;
ANALYZE generated_contents;

-- 或分析所有表
ANALYZE;

-- 查看查询计划
EXPLAIN ANALYZE SELECT * FROM users WHERE username = 'test';

-- 查看慢查询
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

**连接池配置**：

在应用中使用 SQLAlchemy 连接池：
```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,  # 连接池大小
    max_overflow=20,  # 最大溢出连接
    pool_timeout=30,  # 获取连接超时
    pool_recycle=3600,  # 连接回收时间
    pool_pre_ping=True,  # 连接健康检查
    echo=False  # 不打印 SQL（生产环境）
)
```

**定期维护**：
```sql
-- 清理死元组
VACUUM ANALYZE;

-- 完全清理（需要锁表）
VACUUM FULL;

-- 重建索引
REINDEX DATABASE autograph;

-- 更新统计信息
ANALYZE;
```

**自动清理配置**：
```conf
# postgresql.conf
autovacuum = on
autovacuum_max_workers = 3
autovacuum_naptime = 1min
autovacuum_vacuum_threshold = 50
autovacuum_analyze_threshold = 50
```

### 10. 监控和维护

**监控查询**：
```sql
-- 查看活动连接
SELECT pid, usename, application_name, client_addr, state, query
FROM pg_stat_activity
WHERE datname = 'autograph';

-- 查看数据库大小
SELECT pg_size_pretty(pg_database_size('autograph'));

-- 查看表大小
SELECT schemaname, tablename,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 查看索引使用情况
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;

-- 查看缓存命中率
SELECT 
    sum(heap_blks_read) as heap_read,
    sum(heap_blks_hit) as heap_hit,
    sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio
FROM pg_statio_user_tables;
```

**日志分析**：
```bash
# 查看 PostgreSQL 日志
sudo tail -f /var/log/postgresql/postgresql-14-main.log

# 使用 pgBadger 分析日志
sudo apt-get install pgbadger
pgbadger /var/log/postgresql/postgresql-14-main.log -o report.html
```

## 数据库迁移

### 从 SQLite 迁移到 PostgreSQL

```bash
# 1. 导出 SQLite 数据
sqlite3 database/autograph_ai.db .dump > sqlite_dump.sql

# 2. 转换 SQL 语法（需要手动调整）
# - 修改自增字段：AUTOINCREMENT -> SERIAL
# - 修改数据类型：TEXT -> VARCHAR
# - 修改时间戳：CURRENT_TIMESTAMP -> NOW()

# 3. 导入到 PostgreSQL
psql -U autograph_user -d autograph < converted_dump.sql

# 或使用迁移脚本
python scripts/migrate_sqlite_to_postgresql.py
```

### 从 PostgreSQL 迁移到 SQLite

```bash
# 1. 导出 PostgreSQL 数据
pg_dump -U autograph_user -d autograph --data-only > pg_dump.sql

# 2. 转换 SQL 语法
# - 修改序列：SERIAL -> AUTOINCREMENT
# - 简化数据类型
# - 移除 PostgreSQL 特定语法

# 3. 导入到 SQLite
sqlite3 database/autograph_ai.db < converted_dump.sql
```

## 故障排查

### SQLite 常见问题

**问题：数据库锁定**
```bash
# 检查是否有进程占用
lsof database/autograph_ai.db

# 删除锁文件
rm database/autograph_ai.db-journal
rm database/autograph_ai.db-wal
```

**问题：数据库损坏**
```bash
# 检查完整性
sqlite3 database/autograph_ai.db "PRAGMA integrity_check;"

# 尝试修复
sqlite3 database/autograph_ai.db ".recover" | sqlite3 recovered.db
```

### PostgreSQL 常见问题

**问题：无法连接**
```bash
# 检查服务状态
sudo systemctl status postgresql

# 检查端口
sudo netstat -tlnp | grep 5432

# 检查日志
sudo tail -f /var/log/postgresql/postgresql-14-main.log
```

**问题：连接数过多**
```sql
-- 查看当前连接数
SELECT count(*) FROM pg_stat_activity;

-- 终止空闲连接
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE state = 'idle' AND state_change < now() - interval '1 hour';
```

**问题：磁盘空间不足**
```bash
# 检查数据库大小
du -sh /var/lib/postgresql/14/main

# 清理日志
sudo find /var/log/postgresql -name "*.log" -mtime +7 -delete

# 运行 VACUUM
psql -U autograph_user -d autograph -c "VACUUM FULL;"
```

## 安全建议

### SQLite 安全

- 限制数据库文件权限：`chmod 600 database/autograph_ai.db`
- 定期备份数据库
- 加密敏感数据
- 使用 WAL 模式提高并发性

### PostgreSQL 安全

- 使用强密码
- 限制网络访问（pg_hba.conf）
- 启用 SSL 连接
- 定期更新 PostgreSQL
- 监控异常访问
- 加密备份文件

## 性能基准

### SQLite 性能

- **读取**: 10,000+ 查询/秒
- **写入**: 1,000+ 插入/秒
- **数据库大小**: < 10GB（推荐）
- **并发连接**: 1（写入），多个（读取）

### PostgreSQL 性能

- **读取**: 50,000+ 查询/秒
- **写入**: 10,000+ 插入/秒
- **数据库大小**: TB 级别
- **并发连接**: 100+（可配置）

## 下一步

- 配置 [应用连接](./development-setup.md#数据库配置)
- 了解 [数据库设计](../database/database-design.md)
- 阅读 [性能优化](../performance/backend-optimization.md)
- 查看 [故障排查](../guides/troubleshooting.md)
