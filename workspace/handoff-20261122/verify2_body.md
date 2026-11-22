## 目标

在 **真实 PostgreSQL** 环境下独立复验**三项**修复，确认缺陷已消除且未引入回归：
`BUG-QUOTA-PG-01`（quota_engine 参数绑定）、`BUG-COLLECT-TZ-01`（CollectorManager 缺参 + 会话时区）、
`BUG-TESTDIALECT-01`（测试夹具 SQLite 方言）。
其中 dialect 修复是**其它修复能否被真实验证的前提** —— 夹具坏了则用例根本没跑到被测逻辑。

## 上下文文件

- **上游修复卡**：`t_44656ae9`（quota）、`t_8aabf6b7`（collector）—— 读取其交接文档中的
  修复说明与**变异鉴别力结论**（仅作参考，**不得直接引用其结论作为通过依据**）。
- **上游修复卡**：`t_56b2e02d`（dialect）—— 其交接文档与修复说明。
- **编排方实测证据**：`workspace/t_44656ae9/quota-pg-evidence.md`
- **编排方实测证据**：`workspace/t_56b2e02d/test-dialect-evidence.md`
- **编排方实测证据**：`workspace/t_8aabf6b7/tz-write-read-asymmetry-evidence.md`
  （修复前真实 PG 全量 `114 failed / 1352 passed`，根因 `quota_engine.py:54`）。
- **原始 QA 报告**：`workspace/t_d16ba4fc/bug-report-pg-write-and-citation-405.md`。
- **仓库**：`/Volumes/software/new-code/autograph.ai`，分支 `develop`。

## 验收标准

- [ ] 在**真实 PostgreSQL**（非 SQLite）下运行后端全量测试：
      `AG_TEST_DATABASE_URL=postgresql://...@127.0.0.1:<port>/<db> pytest tests -q`
      失败数必须为 **0**（修复前为 114）；若仍有失败，须逐条判定是缺陷还是环境问题。
- [ ] 独立核验 `backend/services/quota_engine.py` 的参数绑定修复：
      读源码确认 list 与 dict 两种入参形态都被正确处理（**读代码，不采信上游描述**）。
- [ ] 对修复点做**独立变异验证**：自行把修复改坏（不是复用上游的变异模板），
      确认相关用例**变红**；变异后仍绿 ⇒ 用例无鉴别力，必须重写用例。
- [ ] 在真实 PG 下调用带配额闸的业务端点（至少覆盖关键词分析 / AI 内容生成），
      确认 HTTP **非 500**，且配额计数在 PG 中真实落库（用 SQL 直查核对行数）。
- [ ] 独立核验 `CollectorManager` 修复：读 `workflow_engine.py` 调用点与
      `collector_manager.py` 构造函数签名，确认必需参数已正确传入。
- [ ] 独立核验 `is_session_expired` 时区修复：用**同一时刻**分别以 UTC 与本地时区
      构造时间边界，确认过期判定不再因 8 小时偏移而误判（断言具体预期值，不写“基本正确”）。
- [ ] **复核 quota 的 `?` → 命名占位符转换安全性**：修复把 SQLite 风格 `?` 逐个替换为
      `:param_N`。必须自行构造一条 SQL，其字面量中**含有 `?` 字符**（例如
      `WHERE note LIKE '%?%'` 或 JSON 文本里的问号），确认替换不会误伤字面量内的 `?`
      （逐个 replace 遇错位置即缺陷）。同时确认转换后参数个数与绑定 dict 一致。
- [ ] 前端全量测试 `npx vitest run` 全绿 + `npx vue-tsc --noEmit` RC=0。
- [ ] **重点复核 `is_session_expired` 的读写不对称**：修复把写入侧改为
      `datetime.now(timezone.utc)`（带 `+00:00`），但 PG 列若是
      `timestamp without time zone`，回读时 `+00:00` 会被截断成 naive UTC 墙钟；
      而 SQLite TEXT 会完整保留 `+00:00`。
      必须**分别**在真实 PG 与 SQLite 各构造一条记录，验证：
      ① PG 回读值形态；② SQLite 回读值形态；
      ③ 两者在**同一断言**下都判定为「未过期」/「已过期」；
      ④ 进程 TZ 设为 `Asia/Shanghai` 与 `UTC` 两次，判定结果**必须一致**
      （旧实现在 CST 进程会提前 8 小时误判过期）。
      **只测一条路径即视为未通过。**
- [ ] 复核 `_exec_collect` 的返回值：`collect()` 返回 dataclass `CollectionResult`，
      用例须断言 `collected_count` / `items` 取自其字段，
      且断言 workflow 的 `status` 不再是 `failed`（旧行为因缺 `config_manager` 必崩）。
- [ ] **核验 dialect 修复**：确认 6 个夹具文件
      （`test_p1a_batch_operations_auth.py`、`test_p1a_publish_consistency.py`、
      `test_p1b_quota_usage.py`、`test_qa_r2_batch_publish_status.py`、
      `test_p1b_org_unification.py`、`test_p1b_keyword_quota.py`）在
      **PG 与 SQLite 两侧都通过**，且改动**只限测试夹具层**（业务代码零改动）。
- [ ] **核验 dialect 修复的鉴别力**：自行把某条夹具改回 SQLite 方言
      （`datetime('now')` 或 `?`），确认该文件用例在 PG 下**变红**；
      变异后仍绿 ⇒ 用例无鉴别力，必须重写。
- [ ] **核验 quota 修复的线上等价性**：确认修复后**重启后端容器**，
      启动日志出现 `quota 缓存启动重建完成（回填 N 个 key）` 而非
      `回退空缓存`；N=0 时必须说明是测试库确无 `quota_usage` 行还是修复失效。
- [ ] 迁移链未回归：`alembic_version` 仍为 `geo_ai_visibility_p0_v1`，
      且真实表/列数与修复前一致（**修复前后必须都取数并标注时刻**，只报一个数字无效）。

## 产出路径

`workspace/t_<本卡ID>/verify-quota-and-collector.md`

报告须含：每个验收项的**实际命令与实际输出**（不得只写结论）、
变异前后的对比结果、取数时刻与 commit。

## 阻塞上报

- 若真实 PostgreSQL 不可用：**停止**，写阻塞说明到 `workspace/<任务ID>/阻塞说明.md`，
  看板状态标注 blocked。**禁止**改用 SQLite 验证（SQLite 的 autocommit 行为会掩盖本缺陷）。
- 若修复未合入 `develop`：等待上游，**不得**自行合并或自行修复。
- 若复验失败：不得自行修复，须写全证据交回编排方重新派单。
- 凭据（DSN 口令等）一律写 `[REDACTED]`，不得写入报告或看板。

## 四、编排方已实测发现的疑点（必须独立判定，不得直接采信）

编排方在 **真实 PostgreSQL** 下把已合并的两个修复合到一起跑全量，得到：

```
16 failed, 1470 passed, 8 skipped, 2 xfailed   （修复前为 115 failed）
```

其中 **3 条失败来自 collector 卡自己新增的测试**（worker 自报该文件通过，两者矛盾，必须查清）：

| 失败用例 | 实测报错 | 疑点 |
|---|---|---|
| `test_past_expiry_consistent_across_representations` | `assert repo.is_session_expired(sid_cst) is True` 实际为 `False` | 插入 CST 表示（`+08:00`）后判定为「未过期」 |
| `test_create_writes_aware_utc_expiry_and_session_not_expired` | 写入的 expires_at 实际为 `'2026-11-23 09:45:14.069640'`（**空格分隔、无 `+00:00`**） | 断言以为拿到 `isoformat()`，实际像是 SQLite `CURRENT_TIMESTAMP` 默认格式 ⇒ **该用例可能根本没走到修复后的写入路径** |
| `test_legacy_naive_compare_breaks_aware_row` | `pytest.raises(TypeError)` 未触发 | 旧实现比较时未抛 TypeError ⇒ 变异模拟可能与真实旧实现不一致 |

**要求**：
- 逐条判定这是「**用例设计错误**」还是「**实现缺陷**」，给出判定依据（读代码 + 实测），
  结论写进报告；**两者都不可接受** —— 用例错误要修用例（并说明为何原用例不成立），
  实现缺陷要退回修复方。
- 特别核验 `test_temp_result_repository_tz.py` 的 fixture 是否在**真实 PG** 下真的连到了 PG：
  该文件的 `_insert_expiry` 用 `?` 占位符直插，SQLite 下可用、PG 下会报错
  ⇒ 若该文件实际只跑在 SQLite，则它对 PG 路径**没有鉴别力**，
  必须在 PG 下重跑（这正是本卡要抓的点）。
- 若判定为用例缺陷，**不得**为了让「全绿」而删断言或放宽断言；
  修好的用例必须仍能对旧实现变红。

## 五、真实 PG 全量的基线（编排方已取数，供对比）

| 阶段 | 命令 | 结果 |
|---|---|---|
| 修复前（develop `329d1389`） | `AG_TEST_DATABASE_URL=... pytest tests -q --tb=line -p no:randomly` | `115 failed, 1351 passed` |
| 合并 quota+collector 后（编排方组合 worktree 实测） | 同上 | `16 failed, 1470 passed` |

失败数从 115 降到 16；剩余 16 条须逐条判定。

## 六、编排方已核实的存量数据事实（2026-11-22 17:58）

| 环境 | `temp_collection_results` 行数 | `expires_at` 列类型 |
|---|---|---|
| 本机 Docker 线上测试版（`autograph-test-pg`） | **0 行**（含 `expires_at` 非空 0 行） | `timestamp without time zone` |
| 本地验证库（`:55432`） | 测试残留 | `timestamp without time zone` |

⇒ **线上测试版无存量行 ⇒ 存量误判风险为零**，可直接验证修复。
⇒ 但**生产库有存量**：旧实现写入的是**本地墙钟**（CST），修复后判定侧按 **UTC 墙钟**解读
⇒ 存量行会被误判「未过期」最多 8 小时。**回归卡必须给出生产侧结论**：
① 是否需要数据迁移（把存量 `expires_at` 按 UTC 重新解读）；② 若不迁移，误判窗口多长；
③ 该风险是否阻断本次上线。

## 七、编排方对 quota 修复的技术预审结论（已核实，非阻塞）

- `quota_engine._db_query_rows` 的转换算法（`?`→`:param_N` + list→dict）
  与 `database_config._execute_postgresql_update` **完全一致**，方向正确。
- 全仓扫描确认：**无 JSONB `?` 操作符**、**无 SQL 字符串字面量内含 `?`**（仅有正则里的 `?`）
  ⇒ 按序替换**无操作符误伤风险**。
- `quota_engine.py` 内 3 条走 PG 分支的 SQL，占位符数与参数列表长度**逐一核对一致**
  （含 `usage_count - ?` 重复占位那条 = 6 占位符 / 6 参数）。
- ⇒ **quota 修复技术预审通过**，回归卡重点放在「端到端是否真的不再 500」。

## 八、编排方自查撤回记录（诚实性要求）

- 我曾怀疑 `quota_engine.py:727` 那条 UPDATE 有「7 个 `?` 对 6 个参数 ⇒ 残留 `?`」的缺陷。
  **实测证伪**：实际为 6 占位符 / 6 参数，残留 0。**该怀疑撤回。**
- 我曾判断 collector 失败 2 的实测值 `'2026-11-23 09:45:14.069640'` 是
  「SQLite `CURRENT_TIMESTAMP` 默认格式」。**该判断错误**，实际是
  **PostgreSQL `timestamp without time zone` 的回读格式**（PG 规范化并截断偏移）。
  撤回理由：同一文件 SQLite 下 `7 passed`、真实 PG 下 `3 failed`，格式差异正是 PG 行为。


## 九、编排方已独立完成 quota 变异验证（2026-11-22 18:50）—— 可直接复用，但回归卡仍须自行复核

编排方在隔离 worktree（基于 develop `6e37856c`）对 quota 修复点做了独立变异：

- **基线**：真实 PG 跑 `backend/tests/integration/test_pgwrite_quota_param_binding.py`
  → `4 passed`，**RC=0**
- **变异**：把 `quota_engine.db_query_rows` 的 PG 分支改回
  `session.execute(text(sql), params)`（修复前行为）
  → `3 failed`，**RC=1**，错误签名与原缺陷完全一致：
  `sqlalchemy.exc.ArgumentError: List argument must consist only with dictionaries`

⇒ **该回归用例对 BUG-QUOTA-PG-01 有鉴别力**（铁律③/④成立）。
证据文件：`workspace/t_44656ae9/mutation-verification-quota.md`

**要求**：回归卡**不得**直接引用本结论作为通过依据；
必须自行做一次**独立**变异（不得复用上述变异模板）并确认变红。

附带发现：变异后日志出现
`feature=citation_check: List argument must consist only with dictionaries`
⇒ 同一缺陷不只影响 quota 引擎，**citation_check 链路同样受影响**；
修复点选在通用 PG 分支 ⇒ 覆盖面正确。回归卡应顺带确认 citation 链路端到端不再 500。

## 十、编排方已定位 dialect 卡剩余失败的真正根因（2026-11-22 18:35）

**这是本轮最重要的发现，回归卡必须知晓，否则会重复踩坑。**

`test_p1a_publish_consistency.py` 的 2 条失败（`test_alembic_head_has_publish_org_id_column`、
`test_alembic_publish_org_id_column_nullable_and_indexed`）**不是 SQL 方言问题**：

### 根因：Inspector 惰性 + `finally` 里 DROP DATABASE

`_fresh_alembic_inspector` 的 PG 分支执行顺序：

```
CREATE DATABASE "ag_fresh_xxx"      # 成功
alembic upgrade head                 # 成功（迁移链完整跑通）
insp = sa.inspect(eng)               # ← 惰性：此刻不建连接
eng.dispose(); return insp            # ← 返回惰性对象
finally: DROP DATABASE IF EXISTS     # ← 库在此被删
```

测试体里第一次真正调用 `insp.get_table_names()` 时，库**已被 DROP**
⇒ `FATAL: database "ag_fresh_xxx" does not exist`。

**编排方最小复现实测输出**：

```
inspect created (lazy), no connection yet
finally DROP executed
→ sqlalchemy.exc.OperationalError: (psycopg2.errors.ObjectInUse)
  database "ag_fresh_8ff4670e82" is being accessed by other users
```

**为什么 SQLite 永远绿灯（假绿）**：SQLite 分支的临时文件在 session 结束前一直存在，
Inspector 之后连接照样读得到 ⇒ **SQLite 全绿是假绿**，PG 才暴露。
这正是「稳定≠正确」的教科书案例。

### 已实测排除的假设（回归卡不必重复排查）

| 假设 | 实测结果 |
|---|---|
| CREATE DATABASE 权限不足 | `agtest` 为 superuser（`rolcreatedb=t`） |
| CREATE 语句失败 | 独立脚本实测库**确实被创建**（`exists after create: 1`） |
| DSN 密码被脱敏成 `***` | `render_as_string(hide_password=False)` 已用；`make_url(...).password` 非空 |
| alembic 解析 DSN 时选错库 | `resolve_db_url` 分支 2（URL 以 postgres 开头）返回的正是临时库 URL |
| alembic upgrade 把库 DROP 了 | 独立脚本：upgrade 前后 `exists: 1` |

### 正确修法（dialect 卡应采用）

必须让**实际元数据查询发生在 DROP 之前**：在 try 块内把
`get_table_names()` / `get_columns()` 等结果**物化成 dict/list** 再返回，
**不得**把惰性 Inspector 返回给测试体。

证据文件：`workspace/t_56b2e02d/root-cause-lazy-inspector.md`

### 对回归卡的额外要求

回归卡在核验 dialect 修复时，必须额外确认：
**修复后的夹具在 DROP 之前就取完了元数据**（读代码确认返回值不是惰性 Inspector）；
并对该修复点做**独立变异**（把返回值改回惰性 Inspector 形态）确认在 PG 下变红。
若 dialect 卡仍返回惰性 Inspector，**该卡不得判定通过**。

## 十一、编排方最新实测基线（2026-11-22 18:30，取数时刻）

| 阶段 | 结果 |
|---|---|
| 修复前（develop `329d1389`） | `115 failed, 1351 passed, 8 skipped, 2 xfailed`（69.16s） |
| + quota 卡 + collector 卡（组合 worktree） | `15 failed, 1471 passed, 8 skipped, 2 xfailed, 55 warnings`（90.97s） |

剩余 15 条归类（编排方实测归因）：

| 类别 | 条数 | 归属 |
|---|---|---|
| collector 卡新增 PG 时区用例不自洽 | 3 | 已在 `workspace/t_08eac8c5/collect-tz-regression-findings.md` 归档；**回归卡须正式判定是「用例缺陷」还是「实现缺陷」** |
| dialect 卡的惰性 Inspector + 待覆盖文件 | 12 | dialect 卡处理中 |

## 十二、线上测试版当前状态（2026-11-22 18:47，编排方实测）

- 固定域名 `https://autograph.storyfactory.dpdns.org` **端到端登录成功**，
  跳转 `/dashboard`，「增长工作台」正常渲染（浏览器实测，非仅 HTTP 码）。
- `/geo/ai-visibility` 正常渲染（**注意正确路径是 `/geo/ai-visibility`，
  `/ai-visibility` 是 404 —— 不要误判为回归**）。
- 线上 quota 三个端点全部 HTTP 200；后端日志 `ArgumentError` 计数 **0**。
- 四个容器全部 healthy；`alembic_version = geo_ai_visibility_p0_v1`，110 表。
- 固定域名跨境延迟 1.3–11.2 秒，偶发一次 URLError（LAX 链路波动，非应用故障；
  本地网关瞬时毫秒级）。**不得把跨境波动写成应用缺陷。**


## 十三、最终基线更新（2026-11-22 20:00，dialect 卡已合并后）

**develop 合并提交**：`bfddcd56`（含 `6ed3dd7c` + `c8048281`），交接文档 `f6070c20`。

### 编排方在合并后独立复跑的真实 PostgreSQL 全量

```
3 failed, 1484 passed, 8 skipped, 2 xfailed, 55 warnings in 89.41s
```

演进曲线（全部真实 PG、同一 DSN 口径）：

| 时刻 | commit | 结果 |
|---|---|---|
| 17:37 | `329d1389`（修复前） | `115 failed, 1351 passed` |
| 18:03 | quota + collector | `16 failed, 1470 passed` |
| 19:20 | `6ed3dd7c`（dialect 第一批） | `13 failed, 1474 passed` |
| **20:00** | **`bfddcd56`（dialect 全部）** | **`3 failed, 1484 passed`** |

### 剩余 3 条 —— 全部是 collector 卡的新增用例

```
tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_past_expiry_consistent_across_representations
tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_create_writes_aware_utc_expiry_and_session_not_expired
tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_naive_compare_breaks_aware_row
```

⇒ **本卡的核心任务就是裁决这 3 条**：是「用例设计缺陷」还是「实现缺陷」。
编排方已完成的独立取证见 `workspace/t_08eac8c5/collect-tz-regression-findings.md`，
**但本卡必须自行判定，不得直接采信编排方或 collector 卡的结论**。

### SQLite 侧数字（编排方 20:01 实测）

```
9 failed, 1476 passed, 10 skipped, 2 xfailed
```

**这 9 条全部是设计意图的 fail-closed 守卫，不是缺陷**：
- `tests/integration/test_pgwrite_execute_query_commit.py`（3 条）
- `tests/integration/test_pgwrite_retain_tz.py`（6 条）

二者均为 **PostgreSQL 专属回归**，在 `db_type != "postgresql"` 时显式失败
（`test_pgwrite_retain_tz.py:31-35`），以防有人在 SQLite 下误以为已验证。
**判据**：这些用例在**真实 PG** 下必须绿 —— 编排方实测它们在 PG 全量中**已不在失败清单**。
本卡须复核这一点，**不得**把 SQLite 下这 9 条记为失败。

### dialect 卡的独立性核验（编排方已做，本卡须复核）

- `6ed3dd7c` + `c8048281` **只改 `backend/tests/**`**，业务代码零改动 ✔
- Inspector 惰性物化形态正确：`insp.get_table_names()` 在 try 块内立即调用并物化，DROP 在 finally ✔
  ⇒ **本卡须自行确认修复后的夹具返回值不是惰性 Inspector**，
  并对该修复点做**独立变异**（改回惰性形态）确认 PG 下变红。

## 十四、模型可用性提示

上一轮 dialect 卡因 worker profile 的 `glm-kimi` provider 持续返回
`502 Upstream request failed` 而长时间零产出（3h45m）。
本卡若遇到同类情况：
**读 `~/.hermes/profiles/qa/logs/agent.log` 确认是否 provider 故障**，
若是，用 `hermes kanban set-model <task_id> claude-opus-5-5 --provider cc-unlimited`
+ `hermes kanban reclaim <task_id>` + `hermes kanban dispatch --max N` 重新派发
（**reclaim 不会删除 worktree，未提交改动不丢**）。
