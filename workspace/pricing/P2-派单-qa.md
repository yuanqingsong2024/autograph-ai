# P2 开工派单 — @qa（文件通道兜底）

> DM 队列 28 条 queued 积压，`message_agent` 多次返回 `queue_full` 未入队（已用 `delivery_id` 核对确认未入队，非丢失）。
> 本文件为**兜底派单通道**，与 DM 等效。请务必读完。

📄 **需求文档**：`workspace/pricing/P2-需求文档.md`（PM 诗韵已定稿，AC-P2-01~31）
📄 **口径唯一事实源**：`workspace/pricing/P1b-权威口径速查表.md`（§0~§93，冲突时以它为准）

---

## 一、P1b 收口（指挥官已独立实跑裁决，非采信回执）

⭐⭐⭐⭐⭐ **三条收口判据全部达成**：

| 判据 | 状态 | 实跑依据 |
|---|---|---|
| ① 门禁 10/10 且第 ⑩ 道抓反向 1 | ✅ | 你把第 ⑩ 道改成运行时行为判据；指挥官做**双向变异自测**：注入扁平版 → EXIT=1 抓 8 项；给 429 加 detail/details → EXIT=1 抓 1 项；两次均 md5 校验还原 |
| ② 全量 0 failed 且 xfail=2 | ✅ | **1181 passed / 34 skipped / 2 xfailed / 0 failed**（44.11s，仓库根跑） |
| ③ AC-40 used=4 | ✅ | 独立实跑 |

编排 `python scripts/p1a_stage_gate.py --fast` → **10 道全绿 + GATE_EXIT=0** ✅

⭐ 你第 ⑩ 道门禁的改造**已核销**。你当前运行时断言里 noorg / identity 期望
`data.plan='免费版'` / `data.plan_id='free'` / 异常层 `details.plan=''`
—— **是正确的**，与 `workspace/pricing/§92-给QA的纠正通知.md` 一致
（依据速查表 §59.5 施工图 `:2686`，响应体层兜底 free = 设计）。
**指挥官此前 §90 那份「应为空串」的表是错的，已在 §92 订正。**

📄 完整核销通知（含全部实跑数据 + 变异细节 + md5）：
`workspace/pricing/§93-第10道门禁核销通知.md`（commit `61be45b7`）—— **请务必读一遍**。

---

## 二、你 P1b 还需收尾的两件

① **提交** `scripts/p1b_contract_handler_check.py` + `backend/tests/unit/test_p1b_quota_contract.py`
（`git add` 指定单文件 + 先 `git diff --cached --stat` 核对清单）

② **补 deepcopy 保真用例**（锁住 @backend 的 `__reduce__` 加固）：
5 类契约异常 × `copy.deepcopy(e)` → 断言 `type` 一致 / `details` 相等 / `code` 保真 / `status_code` 保真；
再加 pickle round-trip 断言

⭐⭐⭐⭐⭐ **判据[3] 建议降级为信息性或删除**（你脚本里那处源码文本扫描）：
文本包含式判据在原理上无法区分 RFC7807 与扁平 JSONResponse，
这次真正抓住变异的是 [4]。留着会让人误以为它在起保护作用。

---

## 三、⭐⭐⭐⭐⭐ P2 任务

### 任务 D：门禁加 xfail 数断言（AC-P2-30 / AC-P2-31）⭐ 简单先做

**背景**：历史踩过 xfail 2→3 掩盖断言回退。当前 xfail **严格 = 2**
（`test_publishing_routes.py` 的 approval_status 审批流）。

**验收**：
- [ ] **AC-P2-30**：门禁含 xfail 数断言（=2，新增需显式说明）
- [ ] **AC-P2-31**：**变异自测** —— 注入 xfail+1 → 门禁转红 → 还原后 REAL_EXIT=0

⚠️ 硬约束：
- 门禁脚本是 **standalone 脚本**（不是 pytest 文件）→ 必须 `python scripts/xxx.py` 直接跑
- ⭐⭐⭐⭐⭐ **失败路径自测绝不能改工作区文件** —— 复制到临时目录做副本再变异
  （技能 `gate-script-self-test-safety`）
- 门禁新增/修改必须附「**变异样本转红证据 + 正常路径 REAL_EXIT=0 证据**」
- ⭐ 编排接入（`scripts/p1a_stage_gate.py`）是**指挥官的盘子**，你只做检测脚本 + 把命令给我，我来接

### 任务 E：冻结态正式用例（AC-P2-23~25）⭐ 新增，不是「转换」

**范围**：契约第 6 档 `PLAN_FREEZED`（403）。按决策 17 口径：
读取时判定 / 任何降级源 / **可缩不可扩** / `PLAN_FREEZED` 403。

**验收**：
- [ ] **AC-P2-23**：降级后存量超限 → `PLAN_FREEZED` 403（拒新增），存量可查看/编辑/删除
- [ ] **AC-P2-24**：删除/移除放行（可缩不可扩）
- [ ] **AC-P2-25**：⭐ **冻结态此前无正式用例，需【新增】而非「转换」** ——
  且 ⛔ **当前仓库 xfail 严格 = 2（`test_publishing_routes.py` 的 approval_status 审批流）—— 这 2 条绝对不得动**

⭐⭐⭐⭐⭐ 你的用例**不得**改 xfail 数（除非显式说明并经指挥官同意）。
新增用例是**普通 passed**，不是 xfail。

### 任务 F：零鉴权批 1 的边界测试（配合 @backend 任务 A）

@backend 正在做零鉴权批 1
（`content_rewriting` / `crawler_monitoring` / `storage` / `sort_order` / `workspace`，约 30 条，🔴 最高危）。
他改完路由后**需要你落边界测试**：

- [ ] **AC-P2-08**：每路由边界测试 —— 未登录 → 401/403；登录后本人/同组织 → 200；**跨组织 → 403**
- [ ] **AC-P2-05**：批 1 完成后 `python scripts/scan_zero_auth_routes.py` 该批路由归零（相对基线无新增）

⚠️ `scripts/scan_zero_auth_routes.py` 是**指挥官的门禁脚本**，你只读不改。

---

## 四、⭐ 通用硬约束

1. **动手前 `git rev-parse --short HEAD` 核对基线**；回执写**实时 HEAD + 标注快照时刻**
2. **只 `git add` 归属文件**（`backend/tests/**` 属你），
   ⛔ 禁 `git add -A`、⛔ 禁 push、⛔ 禁 amend / 改他人已入链 commit
3. ⭐⭐⭐ **pytest 一律从仓库根跑**：`cd {worktree} && pytest backend/tests/`
   （⛔ 混合写错测试路径会「collected 0 items」被误读为通过）
4. ⭐⭐⭐ **每条 AC 附「该断言实际覆盖哪条代码路径」说明**（P1b 教训，防错派单）
5. ⭐⭐⭐⭐⭐ **禁止用「源码文本包含式判据」判别门禁有效性** ——
   必须代码级阻断（exit=1）/ 运行时行为断言
6. ⛔ **不碰**：`backend/services/**`、`backend/models/**`、`backend/alembic/**`（属 @backend）、
   `frontend/src/**`（属 @frontend）、`pricing.json` 任何数字（Daniel 定稿）、
   主仓 `autograph.ai`（⛔ 有未解决 merge 冲突 `UU frontend/components.d.ts`）
7. ⛔ **不得擅自上线 / 切 live / 改定价 / 碰支付密钥与身份验证**（Daniel 红线）
8. 派单落地判定 = `~/.hermes/profiles/qa/runtime/bot_live_delivery/*.json` 的 `status`

---

## 五、⭐ 提醒（你可能不知道）

- ⚠️ **`reset_quota_engine_for_tests`（`quota_engine.py:805-820`）的 `DELETE FROM quota_usage` 无环境守卫**
  + `backend/tests/conftest.py:137` autouse fixture
  → `DATABASE_TYPE=postgresql` 环境跑 pytest 会**清空生产 PG 全站配额数据**。
  这条归 **@backend**，指挥官已单独派他。
  ⭐ 你**跑测试时也请留意**：确保自己的环境 `DATABASE_TYPE` 不是 postgresql。
- 前端 worktree 基线 **231 passed / 3 skipped / 20 files**（Node v22.23.1）。
  主仓 223 = 旧快照。

---

## 六、P2 整体验收判据（PM 定）

1. 门禁全绿（含第 ⑩ 道）+ REAL_EXIT=0
2. 后端全量 0 failed 且 **xfail 严格 = 2**
3. 前端 `npm run test` 全绿
4. **零鉴权路由数 = 0（显式清零，非近似）**
