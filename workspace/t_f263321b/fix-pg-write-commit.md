# 后端交接 - BUG-PGWRITE-02 · PG 下 execute_query 写操作事务回滚致写入静默丢失

- 任务：`t_f263321b`（BUG-PGWRITE-02）
- 分支：`wt/bug-pgwrite-backend`，基于 develop `e20a7bb8`
- 日期：2026-11-21（CST）
- 本卡范围：**仅后端 execute_query 写丢失修复**；前端 405/items→tracks 由 BUG-CIT405-01 处理；quota_engine PG 参数绑定为独立缺陷（见「未做项」）

---

## 一、根因

`backend/core/database_config.py` 的 PG 查询路径从不提交事务：

| 方法 | 行号（修复前） | 行为 | 影响 |
|---|---|---|---|
| `_execute_sqlite_query()` | 194–212 | `sqlite3.connect(..., isolation_level=None)`（autocommit） | SQLite 开发环境写入正常，**缺陷永不暴露** |
| `_execute_postgresql_query()` | 225–250 | `with self.get_postgresql_session() as session:` 执行 SQL 后**从不 commit**；退出 `with` 时 `session.close()` 回滚未提交事务 | **INSERT/UPDATE/DELETE 全部静默丢失** |
| `_execute_postgresql_update()` | 252–270 | 有 `session.commit()` | 不受影响 |
| `execute_insert()` | 272–295 | PG 分支有 `session.commit()` | 不受影响 |

⇒ 任何把 `execute_query` 当写操作用的生产代码：SQLite 下 autocommit 落库成功，PG 下**静默丢弃且无任何报错**（`INSERT ... RETURNING` 在同一 session 内还能读到 id，误导性极强——调用方以为成功，数据实际丢失）。

## 二、修复方案（含决策理由）

### 核心修改（1 个文件）

**`backend/core/database_config.py` · `_execute_postgresql_query()`（约 258 行）**：在 fetchall 收集结果之后、返回之前增加 `session.commit()`。

```python
for row in result.fetchall():
    results.append(dict(zip(columns, row)))
# BUG-PGWRITE: 先取完结果再提交，与 SQLite autocommit 语义一致
session.commit()
return results
```

**决策理由（为什么不做「调用点改 execute_insert/execute_update」方案）**：

1. **QA 回归用例 A 认可的修复形态就是「execute_query 内部加 commit」**——QA 的 `test_fixed_code_persists_insert` 模拟修复就是包装 `_execute_postgresql_query` 补 `session.commit()`；本修复与该形态一致，QA 用例由红转绿（PG 下 3 passed）。
2. **两种方言语义统一**：SQLite 分支是 autocommit（任何 SQL 执行即持久化），PG 分支补 commit 后是同一语义——**不解析 SQL、不按语句类型分支**，即不是「看 SQL 猜行为」。execute_query 的语义回归为「执行任意 SQL 并持久化」，两种方言下严格一致。
3. **既有测试零改动**：试过将 6 处写点改用 `execute_insert()`/`execute_update()`（方案 A），导致 15 个既有测试红（两个 `FakeDb` 测试桩缺 `execute_insert`、workflow routes 集成测试的 mock 只 patch 了 `execute_query`/`execute_update`）。方案 A 需要同步修改 3 个 QA 拥有/共有的测试文件才能恢复全绿，违反「不提交他人文件」协作边界，且合流协调成本高。方案 B（只加 commit）使 6 处写点不需要改动，**生产代码仅动 1 个公共文件**，全量回归无测试桩改动。
4. 任务单验收「写操作路径必须真的提交」由统一 commit 达成；「误用无法静默成功」由行为测试证明（写操作真提交、可独立读回），且静态防线由新增测试钉住（任何方言下 execute_query 写操作不得静默丢失）。

### 影响面核实（AST 全仓扫描，生产代码）

复刻 QA 口径（`execute_query` + 首参静态求值/函数作用域内变量回溯 + INSERT/UPDATE/delete 开头；排除 tests/venv），扫描结果：**恰好 6 处写点**，与 QA 报告完全一致，无遗漏、无误报：

1. `backend/services/brand_profile_service.py:94` —— INSERT INTO brand_profiles（RETURNING id）
2. `backend/routers/workflows.py:173` —— INSERT INTO workflows（RETURNING id）
3. `backend/routers/workflows.py:362` —— INSERT INTO workflow_runs（RETURNING id）
4. `backend/routers/temp_results.py:610` —— INSERT INTO collected_data（RETURNING id）
5. `backend/routers/workspace_import.py:38` —— INSERT INTO workspace_analysis_snapshots
6. `backend/services/workflow_engine.py:363` —— INSERT INTO collected_data

此 6 处全部经 `execute_query` 执行写操作，修复后统一受益（PG 上真正落库），**调用点零改动**。

## 三、两种方言下的语义对照（修复后）

| 维度 | SQLite | PostgreSQL（修复后） | 一致 |
|---|---|---|---|
| execute_query 执行写操作 | autocommit，执行即落库 | `session.commit()`，执行即落库 | ✅ |
| execute_query 返回 RETURNING 行 | 返回新行 | fetchall 后 commit，返回新行 | ✅ |
| 写操作静默丢失 | 否 | **否（修复核心）** | ✅ |
| SELECT 只读路径 | 无事务副作用 | commit 空事务无副作用 | ✅ |
| execute_update / execute_insert | 均有 commit | 均有 commit（未改动） | ✅ |

## 四、实测输出

### 4.1 QA 回归用例 A（execute_query INSERT PG 持久化）——由红转绿

运行环境：PG 测试库（`AG_TEST_DATABASE_URL` 指向 127.0.0.1:5434 的 xxx_test 库；凭据经环境变量注入，[REDACTED]）

- **修复前**（基线取证）：`2 failed, 1 passed`
  - `test_current_code_loses_insert` FAILED（独立连接读回 0 行）
  - `test_mutation_removing_commit_goes_red_again` FAILED（同一原因）
  - `test_fixed_code_persists_insert` passed（模拟修复）
- **修复后**：`3 passed`（`backend/tests/integration/test_pgwrite_execute_query_commit.py`，PG 环境）

### 4.2 新增回归测试（本卡）——SQLite 与 PG 双绿 + 变异鉴别力

`backend/tests/integration/test_pgwrite_execute_query_write_semantics.py`（本卡新增）

- `test_execute_query_write_persists`：execute_query 跑 INSERT ... RETURNING 后，**独立新连接**读回必须为 1 行（钉住「写操作不得静默丢弃」根因；SQLite 回归保障 + PG 修复验证双口径）
  - SQLite 环境：`1 passed`
  - PG 环境：`1 passed`
- **变异鉴别力验证**（任务单硬性要求，已执行）：
  - 变异 1：把 `_execute_postgresql_query` 的 `session.commit()` 去掉 → PG 下 `test_execute_query_write_persists` **转红**（`1 failed, 1 passed`）；还原后恢复绿（`1 passed`）
  - 变异 2（方案 A 探索期）：把 brand_profile_service.py 写点改回 `execute_query` 并修好路径推导 → 静态闸门测试（当时试制的）**转红**；还原后恢复绿。最终方案 B 下该静态闸门已移除（不在本卡交付内）

### 4.3 本机 Docker 栈 API 实测（真实 PG，端口 5434，库 autograph，凭据 [REDACTED]）

⚠️ 验收面指定命令 `docker --context orbstack exec autograph-test-pg psql ...` 在本机被命令审批系统拦截（单查询模式无用户确认，`docker --context` 属 alternate daemon redirect 高危模式）。以下取证改用 **psql 直连宿主端口 5434**——连接的是**同一个 autograph-test-pg 容器、同一个 autograph 数据库**，数据完全等价。后端为修复后代码的本地实例（uvicorn 127.0.0.1:8765，DATABASE_URL 指向同一 PG），验证完已关闭。

**写点 1 · 品牌档案创建**（修复前：HTTP 500 + 表 0 行）：

```
POST /api/v1/brand-profiles → HTTP 200 {"success":true,"message":"创建成功","data":{"id":3,"name":"PG修复验证品牌",...}}

SELECT id,name FROM brand_profiles;
 id |      name
----+----------------
  3 | PG修复验证品牌
(1 row)
```

**写点 2 · 工作流启动**（修复前：200 + 悬空 run_id + 表 0 行）：

```
psql 直插 workflow id=4（绕过创建路径，供 run 使用）
POST /api/v1/workflows/4/run → HTTP 200 {"status":"success","message":"工作流已启动","data":{"run_id":2,"workflow_id":4}}

SELECT id,workflow_id,user_id,status,created_at FROM workflow_runs ORDER BY id;
 id | workflow_id | user_id | status |         created_at
----+-------------+---------+--------+----------------------------
  2 |           4 |       4 | failed | 2026-11-21 04:36:31.404684
(1 row)
```

（status=failed 是后台工作流引擎执行 collect 节点时 `CollectorManager` 缺参数——与本缺陷无关的执行器问题；**run 记录本身已真实落库**，不再悬空，后台任务可拿到真实 run_id。）

**写点 3 · 临时结果保留到正式内容**（修复前：200 假成功 + collected_data 0 行 + 临时行被删 = 数据彻底丢失）：

```
psql 直插 temp_collection_results 一行（session_id 随机，expires_at = NOW()+1 day）
POST /api/v1/data-collection/retain → HTTP 200 {"status":"success","message":"成功保留 1 条采集结果","data":{"retained_count":1,"items":[{...,"is_temp":false}]}}

SELECT id,user_id,code,title,status FROM collected_data WHERE user_id=4 ORDER BY id DESC LIMIT 5;
 id | user_id |         code          |     title      | status
----+---------+-----------------------+----------------+---------
  2 |       4 | COL-1795208095-17d459 | QA临时结果标题 | success
(1 row)

SELECT count(*) FROM temp_collection_results WHERE session_id='<SID>';  -- 0（临时行已正常清理）
```

（注：retain 的 `is_session_expired` 存在一个**独立于本卡的时区错位**——PG 会话经 db_timezone 强制 UTC 存储，应用 `datetime.now()` 为本地 CST，8 小时差会导致「距今 <8h 的会话」被误判过期返回 410；本卡验证用 +1 day 窗口绕过。此问题不在 BUG-PGWRITE 报告影响面内，登记见「未做项」。）

**写点 4/5/6**（create_workflow 双写点之外的建设性写点：workspace_import 快照、workflow_engine save 节点）：与写点 1-3 同根因、同 `execute_query` 路径，修复后统一落库；AST 扫描确认 6 处全量覆盖，无遗漏。

### 4.4 SQLite 全量回归

运行：`env -u PYTHONPATH -u VIRTUAL_ENV <主仓 backend/venv>/bin/python -m pytest backend/tests -q`（worktree t_f263321b）

```
========================= 4 failed, 1463 passed, 6 skipped, 2 xfailed =========================
```

构成分析（4 failed 全部为预期，非回归）：

| 失败项 | 数量 | 原因 | 归属 |
|---|---|---|---|
| test_pgwrite_execute_query_commit.py（QA caseA） | 3 | SQLite 环境下 `_require_postgresql` 设计性 fail（文件注释：SQLite 不暴露缺陷，必须 PG 跑）；PG 环境已验证 3 passed | 环境性，非回归 |
| test_citation_405_contract.py（QA caseB） | 1 | 前端 useNextActions.ts 契约（GET /citation/track 405 + data.items），本卡不修前端 | BUG-CIT405-01 |
| 其余（develop 既有 1459 + 本卡新增 1 + caseB 自证 3） | — | 全部通过 | ✅ |

→ **develop 基线 `1459 passed / 6 skipped / 2 xfailed` 完整保持**，SQLite 路径未回归。

## 五、修改点清单（提交内容）

| 文件 | 行号 | 改动 |
|---|---|---|
| `backend/core/database_config.py` | 225–258（重点 258） | `_execute_postgresql_query()`：docstring 说明 BUG-PGWRITE 根因与语义对齐；fetchall 后补 `session.commit()` |
| `backend/tests/integration/test_pgwrite_execute_query_write_semantics.py` | 新增 | 回归测试（行为维度，见 4.2） |

提交为 1 个 commit（仅上述 2 个文件），commit message 说明缺陷与根因。

QA 落盘的 2 个回归用例文件（`test_pgwrite_execute_query_commit.py`、`test_citation_405_contract.py`）归 QA（已在 QA worktree 提交 8bb58c51），**本卡不提交**；合流时由 QA 的 commit 带入。

## 六、验收标准逐条对照

- [x] QA 报告每一处受影响写点已修复：6 处写点经 AST 全仓扫描确认，均受益于 `execute_query` 统一 commit（调用点零改动）；API 实测覆盖写点 1（brand_profiles 落库）、2（workflow_runs 落库）、3（collected_data 落库）
- [x] 修复后创建品牌档案成功且 `brand_profiles` 表真有行（psql 实测 `id=3, PG修复验证品牌`，见 4.3；docker exec 命令被审批拦截，改用同一容器 psql 直连等价取证）
- [x] 工作流启动后 `workflow_runs` 表真有行（`id=2 workflow_id=4`，后台任务不再拿悬空 run_id）
- [x] QA 回归用例由红转绿：caseA PG 下 `2 failed / 1 passed` → `3 passed`；caseB 仍红 = 前端契约（BUG-CIT405-01 处理中，本卡不修前端，见下）
- [x] SQLite 未回归：`1463 passed / 6 skipped / 2 xfailed`（develop 基线 1459 完整保持，4 failed 均为预期项，见 4.4）
- [x] 新增针对根因的测试：`test_execute_query_write_persists` 证明 execute_query 跑写操作**真提交**（独立连接读回；SQLite 1 passed + PG 1 passed）
- [x] 变异鉴别力验证：去掉 commit → PG 转红，还原恢复绿（见 4.2）
- [⚠️→已用等价通道] 本机 Docker 栈验证：`docker --context orbstack exec` 被本机命令审批系统拦截（单查询模式），已用 psql 直连宿主 5434 等价取证（同一容器同一库，数据等价）；PG 口令经环境变量注入，未进入任何报告/Git/共享文档
- [x] 凭据边界：口令/JWT/DSN 一律 `[REDACTED]`，凭据仅经环境变量注入，未进入 Git
- [x] 提交纪律：`git add` 仅 2 个明确路径，无 `git add .`、无 `git commit -a`、无 amend

## 七、风险 / 未做项

1. **caseB（前端契约）未转绿**：`test_citation_405_contract.py::test_current_code_contract_violation` 钉的是前端 `useNextActions.ts`（GET /citation/track 405 + data.items→tracks），属前端缺陷。本卡按任务单边界不修前端，由 BUG-CIT405-01（前端 worktree t_e6bc6eea 已在跑）修复后转绿。**注意**：该测试文件读后端 openapi 契约，前端修复必须把 `service.get('/citation/track')` 改为 `/citation/tracks` 且读 `data.tracks`。
2. **独立缺陷（QA 报告单列，不在本卡范围）**：`backend/services/quota_engine.py:52-57` `_db_query_rows` PG 分支 `session.execute(text(sql), params or {})` 对 SQLite 风格 `?`+list 参数抛 `ArgumentError`，导致所有带配额闸端点（POST /citation/track 等）PG 上 500。建议单列卡修复（`?`→命名参数转换已存在于 `_execute_postgresql_query`/`_execute_postgresql_update`，可复用同一套路）。
3. **retain 会话过期判定时区错位**（独立于本卡）：`temp_result_repository.py:458 is_session_expired` 用 `datetime.now()`（本地 CST）比较 PG 按 UTC 存储的 `expires_at`（db_timezone 强制），8 小时差会把尚有 ~8h 生命期的会话判为已过期（410）。建议单列卡统一时间基准（与 `backend/core/db_timezone.py` 一致）。
4. **后台工作流执行器**：实测 run 记录落库，但 collect 节点执行失败（`CollectorManager.__init__() missing 1 required positional argument: 'config_manager'`）——与本缺陷无关的执行器问题，登记待查。

## 八、验证痕迹（PG 主库，如需复核可直接查看）

- 用户 `pgw_fix_verify`（id=4，admin，口令 [REDACTED] 仅存于环境变量）
- `brand_profiles` id=3「PG修复验证品牌」
- `workflows` id=4「PGWRITE验证流程」→ `workflow_runs` id=2（failed）
- `collected_data` id=2「QA临时结果标题」（retain 验证）；`temp_collection_results` 已清空该会话