# 后端交接 · TEST-IDRANGE-01：citation 测试无上界清理改有上界区间

- 任务卡：`t_7c976619`
- 仓库 worktree：`/Volumes/software/new-code/autograph-fix-idrange`（只在此目录改动）
- 分支：`fix/test-idrange-cleanup-20261107`（起点 `c721bec7` = `origin/develop` tip）
- 修复 commit：`0f0dae3fb479c85f815548642752ca56de58bdbf`（**未合并 develop、未推远端**，合并与推送由编排方决定；本报告是第二个独立 commit，只含文档）
- 环境确认：`pwd` = `/Volumes/software/new-code/autograph-fix-idrange`，`git branch --show-current` = `fix/test-idrange-cleanup-20261107`
- 解释器：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（worktree 内无 venv，按门禁脚本自身文档的口径使用主仓 venv；Python 3.12.11 / pytest 9.1.1）

---

## 一、原问题

`backend/tests/api/test_citation_single_platform_free.py` 的 teardown 用**无上界通配**清理测试数据：

```python
db_manager.execute_update("DELETE FROM users WHERE id >= ?", [_ID_BASE])            # _ID_BASE = 997_900_000
db_manager.execute_update("DELETE FROM organizations WHERE id >= ?", [_ID_BASE])
db_manager.execute_update("DELETE FROM quota_usage WHERE subject_id >= ?", [_ID_BASE])
db_manager.execute_update("DELETE FROM organization_members WHERE user_id >= ?", [_ID_BASE])
db_manager.execute_update("DELETE FROM citation_tracks WHERE user_id >= ?", [_ID_BASE])
db_manager.execute_update("DELETE FROM citation_history WHERE citation_track_id IN (SELECT id FROM citation_tracks WHERE user_id >= ?)", [_ID_BASE])
```

`>= 997_900_000` 没有上界 ⇒ 全仓任何 id 大于该基址的测试数据都会被本文件顺手清掉。同进程内 pytest 全量运行时，
其它测试文件（独立 id 段）在**同一会话的隔离 SQLite 库**上的数据会被这个 teardown 扫掉。

### 重叠号段清单（本卡扫描口径 `backend/tests/`，逐个实读文件确认）

| 文件 | 号段起点 | 是否落在原无上界范围内（`>= 997_900_000`） | 本卡是否改动 |
|---|---|---|---|
| `backend/tests/api/test_citation_single_platform_free.py`（本卡） | `_ID_BASE = 997_900_000` | —（清理发起方） | ✅ 加下上界 |
| `backend/tests/unit/test_p1a_frozen_state.py` | `_ORG_BASE = 998_300_000` | **是** ❌ 会被误删 | 否（对方已有上界） |
| `backend/tests/unit/test_month_window_boundary.py` | `ORG_CORE = 998_400_001` | **是** ❌ 会被误删 | 否（对方按 = 精确删） |
| `backend/tests/unit/test_g203_sqlite_dict_order.py` | `ORG_G203 = 998_400_101` | **是** ❌ 会被误删 | 否（对方按 = 精确删） |
| `backend/tests/unit/test_p2_q3_batch1_auth.py` | 编排方已迁至 `997_400_xxx` | 否（< 997_900_000） | **否（禁止改动，已遵守）** |
| `backend/tests/unit/test_p1b_org_unification.py` | `_ORG_BASE = 997_800_000` + 上界 `+10_000` | 否（上界 997_810_000） | 否 |
| `backend/tests/unit/test_p1b_quota_usage.py` / `test_p1b_quota_contract.py` / `test_p1b_keyword_quota.py` | 均带 `AND xxx < ?` | 否 | 否 |

### 全仓扫描：无第三处无上界清理（本卡口径 `backend/tests/`）

`search_files("DELETE FROM", backend/tests)` 共 45 处命中，逐条判定后：
- **带 `>= ?` 且无上界**的清理只有本卡目标文件（改动前 5 条 + 1 条子查询）；
- 其余 `>= ?` 全部带 `AND xxx < ?`；
- `test_p2_q3_batch1_auth.py:30` 的命中是**注释文本**（描述本缺陷本身），不是执行代码。

改动后再次全量扫描：`backend/tests/` 内已无任何「带 `>= ?` 但无上界」的清理语句。

---

## 二、改动内容（只改 1 个文件、只改该文件清理段）

文件：`backend/tests/api/test_citation_single_platform_free.py`（`1 file changed, 41 insertions(+), 7 deletions(-)`）

1. **保留号段起点 `_ID_BASE = 997_900_000`，新增开区间上界**

```python
_ID_SEQ = itertools.count(1)
_ID_BASE = 997_900_000
_ID_LIMIT = _ID_BASE + 10_000      # = 997_910_000
```

上界取值依据（真实最大值，不是估）：
- 本文件每个用例调用 1 次 `_make_org_user`，`org_id = _ID_BASE + n*2`，`user_id = org_id + 1`；
- 全文件共 **18 个用例**（`test_paid_default_scans_all_ai_platforms` 参数化 3 个），`pytest --collect-only` 实测 `collected 18 items`；
- ⇒ 实际用到的最大 id = `_ID_BASE + 18*2 + 1 = 997_900_037`；
- 上界取 `_ID_BASE + 10_000` ⇒ 覆盖 n ≤ 4999（余量约 270 倍，够同一进程内重复执行/新增用例）；
- 且 `997_910_000 < 998_300_000`，**严格小于**所有邻居号段（998_300_xxx / 998_400_xxx / 998_400_1xx），不存在反向误删。

> ⚠️ 已规避任务单点名的陷阱：**没有换号段**（如迁到 `997_950_xxx` 仍 > 997_900_000，会被对方无上界清理扫掉），而是「保留起点 + 加上界」。

2. **6 条清理语句全部补上界**（5 张表 + 1 条子查询）

```python
DELETE FROM citation_history  WHERE citation_track_id IN
      (SELECT id FROM citation_tracks WHERE user_id >= ? AND user_id < ?)
DELETE FROM citation_tracks        WHERE user_id       >= ? AND user_id       < ?
DELETE FROM quota_usage            WHERE subject_id    >= ? AND subject_id    < ?
DELETE FROM organization_members   WHERE user_id       >= ? AND user_id       < ?
DELETE FROM users                  WHERE id            >= ? AND id            < ?
DELETE FROM organizations          WHERE id            >= ? AND id            < ?
```

表覆盖未减少：`citation_history` / `citation_tracks` / `quota_usage` / `organization_members` / `users` / `organizations`（= 原 5 张表 + 子查询表，全部在位）。

3. **清理语句抽为模块级 `_cleanup_test_data()`**：fixture `_isolate` teardown 只调用它一行。
   动因是**探针必须执行同一代码路径**（不是复制一份 SQL 去验证另一份 SQL）；为此做的最小重构，无行为变化。

未改动：其它测试文件的号段/清理逻辑（尤其 `test_p2_q3_batch1_auth.py`）、任何 `backend/` 非测试代码。

---

## 三、直接数据库探针复验（不是只跑 pytest）

探针脚本（仓库外，`~/.hermes/profiles/backend/cache/scratch/probe_idrange.py`）：
1. 起隔离 SQLite 库，按 conftest 同款方式建 schema（`alembic upgrade head` + `Base.metadata.create_all`）；
2. 插入**邻居号段哨兵行**：`998_300_002` / `998_400_002` / `998_400_101`（users 段），以及 organizations `998_300_001`/`998_400_001`，并把 organization_members / quota_usage / citation_tracks(+citation_history) 各造 1 行挂在对应哨兵 user 上；同时造 1 组本文件号段内的自有行（`997_900_002` / `997_900_003`）；
3. 直接调用 `test_citation_single_platform_free._cleanup_test_data()`（真实清理逻辑）；
4. 查询每张表哨兵行是否仍在。

### 3.1 修复后（有上界）：邻居哨兵全部存活，自有行全部清掉

```
[1] 本文件号段 _ID_BASE=997900000  _ID_LIMIT=997910000
=== 清理前（建哨兵后） ===
    organizations  邻居哨兵(998_3xx/998_4xx)                 = 2
    organizations  自有行(997_900_002)                      = 1
    users          邻居哨兵(998_3xx/998_4xx/998_400_1xx)     = 3
    users          自有行(997_900_003)                      = 1
    organization_members 邻居哨兵                            = 3
    organization_members 自有行                             = 1
    quota_usage    邻居哨兵                                  = 3
    quota_usage    自有行                                   = 1
    citation_tracks邻居哨兵                                  = 3
    citation_tracks自有行                                   = 1
    citation_history 邻居哨兵(按 track 归属)                    = 3
    citation_history 自有行(按 track 归属)                     = 1
    原始明细（邻居哨兵 id）: [998300002, 998400002, 998400101]

=== 清理后 ===
    organizations  邻居哨兵(998_3xx/998_4xx)                 = 2   ← 仍在
    organizations  自有行(997_900_002)                      = 0   ← 已清
    users          邻居哨兵(998_3xx/998_4xx/998_400_1xx)     = 3   ← 仍在
    users          自有行(997_900_003)                      = 0   ← 已清
    organization_members 邻居哨兵                            = 3   ← 仍在
    organization_members 自有行                             = 0   ← 已清
    quota_usage    邻居哨兵                                  = 3   ← 仍在
    quota_usage    自有行                                   = 0   ← 已清
    citation_tracks邻居哨兵                                  = 3   ← 仍在
    citation_tracks自有行                                   = 0   ← 已清
    citation_history 邻居哨兵(按 track 归属)                    = 3   ← 仍在
    citation_history 自有行(按 track 归属)                     = 0   ← 已清
    原始明细（邻居哨兵 id）: [998300002, 998400002, 998400101]
```

判定值：**修复后 邻居哨兵存活 = 12/12 行（6 张表全部存活），自有行残留 = 0**。

### 3.2 变异验证（临时把上界改回无上界）：哨兵行必须被删

变异方式：把 `_cleanup_test_data()` 的 6 条语句临时改回改动前的无上界写法（`>= ?`、单参数），同探针重跑，随后 `patch` 原样还原（`git diff` 已复核还原后仅剩本卡预期改动）：

```
=== 清理前（建哨兵后） ===
    organizations  邻居哨兵(998_3xx/998_4xx)                 = 2
    users          邻居哨兵(998_3xx/998_4xx/998_400_1xx)     = 3
    organization_members 邻居哨兵                            = 3
    quota_usage    邻居哨兵                                  = 3
    citation_tracks邻居哨兵                                  = 3
    citation_history 邻居哨兵(按 track 归属)                    = 3

=== 清理后（无上界变异版） ===
    organizations  邻居哨兵(998_3xx/998_4xx)                 = 0   ← 被误删
    organizations  自有行(997_900_002)                      = 0
    users          邻居哨兵(998_3xx/998_4xx/998_400_1xx)     = 0   ← 被误删
    users          自有行(997_900_003)                      = 0
    organization_members 邻居哨兵                            = 0   ← 被误删
    organization_members 自有行                             = 0
    quota_usage    邻居哨兵                                  = 0   ← 被误删
    quota_usage    自有行                                   = 0
    citation_tracks邻居哨兵                                  = 0   ← 被误删
    citation_tracks自有行                                   = 0
    citation_history 邻居哨兵(按 track 归属)                    = 0   ← 被误删
    citation_history 自有行(按 track 归属)                     = 0
    原始明细（邻居哨兵 id）: []
```

变异前后判定值对照：

| 场景 | 邻居哨兵存活行数（6 表合计） | 结论 |
|---|---|---|
| 修复后（有上界） | **12 / 12** | 哨兵不被误删 ✅ |
| 变异后（改回无上界） | **0 / 12** | 哨兵被全删 ⇒ 缺陷真实、判据有鉴别力 ✅ |

---

## 四、pytest 全量（`cd .../autograph-fix-idrange/backend`）

| 阶段 | 汇总行 |
|---|---|
| 改动前基线（HEAD `c721bec7`） | `====== 1411 passed, 5 skipped, 2 xfailed, 4 warnings in 66.81s (0:01:06) =======` |
| 改动后（`0f0dae3f`） | `=========== 1411 passed, 5 skipped, 2 xfailed, 4 warnings in 59.91s ============` |

`0 failed`，passed 数未减少（1411 = 1411）。定向文件：`tests/api/test_citation_single_platform_free.py` → `18 passed, 1 warning in 2.37s`（与 `--collect-only` 的 18 items 一致）。

---

## 五、P1A 门禁（完整模式，非 `--fast`）

命令（逐字）：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py`（cwd = 仓库根）

17 条判据逐条：

```
  ✅  契约符合度              (16/16 符合)
  ✅  定价事实源审计           (审计通过)
  ✅  架构文档口径            (口径一致)
  ✅  测试卫生
  ✅  预检主体一致性
  ✅  文案 / 错误码逐档一致性
  ✅  路由鉴权覆盖            (STATIC_PENDING=0; RUNTIME_OUTSIDE=0; INTERSECTION=0; UNION=0)
  ✅  P1b 频次型契约一致性
  ✅  P1b 契约 handler 运行时行为
  ✅  迁移链单 head            (p1b_saved_keywords_org_v1)
  ✅  历史库自愈契约
  ✅  函数内同名 import 遮蔽
  ✅  双身份运行时判据
  ✅  部署前置预检（GSC 三注入值）
  ✅  迁移落库 URL 决策
  ✅  部署期望值契约
  ✅  P0 基线                  (全绿)
```

计数口径：`grep -cE '^  ✅' gate_full.log` = **17**，`grep -cE '^  ❌'` = **0**，`GATE_RC=0`，
末尾签名：`✅ 门禁全通过 —— 可提交`。

---

## 六、验收标准逐条对照

| # | 验收项 | 状态 | 证据 |
|---|---|---|---|
| 1 | 第 59–63 行全部 `DELETE ... >= ?` 补上界，覆盖真实最大 id 并留余量 | ✅ | 6 条语句全部 `AND xxx < ?`；实测最大 id `997_900_037`，上界 `997_910_000`（余量 270 倍） |
| 2 | 覆盖表不少于 5 张（citation_history 子查询一并检查） | ✅ | `citation_history`/`citation_tracks`/`quota_usage`/`organization_members`/`users`/`organizations` 全覆盖 |
| 3 | 直接数据库探针复验，哨兵行必须仍在，粘贴原始输出 | ✅ | 见 §3.1（12/12 哨兵存活） |
| 4 | 变异验证：改回无上界后哨兵必须被删 | ✅ | 见 §3.2（12 → 0） |
| 5 | 全量 pytest 0 failed，passed 不减少 | ✅ | 见 §4（1411 passed / 0 failed，改前 1411） |
| 6 | P1A 门禁 17/17 全绿（完整模式） | ✅ | 见 §5（17 ✅ / 0 ❌ / RC=0） |
| 7 | 不得改动其它测试文件号段或清理逻辑（尤其 `test_p2_q3_batch1_auth.py`） | ✅ | `git show --stat 0f0dae3f` 只有 1 个文件；该文件未被触碰 |
| 8 | 不得改动 `backend/` 非测试代码 | ✅ | 同上，改动仅 1 个 tests 文件 |
| 9 | 报告落盘指定路径，含原问题/重叠号段/探针/变异/pytest/门禁 | ✅ | 本文件 |
| 10 | 只 `git add` 本卡文件提交（禁 `git add .`/`-A`/`commit -a`/`amend`） | ✅ | `git diff --cached --name-only` 提交前仅 1 个路径 |
| 11 | 报告写明改动文件清单、commit SHA、「未合并 develop、未推远端」声明 | ✅ | 见抬头与 §2 |

---

## 七、改动文件清单 / 提交

| 文件 | 变更 |
|---|---|
| `backend/tests/api/test_citation_single_platform_free.py` | 新增 `_ID_LIMIT`；清理语句抽为 `_cleanup_test_data()` 并全部补上界；fixture teardown 改调用该函数 |
| `docs/handoff/from-lingxiao/test-idrange-cleanup-修复报告-2026-11-07.md` | 本报告（独立文档 commit） |

- 修复 commit：`0f0dae3fb479c85f815548642752ca56de58bdbf`（1 file changed, 41 insertions(+), 7 deletions(-)）
- 分支：`fix/test-idrange-cleanup-20261107`
- **明确声明：未合并 develop、未推远端。** 合并与推送由编排方决定。

## 八、风险 / 未做项

- 上界 `_ID_BASE + 10_000` 与邻居最小号段 `998_300_000` 之间有 39 万 id 的空白缓冲；即使本文件未来新增用例（每例消耗 2 个 id）也不会越界，但如果有人把 `_ID_BASE` 改成别的值，必须重新核算 `_ID_LIMIT`（已在代码注释中写明依据）。
- 未新增 pytest 用例：本卡的鉴别力由「直接数据库探针 + 变异」证明（任务单要求的形态）；若后续要把该探针固化成常驻用例，需要新建卡片（涉及新增测试文件，超出本卡范围）。
- 未触碰编排方已迁移的 `test_p2_q3_batch1_auth.py`（其新号段 `997_400_xxx` 与本文件 `[997_900_000, 997_910_000)` 无交集）。
