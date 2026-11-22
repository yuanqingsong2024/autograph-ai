# BUG-COLLECT-TZ-01 回归疑点 · 编排方实测判定（2026-11-22 17:45）

> **口径更正（撤回我先前的一句话）**：我最初判断失败 2 的实际值
> `'2026-11-23 09:45:14.069640'` 是「SQLite `CURRENT_TIMESTAMP` 默认格式」——
> **这是错的**。该值实际是 **PostgreSQL `timestamp without time zone` 的回读格式**
> （PG 把 ISO 串规范化成 `YYYY-MM-DD HH:MM:SS.ffffff` 并截断偏移）。
> 撤回理由：同一文件在 SQLite 下 `7 passed`、在真实 PG 下 `3 failed`，
> 格式差异正是 PG 的规范化行为。

## 实测对照（同一文件、同一 commit）

| 环境 | 命令 | 结果 |
|---|---|---|
| SQLite（默认） | `pytest tests/unit/test_temp_result_repository_tz.py -q -p no:randomly` | **7 passed** |
| 真实 PostgreSQL 16 | 同上 + `AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]` | **3 failed, 4 passed** |

⇒ worker 自报的「全量 SQLite 1476 passed」与实测一致，**worker 没有说谎**；
但这批用例**在 PG 下不自洽**，而缺陷本体正是 PG 相关。

## 三条失败的逐条判定

### 失败 1 `test_past_expiry_consistent_across_representations`
```
assert repo.is_session_expired(sid_cst) is True
AssertionError: assert False is True
```
用例插入三种表示（UTC `+00:00` / CST `+08:00` / naive-UTC），
期望三者判定一致为「已过期」。

在 PG 下：列是 `timestamp without time zone`，PG 按**列语义**解析并规范化，
回读值统一为 naive UTC 墙钟。`sid_cst` 那条在 PG 里存的是
「CST 墙钟字面量」⇒ 被 PG 当作 **UTC 墙钟**解释 ⇒ 绝对时刻比用例以为的**晚 8 小时**
⇒ 判定「未过期」。

⇒ **这是「往 PG 无时区列写入带偏移的 ISO 串」这一行为本身的语义歧义**，
不是判定逻辑错。旧实现同样会这样。
**注意**：这暴露一个更深的问题 —— 修复把写入侧改成 `datetime.now(timezone.utc)`，
在 PG 无时区列下写入的是 **UTC 墙钟**（正确）；
但若历史数据里存在 **本地墙钟**（旧实现写的 `datetime.now()` = CST 墙钟），
修复后会被当作 UTC 墙钟解读 ⇒ **存量数据会被误判为未过期 8 小时**。
**是否需要数据迁移，回归卡必须给出结论。**

### 失败 2 `test_create_writes_aware_utc_expiry_and_session_not_expired`
```
assert "+00:00" in stored
AssertionError: 写入的 expires_at 应带 UTC 偏移，实际: '2026-11-23 09:45:14.069640'
```
⇒ 在 **PG 下不可能成立**：PG 无时区列会截断偏移。
⇒ **用例断言与 PG 列语义不符**（用例本身没考虑 PG 的规范化）。

### 失败 3 `test_legacy_naive_compare_breaks_aware_row`
```
with pytest.raises(TypeError):
_legacy_is_session_expired(repo, sid)
Failed: DID NOT RAISE TypeError
```
`_legacy_is_session_expired` 里 `datetime.fromisoformat(row[0])`：
- SQLite：TEXT 保留 `+00:00` ⇒ aware ⇒ 与 `datetime.now()`(naive) 比较**抛 TypeError** ✅
- PG：回读为 naive ⇒ 与 naive 比较**不抛** ⇒ 变异模拟在 PG 下不成立 ❌

⇒ **变异鉴别用例在 PG 下失效**，因此这批用例对 PG 路径无鉴别力。

## 给回归卡的强制判定项

1. 逐条判定「用例设计错误」vs「实现缺陷」，给依据（读代码 + 实测）。
2. **必须核验存量数据语义**：旧实现写入的是**本地墙钟**（CST），
   修复后判定侧按 **UTC 墙钟**解读 ⇒ 存量行会被误判。
   需要明确：① 是否存在存量行；② 是否需要数据迁移；
   ③ 若不迁移，误判窗口是多少（8 小时）。
3. 修好的用例必须**在 PG 与 SQLite 两侧都成立**，且对旧实现**在 PG 下也能变红**
   （当前 `pytest.raises(TypeError)` 方案在 PG 下不成立，需换一种变异构造方式）。
4. 不得为了让「全绿」而删断言或放宽断言。

## 附：真实 PG 全量基线（编排方组合实测）

| 阶段 | 结果 |
|---|---|
| 修复前（develop `329d1389`） | `115 failed, 1351 passed` |
| 合并 quota + collector 后 | `16 failed, 1470 passed` |

凭据一律 `[REDACTED]`。
