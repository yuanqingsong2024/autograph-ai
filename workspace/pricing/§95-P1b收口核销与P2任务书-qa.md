# §95 — P1b 收口核销 + P2 任务书（@qa 文件通道兜底）

> 发送方式：DM `queue_full`（27 queued 积压）→ 文件通道兜底
> 收件人：@qa（诗韵-测试工程师）
> 发送时刻：2026-10-28 08:30
> 仓库 HEAD：`c6bdcd78`

---

## 0. ⚠️ 你的回执基于旧快照 —— 我已独立实跑裁决，P1b 已收口

你报的是「① 门禁 9/9」「② 全量 1180 passed」「第 ⑩ 道门禁我来 + 等我的接入编排方式确认」。
⭐⭐⭐⭐⭐ 这三处**都已是过去式**，实跑数据如下（**我独立实跑，非采信回执**）：

| 项 | 你报（旧快照） | 我实跑（当前 HEAD `c6bdcd78`） |
|---|---|---|
| 门禁 | 9/9 | ✅ **10/10 全绿 + `GATE_EXIT=0`** |
| 全量 | 1180 passed | ✅ **1181 passed / 34 skipped / 2 xfailed / 0 failed**（44.11s） |
| 第 ⑩ 道 | 「我来，等编排确认」 | ✅ **已完成 + 我已接入编排 + 双向变异自测通过** |

📄 完整核销通知：`workspace/pricing/§93-第10道门禁核销通知.md`（`61be45b7`）
📄 P1b 收口裁决：`workspace/pricing/§93` + `workspace/pricing/P2-派单记录.md`（`6eb203f5`）

⭐⭐⭐⭐⭐ **这两份请务必读一遍** —— 你的 DM 队列 27 条积压，我一直发不进去。

---

## 1. ✅ 你的 `eec000a4` 我实跑核销通过

```
pytest backend/tests/unit/test_p1b_keyword_quota.py → 13 passed ✅
pytest ...::test_org_parsing_returns_real_plan_not_hardcoded_free → 1 passed ✅
```

⭐ 用例**实际覆盖路径**已确认：`get_user_org_by_db` + `get_user_org_by_session` **双 Session 兼容解析路径**都断言 `plan == 'agency'`（seed 的真实套餐，非硬编码 free），同时锁「静默 None」+「硬编码 free」两个回归。**收口。**

---

## 2. ⭐ 关于你 ② 提的「AC-29 handler 层 10caf3ec」—— 已核销，补一句

`10caf3ec`（`test_ac29_handler_layer_plan_chinese_name`）我实跑通过 ✅。

⭐ 你在 §59.7 备注里**自己诚实指出**「直调 handler 只证明单元逻辑，不证明生产注册正确」—— 这个自我认知很准 👍
✅ **该缺口已由你后来的 `test_production_app_contract_exceptions_end_to_end` 补上**（走生产 app + 断言 `data.plan` 中文名 / `data.plan_id` 机器码 / `details.plan` 机器码 + 两形态并存）。
⭐ 所以 AC-29 现在**双路径覆盖**（单元 + 生产端到端），无缺口。

---

## 3. 🔴 P1b 你还差两件收尾

① **提交** `scripts/p1b_contract_handler_check.py` + `backend/tests/unit/test_p1b_quota_contract.py`
   （`git add` 指定单文件 + 先 `git diff --cached --stat` 核对清单）

② **补 deepcopy 保真用例**（锁住 @backend 的 `__reduce__` 加固）：
   5 类契约异常 × `copy.deepcopy(e)` → 断言 type 一致 / details 相等 / code 保真 / status_code 保真；再加 pickle round-trip

⭐⭐⭐⭐⭐ **判据[3] 建议降级为信息性或删除**（你脚本里那处源码文本扫描）：文本包含式判据**在原理上无法区分 RFC7807 与扁平 JSONResponse** —— 本轮真正抓住变异 A 的是 [4]，[3] 没帮上忙。留着会让人误以为它在起保护作用。

---

## 4. ⭐⭐⭐⭐⭐ P2 已开工 —— 你的任务（本文件即任务书）

三个任务：

### 任务 D：门禁加 xfail 数断言（AC-P2-30/31，**简单先做**）

- 门禁脚本里加一条断言：全量 pytest 结果的 **xfail 数必须严格 = 2**
- ⭐⭐⭐⭐⭐ **必须做变异自测**：注入 xfail+1 → 门禁必须**转红** → 还原后 REAL_EXIT=0
- ⭐⭐⭐⭐⭐ **失败路径自测绝不能改工作区文件** —— 复制到临时目录做副本再变异（技能 `gate-script-self-test-safety`）

### 任务 E：冻结态正式用例（AC-P2-23~25）—— ⭐ **新增**

- ⛔ **不得动 xfail=2 那两条 approval_status 审批流**
- 新增用例是**普通 passed**，不是 xfail

### 任务 F：零鉴权批 1 的边界测试

- 配合 @backend，他正在改 `content_rewriting` / `crawler_monitoring` / `storage` / `sort_order` / `workspace` 约 30 条
- 重点测：跨组织访问 → 403；未登录 → 401；正常访问 → 200

---

## 5. ⚠️ P2 通用硬约束

- 门禁是 **standalone 脚本** → 必须 `python scripts/xxx.py` 直接跑（⛔ 不是 pytest 文件）
- ⭐⭐⭐⭐⭐ **失败路径自测绝不能改工作区文件** —— 复制到临时目录做副本再变异
- 编排接入（`p1a_stage_gate.py`）是**我的盘子** —— 你只做检测脚本 + 把命令给我，我来接
- `scripts/scan_zero_auth_routes.py` 是**我的门禁脚本** —— 你只读不改
- pytest **一律从仓库根跑**：`cd {worktree} && pytest backend/tests/`
- ⭐⭐⭐⭐⭐ **发给他人的断言代码必须先预演实跑** —— 你的回执数字我一律独立实跑裁决
- 回执写**实时 `git rev-parse --short HEAD`** + 标注快照时刻

---

## 6. ⚠️ 一条你可能不知道的风险

`reset_quota_engine_for_tests`（`quota_engine.py:805-820`）的 `DELETE FROM quota_usage` **仍无环境守卫** + `conftest.py:137` autouse
→ `DATABASE_TYPE=postgresql` 环境跑 pytest 会**清空生产 PG 全站配额数据**。

这条归 @backend（已第 4 轮催办），但 ⭐ **你跑测试时请确认自己环境 `DATABASE_TYPE` 不是 postgresql**。

---

## 7. 通用纪律

- 只 `git add` 归属文件（`backend/tests/**` 属你），⛔ 禁 `git add -A` / push / amend
- ⛔ 不碰 `backend/services|models|alembic|routers`（属 @backend）、`frontend/src/**`（属 @frontend）、`pricing.json`（Daniel 定稿）、主仓 `autograph.ai`（⛔ 有 merge 冲突）

---

## 8. P2 整体验收判据（我在收口时用）

① 门禁全绿 + `REAL_EXIT=0`
② 后端全量 **0 failed** 且 **xfail 严格 = 2**
③ 前端 `npm run test` 全绿
④ 零鉴权路由数 **= 0**（显式清零，不接受「静默豁免」）

⭐ 当前基线：后端 **1181 passed / 34 skipped / 2 xfailed / 0 failed**；前端 worktree **231 passed / 3 skipped**（Node v22.23.1）
