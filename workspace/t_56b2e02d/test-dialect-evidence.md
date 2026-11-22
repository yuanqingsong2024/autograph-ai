# BUG-TESTDIALECT-01 · 实测证据（orchestrator 于 2026-11-22 采集）

## 取数环境
- commit：`329d1389`（develop）· worktree `.worktrees/verify-develop`
- 真实 PostgreSQL 16（临时容器，127.0.0.1:55432），**未使用 SQLite**
- 命令：
  ```
  cd backend && env -u PYTHONPATH PYTHONPATH= \
    AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED] \
    <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
  ```
- 结果：`115 failed, 1351 passed, 8 skipped, 2 xfailed`（69.16s）

## 根因分离（关键：不止一个根因）

用 `--tb=line` 提取错误签名并计数：

| 计数 | 错误签名 |
|---|---|
| 18 | `List argument must consist only of dictionaries` |
| 2 | `psycopg2.errors.UndefinedFunction: function datetime(unknown) does not exist` |

⇒ **两个独立根因**：
- 根因 1 = BUG-QUOTA-PG-01（`quota_engine.py:54` 参数绑定）→ 卡 `t_44656ae9`
- 根因 2 = **测试夹具层 SQLite 方言** → 本卡 `t_56b2e02d`

## 根因 2 的现场报错

```
psycopg2.errors.UndefinedFunction: function datetime(unknown) does not exist
LINE 1: ... (997300001, 'bo_user_997300001', 'x', 997300100, datetime('...
SQL: INSERT INTO users (id, username, password_hash, organization_id, created_at, updated_at)
     VALUES (%(param_0)s, %(param_1)s, %(param_2)s, %(param_3)s, datetime('now'), datetime('now'))
     ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id
```

两类问题并存：
1. **占位符**：夹具写 `?`（SQLite 风格）；注意报错 SQL 里已是 `%(param_0)s`
   —— 说明占位符转换本身已生效，**炸的是 `datetime('now')` 这个函数**；
2. **时间函数**：`datetime('now')` 是 SQLite 专有，PG 里应写 `NOW()` / `CURRENT_TIMESTAMP`。

## 受影响文件（`grep -rn "datetime('now')" backend/tests`）

| 文件 | 处数 |
|---|---|
| `backend/tests/unit/test_p1a_batch_operations_auth.py` | 4 |
| `backend/tests/unit/test_p1a_publish_consistency.py` | 4 |
| `backend/tests/unit/test_p1b_quota_usage.py` | 3 |
| `backend/tests/unit/test_qa_r2_batch_publish_status.py` | 2 |
| `backend/tests/unit/test_p1b_org_unification.py` | 1 |
| `backend/tests/unit/test_p1b_keyword_quota.py` | 1 |

## 危害说明（为什么这张卡不是「小事」）

这些用例在真实 PG 下**在 INSERT 阶段就炸**，**根本没执行到被测逻辑**。
因此：
- 红灯**不一定是业务缺陷**（可能只是夹具坏了）；
- 绿灯也**不可信**（被测路径一次都没跑到）。

也就是说，在修好夹具之前，这批用例对 PG 路径**没有任何鉴别力**。

## 已有先例（说明这是「只修一面」的缺口）

业务侧早已修过同类问题，`backend/services/quota_engine.py:654` 留有注释：

```
# 避免 SQLite 专用 datetime('now') 在 PG 上炸
```

即：**业务侧修了，测试侧没修**。这类缺口最容易在「全量绿」的表象下被漏掉。

## 处置要求（见卡 body）

- 夹具必须**同时兼容 SQLite 与 PostgreSQL**（SQLite 仍是默认测试环境，不得回归）。
- 两侧都要给出实际命令与输出。
- 必须做**变异鉴别力**：证明用例真的跑到了被测逻辑。

凭据一律 `[REDACTED]`。
