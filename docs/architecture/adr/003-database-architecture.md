# ADR-003: 数据库架构设计

## 状态

已接受

## 日期

2024-01-16

## 背景

Autograph.ai 需要设计一个灵活的数据库架构，支持不同的部署场景：
- 开发环境需要零配置、快速启动
- 单机部署需要轻量级解决方案
- 生产环境需要高性能、高可用
- 需要支持数据迁移和备份
- 需要统一的数据访问接口

## 决策

采用 **双数据库支持架构**：
- **SQLite**: 用于开发环境和单机部署
- **PostgreSQL**: 用于生产环境和多用户场景
- **统一数据库管理器**: 提供统一的数据访问接口
- **SQLAlchemy ORM**: 作为数据访问层

## 考虑的方案

### 方案 1: 仅使用 PostgreSQL

**优点:**
- 功能强大，性能优秀
- 支持高并发
- 丰富的数据类型
- 完善的事务支持

**缺点:**
- 需要额外安装和配置
- 开发环境启动复杂
- 单机部署过于重量级
- 增加部署复杂度

### 方案 2: 仅使用 SQLite

**优点:**
- 零配置，开箱即用
- 轻量级，适合单机部署
- 文件数据库，易于备份
- 跨平台支持好

**缺点:**
- 并发性能有限
- 不适合多用户场景
- 缺少某些高级特性
- 生产环境可靠性不足

### 方案 3: 双数据库支持 (选中)

**优点:**
- 灵活适应不同场景
- 开发环境零配置
- 生产环境高性能
- 统一的代码接口
- 易于迁移和切换

**缺点:**
- 需要维护两套数据库配置
- 需要确保 SQL 兼容性
- 增加测试复杂度

### 方案 4: NoSQL (MongoDB)

**优点:**
- 灵活的文档模型
- 水平扩展容易
- 适合非结构化数据

**缺点:**
- 缺少事务支持（早期版本）
- 学习曲线较陡
- 不适合关系型数据
- 生态系统相对较小

## 后果

### 正面影响

1. **开发体验优秀**
   - SQLite 零配置，快速启动
   - 开发者无需安装数据库
   - 易于调试和测试

2. **部署灵活**
   - 单机部署使用 SQLite，简单快速
   - 生产环境使用 PostgreSQL，性能可靠
   - 支持 Electron 桌面应用

3. **统一接口**
   - 通过 UnifiedDatabaseManager 统一访问
   - 业务代码无需关心底层数据库
   - 易于切换和迁移

4. **性能优化**
   - 根据场景选择合适的数据库
   - PostgreSQL 支持读写分离
   - 支持连接池优化

### 负面影响

1. **维护成本**
   - 需要维护两套数据库配置
   - 需要确保 SQL 语句兼容
   - 测试需要覆盖两种数据库

2. **功能限制**
   - 需要使用两者都支持的特性
   - 某些 PostgreSQL 高级特性无法使用
   - SQL 方言差异需要处理

3. **迁移复杂度**
   - 从 SQLite 迁移到 PostgreSQL 需要工具
   - 数据导入导出需要额外处理

### 风险

1. **SQL 兼容性问题**
   - 某些 SQL 语句可能不兼容
   - 数据类型差异可能导致问题

2. **性能差异**
   - SQLite 和 PostgreSQL 性能特性不同
   - 需要针对性优化

3. **数据一致性**
   - 迁移过程可能出现数据丢失
   - 需要完善的备份机制

### 缓解措施

1. **使用 ORM**
   - SQLAlchemy 抽象数据库差异
   - 使用标准 SQL 语法
   - 避免使用数据库特定特性

2. **完善测试**
   - 在两种数据库上运行测试
   - 测试数据迁移流程
   - 性能测试

3. **提供迁移工具**
   - 开发数据导入导出工具
   - 提供迁移脚本
   - 文档化迁移流程

4. **监控和日志**
   - 记录数据库操作日志
   - 监控性能指标
   - 及时发现问题

## 技术实现

### 统一数据库管理器

```python
class UnifiedDatabaseManager:
    def __init__(self):
        self.db_type = os.getenv("DATABASE_TYPE", "sqlite")
        if self.db_type == "sqlite":
            self.engine = create_engine("sqlite:///database/autograph_ai.db")
        else:
            self.engine = create_engine(os.getenv("DATABASE_URL"))
    
    def execute_query(self, query, params=None):
        # 统一的查询接口
        pass
    
    def execute_update(self, query, params=None):
        # 统一的更新接口
        pass
```

### 环境配置

```bash
# 开发环境 (.env)
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///database/autograph_ai.db

# 生产环境 (.env.production)
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://user:pass@localhost:5432/autograph
```

### 数据迁移

使用 Alembic 进行数据库迁移：

```bash
# 生成迁移脚本
alembic revision --autogenerate -m "Initial migration"

# 执行迁移
alembic upgrade head
```

## 数据库选择指南

| 场景 | 推荐数据库 | 原因 |
|------|-----------|------|
| 本地开发 | SQLite | 零配置，快速启动 |
| 单用户桌面应用 | SQLite | 轻量级，易于分发 |
| 小型团队（<10人） | SQLite | 简单够用 |
| 生产环境 | PostgreSQL | 高性能，高可用 |
| 多用户 SaaS | PostgreSQL | 并发支持好 |
| 大数据量（>1GB） | PostgreSQL | 性能更好 |

## 相关决策

- ADR-002: 后端框架选择 (FastAPI + SQLAlchemy)
- ADR-006: API 设计模式
- ADR-007: 部署策略

## 参考资料

- [SQLite 官方文档](https://www.sqlite.org/docs.html)
- [PostgreSQL 官方文档](https://www.postgresql.org/docs/)
- [SQLAlchemy 文档](https://docs.sqlalchemy.org/)
- [Alembic 迁移工具](https://alembic.sqlalchemy.org/)
- [SQLite vs PostgreSQL 对比](https://www.sqlite.org/whentouse.html)
