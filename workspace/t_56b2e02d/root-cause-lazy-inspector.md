# BUG-TESTDIALECT-01 · 编排方根因定位（2026-11-22 18:35）

> 口径：本文件记录的是**编排方独立取证**，不是 worker 自述。
> 全部结论由最小复现脚本实测得出，非静态推理。

## 一、发现方式

编排方把三张卡的改动组合到隔离 worktree `.worktrees/verify-all3`，
在**真实 PostgreSQL 16** 下跑全量：

| 阶段 | 结果 |
|---|---|
| 修复前（develop `329d1389`） | `115 failed, 1351 passed` |
| + quota 卡 | — |
| + quota + collector 卡 | `16 failed, 1470 passed` |
| + quota + collector + dialect 卡（当时进度） | `15 failed, 1471 passed` |

剩余 15 条里，dialect 卡正在改的 `test_p1a_publish_consistency.py` 的 2 条
**始终失败** ⇒ 它的修复方向对该 2 条无效 ⇒ 需要独立定位真实根因。

## 二、真实根因：Inspector 惰性 + finally 里 DROP DATABASE

### 2.1 报错原文

```
psycopg2.OperationalError: connection to server at "127.0.0.1", port 55432 failed:
FATAL:  database "ag_fresh_531bea4326" does not exist
```

### 2.2 排除过的假设（都实测证伪）

| 假设 | 实测结果 | 结论 |
|---|---|---|
| `CREATE DATABASE` 没权限 | `agtest` 的 `rolcreatedb=t`、`rolsuper=t` | 证伪 |
| `CREATE DATABASE` 语句失败 | 独立脚本执行 → 库**确实被创建**（`exists after create: 1`） | 证伪 |
| DSN 里密码被 SQLAlchemy 脱敏成 `***` | `render_as_string(hide_password=False)` 已用；`make_url(...).password is not None` → True | 证伪 |
| alembic 解析 DSN 时选错库 | `resolve_db_url` 优先级：显式 sqlite > postgres URL > 显式 postgresql > 其它 URL；此处 URL 以 `postgres` 开头 ⇒ 走分支 2，返回的正是临时库 URL | 证伪 |
| alembic upgrade 把库 DROP 了 | 独立脚本：upgrade 前后 `exists: 1` | 证伪 |

### 2.3 最小复现（已实测）

```python
eng  = sa.create_engine(base.set(database=tmp_db))
insp = sa.inspect(eng)        # ← 惰性：此刻不建连接
# finally: DROP DATABASE "tmp_db"   → 报 ObjectInUse（inspect 的 engine 仍持有空闲连接）
insp.get_table_names()        # ← 此时才真正连库 → database does not exist
```

实测输出：

```
inspect created (lazy), no connection yet
finally DROP executed
→ sqlalchemy.exc.OperationalError: (psycopg2.errors.ObjectInUse)
  database "ag_fresh_8ff4670e82" is being accessed by other users
  DETAIL:  There is 1 other session using the database.
```

### 2.4 结论

`_fresh_alembic_inspector` 的 PG 分支执行顺序是：

```
CREATE DATABASE "ag_fresh_xxx"      # 成功
alembic upgrade head                 # 成功（迁移链完整跑通）
eng  = sa.create_engine(...tmp_db...)
insp = sa.inspect(eng)               # ← 惰性，不连库
eng.dispose(); return insp            # ← 返回惰性对象
finally: DROP DATABASE IF EXISTS     # ← 库在此被删
```

测试体第一次真正使用 `insp.get_table_names()` 时，库**已被 DROP**。

**为什么 SQLite 全绿是假绿**：SQLite 分支的临时文件在测试结束后**依然存在**
（tmp_path_factory 目录直到 session 结束才清理），Inspector 之后连接照样读得到
⇒ **SQLite 永远绿灯，PG 才暴露**。这正是「稳定≠正确」的教科书案例。

### 2.5 正确修法

必须让**实际元数据查询发生在 DROP 之前**（在 try 块内把
`get_table_names()` / `get_columns()` 等结果物化成 dict/list 返回），
**不得**返回惰性 Inspector 给测试体用。

## 三、给 worker 的 steer（已投递，2026-11-22 18:37）

- 立即停止对这两条做 SQL 方言修补；
- 按正确修法改造 Inspector，并要求 PG + SQLite 双侧验证 + 变异鉴别；
- 另外 3 个尚未覆盖的文件必须纳入：
  `test_p1a_resource_quota.py`(5)、`test_qa_r4_sql_portability.py`(1)、
  `test_keyword_domain_preexisting_bugs.py`(1)；
- `test_p1a_batch_operations_auth.py` 的 2 条**同样先定位根因，不要假设是方言问题**。

## 四、对「dialect 修复」整体方向的评估

编排方只读预审确认 worker 已做的方言适配**方向正确**（可保留）：
- `datetime('now')` → `CURRENT_TIMESTAMP`（标准 SQL，PG/SQLite 通用）
- `PRAGMA table_info` → `information_schema.columns`
- `ON CONFLICT DO UPDATE` 裸列名 → `quota_usage.usage_count` 前缀消歧

但这些**只解决了 115 条里的少数**；剩余失败的主因是上面第二类的
「惰性对象跨越生命周期」结构缺陷，与方言无关。

凭据一律 `[REDACTED]`。
