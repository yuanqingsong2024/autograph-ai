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
| `scripts/pricing_fact_audit.py`（**扫描重构**） | `768a33ba` | 敏感串扫描改为结构化判定，消除第三类假阳性 | 0=通过，1=阻断 |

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
❌ 门禁未通过（2/4 项失败）  退出码 1

① 契约符合度        ❌  6/11 项不符
② 定价事实源审计    ✅  退出码 0
③ 架构文档口径      ✅  6/6 一致
④ P0 基线          ❌  7 failed, 1045 passed, 34 skipped, 2 xfailed
```

> **本轮变化**：② 定价审计由 ❌ 翻 ✅（`768a33ba` 修复第三类假阳性）；④ P0 基线 10 → 7 failed（迁移落地见效，schema 三失败全消）。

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
6. **⭐ 五个角色共用一个 worktree → `git add -A` 会互相吞文件**
   实测：07:29:21 有一次 `git commit --amend`，把指挥官的两笔提交
   （`56de819c` 进展记录 / `74fd3cfa` 审计脚本修复）吸进了 @frontend 的提交
   `3d8fa8d1`，导致 `56de819c` 从分支历史上消失。
   **内容零丢失**（已逐 blob 核实 `git diff` 一致，审计脚本实跑仍通过），
   但**提交归属混乱**。
   → **规则**：每个角色提交时**只 add 自己归属路径下的具体文件**，
     逐行检查 `git diff --cached --stat`；**禁止** `git add -A` / `git commit -a`。
   → 提交前自查：`git status --short` 里若出现**不属于自己**的路径，先确认再决定。
7. **迁移用 `PRAGMA` 在生产 PG 上会炸** —— `PRAGMA table_info` 是 SQLite 专有语法。
   仓库既有约定是用 `sa.inspect(op.get_bind())`（见 `bd5a042d4d5c_geo_trusted_closed_loop.py:136`），
   跨库通用。**普通测试绿 ≠ 迁移写对了**：见 §七。
8. **⭐ 否定字符类里不能塞多个特殊字符** —— `[^:***@\s]+` 里的 `*` 是**字面量**，
   不是"零个或多个"。这个模式看起来像"匹配除 `: * @ 空白外的字符"，
   实际语义却是"匹配除 `: * @ 空白外"——写成 `[^:*@\s]+` 才对。
   **实战代价**：URL 模式实际匹配不到 `user:pass@` 形态，
   叠加靠正则猜测的排除逻辑 → 把文档里"在讲这个模式"的行当成真密钥，误报阻断 push。
   → **改法**：不要用正则去"猜"这是不是真值，**改用结构化解析**：
     把模式拆成 (正则, 类别)，按类别取**捕获组**（密码位 / value）单独判定。
9. **⭐ 判"这是模式字面量还是真值"要看上下文，不能只看单行** ——
   真实 PEM 私钥的 `-----BEGIN PRIVATE KEY-----` 行**也是行尾即止**，
   所以"这一行后面还有没有内容"不是判据；
   正确判据是**下一行是否紧跟 base64 密钥体**。
   同理，URL 判据要看**密码位**是否占位符（`***` / `${VAR}` / `{var}` / `your_xxx`），
   而不是看整串。
10. **⭐⭐ 注释不能替代实跑验证 —— 注释与实现相反比没写注释更危险** ——
    `batch_publish.py:128-130` 注释明写「无 content_id 时**按 1 次计**，能防绕过」，
    实测是 **0 次计**（`COUNT(DISTINCT x)` 忽略 NULL）。
    后人（包括我第一遍读代码时）会据此认为"已处理"，**不会再去验 SQL 语义**。
    → 读到"已处理""已防绕过"这类注释，一律**自己跑一遍**确认。

---

## 七、「迁移写了」和「迁移生效了」是两件事

`backend/tests/conftest.py:69-73` 的顺序是：

```python
alembic upgrade head          # ← 先跑迁移
...
_Base.metadata.create_all     # ← 后跑 create_all
```

→ 模型里声明的新列会被 `create_all` **直接补上**，**掩盖迁移缺失**。
所以普通测试全绿，迁移可能压根没写。

**能抓迁移缺失的三处**（任一红即迁移有问题）：

| 位置 | 机制 |
|---|---|
| `backend/tests/schema/test_raw_sql_explain.py` | 对**真实建出的库**做 EXPLAIN，不经 `create_all` 补列 |
| `backend/tests/schema/test_schema_parity.py` 的 `fresh_inspector` | **独立建库、只跑 alembic**、不跑 `create_all` |
| CI `.github/workflows/ci.yml` 的 `postgres-migrations` | `alembic upgrade head` on **Postgres**（`AG_TEST_DATABASE_URL`），不跑 `create_all` |

**本轮实证**：@backend 已把迁移写进正确目录（`backend/alembic/versions/2026_10_27_p1a_publish_org_id.py`，
挂链 `geo_mentions_sentiment_v1`，带 `downgrade()`，回填口径正确），
但用了 `PRAGMA table_info` → **SQLite 下能跑，PG 上会 `ProgrammingError`**。
→ 已派单改为 `sa.inspect()`。

**验收迁移的顺序**：
1. 目录对（`backend/alembic/versions/`）—— `backend/migrations/` 是不参与 `alembic upgrade head` 的旧机制
2. 挂 head 对（`down_revision` = 当前真实 head）
3. **跨库兼容**（`sa.inspect`，不用 `PRAGMA` / SQLite 专有语法）
4. 带 `downgrade()`，且与 `upgrade()` **对称**（加了索引就要在 downgrade 删索引）
5. 独立建库 + 只跑 alembic → 列确实存在
6. **PG 上实跑过一次**（没有 PG 就明确说"待 CI 验证"，不要假装验过）

---

## 八、⭐ 本轮关键发现：后端与 QA **同步停在了同一套旧形态 API** 上

这是本轮最重要的发现 —— 如果不点破，双方会各自"改到自认为对"，然后再来一轮来回。

| | 模块名 | 统一入口 | 签名 | 维度名 |
|---|---|---|---|---|
| **契约要求** | `resource_quota.py` | 三个独立 checker | `(db, org_id, plan_id, ...)` | `publish` |
| **@backend 实现** | `resource_quota_service.py` | `check_resource_quota(db, feature, org_id, limit, delta)` | limit 由调用方传 | `publish_daily` |
| **@qa 测试** | `resource_quota_service` | `check_resource_quota(db, "publish_daily", 1, org_id, 1)` | 同上 | `publish_daily` |

**两边互相"对上"了，但都偏离契约** —— 所以 `scripts/p1a_contract_check.py` 报 6 项不符，
而双方各自跑自己的测试都可能觉得没问题。

### 契约的唯一形态（已派单，两边同步改）

```python
check_website_quota(db, org_id: int, plan_id: str) -> (allowed, usage, limit, reason)
check_seat_quota(db, org_id: int, plan_id: str, *, exclude_owner: bool = True) -> (allowed, usage, limit, reason)
check_publish_quota(db, org_id: int, plan_id: str, month_start: datetime, amount: int = 1) -> (allowed, usage, limit, reason)
```

- **第 3 参是 `plan_id` 不是 `limit`** —— 额度必须内部查 `pricing.json`。
  调用方传 limit 必然传错，且绕过唯一事实源。
- **返回 4 元组**，`reason` 是英文机器码（`LIMIT_REACHED` / `BATCH_TOO_LARGE`），中文文案走 `message`。
- **`publish_daily` 是错名** —— `pricing.json` 里是 `max_publish_per_month`（**月度**），
  叫 daily 会与 PM 决策 9（自然月窗口）冲突。

---

## 九、⭐ P0 基线 7 failed 的归属拆解（实跑取证）

```
7 failed, 1045 passed, 34 skipped, 2 xfailed
```

| # | 用例 | 根因 | 归属 |
|---|---|---|---|
| 1-6 | `test_publishing.py` 4 个 + `test_publishing_routes.py` 1 个 + `test_qa_r2_batch_publish_status.py` 1 个 | **同根因**：`publishing.py:221-224` 的 `except Exception → HTTPException(500)` 把 `PlanLimitExceededError` 吃成 500；且这 6 个用例的测试组织 plan 是 free（`max_publish_per_month=0`）→ 被 P1a 正确拦截 | @backend 修 500→429；@qa 改夹具 plan 为 pro |
| 7 | `test_quota_gate.py::test_normalize_plan_legacy_mapping` | `_normalize_plan` 已按 PM 决策 8b 改为「未知 plan → 降级 free + warning」，断言编码的是**旧语义** | @qa 改期望值，**不删断言** |

### 关键定性：这不是"新功能把老功能测崩了"

这 6 个用例的**本意**是测「平台未配置 / 适配器失败 → 返回 failed 状态」，
与配额拦截是两件独立的事。它们红是因为**夹具选的 plan 不合适**，
不是断言写错，更不是应该回退 P1a 拦截。

**改法**：改**夹具的 plan**（free → pro），不改断言的期望值。
→ 已同时派单 @backend 与 @qa，两边各改自己地盘上的东西。

### 附带发现：`org_id=None` 架空了 PM 决策 14

`publishing.py:119` 预检写的是 `org_id=None` → **根本没按组织计数**，
等于把「发布额度按组织计（PM 决策 14 方案 A）」架空了。已在派单中要求改为取当前登录上下文的 `organization_id`。

---

## 十、⭐⭐ 实跑发现的第二层漏洞：`org_id` 为假时**静默降级为按用户计数**

上面那条只是**表层**。深挖 `resource_quota_service.py:375-386` 发现**还有一层**：

```python
if feature == "publish_daily":
    if org_id:
        allowed, current, _ = check_publish_quota(db_manager, org_id, limit, delta)
    else:
        # 个人用户（无组织）：按 user_id 统计本月去重发布
        rows = ... "WHERE user_id = ? AND COALESCE(publish_time, created_at) >= ?"
```

**这不是"兼容处理"，是一条静默的额度绕过路径**：

| 场景 | 按组织计（正确） | 按用户计（降级） | 后果 |
|---|---|---|---|
| 组织内 3 人各发 20 篇 | 60 篇（对） | 20 篇（每人各算 20） | **超额发布不被拦截** |

组织内多成员共享额度时，按用户计会**成倍低估用量**。
而 `publishing.py:119` 现在传的正是 `org_id=None` → **当前线上路径走的就是这条降级分支**。

`org_id` 为假的原因可以很多（未加入组织 / 取值失败 / 上下文缺失），
**任何一种都悄悄绕过配额** —— 这类漏洞不会报错，只会静默失效。

→ **要求**：发布额度**只允许按组织计数**；若确有"无组织个人用户"场景，
走**显式**独立路径，**禁止用 `if org_id:` 真值判断做隐式兜底**；
`organization_id` 为 None 时**既不静默放行、也不静默按用户计**。

### 另一处：`_month_start_utc()` 硬编码 UTC

与架构 §10「可配置 + 默认沿用现状（服务器本地日期）」冲突。
`quota_engine.py:253` 的 `_monthly_key` 用 `date.today()`（服务器本地日期）→
**两者必须同源**，否则同一自然月会出现两个不同的"月初"，额度在月初错乱重置。

---

## 十一、本轮发现的**文档措辞冲突**（已澄清）

PM 07:xx 回复给的网站维度文案：
> 您的 {套餐名} 套餐最多支持 {上限} 个网站，当前已有 {当前用量} 个。请升级套餐以添加更多网站。

与权威口径（**四处一致**）有三点差异：
1. 权威版**无「套餐」二字**
2. 结尾措辞不同
3. **权威版的 `{资源}` 是通用占位符**，PM 这句写死成「网站」→ 席位/关键词维度套不上

权威口径（`architecture-pricing-p1.md` §6.5「PM 定稿，**照抄**」）：
```
您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。
```

→ **以通用模板为准**；PM 那句理解为**网站维度的示例写法**。
已在 `workspace/pricing/P1-技术底数.md:132` 就地加更正标注，
避免后人看到两个版本。**架构文档无需改动**（`check_arch_contract.py` 仍 6/6 绿）。

### 权威优先级（本轮再次验证有效）
```
Daniel 原文 > pricing.json > PM 决策记录 > 架构文档 > 技术底数 / 派单依据
```
本轮 PM 的三个答案（决策 A / 9 / 10 / 14c / 14d）**全部已在案**，
属**过期回执** —— 说明文档落盘节奏比消息回执快，**实跑核对文档比信回执可靠**。

---

## 十二、⭐ 契约门禁加严到 13 项（把本轮漏洞固化成机械检查）

`scripts/p1a_contract_check.py` 从 **11 项 → 13 项**（提交 `87fdc71c`）。
新增的两项**正是本轮实跑发现的两个静默漏洞** —— 之所以要固化成门禁，
是因为这类代码**不会报错**，跑测试也未必能发现，只有机械扫描能拦住。

| 项 | 检查 | 权威依据 | 当前实跑 |
|---|---|---|---|
| [12] | 发布计数**禁用 `user_id` 兜底**（组织计数唯一） | `architecture-pricing-p1.md:158` | ❌ 判红 |
| [13] | 月度窗口**不硬编码 UTC**（同源 `_monthly_key`） | 架构 §10 时区专章 | ❌ 判红 |

### [12] 的判据

抓 `publish_records` 计数 SQL 里出现 `user_id` 的片段。
**边界验证**：`audit_logs WHERE user_id = ?`（审计表按用户查）**不误报** ✅
—— 只认「发布计数」这一处，不是全文件禁 `user_id`。

### [13] 的判据（豁免粒度精确）

- ① 函数名级：`_month_start_utc` 直接判红（名字本身 = 月度 + UTC）
- ② 表达式级：`datetime.now(timezone.utc)` / `utcnow()` / `utcfromtimestamp()`
  **必须落在月度语义上下文**（`month` / `day=1` / `month_start` / `月初`）才判红
- → UTC 只用于审计时间戳等**非月度用途时不误报**（不做整文件级粗放豁免）

反向验证 [12] 5/5、[13] 6/6 通过；真实实现判红、合规样本判绿。

### 当前门禁状态

```
❌ 8/13 项不符合契约（全部在 @backend 侧）
  [01][02][03][04][06][08] + [12][13]
```

---

## 十三、@architect 已落库的三点确认（提交 `cee153e2`）

| 项 | 位置 | 内容 |
|---|---|---|
| 禁止 `org_id=None` **或退化为按 user 计数** | `:158` | 他把那个 `else` 分支也写进禁令了，比我派的单更准 |
| `organization_id` 列**建索引** | `:200` | 按组织计数是高频查询，无索引全表扫；随迁移创建、随 downgrade 删除 |
| 迁移 `PRAGMA` → `sa.inspect` | `:199` | 附仓库既有约定范例 `bd5a042d4d5c_geo_trusted_closed_loop.py:136/160` |
| 发布维度规范 feature 名 = **`publish`** | — | 不再叫 `publish_daily` |

---

---

## 十四、⭐⭐⭐ 实跑实证：批量发布当前**完全免费**（本轮最重要的安全发现）

### 证据链

**① 代码里的注释说「按 1 次计」**（`backend/routers/batch_publish.py:128-130`）：
> 无 content_id 时**按 1 次计**，能防绕过但去重粒度受限——P2 可改进

**② 但实测是 0 次计** —— SQLite 实跑（构造 10 条 `content_id=NULL` + 4 条有值的记录）：
```
COUNT(DISTINCT content_id)               = 4    ← 决策 13 的口径
   （10 条 NULL 记录 一条都没算进去）
COUNT(*)                                  = 16
COUNT(DISTINCT COALESCE(content_id,-id))  = 14   ← NULL 按行兜底
```

**③ SQL 语义**：`COUNT(DISTINCT x)` **忽略 NULL** —— 标准 SQL 行为，非实现 bug。

**④ 结论**：批量发布写入的 `publish_records` 记录 `content_id=NULL` → **全部不被计数** → **批量发布完全免费**。

### 为什么这比"绕过口"更严重

原问题（PM 决策 11）：batch 入口**不写** `publish_records` → 计数看不到。
**现在 @backend 已把写库统一了**（`batch_publish.py:127-150` 有 `INSERT INTO publish_records`），
**但口径本身仍让批量发布免费** —— 修写库**解决不了**这个问题。

### 根因：`content_id` 传不传取决于前端行为

`BatchPublishRequest`（`backend/routers/batch_publish.py:27`）：
```python
content_id: Optional[int] = None    # ← 可选
```

| 前端行为 | 写入 | 当前计数 | 结果 |
|---|---|---|---|
| 传了 `content_id` | 有值 | 1 次/篇 | ✅ |
| **没传**（只有 title/content） | `NULL` | **0 次** | ❌ **免费** |

**同一功能，额度消耗取决于前端传不传参，差 N 倍** —— 这是**安全漏洞**，不是口径细节。

### ⭐ 教训：注释与实现相反，比没写注释更危险

代码注释明说"按 1 次计"，后人（包括我第一遍读代码时）会据此认为**已处理**，
不会再去验 SQL 语义。**注释不能替代实跑验证。**

### 处置

- **@backend**：先按 `COUNT(DISTINCT COALESCE(content_id, -id))` 安全兜底（宁可多计不可漏计），
  并修正那条错误注释
- **@pm**：拍板终局口径（A 兜底 / B 根治补 `content_id` / C 口径分裂），
  我推荐 **A 止血 + B 根治（P1b/P2）**
- **门禁**：暂不新增检查项 —— 纯 `content_id` 去重（决策 13）与 `COALESCE` 兜底（安全）字面冲突，
  **等 PM 拍板后再定门禁怎么写**（不写一条会误伤正确实现的检查）

---

## 十五、⭐⭐⭐ 入口侧三处「静默失效」（契约检查查不出，实跑才发现）

契约检查只查**函数签名**，但真正让额度失效的是**调用点**。本轮实跑 `publishing.py` / `batch_publish_service.py` 才发现三处：

### ① 两处都传 `org_id=None`（决策 14 的降级路径）

```python
# publishing.py:118 / batch_publish_service.py:126
check_and_raise(db_manager, feature="publish", user_id=..., org_id=None, delta=1)
```
→ 走按用户计的降级路径，**组织内多成员共享额度失效**。
架构禁令见 `docs/design/architecture-pricing-p1.md:158`。

### ② `batch_publish_service.py:121` —— 又一个静默跳过

```python
if user_id is not None:
    ...check_and_raise(...)
# user_id 为 None → 整个额度检查被跳过，直接发布
```
与 `org_id=None` **同类**：静默失效，用户可借此绕过。
→ 取不到身份应当**报错**，不能**静默跳过**。

### ③ `delta=1` —— 批量发布按 N 个平台算，只扣 1

批量发布是 N 个平台（`platforms: list[str]`），预检 `delta=1` → 只扣 1 次额度。
→ 单批 ≤50 篇的拦截（PM 决策 14b）**根本没生效**。
→ 扣减数必须 = 实际发布记录条数。

### ④ error_code 语义错（注释层面）

`batch_publish_service.py:120` 注释写「超限抛 PLAN_LIMIT_EXCEEDED」——
但**发布月度属频次型**，按 PM 决策 B2 必须是 **429 `PLAN_QUOTA_EXCEEDED`**。
资源总量型（网站/席位/关键词）才用 403 `PLAN_LIMIT_EXCEEDED`。

### 教训

**契约门禁查签名，查不出调用点的语义。**
签名对了但传 `org_id=None`、传 `delta=1`、包在 `if x is not None:` 里 —— 门禁全绿，实际额度仍可被绕过。
→ 额度类改造必须**同时**有「签名门禁」+「调用点人工/脚本复核」。

---

## 十六、⭐⭐⭐ 两处测试基础设施缺陷（本轮定位，均已修，提交 `f4770d1a`）

起因：全量跑出现「**单跑绿、全量红**」的用例 → 逐层二分定位到两个**互相独立**的污染源。

### ① `alembic/env.py` —— `fileConfig` 禁用 logger，导致 caplog 失效

```python
# backend/alembic/env.py:78-79（修复前）
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
```

`logging.config.fileConfig()` 的 **`disable_existing_loggers` 默认为 `True`** →
**禁用所有已存在的 logger**。

**污染链**：
```
test_schema_parity.py 的 fresh_inspector fixture
  → 执行 alembic upgrade head
    → 触发 alembic/env.py
      → fileConfig(...) 禁用全部 logger
        → 后续 caplog 断言全部失效
```
**实证**：`test_normalize_plan_unknown_logs_warning` 单跑绿（8 passed）、全量红
（`assert any(r.levelno >= logging.WARNING for r in records)` 失败）。

**修复**：`fileConfig(config.config_file_name, disable_existing_loggers=False)`（1 行）。
**验证**：`schema_parity + unknown_plan` 由 1 failed → **11 passed**。

### ② `test_agent.py` / `test_agent_p1.py` —— 硬编码主仓绝对路径

```python
sys.path.insert(0, "/Volumes/software/new-code/autograph.ai")
sys.path.insert(0, "/Volumes/software/new-code/autograph.ai/backend")
```
插到 `sys.path` **最前** → `backend` 包被解析到**主仓**代码，而非当前 worktree。

**实证**：
```
ImportError: cannot import name '_normalize_plan' from 'backend.services.org_context'
  (/Volumes/software/new-code/autograph.ai/backend/services/org_context.py)
```
—— 路径是主仓。主仓无该符号，worktree `org_context.py:77` 有 →
**worktree 的 P1a 新代码在这些测试里全部失效**。

**修复**：删硬编码，路径改由 `backend/tests/conftest.py:28-33` 动态推导
（conftest 本就用 `os.path.abspath(__file__)` 正确处理，这两个文件没跟上）。

**验证**：`test_agent.py + test_agent_p1.py + test_p1a_unknown_plan.py`
由 **8 failed** → **72 passed**。

### ⭐ 修好污染源后，真红灯才浮出来

修复 ① 之后，原本被 `fileConfig` 掩盖的一条**真 bug** 露出：
```
test_p1a_error_contract.py::test_limit_error_message_has_chinese_plan_and_no_english
AssertionError: 资源总量型 detail 含英文 feature 名 'website' → 'website 已达上限'
```
这正是契约要求的「`message` 必须中文且不含英文 feature 名」→ **改实现，不改断言**。

> **教训**：「单跑绿」不等于「对」；「全量红」的第一嫌疑是**测试污染**，不是实现错。
> 而**修好污染源后浮现的红，才是真的红** —— 之前被掩盖的失败才是最危险的。

### ⭐ `sys.path` 硬编码是结构性隐患

只要有文件把**主仓绝对路径** `insert(0, ...)`，worktree 跑全量时 `backend.*` 的解析
就取决于「谁先被 import」→ 结果与执行顺序强相关 → flaky。
已请 @qa 扫全仓，并在 `conftest.py` 加兜底断言（检测到主仓路径即 fail）。

### 越界修改的处理

`backend/tests/` 属 @qa、`backend/alembic/env.py` 属 @backend。
本轮为解除阻塞**代改并立即提交**，随后**分别通知归属人复核**（可要求回退）。
提交 `f4770d1a` 只含这 3 个文件，不含任何 P1a 额度逻辑。

---

## 十七、⭐ 契约门禁盲区修复：新增 [14] + 收紧 [02]（提交 `ba6fa384`）

### 盲区是什么

门禁 `[02]` 只查**三个新 checker**（`check_website/seat/publish_quota`）返回 4 元组，
**没查总入口 `check_resource_quota`** —— 而**总入口才是路由实际调用的函数**。

它一度返回 **5 元组** `(allowed, usage, limit, reason, plan_id)`：
- 门禁 **全绿**（13/13）
- QA **全部解包失败**（`ValueError: too many values to unpack`）

**成因**：`[02]` 的兜底判据是「`ret.count(",") >= 2 and "str" in ret`」
→ 5 元组里也有 `str`、逗号也够 → **判绿**。**模糊兜底 = 漏检**。

### 修法

| 项 | 变更 |
|---|---|
| **新增 [14]** | 总入口 `check_resource_quota` 也必须 4 元组 + 参数名 `delta` |
| **收紧 [02]** | 模糊兜底 → 按元组成分**精确计数**（`_tuple_arity`） |
| **订正 [06]** | 参数名 `amount` → `delta`（指挥官裁决，避免两套名字并存） |

### ⭐⭐ 反向验证又抓出**门禁自身的 bug**（同类教训第 2 次）

`_tuple_arity` 初版用 `Tuple\[([^\]]*)\]` 提取成分 ——
但 `Optional[str]` 里的 `]` 会**提前截断**，把 5 元组**数成 4** →
**注入 5 元组仍判绿**。

→ 改为**括号配平扫描**（深度计数）后修正。

> **这已经是本轮第二次「门禁自己有 bug」**（第一次是审计脚本的否定字符类 `[^:***@\s]`）。
> **结论：写完检查项必须做反向验证，注入一个明确违规的样本，确认它真的红。**
> 「实现符合门禁」和「门禁能抓出违规」是两件事 —— 后者不做，等于没写。

### 反向验证矩阵 4/4 全通过

| 场景 | 期望 | 实际 |
|---|---|---|
| checker 5 元组 | [02] 红 | ✅ 红 |
| 全部改名 `delta`（模拟 @backend 修复后） | [06][14] 绿 | ✅ 绿 |
| checker 3 元组 | [02] 红（不只抓变长的） | ✅ 红 |
| 还原 | [02] 绿 / [06][14] 红（真实待修） | ✅ |

实现文件已完全还原（`git diff` 为空）。

### 当前实跑：14 项中 12 绿

❌ [06] / ❌ [14] 判红 —— 正是 @backend 待改的「`amount` 应改名 `delta`」，已派单。

---

## 十八、⭐ 指挥官裁决记录（本轮 API 形态分歧）

三方分歧（@backend 与 @qa 各按自己的理解实现，互相都不算错）：

| 项 | @backend | @qa | **裁决** |
|---|---|---|---|
| 总入口返回元组数 | 5 元组（含 `plan_id`） | 4 元组 | **4 元组**（与三个 checker 一致；`plan_id` 另有 `get_org_plan` 可查） |
| 扣减参数名 | `amount` | `delta` | **`delta`** |
| `seat` 判定的 `exclude_owner` | 位置参 | 关键字 | **关键字**（契约 §一） |
| agency 单批 51 篇 | 拒绝（`BATCH_TOO_LARGE`） | 允许（"单批上限由路由承担"） | **拒绝**（PM 决策 14b：不限的是月度总量，单批上限依然生效） |
| `check_seat_quota` 返回解包 | 4 元组 | 该用例写 3 元组 | **4 元组**（该用例写法与同文件其余用例、契约都不一致 → @qa 修正解包形式） |

**裁决依据优先级**：`P1a-实现契约.md`（已拍板） > PM 决策 > 实现现状 > 测试现状。
**注意**：「改实现」与「改测试」不是看谁的实现先存在，而是看**哪个符合已拍板契约**。

### 剩 2 条真红灯（归 @backend）

1. `test_limit_error_message_has_chinese_plan_and_no_english`
   → `detail` 含英文 feature 名 `'website 已达上限'`。
   **契约 §一第 20 行**：「`reason` = 拒绝原因（中文、可读、不得含英文 feature 名）」。
   → 复用 @backend 已有的 `FEATURE_NAMES_CN` 映射，**别新造第二份**。
   → 注意区分：`reason` 字段 = 英文机器码（保持）；`message`/`detail` = 中文人话（要改）。
2. `test_website_first_allowed` → `TypeError: unexpected keyword argument 'delta'` → 改名即可。

**门的分层（再次印证 §十五的教训）**：签名门禁绿 ≠ 调用点对。
本轮 4 条红里，**2 条是签名/元组形态**（门禁能抓，已补 [14]），
**2 条是调用点与产品语义**（门禁抓不到，靠人工定性 + 派单）。

---

## 十九、⭐⭐⭐ 发布路径全景审计：实测是**五条**，不是三条

**触发**：为核实「批量发布 `content_id=NULL`」这一条线，我把**所有**发布/批量路由完整过了一遍
（不是 grep 关键词，是逐个 router 打开读）。结果发现**第三条路径**（`batch_operations.py`），
再往下发现第四条、第五条。

### 全表

| # | 端点 | 文件:行 | 鉴权 | 额度预检 | 落 `organization_id` | `content_id` | 真发布? | 结论 |
|---|---|---|---|---|---|---|---|---|
| 1 | `POST /publishing/publish` | `publishing.py:73` | ✅ | ✅ `:118` | ❌ **`org_id=None`** | ✅ | ✅ | 降级按用户计 |
| 2 | `POST /publishing/batch-publish` | `publishing.py:232` | ✅ | ✅ `:256` | ❌ **`org_id=None`** | ✅（单篇） | ✅ | 降级按用户计；单批判 `len(platforms)>50` 语义可疑 |
| 3 | `POST /batch-publish/publish` | `batch_publish.py:64` | ✅ | ⚠️ `:121` 静默跳过 | ✅ `:136` | ❌ **NULL** | ✅ | 口径免费（§十四） |
| 4 | `POST /batch/publish` | `batch_operations.py:473` | ❌ **无** | ❌ **无** | ❌ **无** | ✅ | ❌ **只写 pending** | ⭐⭐⭐ **最严重** |
| 5 | `POST /publishing/*`（工作流） | `workflow_engine.py:472` | ✅ | ❌ **无** | ✅ | ❌ NULL | ✅ | ⭐ 额度绕过口 |
| — | 写库点 | `publishing.py:162/:180/:283`、`batch_publish.py:127-150`、`batch_operations.py:262`、`workflow_engine.py:472` | | | | | | 6 处写入 |

### 路径 4 的三个独立缺陷（`batch_operations.py`）

**(a) 零鉴权** —— 全部 6 个路由（`/delete` `/publish` `/update` `/validate` `/operations` `/health`）
均无 `Depends(get_current_user)`。
已排除「全局中间件兜底」的可能：
- `backend/middleware/auth_middleware.py` 的 `AuthMiddleware` **只是 `get_current_user` 的
  依赖注入辅助类，不是 BaseHTTPMiddleware**，`main.py` 未注册它
- `main.py` 的中间件只有 `CORSMiddleware` / `CatchAllExceptionMiddleware` / `APIVersionCompatMiddleware`
→ **任何未登录请求可调 `/api/v1/batch/publish`**

**(b) 无 ownership 校验** —— `delete_items_by_type`（`:151`）只按 `model.id == item_id` 查；
`validate_ids_sync`（`:95`）只校验 ID 存在性。
`get_model_for_content_type` 可操作 `CollectedData` / `GeneratedContent` / **`PublishRecord`**
→ ⭐ **可删掉发布记录 = 直接绕过发布额度**（删了就不计数）

**(c) 不落 `organization_id` + 不预检** → 对按组织计数的额度**完全隐形**

**(d) 根本不发布** —— `status="pending"`，**从未调用任何平台发布 API**，
只是写记录 + 把 `content.status = "published"`
→ **消耗了额度、却没有真正发布**。比"免费"更荒谬。

**前端确实在用它**：`frontend/src/composables/useBatchOperations.ts:243` →
`frontend/src/api/modules/system.ts:35` → `POST /batch/publish`（传 `ids` + `platforms`）

### 路径 5（`workflow_engine.py:472`）—— 之前漏掉的额度绕过口

工作流发布**落库了 `organization_id`**（`:475-480` 查 `users.organization_id`），
但**全文无任何额度预检** → 走工作流发布**完全不扣发布额度**。
且 `content_id` 写死 `NULL`（SQL 里显式 `VALUES (..., NULL, ...)`）。

### 路径 2 的单批上限语义问题

`publishing.py:279` 判的是 `len(platforms) > 50`（**平台数**），
而 PM 决策 14b 说的是「单批 ≤50」，契约 [08] 说的是**篇数**。
按决策 13（一篇内容发多平台记 1 次），单批上限若指「篇数」，
则此处应判**内容篇数**而非平台数。**已列入待裁决清单**。

### 前端另两个批量入口的现状

- `BatchPublishDialog.vue` → 调 `/batch-publish/publish`（路径 3），
  但**全仓无引用**（孤儿组件），且 `content_id: props.contentId ?? null` → 恒为 null
- `frontend/src/api/modules/content.ts:41` → `POST /publishing/batch-publish`（路径 2），
  **URL 正确**（`main.py:747` 前缀 `/api/v1/publishing`），此前怀疑不成立，**不发单**

---

## 二十、⭐⭐⭐ 全仓鉴权扫描：52 个路由零鉴权

扫描方式：对 `backend/routers/*.py` 逐文件统计 `@router.` 数量与
`get_current_user` / `require_role` / `get_optional_user` 出现次数。

```
⚠️  batch_operations.py    : 6 个路由, 0 处鉴权   ← 已派 @backend 本轮处理
⚠️  content_rewriting.py   : 6 个路由, 0 处鉴权
⚠️  crawler_monitoring.py  : 13 个路由, 0 处鉴权
⚠️  monitoring.py          : 6 个路由, 0 处鉴权
⚠️  seo_api_config.py      : 5 个路由, 0 处鉴权
⚠️  sort_order.py          : 3 个路由, 0 处鉴权
⚠️  storage.py             : 6 个路由, 0 处鉴权
⚠️  versions.py            : 7 个路由, 0 处鉴权
```

共 **52 个路由**无鉴权。**远超 P1a 范围**（P1a 是额度拦截，不是安全加固）。
已单独向 Daniel 汇报，并请 @pm 决定：列入 P1a / 独立安全任务 / 另立 P0.5 阶段。

**分类备注**（待 @pm 逐个定性）：
- `monitoring.py` / `crawler_monitoring.py` / `storage.py` / `versions.py` —— 可能全是
  内部管理接口，**应加管理角色鉴权**而非用户鉴权
- `content_rewriting.py` / `seo_api_config.py` / `sort_order.py` —— 含用户数据读写，
  **需用户鉴权 + ownership 校验**
- `batch_operations.py` —— **必须立刻修**（可删发布记录绕过额度）

### 踩坑第 11 条

⭐⭐ **「grep 关键词找写库点」会漏**。
本轮前几轮我用 `grep -rn "PublishRecord("` 找写库点，
结果只找到 1 处 —— 因为其余 5 处**全部用裸 SQL `INSERT INTO publish_records`**（`db_manager.execute_update`），
ORM 构造器一个都没用。**ORM 与裸 SQL 两套写法混用**，grep 只认一种必然漏。
→ 修正做法：**按「路由文件逐个打开读」审计，而不是按关键词 grep**。
→ 同理，本轮的 `sys.path` / `fileConfig` 教训一致：**静态检索有系统性盲区，必须实跑交叉验证。**

### 踩坑第 12 条

⭐⭐ **「同一功能存在两套路由实现」是重大信号**。
`batch_publish.py`（前缀 `/batch-publish`）与 `batch_operations.py`（前缀 `/batch`）
是**同一个「批量发布」功能的两套独立实现**，路径相近（`/batch-publish/publish` vs `/batch/publish`），
极易混淆 —— 我自己在核查前端 URL 时就一度把两者搞混。
→ 一套有鉴权一套没有；一套走 `PublisherFactory` 真发布一套只写 pending 记录。
→ 教训：**发现疑似重复实现时，必须把两套都完整读完再做判断**，不能只改看起来在用的那套。

---

## 二十一、⭐⭐ 403/429 分流缺口：契约违反（`PlanQuotaExceededError` 定义了却零引用）

**发现路径**：核实 @qa 新增的 `test_free_plan_publish_rejected_with_quota_error` 红灯时，
顺藤摸瓜查 `check_and_raise` 的实现。

### 缺口

`backend/services/resource_quota.py:387` 的 `check_and_raise` 末尾**一律**：
```python
raise PlanLimitExceededError(quota_type=feature, limit=limit, current=usage, ...)
```
→ 不按 feature 分流。`publish`（频次型）也抛 403。

`PlanQuotaExceededError`（429）**类已定义好，但整个后端零引用**：
- `resource_quota.py:75` 定义
- `resource_quota_service.py:25` re-export
- `backend/tests/unit/test_p1a_error_contract.py` import
→ **除了测试，没有任何生产代码会抛它**。

### 契约要求（`P1a-实现契约.md:236-241`）

| 资源 | error_code | HTTP |
|---|---|---|
| 网站 / 席位 | `PLAN_LIMIT_EXCEEDED` | 403 |
| **发布（月度）** | **`PLAN_QUOTA_EXCEEDED`** | **429** |
| 关键词 / AI 生成 / 网站审计（P1b） | 按类型 | 403 / 429 |

PM 决策 B1/B2 同此。**实现不符合契约** → @qa 的红灯用例正确。

### 我实跑核实的两个前提（都已确认，不需再验）

**(a) 对外出口本身是通的** —— 用真实 `backend/main.py` 的 handler 表实跑判定：

```
PlanLimitExceededError  -> rfc7807_exception_handler -> 403 PLAN_LIMIT_EXCEEDED ✅
PlanQuotaExceededError  -> quota_exceeded_handler      -> 429 PLAN_QUOTA_EXCEEDED ✅
```

`backend/models/api_response.py:525-537` 的 `AppException` 分支原样透出
`code` / `status_code` / `details` → **只要在 `check_and_raise` 里选对异常类，对外自动正确，
不用动 `main.py`**。

> ⚠️ 我在核查过程中一度**误判**为「所有配额错误都返回 500」，理由是
> 「`AppException` 没注册专属 handler → 落到 `Exception`（RFC7807）」。
> 实际 Starlette 是**按 MRO 查找**（`starlette/_exception_handler.py::_lookup_exception_handler`：
> `for cls in type(exc).__mro__`），而 RFC7807 handler 内部又有 `AppException` 分支正确透出状态码。
> → **教训：不能只看「落到哪个 handler」，要看「该 handler 内部怎么处理」**。
> 这与「不能只看注释」「不能只看单行 grep」是同一类教训。

**(b) `PlanQuotaExceededError` 构造签名**与 `PlanLimitExceededError` 一致，继承 `QuotaExceededError`
→ 自动走 `main.py:624` 的 429 handler ✅

### 附带发现

- `check_and_raise` 的 message 三个分支（`limit==0` / `limit==-1` / else）
  **全是资源总量型措辞**（「最多支持 N 个」「不包含」）→ 发布维度须换频次型模板
- **两份映射**：`check_and_raise:406-416` 内联了一份 `plan→中文名` / `feature→中文名` 映射，
  而 `resource_quota_service.py` 里有 `PLAN_NAMES_CN` / `FEATURE_NAMES_CN`（`main.py:643` 在用）
  → **第二份映射应删**，统一用 `resource_quota_service` 那份

### 已派 @backend（第 1 优先级）

按 feature 分流：`website/seat` → 403；`publish` → 429；P1b 的 `ai_generation`/`website_audit` → 429。
并同步修 docstring（当前写着「统一抛 PLAN_LIMIT_EXCEEDED」，分流后就是错的）。

### 踩坑第 13 条

⭐⭐ **「类定义了」不等于「类被用了」**。
`PlanQuotaExceededError` 定义得清清楚楚、还被 QA 测试 import 并断言继承关系 ——
**看起来"这个错误码已经实现了"**，实际生产代码零引用。
→ 判据：**必须 grep 生产代码（排除 tests/）的引用点**，光看类定义和测试会得出完全错误的结论。
→ 同类判据：「测试文件被引用」也不能证明「功能被使用」。

### 踩坑第 14 条

⭐⭐ **判断异常出口不能停在「落到哪个 handler」**。
Starlette 的 handler 查找是 **MRO 顺序**（不是注册顺序），
且同一个 handler 内部还可能对不同异常类型走不同分支。
→ 正确做法：**实跑真实 app，看最终 HTTP 状态码和响应体**。
→ 本轮我就是因为停在「落到 RFC7807 通用 handler」而误判成 500。

---

## 二十二、⭐⭐ 端到端实跑核验 403/429 出口：发现**两条路径两种响应体结构**

### 实跑方法（真实 app，非推理）

在 `backend.main` 的真实 app 上挂两个临时路由，分别抛两种异常，用 `TestClient` 取**实际响应体**：

| | HTTP | `error_code` | 顶层 `message` | 顶层 `data.*` |
|---|---|---|---|---|
| 403 `PlanLimitExceededError` | **403** ✅ | `PLAN_LIMIT_EXCEEDED` ✅ | ❌ **无**（只有 `title`/`detail`） | ❌ **无**（是 `details`） |
| 429 `PlanQuotaExceededError` | **429** ✅ | `PLAN_QUOTA_EXCEEDED` ✅ | ✅ | ✅ |

403 实际响应体（RFC7807 格式）：
```json
{ "type": "https://autograph.ai/errors/PLAN_LIMIT_EXCEEDED",
  "title": "您的免费版套餐最多支持 1 个网站数量，当前已有 2 个。",
  "status": 403, "detail": "...", "error_code": "PLAN_LIMIT_EXCEEDED",
  "details": { "quota_type": "website", "limit": 1, "current": 2,
               "plan": "免费版", "plan_id": "free", "upgrade_url": "/pricing" } }
```

### 前端读不到 403 的文案（实查代码）

`frontend/src/utils/error-handler.ts:333`（通用错误提示入口）：
```ts
const data = err.response.data;
customMessage = (data?.detail || data?.message) as string | null;
```
→ **只读顶层 `detail` / `message`**。403 顶层两者皆无（只有 `title`）→ `customMessage = null`
→ **用户看不到「您的免费版套餐最多支持 1 个网站数量，当前已有 2 个」**。

`frontend/src/utils/data-collection-error-handler.ts:404` 更直白：
```ts
case 403: return this.getErrorConfig("PERMISSION_DENIED");   // 额度超限 → 当成"权限不足"
case 429: return this.getErrorConfig("RATE_LIMIT_EXCEEDED");  // 额度超限 → 当成"请求过于频繁"
```
→ **引导用户的动作完全错**，且 `upgrade_url` / `plan_id` 在 403 路径拿不到
→ **「升级套餐可解锁更多」的商业引导链路在 403 上断了**。

### 契约要求

`P1a-实现契约.md:109-140` §四 只规定一种形态：
顶层 `error_code` + `message` + `data.{quota_type,limit,current,reset_at,plan,plan_id,upgrade_url}`。
429 ✅；403 ❌。

### 中文替换逻辑只覆盖 429 路径

`main.py:689` 的 `_message_contains_feature` + 中文模板，**只在 `quota_exceeded_handler`（429）里**。
403 走 `api_response.py` 的 `AppException` 分支 → **原样透出 `exc.message`**。
→ `PlanLimitExceededError` 未传 message 时默认 `f"{quota_type} 已达上限"` = **「website 已达上限」**
→ 英文 feature 名暴露给用户。
→ QA 的红灯用例 `test_limit_error_message_has_chinese_plan_and_no_english` 抓的正是这个。

### ⚠️ 依赖链（关键，之前没人说清）

`git show HEAD:backend/models/api_response.py` → **基线版没有 `AppException` 分支**。
→ `PlanLimitExceededError` 只继承 `AppException`（`Exception` 分支无专属 handler）
→ **必须依赖 @backend 新增的 `api_response.py` 改动，403 出口才能透出 403**
→ **他若不提交这个文件，403 退化为 500**。已在他派单中点名。

### 附带：文案措辞与架构文档 §6.5 有 3 处分歧

| 项 | 架构文档（PM 定稿照抄） | 实现 |
|---|---|---|
| 尾部 | 「升级套餐可解锁更多。」 | 「请升级套餐以继续。」 |
| `limit==0` / `limit==-1` / 单批超限 | 模板**无此三档** | 各自另起一句 |
| 资源名 | 「网站 / 席位 / 关键词 / 发布 / AI 生成」 | `FEATURE_NAMES_CN` = 「网站数量 / 发布篇数 / 团队席位 / AI 生成次数」→ 套模板得「1 个**网站数量**」 |

→ 已派 @architect 裁决（4 个问题）。文案是**对外口径**，我不自行决定。

### 附带：`FEATURE_NAMES_CN` 缺 P1b 维度

现有 10 项里有 `ai_generation` / `website_audit` / `keyword_expand` 等 ✅，
但 `main.py:695` 的 `_message_contains_feature` 的 `forbidden` 列表
**缺 `website_audit` / `keyword`** → P1b 上线后英文名会漏检。已提。

### 附带：@backend 的 `workspace/pricing/backend-fix-verification.md` 已过期

该文件是 **P0 时期**（2026-10-27 01:54，HEAD `1131cb49`）的产物，
内容是「指挥官报告与实际不符，请查你的环境」。
- 当时我的环境确实有问题（硬编码主仓路径 + `fileConfig` 禁用 logger），已在 `f4770d1a` 修好
- 但该文档**引用的是已不存在的 HEAD**，且 §1/§2 写「limits 键数 = 5」
  → **现在是 6 个 `max_*` 维度**（加了 `max_website_audit_per_month`）
→ **留着会误导后来人**（会以为存在「环境不一致」问题）。已让 @backend 自行清理或标注废弃。

### 踩坑第 15 条

⭐⭐ **「同一条错误链路」可能有多个出口，必须逐个实跑取响应体**。
本轮 403 和 429 都"抛配额异常"，但走**两个不同 handler**、输出**两种结构**。
只测其中一个 → 另一条的问题完全看不见。
→ 判据：凡涉及错误契约，**必须对每个 error_code / status_code 组合各跑一次真实请求**，
断言 HTTP 状态码 **+ 响应体顶层字段名 + 嵌套字段名**（字段名不同前端就读不到）。
→ 同类教训第 3 轮出现：单跑绿 / 全量红 → 「夹具顺序」也是「出口组合」问题。

### 踩坑第 16 条

⭐⭐ **「响应体结构对」≠「前端读得到」**。
403 路径的 `details.quota_type` / `details.upgrade_url` 都在，
但前端读的是**顶层** `data.*` / `message` → 字段**位置**不对 = 读不到。
→ 判据：跨端契约必须**同时**核对「后端输出结构」和「前端读取位置」，
且要用**字段路径**（`data.upgrade_url`）而非字段名清单来表述。

---

## 二十三、⭐⭐ 门禁 [15]：单批上限口径盲区（+ 一条**我多问了 PM** 的更正）

### ① 更正：这条决策**早就在案**，是我此前没查到位

我上一轮问 @pm「单批上限指篇数还是平台数」。实查 `PM-决策记录.md` 发现**早已拍板**：

- **决策 8 护栏**（`:202`）：「单次批量发布**篇数**上限（≤50 **篇**/批）——**套餐无关的硬上限**，
  防单次批量打爆外部平台 API；与 `max_publish_per_month`（月度总量）不同层」
- **决策 14b**（`:44`）：「agency `max_publish_per_month=-1`（不限月度总量）+ 单批≤50 **篇**
  （套餐无关硬上限）——发 200 篇需 4 批；**不限的是月度总量，单批上限依然生效** ✅

→ **口径 = 篇数（内容篇数）**，不是平台数。**我多问了 PM，属我的核查疏漏**（已向 PM 致歉）。

### ② 实现侧两套口径，一处判错

**✅ 正确**：`resource_quota.py:328` / `:330` → `if delta > MAX_BATCH_SIZE: → REASON_BATCH_TOO_LARGE`
且 `:431` 的文案「单批发布最多 50 **篇**」✅

**❌ 错误**：`publishing.py:281-285`
```python
MAX_BATCH_SIZE = 50
if len(platforms) > MAX_BATCH_SIZE:
    raise HTTPException(status_code=400, detail=f"单批发布最多 {MAX_BATCH_SIZE} 个平台，...")
```
四个问题：
1. 判的是**平台数**不是篇数
2. **绕过 `resource_quota` 体系** → 自造 `HTTPException(400)`，**不带 `error_code` / `data.plan` / `plan_id` / `upgrade_url`**
3. 文案说「50 个**平台**」，与 PM 口径矛盾
4. 顺序在 `check_and_raise` **之后**（`:256` 预检 → `:281` 单批检查）→ 超限批次先撞额度错误

### ③ ⭐ 门禁 [08] 盲区

`scripts/p1a_contract_check.py:298` 的 `c08_batch_50`：
```python
hit = "BATCH_TOO_LARGE" in b or "BATCH" in b.upper()
```
→ **只查 `resource_quota.py` 里有没有这个字样**，①**不查判定对象** ②**完全看不到发布路由文件**
→ `publishing.py` 的平台数口径，门禁照样判绿。

**与 [02]/[14] 同类**：门禁只查「存在性」，不查「语义正确性」。

### ④ 新增 [15] `c15_batch_limit_by_article_not_platform`

- 扫 `publishing.py` / `batch_publish.py` / `batch_operations.py`
- 禁 `len(platforms)` 参与单批上限判定
- 禁「个平台」文案（PM 口径是「篇」）
- 要求 `resource_quota` 侧按 `delta`（本次消耗篇数）判定

**反向验证 2/2**：
| 场景 | 期望 | 实测 |
|---|---|---|
| 现状（`len(platforms) > 50`） | 红 | ✅ 红，且报出具体行 |
| 模拟修复（改判 `article_count`） | 绿 | ✅ 绿 |
| 还原 | 与备份完全一致 | ✅ `diff` 无差异，@backend 的 66 行未提交改动未受影响 |

提交 `22e4d2cd`。

### ⑤ 门禁现状：14/15

`[06]`/`[14]` **已转绿**（@backend 已把 `amount` 改名 `delta` ✅ —— 说明他已在动手）
`[15]` ❌ 待他改平台数口径。

### 踩坑第 17 条

⭐⭐ **「我问 PM 的问题」可能早就有答案**。
本轮我问 @pm 单批上限口径，实查发现**决策 8 护栏 / 14b 早就写了**。
→ 派单前**必须先 grep 决策记录全文**（`grep -n "<关键词>" workspace/pricing/PM-决策记录.md`），
  而不是凭印象判断「这个没定过」。
→ 代价：多问一轮 → PM 要重复回答已答过的问题，消耗他的注意力，也拖慢节奏。
→ 判据：**问题发出前先做「这个关键词在决策记录里出现过吗」的全文检索**。

### 踩坑第 18 条

⭐⭐ **门禁的「扫描范围」本身也是盲区来源**。
[08] 写在 `resource_quota.py` 的语境里，**只扫那一个文件** → 发布路由里的同款逻辑完全不在视野内。
→ 判据：加检查项时，**先问「违规可能出现在哪些文件」**，再决定扫哪些路径。
  一个检查项只扫一个文件，等于假设「只有那一个文件会写这段逻辑」—— 而本轮事实恰好相反。
→ 这与踩坑 11（grep 只认一种写法）、踩坑 15（多出口要逐个跑）同源：
  **覆盖不全 → 看不见违规**。

---

## 二十四、PM 回执核对：决策 1 的公式出现口径倒退（已入库 `df38a75c`）

### 事件

@pm 回执称「席位判定式已全项目统一为排除本人计数：`超限 = (active 成员数 - 1) > max_seats`」，
并称「已修 requirement-agent-p1-quota.md:117 + 风险表 :238 + PM-决策记录.md 决策 1（唯一出处不再混用）」。

### ⭐ 核查结论：这是**倒退**，且**已入库**

| 核查项 | 结果 |
|---|---|
| 决策 1 现行公式 | `(active 成员数 - 1) > max_seats` —— **含「active 成员数」** |
| 决策 15（PM 自己写的，已实跑） | `organization_members` **无 status 字段** → **「active 成员数」不是可计算量**；正确式为 `(成员行数 - OWNER数) > max_seats` |
| 两者关系 | **并存且互斥** —— 决策 15 推翻的量，决策 1 仍在用 |
| `P1a-实现契约.md:105` | 明文写「**不要写「active 成员数」**」→ **PM 这次违反了自己定的规则** |
| 入库状态 | `df38a75c` —— **已在主线上**（PM 回执称"未 commit"，实际已提交） |

### 为什么 `active - 1` 与 `成员行数 - OWNER数` 不等价

- 「排除本人」= 排除 **1 个**；真实语义是排除**所有 OWNER**（`organizations.py:195` 禁止移除 OWNER → 可有多 OWNER）
- 1 OWNER 时数值巧合相等；**多 OWNER 时不等** → 实现会错

### 派单内容

1. 删掉决策 1 的「席位判定式」小节，改为引用决策 15
2. 风险表 `:250` 改引用决策 15
3. 全文检索 `active 成员数` / `active成员数`，把「讲不存在的地方」保留（事实陈述），其余改「成员行数」
4. 保留 `P1-plan-normalize_plan.md:40`（@backend 地盘，表述正确：说的是"不存在「active 成员数」"）

### 同批修正的两处派单清单越界

| 项 | PM 清单写法 | 实际 | 依据 |
|---|---|---|---|
| 关键词 | 「资源总量 **3 维**（网站/关键词/席位）」 | **P1a = 2 维**（网站/席位），关键词归 **P1b** | 决策 16：回填不可解（用户可多组织），属用户级工具 |
| 速率限制 | 「单批≤50 + **速率限制**」 | 速率限制**不在 P1a 契约、不在架构文档 P1 章节** | 新增需求须走需求分析，不得塞进 P1a |

### 踩坑第 19 条

⭐⭐⭐ **「统一/修正」类回执要逐字比对被改的那一行的前后文，不能只看回执摘要**。

- PM 回执写「已统一为排除本人计数，**不再混用**」→ 摘要读起来是**改进**
- 实查发现他引入的量**在自己的决策 15 里已被实跑推翻**，且违反契约文档明文禁令
- 且回执称「未 commit」而实际**已入库**（`df38a75c`）→ 差异已进入主线

→ 判据：
1. 回执提到「统一/修正/已修复」时 → **必须去看被改的那一行的原文与其上下 3 行**，不采信摘要
2. **决策记录内部也要做互斥性检查** —— 决策 N 修正了决策 M，则 M 应改为**引用** N，而非并存两式
3. 回执的「未 commit / 未改动」声明**必须用 `git status` 复核**（本轮被"未 commit"骗了一次）

→ 这与踩坑 17（问 PM 前先 grep 决策记录全文）同源：
**决策记录是多人共写的活文档，PM 自己也可能引入与自身其他决策冲突的表述。**

---

## 二十五、@backend 方案 v3.1 回执核对：根因是「基线落后 37 个 commit」

### 事件

@backend 回报「方案 v3.1 更新完成 — 环境已确认 + Q7 措辞修正 + Q8 预留」，
并附「环境确认」：`pwd = /Volumes/software/new-code/autograph-pricing`（正确 worktree）、
`git log --oneline -1 = 28625d95`「与你 HEAD 一致，非旧快照」。

### ⭐ 核查结论：他基于 **P0 末期**的基线在设计 P1 方案

```
实际 HEAD = 3c047497
28625d95 落后 HEAD = 37 个 commit（git rev-list --count 28625d95..HEAD）
```

`28625d95` = 「docs(pricing): 补上游权威追溯链 — §14.1 …（P0 最后一项）」。

### 后果：他问的两个问题**早已有答案**

| 他的问题 | 实际早已拍板 | 在哪个 commit |
|---|---|---|
| Q7 排除本人口径「待 PM 定（建议 role==OWNER）」 | **决策 15** 已定 `(成员行数 - OWNER数) > max_seats` | `df38a75c`（在 28625d95 **之后**） |
| Q8 发布计数「按你方案 A 预留 subject_type ∈ {user, org}」 | **决策 14** 已定 = 方案 A（按组织），**不需要双分支预留** | `df38a75c` |

→ **且他的实现已经是对的**：`check_seat_quota` 内部就是 `count_members` - `count_owner_members`（决策 15 的式子）；
`check_publish_quota` docstring 就是 `WHERE organization_id=:org`（决策 14 的式子）。
→ **他只是基于旧基线重新问了一遍已答的问题**，并准备做「双口径预留」这种已被否决的额外工作。

### 他漏掉的 37 个 commit 里的关键裁定

`df38a75c`（PM 决策 1-16）、`658d3254`（关键词移出 P1a）、`cee153e2`（feature=`publish` / 禁 `org_id=None` /
建索引 / 迁移 PRAGMA 修正）、`9c98efa7`（审计维度入 P1b）、`26106290`（@architect 文案终审）、
`22e4d2cd`（门禁 [15]）、`131fac79`（契约 §4.1-4.4）、`3c047497`（决策 1 倒退记录）。

### ⭐ 同一轮内，@qa 也踩了同一个坑（互相印证）

@qa 的 `workspace/pricing/P1a-checker-契约面.md` §0 写「**指挥官契约是早期草案，已过时**」，
并列出「模块路径 / checker 签名 / 返回值 / 入口形态」四项分歧。

**实跑反射证伪四项全错**：
```
check_website_quota (db, org_id: 'int', plan_id: 'str', delta: 'int' = 1) -> Tuple[bool, int, int, Optional[str]]
check_seat_quota     (db, org_id: 'int', plan_id: 'str', delta: 'int' = 1, exclude_owner: 'bool' = True) -> Tuple[bool, int, int, Optional[str]]
check_publish_quota  (db, org_id: 'int', plan_id: 'str', month_start=None, delta: 'int' = 1) -> Tuple[bool, int, int, Optional[str]]
check_resource_quota (db, feature: 'str', user_id: 'int', org_id: 'Optional[int]' = None, delta: 'int' = 1, exclude_owner: 'bool' = True) -> Tuple[bool, int, int, Optional[str]]
```

- `resource_quota_service.py` 现在**只是 re-export 兼容层**（`from backend.services.resource_quota import (...)`）
- QA 读的「3 元组 / 无 `exclude_owner` / 无 `reason` / 参数名 `db_manager`」是**兼容层的旧内容**
- **QA 自己的用例就在按 4 元组解包**（`:148` / `:213`）且断言 `reason == REASON_BATCH_TOO_LARGE`（`:284`）
  → **他的用例证明契约已落地**，而他却在文档里判定契约是草案

### 踩坑第 20 条

⭐⭐⭐ **「回执里附了 git HEAD」不等于「基线是最新的」—— 要看它落后多少**。

- @backend 说「`28625d95` 与你 HEAD 一致，非旧快照」→ 实测**落后 37 个 commit**
- 判据：不能只看 `git log --oneline -1` 的**值**，要看 **`git rev-list --count <他的HEAD>..HEAD`**
  → 落后数为 0 才算同步；>0 就必须让他 `git fetch` 后重来
- 连带效应：**他基于旧基线提出的「待定问题」可能早已拍板** →
  派单前必须核对「他问的每个问题在决策记录里的状态」，否则会让他**做已被否决的额外工作**
  （本例：Q8 的「双口径预留」）

### 踩坑第 21 条

⭐⭐ **「兼容层/转发层」的内容不是「实现」—— 读它会读到旧契约**。

- `resource_quota_service.py` 名为 service，实为 `from backend.services.resource_quota import (...)` 的 re-export
- @qa 读它 → 看到 3 元组旧签名 → 判定「契约是草案」→ 写下错误文档
- 判据：**判定「真实契约」必须做运行时反射**（`inspect.signature`），
  不能靠读源码/读转发层；转发层的历史内容会长期滞留
- 同源于踩坑 10（注释不可替代实跑）与踩坑 14（「类定义了」≠「类被用了」）：
  **静态阅读与自述都可能过期，运行时才是事实**

### ⭐ 一句话教训

**「三方一致」既可能是真一致，也可能是三方同向污染**（@backend 自己提的）——
本轮两次独立命中「同向污染」：@backend 与 @qa 各自拿**同一个旧快照**（`28625d95`），
一个据此重问已答问题，一个据此判定契约已废弃。
→ 校验链固定为：**Daniel 原文 → `pricing.json` → 派生文档 → 运行时反射/实跑**，
  **任何一环不得跳过，也不得以「文件里写着」为准**。

---

## 二十六、全量基线复跑：1 failed 的根因是「测试数据污染」，铁证在库里

### ① 三轮实跑（同一 commit、同一工作区）

| 范围 | 结果 |
|---|---|
| `backend/tests/`（全量） | **1 failed / 1113 passed / 34 skipped / 2 xfailed** |
| `backend/tests/unit/` | **483 passed / 30 skipped** ✅ |
| `backend/tests/unit/test_quota_gate.py`（整文件） | **11 passed** ✅ |
| `test_quota_subject_user_isolation`（单跑） | **1 passed** ✅ |

→ **单跑绿、全量红 = 污染**，且污染源在 `backend/tests/unit/` **之外**。

### ② ⭐ 铁证：直接查 pytest 的会话级临时库

`conftest.py` 用 `_tempfile.mkdtemp(prefix="ag-pytest-")` 建**会话级**临时 SQLite（每次进程一个新库，无事务回滚）。
全量跑完后直查该库：
```
$ sqlite3 <tmp>/test_autograph.db "SELECT id, username, organization_id FROM users WHERE id <= 3;"
1|smoke_user_1|1          ← username 是 smoke_user_1，不是 test_user
```

### ③ 完整因果链（三方闭环）

| # | 文件:行 | 行为 |
|---|---|---|
| ① | `backend/tests/api/test_qa_r6_endpoint_smoke.py:16` | 种 `users(id=1, username='smoke_user_1', organization_id=1)`，**不清除** |
| ② | `backend/tests/unit/test_qa_r2_batch_publish_status.py:33-37` | `INSERT INTO users ... ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id` → **改写 ① 那行** |
| ③ | 同文件 `finally` 清理 | `DELETE FROM users WHERE id = 1 AND username = 'test_user'` → **匹配不到 `smoke_user_1`，删不掉 → 污染永久留存** |
| ④ | `backend/tests/unit/test_quota_gate.py:191` | 断言 `subject1.key == "user:1"`；`get_user_org`（`org_context.py:23`，**两分支**：先 `OrganizationMember` 后 `User.organization_id`）查到 `organization_id=1` → 实际 `org:1` → **红** |

**元凶是 `ON CONFLICT DO UPDATE`** —— 它会**改写别人已存在的行**，而清理条件用 `username` 匹配 → 删不掉。

### ④ ⚠️ @qa **已诊断过这个 bug，但没修根因**

`test_qa_r2_batch_publish_status.py:25` 注释原文：
> `test_quota_subject_user_isolation`（期望 user:1）在全量时序下变 org:1（**门禁复现过**）

→ 诊断正确，但只做了「临时 seed + finally 清理」，**未解决 `ON CONFLICT` 副作用 + 清理条件不匹配**两个根因
→ 后果：**时序依赖**，偶发红 → 最消耗信任的一类红

### ⑤ 派单内容

- ② 改为 `INSERT OR IGNORE` + 备份还原 / 或用**专属不冲突 user_id**（如 900001）并同步 `current_user`
- ① 种子用**专属 id 段**（`id=1` 是高危 id，多处硬编码 `{"id": 1}`）+ 对称清理
- ④ 让用例**不依赖外部状态**（自建隔离数据 / 换不被种数据的 id）
- ⚠️ **明令禁止**把断言改成 `startswith("org:")` 之类来「变绿」→ 那是改断言换绿
- 验收 = **连跑 3 次全量**确认稳定绿

### ⑥ 同轮其他门禁状态

| 门禁 | 结果 |
|---|---|
| 契约符合度 | **14/15**（唯一红 [15] = `publishing.py:282` 判 `len(platforms)` 平台数 → @backend 改） |
| 架构口径 | **6/6** ✅（一条非阻断提示：PM 预研的 feature 归类含关键词 → 实查预研文档 `:31` **有脚注**说明关键词在 P1b → 是**门禁解析器读不懂脚注**，非笔误） |
| 定价事实源审计 | **退出码 0** ✅ |
| P1a 汇总 | **61 passed / 0 failed** ✅（上轮文案红灯已转绿；已核对**断言未被削弱**） |
| 全量 | 1 failed / 1113 passed ← 本节根因 |
| push 差距 | 领先 origin **69** commit，落后 **0** |

### 踩坑第 22 条

⭐⭐⭐ **「单跑绿、全量红」= 污染，且必须直接查库取证，不能靠推理定位**。

- 推理链会走偏：我先后怀疑过 pytest-randomly、临时库复用、`_seed_websites` 的 `user_id=1` ——
  都**没复现**
- 破案手段只有一个：**全量跑完后直接 `sqlite3` 查那个临时库的 `users` 表** → 看到 `1|smoke_user_1|1` 才锁定
- 定位到「`ON CONFLICT(id) DO UPDATE` 改写了别人已有的行 + 清理条件按 username 匹配删不掉」

→ 判据：**测试污染类问题，取证到「库里的实际残留行」才算定位完成**；
  靠读代码猜污染源会反复走偏（本次误判 3 次）。

### 踩坑第 23 条

⭐⭐ **`ON CONFLICT DO UPDATE` 在测试里是「静默改写他人数据」的陷阱**。

- `INSERT OR IGNORE` = 不碰已有行 ✅
- `ON CONFLICT DO UPDATE` = **改写已有行**，且若清理条件与写入标记不一致 → **污染永久留存**
- 叠加「id=1 这类被大量硬编码的 id」→ 破坏面被放大
- 判据：测试种子数据**优先用不冲突的专属 id 段**（如 `900001+`），
  清理条件必须与写入标记**同源**（同一常量），并在 teardown 后**自证已删**

---

## 二十七、实跑比对 @backend 的文案实现：6 档 3 档不符 + 1 个结构性口径错误

### ① 逐档比对（权威 = 实现契约 §4.1 / 架构 §6.5+§6.6）

| 档位 | 权威模板 | @backend 09:46 版 | 判定 |
|---|---|---|---|
| 资源总量型超限 | `您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。` | `您的{cn_plan}套餐最多支持 {limit} 个{cn_feature}，当前已有 {usage} 个。请升级套餐以继续。` | ❌ 多「套餐」二字 + 尾部不同 |
| 功能未包含（0） | `您的{套餐名}不包含{资源}，升级到更高套餐即可使用。` | `您的{cn_plan}套餐不包含…` | ❌ 多「套餐」 |
| 不设上限（-1） | `您的{套餐名}对{资源}不设上限。` | 同 | ✅ |
| 频次型用尽（429） | `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。` | 落 `usage >= limit` 分支：`…已达上限（{usage}/{limit}），升级套餐或等待下月重置以继续使用。` | ❌ 四项皆错 |
| 单批超限 | `单批发布最多{N}篇，当前批次{M}篇。请分批发布。` | 多「（套餐无关硬上限）」括号 | ⚠️ 需逐字一致 |
| 冻结态 | `您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。升级即可恢复。` | **无分支**（`PlanFrozenError` 类已定义未用） | ❌ 缺 |

### ② ⭐ 结构性错误：他用 `usage >= limit` 分档，权威是**按额度类别**分档

他的分支：`REASON_BATCH_TOO_LARGE` → `limit==0` → `limit==-1` → `usage>=limit` → `else`

**问题**：权威分档轴是**额度类别**，不是数值大小：

| 类别 | 维度 | 重置 | 尾部 |
|---|---|---|---|
| 资源总量型 | 网站 / 席位 | **不按月重置** | `升级套餐可解锁更多。` |
| 频次型 | **发布（月度）** / AI 生成 / 网站审计 | 自然月重置 | `额度将于下月1日重置，或升级套餐立即提升。` |

→ **网站/席位与发布共用 `usage>=limit` 分支** → 资源总量型会说出「等待下月重置」→ **语义误导**
（存量累积型**没有**"下月重置"这回事）

→ 改法：按 feature 判类别
```python
FREQUENCY_FEATURES = {"publish", "ai_generation", "website_audit"}
RESOURCE_FEATURES  = {"website", "seat"}
```
判定优先级：`BATCH_TOO_LARGE` → `limit==0` → `limit==-1` → 类别分支

### ③ ⭐ `FEATURE_NAMES_CN` 仍是两份，且**不能反向 import**

实测两份定义：
```
backend/services/resource_quota.py:55          FEATURE_NAMES_CN = {...}
backend/services/resource_quota_service.py:50  FEATURE_NAMES_CN = {...}
```

⚠️ **依赖方向是单向的**：`resource_quota_service.py` = `from resource_quota import (...)`（re-export）
→ **`resource_quota.py` 反向 import `resource_quota_service.py` 会成环**
→ 正解：**唯一来源定在 `resource_quota.py`**，删掉 `resource_quota_service.py:50` 那份、改为 re-export
→ `main.py` 的 import 路径**不用改**（它 import 的就是 `resource_quota_service`）

→ **教训：删重复定义前必须先看依赖方向**，否则会把「删重复」做成「造循环 import」

### ④ 已改对的部分（保持）

- ✅ `check_and_raise` 按 feature 分流：publish → `PlanQuotaExceededError`(429) / 其他 → `PlanLimitExceededError`(403)
  → **`PlanQuotaExceededError` 终于被引用**（此前「类定义了但生产代码零引用」已解除）
- ✅ `publishing.py` 已落 `organization_id`（决策 14 方向正确）
- ✅ `amount` → `delta`（门禁 [06][14] 转绿）

### 踩坑第 24 条

⭐⭐⭐ **文案实现的分档轴要看权威怎么分，不要按数值大小自己发明分支**。

- 我第一反应也是「`usage>=limit` 是已达上限，`else` 是还能加」→ 看起来自洽
- 但权威分档轴是**额度类别**（资源总量型 / 频次型）→ 两套轴**语义不同**
- 判据：**遇到「超限文案」这类分档实现，先确认权威的「分档依据是什么」**——
  本例是「资源名 + 尾部引导」成对出现，尾部措辞本身就隐含了类别（"下月重置" 只对频次型成立）
- 与踩坑 19/20/22 同源：**别用自己的直觉替代对权威口径的核对**

---

## 二十八、实跑抓证：批量发布「完全免费」漏洞原封不动，且注释与事实相反

### ① 触发契机

契约门禁 [15] 突然从红转绿（14/15 → **15/15**）→ 但 `publishing.py` 里
**既无 `MAX_BATCH_SIZE` 也无 `len(platforms)`** → 疑似「删掉功能换绿」→ 实跑核查。

### ② 核查结论一：他删 `publishing.py` 的 `len(platforms) > 50` 是**对的**

`publishing.py:237` 的批量路径是**单 `content_id` 发多平台**（一次 1 篇）
→ 原判定用的是**平台数**，与决策 8 护栏 `:202` / 14b `:44`（**≤50 篇**）不符 → 确实该删
→ 他把判定**下移**到 `resource_quota.check_publish_quota` 的 `delta` 判定，**方向正确** ✅
→ 注释「平台数不限单批；单批篇数上限在 checker 侧」准确，保留

### ③ ⭐ 核查结论二：**商业漏洞原封不动**，且注释与事实相反

他的注释（`batch_publish.py`）：
> 「batch 入口无 content_id（前端仅传 title/content），写入时 content_id=NULL，
> 由后端在发布成功后按 batch 决定是否回填（去重口径依赖 content_id，
> **无 content_id 时按 1 次计，能防绕过但去重粒度受限**）——P2 可改进。」

**实跑铁证**（真实 app + 真实 alembic 迁移 + 真实计数函数，灌 10 条 `content_id=NULL`）：
```
COUNT(DISTINCT content_id) = 0        ← 10 条发布记录，一条都没计上
实际行数 COUNT(*)            = 10
check_publish_quota -> allowed=True  usage=0  limit=100  reason=None
```
→ **发了 10 篇，额度计数仍是 0** → **完全免费**
→ 注释说「能防绕过但粒度受限」→ **事实是「一点都没防住」**

### ④ 三处根因（缺一不可）

| # | 位置 | 问题 |
|---|---|---|
| ① | `resource_quota.py:260-264` `count_published_contents` | `COUNT(DISTINCT content_id)` **忽略 NULL**（SQL 语义）→ 而 `batch_publish.py` 写库**硬写 NULL** |
| ② | `batch_publish.py` 写库段 | `VALUES (?, ?, NULL, ...)` → **无 content_id**；PM 决策 11+13 明写「batch 入口写库**必须补 content_id 关联**」 |
| ③ | `batch_publish_service.py:121` | `if user_id is not None:` → 不传就**静默跳过额度预检** |

### ⑤ 修法（已派单）

1. 计数兜住 NULL：`COUNT(DISTINCT COALESCE(content_id, -id))` 或 `COUNT(DISTINCT content_id) + COUNT(*) WHERE content_id IS NULL`
   （两者口径差异我早前实测过：4 / 16 / 14 → 必须写 docstring + 加测试）
2. batch 写库**补 content_id**（根治 = 统一走 `publishing.py` 写库函数，决策 11 方案 1）
3. **去掉 `if user_id is not None` 静默跳过** → `user_id` 必填，缺则抛错（拦截必须无例外）
4. 附：`org_id=None` 全部改显式传（架构 `cee153e2` 明令禁传）
5. 附：**每个多篇入口必须传真实篇数** → 当前都传 `delta=1` → **单批 50 篇上限从未生效**

### ⑥ 顺带确认：迁移已生效 ✅

实跑 alembic 输出：
```
Running upgrade p1a_publish_org_id_v1 -> P1a：publish_records 增加 organization_id + 索引
```
→ **PG 兼容 bug（PRAGMA）已修、索引已建** ✅（仍需确认 `downgrade()` 删索引）

### ⑦ ⚠️ 门禁盲区再确认：契约 [15] 只做**负向检查**

`c15_batch_limit_by_article_not_platform` 的实现：
- ① 禁 `len(platforms)` 参与判定（**负向**）
- ② 禁「个平台」文案（**负向**）
- ③ `resource_quota.py` 必须有 `delta > MAX_BATCH_SIZE`（**正向，但只看这一个文件**）

→ **完全不管 `publishing.py` / `batch_publish.py` 里还有没有单批上限判定**
→ 本次是「**下移到 checker**」才恰好正确；若是「**直接删掉**」门禁同样会绿
→ **判据：门禁的「负向检查」天然可被「删功能」骗过 —— 必须配一条正向断言**

### 踩坑第 25 条

⭐⭐⭐ **「门禁突然变绿」要当成可疑信号，先查是不是把功能删了换来的**。

- 本轮 [15] 从红转绿，我第一反应是「他改对了」
- 实跑核查发现：虽然这次是**下移**（正确），但**门禁本身分辨不出「下移」与「删除」**
- 判据：**门禁转绿时，要能指出「正向的代码路径在哪一行」**；
  说不出来 → 就是删了 → 必须人工核查
- 同源于踩坑 42（签名门禁查不出调用点语义）——**机械门禁的共同盲区是「存在性」而非「正确性」**

### 踩坑第 26 条

⭐⭐⭐ **「注释说做了」不等于「做了」—— 且注释可能比代码更乐观**。

- 注释：「无 content_id 时按 1 次计，能防绕过但去重粒度受限」
- 事实：`COUNT(DISTINCT content_id)` **忽略 NULL** → **一次都没计**
- ⚠️ 这类「降级说明」型注释尤其危险：它把**未实现**描述成**已实现的降级**
- 判据：**凡见到「兼容 / 降级 / 暂按 X 计 / 粒度受限」这类措辞，一律实跑验证**
  —— 这是自我降级的措辞模式，应触发取证

---

## 二十九、全量 3 次连跑：污染链已修好，但暴露「随机红」——测试 id 不唯一 + seed 不幂等

### ① 3 次实跑结果

```
第1次：1114 passed, 34 skipped, 2 xfailed   ✅
第2次：1114 passed, 34 skipped, 2 xfailed   ✅
第3次：1 failed, 1113 passed                ❌
```
唯一红：`backend/tests/unit/test_p1a_resource_quota.py::TestPublishQuota::test_publish_batch_over_50_rejected`

### ② ✅ 确认 @qa 上一轮修复**有效**

`test_qa_r2_batch_publish_status.py` 改为专属 id 段（999000001）+ 清理同源 + 不再改写 `id=1`
→ 原唯一红 `test_quota_subject_user_isolation` **已稳定转绿** ✅

### ③ ⭐ 新根因：**测试 org_id 不唯一 + seed 不幂等**（随机红机制）

`test_p1a_resource_quota.py:53-58`
```python
def _next_org_id():
    return int(datetime.datetime.now().timestamp() * 1000) % 1000000
```
→ **毫秒时间戳取模** → 同一毫秒多次 fixture 取值**撞同一 id**
→ 且 `% 1000000` **约每 1000 秒回绕** → **跨测试文件也会碰撞**

`test_p1a_resource_quota.py:67-72`
```python
INSERT OR IGNORE INTO organizations (id, name, plan) VALUES (?, ?, ?)
```
→ **已存在时 plan 不会被改写** → 用例拿到**上一次的 plan**

`test_publish_batch_over_50_rejected:273-292` 断言 `limit == -1`（agency）
→ 若 org 已存在且 plan 不是 agency（如上次被插成 pro）→ `limit`=100 ≠ -1 → **红**
→ 表现 = **有时绿有时红**，取决于执行时序落在哪一毫秒

### ④ 修法（已派 @qa）

| # | 修法 |
|---|---|
| A | `org_id` 改**全局唯一 + 单调 + 无回绕**（模块级 `itertools.count` + `900_000_000` 段），不用时间戳 |
| B | `_insert_organization` 改**真幂等 upsert**（`ON CONFLICT(id) DO UPDATE SET plan=excluded.plan`）—— ⚠️ **前提是 id 独占**，注释须写明 |
| C | 同文件其他 `INSERT OR IGNORE` 逐一确认「表 + id 是否独占」 |
| D | teardown 后**自证已删**（查 COUNT==0，否则 `pytest.fail`）→ 污染当场暴露 |

⚠️ **B 是踩坑 23 的「安全用法」**：上一轮禁的是「改写**他人**行」；这里改写的是**本用例独占**的 id
→ **前提是 A 成立**（id 独占）才允许 upsert → **前提必须写进注释**，否则后人误用。

### ⑤ 判据：「有时绿有时红」的测试 = 缺陷，不能靠「再跑一次就绿」结案

生产 CI 上它会**随机挂**，且会掩盖真问题（本例就差点被当成「@qa 还没修完」而误判）。

### 踩坑第 27 条

⭐⭐⭐ **`INSERT OR IGNORE` + 共享 id = 静默沿用旧行**。

- `INSERT OR IGNORE` 在测试里看似「幂等安全」，实则**在 id 冲突时保留旧数据**
- 配合「毫秒时间戳取模」这类**不唯一 id 生成** → 用例读到**别人的 plan** → 随机红
- 判据：**seed 用 `OR IGNORE` 时，必须证明该 id 在全库范围独占**；
  否则用 `ON CONFLICT DO UPDATE` 显式写清要哪个值
- 同源于踩坑 23（`ON CONFLICT DO UPDATE` 改写他人行）——
  **两者的分界就是「id 是否独占」**：独占 → upsert 安全；不独占 → 两者都危险

### 踩坑第 28 条

⭐⭐⭐ **「不唯一 id 生成器」是测试随机红的头号来源**。

- `int(time.time()*1000) % 1000000` 看着「够随机」，实则**同毫秒必撞 + 定期回绕**
- 判据：测试 id 生成必须满足 **①全局唯一 ②单调不回绕 ③可预测** →
  用**模块级计数器 + 固定高段前缀**，不要用时间戳
- ⚠️ 「用时间戳避免撞车」是反效果：它把**必然撞**变成**概率撞**，让红绿随机

---

## 三十、@frontend P0 收口复核（实跑） + @backend 关键漏洞「一条未修」实跑盘点

### ① @frontend P0 —— ✅ **确认收口**

| 复核项 | 结果 |
|---|---|
| `69b0b2bd` 是否在 HEAD | ✅ `git merge-base --is-ancestor` 通过 |
| vitest 全量（我实跑） | ✅ **206 passed / 3 skipped / 19 files**（他报 202 → **以实跑为准**） |
| 源码本地套餐映射 | ✅ **零残留**（字面量仅存于 `pricing-p0.spec.ts` 测试内，合理） |
| 唯一事实源 | ✅ `frontend/src/utils/planNames.ts`（`PLAN_NAME_MAP` + `LEGACY_PLAN_ID_MAP` + `normalizePlanId` + `getPlanName`） |
| 消费点 | ✅ 5 个全走 `getPlanName`：`OrganizationSwitcher.vue` / `SEOQuotaAdmin.vue` / `Optimize.vue` / `planNames.ts` / 测试 |

**他主动声明「不在 P0 范围未动」的两处 —— 我实查确认判断正确**：
- `PublishingTab.vue:270` `names` = **平台名映射**（微博/知乎/抖音/微信/小红书/B站/头条）
- `TechnicalSEO.vue:634` `names` = **检查项类型映射**（meta_tags/open_graph/structured_data/…）
→ 二者均**与套餐无关** → 确属范围外 ✅

### ② @backend —— 🔴 **派单 8 张单，关键漏洞一条未修**（实跑盘点）

| 项 | 状态（实跑 grep） |
|---|---|
| ① NULL 计数漏洞 | ❌ `resource_quota.py:261` 仍 `COUNT(DISTINCT content_id)` |
| ② 静默跳过 | ❌ `batch_publish_service.py:122` 仍 `if user_id is not None:` |
| ③ `batch_operations.py` 鉴权 | ❌ `git status` = 空，**仍未动工** |
| ④ 文案六档 | ⚠️ **只落地 3 档**（缺"升级套餐可解锁更多"/"下月1日重置"/"升级即可恢复"） |
| ⑦ 迁移 PG+索引 | ✅ 已生效（`p1a_publish_org_id_v1`） |
| ⑦ `downgrade()` 删索引 | ⬜ 未确认 |

**已派收敛式催办单**：给出 **1→5 优先级排序**（②去掉静默跳过 → ①NULL兜底 → ④文案补齐 → ③batch_operations → ⑤收尾），
要求**每项改完即 commit**，别攒到最后。

### ③ 提交纪律要点（写进派单）

- @backend 工作区 **31 文件未提交**；我刚提交 `3d097b16`（`scripts/p1a_stage_gate.py`，我的地盘）
- **禁 `git add -A`** → 只 add `backend/` 下文件
- ⚠️ **`backend/tests/` 是 @qa 的地盘** → @backend **不得 add**（`test_qa_r2_batch_publish_status.py` 有 @qa 未提交改动）

### 踩坑第 29 条

⭐⭐⭐ **「回执说已完成」与「实跑 grep 结果」冲突时，以实跑为准；但要区分「还没做」与「做了一半」**。

- @frontend 报「P0 全部完成」→ 实跑 **206 passed**（他报 202）→ **结论成立**，差异只是计数口径
- @backend 报「8 张单在推进」→ 实跑 grep **关键漏洞一条未修** → 但他**确实在动**（文件有改动）
- 判据：**回执是自报，实跑是事实**；但发现不符时**先查是不是「还没开始」还是「做了一半」** ——
  后者要换的是**顺序与优先级**，不是重开一轮

---

## 三十一、@architect 二次「产出已完成文档」—— 实跑确认：285 行初版早已入库，且已被两次补强

### ① 实跑核查

```
$ git rev-list --count 743abdf8..HEAD   →  44          ← 他又落后 44 个 commit
$ wc -l docs/design/architecture-pricing-p1.md  →  509
$ git status --porcelain -- docs/design/architecture-pricing-p1.md  →  (空)  ← 工作区干净
$ git log --oneline -5 -- docs/design/architecture-pricing-p1.md
  26106290  错误文案终审裁定（补充三档文案 + FEATURE_NAMES_CN 定稿 + 403/429 统一）
  cee153e2  补强（feature 名=publish、禁 org_id=None、建索引、迁移 PRAGMA 修正）
  da5fc44b  P1 架构权威文档（285 行初版 = 他这次做的那个）
```
→ **他这次的「产出」= `da5fc44b`（早已入库）** → 工作区干净 → **没有覆盖、没有破坏** ✅
→ 内容已被**两次补强**，比他的初版**更完备** ✅

### ② ✅ 上一单（19→20 条 + 补决策 16）**已完成入库**

`architecture-pricing-p0.md:694` 现为「**20 条**，含 … 15/**16**」✅ **确认通过**。

### ③ ⭐ 他的回执里**一处过时自述**（文档对，认知旧）

他写 `website_audit` = 「只透出不拦截（P0 结论）」→ 实际文档 §3.2 已写 **P1b（频次型）**，
关键词同 P1b（与 @pm 决策 16 一致）✅ → **文档不用改，改认知**。
他写「`resource_quota.py` 尚未创建」→ 实际已存在（17744 字节，@backend 09:46 写，未入库）
→ 文档按「新增正交子系统」表述**无问题** ✅

### ④ 判据：**回执说「我做了 X」时，先查 X 是否已是 HEAD 的一部分**

- 两次连续出现：@backend 报「方案 v3.1」实为旧基线；@architect 报「P1 架构设计单完成」实为旧基线
- 共同症状：**回执里的 `git log --oneline -1` 停在 3 天前的 commit**
- ⚠️ 他们**没有造成破坏**（工作区干净、只读核对为主）→ 但**会浪费一整个工作回合**
- 处置：**不重开一轮**，只发「基线 + 只读复核」单 → 让他把回合用在**核对**而非**重做**

### 踩坑第 30 条

⭐⭐⭐ **代理回执里的 `git log --oneline -1` 是最可靠的「过期信号」**。

- 比「他说完成了什么」更早暴露问题的，是**他报的那个 commit 是不是当前的 HEAD**
- 本轮 @backend 报 `28625d95`、@architect 报 `743abdf8` → 都差 40+ commit
- 判据：**看到回执里的 HEAD，先跑 `git rev-list --count <他的HEAD>..HEAD`**；
  >0 → 他的认知滞后 → 派单第一句就纠正基线，**并把任务从「做」改成「核对」**

---

## 三十二、新增契约检查 [16]：多篇发布入口传真实篇数（正向断言，堵 [15] 的负向盲区）

### ① 动机（踩坑 25 的直接补救）

[15] 只做**负向检查**（禁 `len(platforms)`）+ 只看 `resource_quota.py`
→ **分辨不出「下移到 checker」与「直接删掉判定」**
→ 本轮补一条**配对的正向断言**：确认每个「一次会发多篇」的入口**确实**把篇数传下去了。

### ② ⭐ 口径澄清（实跑确认，勿混淆）

| 入口 | 语义 | 消耗篇数 | delta 应为 |
|---|---|---|---|
| `publishing.py`（单篇/批量发布路由） | **单篇内容发多平台** | 1 | `1` ✅ 正确 |
| `batch_publish.py` | **单篇内容发多平台** | 1 | `1` ✅ 正确 |
| `batch_operations.py` `publish_items(ids, platforms)` | **多篇 × 多平台** | `len(ids)` | `len(ids)` ⚠️ |
| `workflow_engine.py` | **多篇** | 篇数 | 真实篇数 ⚠️ |

→ 之前我一度怀疑 `batch_publish.py` 的 `delta=1` 错误，**实跑后确认是对的**（它只发 1 篇）。
→ 真正缺 delta 的是 `batch_operations.py` 与 `workflow_engine.py`。

### ③ [16] 实跑结果：抓到**两个零预检绕过口**

```
❌ [16] 多篇发布入口传真实篇数（delta≠1）+ 有预检
  backend/routers/batch_operations.py: 完全没有额度预检调用 → 多篇发布不受额度约束
  backend/services/workflow_engine.py: 完全没有额度预检调用 → 多篇发布不受额度约束
```

`batch_operations.py` 的实跑细节（`publish_items`）：
- 对 `ids × platforms` **笛卡尔积**写 `PublishRecord`（`status="pending"`）→ 真发篇数 = `len(ids)`
- **零鉴权**（路由签名无 `Depends(get_current_user)`）
- **不落 `organization_id`**
- **无额度预检** → `len(ids)=100` 也不拦
- **只写 `pending`，不真发布**
- `delete_items_by_type`(`:151`) **无 ownership** → 可删任意用户的 `PublishRecord`
  → **计数被清零 = 直接绕过付费额度**（比不拦截更糟）

### ④ 反向验证 2/2

| 场景 | 期望 | 结果 |
|---|---|---|
| 零预检（当前实况） | 报「完全没有额度预检调用」 | ✅ |
| 注入 `delta=1` | 报「delta 恒为 1 → 一次发多篇却只扣 1 篇额度」 | ✅ |
| 还原校验 | `diff` 一致 | ✅ |

⚠️ 还原时特别核对了 `@backend` 对 `workflow_engine.py` 的未提交改动（加 `organization_id`）→ **未被污染** ✅

### ⑤ 门禁现状：15 → **16 项**

新增 [16] 后**如实报红**（当前实况就是红的）→ 这是**设计如此**：
→ 门禁必须**先红**证明它能抓违规，@backend 修完才转绿
→ ⚠️ 忌：为了让门禁好看而放宽检查项（那就是「改断言换绿」）

### 踩坑第 31 条

⭐⭐⭐ **门禁的「负向检查」必须配一条「正向断言」**。

- [15] 禁「用平台数判单批上限」+ 要求 checker 里有 `delta > MAX_BATCH_SIZE`
  → 判定若被**整个删掉**，[15] 仍绿
- [16] 反过来问「**该有的东西在不在**」→ 删了就没有 → 红
- 判据：**每加一条负向检查，就问一句「如果实现把这功能删了，这项会红吗？」**
  → 不会 → 说明缺一条正向断言
- 同源于踩坑 25/35（门禁的共同盲区是「存在性」而非「正确性」）

### 踩坑第 32 条

⭐⭐⭐ **「delta=1」不必然是 bug —— 要先确认入口语义是「单篇」还是「多篇」**。

- 我一度判 `batch_publish.py` 的 `delta=1` 错误 → 实跑发现它**只发 1 篇** → 判定正确
- 判据：**先问「这个入口一次消费几篇」，再判 delta 对错**
  → 单篇内容发 N 个平台 = **1 篇**（不是 N 篇）
  → 多篇内容 × N 个平台 = **M 篇**（不是 M×N 篇，按篇数去重口径）

---

## 三十三、@frontend P0 回执实跑复核：**内容全对，结论错一笔** + 陈旧构建产物定位

### ① 成立的部分（实跑确认）

| 复核项 | 结果 |
|---|---|
| `69b0b2bd` / `52383a6f` / `b956298c` 在 HEAD | ✅ 全部 `merge-base --is-ancestor` 通过 |
| `npx vite build` | ✅ **BUILD_EXIT=0**，零 error 零 warning |
| `npx vitest run` | ✅ 19 files / **206 passed** / 3 skipped（他报 203 → 计数口径差异，以实跑为准） |
| `OrganizationSwitcher` 本地映射 | ✅ grep 0 命中 |
| `frontend/src/components` 源码 | ✅ 零本地映射 |

→ **P0 源码改造确认通过** ✅

### ② ❌ 他的结论「下一个人 build 不会冒出额外 diff」**被实跑证伪**

我按他 06:45 的做法清缓存重跑 build：
```bash
cd frontend && rm -rf node_modules/.vite && npx vite build
→ git status -- frontend/  →  M frontend/components.d.ts
```
→ **确实冒出新 diff**（-20 扁平短别名 + `PageHeader` 改指顶层）

### ③ ⭐ 根因：`components.d.ts` 是**被跟踪的自动生成产物**，HEAD 里存的是**陈旧版本**

`frontend/vite.config.mjs:59-66`：
```js
Components({ resolvers:[ElementPlusResolver()], dts: true,
  exclude:[/[/\\]components[/\\]RichTextEditor[/\\].*/],
  directoryAsNamespace: true,   ← 现配置：组件名 = 目录路径拼接
  collapseSamePrefixes: true })
```
→ 现配置只生成 `ChartsBarChart` / `BatchOperationsBatchActionBar` 这类**带目录前缀**的名字
→ HEAD 里的产物**仍保留 `BarChart` / `BatchActionBar` / `ConfigForm` 等扁平短别名**
  → 那是**加 `directoryAsNamespace` 之前**的配置生成的 → **配置改了，产物没重新生成并提交**
→ `.gitignore` **没有**排除 `components.d.ts` → 它被跟踪 → 任何人 build 都会看到脏 diff

**他说的「PageHeader 变更已在 743abdf8 或更早收口（HEAD 版本已含）」不成立**：
```
$ git ls-tree HEAD frontend/src/components/APIConfigNew/components/PageHeader.vue
  100644 blob 12aba7718...   ← HEAD 仍指向 APIConfigNew 下的
顶层 frontend/src/components/PageHeader.vue 与之并存（7e549436 引入）
→ collapseSamePrefixes 选了顶层那个 → 故 diff 出现指向变更
```

→ **结论**：他描述的 diff **内容全对**，但**「下一个人不会再冒出」是错的** —— 存量就是陈旧产物。
→ 处置：@frontend 补一笔「重新生成 + 提交」，验收 = **再 build 一次 `git status -- frontend/` 全空**。

### ④ 附带实跑发现

`ShortcutsHelp` / `BatchActionBar` / `BatchConfirmDialog` 源码引用次数 **0**（其余 2~10 次）
→ 新产物会移除它们 → **正确行为**（未被使用的组件不该登记）
→ 已要求 @frontend 先 grep 确认「真无引用」—— 若有引用却未登记则是真 bug，报我，不自行改源码

### ⑤ 认可他对「挂载级渲染测试」的判断

element-plus 按需组件的 style/css 在 vitest ESM 下的问题（历史已知）
→ **不要求补挂载级测试** ✅ 源码断言是可接受替代 ✅
→ 最终验收时**由我在浏览器人工确认** dropdown 内旧 id 显示中文名 —— **不用他做**

### 踩坑第 33 条

⭐⭐⭐ **回执的「内容」与「结论」可信度不同 —— 内容可实测，结论常是推测**。

- 他列的 diff 内容（-20 短别名、PageHeader 改顶层）→ **实测完全一致** ✅
- 但「下一个人 build 不会冒出额外 diff」是**他的推测**（他想表达「我已经收干净了」）→ **被实跑证伪** ❌
- 判据：**复核代理回执时，把「事实陈述」与「结论/保证」分开对待**
  - 事实陈述 → 逐条实测
  - 结论/保证（「不会…」「已经…」「以后…」）→ **必须自己复现那个动作**（如自己 build 一次）
- 同源于踩坑 29（回执是自报，实跑是事实）—— 本条更细：**连自报的事实也要复现，连自报的保证更必须复现**

### 踩坑第 34 条

⭐⭐⭐ **被跟踪的自动生成产物 = 定时炸弹**。

- `components.d.ts`（unplugin-vue-components 生成）被 git 跟踪
- 生成它的**配置**改了（加 `directoryAsNamespace`），**产物**没重新生成 → HEAD 里是陈旧版
- 后果：每个 build 的人都会看到脏 diff → 容易误判为「谁改了源码」→ 引发无谓的排查与互相指责
- 判据：**凡是被跟踪的自动生成产物，要么每次构建都重新生成并提交，要么干脆 gitignore 掉**
  → 当前项目选了「跟踪」，那就必须保证「配置变更」与「产物重生成」**同一次提交**
- 通用信号：**「我 build 一下没产生 diff」这种保证，只有在你自己的环境成立**
  → 必须换一个干净环境复现（本轮我就是这么证伪的）

---

## 三十四、@qa `b7d04a55` 复核 + 全量 3 连跑 1118 ✅ + 随机红根因仍未修（第三张催办单）

### ① @qa `b7d04a55` 复核：断言**加强**非削弱 ✅ 合规

```
test_publish_batch_over_50_rejected:
  旧：走 check_resource_quota 间接路径，只断言 limit == -1
  新：直调 check_publish_quota(db_manager, org_id, "agency", None, 51) 契约形态
      + assert allowed is False
      + assert reason == "BATCH_TOO_LARGE"   ← 加强
      + assert usage == 0                   ← 加强
      + 位置传参，不依赖参数名漂移
```
→ **未走「改断言换绿」红线** ✅（踩坑 29 的分界：加强 ✅ / 削弱 ❌）

### ② 全量 3 次连跑：**1118 passed / 34 skipped / 2 xfailed** ×3 ✅（较上轮 1114 +4 = @qa 新增断言）

### ③ ⭐ 但**随机红根因原封不动** —— 3 次全绿是**运气**

```python
:53  def _next_org_id():
:54      return int(datetime.datetime.now().timestamp() * 1000) % 1000000   ← 未动
:67  def _insert_organization(org_id, plan):
:69      "INSERT OR IGNORE INTO organizations (id, name, plan) ..."          ← 未动
```
→ 根因是**概率性碰撞**（同毫秒必撞 + 约 1000 秒回绕 + `OR IGNORE` 沿用旧 plan）
→ 单文件 6/6 绿 + 全量 3/3 绿 **不能证明修好** —— 只是这几次没撞上
→ 派单 @qa 修 A/B/C/D 四处（独占段单调计数器 + 真幂等 upsert + 其他 `OR IGNORE` 确认 + teardown 自证）
→ **硬指标：连跑 5 次全量 0 failed** + `grep timestamp()` 0 命中 + 独占段无冲突

### ④ @backend **第三张催办单**：策略从「5 项并行」改为「一次一项」

实跑证据（11:01）：
```
①COALESCE(content_id)          → 0  ❌
②if user_id is not None        → 1  ❌（静默跳过仍在）
③batch_operations.py 未提交    → 0 行 ❌（mtime 昨晚 23:46）
④文案三档关键词                → 0  ❌
⑤workflow_engine 预检          → 0  ❌
mtime: resource_quota 09:46 / batch_publish_service 09:03 / batch_operations 23:46
```
→ **5 项一条未改，mtime 停滞 1~2 小时**
→ **策略变更**：前两轮派单列 5 项让他按序改 → 他**并行摊开，每项只动开头** → 本轮切成
  **一个个 3~5 行小补丁，一次只做一个，做完立即 commit，我再发下一个**
→ 本单只发**任务 1**（`batch_publish_service.py` 去掉 `if user_id is not None` 静默跳过 + 禁传 `org_id=None`）
→ 明确禁他碰 `workflow_engine.py`（`M` 状态，他自己在改）直到下一张单

### 踩坑第 35 条

⭐⭐⭐ **「连跑 N 次全绿」≠「随机红修好了」** —— 概率性缺陷必须**消除概率**，不能靠「多跑几次没撞上」下结论。

- 随机红的本质 = **缺陷必现，概率触发**
- 连跑 3 次全绿只说明「这 3 次没触发」→ 若触发概率是 1/3，你可能连跑 3 次全绿再连跑 1 次就红
- 判据：**根因是概率性时，必须消除概率本身**（独占 id + 幂等写入），而不是**增加采样次数**
- 判别信号：看到「连跑 N 次都绿」这个结论时，**先问「缺陷是确定性的还是概率性的」**
  - 确定性 → 连跑 N 次绿 = 真修好 ✅
  - 概率性 → 连跑 N 次绿 = **没证据** ❌（本轮就是）

### 踩坑第 36 条

⭐⭐ **对「停滞型执行方」要缩任务粒度，而不是加催办次数**。

- 派单 1（列 5 项）→ 无动
- 派单 2（列 5 项 + 强调）→ 无动（mtime 停滞 1~2h）
- 派单 3（**只给 1 个 3~5 行补丁**）→ ✅ 这是有效剂量
- 规律：**执行方停滞时，问题往往不在「他不想做」而在「任务单太大导致并行摊开、每项都只做了开头」**
  → 正确处方：**缩小任务单 + 要求做完即 commit + 我逐个发**
  → 错误处方：**再催一次、加重语气、列更多项**（本轮前两次派单就犯了这个错）

---

## 三十五、⭐⭐「硬编码数字骗人」同型问题**第二例**（契约脚本「17 个用例」→ 实际 14）+ 测量方法踩坑

### ① 发现

跑门禁时看到脚本末尾提示：
```
这些差异会让 QA 的 17 个用例 fail 或整文件 skip。
下一步：pytest .../test_p1a_resource_quota.py（应显示 collected 17 items）
```
实跑 `--collect-only` → **14 tests collected** → **硬编码 17 是错的**。

三处位置：
| 位置 | 原文 |
|---|---|
| `c01_module_path` 失败提示 | `当前 {name} → QA 整文件 skip，17 个用例不会执行` |
| failures 汇总 | `这些差异会让 QA 的 17 个用例 fail 或整文件 skip。` |
| 成功路径 | `应显示 collected 17 items` |

→ 与我上一轮修的 `stage_gate` 硬编码「11/11」**完全同型**（契约项数/用例数一变，硬编码就骗人）

### ② 修法：AST 动态统计

新增 `count_qa_cases()` → `ast.parse` 后统计 `test_` 开头的 `FunctionDef`/`AsyncFunctionDef`（**含类内方法**）→ 三处提示语改动态；取不到（文件缺失/语法错）回落为「全部用例」，**不猜数字**。

**反向验证 2/2**：
| 场景 | 期望 | 实跑 |
|---|---|---|
| ① 正常 | 14 | ✅ 「14 个用例」 |
| ② 注入 `test_zzz_injected_case` | 15 | ✅ 「15 个用例」 |
| 还原 | 14 + 工作区干净 | ✅ `git diff` 空（@qa 文件未被污染）|

提交 `4f5fa2e8`（只动 `scripts/p1a_contract_check.py`，+26/-3）

### ③ 全仓复查：已无其他硬编码项数 ✅
```
scripts/p1a_stage_gate.py:105   ← 注释（已是动态解析）
scripts/p1a_contract_check.py:45 ← 注释（举例说明）
```
`grep -rnE "[0-9]+ (个用例|items|项符合)" scripts/` → 无残留

### ④ ⚠️ 顺带纠正一个**我自己的测量错误**

我一度以为契约脚本「报红却 `EXIT=0`」是 bug（CI 不会拦）→ 实测：
```
$ python scripts/p1a_contract_check.py > /dev/null 2>&1; echo $?   →  1   ✅ 正确
```
真相：我之前写成 `... | tail -6; echo "EXIT=$?"` → `$?` 取的是 **tail 的退出码**，**不是脚本的**。
→ **脚本行为正确，是我量错了**。

### 踩坑第 37 条

⭐⭐⭐ **凡是用管道接命令再取 `$?`，量的都是最后一个命令的退出码，不是被测命令的**。

```bash
cmd | tail -6; echo "EXIT=$?"     # ❌ $? = tail 的退出码（通常 0）
cmd > /dev/null 2>&1; echo "EXIT=$?"  # ✅ $? = cmd 的退出码
```
→ 判据：**要测退出码，就别接管道**；要同时看输出，**分开两次跑**，或用 `${PIPESTATUS[0]}`。
→ 本轮差点把「脚本正常」误判成「CI 拦不住」并去改一个没坏的脚本 —— **测量方法的错误比被测对象的错误更隐蔽**（它会让你去改无辜代码）。

### 踩坑第 38 条

⭐⭐⭐ **「硬编码数字」是门禁脚本里最普遍的一类骗人点** —— 要**逐个数字**审，不能只审你记得的那几个。

- 我上一轮修了 `stage_gate` 的「11/11」
- 本轮在 `p1a_contract_check.py` 又抓到 3 处「17」
- 规律：**只要「N」是「会变的量」（项数、用例数、文件数、断言数），它就该是动态的**
- 审法：`grep -rnE "[0-9]+ (个|项|条|items|passed)" scripts/` 逐个判断「这个 N 变不变」

---

## 三十六、⭐⭐⭐ @backend 的 P1a 实现**全部未入库**（`??` 未跟踪）→ 记忆里的「已入库」是**错的**

### ① 实跑发现

```
$ git status --porcelain | grep "^??"
?? backend/alembic/versions/2026_10_27_p1a_publish_org_id.py   ← 迁移！
?? backend/services/resource_quota.py                          ← 核心实现！
?? backend/services/resource_quota_service.py
?? workspace/pricing/.pytest_results.xml
?? workspace/pricing/P1a-checker-契约面.md
?? workspace/pricing/backend-fix-verification.md
```
→ **@backend 的 P1a 核心产出（资源额度服务 + 迁移）一次都没提交**（`git log -- backend/services/` 近 20 条**无他的提交**）

### ② ⭐ 我此前记忆里的「迁移已入库 ✅」是**错的**

我在前几轮记过「迁移 PG 兼容 + 索引 ✅ 已生效」→ 实跑 `git ls-files backend/alembic/versions/` **不含** `2026_10_27_p1a_publish_org_id.py`
→ **我犯的错**：`git status --porcelain -- <file>` 返回空，我就判定「已入库」
→ **但 `??`（未跟踪）和空输出在肉眼扫过时容易混淆** → 必须用 `git ls-files <path>` 判定「是否已入库」
→ 更正：迁移是**未入库**状态（`??`）

### ③ 已修改文件规模（`git diff --stat -- backend/`）
```
14 files changed, 369 insertions(+), 42 deletions(-)
```
→ 主仓 14 个文件在途未提交，**这是本轮最大的单点风险**

### ④ @backend `batch_operations.py` 11:15 的新改动：方向对，但有 5 个问题

**做对的**：
- ✅ 加了 `check_and_raise(..., delta=len(ids))` → 能过契约 [16]（`delta` 口径正确：一篇发多平台只计 1 篇 → 消耗 `len(ids)` 篇）
- ✅ 写库补了 `organization_id`

**5 个问题**：
| # | 问题 | 严重度 |
|---|---|---|
| 1 | `org_id=None` —— 架构明文禁传；实际会退回「按 user 计数」 | 🔴 严重 |
| 2 | `user_id=int(options.get("user_id", 0))` —— **从请求体取身份**，默认 `0` 假用户，可冒充 | 🔴 严重 |
| 3 | 该路由仍**零鉴权** —— `ids` 无 ownership 校验，可发别人的内容 | 🔴 严重 |
| 4 | `delete_items_by_type` 仍**无 ownership** → 可删**任意用户** PublishRecord → **计数清零 = 白嫖** | 🔴 最严重 |
| 5 | 函数体内 import + 循环内重复查 SQL（N 次查询） | 🟡 低 |

→ 已发纠正单，要求**先别 commit**，按 5 步改：解析真实身份 → ownership 校验 → 用真实 `org_id` 预检 → `delete_items_by_type` 加归属限定 → 查库提到循环外
→ **关键提醒**：「过 [16] ≠ 安全」—— [16] 只查「有没有预检 + delta 对不对」，**查不出 `org_id=None` 和「无鉴权」**

### 踩坑第 39 条

⭐⭐⭐ **判定「某文件是否已入库」必须用 `git ls-files`，不能用 `git status --porcelain` 的「空输出」代替**。

| 判据 | 含义 | 可靠性 |
|---|---|---|
| `git ls-files <path>` **有输出** | 已入库（被跟踪） | ✅ 唯一可靠 |
| `git status --porcelain -- <path>` **空** | 工作区与索引一致 —— **可能已入库，也可能从未入库** | ❌ 有歧义 |
| `git status --porcelain -- <path>` = `??` | **未跟踪**（从未入库） | ✅ 明确 |

→ 危害：`??` 行在长列表里极易被漏看 → 我据此**误记「迁移已入库」**，进而**误判风险已消除**
→ 判据：**凡是要断言「某文件已在版本控制里」，一律 `git ls-files` 核对**；`git status` 只用来回答「工作区有没有未提交改动」

### 踩坑第 40 条

⭐⭐⭐ **「门禁过了」不等于「实现安全」—— 门禁的检查维度是有限的**。

- 契约 [16] 查的是：多篇入口**有没有预检** + **delta 对不对**
- 它**查不出**：`org_id=None` / 身份从请求体取 / 无鉴权 / 无 ownership
- 判据：**每次新增门禁项时，明确写下「这一项能抓什么、抓不到什么」**
  → 写进脚本注释（本轮 [16] 已写）→ **执行方才知道不能拿「[16] 过了」当收工标准**
→ 同源于踩坑 31（负向检查可被「删除功能」骗绿）—— 本条更上：**正向通过也可能是假绿**

## 三十七、⭐⭐⭐ 把「随机红」从**概率赌注**变成**可机械验收的门禁** —— 第 5 道检查 `qa_test_hygiene_check.py`

### 背景：为什么必须机械化

P1a 出现过的现象：全量 `pytest` **连跑 3 次**，前两次 1118 passed，**第 3 次随机红 1 个**。

| 常规应对 | 为什么无效 |
|---|---|
| 「再跑一次看看」 | 概率性缺陷有 p 的绿率，跑一次得到的是运气不是证据 |
| 「连跑 5 次全绿就认为修好了」 | 若单次绿率 p=0.9，5 次全绿概率 0.59 —— **对概率性缺陷零证据**（踩坑 35） |
| 「让 QA 多跑几次」 | 同上，且把成本转嫁给执行方 |

根因**不在业务代码**，而在**测试种子数据**：

```python
def _next_org_id():
    return int(datetime.datetime.now().timestamp() * 1000) % 1000000   # ① 同毫秒必撞 + 约 1000 秒回绕
INSERT OR IGNORE INTO organizations (id, name, plan) VALUES (?, ?, ?)  # ② id 撞车时 plan 不被改写 → 静默沿用上次的行
assert limit == -1, "agency 月度总量不限"                               # ③ plan 被沿用成 pro → limit=100 → 红
```

这类缺陷的**特征是「不改变退出码逻辑，只让结果与执行时刻/顺序相关」** → 任何「跑一遍看结果」的验收方式都拿不到确定性证据 → **只能靠机械检测**。

### 新增：`scripts/qa_test_hygiene_check.py`（`b5095d3b`）

扫 `backend/tests/` 全量，四类检查：

| # | 检查 | 抓什么 |
|---|---|---|
| [1] | 不得用时间戳当种子 id | AST 定位「函数名含 id + 函数体含 `timestamp()`」，显式 `itertools.count` 豁免 |
| [2] | 种子 id 段不得跨文件冲突 | 收集 9 位以上高段常量比对 |
| [3] | 出现 `INSERT OR IGNORE` 必须声明独占 id 段 | 静默沿用旧行（随机红根因） |
| [4] | 不得在 `sys.path.insert` 里硬编码主仓绝对路径 | 会把主仓代码解析到 worktree 之外 |

**首跑结果（3 条红，全是真问题）**：
```
❌ [1] backend/tests/unit/test_p1a_resource_quota.py:53 函数 `_next_org_id` 用时间戳生成 id
❌ [3] backend/tests/unit/test_p1a_resource_quota.py 使用 INSERT OR IGNORE 但未声明独占 id 段
❌ [3] backend/tests/unit/test_p1a_publish_consistency.py 使用 INSERT OR IGNORE 但未声明独占 id 段
```

### ⭐ 反向验证 4/4（这是本节的重点）

| 场景 | 期望 | 实跑 |
|---|---|---|
| 首跑 | 抓到真实根因 `_next_org_id` | ✅ 精确报 `test_p1a_resource_quota.py:53` |
| 注入真实 `sys.path.insert(0, 主仓路径)` | 报红 | ✅ 精确报 `test_qa_r4_sql_portability.py` |
| 注入**注释里**的示例代码 | **不报** | ✅ 0 命中 |
| 给**检测器文件**加一处真执行的 `INSERT OR IGNORE` | 报红 | ✅ 报 `test_qa_r4_sql_portability.py` |

还原后 `git diff` 空 ✅（未污染 @qa 的测试文件）。

### ⭐⭐ 判据迭代：脚本自身的**三处误报**（比「能抓到」更重要）

写完第一版后首跑报出 3 条，逐条核实发现**全是误报** —— 我自己的判据有缺陷：

| 检查 | 第一版判据 | 为什么错 | 修正后 |
|---|---|---|---|
| [1] | 「函数体内必须出现 id 变量名」 | `_next_org_id` 的**函数体里根本没有 `org_id` 字面量**（只有函数名含）→ **漏掉真正的根因** | 「函数名含 id」**或**「体内含 id 变量名」，命中即算 |
| [4] | 「同一行含主仓路径且含 `sys.path`」 | 误报 ① `conftest.py` 里**为检测而定义**的路径常量 ② **注释里**的教学示例 | 跳过注释行 + 要求 `sys.path.insert(` **调用同行** |
| [3] | 「文件里出现 `INSERT OR IGNORE` 字面量」 | 误报 `test_qa_r4_sql_portability.py` —— 它**本身就是禁止该写法的检测器**，字面量在 `re.compile` 正则里 | 新增 `_is_detector_file()`：**AST 区分**「作为 `execute_*` 实参」与「仅作正则模式」 |

→ 这三条本身就是**踩坑 41** 的实例：**检测器本身也会有盲区和误报，检测器的第一次输出必须逐条人工核实**。

### 接入阶段门禁（`8ba47c83`）

`p1a_stage_gate.py` 新增第 5 道 `gate_test_hygiene()`，文件头说明改为「五道检查」。实跑：

```
  ❌  契约符合度        1/16 项不符（[16] 多篇发布入口无预检）
  ✅  定价事实源审计
  ✅  架构文档口径
  ❌  测试卫生          3 项卫生问题
  ⏭  P0 基线（--fast 已跳过）
❌ 门禁未通过（2/5 项失败）     ← 失败项数动态解析，未硬编码
```

→ 效果：**@backend / @qa 一提交，门禁立刻机械判定**，不再依赖「谁跑了几遍」。

### 顺带核实：`1ee12d24`（@backend 越界改 `backend/tests/`）

@backend 提交 `1ee12d24`，改了 @qa 地盘的 `backend/tests/unit/test_p1a_resource_quota.py`（+3/-3）。核实：

- 改动**仅 docstring**：删除「统一入口对 limit==0 短路的阻塞说明」旧描述 → 标注 4 元组契约形态
- **断言未动**（`allowed0 is True` / `limit==0` / `current0==0` / `allowed1 is False`）→ **未踩「改断言换绿」红线** ✅
- docstring 声称「@backend 已修复统一入口短路」→ 实跑 `check_resource_quota` 核实：`:410-424` 确实**直接委派** `check_seat_quota`（无 `limit==0` 短路分支）→ **说法成立** ✅

→ 判定：**内容合规**（docstring 同步真实实现 + 注释指向正确），但**归属越界**（`backend/tests/` 属 @qa）→ 已记录，归因是「实现方顺手同步了测试文档」。

### 同时新发现两处 @backend 待修（并入其修复单）

| 位置 | 问题 |
|---|---|
| `resource_quota.py:406-407` | `if org_id is None: org_id = get_user_org_id(db, user_id)` → **静默降级为按 user 计数**（架构 P1 §3.3 明文禁传 `org_id=None`；踩坑 ⑧） |
| `resource_quota.py:422` | 未知 feature → `logger.warning` + **直接放行**（`return True, 0, -1, None`）→ 拼错 feature 名会**静默放行所有配额检查** |

### 踩坑第 41 条

⭐⭐⭐ **检测器（门禁脚本）自身也会有盲区和误报；它的第一次输出必须逐条人工核实**。

- 我写 `qa_test_hygiene_check.py` 时，判据是**照着已知案例反推**的 → 结果 [1] **漏掉真正的根因**（`[1]` 判据过严，`_next_org_id` 函数体里没有 `org_id` 字面量）
- 同时 [3][4] 各产生 1 条**误报**（把「检测器文件」和「为检测而写的常量/注释」当成缺陷）
- 修复后必须**逐条反向验证**：注入真缺陷 → 应红；注入**注释/正则/检测器** → 应绿

→ 推论：**「门禁报红」不等于「代码有缺陷」，「门禁不报」也不等于「代码没问题」** —— 第一次跑门禁必须把每一条红项**人工核实一遍**，确认是真缺陷后才发给执行方。
→ 同源于踩坑 31/40 的延伸：**任何自动化判据都需要「假阳/假阴」双向验证**，而不是「跑通了就算」。

### 踩坑第 42 条

⭐⭐⭐ **概率性缺陷的验收必须靠「机械检测」，不能靠「多跑几次」**。

| 方式 | 证据强度 |
|---|---|
| 跑 1 次看绿 | 0（p 的一次采样） |
| 连跑 5 次全绿 | p⁵ —— p=0.9 时只有 0.59，**比单次还弱** |
| 机械检测根因（时间戳 id / 静默沿用 / id 段冲突） | 确定 ✅ |

→ 判据：**当缺陷的「绿」依赖于执行时刻/顺序时，任何基于「跑出来是绿的」的验收都无效** → 必须把「不变量」写进检测脚本（如「种子 id 不得来自时间戳」）。
→ 判据二：**检测脚本的输入是「代码模式」而不是「运行结果」** —— 所以它不会漏掉「这次没撞上」的漏检。
→ 同源于踩坑 35（连跑 N 次全绿对概率性缺陷零证据）—— 本条给出**正解**：不是「跑更多次」，而是「**改判据、让缺陷不可能发生**」。

## 三十八、⭐⭐ @architect / @pm 双回执复核：**两份都是「旧基线重做已落盘的活」** + 一条**归属链口径不一致**新发现

### 一、@architect 回执复核

| 主张 | 实跑 | 判定 |
|---|---|---|
| HEAD = `658d3254` | `git merge-base --is-ancestor 658d3254 HEAD` → **是祖先** | ⚠️ 旧基线（落后 9+ commit） |
| 文档 `?? docs/design/architecture-pricing-p1.md`（未提交） | `git ls-files` → **已入库**；`git status --porcelain -- docs/design/` → **空** | ❌ 不成立 |
| 文档 426 行 | `wc -l` → **509 行** | ❌ 是旧版本 |
| §3.2 映射表 7 行 / §7 拦截点清单 | 逐条核对与现文档一致 | ✅ 内容无误 |

→ 结论：**旧版本（426 行）已被补强版（509 行）覆盖，他基于旧基线重做**；工作区干净 → **无覆盖、无冲突、无破坏** ✅（同 §三十一/三十二的前两次模式，第三次）。
→ 他的**新发现成立** ✅：实跑确认 `backend/models/db_models.py:46` `User.organization_id = Column(Integer, nullable=True)` 确实存在 → 「`user_id → users.organization_id` 回填首选」的方向**技术上可行**（但见下方第三节的口径问题）。

### 二、@pm 回执复核

| 主张 | 实跑 | 判定 |
|---|---|---|
| `PM-决策记录.md` 261 行、**未 commit** | `git ls-files` → **已入库**；265 行；工作区干净 | ❌「未 commit」不成立（他报的是旧基线） |
| `requirement-agent-p1-quota.md` 251 行、未 commit | **已入库**；253 行 | ❌ 同上 |
| 决策共 20 项（含决策 16） | `grep "^## 决策"` → 决策 1..16 + 8/8b/14/14b/14c/14d = **20 条** | ✅ 成立 |
| 裁决 1：关键词删除即释放 | 决策 16 结论 2 ✅ 逐字一致 | ✅ 已入库 |
| 裁决 2：`max_website_audit_per_month` 纳入 P1b 拦截 | 决策 16 结论 3 ✅ 逐字一致 | ✅ 已入库 |
| 四条理由（saved_keywords 只有 user_id、回填不可解、按用户计开口子、用户级语义） | 全部成立（见下方实测） | ✅ |

→ 结论：**PM 侧无待办，全部已入库**；两条裁决已落盘。

### 三、⭐⭐ 新发现：**`saved_keywords` 的「第二条归属链」不成立；且发布维度的回填口径与运行时口径不一致**

@pm 补充建议：「`saved_keywords` 还有 `project_id`，project→org 映射可作为第二条备选归属链（比 user 反查更可解）」。

**实跑核实 → 该建议不成立**：

| 核查 | 实跑结果 |
|---|---|
| `saved_keywords.project_id` 存在？ | ✅ `db_models.py:345` `project_id = Column(Integer, nullable=True, index=True)` |
| 有 `projects` 表吗？ | ❌ **全仓 `db_models.py` 40 个 `__tablename__` 中无 `projects`**；`grep -rn "projects" backend/models/` → 0 命中 |
| `project_id` 有外键约束吗？ | ❌ `Column(Integer, nullable=True, index=True)` —— **无 `ForeignKey`** |
| `project_id` 在代码里怎么用？ | `keyword_research_repository.py` 共 6 处，**全部只作筛选条件**（`filter(SavedKeyword.project_id == project_id)`），从不反查任何实体 |

→ 结论：`project_id` 是一个**悬空列**（无目标表、无外键、代码中只作筛选）→ **不存在 project→org 映射链** → 该建议**不可用**。
→ 但 PM 的**核心结论（关键词归 P1b、按组织计不可解）依然成立** —— 依据是「`saved_keywords` 无 org 列 + `project_id` 无映射表 + 按用户计开口子」三条，与 project_id 建议无关。

### 四、⭐⭐⭐ 更重要的发现：**发布维度的「回填口径」与「运行时口径」是两套**

这是 @architect 建议的回填链与运行时计数链**不一致**导致的真实风险：

| 环节 | 用的字段 | 位置 |
|---|---|---|
| **存量回填** | `publish_records.user_id → users.organization_id` | `2026_10_27_p1a_publish_org_id.py:34-40`（SQL 子查询） |
| **运行时计数** | `publish_records.organization_id`（回填后的列） | `resource_quota.py:262` `WHERE organization_id = ?` |
| **运行时解析组织** | **优先 `organization_members`**（`UniqueConstraint(org,user)` → 一个用户可在多组织） | `org_context.py:38-45` |

**`users.organization_id` 是弱引用**（实跑确认）：
- `organizations.py:212` 移除成员时 → `user.organization_id = None`
- `organizations.py:88/183` 加入/切换组织时 → `user.organization_id = org.id`（**覆盖旧值**）

→ 危害：**存量回填把历史发布记录归到「用户当前所在组织」**，而不是「发布当时所在组织」→
① 用户换过组织 → 历史发布被算到新组织头上（**新组织被冤枉超限**，老组织额度被虚低）
② 用户已离开组织 → `users.organization_id` 为 NULL → **回填为 NULL → 该发布不计入任何组织**（可白嫖）
③ 用户在多组织 → 运行时取 `organization_members` 的 `.first()`，回填取 `users.organization_id` → **同一用户两套归属**（口径自相矛盾）

→ 修复建议（已并入 @backend 单）：
- 回填改为 **`organization_members` 优先**（与 `org_context` 运行时口径一致），取该用户**唯一**的组织；多组织时按「取最早加入（`joined_at` 最小）`organization_members`」或「仍为 `users.organization_id` 的那个」并 **WARNING 记录歧义**，**不臆造**
- 仍回填不出（无任何成员关系）→ 保持 NULL + WARNING（沿用现有原则），**不得按 user 计**（决策 14 要求组织主体）

### 五、给 @backend 的追加修复项（并入其修复单）

| # | 位置 | 问题 | 期望 |
|---|---|---|---|
| A | `alembic/versions/2026_10_27_p1a_publish_org_id.py:34-40` | 回填用 `users.organization_id`（弱引用 + 与运行时口径不一致） | 改用 `organization_members` 优先 + 歧义 WARNING；仍 NULL 保持 NULL |
| B | `resource_quota.py:406-407` | `org_id=None` 静默降级为按 user 计数 | 架构 P1 §3.3 明文禁传 `org_id=None`；应**显式报错**而非静默降级 |
| C | `resource_quota.py:422` | 未知 feature → **直接放行** | 拼错 feature 名会静默放行所有配额检查 → 应**抛错**（架构 §3.3「未知 key 抛错」） |

### 踩坑第 43 条

⭐⭐⭐ **「迁移回填」是一次性的、不可重跑的决策 —— 它把「当前状态」写成了「历史事实」**。

- 回填 SQL 用 `users.organization_id`，运行时解析用 `organization_members` → **两套口径**
- 而 `users.organization_id` 是**弱引用**（离开置 None / 切换被覆盖）→ 回填结果 = 「用户**现在**在哪个组织」，不是「记录**当时**属于哪个组织」
- 判据：**凡是用「可变引用」做「一次性历史回填」，必须先问「这个引用在记录发生时是否等于目标归属」**
  → 若不等（弱引用 / 可变 / 可被覆盖 / 可被清空）→ 回填必然漂移
  → 正确做法：回填源必须是**不可变的关系事实**（成员关系表 + 时间戳），或**明写「这是近似归属」并留 WARNING 通道**
→ 同源于踩坑 29（`COUNT(DISTINCT x)` 忽略 NULL）—— 本条更上：**口径与数据一样要审，写入路径和回填路径必须同源**。

### 踩坑第 44 条

⭐⭐ **「补充建议」要逐条实跑核实，不能因为「主结论对」就整条接受**。

- @pm 的**主结论**（关键词归 P1b、按组织计不可解）✅ 成立
- @pm 的**补充建议**（`project_id` 可作第二条归属链）❌ **不成立** —— `project_id` 无目标表、无外键、代码中只作筛选条件
- 若不核实就采纳 → P1b 会去实现一条**不存在的映射链** → 返工

→ 判据：**回执里「结论」与「建议」是两种不同强度的断言** —— 结论要复核，建议更要复核（建议往往更具体、更容易错，因为它描述的是**尚未写的代码**）。
→ 同源于踩坑 47（回执的「结论」比「内容」更易出错）—— 本条补充：**「建议」的出错概率比「结论」更高**。

### 三十八·补：后续回执与提交核实（12:30–12:40）

| 角色 | 提交 | 核实结果 |
|---|---|---|
| @pm | `b7883b2c`（12:30） | ✅ **准确采纳**：决策 16 补「P1b 归属链 = `organization_members` 优先；`project_id` 悬空列作废；多组织歧义留 NULL + WARNING、不得按 user 计」+「审计显式字段」建议。断言语义/决策原文未动 |
| @qa | `8fdcfd08`（12:26） | ✅ 契约面订正已入库：`P1a-checker-契约面.md` §0 由「三方契约分歧」改为「契约与实现已一致」+ 运行时反射签名证据；`test_p1a_resource_quota.py` 仅 docstring（3 元组 → 4 元组、`publish_daily` → `publish`）→ **断言语义未动** ✅ |

**⚠️ 但 @qa 的随机红根因 3 条红项仍未修**（12:40 实跑 `qa_test_hygiene_check.py`）：`_next_org_id` 仍是毫秒时间戳（`:55`）、两处 `INSERT OR IGNORE` 未声明独占段。@qa 12:26–12:30 仍活跃（已提交契约面订正），根因单在处理中。

#### ⭐ 我自己的一处误数更正（记录纪律）

核查 `projects` 表是否存在时，我用 `grep "__tablename__" backend/models/db_models.py | head -40` → 得「40 个表」，据此写进 §三十八「40 个 `__tablename__` 中无 `projects`」。
@pm 在 `b7883b2c` 中写「59 个表 0 命中」—— **@pm 是对的**：完整计数 `grep -c` = **59**（我用了 `head -40` 截断）。
→ 结论不受影响（**无 `projects` 表**成立），但**记录中的数字已更正**为 59。
→ 教训（并入踩坑 45）：**计数类事实不要用 `head -N` 截断后当作总数** —— 要么 `grep -c`，要么不用管道截断；截断输出只有「有没有」的意义，没有「有多少」的意义。

#### 审计维度 `pricing.json` 现状核实（@pm 建议已满足，无需 @architect 改）

| 核查 | 结果 |
|---|---|
| `max_website_audit_per_month` 是否已在 `limits` 显式字段 | ✅ 4 档齐全（free=1 / pro=-1 / agency=-1 / enterprise=-1） |
| 是否已标注「定稿外推」 | ✅ `limit_conventions.note`：「审计维度（max_website_audit_per_month）free=1 / 其余 -1 为定稿外推，保留」 |
| `quota_features.by_plan.website_audit` | ✅ 已是显式字段（free=1 / 其余 -1） |
| `plans[]` 顶层是否有 `max_*` | ❌ 没有 —— 在 `plans[].limits` 子对象里（我的第一版核查脚本误以为在顶层） |

→ 结论：**@pm 的建议已全部满足**，`pricing.json` **本次无需改动** → 已告知 @pm 不要为此另开单。

### 踩坑第 45 条

⭐⭐ **计数类事实不要用 `head -N` 截断的输出当总数**。

- 我核查「是否有 `projects` 表」时顺手数了 `__tablename__`，用 `grep ... | head -40` → 得「40」→ 写进进展记录
- @pm 实测是 **59**（`grep -c`）→ **我的数字错**，@pm 对
- 危害：这类数字会进入**验收判据**（如「N 个表 0 命中」）→ 数字错会让后续读者无法复现，且可能掩盖真实问题

→ 判据：**「有没有」可以用截断输出；「有多少」必须用 `grep -c` / `wc -l` 等计数命令，或不用管道截断**
→ 推论：**同源于踩坑 42 的元规则 —— 任何「我数出来的数字」在写进文档前要用第二方式复核**，尤其当这个数字来自「我顺手数的」而不是「任务要求的」。

### 三十八·再补：⭐⭐⭐ 契约 [16] 转绿了 —— 但**转绿不等于修好**（踩坑 40 又一次印证）

12:40 复跑门禁：**契约符合度由 15/16 转绿为 16/16**（此前 [16] 红的两个多篇发布入口，现已加预检）。实跑核实**是真修，不是糊弄**：

| 文件 | 预检调用 | delta | 语义判断 |
|---|---|---|---|
| `backend/routers/batch_operations.py:242-249` | `check_and_raise(db_manager, feature="publish", ...)` | `delta=len(ids)` | ✅ 多篇 × 多平台 → 消耗 `len(ids)` 篇（**不是**笛卡尔积），口径正确 |
| `backend/services/workflow_engine.py:400-407` | `check_and_raise(...)` | `delta=1 if content else 0` | ✅ 内容去重后 1 篇发多平台计 1 篇，口径正确 |

**但纠正单里的 5 个问题，一个都没改**（实跑 `batch_operations.py:235-250`）：

```python
check_and_raise(
    db_manager,
    feature="publish",
    user_id=int(options.get("user_id", 0)) if isinstance(options, dict) else 0,  # ② 身份仍从请求体取，默认 0 = 假用户
    org_id=None,                                                            # ① 架构 P1 §3.3 明文禁传 org_id=None
    delta=len(ids),
)
```
- ③ 该文件 `Depends` **仅 import 了一次**（`from fastapi import APIRouter, HTTPException, Depends`）→ **零处使用** → 仍**无鉴权**
- ④ 循环内 `db.query(GeneratedContent).filter(...id == item_id)` → **无 ownership 校验** → 可发别人内容
- ⑤ 仍写 `status="pending"` 不真发布

#### ⭐⭐⭐ 复合放大效应：「预检真跑了，但按错误的主体计数」

`org_id=None` → `check_and_raise` → `check_resource_quota` → `resource_quota.py:406-407`：
```python
if org_id is None:
    org_id = get_user_org_id(db, user_id)   # 静默降级为按 user 计数
```
→ 预检**确实执行了**（不是空壳）✅ 但：
① 计数主体是 **user** 而非**组织** → 与决策 14（组织主体）**直接冲突**；`user_id` 默认 **0** → 极可能落到「无组织 → 降级 free」→ **按 free 套餐额度判**（free `max_publish_per_month=0`）→ 恒拒绝，或因 `get_user_org_id(0)` 返回 None 而**跳过判定**
② 无鉴权 → 任何人都能触发这个预检
③ 无 ownership → 可拿别人的 content 去消耗**自己组织**的额度（或反之）

→ **这正是踩坑 40 的教科书案例**：门禁 [16] 只查「有没有预检调用 + delta 对不对」，**查不出预检的主体对不对、鉴权有没有、ownership 有没有**。
→ **「[16] 绿了」不能作为 `batch_operations.py` 收工的标准** —— 已在给 @backend 的单里明写。

#### 门禁能力边界的补充

现有 5 道门禁的覆盖面对照：

| 门禁 | 能抓 | **抓不到** |
|---|---|---|
| 契约 [16] | 有没有预检、delta 对不对 | 预检**主体**对不对（org_id 是不是 None）、有没有鉴权、有没有 ownership |
| 零鉴权扫描 | 「零鉴权路由数量」相对基线**增加** | 已存在的 78 个零鉴权路由本身（基线只是防新增） |
| 架构口径 | 文档与 PM 决策是否一致 | 实现是否照文档做 |
| 测试卫生 | 随机红根因 | 业务逻辑正确性 |
| 定价审计 | 事实源零漂移 | 拦截是否真的生效 |

→ **结论：门禁是「必要不充分」的**。跨切面安全（鉴权 / ownership / 主体正确性）**目前没有门禁覆盖** → 修复项 B（`org_id=None` 显式报错）+ 修复项 A（回填口径）落地后，建议再补一道**「预检主体一致性」**检查（扫 `check_and_raise`/`check_resource_quota` 调用点，断言不传 `org_id=None`）—— 属 P1a 收尾候选。

### 三十八·三补：⭐⭐⭐⭐ 新增第 6 道门禁「预检主体一致性」—— 抓出 **6 处 `org_id=None`**

#### 一、触发经过

12:40 契约 [16] **转绿**（`batch_operations.py` / `workflow_engine.py` 都加了预检，delta 口径正确）→ 我按踩坑 40 的纪律去查「[16] 查不到什么」→ 发现**纠正单 5 项一个没改**，且存在**复合放大效应**：预检真跑了，但**主体是错的**。

```python
# backend/routers/batch_operations.py:242-249
check_and_raise(
    db_manager,
    feature="publish",
    user_id=int(options.get("user_id", 0)) if isinstance(options, dict) else 0,  # 身份来自请求体，默认 0
    org_id=None,                                                            # ← 静默降级为按 user 计数
    delta=len(ids),
)
```
```python
# backend/services/resource_quota.py:406-407
if org_id is None:
    org_id = get_user_org_id(db, user_id)   # ← 计数主体由「组织」悄悄变成「用户」
```
→ 与 **PM 决策 14（发布额度按组织计数）直接冲突**；`user_id` 默认 **0** → `get_user_org_id(0)` 极可能返回 None → 判定可能被**整体跳过**；叠加无鉴权 + 无 ownership → 可用别人的 content 消耗自己组织的额度。

#### 二、新增 `scripts/p1a_quota_subject_check.py`（`6b28e724`）

AST 扫 `backend/{routers,services,core}/*.py` 的全部
`check_and_raise` / `check_resource_quota` / `check_publish_quota` / `check_website_quota` / `check_seat_quota`
调用点，断言**无一以 `org_id=None` 关键字实参调用**。

**首跑抓到 6 处**（P1a 重大问题，比 `batch_operations.py` 那 5 项更广）：

| # | 位置 | 说明 |
|---|---|---|
| 1 | `backend/routers/batch_operations.py:244` | 批量发布（ids×platforms） |
| 2 | `backend/routers/brand.py:94` | 品牌档案创建 |
| 3 | `backend/routers/publishing.py:120` | 单篇发布 |
| 4 | `backend/routers/publishing.py:259` | 批量发布（多平台） |
| 5 | `backend/services/batch_publish_service.py:126` | 批量发布服务层 |
| 6 | `backend/services/workflow_engine.py:402` | 工作流发布 |

→ **这 6 处全部按 user 计数** → 整个 P1a 的「组织主体」口径**在代码层从未真正生效过**。

#### 三、反向验证 3/3

| 场景 | 期望 | 实跑 |
|---|---|---|
| 首跑 | 6 处真实违规 | ✅ 精确到行 |
| 注入 `from ... import check_and_raise as _cra` 别名调用 | 报 7 处 | ✅ 精确指出 `org_context.py:134`（首版**未解析别名 → 漏检**，已修） |
| 还原 | 基线回 6 处、@backend 未提交改动无损 | ✅ `diff` 完全一致 |

#### 四、判据两处修正（避免误报 —— 记录重点）

| 问题 | 首版判据 | 为什么错 | 修正 |
|---|---|---|---|
| 「省略 `org_id`」被当违规 | 只要调用点没有 `org_id` 关键字实参就算违规 | 位置传参 `check_resource_quota(db, feature, user_id, org_id, delta)` **合法**；首版误报 `resource_quota.py` 内部 4 处函数互调（三个 checker 的 `org_id` 是**必填位置参数**） | **只判「关键字实参 `org_id=None`」** |
| 别名导入绕过 | 只匹配 `func.attr` / `func.id` | `from ... import check_and_raise as _cra` → `_cra` 不在白名单 → **漏检** | 解析 `ast.ImportFrom` 的 `asname` |

#### 五、门禁覆盖面总表（6 道）

| 门禁 | 能抓 | **抓不到** |
|---|---|---|
| 契约 [1]–[16] | 签名/枚举/文案/多篇 delta | 实现语义、主体、鉴权、ownership |
| 定价审计 6 项 | 事实源零漂移（含**实跑**后端 `/plans`） | 拦截是否真生效 |
| 架构口径 6 项 | 文档 ↔ PM 决策一致 | 实现是否照文档做 |
| 测试卫生 4 项 | 随机红根因 | 业务逻辑正确性 |
| 零鉴权扫描 | 零鉴权路由**数量**相对基线增加 | 已存在的 78 个零鉴权路由本身 |
| **预检主体（本轮）** | **`org_id=None` 调用点** | 显式传变量时其值是否为 None（静态不可判） |

→ **门禁是「必要不充分」的** —— 跨切面安全（鉴权 / ownership / 主体正确性）**长期没有门禁覆盖**，本轮补上了主体这一维。

### 踩坑第 46 条

⭐⭐⭐ **「门禁转绿」和「问题修好」是两件事 —— 转绿时必须回头查「这一项查不到什么」**。

- 契约 [16] 由红转绿，我第一反应是「@backend 修好了」→ 实跑发现**纠正单 5 项一个没改**
- 差别只在 [16] 检查的那两个维度（有没有预检 + delta 对不对）**恰好被修了**
- 而 [16] 查不到的四个维度（**主体 / 鉴权 / ownership / 真发布**）**原封不动**

→ 判据：**验收任何一条「由红转绿」的门禁项时，必须显式回答「它查不到什么，那部分现在是什么状态」** —— 答案不能是「大概也修了吧」，必须是**实跑核实**。
→ 推论：**门禁项转绿是「必要条件达成」的信号，不是「收工」信号**。→ 同源于踩坑 40（门禁过了 ≠ 实现安全）—— 本条给出**操作化的做法**：在门禁脚本注释里写清「本项能抓什么 / 抓不到什么」，转绿时逐条回查「抓不到的那部分」。

### 踩坑第 47 条

⭐⭐⭐ **检测器要防「绕过自己」，而不只是「匹配已知形态」**。

- 我的主体检测器首版按「调用点没有 `org_id` 关键字实参就算违规」判 → 位置传参被误报
- 修正后又发现：**别名导入可绕过**（`from ... import check_and_raise as _cra` → 名字不在白名单 → 漏检）
- 若不做反向验证，这个盲区会**长期静默** —— 而「绕过检测器」恰恰是执行方最可能无意中做的事

→ 判据：**检测器的反向验证必须包含「变体注入」** —— 不只注入「教科书写法」，还要注入**等价但形态不同**的写法（别名、位置传参、字符串拼接、lambda 包装）。
→ 推论：**「检测器报红」证明「存在该形态」；「检测器不报红」不证明「不存在」** —— 所以门禁必须写明它的**已知盲区**（本项已写：显式传变量时其值是否为 None，静态不可判）。


---

## 十四、本轮进展（2026-10-27 14:20 · 指挥官实跑）

> 基线 HEAD `7ebf2366`（分支 `feat/saas-pricing-p0`，worktree `/Volumes/software/new-code/autograph-pricing`）

### 门禁从 2/6 失败 → **1/6 失败**

```
✅ 契约符合度 16/16   ✅ 定价审计 6 项   ✅ 架构文档口径 6/6
✅ 预检主体一致性（无 org_id=None 调用点）   ✅ P0 基线全量（全绿）
❌ 测试卫生 2 项（@qa）
```

**第 5 道门禁「预检主体一致性」已转绿** —— @backend 修掉 6 处 `org_id=None`：
```
batch_operations.py:244 / brand.py:94 / publishing.py:120 / publishing.py:259
batch_publish_service.py:126 / workflow_engine.py:402
```
实跑核实：6 处均改为 `get_user_org_id(db_manager, <真实 user_id>)` → **真修复**，门禁脚本判定逻辑未被放宽（`scripts/p1a_quota_subject_check.py` 仍只判关键字实参 `org_id=None`）。

### P0 基线未被破坏
```
pytest backend/tests -q  → 1118 passed, 34 skipped, 2 xfailed (37.56s)
```
连续两次全量通过（13:05 / 14:02），P0 基线门禁全绿 ✅

### ⭐ 实跑新发现：文案 6 档**逐档漂移**（真实响应体比对）

| 档 | 契约模板（权威） | 实现现状 | 差异 |
|---|---|---|---|
| 资源总量超限 | `您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。`+`升级套餐可解锁更多。` | `您的免费版套餐最多支持 1 个网站数量，当前已有 0 个。请升级套餐以继续。` | 多「套餐」+尾部不符+资源名带后缀 |
| 功能未包含(0) | `您的{套餐名}不包含{资源}，`+`升级到更高套餐即可使用。` | `您的免费版套餐不包含发布篇数，升级到更高套餐即可使用。` | 多「套餐」+资源名带后缀 |
| 不设上限(-1) | `您的{套餐名}对{资源}不设上限。` | `您的{cn}套餐对{资源}不设上限。` | 多「套餐」 |
| 频次型用尽(429) | `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。`+`额度将于下月1日重置，或升级套餐立即提升。` | `…的{资源}已达上限（{usage}/{limit}），升级套餐或等待下月重置以继续使用。` | **整个模板不同** |
| 单批超限 | `单批发布最多{N}篇，当前批次{M}篇。`+`请分批发布。` | `单批发布最多 50 篇（套餐无关硬上限），…` | 多括号 |
| 冻结态(403) | `您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。`+`升级即可恢复。` | 硬编码「套餐已被冻结，请联系管理员」 | 完全不同 |

三条尾部升级引导全仓零命中：`升级套餐可解锁更多。` / `额度将于下月1日重置，或升级套餐立即提升。` / `升级即可恢复。`

### ⭐ `FEATURE_NAMES_CN` 终审定稿**未落地**（两处都是旧版）
终审定稿（契约 §4.1 + 架构 `:296-298`）：`网站` / `发布` / `席位` / `AI 生成` / `网站审计` / `关键词扩展`（**不带「数量/篇数/次数/席位」后缀**）
现状（`resource_quota.py:55` 与 `resource_quota_service.py:50` **完全相同**）：`网站数量` / `发布篇数` / `团队席位` / `AI 生成次数` …
→ 会产出「1 个**网站数量**」式别扭表达。
→ 规格已写入 `workspace/pricing/BACKEND-紧急-先入库.md`（commit `7ebf2366`）并派给 @backend。

### 实跑核实：@pm 提的「三个真 bug」→ **两个不成立**
- ① 「free 发布=0 报 500」→ ❌ 实跑真实端到端 = **429**，`error_code=PLAN_QUOTA_EXCEEDED`，链路正常
- ② 「窗口写错 publish_daily」→ ❌ 实现零命中（仅 @qa 测试常量有），月度窗口正确
- ③ 「预检在发布动作后」→ ❌ `batch_operations.py:244` 预检在 `:260` 发布循环**之前** ✅
- 「P0 用例被全拦」→ ❌ P0 发布用例打的是 `/health` `/platforms` `/list`，**不经过额度预检** → **不需要豁免**
→ @pm 本轮结论**方向对**（文案漂移 + FEATURE_NAMES_CN 确实是真问题），但「三个 bug」的实跑依据不成立。

### 兜底备份（防丢）
19 个文件在途（15 M + 4 `??`），其中 `resource_quota.py` / `resource_quota_service.py` 为 `??` → **一次 checkout 全丢**。
已做只读快照：`<orchestrator cache>/scratch/p1a_backup_1420/`（`tracked.patch` 973 行 + 5 个 `??` 文件副本）。

### 未整改项（@backend，优先级 2-3）
`batch_operations.py` 5 项仍全部未动：无 `Depends(get_current_user)` / 身份取自请求体 `options["user_id"]` / 无 ownership 校验 / `delete_items_by_type` 可删任意用户记录（计数清零白嫖）。


---

## 十五、⭐ 里程碑：P1a 门禁 **7/7 全绿**（2026-10-27 16:00）

### 门禁从 1/6 失败 → **7/7 全通过**
```
✅ 契约符合度 16/16        ✅ 定价事实源审计 6 项    ✅ 架构文档口径 6/6
✅ 测试卫生（@qa 修好）     ✅ 预检主体一致性          ✅ P0 基线全量（1118 passed）
✅ 文案 / 错误码逐档一致性（第 7 道，指挥官新加）
```

### 第 7 道门禁：`scripts/p1a_message_contract_check.py`（commit `632e0d7d` / `0ecc44cd`）
**为什么加**：既有 6 道门禁**都不查实现文案**（`check_arch_contract.py` 只查文档）→ 实跑发现的 6 档文案漂移、`PLAN_FROZEN`/`PLAN_FREEZED` 拼写不一致、冻结态整档零实现，**全部逃逸**。

**判定内容**（全部静态 AST，不依赖运行时/数据库）：
1. `FEATURE_NAMES_CN` 逐 key 比对契约 §4.1 终审定稿（去后缀）+ 复数键归一 + **唯一来源在 service 层**（AST 检测第二份定义）
2. 6 档文案**逐档**要求关键片段 + 尾部升级引导存在
3. **禁止措辞**：`套餐无关硬上限` / `套餐最多支持` / `套餐不包含` / `套餐对` / `套餐的`
4. **禁止带后缀资源名**：`网站数量` / `发布篇数` / `团队席位` / `AI 生成次数` …
5. `PLAN_FROZEN` 出现即判错（权威 = `PLAN_FREEZED`）
6. **冻结态可达性**：必须存在 `raise PlanFrozenError(`（不只是类定义）

**⭐ 冻结态错误码口径改为动态读 PM 决策记录** —— 口径是产品决策，可能变，门禁必须**跟随权威源**而非硬编码：
```
PM 决策 17「错误码 = `PLAN_FREEZED`（403）」 → policy=FROZEN_CODE（要求独立码 + raise 路径）
PM 决策 17「沿用 `PLAN_LIMIT_EXCEEDED`」      → policy=REUSE_LIMIT（要求无独立码 + 无独立 raise）
```
两种决定门禁都能正确判定，改决策不用改门禁。

### 冻结态（`PLAN_FREEZED`）产品口径已由 @pm 裁决（决策 17）
- 触发时机 = **A 读取时实时判定**（无状态、无需迁移、降级立刻生效）
- 降级来源 = **B 任何导致上限降低的变更**（Stripe webhook + 人工改 `organizations.plan` + 套餐定义下调）
- 冻结行为 = **A 冻结新增放行存量** + 删除/移除放行（**「可缩不可扩」**）
- 错误码 = **`PLAN_FREEZED`（403）** —— 与需求文档 L-09 / 契约 §4.1 / 架构 §7.5 / @qa 断言**四方一致**（PM 采纳了指挥官的三条理由）

实现已对齐（`resource_quota.py:495` `usage > limit` → 冻结态；`usage == limit` → 普通超限；边界正确）。

### 契约订正
`workspace/pricing/P1a-实现契约.md:134,149` —— `PLAN_FROZEN` → `PLAN_FREEZED`（commit `3d9ed431`）。契约本身写错了，已订正。

### P1a 自身测试全绿
```
pytest backend/tests/unit/test_p1a_*.py -q  →  65 passed
```

### 🔴 剩余缺口（收口前必须处理）
1. **`batch_operations.py` 5 项未修**（@backend 已收最后一单）：
   - 4 个 POST 路由**零鉴权**（`/delete` `/publish` `/update` `/validate`）
   - `delete_items_by_type:184` **无 ownership 校验** → 可删任意用户记录
   - **对 P1a 的致命影响**：`publish_records` 是发布月度计数唯一事实源 → 删记录 = 计数归零 = **免费版无限发布** → 整个 P1a 发布维度 429 拦截形同虚设
   - `:244` 身份取自**请求体 `options["user_id"]`** → 可伪造 org 身份绕过预检
2. **冻结态零测试覆盖**（@qa 已收单）：现仅断言 `PlanFrozenError.__name__` 存在，无真实触发用例；PM 决策 17 §落点要求「集成用例断言 `PLAN_FREEZED` 403」
3. **78 个零鉴权路由 / 24 文件** —— 待 @pm 拍板是否独立 P0.5（当前只修 P1a 直接相关的 `batch_operations.py`）

### @backend 已入库的主要修复
`7c4d3733`（资源总量型 checker + 契约模块 + publish_records org_id 迁移）
`2e9bc26a`（错误契约扩展 + 未知 plan 归一化 + Stripe webhook 安全默认 + 自检扩展）
`813c4192`（三维拦截接入路由 + 批量入口根治 + 写库带 org_id）
`332c6f41`（文案/错误码对齐契约 §4.1：FEATURE_NAMES_CN 定稿去后缀 + 唯一来源 service 层 + PLAN_FREEZED）


---

## 十六、2026-10-27 16:20 · 门禁保持 7/7 全绿 + 门禁自身漏洞修正

### ⭐ 发现并修正**门禁自身的漏洞**（第 7 道）
`p1a_message_contract_check.py` 的「禁止措辞」检出项**未计入 `failures`** → **检出却仍报绿**（假阴性）。
- 触发：@backend 新增 `REASON_NO_ORG` 分支时文案含 `套餐不包含` → 门禁打印了 ❌ 但退出码仍是 0
- 修正：commit `f7e58a96`（检出即计入 failures）→ 修正后立即正确判红，@backend 随即修掉措辞（`1b53caaf`）
- **教训**：门禁自身的失败路径也必须自测 —— 「打印了错误」≠「返回了失败」

### @backend 新增第 7 档（`REASON_NO_ORG`）
`80ee2cbe`：发布额度**强制按组织计数**（PM 决策 14 方案 A）—— `publish` 的 `org_id=None` **显式拒绝**（`REASON_NO_ORG`），不再按 user_id 静默降级。
- 理由：`resource_quota.py` 原本 `if org_id is None: org_id = get_user_org_id(...)` → user_id 为 0 时解析不出组织 → **按 user 计数或整体跳过** = 额度绕过漏洞
- 文案：`当前账号未归属任何组织，无法按组织额度发布；请联系管理员加入组织后重试。`
- ⚠️ 这是一份**契约 6 档之外的新档位** → 需在契约 §4.1 补第 7 档（@backend 侧已合规，门禁 7/7 仍全绿）

### @qa 断言增强
`4fc04103`：free 档发布拦截断言增强 —— 断言 `data.plan` / 结构化字段 / 中文**正则**（不写死旧文案）→ 与「文案逐档固定但套餐名/数量动态」的口径相容 ✅

### 当前状态（16:20 实跑）
```
门禁 7/7 全绿 ✅ ｜ P1a 自身测试 65 passed ✅ ｜ 在途文件：仅 scripts/（门禁自身，已入库）
P0 基线全量 1118 passed ✅
```

### 🔴 仍待完成（两单在途，均已派）
1. **`batch_operations.py` 5 项**（@backend）：4 个 POST 路由零鉴权 + `delete_items_by_type:184` 无 ownership → **可删任意用户的 `publish_records` → 计数归零 = 免费版无限发布**（实跑确认 `get_current_user` 在该文件零命中）
2. **冻结态集成用例**（@qa）：现 65 个 P1a 测试中**无冻结态触发用例**（仅断言 `PlanFrozenError.__name__` 存在）

### ⓘ 核实：PM 决策编号**无跳号**
实跑 `grep "^## 决策"` → 决策 1~17 连续（含 8b / 14b / 14c / 14d 子决策）。PM 自述「决策 22」为**误记**（实际 17 项 + 子决策），非缺陷。


---

## 十七、2026-10-27 17:00 · 架构侧收口 + 门禁加固 + 冻结态用例到位

### @architect 三件事已完成（`9a77f1be` + `271bc98d`）
- §15 门禁登记改为**已落地第 7 道**（`scripts/p1a_message_contract_check.py` / `632e0d7d`）
- §15 验收补两项：`PLAN_NO_ORG`（契约第 7 档）+ 禁止措辞（`{套餐名}` 后不得跟「套餐」/ 资源名不带后缀）
- §5.4 存量 `brands` 处置**定稿选 B 保持现状**（+ 理由：额度口径只用 `brand_profiles`，`brands` 缺 `organization_id` 不影响任何拦截逻辑）
- ⭐ **他主动定位并修掉了我引入的一处门禁误报**（`271bc98d`）—— 我把 `PLAN_NO_ORG` 写进 §15 时与频次/资源错误码同行，触发 `check_arch_contract.py` 的**区间切分误报**。架构师定位准确。

### 架构文档内容核验（避免第三次旧基线重做）
@architect 本轮回执**逐条实跑核对 → 全部已在 HEAD**（关键词 P1b 边界 / 不查 brands / §7.4 关键词拦截点 / §6.3 拼写锚点 / §7.5 冻结态 / upgrade_url 格式），工作区干净，**无覆盖风险**。
他报的「475 行」是**旧版**，实际 **533→540 行**（HEAD `00bfdd17` 时 533 行，`9a77f1be` 后 540 行）。
⚠️ **已第三次出现「基于旧基线作业」**（本会话 @pm / @architect 各一次）→ 已在派单中强制要求「动手前 `git rev-parse --short HEAD` 核对」。

### ⭐ 门禁加固：读文件加稳定性等待（`6548ea7e`）
**实跑踩到的假红**：16:50 跑全门禁 → 「架构文档口径」红；但单独跑 `check_arch_contract.py` 是 6/6 通过、退出码 0。
→ 根因：**@architect 正在写架构文档**，门禁读到了**写到一半的文件**（`wc -l` 两次分别是 541 / 540）→ 竞态假红。
→ 修复：`gate_arch_contract()` 前加 `_wait_file_stable()`（连读两次 size+mtime 相同才算稳定）。
**教训**：多人同仓并行时，门禁必须有「文件正在被改写」的防御，否则会出现无法复现的红/绿 → 团队会开始不信任门禁。

### @qa 冻结态集成用例已交（`f732319a`）
新增 `backend/tests/unit/test_p1a_frozen_state.py`（PM 决策 17）—— `PLAN_FREEZED` 403 四场景。
P1a 测试数 **65 → 69 passed** ✅

### @backend 本轮三单
`80ee2cbe` 发布额度**强制按组织计数**（PM 决策 14 方案 A）：`publish` 的 `org_id` 解析不出 → 显式拒绝（`REASON_NO_ORG`），不再按 `user_id` 静默降级 → **堵住额度绕过漏洞** ✅
`1b53caaf` 文案去禁止措辞（`套餐不包含`）✅
`ef36cc85` 发布计数 NULL 安全兜底 —— 批量发布不再免费 ✅

### ⭐ 契约补第 7 档（`00bfdd17`）
`PLAN_NO_ORG`（403）：「无组织归属」是**账号问题**，不是配额问题 →
**不得**复用 `PLAN_QUOTA_EXCEEDED`（429，前端会误显示「本月额度已用完」），
**不得**复用 `PLAN_LIMIT_EXCEEDED`（资源维度超限）。
与「未知 plan 按 free 降级 + WARNING」（决策 8b）区分：8b 是脏数据兜底（仍计数），本档是归属缺失（不计数直接拒）。

### 当前状态（17:00 实跑）
```
门禁 7/7 全绿 ✅ ｜ P1a 测试 69 passed ✅ ｜ P0 基线 1118 passed ✅ ｜ 在途文件 0 ✅
```

### 🔴 唯一剩余：batch_operations.py 5 项（@backend，已第 3 次催）
`get_current_user` 在该文件**零命中**；`:244` 身份取自请求体 `options["user_id"]`。
**击穿 P1a 核心目标**：`publish_records` 是发布月度计数唯一事实源，而 `delete_items_by_type:184` 无 ownership 校验
→ 任意 ids 可删 `publish_records` → **计数归零 = 免费版无限发布** → 前面所有额度工作被这一个洞抵消。


---

## 十八、2026-10-27 17:25 · batch_operations 鉴权核验通过 + 收口仅差两件

### ⭐ @backend `batch_operations.py` 5 项鉴权 —— 我逐行核验通过（`00cd7383`）
之前 `get_current_user` 零命中，本轮 4 个 POST 路由全部接入。实跑核验：
- 4 路由鉴权齐备：`:498` / `:562` / `:614` / `:669`（`/delete` `/publish` `/update` `/validate`）
- **ownership 过滤真实生效**（先 filter 再查，无权 → 计入 `errors` 且**不删**）：
  - `:215-217` 删除 `model.user_id == user_id`
  - `:134-135` 校验存在性 `model.user_id == user_id`
  - `:309-310` 发布 `GeneratedContent.user_id == _uid`
  - `:441-442` 更新 `model.user_id == user_id`
- **`:281` 的 `options.get("user_id")` 回退不可达** → 调用点 `:586` **总是**传 `int(current_user["id"])`（显式实参优先）✅
- `PublishRecord` 在 `get_model_for_content_type` 覆盖内（`:89`）→ **发布记录删除路径已受保护** ✅
- 门禁 7/7 全绿 ✅ ｜ 全量 **1122 passed**（1118+4）✅

### ⚠️ 发现口径不一致（交 @pm 裁决，不阻塞收口）
- 额度口径 = **组织级**（`PublishRecord.organization_id`，决策 14 方案 A）
- 权限口径 = **用户级**（4 处 `model.user_id == user_id`）
→ 同组织内 A 发的记录 B 删不了，但额度扣在组织头上。
**不构成越权漏洞**（严于额度），我倾向改组织级（与额度一致），待 @pm 拍板。

### 🔴 收口还差两件
1. **@backend**：`REASON_NO_ORG` **只改了文案**（`:509-512`），error_code 仍落 429 `PLAN_QUOTA_EXCEEDED`；
   `PlanNoOrgError` / `PLAN_NO_ORG` 全仓**零命中** → 契约第 7 档（`00bfdd17`）未落地。
   另文案硬编码「发布」，需**参数化 `{动作}`**（该分支被网站/席位/AI 生成复用）。
2. **@qa**：`batch_operations` **零测试覆盖**（`grep -rln "batch_operations" backend/tests/` 零命中）→
   刚加的 5 项鉴权**无任何回归防护**。已派 9 条用例（鉴权 4 / 越权 3 / 正常路径 2 / **计数不被绕过 2**，第 9 条直接锁死「越权删 → 计数归零 → 免费版无限发布」这个洞）。

### @pm 三项待拍板（已发）
① 78 个零鉴权路由 → 独立 P0.5（推荐）/ 并入 P1a / 只修 P1a 相关的
② 第 8 道门禁「路由鉴权覆盖」→ 现在加（长期红）/ P0.5 后 / 先只出清单报告
③ ownership 用户级 vs 组织级 → 甲/乙（我倾向乙）

### 状态
```
门禁 7/7 全绿 ✅ ｜ 全量 1122 passed ✅ ｜ P1a 69 passed ✅ ｜ 在途 0 ✅
HEAD 00cd7383
```


---

## 十九、2026-10-27 17:40 · PM 决策 18/19 落地 + 门禁红因定位（唯一红源=@qa 在途文件）

### ⭐ 用户本人提交 `ed8ae81e`（403 响应体对齐 429 契约形态）
- `api_response.py` AppException 分支：顶层补 `message` + `data`（quota_type/limit/current/reset_at/plan/plan_id/upgrade_url/contact_sales），保留 title/detail/details 兼容 → 前端 error-handler 统一读 `data?.message` + `data.<plan_id|upgrade_url>`，**升级引导链路恢复**
- `main.py` `_message_contains_feature`：删 publishing 冗余（publish 已覆盖）、补 website_audit/keyword（P1b 维度）
- 实测 403/429 响应体逐字段断言 ALL PASS；全量 1122 passed
- 我核实：前端目前**不读** `reset_at` / `PLAN_*` 码 → 无破坏性 ✅；`reset_at: ""` 是**待接线占位**（details 里本就无该字段），非 bug

### ⭐ PM 决策 18（ownership 口径）—— 我全盘采纳
**结论：乙（组织级 ownership，与额度口径一致）** —— 同组织内任意成员可管理本组织记录，跨组织严格隔离。
实现要点：过滤由 `model.user_id == user_id` 改为 `model.organization_id == get_user_org_id(...)`；无组织走 `REASON_NO_ORG` 分支。
→ 已派 @backend（4 处过滤：`:134-135` / `:215-217` / `:309-310` / `:441-442`）。
⚠️ **关键坑（已预警）**：`PublishRecord` 有 `organization_id` ✅，但 `GeneratedContent` / `CollectedData` **大概率没有** →
**禁止**「有就按组织、没有就按用户」的静默双口径（等于决策没落地），拿不准必须**停下报我**。

### ⭐ PM 决策 19（78 路由 + 第 8 道门禁节奏）—— 我全盘采纳
- **结论 1**：78 路由归**独立 P0.5**，不并入 P1a（P1a 只修 batch_operations.py = 致命项）
- **结论 2**：第 8 道门禁 = P0.5 前**只做清单报告脚本**（首跑红 78 处会让团队习惯性忽略红灯 —— PM 认可我的顾虑），P0.5 修完升级为正式门禁
- **结论 3**：`REASON_NO_ORG` 错误码 = **403 `PLAN_NO_ORG`**（契约第 7 档确认）→ 已并入 @backend 派单

### 阻塞说明.md 已实跑核对：3 条中 2 条**已过时**（@backend 已修）
| 阻塞项 | 实跑结果 | 结论 |
|---|---|---|
| ① 011 迁移未入 alembic 链 | `backend/alembic/versions/2026_10_27_p1a_publish_org_id.py` **已在链**，`alembic heads` = 单 head `p1a_publish_org_id_v1` | ✅ 已过时 |
| ② 多篇发布入口无预检 | publishing **5** / batch_operations **2** / workflow_engine **2** / batch_publish **1** 次预检调用 | ✅ 已过时 |
| ③ QA 测试内 ALTER 补丁 | `test_p1a_resource_quota.py:32 _ensure_publish_org_column` **仍在** | ⚠️ 冗余，待 @qa 清理 |

### 🔴 门禁红 → 精确定位（唯一红源）
```
门禁：❌ P0 基线（pytest 退出码 1）
全量：1122 passed / 34 skipped / 2 xfailed / 22 errors
排除 @qa 在途文件后：1122 passed  ← 只有他的文件红
```
@qa 新建 `backend/tests/unit/test_p1a_batch_operations_auth.py`（`??` 在途未提交）有 **22 个 error**，两个**测试自身**的 bug：
1. `content_type` 传 `'publish_record'` → 枚举真值是 **`'publishing'`**（`batch_operations.py:35-40`；注意枚举有 `template` 但 `model_map` 只映射 3 个）
2. fixture 建 `GeneratedContent` 缺 `updated_at`（NOT NULL 约束）
→ 已精准反馈 @qa，并同步「按**组织级**预期写用例」（决策 18）。

### 当前状态
```
门禁 6/7（唯一红 = @qa 在途文件，他正在修）
全量 1122 passed（排除在途）｜ P1a 69 passed ｜ 在途 1（@qa 的测试文件）
HEAD c0889598（用户本人提交）
```

### 📌 派单状态
- @backend：A（决策 18 组织级 ownership）+ B（`PLAN_NO_ORG` 403）两单，已提醒 A 单会改变 @qa 正在写的用例预期，需同步
- @qa：清 22 个 error + 按组织级重写越权用例


---

## 二十、2026-10-27 18:00 · @qa 鉴权测试交付 + 归属链调研 + 前端错误契约缺口

### ⭐ @qa 交付 `9d64496d` + `5a040dcf`（11 用例，我实跑 11 passed ✅）
`backend/tests/unit/test_p1a_batch_operations_auth.py`：
- A 鉴权：4 个 POST（delete/publish/update/validate）无认证 → 401/403（独立 app 隔离 conftest autouse）
- B 越权：删他人 publish_records → **记录保留** + failed_count=1 + 「记录不存在或无权访问」
- 伪造 `options.user_id=999` → 不回退（仅登录用户生效）
- C 正常路径：删自己 success=1/failed=0 + 真删；混合 ids 部分成功 1/1
- **D 计数不被绕过（核心）**：`test_delete_own_record_releases_monthly_quota`（before==2 → 删自己 → after==1 ✅）
  与 `test_delete_other_record_does_not_change_quota`（越权删 → after==2 ✅）
→ **直接锁死「越权删 → 计数归零 → 免费版无限发布」这个洞** ✅
另 `5a040dcf`：越权记录计入 failed+errors（QA 契约语义对齐）

### ⭐ 我替 @backend 做完归属链调研（解除 A 单阻塞）
```
PublishRecord      → organization_id ✅ 有（决策14，alembic 2026_10_27_p1a_publish_org_id.py 已在链，单 head）
GeneratedContent  → ❌ 无 organization_id、无 project_id
CollectedData     → ❌ 无 organization_id、无 project_id
users.organization_id → 归属链源头（:46）
get_user_org_id (resource_quota.py:421-428) = SELECT organization_id FROM users WHERE id=?
```
**关键推论**：`users.organization_id` 本身即组织归属链 → 无需加列也能实现组织级过滤（JOIN users）。
**但我不推荐 JOIN 方案**（换组后历史归属被改写 = 审计风险；与 P1b 关键词归属链范式不一致）→
**裁决方案甲**：给两张表补 `organization_id` 列 + **alembic 迁移**（接在 `p1a_publish_org_id_v1` 之后，保持单 head）+ 幂等回填 + 索引 + **写入点补齐**（否则新数据 NULL）+ 4 处过滤改 `filter(model.organization_id == org_id)` + `org_id is None` → 走 `REASON_NO_ORG`（403）**不静默空集**。
⚠️ 特别提醒：**不能再放 `backend/migrations/011_*.py` 独立脚本**（已转 alembic），且要 `alembic heads` 确认**不产生分叉**。

### 🔴 发现前端真实缺口（已派 @frontend，P1a 商业化最后一米）
实跑 `frontend/src/utils/error-handler.ts`（581 行全局统一错误处理）：
1. **429 完全无映射** → `HttpStatus`（`:11`）无 429、`statusMap`（`:281-291`）无 429 → **P1a 频次型超限落 `BUSINESS_ERROR` 兜底**（用户看不到额度语境）。而 429 正是「撞额度→引导升级」的**变现入口**。
2. **`upgrade_url` 全仓零引用** → 后端 `ed8ae81e` 已输出 `data.upgrade_url`（`/pricing?upgrade={plan_id}`），前端**完全没读** → **升级引导链路断在最后一米**。
3. **403 一律 `PERMISSION_DENIED`** → 但 403 现在有 3 种产品含义（`PLAN_LIMIT_EXCEEDED` 资源超限 / `PLAN_FREEZED` 降级冻结 / `PLAN_NO_ORG` 无组织），语义与引导全错。
→ 派单要求：429 映射 + **按 `error_code` 优先分流**（优先于 status）+ 读 `data.upgrade_url/contact_sales/plan/limit/current` + 403 细分三种，**保留**裸 403 的 `PERMISSION_DENIED`。
✅ 已核实 `error-handler.ts:333` 的 `data?.detail || data?.message` **兼容**用户 `ed8ae81e` 的新契约形态，无需改动。

### 用户本人两笔提交（我都实跑核对）
- `ed8ae81e`（403 响应体对齐 429 契约形态 + `_message_contains_feature` 补 website_audit/keyword）✅ 扎实
- `107e0915`（`PLAN_NAMES_CN` 唯一来源统一到 `resource_quota_service`，删除第二份 dict，经 `_cn_plan_name()` 延迟引用避免循环 import）✅ 杜绝口径分裂

### 当前状态
```
门禁 7/7 全绿 ✅（@qa 22 error 已清）｜ 全量 1133 passed ✅（1122+11）｜ 在途 1（@frontend error-handler.ts）
HEAD 9d64496d
```

### 📌 派单状态
- @backend：A（决策 18 组织级 ownership，方案甲已裁决）+ B（`PLAN_NO_ORG` 403）—— 已明确 A 单会改动 @qa 的 2 条用例预期，改完需立即回我同步
- @frontend：P1a 前端错误契约接线（429 + error_code 分流 + upgrade_url）
- @qa：等 @backend A 单落地后改 2 条用例为组织级预期


---

## 二十一、2026-10-27 18:25 · 门禁红 1 条根因定位 + PM 补发 + P1b 前置裁决

### 🔴 门禁红 1 条（已定位，非回归）
```
失败：test_qa_r2_batch_publish_status.py::test_unconfigured_platforms_counts_match_failed_status
错误：PlanQuotaExceededError: publish配额已用尽
全量：1067 passed / 1 failed
```
**根因**：用户本人 `79e744de`「publish_batch user_id 必填 —— 去掉 if user_id is not None 静默跳过额度预检」
→ 改前 `user_id is None` **静默跳过**预检 = **批量发布零拦截绕过口**（违反决策 14 方案 A「预检必须无例外」）；
→ 改后显式抛 429。**方向正确，不许回退** ✅
→ 该用例（`:9-17`）直接调服务层**不传 user_id** → 必被拦。**已派 @qa 补 user_id**（照同文件 `test_router_top_level...`（`:20-46`）既有 pro 组织范式 + 独立临时 ID 999000001 + 绝不触碰 id=1 的清理逻辑），**断言一个字都不许动**（该用例测「平台未配置→整批 failed 计数一致」，非额度拦截）。

### ⚠️ 我发现并上报的语义问题（待契约定档）
`79e744de` 的 `user_id is None` 分支抛 `PlanQuotaExceededError`（**429「额度用完」**），
但语义是「**无法进行校验**（缺身份）」→ 429 会让前端显示「等下月重置」，用户困惑（实际该重新登录）。
→ **不是**契约第 7 档 `PLAN_NO_ORG`（那是「账号没加入组织」），是「请求缺用户身份」→ 接近**认证问题**。
→ 处置候选：甲 复用 `PLAN_NO_ORG`(403) / 乙 新增第 8 档 `PLAN_IDENTITY_MISSING`。**待我裁决后再派**。

### ⭐ @pm 投递因 queue_full 未送达（内容我已收到）→ 已补发，且两条口径实跑核实**均成立**
| PM 口径 | 实跑结果 | 处置 |
|---|---|---|
| ⓪ P1b 频次型走 quota_engine（方案 A） | `quota_engine.py:256`「subject 支持 org:{id} / user:{id}」+ `:308` | ✅ **采纳** |
| ⓪ 关键词删除立即释放额度 | DB COUNT 实时 → 物理删即少 1，与网站/席位同语义 | ✅ **采纳** |
| `publish_daily` 错名 | 全仓仅 `test_p1a_error_contract.py:141`，且是**死变量**（定义未用） | ✅ 记入 P1b 命名对齐 |
| 「6 文件已入 df38a75c，基于旧快照」 | `git show --stat df38a75c` → **6 文件 986 行确已入库** ✅ | **他误判，无需重做** |

### 🔴 已请 @pm 裁决（P1b 契约结构，**必须他定**）
P1a 资源总量型走 **DB 实时 COUNT**（立即准确）；P1b 频次型走 **quota_engine/Redis**（计数器）→ **判定时机与权威源不同**。
- 甲 纯 Redis（性能好，**Redis 丢数 = 额度虚高 → 用户白用**）
- 乙 Redis 判 + DB 兜底校验（准但复杂）← **我倾向**
- 丙 纯 DB（统一但 AI 高频有 DB 压力）
→ 一致性要求会写进**契约和门禁**，故必须 PM 定。

### 用户本人新提交（我都实跑核对）
- `79e744de`（publish_batch user_id 必填，堵绕过口）✅ 方向对
- `028d5145`（`FREQUENCY_FEATURES = {publish, publishes, ai_generation, website_audit}` / `RESOURCE_FEATURES = {website, websites, seat, seats}`，P1b 可扩展）✅ 我核实两组与契约维度一致

### 状态
```
门禁 6/7（唯一红 = @qa 待补 user_id，已派）｜ P1a 81 passed ｜ 全量 1133 passed
在途 2：@frontend error-handler.ts(+新测试) / @backend 组织级 ownership
HEAD aed7e941（之后 028d5145、79e744de）
```


---

## 二十二、2026-10-27 18:45 · PM 决策 20 + 契约第 8 档定稿 + 门禁恢复全绿

### ⭐ 门禁恢复 7/7 全绿 ✅
@qa 补完 `publish_batch` 的 `user_id` 后，P0 基线恢复全绿。
他的改法很规范：独立临时 ID `999000002`（**不碰 id=1** —— 避免污染 `test_quota_subject_user_isolation`）、
try/finally 清理、**断言一字未动**（该用例测「平台未配置→整批 failed 计数一致」，非额度拦截）、注释写明来由。

### ⭐ PM 决策 20（P1b 频次型计数权威源）—— 采纳我的建议「乙」
**结论：Redis 判 + DB 兜底校准，计数权威源 = DB**
- 判定：Redis 原子计数快速判定；临界/定期用 DB COUNT 校准（重建 Redis、纠漂移）
- 权威源 = DB：Redis 可从 DB 幂等重建，丢数后自动/手动恢复
- **拒甲（纯 Redis）**：额度是商业承诺，Redis 丢数 = 额度虚高 = 用户白用
- **拒丙（纯 DB）**：AI 生成高频有 DB 压力，且与 quota_engine 现有 Redis 化架构冲突、改造面大
- 产品语义：**额度是可对账的商业承诺，准确性优先于性能**；Redis 性能层 / DB 持久层职责分离
- PM 补充关键事实（我已核实）：`quota_engine` **纯 Redis + 内存回退，零 DB 持久层**，Redis 重启即丢数无重建路径 → 正好印证拒甲

### ⭐⭐ 我定档契约第 8 档（`3b2a6314`）
`PLAN_IDENTITY_MISSING`（**401**）—— 身份缺失归因**认证问题**。
**来由**：`79e744de` 把 `publish_batch` 的 `user_id` 改必填（堵住「静默跳过预检」这个**真实额度绕过口**），
但错误码复用了 **429 `PLAN_QUOTA_EXCEEDED`** → 前端显示「本月额度已用完，等下月重置」，而用户该做的是**重新登录** → 语义错。
- 401 而非 403：401=未认证、403=已认证但无权；身份缺失即未通过认证
- 不得复用 `PLAN_QUOTA_EXCEEDED`(429，会让用户白等一个计费周期) / `PLAN_NO_ORG`(403，引导不同：本档「重新登录」vs 第 7 档「加入组织」) / `PLAN_LIMIT_EXCEEDED`(403，资源维度)
- 契约文案定稿：`当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。`（**去掉原实现的「发布」二字**，该异常多维度复用）

### ⏱️ 门禁第 8 档校验的**时机**（我定的顺序）
契约先定档 → 实现落地 → **再**加门禁第 8 档校验。
理由：门禁第 7 道是**静态模板枚举**（`:51` 起 6 档），现在加第 8 档会**立刻红**（实现还没写）→ 门禁红久则被忽略（PM 决策 19 结论 2 的顾虑）。
**已明确告知 @backend 不要动 `scripts/p1a_message_contract_check.py`**（我的门禁文件）。

### 📌 契约错误码现共 8 档
1-6 原六档 ｜ 7 `PLAN_NO_ORG`(403) ｜ **8 `PLAN_IDENTITY_MISSING`(401)**
→ 已同步 @frontend：分流表从 4 个 code 变 **5 个**，原则不变（`error_code` 优先于 status；裸 403 才走 `PERMISSION_DENIED`）。

### 状态
```
门禁 7/7 全绿 ✅ ｜ 全量 1133 passed ✅ ｜ P1a 81 passed ✅
在途 3：@frontend error-handler(+新测试) / @backend 组织级ownership+第7/8档 / @qa 待改2条越权用例
HEAD 3b2a6314
```

### 🔴 @backend A 单仍未落地（4 处过滤仍 `model.user_id == user_id`）
我已给**降级路径**并说明取舍：
- **路径 1（推荐）**：P1a 只改 `PublishRecord` 路径（**发布计数唯一事实源**，越权删它 = 计数归零 = 免费版无限发布），
  `GeneratedContent`/`CollectedData` 暂按用户级 + 明确标注 → 归 P1b（与决策 20 的 Redis/DB 兜底改造一起做，省一次写入点返工）
- **路径 2**：全量方案甲（补列 + alembic 迁移 + 回填 + 写入点补齐 + 4 处过滤改造），要求回我迁移路径 + `alembic heads` 单 head 证明 + 写入点清单


---

## 二十三、2026-10-27 19:00 · PM 拍板 batch_id 兜底 + 我实测出硬前提并纠正两处误判

### PM 拍板内容
「A 先止血（P1a 落地）+ B 根治（P1b/P2），但 A 的兜底键从 `-id` 改为 `-batch_id`」+ 文案模板/定价页归属确认 + 决策 11/12/13 现状确认。

### ⭐ 我实跑纠正 PM 两处基于旧快照的判断
| PM 判断 | 实跑结果 | 结论 |
|---|---|---|
| 「content_id=NULL 批量免费」 | `resource_quota.py:296-309` 已是 `COALESCE(content_id, -id)` → NULL 行**按行计 1 次**，不漏计 | **不成立**（他复现的是朴素写法 `COUNT(DISTINCT content_id)`） |
| 「注释与实现相反（声称按1次计、实际0次）」 | `:293-300` 注释**明确写了**「NULL 时按记录行兜底计 1 次」+「口径副作用：一篇批量发 3 平台 = 3 次」+「宁可多计不可漏计」 | **不成立**（注释与实现**一致**，副作用是已声明的） |
| 「兜底键改 -batch_id 消除批量更费额度」 | 方向**正确** | ✅ **采纳**（这正是消除已声明副作用的正解） |

### ⭐⭐ 我实测出 PM 方案的**硬前提**（决定成败）
直接用 SQLite 实测 `COALESCE(content_id, -batch_id)`：
```
batch_id='a3f2b1c9'(TEXT) → -batch_id = 0   ← 所有批次全塌成 0
→ 3 个不同批次的 NULL 行 → COUNT(DISTINCT)=1（应=3）  ← 灾难性少计（比现状更糟）
batch_id=1001 (INTEGER)   → 1001,1001,1002 → COUNT(DISTINCT)=3 ✅
```
**而 `batch_publish_service.py:154` 的 `batch_id = str(uuid4())[:8]` 是 TEXT（8 位 hex）**
→ **方案成立前提 = `publish_records.batch_id` 以 INTEGER 落库**；直接存 hex 字符串会**比现状更糟**。
→ 已在派单中指定：落库用**整数批次号**（同批次 N 行共享同一整数、不同批次不撞），并明确 `str(uuid4())[:8]` **不可直接当整数**（hex 前缀超有符号 32 位上限）。

### ⭐ 我加的**双保险硬要求**（PM 未提，但不做会出事）
PM 的 `COALESCE(content_id, -batch_id)` 在**存量行**上退化：`content_id` NULL 且 `batch_id` NULL → `COALESCE(NULL,NULL)`=NULL → `COUNT(DISTINCT)` **忽略** → **存量行全部漏计**。
→ **我定的最终口径**：
```sql
COUNT(DISTINCT COALESCE(content_id, -COALESCE(batch_id, id)))
```
batch_id 有值 → 按批次去重；无值 → 退回按行计 1 次 → **存量零回填即正确**，不用写危险 UPDATE 回填脚本。

### 🔴 我发现 B 根治的**前置是死代码**（已提请 PM 注意）
`batch_publish.py:115-121` 的 `service.publish_batch(...)` **没传 `request.content_id`**（虽然 `BatchPublishRequest.content_id` 字段存在），
且 `:139` 的 INSERT **硬编码 `content_id = NULL`** →
→ **前端即使传了 content_id 也会被丢掉**，全部落 NULL 路径
→ PM 的 B 根治第一条「前端传 content_id → 关联已有内容」**当前根本无法生效** → 已在派单中让 @backend 顺带确认（**P1a 不改**，归 P1b B 根治，避免范围蔓延）。

### 派给 @backend 的完整清单（P1a 剩余三件）
1. **本单**：`publish_records` 补 `batch_id`（INTEGER, nullable，alembic 链内，**单 head**，存量不回填）+ `batch_publish.py:134-149` INSERT 带同批次同整数 + `resource_quota.py:309` 改口径 + **同步 `:291-300` 与 `:393-394` 的 docstring**（否则又变成「注释与实现相反」）
   ⚠️ 不动 `batch_operations`（那里 content_id 有值，不受影响）
2. **契约第 7 档** `PLAN_NO_ORG`(403) + **第 8 档** `PLAN_IDENTITY_MISSING`(401)
3. **A 单 组织级 ownership** —— 等他回「路径 1 / 路径 2」

### 状态
```
门禁 7/7 全绿 ✅ ｜ 全量 1133 passed ✅ ｜ P1a 81 passed ✅
PM 决策 1~20 全部落盘 ✅
HEAD 6c4c23fd
```


---

## 二十四、2026-10-27 19:35 · PM 决策 21 + @frontend 交付核验 + @backend 主单停滞

### ⭐ PM 决策 21（质量高：接受我的判定 + 用实跑三重证据否掉 project_id）
- **结论 1**：`PLAN_IDENTITY_MISSING` = 401 **接受指挥官判定**。PM 补充了更好的依据：
  `batch_publish.py:120 user_id=int(current_user["id"])` 来自 `Depends(get_current_user)` → **正常认证流程下不会缺失**（Depends 先验）→ 缺失是**防御路径** → 正确动作是刷新登录态 → 401。
- **结论 2**：`saved_keywords.project_id` **不可用**（实跑三重证据）：
  ① `save_keywords`（`keyword_research_repository.py:43`）**全仓零调用 = 死代码** → project_id 从未被写入
  ② 前端不传（grep 零命中）③ **无 projects 表**（59 表 0 命中）、无外键
  → **project_id 与组织无任何关系**，P1b 关键词归属链维持**决策 16：organization_members 首选 + 不可解留 NULL + WARNING（不得按 user 计）**
  → 附：PM 提醒「saved_keywords 实际写入路径待确认，若是死代码可能根本无存量」→ **P1b 开工时必须复核**
→ ⭐ **这条解除了 P1b 的关键不确定性**（归属链从「二选一待定」变成「organization_members 已定」）

### ⭐ @frontend `4de38da7` 交付，我实跑核验通过
- `error-handler.ts` +173 行 / 新增测试 `error-handler-p1a.spec.ts` +201 行
- **5 个 error_code 全部接上**：`PLAN_QUOTA_EXCEEDED` / `PLAN_LIMIT_EXCEEDED` / `PLAN_FREEZED` / `PLAN_NO_ORG` / `PLAN_IDENTITY_MISSING`
- 我实跑：**20 files / 222 passed / 3 skipped** ✅（Node 22.22.1）
- ⚠️ **环境坑（已存记忆）**：默认 shell node=v20.12.0 → vitest/rolldown 报 `ERR_INVALID_ARG_VALUE (styleText 'underline','gray')`（Node 22+ 才有）→ 需 `export PATH="/Users/yuanqingsong/.nvm/versions/node/v22.22.1/bin:$PATH"`；前端脚本是 `npm run test`（**无** `test:unit` —— 我派单时写错，已纠正）
- 在途补充了第 8 档（我后加的那档）→ 响应及时

### @backend `d7fbddd8`：A/C 两项我实跑核对通过 ✅
- **A 迁移回填改 organization_members 同源** —— 我核实 `org_context.py:27-40` 确实「优先 OrganizationMember，无则 User.organization_id」→ 迁移与运行时同源 ✅；多组织按 `joined_at` 最早 + WARNING；解析不出留 NULL 不按 user 计 ✅
- **C 未知 feature 静默放行 → raise ValueError** —— 修掉「拼错 feature 名绕过全部配额检查」的真实漏洞 ✅（架构 §3.3）
- ✅ **改已提交迁移可接受**：P1a 未上线部署过，无生产环境跑过该 revision；且 `alembic heads` 仍单 head（他已 fresh DB 验证）

### 🔴 @backend **主单三件一件未落地**（额外项做了，主单停滞）
```
batch_id 补列 / 计数口径  → grep batch_id 零命中；:309 仍是 COALESCE(content_id, -id)
契约第 7/8 档              → PlanNoOrgError / PlanIdentityMissingError 零命中
组织级 ownership          → grep -c "model.organization_id ==" = 0
```
→ 已发**最后定稿派单**：三件的做法我全部写死（照做即可，不再自行决策），**并替他定了主单 3 = 路径 1**（P1a 只改 PublishRecord 路径，另两表留 TODO 归 P1b）→ 免去他再问一轮。
→ 唯一还需他回的：主单 1「整数批次号」的具体取法（约束已给三条）。

### 状态
```
门禁 7/7 全绿 ✅ ｜ 全量 1133 passed ✅ ｜ P1a 81 passed ✅ ｜ 前端 222 passed ✅
PM 决策 1~21 全部落盘 ✅
P1a 剩余：@backend 三件主单
HEAD d7fbddd8
```


---

## 二十五、2026-10-27 19:50 · @frontend 第 8 档闭环 + saved_keywords 归属链实证（修正 PM 决策 21 前提）

### ✅ @frontend `45fcd611`：第 8 档做完整了（我实跑 16 用例全绿）
- `ServerErrorCode` 加 `PLAN_IDENTITY_MISSING` + `SERVER_ERROR_CODE_MAP` 映射 + `ERROR_MESSAGES` 配置
- ⭐ **新增真实可点的「重新登录」按钮**（`data-testid="relogin-link"`, `href="/login"`）——
  刻意用 `window.location.href` 而非 router/store，**避免 utils 层循环依赖**（`error-handler.ts` 在 utils 层，router 依赖 utils）→ 决策正确
- ⭐ **修正 `upgrade_url` 读取边界**（他主动做的）：仅升级类错误（`QUOTA_EXCEEDED` / `PLAN_LIMIT_EXCEEDED` / `PLAN_FREEZED`）
  才读 `data.upgrade_url`；后端对非升级错误也会统一填 `upgrade_url="/pricing"` → **语义是认证问题，不该生成升级按钮**
  → 这条正是我在早期派单里点过的「升级引导链路」问题，**他把它做成了精确的边界控制而非无脑读取** ✅
- 我实跑：`npx vitest run src/test/error-handler-p1a.spec.ts` → **16 passed** ✅（Node 22.22.1）
- build ✓ 6.36s；eslint 0 errors（10 warnings 为 pre-existing）
- → **前端侧 P1a 全部完成**：5 个 error_code 全接 + 第 8 档交互闭环

### 🔴 @backend 主单三件仍零进展（连续第 2 轮）
```
batch_id 补列 → 零命中 ｜ 计数 SQL :309 仍是 COALESCE(content_id, -id)
第 7/8 档     → PlanNoOrgError / PlanIdentityMissingError 零命中
组织级        → model.organization_id == 计数 = 0
```
→ **改变了派单策略**：从「催进度 + 给设计」改为「**给零决策成本的完整规格**」——
我实测定位到行、确认了签名（`AppException(message, code, status_code, details)`、
`_build_error_details(quota_type, limit, current, plan, plan_id)` **无 action 参数**），
把三件的**完整可照抄代码骨架 + 精确改动行号 + 验收命令**一次发给 @backend，要求「照抄即完成，不再做设计决策」，
并建议顺序 **主单 2 → 主单 3 → 主单 1**（2/3 改动小互不冲突，1 涉迁移最复杂）。

### ⭐⭐ saved_keywords 归属链实证 —— **修正 PM 决策 21 的一个隐含前提**（P1b 关键）
PM 决策 21 断言「`save_keywords` 全仓零调用 = 死代码 → `project_id` 从未被写入 → 不可用」。**结论正确，但前提需修正**：
- **死的是 `save_keywords` 这个方法**（`keyword_research_repository.py:69-78`）✅
- **但表和拦截点是活的**：
  ① **真实写入路径** = `backend/routers/seo_keywords.py:23-29` `_add_tracked_keyword`（`SavedKeyword(user_id=..., keyword=..., tags="[]")`）
  ② 该路由**已挂载**（`backend/main.py:819`）→ **就是架构文档 §7.4 说的「唯一拦截点」** ✅ 架构文档无误
- ⭐ **存量 = 0 行**（实跑主库 `database/autograph_ai.db`）：
  ```
  saved_keywords 总行数: 0 ｜ 有 project_id: 0 ｜ 有 intent/difficulty: 0
  ```
  → PM 提醒的「若是死代码可能根本无存量」**被证实** ✅
  → ⭐ **对 P1b 的直接影响**：决策 16 的「幂等回填」**不需要做**（无存量可回填）
     → P1b 只需「补 `organization_id` 列 + 写入点补齐」，**比原计划少一半工作量**
     → 且**不必写回填脚本** → 少一个「存量数据被改写」的审计风险面
  → P1b 拦截改造面**很小**（唯一拦截点 `_add_tracked_keyword` 一处）
- ⚠️ **第三点（超出决策 21 范围，已交 PM 裁决）**：关键词追踪**前端完全未接入**——
  `find frontend/src -path "*seo*" -name "*.vue"` **零命中**（`/seo/keywords` 页面文件不存在）；
  `frontend/src/api/` 对 `/api/v1/seo/keywords/*` 调用**零命中**；
  仅 `Sidebar.vue:101` 有导航链接指向 `/seo/keywords` → **点进去是 404**
  → 产品层含义：`max_keywords` 额度项**目前无真实用户入口** → P1b 拦的是用户触达不到的功能
  → 已交 @pm 裁决三选项：A 只做后端 / B 连前端页面 / C 暂缓 `max_keywords`

### 状态
```
门禁 7/7 全绿 ✅ ｜ 后端 1133 passed ✅ ｜ 前端 222 passed ✅（16 用例单跑复核）
PM 决策 1~21 落盘 ✅ ｜ @frontend 交付完成 ✅
P1a 剩余：@backend 三件主单（已发零决策成本定稿规格）
HEAD 0104659a（+45fcd611 @frontend）
```


---

## 二十六、2026-10-27 20:05 · ⚠️ 指挥官两次事实性失误自查修正（**原结论作废**）

> 本节的目的：**防止错误结论留在交接文档里误导 P1b**。任何读到 P1b 交接材料的人，请**以本节为准**。

### ❌ 失误 1（已在第二十五节修正，此处标注作废）
- **作废结论**：「`save_keywords` 死代码 → `saved_keywords` 表无写入路径」
- **实际**：
  - 死的是 `keyword_research_repository.py:69-78` 的 `save_keywords` **方法**（带 `project_id`）✅
  - **表是活的**：`backend/routers/seo_keywords.py:23-29` `_add_tracked_keyword` 是真实写入路径，
    该路由**已挂载**（`backend/main.py:819`）→ **正是架构文档 §7.4 的「唯一拦截点」** ✅ 架构文档无误
- **仍然有效**：⭐ **存量 0 行**（实跑主库 `database/autograph_ai.db`：`saved_keywords` 总行数 0 / `project_id` 0）
  → **决策 16 的「幂等回填」不需要做** ✅（这条不受失误影响）

### ❌ 失误 2（**本节更正**）
- **作废结论**：「关键词追踪前端完全未接入 / 侧边栏点进去 404 / `max_keywords` 拦的是用户触不到的功能」
- **根因**：我用 `find frontend/src -path "*seo*" -name "*.vue"` 检索 → **真实目录名是大写 `SEO`** →
  `-path "*seo*"` 大小写不敏感匹配失败 → 我据此误判「页面文件不存在」。**PM 决策 22 也踩了同一个坑**（组件不存在）。
- **实际（逐条实跑）**：
  | 项 | 实际 | 证据 |
  |---|---|---|
  | 页面组件 | ✅ 存在 40,011 字节 | `frontend/src/views/SEO/Keywords.vue` |
  | 路由 | ✅ 已注册（懒加载） | `router/index.ts:23` `const SeoKeywords = () => import("@/views/SEO/Keywords.vue")`；`:176-178` |
  | 前端 API | ✅ 完整 | `api/modules/seo.ts:237 getTracked` / `:240 addTracked` / `:244 removeTracked` |
  | 组件实际调用 | ✅ 在用 | `Keywords.vue:818 trackKeyword()` / `:901 seoKeywords.getTracked()` |
  | 前后端路径 | ✅ 对齐 | 前端 baseURL `/api/v1` + `/seo/keywords/*` ↔ 后端 prefix `/api/v1/seo/keywords` |
  | 前端 build | ✅ 成功 | `npm run build` → built in 6.52s |
  → **侧边栏「关键词研究」进得去、能看追踪列表、能加/删关键词** → 「404」结论**作废**

### ⭐ 附带的决定性发现：**P1b 前端零额外工作量**
追了两套 axios 实例的响应拦截器，**两套都接了 P1a 的错误契约**：
- `frontend/src/api/client.ts:48-84` `createResponseInterceptor` → `:78` `showFriendlyError(err, {context, showActions: true})`
- `frontend/src/utils/request.ts:83-118` → `:111` `showFriendlyError(error, {context:"请求", showActions:true})`
→ `Keywords.vue:820 addTracked()` 走 `api/client.ts` 的 service →
将来 P1b 拦截返回 403 `PLAN_LIMIT_EXCEEDED` 时，**全局拦截器自动弹带「升级套餐」按钮的友好提示**
→ **P1b 不需要动任何前端代码** ✅

### 📌 PM 决策 22 修正建议（已提请 @pm 确认，其余结论全部保持有效）
- ❌ 删「前端接入另立任务」（前端已接入）
- ✅ 改为「P1b 前端零改动 —— 超限提示由 P1a 已建成的全局错误契约自动承载」
- ✅ 决策 22 的其余结论**全部有效**：选 A（只做后端拦截+归属）／否决 B／否决 C
  （C 的理由「后端拦截是上线前置，防止直接 API 调用绕过」**更被前端有入口这一事实加强**）／死代码留桩／存量 0 免回填

### 🔴 @backend 进度（20:05 核对）
- ✅ `26dd1ff5` api_response 注释 `PLAN_FROZEN` → `PLAN_FREEZED` 拼写订正（主单 2 的一部分）
- ❌ 三件主单主体**仍零进展**：`batch_id` 0 命中 ｜ 计数 SQL `:309` 仍是 `COALESCE(content_id, -id)` ｜
  `PlanNoOrgError`/`PlanIdentityMissingError` 0 命中 ｜ `organization_id ==` 计数 0
→ 已发出「零决策成本定稿规格」（含完整可照抄代码骨架 + 精确行号 + 验收命令 + 建议顺序 2→3→1）

### 状态
```
门禁 7/7 全绿 ✅（REAL_EXIT=0）｜ 后端 1133 passed / 34 skipped / 2 xfailed ✅
前端 222 passed / 3 skipped ✅ + build 6.52s ✅
Stripe webhook 单跑 9 passed ✅（阻塞说明第5节已过时）
PM 决策 1~22 落盘 ✅（决策22 事实层待确认修正）
HEAD 26dd1ff5
```


---

## 二十七、2026-10-27 20:55 · 契约第 7 档落地闭环 + ⚠️ 指挥官第三次自我修正（误判 @backend 停滞）

### ⚠️ 第三次自我修正：**「@backend 连续 4 轮停滞」是误判**
- 我在 20:45 用 `git status` / `git log` 判定 @backend **连续 4 轮零进展**，并写进了进展记录与对 @pm 的汇报。
- **实为误判**：用 `session_search(profile="backend")` 查其会话后确认 → 他在 **20:46 已经开始改代码**（我查询后仅 1 分钟），
  `PlanNoOrgError` / `check_and_raise` 改动**当时已在工作区**（`git status` 显示 `M` 只是因为我只查了 HEAD 附近的 log，**漏看了工作区未提交改动**）。
- ⭐ **教训（已入记忆）**：判定角色「停滞/未动手」**必须** `session_search` 查对方会话确认真实状态，
  再叠加 `git status`（含**工作区未提交改动**）与 `git log` —— **只查 git log 会漏掉正在写但未提交的工作**。
- ⚠️ 同时纠正我自己此前的一条更早的错误断言：「`find` 大小写坑」已在第二十六节记录，本节是第三次。

### ✅ 契约第 7 档 `PLAN_NO_ORG`（403）落地并通过我逐行核验
@backend `b810c6ee` + `d59c8f4d`：
- `backend/services/resource_quota.py` 新增 `PlanNoOrgError`（`AppException` 子类，**403**，`code="PLAN_NO_ORG"`）
- `check_and_raise` 的 `REASON_NO_ORG` 分支**直接 raise**（不再落 429 `PlanQuotaExceededError`）
  → 这正是我早期发现的「文案改了但 error_code 仍是 429」缺口的根治 ✅
- ⭐ **`action_map = {"publish":"发布", "website":"创建网站", "seat":"添加成员"}`** ——
  他把 feature 映射成中文动作词，**比我建议的「直接用 cn_feature」更贴合契约 `{动作}` 语义** ✅（采纳）
- `resource_quota_service.py` re-export ✅；`api_response.py` 补注释 ✅
- 门禁第 7 道仍绿（6 档校验未受影响）✅

### ⭐⭐ 一次「测试红了 → 定位根因 → 判定不是实现 bug」的高价值协作
@backend 改第 7 档后全量红 1 条：`test_free_plan_publish_rejected_with_quota_error`（断言 429 实际 403）。
- **根因**：`backend/tests/test_publishing.py:327` 用 `FakeDbManager(org_id=None, org_plan=None)` ——
  **故意用「无组织」造 free 档**。但 PM 决策 14 方案 A 落地后「无组织」= **显式 403 `PLAN_NO_ORG`**，
  **不再「回落 free」** → 该 fixture 表达方式**已过时**。
- **判定**：**测试 fixture 过时，实现正确** → 明确禁止 @backend 改断言或回退实现。
- **修法**（@qa 改，1 行 + 注释，**断言一字未动**）：
  ```python
  fake_db = FakeDbManager(org_id=1, org_plan="free")  # 有组织 + free 套餐
  ```
- **我实跑验证**：目标用例 **1 passed**；全量 **1133 passed / 34 skipped / 2 xfailed**；门禁 **7/7**（REAL_EXIT=0）✅
- @qa 已改但未提交 → **我代为提交** `2f8ead03`（逐行核验 diff 后）

### 状态
```
门禁 7/7 全绿 ✅（REAL_EXIT=0）｜ 全量 1133 passed ✅
契约第 7 档 PLAN_NO_ORG(403) 已落地 ✅
P1a 剩余：@backend —— 第 8 档 PLAN_IDENTITY_MISSING(401) + batch_id 计数口径 + 组织级 ownership
HEAD 2f8ead03
```


---

## 二十八、2026-10-27 21:30 · 门禁补第 7 档 + 组织级改造在途 + 🔴 发现「组织解析双函数不同源」隐患

### ✅ 门禁第 7 道补第 7 档 `PLAN_NO_ORG` 校验（`ac01cf65`）
新增三查（全部静态，不依赖运行时）：
1. **文案逐字**：`MESSAGE_TEMPLATES` 加第 7 档 → must 片段 `当前账号未归属任何组织` / `无法按组织额度` / `请联系管理员加入组织后重试`
2. **可达性**：`raise PlanNoOrgError(` 必须存在（防「只有类定义、零 raise」→ 整档不可达）
3. **不落 429 通道**：正则 `REASON_NO_ORG[\s\S]{0,400}PlanQuotaExceededError\(` 必须**不**命中
   （防历史上「`REASON_NO_ORG` 构造完 message 却落进频次型 429」这个真实缺陷回归）

**⭐ 失败路径自测（三变异全中，REAL_EXIT=1；还原后 0；`git diff` 空）**：
| 变异 | 门禁输出 | 退出码 |
|---|---|---|
| `raise PlanNoOrgError(` → `return PlanNoOrgError(` | ❌ 第 7 档不可达（零 raise） | **1** ✅ |
| 文案「未归属任何组织」→「未加入组织」 | ❌ 缺片段 `当前账号未归属任何组织` | **1** ✅ |
| `raise PlanNoOrgError(` → `raise PlanQuotaExceededError(` | ❌ 不可达 + ❌ 仍走 429 通道 | **1** ✅ |
→ 门禁第 8 档校验**待实现落地后再加**（按「契约先定档 → 实现落地 → 再加门禁」，避免门禁长期红）

### ✅ 第 7 档**运行时**行为核验（门禁只查静态源码，运行时另跑）
```
code = PLAN_NO_ORG ｜ status_code = 403
message = 当前账号未归属任何组织，无法按组织额度发布；请联系管理员加入组织后重试。
contract_match = True（与契约 §4.1 逐字一致）
website → …无法按组织额度创建网站… ｜ seat → …无法按组织额度添加成员…
details_keys = [contact_sales, current, limit, plan, plan_id, quota_type, upgrade_url]
```
→ **文案/状态码/details 三重对齐契约** ✅

### 🔴🔴 发现「组织解析双函数不同源」隐患（本轮最重要的发现）
| 函数 | 解析口径 | 权威性 |
|---|---|---|
| `backend/services/org_context.py:23` `get_user_org(user_id)` | **OrganizationMember 优先** → 回落 `User.organization_id`；多组织按 `joined_at` 最早 + WARNING | ✅ 决策 16 口径 |
| `backend/services/resource_quota.py:449` `get_user_org_id(db, user_id)` | **只查** `SELECT organization_id FROM users WHERE id = ?` | ❌ 不同源 |

→ **后果**：用户只在 `organization_members` 有登记、`users.organization_id` 为 NULL 时 →
  迁移回填（`d7fbddd8` 已改 `organization_members` 同源）**正确回填**，
  但**运行时** `get_user_org_id` 返回 **None** → 判定「无组织归属」→ **403 全量误拒**
  → 即「**回填对了、运行时却认不出组织**」——跨组织过滤对这类用户全部误拒。
→ **实跑评估当前影响（主库 `database/autograph_ai.db`）**：
  ```
  users 总数: 2 ｜ users.organization_id 非空: 2
  organization_members 总数: 0
  有 member 但 users.organization_id 为空: 0
  ```
  → **当前无实际影响**（两函数结果一致）→ 严重程度 **中（现在不炸，上线会炸）**
→ ⭐ **收口要求**：P1a 内**统一到一个函数**（推荐 `org_context.get_user_org`，决策 16 权威口径），
  并让 `resource_quota.get_user_org_id` 委托给它或同源改写。
  ⚠️ 注意签名差异：`resource_quota` 版接受 `db`（`db.execute_query`），`org_context` 版**自开 SessionLocal** → 需加一个接受 db 的变体或改查询方式。

### 📌 @backend 组织级改造在途（我实跑核验，函数层已正确）
`backend/routers/batch_operations.py` 在途 diff 已核验：
- 4 个函数新增 `org_id` 参数；过滤统一 `query.filter(model.organization_id == org_id)` ✅
- `org_id is None` → `raise PermissionError("无组织归属，无权删除/更新")` → **不回退用户级、不看全部数据** ✅（决策 18 硬要求）
- `validate_ids_sync` 同步改为组织级 ✅
- `publish_items` 预检用 `_real_org = org_id if org_id is not None else get_user_org_id(...)` ✅
- ⚠️ **路由层尚未取/传 org_id** → 当前所有请求 `org_id` 恒 None → 门禁 P0 基线红 4 条
  （`test_cannot_delete_other_users_record` / `test_delete_own_record_succeeds` /
   `test_partial_success_own_and_other_mixed` / `test_delete_own_record_releases_monthly_quota`
   → errors 全是「无组织归属，无权删除」）
→ 已发提醒：① 路由层取一次 org_id 透传；② **组织解析双函数必须同源**（上面第 2 条）
→ 另：`test_cannot_delete_other_users_record` / `test_partial_success_own_and_other_mixed`
  在 org_id 传上后**仍会红**（@qa fixture 里 A/B **同属组织 997_300_100**，编码的是用户级语义）
  → 决策 18 下「同组织可管理」→ **已让 @qa 改为「跨组织他人」+ 补「同组织成员可管理」正面用例**
  → **明确禁止 @backend 为让旧用例变绿而回退组织级**。

### 状态
```
门禁 7 道全绿（文案门禁含第7档）✅ ｜ 全量 1133 passed ✅（@backend 在途改造期间 P0 基线红4条，属在途）
契约第 7 档 PLAN_NO_ORG(403) 静态+运行时双核验通过 ✅
PM 决策 1~22 落盘 ✅ ｜ @frontend 完成 ✅
P1a 剩余：@backend —— 第8档(401) + batch_id 计数口径 + 组织级ownership（进行中）+ 组织解析同源统一
HEAD ac01cf65
```


---

## 二十九、2026-10-27 22:10 · ⛔ 拦截「裸 HTTPException 绕过第 7 档」+ 组织级改造已生效 + @qa 3 条红根因定位

### 🔴🔴 本轮最重要的拦截：@backend 在途代码用**裸 `HTTPException(403)` 表达「未归属任何组织」→ 绕过契约第 7 档**
`backend/routers/batch_operations.py` **4 处**（`:551` / `:613` / `:673` / `:729`）：
```python
raise HTTPException(status_code=403, detail="当前账号未归属任何组织，无法按组织额度执行此操作；请联系管理员加入组织后重试。")
```
**实跑 `backend/main.py:476-530` 的 `http_exception_handler` 确认三重后果**：
1. `error_code_map`（`:485`）把 403 映射成 **`FORBIDDEN`** → **不是 `PLAN_NO_ORG`**
2. 响应体只有 `{status, error_code, message, timestamp}` → **没有 `data` 字段**
   → 前端读不到 `data.upgrade_url` / `data.plan_id`
3. `message` 也**不等于契约文案**（契约第 7 档逐字：「当前账号未归属任何组织，无法按组织额度{动作}；请联系管理员加入组织后重试。」）
→ **等于第 7 档在这 4 个入口整档失效** → 用户看不到「请加入组织」引导。
→ **修法**：`raise PlanNoOrgError(quota_type="publish", action="发布")`（`resource_quota.py:184` 已落地，走 AppException 分支 → `PLAN_NO_ORG` + 403 + 逐字文案 + 7 字段 details）
→ 已发纠正单给 @backend。

### ✅ 门禁第 7 道加第 5 项校验（先暂存，等 @backend 修完一起提交）
新增 **[5] 第 7 档路由层可达性**：扫描 `backend/routers/*.py`，若出现
`HTTPException(` 且其后 400 字符内含「未归属任何组织」/「未加入组织」→ ❌ 失败。
**实跑命中 4 处**（`batch_operations.py:551/613/673/729`）→ `REAL_EXIT=1` ✅
→ 因 @backend 在途代码未修，**门禁改动已 `git stash` 暂存**（避免门禁长期红；PM 决策 19 顾虑 2）。

### ✅ 组织级 ownership 改造**已生效**（我实跑确认）
`backend/routers/batch_operations.py` 4 个路由均已取 org_id 并透传：
`:549` / `:611` / `:671` / `:727` → `get_user_org_id(db_manager, int(current_user["id"]))`
→ **运行时行为验证**：`test_partial_success_own_and_other_mixed` 实际返回
`{'success_count': 2, 'failed_count': 0, 'total_count': 2, 'errors': []}`
→ **同组织成员可管理** = PM 决策 18 正确落地 ✅
→ 迁移 `2026_10_27_p1a_org_ownership.py` **fresh 实跑到单 head `p1a_org_ownership_v1`** ✅（@backend 实跑）
→ 写入点补齐中：`backend/routers/content.py`、`backend/services/agent/tools/write/save_draft.py`、`backend/services/content_service.py`
（方案甲全量版：`GeneratedContent`/`CollectedData` 补 `organization_id`）

### 📌 全量测试现状（我实跑）
```
3 failed, 1130 passed, 34 skipped, 2 xfailed
FAILED test_p1a_batch_operations_auth.py::test_cannot_delete_other_users_record
FAILED test_p1a_batch_operations_auth.py::test_partial_success_own_and_other_mixed
FAILED test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota
```
**3 条红的唯一根因**（我逐行读完 fixture 定位）：`test_p1a_batch_operations_auth.py:86-101`
`_seed_users_and_orgs()` 造的用户 A(997_300_001) 与 B(997_300_002) **同属组织 997_300_100**
→ 决策 18（组织级）下 A 有权删 B 的记录 → 用例编码「用户级」语义 → **红得对**。
→ 已派 @qa 精确修法：**「越权」= 跨组织**（新增 org2 997_300_200 + 跨组织用户 C 997_300_003）
  ① 3 条用例的「他人」数据换成跨组织用户 C
  ② ⭐ **补正面用例**「同组织成员可管理」（决策 18 核心行为此前零覆盖）
  ③ `_cleanup_all()` 同步清理 org2 / C
→ 并明确禁止 @qa 为让用例变绿而把语义改成「同组织也该被拒」（与决策 18 相反）。

### ✅ `test_save_draft_success` 我实跑 → **1 passed** ✅
（@backend 改动过程中的瞬时失败，已自愈，@qa 不必处理）

### 状态
```
门禁 7 道全绿 ✅（第7道第5项校验暂存中，待 @backend 修完提交）
全量 1130 passed + 3 failed（3 条为 @qa 待改语义用例，属预期红）
@frontend 完成 ✅ ｜ PM 决策 1~23 落盘 ✅
@backend 在途：4 处裸 HTTPException 待改 PlanNoOrgError + 写入点补齐 + 迁移
@qa 在途：3 条用例改语义 + 补正面用例
HEAD 5687393c
```


---

## 三十、2026-10-28 00:50 · 第 8 档落地闭环 + 门禁补第 8 档 + ⚠️ 一次「变异自测污染工作区」事故与整改

### ✅ @backend 第 8 档 `PlanIdentityMissingError`（`503fd181`）核验通过
- 4 文件 27 行：类定义 + `publish_batch` 的 `user_id is None` 分支 429→401 + service re-export + api_response 注释
- **我实跑运行时行为**：
  ```
  code=PLAN_IDENTITY_MISSING  status=401
  message=当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。   ← 与契约逐字一致
  details={quota_type:'', limit:0, current:0, plan:'', plan_id:'', upgrade_url:'/pricing', contact_sales:None}
  ```
- **核验 `details.upgrade_url='/pricing'` 非空是否有害** → 实查前端 `error-handler.ts:482-483` 注释明确写：
  「仅升级类错误读取 data.upgrade_url——后端在 PLAN_IDENTITY_MISSING 等非升级错误里也会统一填 upgrade_url="/pricing"」
  → **前端已做边界防护** ✅；`quota_type` 在前端只出现在类型定义/注释，**不参与任何逻辑判断** ✅
  → **结论：第 8 档实现完全合格，无需返工** ✅

### ✅ 门禁第 7 道补第 8 档校验 + 第 7 档路由层绕过检测（`1fd743b1`）
新增 **[5]**：扫描 `backend/routers/*.py`，`HTTPException(` 后 400 字符内含「未归属任何组织/未加入组织」→ ❌
新增 **[6]**：第 8 档可达性（`raise PlanIdentityMissingError(`）+ `status_code=401`（**int/str 两种写法都认**）+ `error_code` 正确 + 「缺身份」分支不落 429 通道
→ `MESSAGE_TEMPLATES` 补第 8 档模板（must 三片段 + tail）

### ⭐⭐ 一次事故：变异自测**污染了真实工作区**（已完全修复）
**经过**：为验证门禁失败路径，我在工作区文件上做了 5 处临时变异（`raise`→`return`、401→403、文案漂移、落回 429、退回裸 HTTPException），用 `shutil.copy` 备份/还原。
**事故 1**：还原顺序错误 → **3 处变异残留**（`return` 顶替 `raise`、`401`→`403`、文案漂移）差点污染提交。
**事故 2**：还原动作**覆盖了 @backend 的在途改动**（`batch_publish_service.py`）。
**发现与修复**：
- 逐文件 `git diff` 确认这两个文件的 diff **100% 是我的变异残留**、无他人改动 → `git checkout --` 恢复
- 恢复后核验：`git status` 回到原状、关键行 `grep` 正确、门禁退出码符合预期
- **@backend 的在途改动完好**（`db_models.py` / `batch_publish.py` / 新迁移 `2026_10_27_p1a_publish_batch_id.py` 均未受影响）
**根因**：多人同仓并行时，备份/还原式变异自测**必然**有覆盖他人改动的风险。
**整改（已落技能）**：新建技能 `gate-script-self-test-safety`（`software-development/`）——
① 变异自测**必须**在 `shutil.copytree` 出的**隔离副本**上做；② 必须区分「门禁 bug」与「真实缺陷」；③ 还原后三重核验。

### ✅ 用隔离副本重做失败路径自测（6 变异全中，工作区零污染）
| 变异 | 退出码 |
|---|---|
| **基线（4 处改 `PlanNoOrgError`）** | **0** ✅ |
| 第 8 档文案漂移 | 1 ✅ |
| 第 8 档 401→403 | 1 ✅ |
| 第 8 档 `raise`→`return`（不可达） | 1 ✅ |
| 缺身份分支落回 429 | 1 ✅ |
| 退回裸 HTTPException（第 7 档被绕过） | 1 ✅ |
| 第 7 档零 raise（不可达） | 1 ✅ |
→ **基线 0 证明「4 处改 PlanNoOrgError 后门禁全绿」**（我实测过，不是推测）
→ **工作区 `git status` 确认零污染** ✅

### 🔍 我自己门禁的两个 bug（已修）
1. **int/str 字面量不匹配**：`re.search(r'"401"', seg)` 只认字符串 → 实现写的是 int `401,` → 误报「status_code 非 401」→ 改 `["']?401["']?\s*,`
2. **检查范围过窄**：`full` 只含 `resource_quota.py` + `resource_quota_service.py`，而 `raise PlanIdentityMissingError(` 在 `batch_publish_service.py` → 误报「第 8 档不可达」→ 检查范围补 `batch_publish_service.py`
→ **教训**：门禁误报比漏报更危险（会逼人改对代码）。任何门禁结论必须与**直接运行时探针**交叉验证。

### 📌 状态
```
门禁 7 道：6 绿 1 红（红 = @backend 4 处裸 HTTPException，已给实测通过的改法）
全量 1130 passed / 3 failed（3 条为 @qa 改语义中）
@backend 在途：4 处裸HTTPException → PlanNoOrgError + batch_id 计数口径（INTEGER + -COALESCE(batch_id,id) 兜底 + docstring 同步）
@qa 在途：3 条用例改「跨组织」语义 + 补「同组织成员可管理」正面用例
@frontend 完成 ✅ ｜ PM 决策 1~23 落盘 ✅
HEAD 1fd743b1
```


---

## 三十一、2026-10-28 01:40 · ✅ P1a 技术面收口（门禁 7/7 + 全量 1134 passed）+ batch_id 落地核验

### ✅ @backend 4 处裸 `HTTPException` → `PlanNoOrgError`（在途改完）
`backend/routers/batch_operations.py` `:551` / `:613` / `:673` / `:729` 全部改为：
```python
raise PlanNoOrgError(quota_type="publish", action="执行此操作")
```
→ **门禁第 7 道第 5 项校验转绿** ✅（我实跑 `REAL_EXIT=0`）
→ **文案核验**：`action="执行此操作"` → 「当前账号未归属任何组织，无法按组织额度执行此操作；请联系管理员加入组织后重试。」
  ⚠️ 我曾以为契约 `{动作}` 只允许三个词（发布/创建网站/添加成员）→ **实跑核验后自我修正**：
  契约 `{动作}` 是**开放占位符**，不限词；且这 4 个路由是删除/发布/更新/校验**批量操作**，
  用「发布」反而不准确 → **「执行此操作」更贴切，保留不改**。

### ✅ `batch_id` 计数口径落地核验（逐行）
| 项 | 落地 | 核验 |
|---|---|---|
| `publish_records.batch_id` | `Column(Integer, nullable=True)` | ✅ INTEGER（TEXT 会让 `-batch_id`=0 → 全批次塌成 1 次） |
| 迁移 | `p1a_publish_batch_id_v1`，`Revises: p1a_org_ownership_v1` | ✅ 单 head、存量不回填 |
| 计数 SQL | `COUNT(DISTINCT COALESCE(content_id, -COALESCE(batch_id, id)))` | ✅ 含存量兜底（否则 `COALESCE(NULL,NULL)`=NULL → 被 DISTINCT 忽略 → **存量全漏计**） |
| docstring | `:346` 已同步新口径 | ✅ 注释不再与实现相反 |
| 存量数据 | 实跑主库 `batch_id` 全 NULL | ✅ 兜底退回按行计，零回填即正确 |

**@backend 自跑三场景断言（我核对，覆盖完整）**：同批次 3 平台=1 次 ✅ / 不同批次 2 篇=2 次 ✅ / 存量 2 行各计 1 ✅ / 同 content_id 2 平台去重=1 ✅（决策 13）

### 🔴 我实跑读出的并发隐患（已派 @backend 修，最后一件）
```python
SELECT COALESCE(MAX(batch_id), 0) AS m FROM publish_records   → _batch_no = m + 1
```
→ **读-改-写** → 并发批量发布同时读到 `MAX=5` → **都拿 6** → 两个**不同批次共享同一 batch_id**
→ 计数键把它们**合并成 1 次** → **少计额度**（同组织两人同时批量发布即触发）
→ 修法（已给）：进程内单调递增 + 时间戳高位（不依赖 MAX），或 `publish_batches` 自增表（最严谨）
→ **硬约束**：同批 N 行共享同号、不同批次绝不撞号

### ✅ @qa 测试改造（12 条）—— 逐行核验，质量高
`backend/tests/unit/test_p1a_batch_operations_auth.py`（+103/-40）：
1. fixture 新增**组织 B `997_300_200` + 跨组织用户 C `997_300_003`**；A/B 同组织场景**保留**（现具正面意义）
2. `_seed_publish_record` / `_seed_generated_content` 支持 `org_id` 参数化
3. 5 条用例的「他人」改用**跨组织 C**（cannot_delete / partial_success / quota不变 / cannot_publish / forged_user_id）
4. ⭐ **新增正面用例 `test_can_delete_same_org_members_record`** —— 决策 18 核心行为（组织级可管理）**此前零覆盖**
5. `test_delete_other_record_does_not_change_quota` 补「记录应保留」断言 → 锁死「越权删→计数归零→免费版无限发布」
6. `_cleanup_all` 同步清理 org2 / C
→ **断言的成功/失败语义一字未放宽**（只精确化「他人」定义）；未删任何用例；未动 backend 实现

### ✅ 最终验收实跑（我亲自跑）
```
门禁 7 道 → ✅ 全通过（契约16/16 / 定价事实源 / 架构口径 / 测试卫生 / 预检主体 / 文案逐档 / P0基线全量）
            REAL_EXIT=0
全量 backend/tests/ → 1134 passed / 34 skipped / 2 xfailed / 0 failed
```
### 📌 状态
```
@frontend 完成 ✅ ｜ @qa 完成待提交（已通知提交，注意只 add 自己文件）
@backend 仅剩：batch_id 并发撞号（最后一件）+ 提交在途改动
PM 决策 1~23 落盘 ✅ ｜ 契约 8 档 + 门禁第7道 6 段校验 ✅
HEAD 3f771431
```


---

## 三十二、2026-10-28 02:50 · 🏁 P1a 整体收口（全绿）+ 最后两件闭环

### ✅ 决策 23 落地：组织解析唯一权威入口（`44e2bdf5`）
| 项 | 实现 |
|---|---|
| `org_context.get_user_org_by_db(db, user_id)` | 新增，**接受外部 db**（避免开第二 session）→ OrganizationMember 优先（多组织取 `joined_at` 最早）→ 回落 `users.organization_id` |
| `resource_quota.get_user_org_id(db, user_id)` | **薄委托**（仅 5 行）→ `from backend.services.org_context import get_user_org_by_db` |
| 迁移 `p1a_org_ownership` 回填 | 一并改 **organization_members 优先** → 消除「新双源」 |
| @backend 自测 | 决策 23 四态 + 优先序（users有值/仅member/users NULL/多member/并存）**五场景 ALL PASS**（含修复核心「仅 member 也认组织」） |

⚠️ **我先前给 @backend 的验收标准有误**：「`grep -c organization_members resource_quota.py` 应为 0」—— **过严**。
实际剩 4 处：`:320`/`:328` **席位计数** + docstring，与组织解析无关 → **@backend 判读正确**（他没盲从我的错误标准）✅
→ **教训**：验收标准要区分「同名但不同语义」，不能只看表名出现次数。

### ✅ `batch_id` 并发撞号修复（`a388716e`）—— 本轮最后一个技术债
**我先出铁证再派单**（不空谈理论）：`/tmp/race_probe.py` 实跑复现
```
两个并发批次拿到的号: [1, 1]   撞号? True
落库行: [(1, 1), (2, 1)]      各 batch_id 行数: {1: 2}
=> 计数键 -batch_id 后 2 行合成 1 次（少计额度）
```
**@backend 修法（比我建议的更严谨）**：
- 高 16 位**时间片**（3 小时一片，`% 65534` → 约 8.3 年不回绕）+ 低 15 位**进程内序号**（`itertools.count` + `threading.Lock`）
- **上限实测**：`65533*32768+32767 = 2,147,385,343 < 2^31-1`（Postgres INTEGER 安全）✅
- 代码注释明确写出「⚠️ 不用 MAX(batch_id)+1 —— 读-改-写竞态」**留痕** ✅
- 附注：跨进程严格唯一需独立自增表 → P1b 可换（代码内已写明）

**我的并发验收（8 线程 × 2000 次 = 16000 个号）**：
```
总取号数: 16000  唯一数: 16000  重复号: 无
范围: 1145634817 ~ 1145650816   < 2^31-1: True
结论: ✅ 16000 个号全不重复
```
### ✅ 附带：`content_id` 透传（`a388716e`）
`batch_publish.py:169` → `request.content_id` 已入 INSERT（此前硬编码 NULL）
→ 有值走「按内容去重」、None 走「按批次去重」→ **两条口径均 1 次** ✅（B 根治的接口基础就位）

### ✅ 附带：写入点补全（`f755feb2`）
- `temp_results.py:594` / `workflow_engine.py:358` —— 全仓**仅这 2 处** `INSERT INTO collected_data` → **都补了 `organization_id`** ✅ 无遗漏
- `content_service.py:253` `**content_data` 展开 → 补兜底（调用方未传时按 user 补查）
- `geo_ai_adapter.py:266/:294` 判定为**纯返回对象不入库**（无 `db.add`/persist）→ **核实正确** ✅

### ✅ 附带：action 词统一（`ea584147`）
4 路由统一 `action="发布"`（符合 `action_map` 三词）→ **接受**（我先前按路由区分的「删除/发布/更新/校验」虽更精确，但 `quota_type` 均为 `publish`，统一更符合 action_map 语义）
⚠️ 契约 `{动作}` 是**开放占位符**（不限词）—— 这一点我已实跑确认，避免以后误判。

### 🏁 P1a 最终验收（我亲自实跑）
```
门禁 7 道 → ✅ 全通过（契约/定价事实源/架构口径/测试卫生/预检主体/文案逐档/P0基线全量）
            REAL_EXIT=0
全量 backend/tests/ → 1134 passed / 34 skipped / 2 xfailed / 0 failed
alembic heads → p1a_publish_batch_id_v1 (head) 单 head
并发取号 16000 个 → 全不重复，范围 < 2^31-1
```

### 📌 P1a 提交全景
| commit | 内容 | 归属 |
|---|---|---|
| `1fd743b1` | 门禁第7道补第8档 + 路由层裸 HTTPException 检测 | 指挥官 |
| `4276595e` | P1a 技术面收口进展记录 | 指挥官 |
| `030e5d00` | 跨组织 fixture + 同组织可管理正面用例 | @qa |
| `3f5ea944` | batch_id 模型/迁移/计数SQL + 4 处 PlanNoOrgError | @backend |
| `f755feb2` | CollectedData 2 处 + ContentRepository 兜底 | @backend |
| `70811c2d` | get_user_org_id 与 org_context 同源 | @backend |
| `44e2bdf5` | 决策 23 唯一权威入口 + 迁移回填同源 | @backend |
| `ea584147` | action 词统一为契约三词 | @backend |
| `a388716e` | **并发撞号修复 + content_id 透传** | @backend |

### 📌 下一阶段（P1b）待办
1. `saved_keywords` 归属链 —— 决策 21 已否定 `project_id`；最终口径待 PM 明确（`organization_members` 首选 + 不可解留 NULL + WARNING）
2. 频次型权威源 = DB（决策 20）+ quota_engine 方案 A（`org:{id}`/`user:{id}` subject）
3. 批量发布 B 根治：批量入口必须补 `content_id`，没传则**新建 generated_content 再关联**（P1b/P2，不压 P1a）
4. `test_p1a_error_contract.py:141` 死变量 `QUOTA_DIMENSIONS` + `publish_daily` 错名 → 清理
5. 决策 19：78 条零鉴权路由 → 独立 **P0.5**
