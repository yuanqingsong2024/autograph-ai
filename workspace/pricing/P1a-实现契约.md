# P1a 实现契约（已全部拍板，照此实现，勿再问）

> 本文件是 @backend 实现 P1a 的**唯一契约速查**。内容全部已由 PM 决策 / 指挥官实跑拍板，**无待定项**（仅「月度窗口时区」一项待定，已标注做法）。
> 详细依据见 `workspace/pricing/P1-派单依据.md`（12 节）与 `workspace/pricing/PM-决策记录.md`（21 条决策）。

---

## 一、三个 checker 的签名（QA 测试已定契约，**不要改测试迁就实现**）

```python
allowed, usage, limit, reason = check_xxx_quota(db, org_id, plan_id, ...)
```

| 函数 | 必需关键字参数 | 返回 4 元组 |
|---|---|---|
| `check_website_quota` | `db, org_id, plan_id, delta=1` | `(allowed: bool, usage: int, limit: int, reason: str)` |
| `check_seat_quota` | `db, org_id, plan_id, delta=1, exclude_owner=True` | 同上 |
| `check_publish_quota` | `db, org_id, plan_id, delta=1, month_start=datetime` | 同上 |
| **`check_resource_quota`（总入口）** | `db, feature, user_id, org_id=None, delta=1` | **同 4 元组**（门禁 [14] 校验） |

> **参数名统一为 `delta`**（指挥官裁决 2026-10-27）：`delta` / `amount` 两套名字并存会致
> `TypeError: unexpected keyword argument`。契约门禁 [06] / [14] 已按此校验。
> **所有 checker（含总入口 `check_resource_quota`）一律返回 4 元组** —— 总入口是路由
> 实际调用的函数，此前门禁漏查导致它一度返回 5 元组、QA 全部解包失败。

- `usage` = 排除 OWNER 后的当前占用（席位维度）／当前计数（其余维度）
- `limit` = 该 plan 的 `max_*` 值
- `reason` = 拒绝原因（**中文、可读、不得含英文 feature 名**）
- `exclude_owner` 默认 `True`

**导入位置**（QA 的 `backend/tests/unit/test_p1a_resource_quota.py:18` 已按此 import，**必须一致**）：
```
from <你的模块路径> import check_website_quota, check_seat_quota, check_publish_quota
```
→ 建议统一放 `backend/services/quota_engine.py`（或新建 `backend/services/resource_quota.py`）。**若换模块，请在回执里明确说明，QA 会同步 import。**

---

## 二、三维判定式（逐条照抄）

### ① 席位（PM 决策 15）

```
成员行数 = organization_members 中该 org 的行数（含 OWNER+ADMIN+MEMBER，邀请即建行）
OWNER数  = 其中 role == 'owner' 的行数
usage    = 成员行数 - OWNER数
超限     = usage > max_seats
```

**PM 三个验证样例**（必须全部通过）：
```
max_seats=0，1 OWNER + 0 member   → (1-1)=0 > 0  False → 允许
max_seats=0，1 OWNER + 1 member   → (2-1)=1 > 0  True  → 拒绝
agency(10)，1 OWNER + 10 member  → (11-1)=10 > 10 False → 允许
agency(10)，1 OWNER + 11 member  → (12-1)=11 > 10 True  → 拒绝
```

**排除 OWNER（而非「发起邀请者」）的理由**：语义稳定，不随谁点邀请变化；OWNER 即创建者，与「仅保证使用者本人」对齐。

### ② 网站（PM 决策 6 + 14c）

```
计数表   = brand_profiles（有 organization_id + status）
计数条件 = 该 org 下 status == 'active' 的行数
超限     = 计数 >= max_websites   （新增前判断：已达上限则拒绝）
归档释放 = status == 'archived' 的行【不占额度】（PM 决策 14c）
```

**边界**：
- `max_websites == 0` → **拒绝第一次**创建（禁用语义）
- `max_websites == -1` → **永不拒绝**（不限语义）

### ③ 发布（PM 决策 9/13/14/14b）

```
计数表   = publish_records（PM 决策 14 方案 A：需加 organization_id + 迁移 + 存量回填）
计数口径 = 按 content_id 去重（同一 content 发到 3 个平台只计 1 次）
时间窗口 = 自然月；字段 = publish_time 优先，为空回退 created_at（PM 决策 12）
失败也消耗额度（PM 决策 12）
超限     = 已用 distinct content 数 >= max_publish_per_month
归档/重复 = 同一 content_id 不重复计
```

**边界**：
- `max_publish_per_month == 0` → 拒绝所有发布（free，**Daniel 定稿意图，勿改**）
- `max_publish_per_month == -1` → 不限月度总量，**但单批 ≤ 50 仍生效**（PM 决策 14b）

---

## 三、⚠️ role 值是小写（写错会让整组测试全假）

```python
# backend/core/organization_deps.py:30-33
class Role(str, Enum):
    OWNER  = "owner"     # 枚举类名大写，【值是小写】
    ADMIN  = "admin"
    MEMBER = "member"

# backend/models/organization_models.py:38
role = Column(String(50), nullable=False, default='member')
```

→ **必须写 `role == Role.OWNER.value`（= `"owner"`）**，**不要写 `role == "OWNER"`**（大写永远匹配不上 → OWNER数 恒为 0 → 席位额度算错）。

**「成员行数」是正确用词** —— `organization_members` **无 status 字段**，且 `organizations.py:164` **邀请时即建行**（无「待接受」态）。代码注释 / docstring / 日志 / reason 文案里**不要写「active 成员数」**。

---

## 四、错误契约（PM 决策 14d，扩展现有 handler，**不新造机制**）

位置：`backend/main.py:623` 的 `quota_exceeded_handler`（429）

```json
{
  "error_code": "QUOTA_EXCEEDED",
  "message": "免费版网站额度已用尽（1/1），升级到专业版可获得 5 个网站",
  "data": {
    "quota_type": "websites",
    "limit": 1,
    "current": 1,
    "reset_at": "...",
    "plan": "免费版",
    "plan_id": "free",
    "upgrade_url": "..."
  }
}
```

| 字段 | 要求 |
|---|---|
| `data.plan` | **中文套餐名**：免费版 / 专业版 / 代理版 / 企业版 |
| `data.plan_id` | **英文 id**：free / pro / agency / enterprise（供前端 `utils/planNames.ts` 的 `normalizePlanId` 消费） |
| `message` | **不得含任何英文 feature 名**：`website` / `websites` / `publish` / `publishes` / `seat` / `seats` / `ai_generation` 等一律不得出现（QA 对单数+复数**都**做了断言） |
| `error_code` | 保持 `QUOTA_EXCEEDED`；可扩展 `PLAN_QUOTA_EXCEEDED` / `PLAN_LIMIT_EXCEEDED` / `PLAN_FROZEN` |

**`message` 写法**：套餐名 + 当前用量 + 上限 + 升级提示。

---

## 五、未知 plan 处理（PM 决策 8b）

`backend/services/org_context.py:77-94` 的 `_normalize_plan` —— 注释说「未知一律按 free」，**实现是 `get(key, key)`** → 未知 plan 被当作「额度 0 = 禁用」。

**改为**：
1. 未知 plan → **按 free 处理**（不是额度 0）
2. **同时产生 WARNING 级日志**（QA 有 `assert any(r.levelno >= logging.WARNING ...)` 断言）

---

## 六、Stripe webhook 两个分支都要修（PM 决策 8b）

文件：`backend/services/billing/stripe_service.py`
**类名是 `BillingService`，工厂是 `get_billing_service()`（`:231`）—— 不是 `StripeService` / `get_stripe_service`。**

### ① `_handle_subscription_created`（`:184`）
```python
# 现状（错误）
org.plan = subscription.get("metadata", {}).get("plan", "pro")   # ← 默认「专业版」
```
→ 改为：metadata 无 plan / 空串 / 未知值 → **按 free + WARNING 告警**；`"pro"` / `"agency"` 等合法值照常写入。

### ② `_handle_subscription_updated`（`:189-201`）—— **同样有洞，别漏**
```python
new_plan = subscription.get("metadata", {}).get("plan")
if new_plan:      # 空串 ✅ 跳过；但未知值 "vip" ❌ 直接写入
    org.plan = new_plan
```
→ 需与 ① 同样处理未知值。

### ③ `create_subscription`（`:95`）—— **不要动**
正常路径总会带 `metadata={"org_id":..., "plan": plan}`，安全。

---

## 七、批量发布绕过（PM 决策 11，方案 1 根治）

**现状漏洞**：
- `backend/routers/batch_publish.py:60` → `backend/services/batch_publish_service._publish_to_platform` → **不写 `publish_records`** → 绕过额度
- 现有 3 个写入点：`publishing.py:162`（单篇）、`publishing.py:283`（批量）、`workflow_engine.py:472`（工作流）

**方案 1**：统一走 `publishing.py` 的写库路径，**并补齐 `content_id`**。

**QA 硬断言**：「4 个发布入口写库行数 == 实际发布次数」—— 即：**任何入口漏写 publish_records 都会被这个断言抓住。**

---

## 八、`publish_records` 加 `organization_id`（PM 决策 14 方案 A）

当前字段：`id / user_id / content_id / platform / platform_post_id / status / publish_time / response_data / error_message / created_at`
→ **缺 `organization_id`**，必须加 + 写迁移 + 存量回填。

**理由**：按用户计数会开「加人即放大额度」的口子，与 Daniel 的组织级承诺不符（agency 10 席位共享组织）。

---

## 九、并发（QA 结论，**必须做 DB 层保护，不接受裸 COUNT 竞态**）

| 环境 | 机制 | 原子性 |
|---|---|---|
| 生产 Redis | `r.eval(lua)` | ✅ 跨进程原子 |
| 内存 fallback | `asyncio.Lock` | ❌ 仅单进程 |
| SQLite 测试库 | `FOR UPDATE` | ❌ **不可用** |

→ **必须在 DB 层做保护**（唯一约束 / 条件写 / 事务隔离），不能只靠 COUNT。

**QA 确定性测法**（不要改）：
> 构造 count = limit - 1 的 DB 状态 → 连续调两次 checker → 断言第二次 False。

---

## 十、月度窗口时区（架构师 §10 已定案 → 做成**可配置**，别硬编码）

架构文档 `docs/design/architecture-pricing-p1.md` §10 已给出方案（我实跑机械校验通过）：
**方案 B（架构推荐，已采纳）** = 月度窗口基准时区做成**配置项**（env），默认值沿用现状。

→ **做成可配置**（例如 `QUOTA_MONTH_TZ`），**别硬编码 UTC，也别硬编码任何猜测**。
- 默认值 = **现状行为**（服务器本地日期），与 `quota_engine._monthly_key` 同源
  （现用 `date.today().strftime('%Y-%m')` = 服务器本地日期，**非 UTC**）
- ⚠️ **发布维度与频次型必须共用同一时区来源** —— 避免 P1a 内部再分裂成两套口径
- PM 裁决后**只改配置，不改代码**
- 后端备忘建议显式化 `Asia/Shanghai` —— 那与「默认值=现状」冲突，
  所以**做成可配置 + 默认值明确写进文档**，由部署方显式设 `Asia/Shanghai`，
  而不是写死。变更行为（AI 生成重置时刻）要记入交接文档。

---

## 十一、P1b 范围（P1a **不要**实现，避免做错）

**P1a = 网站 + 席位 + 发布（月度）** ← 你现在做的
**P1b = AI 生成 + 审计（频次型）+ 关键词存量**

三条硬约束：

| 维度 | 归属 | 机制 | error_code | HTTP |
|---|---|---|---|---|
| 网站 | P1a | DB COUNT 总量 | `PLAN_LIMIT_EXCEEDED` | **403** |
| 席位 | P1a | DB COUNT 总量 | `PLAN_LIMIT_EXCEEDED` | **403** |
| 发布（月度） | P1a | DB COUNT + 自然月 | `PLAN_QUOTA_EXCEEDED` | **429** |
| 关键词 | **P1b** | DB COUNT 总量 | `PLAN_LIMIT_EXCEEDED` | 403 |
| AI 生成 | **P1b** | `quota_engine` 频次型 | `PLAN_QUOTA_EXCEEDED` | 429 |
| 网站审计 | **P1b** | `quota_engine` 频次型 | `PLAN_QUOTA_EXCEEDED` | **429** |

**关键词为何不在 P1a**（实跑依据，四条）：
`SavedKeyword` 只有 `user_id` 无 `organization_id`（另三张关键词表 `GSCKeywordSnapshot` /
`KeywordQuickWin` / `TrackedKeyword`→`rank_tracking_configs` 也无 org 维度）；
① 从 `user_id` 反推组织**非唯一**（一人多组织 / 成员跨组织）= 数据问题非工程量问题；
② 发布维度能按组织算是因为 `organization_id` 写入时就有，`saved_keywords` 是历史存量；
③ 按用户计数会开「加人即放大额度」口子（agency 10 人×200=2000）——与决策 14 拒绝发布按用户计**同一理由**；
④ 关键词本质是用户级工具。

**关键词 P1b 必须与发布维度同批做** —— 同一 `organization_id` 归属链，
`publish_records.organization_id` 迁移是第一环，关键词迁移复用它。

**审计维度**：PM 决策 16 已定 → **纳入 P1b 拦截**（free 的「1 次审计/月」不能是空承诺），
free=1 时当月第 2 次审计 → **429 `PLAN_QUOTA_EXCEEDED`**。
审计是**频次型**（自然月、每月 1 日重置），**不是**资源总量型。

---

## 十二、归属边界

| 路径 | 归属 |
|---|---|
| `backend/services/`、`backend/routers/`、`backend/models/`、`backend/alembic/versions/` | **@backend**（你） |
| `backend/tests/` | **@qa** —— **你不可改**；若 QA 断言挡了你的合理实现，**回报指挥官裁决**，不许改断言换绿 |
| `pricing.json` / `PRICING.md` / `docs/design/architecture-pricing-p0.md` | @architect —— 你不可改 |
| `frontend/` | @frontend —— 你不可改 |

**禁止**：`git add -A` / `git commit -a`；对他人文件 checkout / reset --hard / clean；**push**。

---

## 十三、QA 当前 5 个 P1a 测试文件（我实跑最新：**6 failed / 44 passed / 1 skipped**）

| 文件 | 状态（2026-10-27 实跑） | 归属你实现的部分 |
|---|---|---|
| `test_p1a_error_contract.py` | 已全绿 ✅ | 错误契约（第四节） |
| `test_p1a_unknown_plan.py` | 已全绿 ✅ | `_normalize_plan`（第五节） |
| `test_p1a_resource_quota.py` | 5 failed / 12 passed | 三个 checker（第一、二节） |
| `test_p1a_publish_consistency.py` | 1 failed | 发布口径 + 批量入口（第七节） |
| `test_p1a_stripe_webhook.py` | 已全绿 ✅ | Stripe webhook（第六节） |

### 你要修的 5 个红灯（已派单给 @backend 与 @qa）

| 失败用例 | 定性 |
|---|---|
| `test_seat_free_max_zero_owner_only_allowed` | 席位判定式 `(成员行数 - OWNER数) > max_seats` 实现有误 |
| `test_publish_distinct_content_dedupe` | limit 期望 100 实际 **0**（plan_id / 额度查询问题） |
| `test_publish_at_limit_rejects_next` | 同上症状 |
| `test_publish_time_preferred_over_created_at` | `created_at` 回退未实现（`publish_time` 优先、空回退 `created_at`） |
| `test_publish_interception_before_action` | 批量发布服务缺 quota 预检（PM 决策 11 绕过口） |

**另有 1 条是 QA 断言写错**（`test_publish_batch_over_50_rejected`）：
断言写「agency(-1) delta=51 应允许」，与 **PM 决策 14b**「不限的是月度总量，单批上限依然生效」冲突
→ 已让 @qa 订正为「应拒绝 + reason == `BATCH_TOO_LARGE`」并引决策号，**不删断言**。

### ⚠️ 契约符合度（机械检查，当前 6/11 不符）

```bash
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_contract_check.py
```

从**你的实现源码**与 **QA 的断言源码**双向 AST 提取后比对，不符项：

```
❌ [01] 模块路径 = resource_quota.py        ← 你的文件仍叫 resource_quota_service.py
❌ [02] 返回 4 元组 (allowed, usage, limit, reason)
❌ [03] 第 3 参 = plan_id（额度内部查 pricing.json）
❌ [04] check_seat_quota 有 exclude_owner 关键字参数
❌ [06] check_publish_quota 第 5 参 = amount
❌ [08] 单批 ≤50 拦截 + BATCH_TOO_LARGE
✅ [05] month_start(datetime) / [07] limit == -1 特判 / [09] reason 枚举码
✅ [10] role 小写 'owner' / [11] delta 有默认值
```

**改完自跑，退出码必须为 0。**

### ⚠️ P0 基线：10 failed —— 至少 8 个是同一根因

`publish_records.organization_id` 的**迁移没写**（你写在了 `backend/migrations/`，
那套旧机制**不参与 `alembic upgrade head`**）。`test_raw_sql_explain.py` 点名 5 处：

```
routers/batch_publish.py:149 / publishing.py:179 / publishing.py:326
workflow_engine.py:477 / resource_quota_service.py:251
→ table publish_records has no column named organization_id
```

**为什么普通测试绿**：`backend/tests/conftest.py:69-73` 是 `alembic upgrade head` **之后**又跑
`_Base.metadata.create_all` → 模型声明的列被直接补上，**掩盖迁移缺失**。
→ 必须写 `backend/alembic/versions/` 下的标准 alembic op（带 `downgrade()`，PG 兼容），
并删掉 `backend/migrations/011_add_publish_org_id.py`（裸 sqlite3 脚本，生产是 Postgres 跑不了）。
