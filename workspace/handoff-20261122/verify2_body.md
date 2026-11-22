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
