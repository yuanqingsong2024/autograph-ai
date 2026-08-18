# 数据访问层迁移路线图

> 本文档记录后端数据访问层的当前状态和迁移计划。
> 用于指导将多套数据访问模式统一到 SQLAlchemy ORM。

## 一、当前状态概览

### 1.1 访问模式矩阵

| 模式 | 文件数 | PostgreSQL 兼容 | 优先级 |
|------|--------|---------------|--------|
| SQLAlchemy ORM | 5 | ✅ | 基准 |
| sqlite3 直连 | 3 | ❌ | P1 |
| raw SQL (db_manager) | 15+ | ⚠️ 部分 | P2 |
| async/sync 混合 | 1 | ❌ | P0 |

### 1.2 Repository 目录文件

```
backend/repositories/
├── __init__.py
├── base.py                 # 泛型 Repository 基类 ✅ SQLAlchemy ORM
├── user_repository.py       # SQLAlchemy ORM
├── content_repository.py    # ⚠️ async/sync 混合 (P0)
├── seo_quota_repository.py   # SQLAlchemy ORM
├── api_key_repository.py    # SQLAlchemy ORM
├── temp_result_repository.py # ⚠️ sqlite3 直连 (P1)
├── trending_repository.py     # ⚠️ async/sync 混合 (P1)
├── simple_content_repository.py # ⚠️ sqlite3 直连 (P1)
└── workflow_repository.py   # SQLAlchemy ORM
```

---

## 二、问题详情

### 2.1 P0 - 紧急问题

#### `content_repository.py` - async/sync 混合

```python
# 问题：函数签名是 async，但内部使用同步 sqlite3
async def get_content_by_id(self, content_id: int) -> Optional[Content]:
    # ❌ 这里使用了同步数据库操作
    db = self.db_manager.get_cursor()
    cursor.execute("SELECT * FROM contents WHERE id = ?", (content_id,))
```

**影响**：PostgreSQL 生产环境下完全不工作。

**迁移步骤**：
1. 将 `db_manager` 调用替换为 SQLAlchemy ORM
2. 使用 `async_session` 替代同步 Session
3. 验证 SQLite + PostgreSQL 双环境兼容

---

### 2.2 P1 - 高优先级

#### `simple_content_repository.py` - sqlite3 直连

```python
# 问题：使用 sqlite3 直连，不兼容 PostgreSQL
import sqlite3

class SimpleContentRepository:
    def __init__(self):
        self.conn = sqlite3.connect('autograph.db')  # ❌
```

**迁移步骤**：
1. 创建对应的 SQLAlchemy 模型（复用现有 `Content` 模型）
2. 使用 `base.py` 的泛型 Repository 基类
3. 更新路由中的注入点

#### `temp_result_repository.py` - sqlite3 直连 + db_manager 绕过

```python
# 问题：同时使用 sqlite3 和 db_manager
class TempResultRepository:
    def save(self, data: dict):
        # 使用 db_manager 绕过 ORM
        db = self.db_manager.get_db()
        db.execute("INSERT INTO temp_results ...")  # ❌
```

**迁移步骤**：
1. 创建 SQLAlchemy 模型 `TempResult`
2. 实现 Repository 使用 ORM
3. 添加事务支持

#### `trending_repository.py` - async 函数 + sync sqlite3

```python
# 问题：async 函数内部使用同步 sqlite3
async def get_trending_topics(self, limit: int = 10):
    conn = sqlite3.connect(...)  # ❌ 在 async 函数中使用同步操作
    cursor = conn.cursor()
```

**迁移步骤**：
1. 改用 `async_session` 
2. 使用 `await session.execute()`
3. 添加 PostgreSQL 兼容的 SQL 方言

---

### 2.3 P2 - 中优先级

#### 直接在路由中使用数据库

以下路由直接访问数据库，绕过了 Repository 层：

| 路由文件 | 问题 |
|----------|------|
| `routers/content.py` | 直接使用 `db_manager.execute()` |
| `routers/seo.py` | 直接使用 `get_db()` 执行 SQL |
| `routers/analytics.py` | 直接使用 `Session()` |

**迁移步骤**：
1. 为每个数据实体创建/完善 Repository
2. 路由只调用 Repository 方法
3. 禁止路由直接导入数据库连接

---

## 三、数据库模块关系

### 3.1 core/database.py vs core/database_config.py

```
backend/core/
├── database.py          # 主数据库模块（推荐使用）
│   ├── get_db()         # 依赖注入的会话生成器
│   ├── get_engine()     # 获取 SQLAlchemy 引擎
│   └── async_engine()   # 异步引擎
│
├── database_config.py   # 兼容层（保留但不推荐新代码使用）
│   ├── DatabaseManager  # 兼容旧代码的 db_manager
│   └── 支持 SQLite/PostgreSQL 切换
│
└── settings.py          # 配置管理
```

**决策**：
- 新代码统一使用 `database.py` 的 `get_db()`
- 旧 `db_manager` 代码逐步迁移到 Repository 模式
- 不再新增直接使用 `database_config.py` 的代码

---

## 四、迁移执行计划

### 阶段 1：P0 紧急修复 (1 周)

| 任务 | 负责人 | 验收标准 |
|------|--------|----------|
| 修复 `content_repository.py` | - | async/sync 一致，PostgreSQL 测试通过 |
| 修复 `trending_repository.py` | - | async/sync 一致 |
| 添加集成测试 | - | SQLite + PostgreSQL 双环境通过 |

### 阶段 2：P1 高优先级 (2 周)

| 任务 | 负责人 | 验收标准 |
|------|--------|----------|
| 重写 `simple_content_repository.py` | - | 使用 SQLAlchemy ORM |
| 重写 `temp_result_repository.py` | - | 使用 SQLAlchemy ORM |
| 清理 `database_config.py` | - | 移除未使用的 db_manager 方法 |

### 阶段 3：P2 中优先级 (持续)

| 任务 | 负责人 | 验收标准 |
|------|--------|----------|
| 路由层统一使用 Repository | - | 无直接 db_manager 调用 |
| Repository 测试覆盖率 > 70% | - | pytest 覆盖率报告 |

---

## 五、验证方法

### 5.1 SQLite 开发验证

```bash
cd backend
DATABASE_TYPE=sqlite python -m pytest tests/ -v
```

### 5.2 PostgreSQL 生产验证

```bash
cd backend
DATABASE_TYPE=postgresql DATABASE_URL="postgresql://user:pass@host:5432/test" \
  python -m pytest tests/ -v
```

### 5.3 迁移检查清单

每个迁移完成后验证：

- [ ] SQLite 模式下功能正常
- [ ] PostgreSQL 模式下功能正常
- [ ] 无新的同步/异步混用问题
- [ ] 单元测试通过
- [ ] 集成测试通过

---

## 六、参考文档

- [SQLAlchemy 2.0 异步文档](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [项目 Repository 基类](./backend/repositories/base.py)
- [数据库配置](./backend/core/database.py)

---

**最后更新**：2026-08-06
