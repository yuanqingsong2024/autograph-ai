# P1b QA 阻塞说明 —— @qa（2026-10-28）

## ✅ 已解除（中间态）+ 根因分析留档

> ⭐ **§50 已裁决解除（@qa 加注 2026-10-28）**：P0 基线红根因已消除——
> ① 那条 content_optimization 403 契约测试已在 c18ceef7 修复（走生产 app）；
> ② B 形态 quota_usage 共享污染为 @backend 在途中间态（已提交 HEAD，当前 backend/services 无 M）；
> ③ 当前全量 1180 passed / 0 failed，门禁 REAL_EXIT=0。
> 本文件保留为历史记录，不再作为活阻塞。

> 本文件原为 P1a/P1b 阶段 QA 阻塞上报（B 形态 subject 共享污染导致 P0 基线红）。
> 指挥官 2026-10-28 实跑裁决：**当前不复现**（同工作区全量 1170 passed / 0 failed），
> 判定为报告时点的**中间态**（@backend 在途改 quota_engine 期间）。
> ⚠️ 根因分析被采纳（落盘速查表 §37/§38）：机制可信，作为**历史留档**保留。

### 现象（报告时点，已消失）
- 门禁 P0 基线：5-6 failed（test_smoke_core / test_quota_engine_gap010 / test_quota_gate / integration / api）
- 典型：`test_quota_gate.py::test_users_do_not_share_count` **单跑 1 passed / 全量红**
- 我的 P1b 4 文件：36 passed / 0 failed（不受影响，独占段 + teardown 自证）

### 根因（实跑定位，指挥官 §37.4 独立记录吻合）
@backend 在途改动 `backend/services/quota_engine.py` 引入 **B 形态（决策 29/架构 §6.10：quota_usage 表 = DB 权威源）**：
- `check_and_decrement` 改为「DB quota_usage 权威判定 → 未超限先写 DB → 刷缓存」
- quota_usage 表是 conftest **会话级临时库**（所有测试共享同一 DB 文件）

**测试顺序依赖链**：
1. P0 老测试共用 subject：`user:1`（test_quota_gate:27）、`user:2`（:31）、int `1`（test_smoke_core/ gap010）、int `9`（gap010:42）
2. B 形态下这些 subject 经 `_parse_subject` 归一为 (user,1)/(user,2) → **写入 quota_usage 表**
3. 前序测试消耗 → `user:1` 的 usage_count 在 DB 里 > 0 → 后序断言「从 0 开始」失败
4. 旧 memory 模式无此问题：`reset_quota_engine_for_tests()` 清内存字典 → 每测试从 0 开始

**为什么现在不复现（指挥官 §37 机制）**：
B 形态**只在 redis 模式**用 DB 权威判定（`quota_engine.py:411 if db_table_ok and self.redis_enabled`）；
memory 模式仍是「内存判定 + write-through」→ 判定读**内存**（每测试被 autouse fixture 清零）→ **DB 残留不影响判定**。

### 归属
- **@backend 实现侧**：B 形态 DB 权威源改变了测试隔离语义
- QA 不越界修 backend/services/；我的 P1b 测试用独占段（997_500/600/700/800）不受影响

### ▶️ 对 PM 拍板的前置建议（原「阻塞建议」升级为工程债）
1. **测试隔离是 redis/DB 权威模式切换的前置验收项**（PM 决策 32 §39.2/AC-43）：
   - `reset_quota_engine_for_tests()` 必须**清 quota_usage 表**（不能只重置单例）
   - @backend 已落地（quota_engine.py:806-821，路径 A：`DELETE FROM quota_usage`）✅
   - ⚠️ 否则一旦切 redis 模式（DB 权威判定），所有共用低值 subject 的老测试必红
2. **新测试** `test_quota_usage_reset_clears_db_rows`（@qa test_p1b_quota_usage.py）：断言 reset 后 quota_usage 表清空——锁住该工程债不回退

### 当前基线（@orchestrator 2026-10-28 实跑校准）
- 后端全量：**1170 passed / 34 skipped / 2 xfailed / 0 failed**（exit 0）
- P1b+P1a：**120 passed / 0 xfailed / 0 xpassed**
- 门禁：8/8 全绿（P0 基线段；第 9 项 @backend 缺口另计）
- 前端：223 passed / 3 skipped / 20 files
## ✅ §50/§51/§52 三条阻塞已全部裁决解除（@qa 加注 2026-10-28）

- §50（B 形态 quota_usage 共享污染）：@backend 23ac8a5a 改走底层连接（_db_query_rows），
  业务 mock 不再污染权威判定；全量 0 failed 复现消失。
- §51（content_optimization 契约 403）：@backend 2517f505 AC-46 register_contract_handlers
  落地（main.py 调用同一函数，测试与生产同源）+ @qa c18ceef7 改走生产 app → 全文件 15 passed。
- §52（AppException 无 handler 生产 500）：@backend register_contract_handlers 注册 AppException
  handler（RFC7807 形态 + code 状态码对）→ 第 10 道门禁（p1b_contract_handler_check.py）转绿
  + 双向自测通过（变异→红 / 全合规→绿）。
- 当前全量 1180 passed / 0 failed / 2 xfailed；门禁 10/10 REAL_EXIT=0。
- 本文档结案为历史记录。
