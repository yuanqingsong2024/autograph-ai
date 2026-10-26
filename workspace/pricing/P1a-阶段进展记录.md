# P1a 阶段进展记录

> 记录时间：2026-10-27 07:30 左右（worktree `/Volumes/software/new-code/autograph-pricing`，分支 `feat/saas-pricing-p0`）
> 本文件是**进展快照**，不替代任何权威口径。
> 权威优先级：`pricing.json` > Daniel 原文 > PM 决策记录 > 架构文档 > 本文件

---

## 一、本轮新增的机械门禁（助手产出，已入库）

| 脚本 | commit | 作用 | 退出码 |
|---|---|---|---|
| `scripts/check_arch_contract.py` | `04a336e4` | 架构文档口径 vs PM 决策（error_code 语义 / HTTP 状态码 / 三档文案模板 / upgrade_url / 无「免费」旧口径） | 0=一致，1=冲突 |
| `scripts/p1a_stage_gate.py`（接入第 4 道） | `04a336e4` | 编排四道门禁 | 0=可提交，1=阻断 |
| `scripts/pricing_fact_audit.py`（补入库） | `7a51d9c9` | 定价事实源审计（Daniel 原文为锚） | 0=可 push，1=阻断 |
| `scripts/pricing_fact_audit.py`（假阳性修复） | `74fd3cfa` | 敏感串扫描排除自匹配 + 脱敏占位符 | 0=通过，1=阻断 |

### 为什么加「架构文档口径校验」这道门禁

实测发现 P1 架构文档曾把 error_code 语义**写反**：

| 文档原写 | PM 决策 B1/B2 定案 |
|---|---|
| `PLAN_QUOTA_EXCEEDED` = 资源总量型 | `PLAN_LIMIT_EXCEEDED` = 资源总量型 → **403** |
| `PLAN_LIMIT_EXCEEDED` = 通用上限 | `PLAN_QUOTA_EXCEEDED` = 频次型 → **429** |

这类错误**不会让任何代码报错**，只会让超限返回错误的状态码，且三方（PM/架构/实现）可能各按各的理解写。
校验脚本把「文档 vs 决策」变成可机械判定的红/绿，防止错误的文档成为**第二个事实源**。

**状态码与维度的解析方式**：按 error_code 在行内的位置**切分区间**，逐码取本区间内的状态码与维度。
—— 因为同一行可能同时出现多个码（表格 `| CODE | 403 |` 与行内 `403 \`CODE\`（资源总量）/ 429 \`QUOTA\`（频次）` 两种写法），
简单取"行内第一个数字"会串号。

---

## 二、当前四道门禁实跑结果

```
❌ 门禁未通过（3/4 项失败）  退出码 1

① 契约符合度        ❌  6/11 项不符
② 定价事实源审计    ✅  退出码 0
③ 架构文档口径      ✅  6/6 一致
④ P0 基线          ❌  10 failed, 1042 passed, 34 skipped, 2 xfailed
```

### ① 契约符合度：6 项不符（较上轮 7 项改善）

```
❌ [01] 模块路径 = resource_quota.py        （仍是 resource_quota_service.py）
❌ [02] 返回 4 元组 (allowed, usage, limit, reason)
❌ [03] 第 3 参 = plan_id（额度内部查 pricing.json）
❌ [04] check_seat_quota 有 exclude_owner 关键字参数
❌ [06] check_publish_quota 第 5 参 = amount
❌ [08] 单批 ≤50 拦截 + BATCH_TOO_LARGE
✅ [05] month_start(datetime) / [07] limit == -1 特判 / [09] reason 枚举码
✅ [10] role 小写 'owner' / [11] delta 有默认值
```

### ④ P0 基线：10 failed / 1042 passed

**⭐ 关键定性：10 个失败里至少 8 个是同一根因 = `publish_records.organization_id` 的迁移没写。**

`backend/tests/schema/test_raw_sql_explain.py::test_all_raw_sql_explains_on_current_db` 原文：

```
routers/batch_publish.py:149:          table publish_records has no column named organization_id
routers/publishing.py:179:             table publish_records has no column named organization_id
routers/publishing.py:326:             table publish_records has no column named organization_id
services/workflow_engine.py:477:       table publish_records has no column named organization_id
services/resource_quota_service.py:251: no such column: organization_id
```

4 处写入点 + 1 处 checker 查询全部依赖这一列，而迁移写在了**不参与 `alembic upgrade head`** 的 `backend/migrations/`。

**为什么普通测试绿、这条红**（重要，容易漏）：
`backend/tests/conftest.py:69-73` 是 `alembic upgrade head` **之后**又跑 `_Base.metadata.create_all`
→ 模型里声明的 `organization_id` 被 create_all 直接补上 → **掩盖了迁移缺失**。
能抓的是：
- `backend/tests/schema/test_raw_sql_explain.py`（对真实建出的库做 EXPLAIN）
- `backend/tests/schema/test_schema_parity.py` 的 `fresh_inspector`（独立建库、只跑 alembic）
- CI `.github/workflows/ci.yml` 的 `postgres-migrations` 作业（`alembic upgrade head` on PG，不跑 create_all）

**结论：普通测试绿 ≠ 迁移写对了。**

---

## 三、P1a 测试汇总：6 failed / 44 passed / 1 skipped

较上轮（10 failed / 25 passed / 17 skipped）大幅改善，17 个 skip 的用例已真跑。

| 失败用例 | 定性 | 归属 |
|---|---|---|
| `test_publish_batch_over_50_rejected` | **QA 断言与 PM 决策 14b 冲突** → 应改为期望拒绝 | @qa |
| `test_seat_free_max_zero_owner_only_allowed` | 席位判定式实现有误 | @backend |
| `test_publish_distinct_content_dedupe` | limit 期望 100 实际 0（plan_id/额度查询） | @backend |
| `test_publish_at_limit_rejects_next` | 同上症状 | @backend |
| `test_publish_time_preferred_over_created_at` | `created_at` 回退未实现 | @backend |
| `test_publish_interception_before_action` | 批量发布服务缺 quota 预检（PM 决策 11 绕过口） | @backend |

### PM 决策 14b 原文（`workspace/pricing/PM-决策记录.md:44`）

> agency `max_publish_per_month=-1`（不限月度总量）+ 单批≤50 篇（套餐无关硬上限）——发 200 篇需 4 批；
> **不限的是月度总量，单批上限依然生效** ✅

→ 故 `delta=51` **应被拒绝**（reason = `BATCH_TOO_LARGE`），QA 原断言「应允许」写错，需订正并引决策号，**不删断言**。

---

## 四、本轮核验通过项（实跑，非自报）

| 项 | 证据 |
|---|---|
| 架构文档订正全部落地 | 476→477 行；`check_arch_contract.py` 退出码 0（6/6） |
| 三档中文文案模板齐 | `:264` 资源型 / `:266` 频次型 / `:268` 冻结型 |
| 403/429 已分离 | `:463` `403 PLAN_LIMIT_EXCEEDED / 429 PLAN_QUOTA_EXCEEDED / PLAN_FREEZED` |
| `upgrade_url` + `contact_sales` 已定义 | `:243` / `:253` / `:273` |
| §8.3「⭐TODO」已升级为 §10 时区专章 | A/B 方案对比 + 推荐 B（可配置，默认沿用现状） |
| PM 文档 `:154` 笔误已改 | 现写「资源维度超限（网站/关键词/席位）——**不含发布**」 |
| 前端 `sales@example.com` 已清除 | `Pricing.vue:491-495` 三级优先级 → `null` 兜底，已提交 `298410f1` |
| 前端断言强度提升 | `not.toContain("example.com")` + `toMatch(/\|\| null;/)`，换占位值绕不过 |
| `publishing.py` 预检位置已修对 | `:115` 预检在 `:180` INSERT **之前** |
| 定价事实源零漂移 | 4 档 × 8 字段 vs Daniel 原文逐字段一致 |

### 仍需修的（已派单）

- `publishing.py:221-224` 的 `except Exception → HTTPException(500)` 会把 quota 异常吞成 500
  → 免费用户点发布必然 500（free `max_publish_per_month=0` 是定稿，行为正确但状态码错），须映射到 **429**
- `backend/services/resource_quota_service.py` → 须改名 `resource_quota.py`
- `backend/tests/unit/test_p1a_dbg_db.py` 是 @backend 的调试文件，落在 @qa 地盘 → 须挪走/删除

---

## 五、待用户拍板（不阻塞 P1a 实现）

| 项 | 建议 | 是否阻塞 |
|---|---|---|
| **push 授权** | **建议先别推** —— 本地领先 origin 40 commit，但 P0 基线红，推上去等于交付打挂 P0 的中间态 | 阻塞交付，不阻塞开发 |
| `SALES_CONTACT_EMAIL` 真实邮箱 | 前端已按「None 则不显示地址」处理，可后补 | 否 |
| 三条定稿外推口径 | 维持建议 | 否 |
| P1 范围 | 方案 B（P1a 资源总量 3 维 + 发布 / P1b 频次型） | 已按 B 执行 |

---

## 六、本轮踩坑记录（供后续复用）

1. **门禁脚本比人工扫更完整** —— 人工只看 pytest 尾行摘要，漏报 2 个失败；脚本逐条解析 `FAILED` 行。
2. **扫描器会扫到自己** —— `pricing_fact_audit.py` 里的正则字面量被 `git diff` 带进来 → 假阳性阻断。已排除自身路径。
3. **脱敏占位符不是密钥** —— 仓库大量 `postgresql://user:***@host` 文档示例，`***`/`<...>`/`${...}` 须排除。
4. **同向漂移时测试互证为绿** —— 多方一起写错口径时，交叉测试照样全绿；权威锚必须是 Daniel 原文。
5. **一致 ≠ 正确** —— 架构文档与 PM 文档一致，但两者可能同时错；校验脚本的基准必须是**决策**而非文档。
