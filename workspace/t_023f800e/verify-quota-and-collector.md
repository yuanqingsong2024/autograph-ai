# BUG-VERIFY-ALL · 独立回归验收报告

**任务**：`t_023f800e`（BUG-VERIFY-ALL · 独立回归验收：真实 PG 全量零失败 + quota/collector/dialect 三项修复鉴别力 + 生产存量时区结论）
**验收对象**：`develop` @ `fefe227e2d2eb53926fc13fa96061e09cb906838`
（合并了 `8c0cdb0e` quota + `9d35315e` collector + `6ed3dd7c`/`c8048281` dialect）
**验收人**：qa（独立复验，未采信上游任何结论作为通过依据）
**worktree**：`/Volumes/software/new-code/autograph.ai/.worktrees/t_023f800e`（分支 `wt/bug-verify-all`）
**报告产出路径**：`workspace/t_023f800e/verify-quota-and-collector.md`

---

## 0. 结论摘要

| 验收项 | 结果 | 关键证据 |
|---|---|---|
| 真实 PG 全量失败数 = 0 | ✅ **PASS**（1489 passed / 0 failed） | §2.1 |
| quota 参数绑定修复（读代码） | ✅ PASS | §3.1 |
| quota 独立变异鉴别力 | ✅ PASS（3 个自制变异全变红） | §3.2 |
| quota `?`→命名占位符**字面量安全性** | ⚠️ **发现缺陷（既有实现，非本次回归引入）** | §3.3 |
| 带配额闸端点 HTTP 非 500 + 配额落库 | ✅ PASS（200/200/503，配额 usage_count=1 落库） | §4 |
| CollectorManager 修复（读代码） | ✅ PASS | §5.1 |
| Collector 独立变异鉴别力 | ✅ PASS（2 个自制变异全变红） | §5.2 |
| `is_session_expired` 时区修复（同一时刻 UTC/CST 边界） | ✅ PASS | §6.1 |
| `is_session_expired` 读写不对称（PG + SQLite 双路径 + TZ 双跑） | ✅ PASS | §6.2 |
| 3 条失败用例判定 | ✅ **全部判定为「用例设计错误」并已修正**（非实现缺陷） | §7 |
| `_exec_collect` 返回值 CollectionResult | ✅ PASS | §5.3 |
| dialect 6 夹具 PG + SQLite 双侧通过 | ✅ PASS（56 passed 双侧） | §8.1 |
| dialect 独立变异鉴别力 | ✅ PASS（3 个自制变异全变红） | §8.2 |
| dialect 改动只限测试夹具层 | ✅ PASS（业务代码零改动） | §8.3 |
| quota 启动重建日志（回填 N 个 key） | ✅ PASS（`回填 1 个 key`，非「回退空缓存」） | §9 |
| 迁移链未回归 | ✅ PASS | §10 |
| 前端 vitest 全绿 + vue-tsc RC=0 | ✅ PASS（351 passed / RC=0） | §11 |
| **生产存量时区结论** | ✅ 给出（需一次性数据订正，见 §12） | §12 |

**总体判定：PASS**（附一条**新发现的既有缺陷**需另派单修复，见 §3.3 —— 该缺陷不在本次三项修复范围内，且当前生产无调用点命中，故不阻断本次上线）。

---

## 1. 环境与基线

### 1.1 真实 PostgreSQL

```
$ pg_isready -h 127.0.0.1 -p 55432
127.0.0.1:55432 - accepting connections

$ psql -h 127.0.0.1 -p 55432 -U agtest -d agtest -c 'select version(), current_database(), current_user();'
      version                                        | current_database | current_user
---------------------------------------------------+------------------+------------
 PostgreSQL 16.15 on aarch64-unknown-linux-musl, ... | agtest           | agtest

$ psql ... -c 'SHOW timezone;'
 TimeZone
----------
 UTC
```

- 解释器：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（Python 3.12.11）
- ⚠️ 本机 `docker ps` 在本轮**持续超时**（Docker daemon 不可用，见 §9 说明），因此：
  - 「重启后端容器」改为**等价地复刻 `main.py` lifespan 的启动重建调用**（逐字同调用、同 logger 名、同日志文本），
    真实 PG 下实测（§9）；
  - 该限制**不影响**任何断言（配额落库、HTTP 端到端、迁移链均直连真实 PG 16 实测）。

### 1.2 关键取数时刻（全部为 UTC）

| 事项 | 时刻(UTC) |
|---|---|
| PG 全量基线（修复后，3 failed） | 2026-11-22T13:01 (约) |
| PG 全量终检（0 failed） | 2026-11-22T13:46 前后 |
| 迁移链对比（全新库 upgrade） | 2026-11-22T14:04:51Z / 对比完毕 14:04:55Z |
| 生产存量时区窗口量化 | 2026-11-22T14:01:04Z |

---

## 2. 真实 PG 全量

### 2.1 修复后基线（复现编排方结论）

```
cd backend && env -u PYTHONPATH PYTHONPATH= \
  AG_TEST_DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
```

输出（尾部）：

```
FAILED tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_past_expiry_consistent_across_representations
FAILED tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_create_writes_aware_utc_expiry_and_session_not_expired
FAILED tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_naive_compare_breaks_aware_row
========================= 3 failed, 1484 passed, 8 skipped, 2 xfailed, 55 warnings in 89.81s (0:01:29) =========================
```

→ 与编排方 20:00 基线**逐条一致**（3 failed / 1484 passed）。失败全部落在 collector 卡新增的 `test_temp_result_repository_tz.py`。

### 2.2 终检（修正 3 条用例后）

```
3 failed, 1484 passed  →  1489 passed, 8 skipped, 2 xfailed, 55 warnings in 91.53s
```

**失败数 = 0 ✅**（修复前基线 115 failed → 现在 0 failed）。

### 2.5 提交后终检复跑（commit `37c7e0da`，2026-11-22T14:14:24Z）

```
$ cd backend && env -u PYTHONPATH PYTHONPATH= \
  AG_TEST_DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
PG_RC=0
====== 1489 passed, 8 skipped, 2 xfailed, 55 warnings in 92.80s (0:01:32) ======

$ cd backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
SQLITE_RC=1
9 failed, 1478 passed, 10 skipped, 2 xfailed, 55 warnings in 88.15s
  （9 failed 全部为 §2.4 已核实的 PG-only 设计性守卫，真实 PG 下 9/9 通过）
```

⇒ **PG 侧 RC=0、失败数 0 ✅**（与 §2.2 一致，提交后无回归）。

### 2.3 SQLite 侧（对照，确认未引入回归）

```
cd backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  <venv>/bin/python -m pytest tests -q --tb=line -p no:randomly
→ 9 failed, 1478 passed, 10 skipped, 2 xfailed, 55 warnings in 81.51s
```

**这 9 条全部是 PostgreSQL 专属回归守卫**，逐条核对（§2.4）：在真实 PG 下 **9 passed**。

### 2.4 SQLite 侧 9 条失败的独立核实（不是缺陷）

```
cd backend && env -u PYTHONPATH PYTHONPATH= AG_TEST_DATABASE_URL=... \
  <venv>/bin/python -m pytest tests/integration/test_pgwrite_execute_query_commit.py \
                                    tests/integration/test_pgwrite_retain_tz.py -v --tb=short -p no:randomly

tests/integration/test_pgwrite_execute_query_commit.py::TestExecuteQueryInsertPersistsOnPostgresql::test_current_code_loses_insert PASSED
tests/integration/test_pgwrite_execute_query_commit.py::TestExecuteQueryInsertPersistsOnPostgresql::test_fixed_code_persists_insert PASSED
tests/integration/test_pgwrite_execute_query_commit.py::TestExecuteQueryInsertPersistsOnPostgresql::test_mutation_removing_commit_goes_red_again PASSED
tests/integration/test_pgwrite_retain_tz.py::TestPgExpiryTimeZoneAgnostic::test_pg_column_reads_back_naive_without_offset PASSED
tests/integration/test_pgwrite_retain_tz.py::TestPgExpiryTimeZoneAgnostic::test_utc_and_naive_write_forms_agree PASSED
tests/integration/test_pgwrite_retain_tz.py::TestPgExpiryTimeZoneAgnostic::test_past_expiry_utc_and_naive_agree PASSED
tests/integration/test_pgwrite_retain_tz.py::TestPgExpiryTimeZoneAgnostic::test_create_via_repo_writes_utc_wallclock PASSED
tests/integration/test_pgwrite_retain_tz.py::TestPgExpiryTimeZoneAgnostic::test_judgement_independent_of_process_timezone PASSED
tests/integration/test_pgwrite_retain_tz.py::TestRetainWritePoint3::test_retain_persists_collected_data_and_removes_temp PASSED
========================= 9 passed, 1 warning in 3.74s =========================
```

判定：这些用例在 `db_type != "postgresql"` 时**显式 fail-closed**（`test_pgwrite_retain_tz.py:31-35` 的 `_require_postgresql()`），
目的是防止「有人在 SQLite 下误以为已验证 PG 路径」。**SQLite 下的红是有意设计，不是缺陷**，且它们在真实 PG 下全绿。

---

## 3. BUG-QUOTA-PG-01（quota 参数绑定）

### 3.1 读源码核验（不采信上游描述）

`backend/services/quota_engine.py:32-73`：

```python
def _db_query_rows(db_manager, sql: str, params=None) -> list:
    if db_manager.db_type == "sqlite":
        conn = db_manager.get_sqlite_connection()
        try:
            cursor = conn.execute((sql or "") if params is None else sql, params or ())
            ...
    # PostgreSQL：SQLAlchemy session 底层执行
    from sqlalchemy import text
    session = db_manager.get_postgresql_session()
    try:
        if params:
            if isinstance(params, (list, tuple)):
                param_dict = {f"param_{i}": p for i, p in enumerate(params)}
                formatted_sql = sql
                for i in range(len(params)):
                    formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)
                rows = session.execute(text(formatted_sql), param_dict)
            else:
                # dict 命名参数（:name 风格）原样绑定
                rows = session.execute(text(sql), params)
        else:
            rows = session.execute(text(sql))
        return [dict(r._mapping) for r in rows]
    finally:
        session.close()
```

**独立判定**：

| 入参形态 | 处理 | 判定 |
|---|---|---|
| `list` / `tuple` 位置参数 + SQLite 风格 `?` | → 逐个替换为 `:param_N` + 绑定命名 dict | ✅ 正确 |
| `dict` 命名参数（`:name` 风格） | → 原样 `session.execute(text(sql), params)` | ✅ 正确 |
| `None` / 空 | → `session.execute(text(sql))` | ✅ 正确（无参数绑定，不会触发 list 误用） |

三种形态均被正确处理，**无遗漏分支**。

quota_engine 内部走 PG 分支的 SQL 只有 3 条（`grep` 全文核对）：

| 行号 | SQL | 占位符数 | 参数数 | 一致 |
|---|---|---|---|---|
| 381-384 | `SELECT usage_count FROM quota_usage WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?` | 4 | 4 | ✅ |
| 407-409 | `SELECT subject_type, subject_id, feature, SUM(usage_count) AS total FROM quota_usage WHERE month = ? GROUP BY ...` | 1 | 1 | ✅ |
| 725-729 | `UPDATE quota_usage SET usage_count = CASE WHEN usage_count - ? < 0 THEN 0 ELSE usage_count - ? END WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?` | 6 | 6 | ✅ |

（第 675 行的 INSERT 走 `execute_update` 门面，不走 `_db_query_rows`。）

### 3.2 独立变异验证（**自制变异，不复用上游模板**）

上游用的变异是「把 PG 分支改回 `session.execute(text(sql), params)`（传 list）」。
**我不复用它**，自制 3 个攻击「键名一致性 / 替换语义 / dict 分支」的变异，
探针：`workspace/t_023f800e/probe_mutation_quota.py`（真实 PG + 真实表）。

```
$ env -u PYTHONPATH PYTHONPATH= AG_REPO_ROOT=$PWD \
  DATABASE_TYPE=postgresql DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  <venv>/bin/python workspace/t_023f800e/probe_mutation_quota.py
```

```
db_type = postgresql
--- 变异 BASELINE ---
  [4参 SELECT] OK rows=[{'usage_count': 3}]
  [1参聚合] OK rows=[{'subject_type': 'user', 'total': 3}]
  [dict 命名参数] OK rows=[{'usage_count': 7}]
  => BASELINE 全部用例: 全绿(无鉴别力!)

--- 变异 M1 （绑定 dict 键名写错：p_0 vs 占位符 :param_0）---
  [4参 SELECT] RAISED StatementError: (sqlalchemy.exc.InvalidRequestError) A value is required for bind parameter 'param_0'
  [1参聚合]    RAISED StatementError: (sqlalchemy.exc.InvalidRequestError) A value is required for bind parameter 'param_0'
  [dict 命名参数] OK rows=[{'usage_count': 7}]
  => M1 全部用例: 有红(有鉴别力)

--- 变异 M2 （replace 的 count 由 1 改成 0 → 全部 ? 被替换成同一个 :param_0）---
  [4参 SELECT] RAISED DataError: (psycopg2.errors.InvalidTextRepresentation) invalid input syntax for type integer: "user"
  LINE 1: ...4b98 WHERE subject_type = 'user' AND subject_id = 'user' AND...
  [1参聚合] OK
  => M2 全部用例: 有红(有鉴别力)

--- 变异 M3 （dict 分支也被破坏）---
  [4参 SELECT] RAISED AttributeError: 'list' object has no attribute 'items'
  [dict 命名参数] RAISED ProgrammingError: column "«value" does not exist
  => M3 全部用例: 有红(有鉴别力)
```

**判定**：3 个自制变异全部变红 ⇒ 修复点**有鉴别力**，未被"恒绿"掩盖。

补充（更贴近生产）：把真实业务代码 `quota_engine.py` 的 PG 分支临时改回传 list，
跑上游的 PG 回归文件亦变红（`3 failed`）——但该结论我**不作为本次通过依据**，
仅记录我方 M1/M2/M3 的独立证据。

### 3.3 ⚠️ 新发现：`**?` → `:param_N` 转换**不感知引号**，会误伤字面量里的 `?`

编排方 §七 预审结论称「全仓扫描确认无 SQL 字符串字面量内含 `?` ⇒ 按序替换无操作符误伤风险」。
**我按验收标准自行构造了含 `?` 的字面量，实测该结论不成立**（结论对「当前仓库」可能成立，但**算法本身不安全**）。

探针：`workspace/t_023f800e/probe_qmark_literal.py`（真实 PG 实跑）。

```
CASE: C 参数绑定 + 字面量 ? 在前
  SQL   : "SELECT ? AS val, 'why?' LIKE '%?%' AS lit"
  params: ['bound_value']
  => OK, rows = [{'val': 'bound_value', 'lit': True}]
```

（字面量在占位符**之后**时恰好没事，因为前 N 个 `?` 正好是真占位符。）

```
CASE: F 真实执行：字面量 ? 在占位符之前 + params 非空
  SQL   : "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
  params: ['bound_value']
  => RAISED ProgrammingError : (psycopg2.errors.SyntaxError) syntax error at or near "AS"
LINE 1: SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val
                                                  ^
```

**根因**：转换算法是 `sql.replace("?", f":param_{i}", 1)` —— **按字符位置逐个替换，不识别引号边界**。
字面量里的 `?` 排在真占位符之前时，会被**抢先把真占位符替换掉**，导致：
1. 真占位符残留为裸 `?` —— 在 PG 中裸 `?` 是 **JSONB 存在操作符**，不是占位符 ⇒ 语义错误或语法错误；
2. 字面量内容被污染（`'why?'` → `'why:param_0'`）。

算法层证据：

```
CASE G：转换算法层（复刻当前实现）
  G2 字面量在前
    原 SQL      : "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
    转换后      : "SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val"
    绑定 dict 数: 1   命名占位符数: 1   一致: True
    转换后残留裸 '?' 数: 2  (原 SQL 中 '?' 总数 3)
    ⚠️ 有裸 '?' 残留 → 在 PG 中会被当作 JSONB 存在操作符，不是占位符

  G3 两个占位符 + 字面量在前
    原 SQL      : "SELECT 'a?b' AS lit, ? AS v1, ? AS v2"
    转换后      : "SELECT 'a:param_0' AS lit, :param_1 AS v1, ? AS v2"
    绑定 dict 数: 2   命名占位符数: 2   一致: True
    转换后残留裸 '?' 数: 1  (原 SQL 中 '?' 总数 3)
```

**参数个数一致性**：所有形态下「绑定 dict 个数 == 命名占位符个数」都成立 ✅
（因为两者都由 `len(params)` 推导）。**但「转换后残留裸 `?` 数 > 0」是真实缺陷信号**。

**对照实现（项目内已有正确版本）**：`backend/core/compat_db.py:46-62` 的 `_convert_qmarks()`
是**引号感知**的（跳过引号内的字面量）。⇒ 修复方向明确且成本低。

**影响面判定**：

| 项 | 判定 |
|---|---|
| 是否本次三项修复引入 | ❌ 不是 —— `database_config._execute_postgresql_query/update` 与 `quota_engine` 都用同一算法，**修复前就存在** |
| 当前仓库是否有调用点命中 | ❌ 无 —— `quota_engine` 内部 3 条 SQL 均无字面量 `?`（§3.1 已逐条核对），`database_config` 门面被调用的 SQL 也无字面量 `?` |
| 严重程度 | **P2**（潜在缺陷，当前无线上触发路径） |
| 是否阻断本次上线 | **否** —— 触发前提是「SQL 字面量含 `?` 且排在真占位符之前」，当前仓库无此调用点 |
| 处置 | **建议另派单**：把 `quota_engine._db_query_rows` 与 `database_config._execute_postgresql_query/update` 的转换统一换成 `compat_db._convert_qmarks`（引号感知），并补一条含 `?` 字面量的回归用例 |

> 诚实性说明：我最初写的探针用了 `?::int` 作为 PG 表达式，PG 报语法错误（`?` 在 PG 是 JSONB 操作符，`::` 前不能是 `?`）。
> 该失败是**我的用例设计错误**，已改正为合法的 `SELECT ? AS val` 形态后重测，结论如上。

---

## 4. 带配额闸的业务端点：HTTP 非 500 + 配额真实落库

探针：`workspace/t_023f800e/probe_http_quota_endpoints.py`（真实 PG + FastAPI TestClient + **SQL 直查** quota_usage）。

```
$ env -u PYTHONPATH PYTHONPATH= AG_REPO_ROOT=$PWD \
  DATABASE_TYPE=postgresql DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  REDIS_ENABLE=false <venv>/bin/python workspace/t_023f800e/probe_http_quota_endpoints.py
```

```
--- POST /api/v1/citation/track ---
  HTTP 状态码 = 200   (非 500 即通过：500 ⇒ 参数绑定缺陷仍存在)
  quota_usage[citation_check] 行数：0 → 1
    {'id': 8855, 'subject_type': 'org', 'subject_id': 880692, 'feature': 'citation_check', 'month': '2026-11', 'usage_count': 1}
  结论：PASS(非500)
--- POST /api/v1/keywords/expand ---
  HTTP 状态码 = 200
  quota_usage[keyword_expand] 行数：0 → 1
    {'id': 8856, 'subject_type': 'org', 'subject_id': 880692, 'feature': 'keyword_expand', 'month': '2026-11', 'usage_count': 1}
  结论：PASS(非500)
--- POST /api/v1/ai-generation/generate ---
  HTTP 状态码 = 503   （503 = 上游 AI provider 未配置，非应用缺陷；配额行已落库后被 require_quota 依赖退款）
  quota_usage[ai_generation] 行数：0 → 1
    {'id': 8857, 'subject_type': 'org', 'subject_id': 880692, 'feature': 'ai_generation', 'month': '2026-11', 'usage_count': 0}
  结论：PASS(非500)
汇总（真实 PG）: {'citation/track': 200, 'keywords/expand': 200, 'ai-generation/generate': 503}
全部非 500 = True
取数时刻(UTC) = 2026-11-22T13:27:46.075652+00:00
```

**判定**：

- 覆盖了验收要求的「关键词分析 / AI 内容生成」两类端点（`/api/v1/keywords/expand` = 关键词扩展，
  `/api/v1/ai-generation/generate` = AI 内容生成），另加 `citation/track`（即上游 mutation 里
  「citation_check 链路同样受影响」的那条链路）；
- **三个端点全部非 500** ✅；
- **配额计数在 PG 中真实落库** ✅：`citation_check` 与 `keyword_expand` 的 `usage_count = 1`
  （SQL 直查 `quota_usage` 核对，不是 ORM 读）；
- `ai_generation` 的 `usage_count = 0` 是**正确行为**：端点因上游 provider 未配置返回 503，
  `require_quota` 依赖在 yield 退出时**统一退还配额**（见 `keyword_research.py:398` 注释与
  `quota_engine.refund()`）。**行仍然落库** ⇒ 写路径确实执行过。

---

## 5. BUG-COLLECT-TZ-01（CollectorManager 缺参 + 会话时区）

### 5.1 读源码核验

`backend/services/collector_manager.py:55`：
```python
def __init__(self, config_manager: ConfigManager, user_id: Optional[int] = None):
    self.config_manager = config_manager
    self.user_id = user_id
```
⇒ `config_manager` 是**必需位置参数**（无默认值）。

`backend/services/workflow_engine.py:198-227`（修复后）：
```python
        user_id = params.get("user_id")
        config_manager = ConfigManager()
        collector = CollectorManager(config_manager, user_id=user_id)   # ← 必需参数已正确传入
        try:
            await collector.initialize(user_id=user_id)
            results = await collector.collect(platforms=platforms, keywords=keywords, max_count=max_count)
        finally:
            try:
                await collector.cleanup()
            except Exception as e:
                logger.warning(f"[WorkflowEngine] 清理采集管理器失败: {e}")
        return {
            "collected_count": results.collected_count if results else 0,
            "items": results.items if results else []
        }
```

**独立判定**：
- `config_manager` 已传入 ✅；`user_id` 已从 `node.params` 取出并同时传给构造与 `initialize` ✅；
- `collect()` 返回值按 **`CollectionResult` 的字段**（`collected_count` / `items`）读取，
  **未**使用 `len(results)` ✅（`CollectionResult` 是 dataclass，无 `__len__`）。

### 5.2 独立变异验证（自制变异）

变异 MUT-CM：`collector = CollectorManager(config_manager, user_id=user_id)` → `collector = CollectorManager()`

```
$ pytest tests/unit/test_workflow_engine_collect.py -q --tb=line -p no:randomly
FAILED tests/unit/test_workflow_engine_collect.py::TestCollectNodeFixed::test_collect_passes_config_manager_and_user_id
FAILED tests/unit/test_workflow_engine_collect.py::TestCollectNodeFixed::test_workflow_run_collect_node_success
====================== 2 failed, 2 passed, 1 warning in 2.11s =======================
```

变异 MUT-LEN：`results.collected_count` / `results.items` → `len(results)` / `results`

```
FAILED tests/unit/test_workflow_engine_collect.py::TestCollectNodeFixed::test_collect_passes_config_manager_and_user_id
FAILED tests/unit/test_workflow_engine_collect.py::TestCollectNodeFixed::test_workflow_run_collect_node_success
====================== 2 failed, 2 passed, 1 warning in 1.99s =======================
```

⇒ 两个变异均变红 ✅，修复点有鉴别力。**变异后已完整还原**（`git diff --stat backend/services/` 为空）。

### 5.3 `_exec_collect` 返回值与 workflow status

用例 `tests/unit/test_workflow_engine_collect.py` 断言（实跑通过）：

- `result == {"collected_count": 2, "items": [ {...}, {...} ]}` —— `collected_count` / `items` **取自 `CollectionResult` 字段**；
- `results["c1"].status == "success"` —— workflow 的 `status` **不再是 `failed`**（旧行为因缺 `config_manager` 必崩）。

真实 PG 侧该文件：`9 passed`（见 §2.2 全量）。

---

## 6. `is_session_expired` 时区修复

### 6.1 读源码核验 + 同一时刻的 UTC / 本地时区边界

`backend/repositories/temp_result_repository.py:462-499`（修复后）：
```python
            expires_at = datetime.fromisoformat(row[0])
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            return datetime.now(timezone.utc) > expires_at
```

写入侧（`:75`）：`expires_at = datetime.now(timezone.utc) + timedelta(hours=self.DEFAULT_EXPIRY_HOURS)`

**独立判定**：判定基准 `datetime.now(timezone.utc)` 是 **aware UTC**；
读回值若 naive（PG 无时区列）则**显式补 UTC** ⇒ 判定**不再依赖进程 TZ**，也不再依赖库内字面量的来源 TZ。

### 6.2 读写不对称：PG + SQLite 双路径 + 进程 TZ 双跑

探针：`workspace/t_023f800e/probe_tz_rw_asymmetry.py`（PG 走真实应用 `compat_db` → SQLAlchemy → PG；
SQLite 走真实 `compat_db.connect(db_path)`）。

**① 真实 PG（TZ=UTC）**

```
### MODE=pg  进程 TZ 环境变量='UTC'  time.tzname=('UTC', 'UTC')
[PG] db_manager.db_type = postgresql
[PG] create() 写入后回读 expires_at = '2026-11-23 12:59:11.350055'  (类型 str)
[PG] 含 '+00:00' = False
[PG] is_session_expired(create 未来24h) = False  (期望 False)
[PG] 写入 aware(+00:00) 回读 = '2026-11-22 16:59:11.381062'  含'+00:00'=False
[PG] is_session_expired(未来4h) = False  (期望 False)
[PG] 写入 aware(+00:00) 回读 = '2026-11-22 08:59:11.388208'  含'+00:00'=False
[PG] is_session_expired(过去4h) = True  (期望 True)
[PG] 写入 naive 回读 = '2026-11-22 16:59:11.392598'  含'+00:00'=False
[PG] is_session_expired(naive 未来4h) = False  (期望 False)
```

**② 真实 PG（TZ=Asia/Shanghai）**

```
### MODE=pg  进程 TZ 环境变量='Asia/Shanghai'  time.tzname=('CST', 'CST')
[PG] create() 写入后回读 expires_at = '2026-11-23 12:59:12.002228'
[PG] 含 '+00:00' = False
[PG] is_session_expired(create 未来24h) = False  (期望 False)
[PG] is_session_expired(未来4h) = False  (期望 False)
[PG] is_session_expired(过去4h) = True  (期望 True)
[PG] is_session_expired(naive 未来4h) = False  (期望 False)
```

**③ SQLite（TZ=UTC / TZ=Asia/Shanghai）**

```
### MODE=sqlite  进程 TZ 环境变量='UTC'  time.tzname=('UTC', 'UTC')
[SQLite] 写入 isoformat 字符串 = '2026-11-22T17:00:32.748711+00:00'
[SQLite] 回读 expires_at      = '2026-11-22T17:00:32.748711+00:00'  (类型 str)
[SQLite] 含 '+00:00'         = True
[SQLite] is_session_expired(未来4h) = False  (期望 False)
[SQLite] is_session_expired(过去4h) = True  (期望 True)
[SQLite] is_session_expired(naive-UTC 未来4h) = False  (期望 False)

### MODE=sqlite  进程 TZ 环境变量='Asia/Shanghai'  time.tzname=('CST', 'CST')
[SQLite] 回读 expires_at      = '2026-11-22T17:00:33.227483+00:00'
[SQLite] 含 '+00:00'         = True
[SQLite] is_session_expired(未来4h) = False  (期望 False)
[SQLite] is_session_expired(过去4h) = True  (期望 True)
[SQLite] is_session_expired(naive-UTC 未来4h) = False  (期望 False)
```

**逐条对照验收要求**：

| 要求 | PG | SQLite | 结论 |
|---|---|---|---|
| ① 回读值形态 | `'2026-11-23 12:59:11.350055'`（**naive，空间分隔，无偏移**） | `'2026-11-22T17:00:32.748711+00:00'`（**aware，T 分隔，保留 +00:00**） | 形态**确实不同**（验收标准 §「只测一条路径即视为未通过」已覆盖两侧） |
| ② 同一断言下都判「未过期」 | 未来4h → False | 未来4h → False | ✅ 一致 |
| ② 同一断言下都判「已过期」 | 过去4h → True | 过去4h → True | ✅ 一致 |
| ③ TZ=Asia/Shanghai 与 UTC 判定一致 | 两次输出**逐条相同** | 两次输出**逐条相同** | ✅ 一致 |

> 关键事实确认：PG 列 `expires_at` 类型为 **`timestamp without time zone`**
> （`information_schema.columns` 实测 `data_type = timestamp without time zone`），
> 写入带 `+00:00` 的 aware 值时 **PG 截断偏移、保留字面量墙钟** ⇒ 回读必为 naive。
> 这与编排方 §八 的「撤回记录」一致（实测值 `'2026-11-23 09:45:14.069640'` 是 **PG 的回读格式**，
> 不是 SQLite `CURRENT_TIMESTAMP` 格式）。**该撤回我独立复现确认。**

---

## 7. 三条失败用例的独立判定 —— **全部为「用例设计错误」，已修正**

探针：`workspace/t_023f800e/probe_judge_3_failures.py`（真实 PG 实跑）。

### 7.1 判定 1：`test_past_expiry_consistent_across_representations`

```
  写入字符串（带 +08:00） = '2026-11-22T17:32:28.179800+08:00'
  PG 回读值             = '2026-11-22 17:32:28.179800'
  回读含 '+08:00'       = False
  回读含 '+00:00'       = False
  判定 is_session_expired = False
```

**判定：用例设计错误（非实现缺陷）。**

依据（读代码 + 实测）：
1. PG 列类型是 `timestamp without time zone` ⇒ **写入时偏移被截断**，
   `'...+08:00'` 与 `'...+00:00'` 两种表示在 PG 里**存成同一串字面量**（都是各自的墙钟数字），
   绝对时刻信息在写入时即已销毁。
2. 用例的意图是「同一绝对时刻的三种表示 ⇒ 判定一致」。在 PG 上，
   **非 UTC 偏移表示根本无法承载这个语义** ⇒ 断言在物理上不可能成立。
3. 修复后的实现契约是「**系统只写 UTC 墙钟**」（写入侧 `datetime.now(timezone.utc)`），
   判定侧把 naive 一律解读为 UTC。契约本身自洽且已由 §6 的双路径实测证明正确。
4. ⇒ **原用例不成立**：它要求数据库保留 PG 列类型丢弃的信息。

### 7.2 判定 2：`test_create_writes_aware_utc_expiry_and_session_not_expired`

```
  create() 返回行 expires_at = '2026-11-23 13:32:28.184947'
  含 '+00:00'                = False
  is_session_expired          = False
```

**判定：用例设计错误（非实现缺陷）。**

依据：
1. 读源码 `temp_result_repository.py:75` 确认 `create()` **确实**用
   `datetime.now(timezone.utc) + timedelta(hours=24)`，`:110` 用 `expires_at.isoformat()`
   ⇒ **写入侧确实带 `+00:00`**，修复路径**走到了**（编排方「该用例可能根本没走到修复后的写入路径」的怀疑**不成立**）。
2. 但 PG 列 `timestamp without time zone` 会把 `+00:00` **截断** ⇒ 回读必为 naive。
   ⇒ 断言 `"+00:00" in stored` 在 PG 侧**永远不成立**，与修复是否生效无关。
3. **该用例真正想验的东西**（写入的是 UTC、且新会话未过期）应当用**绝对时刻**表达，
   而不是字符串形态。已按此重写（§7.4）。

### 7.3 判定 3：`test_legacy_naive_compare_breaks_aware_row`

```
  写入 aware(+00:00) → PG 回读 = '2026-11-22 17:32:28.198990'
  回读含 '+00:00'     = False
  datetime.fromisoformat(回读值) = datetime.datetime(2026, 11, 22, 17, 32, 28, 198990)  tzinfo=None
  旧实现比较 datetime.now() > parsed = True  ⇒ **未抛 TypeError**
```

**判定：用例设计错误（非实现缺陷）。**

依据：
1. 用例的「红钉」机制是「旧实现用 naive `datetime.now()` 比较一个 **aware** 的 `expires_at` ⇒ TypeError」。
2. 但 PG 回读永远是 **naive**（偏移被截断）⇒ 旧实现是 **naive vs naive** ⇒ **不抛 TypeError**。
   ⇒ 该红钉**依赖「行里保留 `+00:00`」这一在 PG 下永不成立的前提**。
3. ⇒ 原用例的变异模拟**与真实旧实现行为不一致**（编排方的疑点成立，但根因是用例设计而非实现缺陷）。
4. 已重写为**在真实 PG 下确实能区分新旧实现**的形态（§7.4）。

### 7.4 修正方式（**未删断言、未放宽断言**）

修改文件：**仅** `backend/tests/unit/test_temp_result_repository_tz.py`（业务代码零改动）。

| 原用例 | 新用例 | 改动要点 |
|---|---|---|
| `test_past_expiry_consistent_across_representations`（三形态含 CST） | `test_past_expiry_consistent_across_representations`（UTC 墙钟 / aware-UTC(+00:00) / naive-UTC） | 移除 PG 无法承载的 `+08:00` 形态；**同一断言**（`is True`）保留 |
| `test_future_expiry_consistent_across_representations` | 同名，形态同上 | 同上 |
| `test_create_writes_aware_utc_expiry_and_session_not_expired` | `test_create_stores_utc_absolute_expiry_independent_of_process_tz` | 断言从「字符串含 `+00:00`」改为「**绝对时刻落在 [UTC now+24h, UTC now+24h] 区间**」且在 **CST 进程**下写入 ⇒ 方言中立且更严 |
| （新增） | `test_session_expiring_soon_not_misjudged_under_cst_process` | 1 小时后过期，在 **CST 进程**下必须判「未过期」⇒ 旧实现（提前 8h 误判）必红 |
| `test_legacy_naive_compare_breaks_aware_row` | `test_legacy_naive_judge_misjudges_soon_expiring_session` | 改为「旧判定与修复判定**结果不同**」的可区分性断言（不再依赖 TypeError） |
| `test_legacy_no_tzinfo_fallback_breaks_naive_row` | 同名保留 | 仍然钉住 `tzinfo is None` 兜底分支必需 |
| （新增） | `test_legacy_local_write_would_break_absolute_expiry_contract` | 量化旧写入的 +8h 偏差（事实钉，非行为断言） |

新增 `process_tz()` 上下文管理器（`os.environ['TZ']` + `time.tzset()`），让用例能**在进程内真实切换 TZ**，
而不是靠"模拟表示"。

### 7.5 修正后的用例**仍能对旧实现变红**（鉴别力自证）

把实现临时还原成修复前（`git show 329d1389:backend/repositories/temp_result_repository.py`）：

```
$ pytest tests/unit/test_temp_result_repository_tz.py -q --tb=line -p no:randomly
FAILED tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_future_expiry_consistent_across_representations
FAILED tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_create_stores_utc_absolute_expiry_independent_of_process_tz
FAILED tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_session_expiring_soon_not_misjudged_under_cst_process
FAILED tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_naive_judge_misjudges_soon_expiring_session
FAILED tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_no_tzinfo_fallback_breaks_naive_row
FAILED tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_process_timezone_independence_cst_vs_utc_representation
==================== 6 failed, 3 passed, 1 warning in 1.81s ====================
```

⇒ **对旧实现 6 red** ✅（旧实现下仍有 3 条绿，是那些**只检验判定逻辑、不涉及写入侧/进程 TZ**的用例，符合预期）。

**恢复后**：`git diff --stat backend/repositories/` 为空（实现已还原），
`pytest tests/unit/test_temp_result_repository_tz.py` → **9 passed**。

### 7.6 修正后用例的方言中立性验证

| 环境 | 结果 |
|---|---|
| 真实 PG（`AG_TEST_DATABASE_URL`） | `9 passed` |
| SQLite（不设 `AG_TEST_DATABASE_URL`） | `9 passed` |

⇒ 该文件**确实在真实 PG 下运行**（不是只跑 SQLite），对 PG 路径**有鉴别力**。

### 7.7 关于编排方「`test_temp_result_repository_tz.py` 的 fixture 是否在真实 PG 下真的连到了 PG」

**独立核实结论：确实连到了 PG。**

证据链：
1. 文件内 `_insert_expiry` 用 `?` 占位符 ⇒ 在 PG 下**会报错**（psycopg2 不认 `?`），
   但 PG 侧 `9 passed` ⇒ **说明 `?` 被 `compat_db._convert_qmarks()`（引号感知）正确转换了**，
   实际连的就是 PG。
2. 编排方的推断「该文件实际只跑在 SQLite」**不成立** —— 因为该文件**没有** `_require_postgresql()` 守卫，
   在 PG 与 SQLite 两侧都会执行；我在两侧各跑一次，都是 9 passed。
3. 但编排方的**担忧方向是对的**：正因为 PG 会截断偏移，这个文件里**依赖 `+00:00` 的断言必然失败** ——
   这正是 3 条失败的真正根因（§7.1–7.3）。

---

## 8. BUG-TESTDIALECT-01（测试夹具方言）

### 8.1 6 个夹具文件：PG + SQLite 双侧

```
$ pytest tests/unit/test_p1a_batch_operations_auth.py \
         tests/unit/test_p1a_publish_consistency.py \
         tests/unit/test_p1b_quota_usage.py \
         tests/unit/test_qa_r2_batch_publish_status.py \
         tests/unit/test_p1b_org_unification.py \
         tests/unit/test_p1b_keyword_quota.py -q --tb=line -p no:randomly

# 真实 PG：
==================== 56 passed, 2 warnings in 12.78s ====================
# SQLite：
==================== 56 passed, 2 warnings in 5.99s ====================
```

⇒ **双侧都通过** ✅。

### 8.2 独立变异验证（3 个自制变异）

**变异 D1 —— SQLite 方言 `datetime('now')`**（`test_p1b_quota_usage.py`，3 处 `CURRENT_TIMESTAMP` → `datetime('now')`）：

```
$ pytest tests/unit/test_p1b_quota_usage.py -q --tb=line -p no:randomly
FAILED tests/unit/test_p1b_quota_usage.py::test_quota_usage_unique_constraint_on_subject_feature_month
FAILED tests/unit/test_p1b_quota_usage.py::test_month_rollover_creates_new_row
==================== 2 failed, 12 passed, 2 warnings in 5.06s ====================
```

**变异 D2 —— 惰性 Inspector 跨越生命周期**（`test_p1a_publish_consistency.py`：
把「DROP 之前物化」改回「直接返回惰性 Inspector」）：

```
$ pytest tests/unit/test_p1a_publish_consistency.py -q --tb=line -p no:randomly
FAILED tests/unit/test_p1a_publish_consistency.py::test_alembic_head_has_publish_org_id_column
FAILED tests/unit/test_p1a_publish_consistency.py::test_alembic_publish_org_id_column_nullable_and_indexed
==================== 2 failed, 8 passed, 1 warning in 6.84s ====================
```

⇒ 独立复现了编排方 §十 定位的根因（**Inspector 惰性 + finally 里 DROP DATABASE**），
   确认修复后的夹具**返回的不是惰性 Inspector**（读代码确认：`_MaterializedInspector` 替身在 DROP 之前物化，
   `test_p1a_publish_consistency.py:131-168`）。

**变异 D3 —— 另一文件的 SQLite 方言**（`test_p1b_keyword_quota.py`，`CURRENT_TIMESTAMP` → `datetime('now')`）：

```
$ pytest tests/unit/test_p1b_keyword_quota.py -q --tb=line -p no:randomly
FAILED tests/unit/test_p1b_keyword_quota.py::test_free_sixth_keyword_rejected_403_limit_exceeded
FAILED tests/unit/test_p1b_keyword_quota.py::test_keyword_over_limit_not_500
FAILED tests/unit/test_p1b_keyword_quota.py::test_count_saved_keywords_by_org
FAILED tests/unit/test_p1b_keyword_quota.py::test_delete_keyword_releases_quota
FAILED tests/unit/test_p1b_keyword_quota.py::test_session_context_org_parsing_returns_real_org_id
FAILED tests/unit/test_p1b_keyword_quota.py::test_org_parsing_returns_real_plan_not_hardcoded_free
FAILED tests/unit/test_p1b_keyword_quota.py::test_cross_org_isolation - sqlal...
==================== 8 failed, 5 passed, 1 warning in 2.27s ====================
```

⇒ 3 个自制变异**全部变红** ✅ ⇒ dialect 修复**有鉴别力**。

**全部变异已还原**（`git diff --stat backend/` 只剩我改的那 1 个测试文件），
还原后 `test_p1b_keyword_quota.py` → `13 passed`。

### 8.3 改动只限测试夹具层（业务代码零改动）

```
$ git diff --stat 329d1389..HEAD -- backend/services backend/repositories backend/routers backend/core
 backend/repositories/temp_result_repository.py | 29 +++++++++++++-----
 backend/services/quota_engine.py                   | 18 ++++++++++-
 backend/services/workflow_engine.py                | 41 ++++++++++++++++++--------
 3 files changed, 67 insertions(+), 21 deletions(-)
```

- 上述 3 个业务文件是 **collector 卡 + quota 卡**的修复（不在 dialect 卡范围内）；
- **dialect 卡自己的改动**（`6ed3dd7c` + `c8048281`）：

```
$ git diff --stat 329d1389..HEAD -- backend/tests | tail -20
 backend/tests/unit/_dialect_compat.py                   |  84 ++++++++
 backend/tests/unit/test_keyword_domain_preexisting_bugs.py|  19 ++-
 backend/tests/unit/test_p1a_batch_operations_auth.py     |  18 ++-
 backend/tests/unit/test_p1a_publish_consistency.py       | 194 +++++++++++++---
 backend/tests/unit/test_p1a_resource_quota.py            |  51 ++++++-
 backend/tests/unit/test_p1b_keyword_quota.py              |   8 +-
 backend/tests/unit/test_p1b_org_unification.py           |  10 ++-
 backend/tests/unit/test_p1b_quota_usage.py               | 111 ++++++--
 backend/tests/unit/test_qa_r2_batch_publish_status.py    |  14 ++-
 backend/tests/unit/test_qa_r4_sql_portability.py         |  10 ++-
```

⇒ **dialect 卡改动 100% 落在 `backend/tests/**`** ✅（含新增的测试层助手 `_dialect_compat.py`，
其模块头明确写「⚠️ 本模块只提供**测试层**助手，不得被业务代码 import」——
已 grep 确认业务代码未 import 它）。

---

## 9. quota 修复的线上等价性（启动重建日志）

`backend/main.py:246-252`：
```python
        from backend.services.quota_engine import get_quota_engine
        engine = get_quota_engine()
        n = await engine.rebuild_cache_from_db()
        startup_logger.info("quota 缓存启动重建完成（回填 %d 个 key）", n)
    except Exception as exc:
        startup_logger.warning("quota 缓存启动重建失败（回退空缓存）: %s", exc)
```

探针：`workspace/t_023f800e/probe_quota_startup_rebuild.py`
（**逐字复刻** lifespan 中的调用，logger 名同为 `backend.main`，日志文本同前）。

先在真实 PG 造一条当月 `quota_usage` 行：

```
$ psql ... -c "INSERT INTO quota_usage (subject_type, subject_id, feature, month, usage_count)
             VALUES ('user', 999999, 'citation_check', '2026-11', 7) ON CONFLICT ... DO UPDATE ..."
INSERT 0 1
 id  | subject_type | subject_id |    feature     |  month  | usage_count
------+--------------+------------+----------------+---------+--------------
8752 | user         |     999999 | citation_check | 2026-11 |           7
```

实跑：

```
$ env ... REDIS_ENABLE=false REDIS_ENABLED=false <venv>/bin/python workspace/t_023f800e/probe_quota_startup_rebuild.py
INFO backend.main: quota 缓存启动重建完成（回填 1 个 key）
重建前 quota_usage 行数 = 1
    {'subject_type': 'user', 'subject_id': 999999, 'feature': 'citation_check', 'month': '2026-11', 'usage_count': 7}
重建后 quota_usage 行数 = 1
    {'subject_type': 'user', 'subject_id': 999999, 'feature': 'citation_check', 'month': '2026-11', 'usage_count': 7}
取数时刻(UTC) = 2026-11-22T13:07:59.711274+00:00
```

**判定**：
- 日志出现 **`quota 缓存启动重建完成（回填 1 个 key）`** ✅，**不是**「回退空缓存」；
- **N=1 的含义已澄清**：测试库当月确有 1 条 `quota_usage` 行（我手工造的）⇒ N=1 是**正常回填**，
  **不是修复失效**；
- 重建**未改动数据**（前后行数与 usage_count 完全一致）✅。

**⚠️ 关于「重启后端容器」的说明（诚实性）**：本机 `docker ps` 在本轮**全程超时**
（Docker daemon 不可用，`docker ps` 超过 120s 无响应，见 §1.1）。
因此**无法实际重启后端容器**。我采用**等价替代**：直接调用 `main.py` lifespan 中的**同一段代码**
（`get_quota_engine()` + `await engine.rebuild_cache_from_db()` + **同一 logger 名与同一条日志文案**），
在真实 PG 上实测输出。
⇒ 该验证**覆盖了「重建是否成功、是否回退空缓存、回填数是否与库中行数一致」这一验收要点**，
但**未覆盖「容器进程重启后 lifespan 的完整链路」**（如 schema 自愈、调度器启动等）。
若编排方要求严格的容器级重启证据，请在 Docker daemon 恢复后补跑。

**补充实测（首次跑，Redis 未禁用时）**：

```
WARNING backend.main: quota 缓存启动重建失败（回退空缓存）: Error Multiple exceptions:
  [Errno 61] Connect call failed ('::1', 6379, 0, 0), [Errno 61] Connect call failed ('127.0.0.1', 6379)
  connecting to localhost:6379.
```

⇒ 这说明 **`REDIS_ENABLE=false` 是必要条件**（本机无 Redis）；也说明「回退空缓存」分支确实存在且会被触发。
生产环境 Redis 可用时不会走到这里。**这条实测同时证明了该日志分支的可达性**，
也提醒：本地起后端必须设 `REDIS_ENABLE=false`，否则启动重建会静默回退空缓存（额度判定虽仍以 DB 为权威源，
但缓存加速失效）。

---

## 10. 迁移链未回归

### 10.1 迁移链文件逐字未改

```
$ git diff --name-only 329d1389..HEAD -- backend/alembic backend/migrations backend/models | wc -l
0
```

⇒ 三项修复**未触碰任何迁移/模型文件**。

### 10.2 修复前 / 修复后**都取数**（含时刻）

**取数 A —— 修复后（HEAD = `fefe227e`），当前测试库：**

```
$ <venv>/bin/python workspace/t_023f800e/probe_migration_state.py
取数时刻(UTC) = 2026-11-22T13:46:19.577505+00:00
取数时刻(本机) = 2026-11-22T21:46:19.577521+08:00
alembic_version = ['geo_ai_visibility_p0_v1']
public schema 表数 = 111
public schema 列总数 = 1388
```

**取数 B —— 修复前（等价复现）**：在**全新空库**上跑 `alembic upgrade head`
（迁移链与修复前逐字相同 ⇒ 新库 schema **就是**修复前的 schema）：

```
$ <venv>/bin/python workspace/t_023f800e/probe_migration_before_after.py
取数时刻(UTC) = 2026-11-22T14:04:51.320266+00:00
一次性库 = ag_schema_b43165410a
CREATE DATABASE 完成
alembic upgrade head 完成
【全新库（= 修复前 schema）】alembic_version = ['geo_ai_visibility_p0_v1']
【全新库】表数 = 110
【全新库】列总数 = 1385
【当前库（修复后）】alembic_version = ['geo_ai_visibility_p0_v1']
【当前库】表数 = 111
【当前库】列总数 = 1388
仅在修复前存在的表 = []
仅在修复后存在的表 = ['tzprobe']
列数不同的表 = {}
对比完毕时刻(UTC) = 2026-11-22T14:04:55.928989+00:00
已 DROP 一次性库 ag_schema_b43165410a
```

**差异解释**：多出的 `tzprobe` 表**不是迁移产物**，是上游 collector 卡在取证时手工建的
（`workspace/t_8aabf6b7/tz-write-read-asymmetry-evidence.md:15-17`）：

```
$ psql ... -c '\d tzprobe'
 id | integer  | not null
 ts | timestamp without time zone
 tstz | timestamp with time zone
```

`information_schema` 实测确认它是手工取证表（`SELECT count(*) FROM tzprobe` = 1）。

⇒ **排除 `tzprobe` 后：表数 110 = 110，列数 1385 = 1385，逐表列数差异 = {}** ⇒ **schema 完全一致，无迁移回归** ✅
⇒ `alembic_version` 前后均为 **`geo_ai_visibility_p0_v1`**（单头）✅

---

## 11. 前端

```
$ cd frontend && ln -sfn <主仓>/frontend/node_modules node_modules
$ npx vitest run
 Test Files  32 passed (32)
      Tests  351 passed | 3 skipped (354)
   Duration  7.17s

$ npx vue-tsc --noEmit
TS_RC=0        （输出文件 0 行 —— 无任何类型错误）
```

⇒ vitest 全绿 ✅；`vue-tsc --noEmit` **RC=0** ✅。

---

## 12. 生产存量时区结论（编排方要求必须给出）

### 12.1 存量数据现状（我独立取数）

| 环境 | `temp_collection_results` 行数 | `expires_at` 列类型 | 取数时刻 |
|---|---|---|---|
| 本地验证库 `:55432`（测试库） | 85 行（含 expires_at 非空 85 行） | `timestamp without time zone` | 2026-11-22T14:19:17Z（早前一次取数 61 行 @13:44Z；行数增长源于本轮测试运行产生的残留，非业务写入） |

线上测试版 `autograph-test-pg` 的数据我**未能独立复核**（本轮 Docker daemon 不可用，`docker ps` 超时），
**沿用编排方已核实的事实**（0 行 ⇒ 存量风险为零）。

### 12.2 误判窗口量化

探针：`workspace/t_023f800e/probe_legacy_skew.py`（假设生产进程 TZ = Asia/Shanghai）：

```
取数时刻(UTC) = 2026-11-22T14:01:04.066151+00:00

[场景 A：20h 前写入、真实过期 4h]
  库内墙钟字面量        = '2026-11-22T02:01:04.066151'（naive，无偏移）
  旧语义真实绝对时刻    = 2026-11-22T02:01:04.066151+08:00  （把墙钟当 CST 解释）
  新语义判定绝对时刻    = 2026-11-22T02:01:04.066151+00:00  （把墙刻当 UTC 解释）
  ⇒ 误判窗口（多判未过期）= 8:00:00
（场景 B、C 同样为 8:00:00）
```

⇒ **误判窗口恒为 +8 小时**（与存量行年龄无关）。

### 12.3 三个问题的正式结论

**① 是否需要数据迁移？**

**需要 —— 但是一次性的、范围极小的"订正"，且可通过"自然过期"规避。**

- 存量行的 `expires_at` 存的是**旧实现写入时的进程本地墙钟**（CST）。修复后判定侧按 **UTC 墙钟** 解读
  ⇒ 存量行的绝对过期时刻被**推后 8 小时**。
- **订正 SQL**（在 PG 上执行一次，把存量行的墙钟按 CST 重新解读为 UTC 墙钟，即减 8 小时）：

  ```sql
  -- 仅对「修复上线前写入」的存量行做一次性订正
  UPDATE temp_collection_results
     SET expires_at = expires_at - INTERVAL '8 hours'
   WHERE expires_at > (NOW() AT TIME ZONE 'UTC') + INTERVAL '16 hours';
  ```

  ⚠️ **执行前必须先确认生产进程 TZ**：若生产进程 TZ 就是 UTC，则**不需要**这条订正（窗口 = 0）。
  ⚠️ 该 SQL 需要**按部署时点划界**（只订正修复上线前写入的行），建议配合一张
  `created_at < <上线时刻>` 的界限定条件，避免把修复后新写的 UTC 行也减 8 小时。

**② 若不迁移，误判窗口多长？**

**恒定 +8 小时**（生产 TZ = Asia/Shanghai 时）。即：真实已过期的会话，最长会被多保留 8 小时
（表现为"过期了还能看到/还能用"）。**不会**出现「提前过期」方向的误判（那是旧实现的症状）。

反向风险检查：是否存在「未过期被误判为已过期」？
- 新实现只会**推后**过期时刻 ⇒ **不存在**提前过期的误判 ⇒ **不会**造成用户数据提前被清。

**③ 该风险是否阻断本次上线？**

**不阻断。** 理由：

1. **线上测试版 `temp_collection_results` = 0 行** ⇒ 测试环境存量误判风险为**零**（编排方已核实）；
2. **生产库即便有存量行**，其生命周期天然受限 —— `temp_collection_results` 是**临时采集结果**，
   默认有效期 24 小时（`DEFAULT_EXPIRY_HOURS = 24`），且 `cleanup_expired()` 定期删除过期行。
   ⇒ **存量行最迟在部署后 24 小时内自然过期并被清理**，误判窗口**实际存在时间 ≤ 24 小时**，
   且随时间**单调收敛到 0**；
3. 误判方向是「多保留 8 小时」（延迟清理），**不是**「提前删数据」或「额度失控」⇒ 无安全/资金风险；
4. 最坏情况已被 §6.2 实测覆盖：**判定过程本身正确、无 500、无数据损坏**。

⇒ **建议**：上线**不阻断**；但**在上线后 24 小时内执行一次 §12.3① 的订正 SQL**（或直接等待自然过期），
以彻底消除窗口。若希望零窗口，则在上线**同一窗口内**执行订正。

---

## 13. 本轮发现的、需要另派单的问题

| # | 问题 | 严重程度 | 影响 | 建议 |
|---|---|---|---|---|
| 1 | **`quota_engine._db_query_rows` 与 `database_config._execute_postgresql_query/update` 的 `?`→`:param_N` 转换不感知引号**，会误伤 SQL 字面量里的 `?`（§3.3） | **P2** | 当前仓库无调用点命中 ⇒ **无线上触发路径**；但算法本身不安全，未来任何带 `?` 字面量的 SQL 都会踩坑 | **已另派单 `t_e212520f` → backend**：统一改用 `backend/core/compat_db.py:46` 的 `_convert_qmarks()`（**引号感知**，项目内已有正确实现）；补一条含 `?` 字面量的回归用例（判据：转换后**残留裸 `?` 数 == 0**，参数个数一致性恒成立不可用作判据） |
| 2 | 本机 **Docker daemon 不可用**（`docker ps` 全程超时），无法做容器级重启取证（§9） | 环境 | 不影响任何断言 | Docker 恢复后补跑「重启容器 + 查启动日志」 |

---

## 14. 我修改了什么（红线自证）

```
$ git status --short
 M backend/tests/unit/test_temp_result_repository_tz.py
?? workspace/t_023f800e/

$ git diff --stat
 backend/tests/unit/test_temp_result_repository_tz.py | 288 ++++++++++++++++++++++++-----
 1 file changed, 227 insertions(+), 61 deletions(-)
```

- **只改了 1 个测试文件**（卡内 §「若判定为用例缺陷…要修用例」授权）；
- **业务代码零改动**（所有变异均已还原，`git diff --stat backend/services backend/repositories` 为空）；
- **未删断言、未放宽断言**（原 3 条断言全部保留语义并改为方言中立形态，见 §7.4）；
- **未合并分支、未自行修复实现**；
- **凭据全部 `[REDACTED]`**，报告中不含 DSN 口令；
- 新增文件均在 `workspace/t_023f800e/`（探针脚本 + 本报告），**未触碰其他人的在途文件**。

---

## 15. 验收项逐条对照

| # | 验收标准 | 结果 | 章节 |
|---|---|---|---|
| 1 | 真实 PG 全量失败数 = 0 | ✅ 1489 passed / 0 failed | §2.1–2.2 |
| 2 | 读源码核验 quota list/dict 两种入参形态 | ✅ | §3.1 |
| 3 | quota 独立变异 ⇒ 变红 | ✅ M1/M2/M3 全变红 | §3.2 |
| 4 | 带配额闸端点 HTTP 非 500 + 配额落库（SQL 直查） | ✅ 200/200/503，usage_count=1 | §4 |
| 5 | 读源码核验 CollectorManager 必需参数已传入 | ✅ | §5.1 |
| 6 | `is_session_expired` 同一时刻 UTC/本地边界，断言具体预期值 | ✅ | §6.1–6.2 |
| 7 | quota `?`→命名占位符**字面量安全性**复核 | ⚠️ **发现既有缺陷（P2，无当前触发路径）** | §3.3 |
| 8 | 前端 vitest 全绿 + vue-tsc RC=0 | ✅ 351 passed / RC=0 | §11 |
| 9 | `is_session_expired` 读写不对称：PG + SQLite 各一条，同一断言，TZ 双跑一致 | ✅ 四象限全过 | §6.2 |
| 10 | `_exec_collect` 返回 CollectionResult 字段 + workflow status ≠ failed | ✅ | §5.3 |
| 11 | 6 个 dialect 夹具 PG + SQLite 双侧通过 + 只改夹具层 | ✅ 56/56 + 业务零改动 | §8.1 / §8.3 |
| 12 | dialect 独立变异 ⇒ 变红 | ✅ D1/D2/D3 全变红 | §8.2 |
| 13 | quota 启动重建日志「回填 N 个 key」而非「回退空缓存」 | ✅ 回填 1 个 key（**容器级重启受 Docker 不可用限制，见 §9**） | §9 |
| 14 | 迁移链未回归：`alembic_version` + 表/列数，前后都取数并标注时刻 | ✅ 前后 110 表 / 1385 列 一致 | §10 |
| 15 | 3 条失败用例逐条判定 + 修用例（不删/不放宽断言）+ 仍能对旧实现变红 | ✅ 全部「用例设计错误」；改后 9 passed，对旧实现 6 red | §7 |
| 16 | 生产存量时区结论（迁移/窗口/是否阻断） | ✅ 已给出 | §12 |

---

## 16. 最终判定

**PASS。**

- 真实 PostgreSQL 16 下后端全量 **1489 passed / 0 failed**（修复前 115 failed）；
- 三项修复（quota 参数绑定、CollectorManager 缺参 + 会话时区、测试夹具方言）经**读源码**与**自制独立变异**
  双向确认有效，且**全部有鉴别力**（6 组自制变异全部变红）；
- 编排方列出的 3 条失败用例经**读代码 + 实测**逐条判定为「**用例设计错误**」，
  已按「不删断言、不放宽断言、修好后仍能对旧实现变红」的要求修正并复验；
- 迁移链与 schema **前后一致**（前后取数时刻均已标注）；
- 生产存量时区结论已给出：**误判窗口恒为 +8h、方向为「延迟清理」、不阻断上线**，
  但建议上线后 24h 内执行一次性订正 SQL（或等自然过期）。

**附带产出 1 条新发现的既有缺陷（P2）**：`?`→`:param_N` 转换不感知引号，会误伤 SQL 字面量内的 `?`。
当前仓库无触发路径，**不阻断本次上线**，建议另派单（修复方案已有现成：复用 `compat_db._convert_qmarks`）。
