# BUG-TESTDIALECT-01 · 修复交接：测试夹具的 SQLite 方言 + 惰性对象跨越生命周期

> 任务卡：`t_56b2e02d` · 执行者：@backend
> 分支：`wt/bug-testdialect-backend`（worktree `.worktrees/t_56b2e02d`）
> 提交：`6ed3dd7c`（第一批）+ `c8048281`（第二批）
> 口径：本文件记录的是**worker 自述 + 本人实跑输出**；编排方另有独立取证
> （`workspace/t_56b2e02d/root-cause-lazy-inspector.md`）。

---

## 一、结论摘要

本卡在真实 PostgreSQL 16 下暴露的失败，**根因不是单一的「SQL 方言」**，而是**四类**
测试层结构性缺陷。它们有一个共同特征：**在 SQLite（默认测试环境）下全部是假绿** ——
SQLite 的宽松默认行为让这些用例永远不会红，于是「稳定」长期掩盖着「用例根本没跑到被测逻辑」。

| # | 根因类别 | 表现 | 涉及文件 |
|---|---|---|---|
| 1 | **SQL 方言** | `datetime('now')` / `PRAGMA table_info` / `datetime('now', ?)` / `ON CONFLICT` 裸列名歧义 | 6 个（见 §2.1） |
| 2 | **惰性对象跨越生命周期** | `sa.inspect(engine)` 是惰性的，首次查询才连库，而 PG 临时库在 `finally` 里已被 DROP | `test_p1a_publish_consistency.py` |
| 3 | **外键强制差异** | SQLite `PRAGMA foreign_keys` 默认 OFF；PG 强制 ⇒ 夹具引用不存在的行直接炸 | `test_p1a_batch_operations_auth.py`、`test_p1a_resource_quota.py`、`test_keyword_domain_preexisting_bugs.py` |
| 4 | **自增序列 + 跨轮次残留** | 显式 id 插行撞 PG 序列；固定 `content_id` 在复用库上累积 | `test_qa_r4_sql_portability.py` 等 |

**业务代码零改动**（全部改动只落在 `backend/tests/`）。

---

## 二、逐文件改动说明

### 2.1 第一批（`6ed3dd7c`）—— 方言适配 + Inspector 物化

#### `backend/tests/unit/test_p1a_batch_operations_auth.py`
- `datetime('now')` → `CURRENT_TIMESTAMP`（4 处，标准 SQL，PG/SQLite 通用）
- `_seed_publish_record` 带 `content_id` 时**自动补齐** `generated_contents` 行
  （PG 强制 `fk_publish_records_content_id_generated_contents`；SQLite 不强制 ⇒ 永不暴露）
- `_seed_generated_content` 加 `ON CONFLICT(id) DO NOTHING`（幂等，避免与其它用例撞主键）

#### `backend/tests/unit/test_p1b_quota_usage.py`
- 新增 `_table_column_names()`：`PRAGMA table_info` → `information_schema.columns`（按方言分支）
- `datetime('now')` → `CURRENT_TIMESTAMP`（3 处）
- `ON CONFLICT … DO UPDATE SET usage_count = usage_count + excluded.usage_count`
  → `quota_usage.usage_count + excluded.usage_count`
  （PG 的 DO UPDATE 中裸列名在目标表/excluded 之间**歧义**，SQLite 宽容；与业务侧
  `quota_engine.py` 的既有写法对齐）
- `test_alembic_single_head_and_upgrade_isolated_db` 按方言分支：
  SQLite 走临时文件库（原口径）；PG 走**一次性临时库**（`SQLITE_DATABASE_FILE` 在 PG 下被
  `resolve_db_url` 忽略，直接改临时文件无效 ⇒ 否则 alembic 会 upgrade 到当前测试库）

#### `backend/tests/unit/test_qa_r2_batch_publish_status.py`
- `datetime('now')` → `CURRENT_TIMESTAMP`（2 处）
- teardown **先删 `publish_records` 再删 `users`**（PG 强制 `publish_records.user_id` FK；
  router 流程会写 publish_records 行）

#### `backend/tests/unit/test_p1b_org_unification.py`
- `datetime('now')` → `CURRENT_TIMESTAMP`
- `datetime('now', ?)`（SQLite 专有 modifier 语法，PG 不支持）→ **Python 参数化**
  `datetime.now(timezone.utc) - timedelta(seconds=…)`，UTC 语义与 SQLite 一致

#### `backend/tests/unit/test_p1b_keyword_quota.py`
- `datetime('now')` → `CURRENT_TIMESTAMP`
- `PRAGMA table_info(saved_keywords)` → 复用 `_table_column_names()`

#### `backend/tests/unit/test_p1a_publish_consistency.py`（★ 核心）
- **根因 2 的修复**：新增 `_MaterializedInspector` + `_materialize_inspector()`。
  把 `get_table_names()` / `get_columns()` / `get_indexes()` 的结果在 **DROP 之前**
  物化成 dict/list 返回，**不再把惰性 Inspector 交给测试体**。
  - PG 分支：`try` 内物化 → `finally` 才 DROP
  - SQLite 分支：同样物化（口径统一，不留「SQLite 走老路」的假绿入口）
- `PRAGMA table_info(publish_records)` → `information_schema`（复用 `_table_column_names`）
- `INSERT OR IGNORE` → `INSERT … ON CONFLICT(id) DO NOTHING`（PG 无 `INSERT OR IGNORE`）
- `datetime('now')` → `CURRENT_TIMESTAMP`
- FK 顺序修正：`organizations` 必须先于 `users`；ghost user 必须显式存在
  （`publish_records.user_id` 有 FK）
- `content_id` 指向不存在的 `generated_contents` 行 → 改 NULL（content_id 仅是查询锚点，
  断言改按 `user_id`）

### 2.2 第二批（`c8048281`）—— FK / 序列 / 跨轮次残留

#### `backend/tests/unit/_dialect_compat.py`（**新增**，测试层公共助手）
集中处理三处方言默认差异，供各测试文件复用：
- `table_column_names(table)` —— PRAGMA / information_schema 分支
- `bump_pg_sequence(table, col)` —— PG 序列推进（SQLite 无序列 ⇒ 跳过）
- `ensure_user(uid, org_id)` / `ensure_generated_content(cid, uid, org_id)` —— FK 目标行补齐

#### `backend/tests/unit/test_p1a_resource_quota.py`（5 条失败的根因）
- **根因 3**：`_seed_members` 原用随机 uid 直接插 `organization_members`
  ⇒ PG `organization_members_user_id_fkey` ForeignKeyViolation
  ⇒ 改为先 `_ensure_user(uid, org_id)` 再插成员行
- `_seed_websites` / `_seed_publish` 原硬编码 `user_id=1`
  ⇒ PG `brand_profiles_user_id_fkey` / `publish_records_user_id_fkey` 炸
  ⇒ 改为 `_fixture_user_id(org_id)`（随 org 唯一 + 先建 users 行）
- `_seed_publish` 的 `content_id` 指向不存在的 `generated_contents`
  ⇒ PG `fk_publish_records_content_id_generated_contents` 炸
  ⇒ 改为 `_ensure_generated_content(cid, uid, org_id)` 先补内容行
- **根因 4**：夹具用**显式 id** 插 `users` ⇒ PG 的 `users_id_seq` 仍在 1,2,3…
  ⇒ 后续任何自增插入撞主键（`UniqueViolation: duplicate key value violates unique
  constraint "users_pkey"`）⇒ 加 `_bump_pg_sequence`（留 1000 间隙）

#### `backend/tests/unit/test_qa_r4_sql_portability.py`（1 条失败的根因）
- `test_tag_relation_insert_is_idempotent` 原本用**固定 `content_id=987654`**，
  而唯一约束是 `(content_id, tag_id)`、每次新建的 `tag_id` 都不同
  ⇒ PG **复用测试库**（跨轮次累积）时，历史行被一起 COUNT 进来 → `n == 4`（应为 1）。
  SQLite 临时库每轮全新 ⇒ 从不暴露。
  ⇒ 改为每次用**唯一 `content_id`**（断言与被测语义不变）

#### `backend/tests/unit/test_keyword_domain_preexisting_bugs.py`（1 条失败的根因）
- `_mk_user(suffix)` 原本只构造内存 dict，`users` 表里**没有该行**
  ⇒ 被测端点落 `geo_citability_runs` 历史时 PG `geo_citability_runs_user_id_fkey` 炸
  ⇒ 500 ⇒ 用例根本没跑到「净退 1 次」的断言
  ⇒ 改为先把 users 行补齐（`organization_id` 留 NULL ⇒ 配额口径仍是 `user:{id}` + free，
  **被测语义不变**）

---

## 三、真实 PostgreSQL 侧运行结果

### 3.1 环境
```
PostgreSQL 16.15 on aarch64-unknown-linux-musl
127.0.0.1:55432（测试容器）
DSN: postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]
```
> 库名必须含 `test` / `ag_test` / `_test`，否则 `reset_quota_engine_for_tests` 的
> 生产库保护守卫会 fail-fast（`RuntimeError: AG_TEST_DATABASE_URL 不含显式测试标识`）。

### 3.2 命令
```bash
cd backend && env -u PYTHONPATH PYTHONPATH= \
  AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED] \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
```

### 3.3 结果

| 阶段 | 结果 |
|---|---|
| 修复前基线（编排方实测） | `115 failed, 1351 passed` |
| 本卡第一批提交（编排方独立实测） | `13 failed, 1474 passed, 8 skipped, 2 xfailed` |
| **本卡最终（本人实跑）** | **`3 failed, 1484 passed, 8 skipped, 2 xfailed, 55 warnings in 88.46s`** |

剩余 3 条**不属于本卡**（编排方已归档，属 collector 卡 `t_8aabf6b7` 的 PG 自洽性问题）：
```
tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_past_expiry_consistent_across_representations
tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_create_writes_aware_utc_expiry_and_session_not_expired
tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_naive_compare_breaks_aware_row
```
（这三个文件**本卡零改动**。）

### 3.4 本卡负责的 9 个文件（PG 定向）
```bash
cd backend && env -u PYTHONPATH PYTHONPATH= \
  AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED] \
  <venv>/bin/python -m pytest \
  tests/unit/test_p1a_publish_consistency.py \
  tests/unit/test_p1a_batch_operations_auth.py \
  tests/unit/test_p1b_quota_usage.py \
  tests/unit/test_qa_r2_batch_publish_status.py \
  tests/unit/test_p1b_org_unification.py \
  tests/unit/test_p1b_keyword_quota.py \
  tests/unit/test_p1a_resource_quota.py \
  tests/unit/test_qa_r4_sql_portability.py \
  tests/unit/test_keyword_domain_preexisting_bugs.py \
  -q --tb=line -p no:randomly
```
```
100 passed, 12 warnings in 17.23s
```

---

## 四、SQLite（默认环境）侧运行结果 —— 未回归

### 4.1 命令
```bash
cd backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
```

### 4.2 结果（改动前后**逐条一致**）

| 阶段 | 结果 |
|---|---|
| 改动**前**基线（`git stash` 后本人实跑） | `9 failed, 1476 passed, 10 skipped, 2 xfailed` |
| 改动**后** | `9 failed, 1476 passed, 10 skipped, 2 xfailed, 55 warnings in 72.31s` |

9 条失败全部是 **PG-only 集成用例在 SQLite 下的 fail-fast**（设计如此，非回归）：
```
tests/integration/test_pgwrite_execute_query_commit.py  (3)
  → Failed: 本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test），
    SQLite 的 autocommit 行为不会暴露 execute_query 无 commit 缺陷。当前 db_type='sqlite'
tests/integration/test_pgwrite_retain_tz.py             (6)
```
> 这两个文件**本卡零改动**；在 PG 侧它们全部通过（见 §3.3 的 1484 passed）。

---

## 五、变异鉴别力验证（证明用例没被「改废」）

### 变异 1：Inspector 物化 → 改回惰性 Inspector
把 `test_p1a_publish_consistency.py` PG 分支改回：
```python
eng = sa.create_engine(base.set(database=tmp_db))
insp = sa.inspect(eng)
eng.dispose()
return insp          # ← 惰性对象跨越生命周期
```
**PG 侧实测：**
```
FAILED tests/unit/test_p1a_publish_consistency.py::test_alembic_head_has_publish_org_id_column
FAILED tests/unit/test_p1a_publish_consistency.py::test_alembic_publish_org_id_column_nullable_and_indexed
2 failed, 8 passed in 7.63s
```
⇒ 修复点有鉴别力（改回旧形态**必红**）。

### 变异 2：方言修复 → 改回 `datetime('now')`
把 5 个文件里的 `CURRENT_TIMESTAMP` 全部改回 `datetime('now')`：
**PG 侧实测：21 条变红**（原缺陷签名回归）
```
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_cannot_delete_other_users_record
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_cannot_publish_other_users_content
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_forged_options_user_id_ignored
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_delete_own_record_succeeds
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_partial_success_own_and_other_mixed
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_delete_own_record_releases_monthly_quota
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota
FAILED tests/unit/test_p1a_batch_operations_auth.py::test_can_delete_same_org_members_record
FAILED tests/unit/test_p1b_quota_usage.py::test_quota_usage_unique_constraint_on_subject_feature_month
FAILED tests/unit/test_p1b_quota_usage.py::test_month_rollover_creates_new_row
FAILED tests/unit/test_qa_r2_batch_publish_status.py::test_unconfigured_platforms_counts_match_failed_status
FAILED tests/unit/test_qa_r2_batch_publish_status.py::test_router_top_level_success_false_when_failed
FAILED tests/unit/test_p1b_org_unification.py::test_multi_org_user_both_paths_same_org
FAILED tests/unit/test_p1b_org_unification.py::test_get_user_org_by_db_returns_real_plan
FAILED tests/unit/test_p1b_keyword_quota.py::（9 条）
… 共 21 条
```
⇒ 方言修复有鉴别力。

### 变异 3：FK 目标行补齐 → 移除
（见 §3.3 的失败历史：移除前 5 条 seat + 2 条 batch_ops + 1 条 keyword 在 PG 下
ForeignKeyViolation / UniqueViolation 变红）

> 所有变异均已 `git checkout` 还原，仓库当前状态 = 修复后。

---

## 六、逐条归属说明（编排方 13 条清单）

| 用例 | 归属 | 本卡处置 |
|---|---|---|
| `test_p1a_publish_consistency.py::test_alembic_head_has_publish_org_id_column` | **本卡** | 根因 2（惰性 Inspector）→ 物化修复 |
| `test_p1a_publish_consistency.py::test_alembic_publish_org_id_column_nullable_and_indexed` | **本卡** | 同上 |
| `test_p1a_batch_operations_auth.py::test_delete_own_record_releases_monthly_quota` | **本卡** | 根因 3（FK content_id）→ 补 generated_contents 行 |
| `test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota` | **本卡** | 同上 |
| `test_p1a_resource_quota.py::TestSeatQuota::*`（5 条） | **本卡** | 根因 3+4（FK organization_members.user_id / 序列） |
| `test_p1a_resource_quota.py::TestPublishQuota::test_publish_at_limit_rejects_next` | **本卡** | 同上 |
| `test_qa_r4_sql_portability.py::test_tag_relation_insert_is_idempotent` | **本卡** | 根因 4（固定 content_id 跨轮次累积）→ 唯一化 |
| `test_keyword_domain_preexisting_bugs.py::test_geo_score_text_error_path_refunds_quota_exactly_once` | **本卡** | 根因 3（FK geo_citability_runs.user_id）→ 补 users 行 |
| `test_temp_result_repository_tz.py::*`（3 条） | **不属于本卡** | collector 卡 `t_8aabf6b7` 范围，**本卡零改动** |

---

## 七、涉及路径（改动清单）

```
backend/tests/unit/_dialect_compat.py                        （新增，测试层公共助手）
backend/tests/unit/test_p1a_publish_consistency.py           （方言 + Inspector 物化）
backend/tests/unit/test_p1a_batch_operations_auth.py         （方言 + FK 目标行）
backend/tests/unit/test_p1a_resource_quota.py                （FK + PG 序列）
backend/tests/unit/test_p1b_quota_usage.py                   （方言 + PG 临时库分支）
backend/tests/unit/test_p1b_org_unification.py               （方言：modifier 语法参数化）
backend/tests/unit/test_p1b_keyword_quota.py                 （方言）
backend/tests/unit/test_qa_r2_batch_publish_status.py        （方言 + teardown 顺序）
backend/tests/unit/test_qa_r4_sql_portability.py             （content_id 唯一化）
backend/tests/unit/test_keyword_domain_preexisting_bugs.py   （FK users 目标行）
```
**业务代码（`backend/services/`、`backend/core/`、`backend/routers/`）零改动。**

---

## 八、如何验证（复现步骤）

```bash
# 1) 取分支
cd /Volumes/software/new-code/autograph.ai
git fetch && git checkout wt/bug-testdialect-backend   # 或在隔离 worktree 里

# 2) 起一个真实 PG 16 测试库（库名须含 test/ag_test/_test）
docker --context orbstack run -d --name ag-pgtest \
  -e POSTGRES_PASSWORD=[REDACTED] -e POSTGRES_USER=[REDACTED] -e POSTGRES_DB=[REDACTED] \
  -p 55432:5432 postgres:16-alpine

# 3) PG 全量
cd backend && env -u PYTHONPATH PYTHONPATH= \
  AG_TEST_DATABASE_URL=postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED] \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
#   期望：3 failed（collector 卡）+ 1484 passed

# 4) SQLite 全量
cd backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
#   期望：9 failed（PG-only 用例 fail-fast）+ 1476 passed（与基线一致）
```

---

## 九、风险 / 未做项

1. **`test_temp_result_repository_tz.py` 的 3 条**未处理 —— 属 collector 卡范围，
   本卡**刻意不动**以免与回归卡裁决冲突（编排方 18:08 / 18:38 明确要求）。
2. **`_dialect_compat.py` 是新文件**，放在 `backend/tests/unit/` 下（该目录**无**
   `__init__.py` ⇒ 用 `backend.tests.unit._dialect_compat` 绝对导入路径引用；
   `tests/__init__.py` 存在，故 `backend.tests` 可解析）。若下游有目录级
   `__init__.py` 调整，需复核导入路径。
3. **PG 序列推进**（`_bump_pg_sequence`）会 `setval` 到 `MAX(id)+1000` ——
   在**复用的 PG 测试库**上会持续推高序列（幂等、无害，仅 id 变稀疏）。
   SQLite 侧完全跳过。
4. **`test_qa_r4_sql_portability.py` 的 `content_id` 改为随机**（900000000+uuid%9e8）
   —— 断言强度不变（仍断言「同一 (content_id, tag_id) 插两次只有 1 行」），
   但不再使用固定魔数 987654。
5. **未改任何业务代码**；若后续发现真实业务缺陷（而非测试层缺陷），按卡片口径
   应另开派单而非在本卡硬改。
6. 本卡**未新增**「故意失败断言」型用例；鉴别力通过 §5 的**变异回滚实测**证明
   （改回旧写法 ⇒ PG 下必红），符合卡片「变异鉴别力」口径。
7. **测试库残留**（无害，容器为一次性）：本人在 `127.0.0.1:55432` 上建了
   `agtest_t56`（本卡专用测试库）与 `ag_dialect_t56`（首次尝试，库名不含测试标识
   被守卫拦下，实际未建成功）。容器随编排方环境回收而销毁。
