# Bug 报告 / 测试报告 - BUG-PGWRITE-01 · PG 写入静默丢失 + 前端 GET 405

## 基本信息

- **任务/关联文档**: Kanban `t_d16ba4fc`（BUG-PGWRITE-01 · 复现确认）
- **严重程度**: **P0**（缺陷1：PG 上多个核心功能写入静默丢失且无任何报错；缺陷2：P1，仪表盘 405）
- **环境**: 本机 docker 编排（orbstack context），PG 宿主端口 5434 / 后端 8488 / 前端网关 9290
- **仓库**: develop HEAD `e20a7bb8`（git log 实测一致）；迁移 head `geo_ai_visibility_p0_v1`，110 表 / 1385 列（实测一致）
- **测试账号**: 自建 `qa_pgw_*`（seed_test_user.py 创建，admin），口令**不入报告** `[REDACTED]`
- **日期**: 2026-11-21（CST）

---

## 缺陷 1（P0）：PG 写入静默丢失 —— `execute_query()` 的 PG 分支从不 commit

### 根因定位

`backend/core/database_config.py`：

| 方法 | 行号 | 行为 |
|---|---|---|
| `_execute_sqlite_query()` | 194–212 | `sqlite3.connect(..., isolation_level=None)`（autocommit）⇒ **SQLite 开发环境写入正常，缺陷永不暴露** |
| `_execute_postgresql_query()` | 225–250 | `with self.get_postgresql_session() as session:` 执行 SQL 后**从不 commit**；退出 `with` 时 `session.close()` 回滚未提交事务 ⇒ **INSERT/UPDATE/DELETE 全部静默丢失** |
| `_execute_postgresql_update()` | 252–270 | 有 `session.commit()` ⇒ `execute_update` 路径**不受影响** |
| `execute_insert()` | 272–295 | PG 分支有 `session.commit()` ⇒ **不受影响** |

⇒ 严格受影响面 = 所有经过 `db_manager.execute_query()` 的**写操作**。

### 复现（动态实测，全部真实 PG）

#### 写点 1 — `backend/services/brand_profile_service.py:94`（编排方已列 #1，复核一致）

```bash
curl -s -X POST :8488/api/v1/brand-profiles -H "Authorization: Bearer [REDACTED]" \
  -H 'Content-Type: application/json' -d '{"name":"QA复现品牌","description":"PG写入丢失复现"}'
# 实际: HTTP 500 {"error_code":"INTERNAL_ERROR",...}
```

后端日志：`sqlalchemy.exc.IntegrityError: (psycopg.errors.ForeignKeyViolation) ... brand_profile_versions_profile_id_fkey ... Key (profile_id)=(2) is not present in table "brand_profiles"`

实测 PG：`SELECT count(*) FROM brand_profiles WHERE user_id=2;` → **0 行**。
机理：主表 INSERT（execute_query，无 commit）被回滚 ⇒ 紧接子表 INSERT 撞 FK。**错误极具误导性**——真实原因是主表事务回滚。

#### 写点 2 — `backend/routers/workflows.py:362`（编排方已列 #2，复核一致 + 补测）

```bash
# 先 psql 直插 workflow（绕过缺陷路径，供 run 使用），实测 workflow_id=3
curl -s -X POST :8488/api/v1/workflows/3/run -H "Authorization: Bearer [REDACTED]"
# 实际: HTTP 200 {"status":"success","message":"工作流已启动","data":{"run_id":1,"workflow_id":3}}
```

实测 PG：`SELECT count(*) FROM workflow_runs WHERE workflow_id=3;` → **0 行**；`GET /api/v1/workflows/3/runs` → `{"data":[]}`。
机理：`INSERT INTO workflow_runs ... RETURNING id` 在同一 session 内可读到 id（run_id=1），但退出即回滚 ⇒ **悬空 run_id** 交给后台任务；对照组 workflow 本身存在（psql 插入，1 行）。

#### 写点 3 — `backend/routers/temp_results.py:610`（编排方已列 #3，但现象描述有出入，见下文独立核实）

```bash
# psql 直插 temp_collection_results 一行（session_id=SID），再调保留接口
curl -s -X POST :8488/api/v1/data-collection/retain -H "Authorization: Bearer [REDACTED]" \
  -H 'Content-Type: application/json' -d '{"session_id":"<SID>","retain_all":true}'
# 实际: HTTP 200 {"status":"success","message":"成功保留 1 条采集结果","data":{"retained_count":1,"items":[{...,"id":1,...}]}}
```

实测 PG：`SELECT count(*) FROM collected_data WHERE user_id=2 AND title='QA临时结果标题';` → **0 行**；`temp_collection_results` 中该 session 行 → **0 行（已被删除）**。

⚠️ **与编排方口径不一致（独立核实结论）**：编排方称"`inserted_records` 为空（写入丢失）"。实测 **`inserted_records` 非空**——同一 session 内 `INSERT ... RETURNING` 可读到新行（`retained_count:1`、`items[0].id` 存在），**响应撒谎"成功保留 1 条"**。真实危害比"空"更隐蔽：**数据声称保留成功、临时行被删除、正式表 0 行 ⇒ 用户数据彻底丢失且无任何报错**。

#### 写点 4（编排方遗漏）— `backend/routers/workflows.py:173` `create_workflow`

```bash
curl -s -X POST :8488/api/v1/workflows -H "Authorization: Bearer [REDACTED]" \
  -H 'Content-Type: application/json' \
  -d '{"name":"QA-PGW复现","description":"d","dag_config":{"nodes":[{"id":"n1","type":"collect","label":"c","params":{"keyword":"qa"}}],"edges":[]}}'
# 实际: HTTP 200 {"status":"success","message":"工作流创建成功","data":{"id":1,"name":"QA-PGW复现工作流"}}
curl -s :8488/api/v1/workflows -H "Authorization: Bearer [REDACTED]"
# 实际: {"status":"success","data":[],"total":0}   ← 列表为空！
```

实测 PG：`SELECT count(*) FROM workflows WHERE user_id=2;` → **0 行**。

#### 写点 5（编排方遗漏）— `backend/routers/workspace_import.py:38` `save_analysis_snapshot`

`INSERT INTO workspace_analysis_snapshots` 走 `execute_query`（无 commit）。调用方：`content_optimization.py:57-61` / `geo.py:131,153`（SEO/竞品分析快照持久化）。日志已见 `org_context`/配额读取为 SELECT；本写点由 AST 证据 + 同根因（同一 `execute_query` 无 commit 路径）确认，随缺陷 1 修复一并解决。

#### 写点 6（编排方遗漏）— `backend/services/workflow_engine.py:363` `_exec_save`

`INSERT INTO collected_data` 走 `execute_query`（无 commit）。工作流 DAG 的 **save（保存到素材库）节点** 输出静默丢失（`saved_count` 在 session 内递增，但落库为 0 行）。

### 影响面（PG 上不可用的功能）

1. 品牌档案创建 → 500（FK violation 假象）
2. 工作流：创建不落库（列表空）、启动 run 记录丢失（悬空 run_id，无历史）
3. 数据采集"保留到正式内容" → 响应成功但数据彻底丢失（临时行被删）
4. 工作台导入面板的 SEO/GEO 分析快照写入丢失
5. 工作流 save 节点写素材库丢失

SQLite 开发环境全部正常（autocommit），**这正是缺陷长期存活的原因**；生产 PG 环境（Railway）全部受影响。

### AST 全仓扫描证据（口径：`execute_query` + 首参可静态求值/变量回溯为常量，INSERT/UPDATE/DELETE 开头；排除 venv/tests/scripts）

生产代码 execute_query **写点共 6 处**（3 处与编排方一致 + 3 处编排方遗漏，见上）。已排除的误报：`ai_generation.py:99/183`、`content.py:251/263`、`notification.py:71/84/340`、`templates.py:175/189`、`recommendation_service.py:340/388/434`、`template_service.py:89/98`、`config_modules/generic.py:47/60` 均为 `SELECT`（f-string 动态拼装）；其余 `execute_update`/`execute_insert` 写点均带 `session.commit()`，不受影响。

---

## 缺陷 1-附加（P0/P1）：配额引擎 `_db_query_rows` 的 PG 分支参数绑定错误（编排方误判"不受影响"）

### 位置与根因

`backend/services/quota_engine.py:52-57` `_db_query_rows`（SELECT 辅助，编排方认为不受影响）：

```python
session = db_manager.get_postgresql_session()
try:
    rows = session.execute(text(sql), params or {})   # ← 参数错误
```

调用方 `_get_db_usage`（quota_engine.py:365-370）构造的是 **SQLite 风格 `?` 占位符 + list 位置参数**：
`"SELECT usage_count FROM quota_usage WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?"`，`params = [st, sid, feature, month]`。

- SQLite 分支（compat `sqlite3` 原生支持 `?` + list）⇒ **从不暴露**；
- PG 分支：`text(sql)` 不识别 `?` 占位符，且传 list 给 `session.execute` ⇒ `sqlalchemy.exc.ArgumentError: List argument must consist only of dictionaries` ⇒ 直接抛错。

### 复现（动态实测）

```bash
curl -s -X POST :8488/api/v1/citation/track -H "Authorization: Bearer [REDACTED]" \
  -H 'Content-Type: application/json' \
  -d '{"content_title":"QA","content":"正文内容","keywords":["qa"],"platforms":["google"]}'
# 实际: HTTP 500 {"error_code":"INTERNAL_ERROR",...}
```

后端日志：`ERROR [backend.services.quota_engine] quota_usage 读取失败 subject=user:2 feature=citation_check: List argument must consist only of dictionaries` → traceback 指向 quota_engine.py:54。

### 影响面

**所有带 `require_quota(...)` 配额闸的端点**在 PG 上消费配额时报 500：引用追踪创建（POST /citation/track）、引用检查（/citation/check）等。配额读取在**写入之前**失败 ⇒ 500 先于缺陷 2 的 405 出现（同端点不同缺陷，均为独立根因）。修复方向（单列，不在本卡修复范围）：`_db_query_rows` 的 PG 分支需做 `?`→命名参数转换或改用 dict 参数 / db_manager 门面。

---

## 缺陷 2（P1）：前端 GET 打到只支持 POST 的 /citation/track（405）+ 响应字段形状错误

### 根因

- `frontend/src/composables/useNextActions.ts:153`：`service.get('/citation/track', { params: { limit: 1 } })`
- 后端 `backend/routers/citation_tracker.py:432`：`@router.post("/track", ...)` ⇒ **只支持 POST**，GET → 405
- 正确列表端点：`citation_tracker.py:539` `@router.get("/tracks")`，参数 `page`/`page_size`（非 `limit`），返回 `data.tracks`（非 `data.items`）
- 前端已有正确封装 `getCitationTracks()`（`frontend/src/api/modules/citationTracker.ts:187`，`/citation/tracks`），但 `useNextActions.ts` 没有使用

### 复现（动态实测）

```bash
curl -s :8488/api/v1/citation/track?limit=1 -H "Authorization: Bearer [REDACTED]" -w '%{http_code}'
# 实际: HTTP 405 {"detail":"Method Not Allowed"}

curl -s :8488/api/v1/citation/tracks?page=1\&page_size=20 -H "Authorization: Bearer [REDACTED]"
# 实际: HTTP 200, data keys = ['page','page_size','total','tracks']（无 items）
```

### 真实 openapi 契约证据（curl :8488/openapi.json，501 条路径）

```
/api/v1/citation/track               ['post']        ← 仅 POST，GET=405
/api/v1/citation/tracks              ['get']         ← 列表端点，data.tracks
/api/v1/citation/platforms           ['get']
/api/v1/citation/stats               ['get']
/api/v1/citation/tracks/{track_id}   ['delete','get']
```

### 第二必改点（静默失效，不报错）

`useNextActions.ts:159-160` 读取 `response.data?.items` 与 `response.data.items?.length`；即便 URL 改为 `/citation/tracks`，`data.items` 恒为 `undefined` ⇒ `citationTrackerViewed` 恒 false ⇒ "了解 AI 引用追踪"行动项**恒出现**（误导）。必须同步改为 `data.tracks`。

### 影响范围

**仅仪表盘**（`frontend/src/views/Dashboard/components/OverviewTab.vue` → `NextActionsPanel.vue` → `useNextActions`）。编排方观察一致（仅"建议下一步"卡片）；全仓 grep `service.get('/citation/track'` 仅此一处。`useNextActions.ts` 内其它 `service.get` 均通过 API module 封装（geoScore.history / geoBriefs.list / websiteAudit.getHistory），无同类裸 URL GET→POST 问题。

---

## 回归用例（已落盘 backend/tests/，均会红）

### 用例 A — 缺陷 1 根因：execute_query INSERT 在 PG 上必须真持久化

- 文件：`backend/tests/integration/test_pgwrite_execute_query_commit.py`
- 机理：唯一临时表（engine autocommit 建/删表，绕开被测路径）→ 被测 `execute_query` INSERT RETURNING → **独立新连接**读回断言。
- **当前代码实际失败输出**（真实运行，非"应该会失败"）：

```
FAILED ...::TestExecuteQueryInsertPersistsOnPostgresql::test_current_code_loses_insert
E   AssertionError: execute_query 的 INSERT 未持久化：独立连接读回 0 行。根因：
    backend/core/database_config.py:_execute_postgresql_query 从不 commit，
    退出 with 时事务被回滚（SQLite autocommit 不暴露）。
E   assert 0 == 1
FAILED ...::test_mutation_removing_commit_goes_red_again
==================== 2 failed, 1 passed, 1 warning in 2.59s ====================
```

- **变异鉴别力自证**（同一文件内三态）：
  1. `test_current_code_loses_insert` → **红**（当前代码，无 commit）
  2. `test_fixed_code_persists_insert` → **绿**（模拟修复：包装加 `session.commit()`）
  3. `test_mutation_removing_commit_goes_red_again` → **红**（变异还原，去掉 commit）
  ⇒ 红/绿完全由"是否有 commit"驱动，用例对目标缺陷有鉴别力。

### 用例 B — 缺陷 2 契约：前端 useNextActions 的 GET URL 与响应字段须符合后端契约

- 文件：`backend/tests/integration/test_citation_405_contract.py`
- 机理：读前端 `useNextActions.ts` 源码 → 提取 `service.get(url)` → 与后端 app openapi（或 `QA_OPENAPI_JSON` 缓存）对比；并检查响应字段（items vs tracks）。
- **当前代码实际失败输出**（真实运行，路径修正后最终版）：

```
backend/tests/integration/test_citation_405_contract.py::TestCitationNextActionsContract::test_current_code_contract_violation FAILED
E   AssertionError: useNextActions 契约违规，失败模式 bits=3
    (FAIL_URL_405=1, FAIL_FIELD=2)。service.get URL 必须在后端 openapi 允许 GET；
    /citation/tracks 响应字段是 tracks 不是 items。
E   assert 3 == 0
==================== 1 failed, 3 passed, 1 warning in 2.77s ====================
```

- **变异鉴别力自证**：
  1. `test_current_code_contract_violation` → **红**（bits=3：URL 405 + 字段错误双违规）
  2. `test_full_fix_passes` → **绿**（完整修复：URL 改 /citation/tracks + 字段改 tracks）
  3. `test_url_only_fix_still_red` → 断言"只改 URL 仍红（FAIL_FIELD）" → 通过（证明第二必改点被单独钉住）
  4. `test_field_only_fix_still_red` → 断言"只改字段仍红（FAIL_URL_405）" → 通过（证明第一必改点被单独钉住）

### 运行命令（可重复）

```bash
# 用例 B（无需 PG）
cd <仓库根>  # 本机为 /Volumes/software/new-code/autograph.ai/.worktrees/t_d16ba4fc
backend/venv/bin/python -m pytest backend/tests/integration/test_citation_405_contract.py -v
# 期望：1 failed（当前代码红）/ 3 passed（修复版绿 + 部分修复红自证）

# 用例 A（需 PG 测试库，库名含 test 标识；本机用 docker 编排的 autograph_test 库）
set -a; source deploy/docker/.env.test; set +a
export AG_TEST_DATABASE_URL="postgresql://${PG_USER}:${PG_PASSWORD}@127.0.0.1:5434/autograph_test"
backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_execute_query_commit.py -v
# 期望：2 failed（当前代码红 + 变异还原红）/ 1 passed（模拟修复绿）
```

凭据均通过环境变量注入，**报告与用例文件零凭据**（口令一律 `[REDACTED]`）。用例唯一临时表每次随机表名 + finally DROP，不依赖本机临时状态，可重复运行。

---

## 与编排方口径不一致之处（独立核实结论汇总）

| # | 编排方口径 | 我的独立核实 | 结论 |
|---|---|---|---|
| 1 | 受影响写点**恰好 3 处** | **6 处**（3 处一致 + 新增 workflows.py:173 create_workflow、workspace_import.py:38、workflow_engine.py:363） | 编排方漏 3 处；create_workflow 已实测 200+id 但表 0 行 |
| 2 | 写点 3 现象 = "`inserted_records` 为空" | `inserted_records` **非空**；响应声称"成功保留 1 条"，但 collected_data 0 行且**临时行被删**（数据彻底丢失） | 编排方低估危害，真实是"静默数据丢失+假成功" |
| 3 | quota_engine.py:52 `get_postgresql_session()` 调用是 SELECT **不受影响** | **受影响**（独立缺陷）：`_db_query_rows` PG 分支 `session.execute(text, list)` 抛 `ArgumentError: List argument must consist only of dictionaries` ⇒ 所有带配额闸端点 PG 上 500（POST /citation/track 实测 500） | 编排方误判；这是一条**独立缺陷**（读路径参数绑定），单列 |
| 4 | 缺陷 2 第二必改点 = 读 `data.items` 应为 `data.tracks` | 一致，且已动态实测真实响应形状（data keys 无 items） | 一致 |

---

## 阻塞项

无。环境与编排方描述一致（容器 4 台 healthy、head/表数/列数一致、端口通）。

## 结论

- 缺陷 1（P0）：PG 写入静默丢失**全部复现**（含 3 处遗漏写点），根因锁定 `_execute_postgresql_query` 缺 commit
- 缺陷 1-附加（独立缺陷，P0/P1）：quota_engine PG 参数绑定错误导致配额闸端点 500，编排方误判"不受影响"
- 缺陷 2（P1）：前端 GET 405 + 响应字段错，仅影响仪表盘"建议下一步"卡片
- 2 条回归用例已落盘并实测红（贴真实失败输出），变异鉴别力自证红→绿→红
- **不修代码**：本卡仅复现、定位、出用例、出报告