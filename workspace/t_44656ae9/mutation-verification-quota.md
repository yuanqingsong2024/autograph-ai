# 编排方独立变异验证 · BUG-QUOTA-PG-01 回归鉴别力

> 时间：2026-11-22 18:50
> 验证人：编排方（orchestrator），独立于修复卡 worker
> 目的：证明 quota 回归用例**对目标缺陷有鉴别力**（铁律③ / 铁律④）

## 1. 方法

在隔离 worktree `.worktrees/verify-mutate-quota`（基于 develop `6e37856c`）上：

1. **基线**：不改代码，真实 PostgreSQL 16 跑
   `backend/tests/integration/test_pgwrite_quota_param_binding.py`
2. **变异**：把修复点改回修复前行为
3. **判据**：基线绿 ⇒ 变异必须红；变异后仍绿 ⇒ 用例无效

## 2. 变异内容

`backend/services/quota_engine.py`（`db_query_rows` 的 PG 分支）：

```python
# 修复后（保留）
param_dict = {f"param_{i}": p for i, p in enumerate(params)}
formatted_sql = sql
for i in range(len(params)):
    formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)
rows = session.execute(text(formatted_sql), param_dict)

# 变异（退回修复前）
rows = session.execute(text(sql), params)  # MUTANT
```

## 3. 实测结果

### 基线（期望绿）

```
collected 4 items
backend/tests/integration/test_pgwrite_quota_param_binding.py ....       [100%]
========================= 4 passed, 1 warning in 2.15s =========================
RC=0
```

### 变异（期望红）

```
FAILED ...::TestDbQueryRowsParamBindingOnPostgresql::test_fixed_code_reads_rows_with_qmark_list
FAILED ...::TestDbQueryRowsParamBindingOnPostgresql::test_mutation_revert_to_list_passing_goes_red
FAILED ...::TestDbQueryRowsParamBindingOnPostgresql::test_quota_gate_consume_or_raise_on_pg_not_500
=========================== 3 failed, 1 passed, 1 warning in 2.16s ====================
RC=1
```

错误签名与原始缺陷**完全一致**：

```
sqlalchemy.exc.ArgumentError: List argument must consist only with dictionaries
```

（原始线上签名：`ArgumentError: List argument must consist only with dictionaries`）

### 结论

| 判据 | 结果 |
|---|---|
| 基线绿 | ✅ 4 passed, RC=0 |
| 变异红 | ✅ 3 failed, RC=1 |
| 错误签名与原缺陷一致 | ✅ |
| **该用例有鉴别力** | ✅ **成立** |

## 4. 附带发现

变异后的失败日志里同时出现
`feature=citation_check: List argument must consist only with dictionaries`
⇒ 说明该缺陷**不只影响 quota 引擎**，同一转换逻辑的其它调用方
（如 citation_check 链路）也受影响。修复点选在 `quota_engine.db_query_rows`
的通用 PG 分支上 ⇒ 覆盖面正确。

## 5. 边界

- 本验证**只覆盖 quota 卡的回归用例**，不构成对 collector 卡 / dialect 卡的
  鉴别力结论（那两张卡需由独立回归卡各自出变异证据）。
- 变异仅在隔离 worktree 进行，已 `git worktree remove --force` 清理，
  **未污染主仓 develop**。
- DSN 一律 `[REDACTED]`。
