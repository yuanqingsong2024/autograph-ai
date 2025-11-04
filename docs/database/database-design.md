# 数据库设计文档

本文档详细描述了 Autograph.ai 系统的数据库架构、表结构、索引设计和优化策略。

## 目录

1. [数据库架构概述](#1-数据库架构概述)
2. [数据库 ER 图](#2-数据库-er-图)
3. [核心数据表结构](#3-核心数据表结构)
4. [数据库访问层设计](#4-数据库访问层设计)
5. [索引和优化策略](#5-索引和优化策略)
6. [数据迁移和备份](#6-数据迁移和备份)

---

## 1. 数据库架构概述

### 1.1 双数据库支持

Autograph.ai 支持两种数据库系统，可通过环境变量 `DATABASE_TYPE` 进行切换：

| 数据库类型 | 适用场景 | 优势 | 劣势 |
|-----------|---------|------|------|
| **SQLite** | 开发环境、小型部署、桌面应用 | 零配置、轻量级、单文件存储 | 并发性能有限、功能相对简单 |
| **PostgreSQL** | 生产环境、大规模部署、高并发 | 高性能、丰富功能、强大的并发支持 | 需要独立部署、配置相对复杂 |

### 1.2 数据库配置

**环境变量配置**
```bash
# SQLite 配置
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db

# PostgreSQL 配置
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://user:password@host:5432/autograph
```

**统一数据库管理器**
- 类名: `UnifiedDatabaseManager`
- 位置: `backend/core/database_config.py`
- 功能: 提供统一的数据库访问接口，屏蔽底层数据库差异

### 1.3 数据库表分类

系统数据库表按功能分为以下几类：

1. **用户管理**: users
2. **数据采集**: collected_data
3. **内容生成**: generated_content
4. **内容发布**: publish_records
5. **配置管理**: user_settings, user_config, system_settings, platform_settings
6. **安全管理**: security_settings
7. **系统管理**: database_settings, backup_records

---

## 2. 数据库 ER 图

### 2.1 核心实体关系图

```mermaid
erDiagram
    users ||--o{ collected_data : "采集"
    users ||--o{ generated_content : "生成"
    users ||--o{ publish_records : "发布"
    users ||--o{ user_settings : "配置"
    users ||--o{ user_config : "设置"
    
    generated_content ||--o{ publish_records : "发布到"
    
    users {
        int id PK
        string username UK
        string email UK
        string password_hash
        string full_name
        string avatar_url
        string is_active
        string is_admin
        string github_id
        string google_id
        timestamp created_at
        timestamp updated_at
        timestamp last_login
    }
    
    collected_data {
        int id PK
        int user_id FK
        string title
        text content
        string platform
        string url
        int engagement
        text keywords
        timestamp collected_at
        timestamp created_at
    }
    
    generated_content {
        int id PK
        int user_id FK
        string title
        text content
        text summary
        text tags
        string platform
        string content_type
        string style
        string status
        text source_data_ids
        int word_count
        timestamp created_at
        timestamp updated_at
    }

    
    publish_records {
        int id PK
        int user_id FK
        int content_id FK
        string platform
        string platform_post_id
        string status
        timestamp publish_time
        text response_data
        text error_message
        timestamp created_at
    }
    
    user_settings {
        int id PK
        int user_id FK
        string setting_type
        string setting_key
        text setting_value
        boolean is_encrypted
        boolean is_sensitive
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
```

### 2.2 配置管理关系图

```mermaid
erDiagram
    system_settings {
        int id PK
        string setting_key UK
        text setting_value
        string setting_type
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    
    platform_settings {
        int id PK
        string platform_name
        string setting_key
        text setting_value
        boolean is_encrypted
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    
    security_settings {
        int id PK
        string setting_key UK
        text setting_value
        string setting_type
        boolean is_sensitive
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    
    database_settings {
        int id PK
        string setting_key UK
        text setting_value
        string setting_type
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    
    backup_records {
        int id PK
        string backup_type
        text backup_path
        bigint file_size
        string status
        text error_message
        timestamp created_at
        timestamp completed_at
    }
```

---

## 3. 核心数据表结构

### 3.1 用户表 (users)

**表名**: `users`

**用途**: 存储用户账号信息、认证凭据和基本资料

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 用户唯一标识 |
| username | VARCHAR(50) | UNIQUE, NOT NULL | 用户名（登录用） |
| email | VARCHAR(100) | UNIQUE | 电子邮箱 |
| password_hash | VARCHAR(255) | NOT NULL | 密码哈希值（bcrypt） |
| full_name | VARCHAR(100) | | 用户全名 |
| avatar_url | VARCHAR(255) | | 头像 URL |
| is_active | VARCHAR(10) | DEFAULT 'true' | 账号是否激活 |
| is_admin | VARCHAR(10) | DEFAULT 'false' | 是否管理员 |
| github_id | VARCHAR(50) | | GitHub OAuth ID |
| google_id | VARCHAR(50) | | Google OAuth ID |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |
| last_login | TIMESTAMP | | 最后登录时间 |

**索引**:
- `idx_users_username` - 用户名索引
- `idx_users_email` - 邮箱索引
- `idx_users_github_id` - GitHub ID 索引
- `idx_users_google_id` - Google ID 索引

**示例数据**:
```sql
INSERT INTO users (username, email, password_hash, full_name, is_admin) 
VALUES (
    'admin', 
    'admin@autograph.ai', 
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBdXwtO5S5EM9S', 
    '系统管理员', 
    'true'
);
```

### 3.2 数据采集表 (collected_data)

**表名**: `collected_data`

**用途**: 存储从各平台采集的原始数据

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 采集数据唯一标识 |
| user_id | INTEGER | NOT NULL, FK | 所属用户 ID |
| title | VARCHAR(500) | NOT NULL | 内容标题 |
| content | TEXT | | 内容正文 |
| platform | VARCHAR(50) | | 来源平台（weibo, zhihu, etc） |
| url | VARCHAR(1000) | | 原始链接 |
| engagement | INTEGER | DEFAULT 0 | 互动数（点赞/评论/转发） |
| keywords | TEXT | | 关键词（JSON 数组） |
| collected_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 采集时间 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**索引**:
- `idx_collected_data_user_id` - 用户 ID 索引
- `idx_collected_data_platform` - 平台索引
- `idx_collected_data_created_at` - 创建时间索引
- `idx_collected_data_user_platform` - 用户+平台复合索引

**外键约束**:
```sql
FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
```

**示例数据**:
```json
{
  "id": 1,
  "user_id": 123,
  "title": "人工智能的未来发展趋势",
  "content": "随着技术的不断进步...",
  "platform": "weibo",
  "url": "https://weibo.com/123456789",
  "engagement": 1500,
  "keywords": "[\"AI\", \"人工智能\", \"技术\"]",
  "collected_at": "2024-01-15T10:30:00Z",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 3.3 生成内容表 (generated_content)

**表名**: `generated_content`

**用途**: 存储 AI 生成的内容

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 内容唯一标识 |
| user_id | INTEGER | NOT NULL, FK | 所属用户 ID |
| title | VARCHAR(500) | NOT NULL | 内容标题 |
| content | TEXT | NOT NULL | 内容正文 |
| summary | TEXT | | 内容摘要 |
| tags | TEXT | | 标签（JSON 数组） |
| platform | VARCHAR(50) | | 目标平台 |
| content_type | VARCHAR(50) | | 内容类型（article, post, tweet） |
| style | VARCHAR(50) | | 写作风格（professional, casual, etc） |
| status | VARCHAR(20) | DEFAULT 'draft' | 状态（draft, published, archived） |
| source_data_ids | TEXT | | 参考数据 ID（JSON 数组） |
| word_count | INTEGER | DEFAULT 0 | 字数统计 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**索引**:
- `idx_generated_content_user_id` - 用户 ID 索引
- `idx_generated_content_status` - 状态索引
- `idx_generated_content_platform` - 平台索引
- `idx_generated_content_created_at` - 创建时间索引
- `idx_generated_content_user_status` - 用户+状态复合索引

**外键约束**:
```sql
FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
```

**状态枚举**:
- `draft` - 草稿
- `published` - 已发布
- `archived` - 已归档
- `deleted` - 已删除

**示例数据**:
```json
{
  "id": 1,
  "user_id": 123,
  "title": "AI 技术在医疗领域的应用",
  "content": "# AI 技术在医疗领域的应用\n\n人工智能技术...",
  "summary": "本文探讨了 AI 在医疗诊断、药物研发等领域的应用",
  "tags": "[\"AI\", \"医疗\", \"技术\"]",
  "platform": "zhihu",
  "content_type": "article",
  "style": "professional",
  "status": "draft",
  "source_data_ids": "[1, 2, 3]",
  "word_count": 1500,
  "created_at": "2024-01-15T14:00:00Z",
  "updated_at": "2024-01-15T14:30:00Z"
}
```

### 3.4 发布记录表 (publish_records)

**表名**: `publish_records`

**用途**: 记录内容发布到各平台的历史和状态

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 记录唯一标识 |
| user_id | INTEGER | NOT NULL, FK | 所属用户 ID |
| content_id | INTEGER | FK | 关联的内容 ID |
| platform | VARCHAR(50) | | 发布平台 |
| platform_post_id | VARCHAR(100) | | 平台返回的文章 ID |
| status | VARCHAR(20) | DEFAULT 'pending' | 发布状态 |
| publish_time | TIMESTAMP | | 发布时间 |
| response_data | TEXT | | 平台响应数据（JSON） |
| error_message | TEXT | | 错误信息 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**索引**:
- `idx_publish_records_user_id` - 用户 ID 索引
- `idx_publish_records_content_id` - 内容 ID 索引
- `idx_publish_records_status` - 状态索引
- `idx_publish_records_platform` - 平台索引

**外键约束**:
```sql
FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
FOREIGN KEY (content_id) REFERENCES generated_content(id) ON DELETE CASCADE
```

**状态枚举**:
- `pending` - 待发布
- `publishing` - 发布中
- `success` - 发布成功
- `failed` - 发布失败
- `revoked` - 已撤回

**示例数据**:
```json
{
  "id": 1,
  "user_id": 123,
  "content_id": 456,
  "platform": "weibo",
  "platform_post_id": "4567890123456789",
  "status": "success",
  "publish_time": "2024-01-15T15:00:00Z",
  "response_data": "{\"id\": \"4567890123456789\", \"url\": \"https://weibo.com/...\"}",
  "error_message": null,
  "created_at": "2024-01-15T15:00:00Z"
}
```



### 3.5 用户配置表 (user_settings)

**表名**: `user_settings`

**用途**: 统一存储用户的各类配置信息（AI、平台、系统、安全）

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 配置唯一标识 |
| user_id | INTEGER | NOT NULL, FK | 所属用户 ID |
| setting_type | VARCHAR(50) | NOT NULL | 配置类型（ai, platform, system, security） |
| setting_key | VARCHAR(100) | NOT NULL | 配置键名 |
| setting_value | TEXT | | 配置值（可能是 JSON） |
| is_encrypted | BOOLEAN | DEFAULT FALSE | 是否加密存储 |
| is_sensitive | BOOLEAN | DEFAULT FALSE | 是否敏感信息 |
| description | TEXT | | 配置说明 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否启用 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**唯一约束**:
```sql
UNIQUE(user_id, setting_type, setting_key)
```

**索引**:
- `idx_user_settings_user_id` - 用户 ID 索引
- `idx_user_settings_type` - 配置类型索引
- `idx_user_settings_key` - 配置键索引
- `idx_user_settings_active` - 激活状态索引

**外键约束**:
```sql
FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
```

**配置类型说明**:

| 类型 | 说明 | 示例配置 |
|------|------|---------|
| `ai` | AI 相关配置 | openai_api_key, default_model, max_tokens |
| `platform` | 平台凭据配置 | weibo_app_key, wechat_access_token |
| `system` | 系统偏好设置 | theme, language, timezone |
| `security` | 安全相关配置 | two_factor_enabled, session_timeout |

**示例数据**:
```json
{
  "id": 1,
  "user_id": 123,
  "setting_type": "ai",
  "setting_key": "openai_api_key",
  "setting_value": "encrypted_sk-...",
  "is_encrypted": true,
  "is_sensitive": true,
  "description": "OpenAI API 密钥",
  "is_active": true,
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z"
}
```

### 3.6 系统配置表 (system_settings)

**表名**: `system_settings`

**用途**: 存储全局系统配置

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 配置唯一标识 |
| setting_key | VARCHAR(100) | UNIQUE, NOT NULL | 配置键名 |
| setting_value | TEXT | | 配置值 |
| setting_type | VARCHAR(50) | DEFAULT 'string' | 值类型（string, integer, boolean） |
| description | TEXT | | 配置说明 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否启用 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**默认配置**:
```sql
INSERT INTO system_settings (setting_key, setting_value, setting_type, description) VALUES
('app_name', 'Autograph.ai', 'string', '应用程序名称'),
('app_version', '1.0.0', 'string', '应用程序版本'),
('log_level', 'INFO', 'string', '日志级别'),
('max_log_files', '10', 'integer', '最大日志文件数'),
('auto_backup', 'true', 'boolean', '自动备份开关'),
('backup_interval', '24', 'integer', '备份间隔(小时)'),
('data_retention_days', '90', 'integer', '数据保留天数');
```

### 3.7 平台配置表 (platform_settings)

**表名**: `platform_settings`

**用途**: 存储各发布平台的全局配置

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 配置唯一标识 |
| platform_name | VARCHAR(50) | NOT NULL | 平台名称 |
| setting_key | VARCHAR(100) | NOT NULL | 配置键名 |
| setting_value | TEXT | | 配置值 |
| is_encrypted | BOOLEAN | DEFAULT FALSE | 是否加密 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否启用 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**唯一约束**:
```sql
UNIQUE(platform_name, setting_key)
```

### 3.8 安全配置表 (security_settings)

**表名**: `security_settings`

**用途**: 存储安全相关的全局配置

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 配置唯一标识 |
| setting_key | VARCHAR(100) | UNIQUE, NOT NULL | 配置键名 |
| setting_value | TEXT | | 配置值 |
| setting_type | VARCHAR(50) | DEFAULT 'string' | 值类型 |
| is_sensitive | BOOLEAN | DEFAULT FALSE | 是否敏感 |
| description | TEXT | | 配置说明 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否启用 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**默认安全配置**:
```sql
INSERT INTO security_settings (setting_key, setting_value, setting_type, description) VALUES
('session_timeout', '3600', 'integer', '会话超时时间(秒)'),
('password_min_length', '8', 'integer', '密码最小长度'),
('max_login_attempts', '5', 'integer', '最大登录尝试次数'),
('lockout_duration', '900', 'integer', '锁定持续时间(秒)'),
('api_rate_limit', '1000', 'integer', 'API速率限制(每小时)'),
('encryption_algorithm', 'AES-256', 'string', '加密算法');
```

### 3.9 备份记录表 (backup_records)

**表名**: `backup_records`

**用途**: 记录数据库备份历史

**字段说明**:

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | SERIAL/INTEGER | PRIMARY KEY | 备份记录唯一标识 |
| backup_type | VARCHAR(50) | NOT NULL | 备份类型（full, incremental） |
| backup_path | TEXT | | 备份文件路径 |
| file_size | BIGINT | | 文件大小（字节） |
| status | VARCHAR(20) | DEFAULT 'pending' | 备份状态 |
| error_message | TEXT | | 错误信息 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| completed_at | TIMESTAMP | | 完成时间 |

---

## 4. 数据库访问层设计

### 4.1 统一数据库管理器

**类名**: `UnifiedDatabaseManager`

**位置**: `backend/core/database_config.py`

**功能**: 提供统一的数据库访问接口，支持 SQLite 和 PostgreSQL 无缝切换

**核心方法**:

```python
class UnifiedDatabaseManager:
    def __init__(self):
        """初始化数据库管理器"""
        self.config = DatabaseConfig()
        self.db_type = self.config.db_type
        
        if self.db_type == 'sqlite':
            self._init_sqlite()
        else:
            self._init_postgresql()
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """执行查询操作，返回字典列表"""
        if self.db_type == 'sqlite':
            return self._execute_sqlite_query(query, params)
        else:
            return self._execute_postgresql_query(query, params)
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """执行更新操作，返回影响行数"""
        if self.db_type == 'sqlite':
            return self._execute_sqlite_update(query, params)
        else:
            return self._execute_postgresql_update(query, params)
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            result = self.execute_query("SELECT 1 as test")
            return len(result) > 0
        except Exception as e:
            print(f"数据库连接测试失败: {e}")
            return False
```

### 4.2 仓储模式 (Repository Pattern)

**目的**: 封装数据访问逻辑，提供面向对象的数据操作接口

**示例 - 内容仓储**:

```python
class ContentRepository:
    def __init__(self, db_manager: UnifiedDatabaseManager):
        self.db = db_manager
    
    def create(self, content_data: Dict) -> int:
        """创建内容"""
        query = """
            INSERT INTO generated_content 
            (user_id, title, content, content_type, status, word_count)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (
            content_data['user_id'],
            content_data['title'],
            content_data['content'],
            content_data['content_type'],
            content_data.get('status', 'draft'),
            content_data.get('word_count', 0)
        )
        return self.db.execute_update(query, params)
    
    def find_by_id(self, content_id: int) -> Optional[Dict]:
        """根据 ID 查找内容"""
        query = "SELECT * FROM generated_content WHERE id = ?"
        results = self.db.execute_query(query, (content_id,))
        return results[0] if results else None
    
    def find_by_user(self, user_id: int, status: str = None) -> List[Dict]:
        """查找用户的内容"""
        if status:
            query = """
                SELECT * FROM generated_content 
                WHERE user_id = ? AND status = ?
                ORDER BY created_at DESC
            """
            params = (user_id, status)
        else:
            query = """
                SELECT * FROM generated_content 
                WHERE user_id = ?
                ORDER BY created_at DESC
            """
            params = (user_id,)
        
        return self.db.execute_query(query, params)
    
    def update(self, content_id: int, updates: Dict) -> int:
        """更新内容"""
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        query = f"UPDATE generated_content SET {set_clause} WHERE id = ?"
        params = tuple(updates.values()) + (content_id,)
        return self.db.execute_update(query, params)
    
    def delete(self, content_id: int) -> int:
        """删除内容"""
        query = "DELETE FROM generated_content WHERE id = ?"
        return self.db.execute_update(query, (content_id,))
```

### 4.3 数据库连接池

**SQLite 连接管理**:
```python
def get_sqlite_connection(self):
    """获取 SQLite 连接"""
    conn = sqlite3.connect(self.sqlite_path)
    conn.row_factory = sqlite3.Row  # 返回字典格式
    return conn
```

**PostgreSQL 连接池配置**:
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 创建引擎（带连接池）
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_size=10,          # 连接池大小
    max_overflow=20,       # 最大溢出连接数
    pool_pre_ping=True,    # 连接前测试
    pool_recycle=3600      # 连接回收时间（秒）
)

# 会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
```

### 4.4 事务管理

**SQLite 事务**:
```python
def execute_transaction(self, operations: List[Tuple[str, tuple]]):
    """执行事务"""
    with self.get_sqlite_connection() as conn:
        try:
            cursor = conn.cursor()
            for query, params in operations:
                cursor.execute(query, params)
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
```

**PostgreSQL 事务**:
```python
def execute_transaction(self, operations: List[Tuple[str, tuple]]):
    """执行事务"""
    with self.get_postgresql_session() as session:
        try:
            for query, params in operations:
                session.execute(text(query), params)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
```

---

## 5. 索引和优化策略

### 5.1 索引设计原则

1. **为外键创建索引**: 提高 JOIN 查询性能
2. **为常用查询字段创建索引**: WHERE、ORDER BY 字段
3. **创建复合索引**: 多字段组合查询
4. **避免过度索引**: 平衡查询和写入性能

### 5.2 核心索引列表

**用户表索引**:
```sql
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_github_id ON users(github_id);
CREATE INDEX idx_users_google_id ON users(google_id);
```

**数据采集表索引**:
```sql
CREATE INDEX idx_collected_data_user_id ON collected_data(user_id);
CREATE INDEX idx_collected_data_platform ON collected_data(platform);
CREATE INDEX idx_collected_data_created_at ON collected_data(created_at);
CREATE INDEX idx_collected_data_user_platform ON collected_data(user_id, platform);
```

**生成内容表索引**:
```sql
CREATE INDEX idx_generated_content_user_id ON generated_content(user_id);
CREATE INDEX idx_generated_content_status ON generated_content(status);
CREATE INDEX idx_generated_content_platform ON generated_content(platform);
CREATE INDEX idx_generated_content_created_at ON generated_content(created_at);
CREATE INDEX idx_generated_content_user_status ON generated_content(user_id, status);
```

**发布记录表索引**:
```sql
CREATE INDEX idx_publish_records_user_id ON publish_records(user_id);
CREATE INDEX idx_publish_records_content_id ON publish_records(content_id);
CREATE INDEX idx_publish_records_status ON publish_records(status);
CREATE INDEX idx_publish_records_platform ON publish_records(platform);
```

**配置表索引**:
```sql
CREATE INDEX idx_user_settings_user_id ON user_settings(user_id);
CREATE INDEX idx_user_settings_type ON user_settings(setting_type);
CREATE INDEX idx_user_settings_key ON user_settings(setting_key);
CREATE INDEX idx_user_settings_active ON user_settings(is_active);
```

### 5.3 查询优化建议

**1. 使用索引字段进行查询**
```sql
-- 好的查询（使用索引）
SELECT * FROM generated_content WHERE user_id = 123 AND status = 'draft';

-- 避免的查询（全表扫描）
SELECT * FROM generated_content WHERE LOWER(title) LIKE '%keyword%';
```

**2. 限制返回结果数量**
```sql
-- 使用 LIMIT 分页
SELECT * FROM collected_data 
WHERE user_id = 123 
ORDER BY created_at DESC 
LIMIT 20 OFFSET 0;
```

**3. 避免 SELECT ***
```sql
-- 只查询需要的字段
SELECT id, title, status, created_at 
FROM generated_content 
WHERE user_id = 123;
```

**4. 使用 JOIN 代替子查询**
```sql
-- 好的查询
SELECT c.*, p.status as publish_status
FROM generated_content c
LEFT JOIN publish_records p ON c.id = p.content_id
WHERE c.user_id = 123;

-- 避免的查询
SELECT *, 
    (SELECT status FROM publish_records WHERE content_id = c.id LIMIT 1) as publish_status
FROM generated_content c
WHERE user_id = 123;
```

### 5.4 自动更新时间戳

**PostgreSQL 触发器**:
```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at 
    BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

**SQLite 触发器**:
```sql
CREATE TRIGGER update_users_timestamp 
AFTER UPDATE ON users
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

---

## 6. 数据迁移和备份

### 6.1 数据库初始化

**PostgreSQL 初始化**:
```bash
# 执行建表脚本
psql -U postgres -d autograph < backend/create_postgresql_schema.sql
psql -U postgres -d autograph < backend/create_system_tables.sql
psql -U postgres -d autograph < backend/create_unified_config_tables.sql
```

**SQLite 初始化**:
```python
# 自动创建数据库文件
import sqlite3
conn = sqlite3.connect('database/autograph_ai.db')
# 执行建表语句
conn.executescript(open('create_sqlite_schema.sql').read())
conn.close()
```

### 6.2 数据备份策略

**SQLite 备份**:
```bash
# 文件复制备份
cp database/autograph_ai.db database/autograph_ai_backup_$(date +%Y%m%d).db

# 使用 SQLite 命令备份
sqlite3 database/autograph_ai.db ".backup database/backup.db"
```

**PostgreSQL 备份**:
```bash
# 完整备份
pg_dump -U postgres -d autograph > backup_$(date +%Y%m%d).sql

# 压缩备份
pg_dump -U postgres -d autograph | gzip > backup_$(date +%Y%m%d).sql.gz

# 仅备份数据（不含结构）
pg_dump -U postgres -d autograph --data-only > data_backup.sql

# 仅备份结构（不含数据）
pg_dump -U postgres -d autograph --schema-only > schema_backup.sql
```

### 6.3 数据恢复

**SQLite 恢复**:
```bash
# 直接替换数据库文件
cp database/autograph_ai_backup_20240115.db database/autograph_ai.db
```

**PostgreSQL 恢复**:
```bash
# 恢复完整备份
psql -U postgres -d autograph < backup_20240115.sql

# 恢复压缩备份
gunzip -c backup_20240115.sql.gz | psql -U postgres -d autograph
```

### 6.4 数据迁移（SQLite → PostgreSQL）

```python
import sqlite3
import psycopg2

# 连接 SQLite
sqlite_conn = sqlite3.connect('database/autograph_ai.db')
sqlite_conn.row_factory = sqlite3.Row

# 连接 PostgreSQL
pg_conn = psycopg2.connect(
    host='localhost',
    database='autograph',
    user='postgres',
    password='password'
)

# 迁移用户表
sqlite_cursor = sqlite_conn.cursor()
pg_cursor = pg_conn.cursor()

sqlite_cursor.execute("SELECT * FROM users")
users = sqlite_cursor.fetchall()

for user in users:
    pg_cursor.execute("""
        INSERT INTO users (username, email, password_hash, full_name, is_active, is_admin)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (username) DO NOTHING
    """, (user['username'], user['email'], user['password_hash'], 
          user['full_name'], user['is_active'], user['is_admin']))

pg_conn.commit()
print(f"迁移完成: {len(users)} 个用户")
```

### 6.5 定期备份脚本

```bash
#!/bin/bash
# backup_database.sh

BACKUP_DIR="/var/backups/autograph"
DATE=$(date +%Y%m%d_%H%M%S)
DB_TYPE=${DATABASE_TYPE:-sqlite}

mkdir -p $BACKUP_DIR

if [ "$DB_TYPE" = "sqlite" ]; then
    # SQLite 备份
    cp database/autograph_ai.db "$BACKUP_DIR/autograph_$DATE.db"
    echo "SQLite 备份完成: $BACKUP_DIR/autograph_$DATE.db"
else
    # PostgreSQL 备份
    pg_dump -U postgres -d autograph | gzip > "$BACKUP_DIR/autograph_$DATE.sql.gz"
    echo "PostgreSQL 备份完成: $BACKUP_DIR/autograph_$DATE.sql.gz"
fi

# 删除 30 天前的备份
find $BACKUP_DIR -name "autograph_*" -mtime +30 -delete
echo "清理完成: 删除 30 天前的备份"
```

**设置定时任务（crontab）**:
```bash
# 每天凌晨 2 点执行备份
0 2 * * * /path/to/backup_database.sh >> /var/log/autograph_backup.log 2>&1
```

---

## 7. 性能监控

### 7.1 查询性能分析

**PostgreSQL 查询分析**:
```sql
-- 查看慢查询
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;

-- 查看表大小
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 查看索引使用情况
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

**SQLite 查询分析**:
```sql
-- 查看查询计划
EXPLAIN QUERY PLAN 
SELECT * FROM generated_content WHERE user_id = 123;

-- 分析数据库
ANALYZE;

-- 查看表信息
SELECT name, sql FROM sqlite_master WHERE type='table';
```

### 7.2 数据库统计信息

```python
def get_database_stats():
    """获取数据库统计信息"""
    stats = {}
    
    # 表记录数
    tables = ['users', 'collected_data', 'generated_content', 'publish_records']
    for table in tables:
        result = db_manager.execute_query(f"SELECT COUNT(*) as count FROM {table}")
        stats[f"{table}_count"] = result[0]['count']
    
    # 数据库大小（PostgreSQL）
    if db_manager.db_type == 'postgresql':
        result = db_manager.execute_query(
            "SELECT pg_size_pretty(pg_database_size(current_database())) as size"
        )
        stats['database_size'] = result[0]['size']
    
    return stats
```

---

## 8. 总结

Autograph.ai 的数据库设计具有以下特点：

1. **双数据库支持**: SQLite 和 PostgreSQL 无缝切换
2. **清晰的表结构**: 按功能模块划分，职责明确
3. **完善的索引**: 优化查询性能
4. **数据完整性**: 外键约束和级联删除
5. **自动时间戳**: 触发器自动更新时间字段
6. **安全存储**: 敏感信息加密存储
7. **易于扩展**: 统一配置表支持灵活扩展
8. **备份恢复**: 完善的备份和恢复策略

这个设计为系统的稳定运行和未来扩展提供了坚实的数据基础。
