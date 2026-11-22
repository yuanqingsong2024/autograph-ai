# 后端交接 — BUG-QMARK-LITERAL-01（P2：`?` → `:param_N` 转换不感知引号）

- **卡号**：`t_e212520f`
- **分支**：`fix/qmark-literal-01-backend`（worktree：`/Volumes/software/new-code/autograph.ai/.worktrees/t_e212520f`）
- **commit**：`cc1af0fa`（已 rebase 到 `develop` @ `8d84899a`）
- **结论**：**修复完成**，真实 PostgreSQL 下全量回归**失败数 = 0**
- **严重程度复核**：P2 维持（**不阻断上线**）—— 本卡修复的是**既有缺陷**，当前仓库无线上触发路径

---

## 1. 改动摘要

把 PG 分支的 `?` → 命名占位符转换，从**按字符位置逐个 `replace('?', ..., 1)`**（不感知引号）
改为**引号感知**（+ 注释感知）的单一实现，三条 PG 路径统一收敛。

### 1.1 新增唯一事实源

**`backend/core/qmark_params.py`**（新文件，7.1 KB）

| 导出 | 作用 |
|---|---|
| `convert_qmarks(sql, prefix="param_") -> (sql, n)` | 扫描式转换：引号内 / 注释内的 `?` **原样保留**；其余 `?` 依次转成 `:<prefix>0`、`:<prefix>1` … |
| `named_bindings(params, prefix="param_") -> dict` | 位置参数序列 → SQLAlchemy `text()` 可绑定的命名参数字典（键名与占位符名严格一致） |
| `count_unquoted_qmarks(sql) -> int` | 自检用：数「引号/注释之外的 `?`」= **裸 `?`** 数 |

扫描规则：

- 单引号字符串内 `?` 是字面量；`''` 是转义单引号（**不**结束字符串）
- 双引号标识符内 `?` 是字面量；`""` 是转义双引号
- `--` 行注释、`/* … */` 块注释（支持嵌套）内的 `?` 是注释内容
- 其余位置的 `?` 才是位置占位符

### 1.2 三条 PG 路径统一改用该实现

| 文件 | 函数 | 旧写法 | 新写法 |
|---|---|---|---|
| `backend/services/quota_engine.py` | `_db_query_rows` | `for i in range(len(params)): sql.replace("?", f":param_{i}", 1)` | `convert_qmarks(sql, prefix="param_")` + `named_bindings(params, "param_")` |
| `backend/core/database_config.py` | `_execute_postgresql_query` | 同上（`replace('?', …)`） | 同上 |
| `backend/core/database_config.py` | `_execute_postgresql_update` | 同上 | 同上 |
| `backend/core/database_config.py` | `execute_insert` | `for i, p in enumerate(params): sql = sql.replace('?', f':param_{i}', 1)` | 同上 |

> ⛔ **注意**：`execute_insert` **不在**卡面点名的两条路径内，但它是**同一算法、同一缺陷**
> （同一个 `replace('?', ...)` 逐个替换模式）。卡面验收标准写的是「两条路径统一使用引号感知的转换」，
> 若只改两条，`execute_insert` 会**继续保留同一缺陷** ⇒ 口径分裂、后续再次踩坑。
> 故一并收敛，并在此显式登记，供编排方复核。

### 1.3 兼容层收敛（薄封装）

**`backend/core/compat_db.py::_convert_qmarks`** —— 原为独立实现的引号感知版本
（卡面建议直接复用）。本次改为**薄封装** `convert_qmarks(sql, prefix="_p")`：

- 保留原导出名与语义（占位符名前缀 `_p` → `:_p0`），既有测试
  `backend/tests/unit/test_qa_r4_compat_db.py::test_qmark_conversion_skips_literals` 无需改动
- **消除口径分裂**：原 compat_db 版本只处理引号、**不处理注释**；新实现两者都处理

> ℹ️ 为什么不直接把 compat_db 的实现抽出来给三条路径用？
> 因为 compat_db 版本**不支持注释**，且 `execute_insert` 等 4 处需要**同一份**代码。
> 反向收敛（compat_db → qmark_params）能保证「唯一事实源」，比「3 处路径 → compat_db + compat_db 独立」
> 的双源结构更稳。

### 1.4 导入路径处理（避免 dual-import 风险）

三条路径的 `qmark_params` 导入统一用**绝对导入 + fallback**：

```python
try:
    from backend.core.qmark_params import convert_qmarks
except ImportError:  # pragma: no cover - 兼容 core.* 导入路径
    from core.qmark_params import convert_qmarks
```

与各文件既有的双路径兼容写法一致（`compat_db` / `database_config` 已有同款模式）。
实测三条路径拿到的是**同一个模块对象**（`backend.core.qmark_params`）：

```
compat_db.convert_qmarks     -> backend.core.qmark_params
database_config.convert_qmarks-> backend.core.qmark_params
database_config.named_bindings-> backend.core.qmark_params
quota_engine.convert_qmarks   -> backend.core.qmark_params
ALL SAME MODULE OBJECT: OK
```

`core.compat_db` 单独导入路径也实跑通过（`core.qmark_params`）。

> ℹ️ `core.database_config` 在**只把 backend 目录放 sys.path** 时导入失败 ——
> 根因是它**既有的**无条件 `from backend.core.db_url_resolution import …`（非本次改动引入）。

---

## 2. 涉及路径

### 新增

- `backend/core/qmark_params.py`
- `backend/tests/integration/test_qmark_literal_conversion.py`（13 条用例）

### 修改

- `backend/services/quota_engine.py`（`_db_query_rows` PG 分支）
- `backend/core/database_config.py`（`_execute_postgresql_query` / `_execute_postgresql_update` / `execute_insert`）
- `backend/core/compat_db.py`（`_convert_qmarks` → 薄封装）

> ⛔ **未触碰其它卡的测试文件**（卡面约束）。`backend/tests/unit/_dialect_compat.py`
> （测试层助手）**未被业务代码 import** —— 业务代码引的是 `backend/core/qmark_params.py`。

---

## 3. API / 行为变化

**无对外 API 变化。** 纯内部实现替换：

| 项 | 说明 |
|---|---|
| HTTP 端点 | 无增减、无字段变更 |
| DB schema | 无变更（不涉及迁移） |
| 命名占位符名 | 仍为 `:param_0` / `:param_1` …（**未变**），`compat_db` 侧仍为 `:_p0` |
| SQL 执行语义 | **仅在原实现会出错时**改变（原实现错 ⇒ 现在对）；原先正确的 SQL 行为不变 |
| 数据订正 | **不需要**（本缺陷只影响「运行时拼 SQL」，不产生错存量数据） |

### 行为差异（唯一一处）

输入 SQL 的**字面量或注释里含 `?`**、且排在真占位符之前时：

- 修复前：字面量被污染 + 真占位符残留裸 `?` ⇒ PG `SyntaxError`
- 修复后：字面量原样保留 + 真占位符正确替换 ⇒ 正常执行

原先不含 `?` 字面量的 SQL（仓库内**全部**现有调用点）行为**完全不变**。

---

## 4. 如何验证

### 4.1 新增用例（真实 PG）

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_e212520f/backend && \
env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  AG_TEST_DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
    tests/integration/test_qmark_literal_conversion.py -v
```

**实测输出**：`13 passed, 1 warning in 2.33s`

| 用例 | 覆盖 |
|---|---|
| `TestConvertQmarksUnit::*`（7 条） | 纯算法层（两种方言都跑）：字面量 `?` 在前 / 双占位符 / 无占位符 / 双引号标识符 / 转义单引号 / 注释 / 旧算法对照 |
| `TestDbQueryRowsLiteralQmarkOnPostgresql::*`（3 条） | 真实 PG 上 `quota_engine._db_query_rows` |
| `TestExecutePostgresqlFacadeOnPostgresql::*`（3 条） | 真实 PG 上 `db_manager.execute_query` / `execute_update` / `execute_insert` |

### 4.2 判据（**不是**「参数个数一致」）

卡面明确指出：「绑定 dict 个数 == 命名占位符个数」**恒成立**（两者都由 `len(params)` 推导），
**不能**用它判断转换正确性。

本卡采用的有效判据：

```
转换后残留裸 `?` 数 == 0        （裸 ? = 引号/注释之外的 ?，即没被替换干净的真占位符）
```

（QA 报告里「残留裸 `?` 数: 2」用的是**全部 `?` 字符**计数口径；本卡的
`count_unquoted_qmarks` 用**引号外**计数口径。两者都能证伪旧实现 ——
旧实现在同一输入下：全部计数 = 2、引号外计数 = 1（真占位符残留），
新实现两者均为 0。）

### 4.3 变异鉴别力自证（**关键**）

把三处转换改回 `replace('?', ..., 1)` 逐个替换（隔离变异脚本，验证后已还原）：

**变异后（真实 PG）**：

```
6 failed, 7 passed, 1 warning in 2.23s

FAILED test_literal_qmark_before_placeholder_executes_correctly
       - sqlalchemy.exc.ProgrammingError: (psycopg2.errors.SyntaxError):
         syntax error at or near "AS"
         LINE 1: SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val
FAILED test_two_placeholders_with_leading_literal_executes_correctly
FAILED test_mutation_legacy_replace_algorithm_goes_red
FAILED test_execute_query_with_leading_literal_qmark
FAILED test_execute_update_with_leading_literal_qmark
FAILED test_execute_insert_with_leading_literal_qmark
```

⇒ 报错信息与卡面 QA 探针实测**完全一致**（`syntax error at or near "AS"`，
`SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val`）。

**还原后**：`13 passed`。

> 变异覆盖 **全部 3 条 PG 路径**（quota_engine / _execute_postgresql_query /
> _execute_postgresql_update / execute_insert），每条都有独立用例变红。

### 4.4 全量回归（真实 PostgreSQL 16.15）

```bash
cd <worktree>/backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  AG_TEST_DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
    tests -q --tb=line -p no:randomly
```

**实测（rebase 后终检）**：

```
====== 1502 passed, 8 skipped, 2 xfailed, 55 warnings in 93.56s (0:01:33) ======
PG_RC=0
```

⇒ **失败数 = 0 ✅**（基线 `1489 passed` + 本卡新增 13 条 = 1502）

### 4.5 SQLite 侧（不得引入新失败）

```bash
cd <worktree>/backend && env -u PYTHONPATH -u AG_TEST_DATABASE_URL PYTHONPATH= \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
    tests -q --tb=no -p no:randomly
```

**实测**：

```
= 9 failed, 1485 passed, 16 skipped, 2 xfailed, 55 warnings in 78.57s (0:01:18) =
SQLITE_RC=1
```

- **9 failed 与基线完全相同**（基线 `9 failed, 1478 passed`）
- **归属独立核实**：`git stash push --include-untracked` 把本卡全部改动撤下，
  在**干净的 HEAD 版本**上单独跑那 2 个文件 → **同样 9 failed** ⇒ 属既有
  PG-only 设计性守卫，**非本卡引入**
- 差数构成：`1485 = 1478 + 7`（本卡 13 条中 7 条为纯算法层，两方言都跑）
  ｜ `16 skipped = 10 + 6`（本卡 6 条 PG-only 用例在 SQLite 下 skip）

---

## 5. 验收标准逐条对照

| # | 验收标准 | 状态 | 验证方式 |
|---|---|---|---|
| 1 | 两条路径（`quota_engine._db_query_rows`、`database_config._execute_postgresql_query/update`）统一使用**引号感知**的转换 | ✅ | §1.2 表；全部 3 处均改为 `convert_qmarks` + `named_bindings`（附 `execute_insert` 一并收敛，§1.2 注） |
| 2 | 新增回归用例：字面量含 `?` 且排在真占位符**之前**；断言 ① 执行结果正确 ② **残留裸 `?` 数 == 0** ③ 绑定参数个数与占位符个数一致 | ✅ | `test_qmark_literal_conversion.py` 13 条；`_assert_clean_conversion` 三项判据同时断言 |
| 3 | **变异鉴别力**：改回 `replace("?", ..., 1)` ⇒ 用例必须变红 | ✅ | §4.3：**6 failed / 7 passed**，报错与 QA 探针实测一致 |
| 4 | 真实 PG 下全量回归**失败数 = 0**（基线 1489 passed / 0 failed） | ✅ | §4.4：`1502 passed, 8 skipped, 2 xfailed`，**PG_RC=0** |
| 5 | SQLite 侧不得引入新失败（基线 9 failed / 1478 passed） | ✅ | §4.5：`9 failed, 1485 passed`；stash 对照证明 9 条为既有守卫 |
| 6 | 只改业务实现与配套测试，不越界改其它卡的测试文件 | ✅ | §2 路径清单：仅 2 个业务文件 + 1 个新兼容层 + 1 个新测试文件 |

---

## 6. 风险 / 未做项

### 6.1 已知边界（**不在本卡范围**，已登记）

**PostgreSQL JSONB 存在操作符 `data ? 'key'`** 在**引号之外**，与位置占位符语法同形，
无法用词法扫描区分 ⇒ 本转换会把它当成占位符。

- **仓库现状**：全仓 grep **无任何** JSONB `?` 操作符用法 ⇒ 无影响
- **触发条件**：将来若引入 `payload ? 'key'` 这类 JSONB 查询，且该 SQL 走
  `execute_query(query, [params])`（list 位置参数）路径
- **建议**：引入 JSONB 操作符时改用 `payload ? 'key'` 的**命名参数**写法
  （`execute_query(sql, {"key": "key"})` 走 dict 分支，不做 `?` 转换），
  或用 `@>` / `jsonb_exists()` 函数替代

### 6.2 未做项

| 项 | 说明 |
|---|---|
| 未改 `backend/tests/unit/_dialect_compat.py` | 测试层助手，业务代码不得 import（卡面明确）—— 本卡未引入任何对它的依赖 |
| 未改 `backend/tests/integration/test_pgwrite_execute_query_commit.py` 内复刻的旧算法 | 那是**别的卡**的变异复刻器（用于证明 BUG-PGWRITE-02 的鉴别力），**故意保留旧写法**，不动 |
| 未做生产库订正 | 本缺陷不产生错存量数据 ⇒ 无需订正（与 BUG-VERIFY-ALL 的时区存量订正无关） |
| 未合并进 `develop` | 按卡面要求在独立 worktree 提交，合并由编排方执行 |

### 6.3 风险评估

- **风险等级：低**。改动只影响「PG 分支的 `?` 占位符转换」这一处内部逻辑
- **无 schema 变更、无数据订正、无 API 变更**
- 现有全部调用点（`quota_engine` 3 条 SQL + `database_config` 门面被调用的 SQL）
  **均无字面量 `?`** ⇒ 行为不变，全量回归 0 failed 已证
- SQLite 侧不受影响（sqlite3 原生支持 `?` + list，不走该转换路径）

---

## 7. 与其他角色的接口

- **无前端影响**（无 API 契约变化）
- **QA**：
  - 本卡新增 `backend/tests/integration/test_qmark_literal_conversion.py`（13 条），
    归属本卡（backend）—— 若 QA 后续要扩充，可直接在此文件追加
  - 该文件在 **SQLite 下 6 条 skip**（PG-only 设计，与既有
    `test_pgwrite_quota_param_binding.py` 同款处理）
- **编排方**：分支 `fix/qmark-literal-01-backend`，commit `cc1af0fa`，
  已 rebase 到 `develop` @ `8d84899a`（rebase 后已重跑 PG 全量 + SQLite 全量，数字见 §4.4 / §4.5）
