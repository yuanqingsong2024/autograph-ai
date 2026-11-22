## 目标

在 **真实 PostgreSQL** 环境下独立复验两项修复，确认缺陷已消除且未引入回归：
`BUG-QUOTA-PG-01`（quota_engine 参数绑定）与 `BUG-COLLECT-TZ-01`（CollectorManager 缺参 + 会话时区）。

## 上下文文件

- **上游修复卡**：`t_44656ae9`（quota）、`t_8aabf6b7`（collector）—— 读取其交接文档中的
  修复说明与**变异鉴别力结论**（仅作参考，**不得直接引用其结论作为通过依据**）。
- **编排方实测证据**：`workspace/t_44656ae9/quota-pg-evidence.md`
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
