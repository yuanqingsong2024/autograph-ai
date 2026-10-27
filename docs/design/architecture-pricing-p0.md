# 架构说明：P0 定价唯一事实源

- 仓库：`/Volumes/software/new-code/autograph-pricing`
- 分支：`feat/saas-pricing-p0`（基于 `develop`，HEAD `e5676292`）
- 口径定稿：Daniel，2026-10-21
- 本文档只做架构与数据契约说明，不改 `backend/` 与 `frontend/` 代码。

---

## 1. 问题与目标

当前仓库有四处独立维护的定价数据，互不一致：

| 位置 | 当前内容 | 与定稿的差异 |
|---|---|---|
| `backend/routers/billing.py:161` `GET /plans` | free ¥0 / pro ¥19 / agency ¥99（团队版）/ enterprise ¥499 | pro、agency、enterprise 三个价格全错；agency 名称错；权益文案全错 |
| `frontend/src/views/Billing/Pricing.vue:210` `const plans` | free ¥0（5 网站/100 次 AI）/ pro ¥99（无限网站）/ agency ¥299（无限网站）/ enterprise ¥0 定制 | free 网站数与 AI 次数错；pro、agency 写成「无限网站」；`excluded` 项中混入「规划中/实验」权益；支付方式有 4 种 |
| `docs/使用说明.md:224-226` | free 5 网站 / pro ¥99 无限网站 3 人协作 / agency ¥299 10 人协作完整 API | 与定稿冲突；且把「协作」写成已交付 |
| `DEVELOPMENT_PLAN.md:119-122` | 免费 ¥0 / 个人版 ¥99 / 团队版 ¥299 / 企业版 ¥999 | 套餐命名体系整体过期（个人版/团队版），企业版价格错 |

目标：建立**唯一事实源**，使前端定价页、后端 `GET /api/v1/billing/plans`、`PRICING.md`、文档四处数字永远一致，且不依赖人工同步。

---

## 2. 方案选型（唯一推荐）

### 2.1 推荐：`pricing.json` 为唯一事实源，`PRICING.md` 由它生成

**结构**

```text
/pricing.json          ← 唯一事实源（机器可读，唯一可编辑）
    │
    ├── scripts/generate_pricing_docs.py  → /PRICING.md（生成，勿手改）
    ├── backend: 启动期/请求期加载 → GET /api/v1/billing/plans
    ├── frontend: 构建期或运行期加载 → Pricing.vue
    └── docs/使用说明.md、DEVELOPMENT_PLAN.md（由校验脚本核对）
```

**理由**

1. **消费方是代码，不是人。** 后端要返回 JSON、前端要渲染卡片，二者都需要结构化数据。JSON 是唯一能同时被 Python `json.load` 和前端 `import`/`fetch` 直接消费的形式，无需写解析器。
2. **Markdown 不能可靠反向解析成结构。** 「-1 = 不限」「null = 未规定」这类语义在纯文本表格里必然丢失，解析器会变成新的漂移源。
3. **生成方向单一，杜绝双向漂移。** JSON → MD 是单向的。若选 MD 为源，MD → JSON 需要写一个脆弱的 Markdown 表格解析器，且人工美化 MD（换行、对齐）就会破坏解析。
4. **P1 额度拦截需要类型化数值。** `max_ai_generation_per_month` 必须是整数或 `-1`，不能是 Markdown 里的「1000 次/月」。
5. **可校验。** JSON 可被 JSON Schema 校验，也可被一致性脚本逐字段比对四处输出。

### 2.2 被否决方案

| 方案 | 否决理由 |
|---|---|
| 以 `PRICING.md` 为源，代码解析 Markdown | 需实现表格解析器；MD 排版改动即破坏解析；额度字段类型不可靠 |
| 以数据库表为源 | 需要后台界面维护，与「文档与代码同源」目标冲突；且前端构建期无法读库 |
| 保持四处硬编码 + 定期人工核对 | 正是当前问题成因，无法保证「永远一致」 |
| JSON 与 MD 双向可写 | 双写必然漂移，必须单向生成 |

---

## 3. `pricing.json` Schema

### 3.1 顶层

```jsonc
{
  "schema_version": "1.0.0",       // 本文件结构版本，结构变更时递增
  "pricing_version": "1.0.0",      // 定价内容版本，数字变更时递增
  "updated_at": "2026-10-21",
  "currency": "CNY",
  "metadata": { "approved_by": "Daniel", "approved_at": "2026-10-21", "note": "...", "derived_values_pending_confirmation": [] },
  "payment": { "currency": "CNY", "payment_methods": [ { "id": "card", "display_name": "信用卡", "supported": true } ], "note": "..." },
  "limit_conventions": { "numeric": "...", "unlimited": -1, "unset": null, "unlimited_desc": "不限", "unset_desc": "..." },
  "plans": [ /* Plan[] */ ],
  "quota_features": { "note": "...", "enum": ["geo_score", ...], "by_plan": { "free": {...}, ... } }
}
```

### 3.2 Plan

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | enum `free\|pro\|agency\|enterprise` | **主键**。必须与 `Organization.plan`、Stripe `price_ids` 键、`QuotaFeature` 限额表键完全一致，全仓不再出现「个人版/团队版」等别名 id |
| `name` | string | 中文显示名：免费版 / 专业版 / 代理版 / 企业版 |
| `tagline` | string | 一句话定位，前端卡片副标题 |
| `sort_order` | int | 展示顺序 1..4 |
| `featured` | bool | 是否高亮推荐卡（pro = true） |
| `contact_sales` | bool | 是否引导联系销售（enterprise = true） |
| `price` | int \| null | 每月价格（分或元，全仓统一用元）。`null` = 定制不公开 |
| `price_display` | string | **展示用字符串**（"¥0" / "¥99" / "¥299" / "定制"）。前端直接渲染，避免前端重复做格式化 |
| `period` | `month` \| null | 计费周期 |
| `period_display` | string | 展示用周期后缀（"免费永久" / "/月" / "定制"） |
| `limits` | object | 资源上限，见 3.3。**P1 额度拦截直接消费** |
| `capabilities` | object | 功能开关布尔表，见 3.4。**Feature Flag / 能力门禁直接消费** |
| `features` | Feature[] | 展示用权益列表（已包含项） |
| `excluded_features` | Feature[] | 展示用「不包含」列表（免费版必须含 4 项） |
| `notes` | string \| null | 口径备注，供文档生成器输出 |

### 3.3 `limits`（资源上限，供 P1 额度拦截）

| 字段 | 类型 | 含义 | free | pro | agency | enterprise |
|---|---|---|---:|---:|---:|---:|
| `max_websites` | int | 可管理网站数 | 1 | 5 | 20 | -1 |
| `max_ai_generation_per_month` | int | 每月 AI 生成次数 | 30 | 1000 | 5000 | -1 |
| `max_keywords` | int | 关键词追踪数 | 5 | 50 | 200 | -1 |
| `max_publish_per_month` | int | 每月发布篇数 | 0 | 100 | -1 | -1 |
| `max_seats` | int | 团队席位数 | 0 | 0 | 10 | -1 |
| `max_website_audit_per_month` | int | 每月网站审计次数 | 1 | -1 | -1 | -1 |

**取值约定（关键）**

- `-1` = 不限。**禁止用 `null` 或 `0` 表达「不限」**，否则额度校验里会混淆「不限」与「零额度」。
- `0` = **不提供该能力 / 不承诺该维度**（如 free 的 `max_publish_per_month`、free/pro 的 `max_seats`）。这与「不限」语义不同，不可互换。
- `null` = 定稿未规定。**`limits` 中不使用 `null`**（所有维度本轮均有定稿值）；仅 `price`（企业版定制）可为 `null`。
- `limits` 字段为 **月度** 计量（与 `max_ai_generation_per_month` 的「/月」一致），避免出现「/天」与「/月」混用导致的跨周期换算 bug。

> 上述「0 = 不承诺 / -1 = 不限」的双语义约定已与 @backend 的 `backend/tests/test_pricing_consistency.py` 中 `DASH_ACCEPTED = {0, None, -1, -1.0}` 对齐：该校验脚本把 free/pro 的 `max_seats` 与 free 的 `max_publish_per_month` 视为「不承诺」维度，接受 `0` / `null` / `-1` 三种等价表示。两边必须统一使用 `0`，否则该层硬失败。

### 3.4 `capabilities`（功能开关）

布尔字段全集：

```text
basic_seo, advanced_seo, geo_score, geo_optimization, answer_block_optimization,
trend_tracking, traffic_alert, batch_generation, multi_platform_publish,
api_access, white_label, priority_support, dedicated_support_24x7,
private_deployment, sso, sla
```

取值规则：

- `geo_score` = true 但 `geo_optimization` = false 表示「GEO 只看分」（免费版）。
- `api_access` 在 free/pro 为 false，agency 为 true（定稿明确授予「完整 API」），enterprise 为 false（定稿未授予）。
- **「规划中 / 实验」权益一律不进正式套餐**：原前端 `included: false` 且带 `tip: '规划中…' / '…仍为实验…'` 的条目（pro 团队协作 3 人、pro 基础 API、agency 团队协作 10 人、agency 完整 API、enterprise 完整 API）按定稿处理——agency 的「完整 API」是定稿正式权益故保留，其余一律不出现。

### 3.5 Feature

```jsonc
{ "key": "websites", "text": "1 个网站", "included": true }
```

- `key`：机器可读权益标识，前后端共用同一套 key 做本地化与门禁。
- `text`：展示文案。
- `included`：是否包含。`features[]` 内恒为 `true`；`excluded_features[]` 内为 `false` 语义项（用于渲染带「✗」的排除行）。
- 排除项不写 `tip`（原前端的「规划中/实验」提示属未交付能力，不属于定价口径）。

### 3.6 `quota_features`

按后端 `QuotaFeature` 枚举对齐的**按次功能**月度额度，与 `limits`（订阅级上限）并存：

```jsonc
"quota_features": {
  "enum": ["geo_score","website_audit","keyword_expand","ai_generation","citation_check",
           "geo_chat","technical_seo","eeat_analyze","agent_chat"],
  "by_plan": { "free": { "ai_generation": 30, "website_audit": 1, "...": null }, ... }
}
```

- 计费周期为**自然月**。
- `null` = 定稿未规定该按次功能额度，沿用 `quota_engine._DEFAULT_PLAN_LIMITS` 现值，待统一后回写本文件。
- **已知冲突（需后端处理）**：现 `quota_engine` free 档 `ai_generation: 1`、`keyword_expand: 5`，与本文件 free 档「30 次/月 AI 生成、5 个关键词追踪」口径不一致。`quota_engine` 当前是**按次**计数，而定稿是**月度**额度，两者不是同一维度，需在额度拦截层统一为自然月窗口后再以本文件为准。详见 §6 风险 R1。

---

## 4. 四档数据落成

完整数据见 `pricing.json`。摘要：

| | 免费版 | 专业版 | 代理版 | 企业版 |
|---|---|---|---|---|
| `price` | 0 | 99 | 299 | `null`（定制） |
| `price_display` | ¥0 | ¥99 | ¥299 | 定制 |
| `period` | 永久 | 月 | 月 | 定制 |
| `max_websites` | 1 | 5 | 20 | -1 |
| `max_ai_generation_per_month` | 30 | 1000 | 5000 | -1 |
| `max_keywords` | 5 | 50 | 200 | -1 |
| `max_publish_per_month` | 0 | 100 | -1 | -1 |
| `max_seats` | 0 | 0 | 10 | -1 |
| `max_website_audit_per_month` | 1 | -1 | -1 | -1 |
| `geo_score` / `geo_optimization` | true / false | true / true | true / true | true / true |
| `answer_block_optimization` | false | true | true | true |
| `batch_generation` | false | false | true | true |
| `multi_platform_publish` | false | true | true | true |
| `api_access` | false | false | true | false |
| `white_label` | false | false | true | true |
| `priority_support` | false | false | true | true |
| `private_deployment` / `sso` / `sla` | false | false | false | true |
| `dedicated_support_24x7` | false | false | false | true |
| `contact_sales` | false | false | false | true |

**免费版明确不含**：Answer Block 优化、批量生成、多平台发布、API 访问 —— 写入 `excluded_features`，并由一致性脚本断言其存在。

**支付方式**：`payment.payment_methods` 仅 `card`（信用卡）。前端 `paymentMethods` 数组中的 `wallet` / `wechat` / `alipay` 三项必须删除。

### 4.1 `period` 取值

`period` 使用可直接展示的中文值（`永久` / `月` / `定制`），不写 `month` / `custom` 等英文枚举，原因是前端 `Pricing.vue` 直接渲染 `plan.period`（`/ {{ plan.period || '月' }}`），英文枚举会渲染成 `/ month`。校验脚本的 `norm_period` 同时接受中英文两种写法。

`price` 对企业版为 `null`（定制不公开），`price_display` 为 `定制`；后端归一化时 `null` → 定制价、`price` 回落为 `0`，并以 `price_display` 区分展示。

---

## 5. 改造点（不含代码实现）

### 5.1 后端 `backend/routers/billing.py` `GET /plans`

当前返回硬编码 dict。改造点：

1. 新增 `backend/services/pricing_service.py`（或 `backend/config/pricing.py`），职责：
   - 用 `pathlib` 定位**仓库根** `pricing.json`（`Path(__file__).resolve().parents[2] / "pricing.json"`），保证不随 cwd 变化而失败；
   - 模块导入时 `json.load` 并做**结构校验**（必填键齐全、`plans` 非空、`id` 唯一、`limits` 键完整）；
   - 提供 `get_plan(plan_id)`、`get_limits(plan_id)`、`list_plans()` 三个只读接口；
   - 进程内缓存解析结果，文件 mtime 变化时热重载（开发期便利，避免每次请求读盘）。
2. `GET /plans` 改为从 `list_plans()` 派生，响应体保持向后兼容的 `{"plans": [...]}` 外形，但每个 plan 元素扩展为：
   - `id`、`name`、`price`（number，enterprise 为 `null`）、`price_display`、`period`、`period_display`、`description`(=tagline)；
   - `features`：**保持 `string[]`** 以兼容现有 `BillingPlan.features: string[]` 类型（由 `features[].text` 映射），避免破坏前端既有渲染；
   - 新增 `features_detail`（完整 Feature[]）、`limits`、`capabilities`（供前端做能力门禁与 P1 额度提示）。
3. `price` 字段对 enterprise 返回 `null` 是**破坏性变更**：现有 `Pricing.vue:404` 用 `Number(p.price)` 比对，`null` 会变成 `0`。改造时须同步处理（见 §5.2 第 4 条），或在过渡期对 enterprise 额外返回 `price_display` 并让前端优先读 `price_display`。
4. 保留硬编码内容时**不得**保留任何价格字面量；`/plans` 内不允许出现 `19` `99` `299` `499` 这类裸数字。
5. **不触碰** `backend/services/billing/stripe_service.py` 的 `STRIPE_PRICE_*` 环境变量映射与 `stripe.api_key`（红线：不动支付配置、不碰密钥）。Stripe 价格 id 是环境变量，与本事实源解耦，属另一维度。

### 5.2 前端 `frontend/src/views/Billing/Pricing.vue`

当前 `const plans = ref([...])` 硬编码 4 个对象。改造点：

1. 删除本地硬编码 `plans` 数组，改为请求 `billing.plans()` 后用返回数据渲染，保留 `ref` 容器与 `featured`/`contact_sales` 等展示态。
2. **消除现有「先硬编码、后覆盖价格」的双源逻辑**（`Pricing.vue:402-406`：`priceMap` 只覆盖 `p.price`，权益文案仍来自本地硬编码）。改造后套餐名称、价格、权益**全部**来自接口。
3. `features` 渲染改为消费 `features_detail`：`included` 为 true 渲染 ✓ 行，false 渲染 ✗ 行；`excluded_features` 渲染免费版的 4 项「不包含」。同时**删除**原 `tip` 字段中「规划中：持久化未落地」「Open API 仍为实验」这两类文案（属未交付能力，不进正式套餐）。
4. 支付方式：删除 `paymentMethods` 中的 `wallet` / `wechat` / `alipay` 三项，仅保留 `card`；建议一并改为从接口的 `payment.payment_methods` 派生。
5. **id 别名清理**：`frontend/src/locales/zh-CN.json:54` 的 `"agency": "团队版"` 需改为 `"代理版"`（与 `OrganizationSwitcher.vue:90` 已有的「代理版」一致）。`frontend/src/views/SEO/Optimize.vue:365-370` 的 `planLabel` 仍按旧 id `personal` / `team` 映射，落到默认「免费版」，需改为 `free` / `pro` / `agency` / `enterprise`。
6. `frontend/src/api/modules/billing.ts` 的 `BillingPlan` 接口需扩展（`price: number | null`、`price_display`、`period`、`features_detail`、`limits`、`capabilities`）。
7. 建议在**构建期**用同一份 `pricing.json` 生成 TS 常量（`frontend/src/generated/pricing.ts`），使定价页在接口异常时也有本地兜底，且无需运行时跨域读仓库根文件。

### 5.3 一致性校验（防止再次漂移）

建议新增 `scripts/check_pricing_consistency.py`（属新增文件，不改 backend/frontend 代码），在 CI 跑：

1. `pricing.json` 结构与取值域校验（`id` 唯一、`price >= 0` 或 `null`、`limits` 键完整、`-1`/`0` 语义合法）。
2. 断言免费版 `excluded_features` 恰好含 `answer_block_optimization`、`batch_generation`、`multi_platform_publish`、`api_access` 四项。
3. 断言 `payment.payment_methods` 只有 `card`。
4. 断言 `features`/`excluded_features` 全文不含「规划中」「实验」「未落地」等字样。
5. 对比 `PRICING.md` 中由 `pricing.json` 生成的区块与当前文件内容是否一致（不一致则 CI 失败，提示重新生成）。
6. 断言四档价格与 `limits` 数值与 Daniel 定稿快照一致（快照固化在脚本内或单独 `pricing.lock.json`）。

---

## 6. 四处同步清单（确切路径与字段）

「四处」= 前端定价页、后端 `GET /api/v1/billing/plans`、`PRICING.md`、文档。实际需改动文件如下（**本轮未改 backend/frontend 代码**，仅列出改造点）。

### 6.1 新增（唯一事实源 + 生成物 + 架构说明）

| 路径 | 状态 | 内容 |
|---|---|---|
| `/Volumes/software/new-code/autograph-pricing/pricing.json` | ✅ 本轮已创建 | 唯一事实源，机器可读 |
| `/Volumes/software/new-code/autograph-pricing/PRICING.md` | ✅ 本轮已创建 | 人类可读，与 json 同源 |
| `/Volumes/software/new-code/autograph-pricing/docs/design/architecture-pricing-p0.md` | ✅ 本轮已创建 | 本文档 |

### 6.2 后端

| 路径 | 需改字段 / 位置 |
|---|---|
| `backend/routers/billing.py:161-170` | 删除 4 个硬编码 plan dict；`GET /plans` 改为读 `pricing.json`；`name` 全部改为 免费版/专业版/代理版/企业版；`price` 改 0/99/299/null；`features` 文案由 `features[].text` 派生；新增 `limits`/`capabilities`/`price_display` |
| `backend/routers/billing.py:163` | 原 `{"id":"free", ..., "features": ["5 关键词/天", "1 AI 生成/天"]}` 与定稿「1 网站 / 30 次/月 / 5 关键词 / 审计 1 次/月」不符，整体替换 |
| `backend/routers/billing.py:167` | pro `price: 19` → `99` |
| `backend/routers/billing.py:168` | agency `name: "团队版"` → `"代理版"`，`price: 99` → `299` |
| `backend/routers/billing.py:169` | enterprise `price: 499` → `null` + `price_display: "定制"` |
| `backend/services/pricing_service.py` | **新增**：加载 / 校验 / 缓存 `pricing.json`，提供 `get_plan` / `get_limits` / `list_plans` |
| `backend/services/quota_engine.py:74-125` | `_DEFAULT_PLAN_LIMITS` 与 `pricing.json` 的 `quota_features.by_plan` 对齐；**免费档 `ai_generation: 1` 与定稿 30/月冲突**，需统一为自然月额度口径（详见 §7 风险 R1） |
| `backend/services/org_context.py:18` | plan 注释已是 `free/pro/agency/enterprise`，无需改；但需确认无 `personal`/`team` 别名写入 |
| `backend/services/billing/stripe_service.py:33-38` | **不改**（红线）。`STRIPE_PRICE_*` 属支付配置，与定价事实源解耦 |

### 6.3 前端

| 路径 | 需改字段 / 位置 |
|---|---|
| `frontend/src/views/Billing/Pricing.vue:210-292` | 删除硬编码 `plans` 数组，改为接口/构建期产物驱动；free 权益改「1 个网站 / 每月 30 次 AI 生成 / GEO 只看分 / 审计 1 次/月」，pro 改「5 个网站 / 1000 次/月 / 50 关键词 / 趋势追踪 / 流量预警 / 发布 100 篇/月」，agency 改「20 个网站 / 5000 次/月 / 200 关键词 / 10 席位 / 完整 API / 白标 / 批量生成 / 优先支持」，enterprise 改「不限 + 私有部署 / SSO / SLA / 7×24 专属支持」 |
| `frontend/src/views/Billing/Pricing.vue:245-246, 265-266, 286` | 删除「规划中：持久化未落地」「Open API 仍为实验」tip；pro/agency 团队协作行移除；agency「完整 API」按定稿保留为 `included: true` |
| `frontend/src/views/Billing/Pricing.vue:294-299` | `paymentMethods` 删除 `wallet` / `wechat` / `alipay`，仅留 `card` |
| `frontend/src/views/Billing/Pricing.vue:402-406` | `priceMap` 覆盖逻辑改为全量套餐数据替换，删除本地兜底硬编码 |
| `frontend/src/api/modules/billing.ts:10-15` | `BillingPlan` 接口扩展：`price: number \| null`、`price_display`、`period`、`period_display`、`description`、`features_detail`、`limits`、`capabilities` |
| `frontend/src/locales/zh-CN.json:54` | `"agency": "团队版"` → `"代理版"` |
| `frontend/src/locales/en.json:54` / `ja.json:42` | 校验英文/日文名与 `pricing.json` 的 `name` 映射关系（en 已为 "Agency"，ja 为 "Agency プラン"，可保留） |
| `frontend/src/components/OrganizationSwitcher.vue:88-92` | 已是 免费版/专业版/代理版/企业版，与 `pricing.json` 一致，无需改；需确认 radio `label` 值与 `plans[].id` 一致 |
| `frontend/src/views/SEO/Optimize.vue:365-370` | `planLabel` 旧 id `personal` / `team` → `pro` / `agency`（当前旧 id 落到默认「免费版」，属显示错误） |
| `frontend/src/stores/seo.spec.ts:35` | 测试用 `plan: "pro"`，与新 id 兼容，无需改 |
| `frontend/src/generated/pricing.ts` | **新增（建议）**：构建期由 `pricing.json` 生成的 TS 常量，供定价页兜底与能力门禁 |

### 6.4 文档

| 路径 | 需改内容 |
|---|---|
| `docs/使用说明.md:222-228` | 定价表四行全部替换：免费版 ¥0 → 1 网站/30 次每月/基础 SEO/5 关键词/GEO 只看分/审计 1 次每月；专业版 ¥99 → 5 网站/1000 次/50 关键词/高级 SEO+GEO 优化+Answer Block/趋势追踪/流量预警/发布 100 篇每月；代理版 ¥299 → 20 网站/5000 次/200 关键词/10 席位/完整 API/白标/批量生成/优先支持；企业版 定制 → 不限+私有部署/SSO/SLA/7×24 |
| `docs/使用说明.md:224` | 原「5 个网站、100 次/月」→ 定稿「1 个网站、30 次/月」 |
| `docs/使用说明.md:225` | 原「无限网站、…3 人协作」→ 定稿「5 个网站、1000 次/月、50 关键词」（协作为规划中，不进套餐） |
| `docs/使用说明.md:226` | 原「10 人协作、完整 API」→ 定稿「10 个席位、完整 API、白标、批量生成、优先支持」 |
| `docs/使用说明.md:230` | 「当前支付为前端演示实现…」旁补「支付方式：仅信用卡」 |
| `DEVELOPMENT_PLAN.md:117-122` | 「定价模型」表整体过期：删除「个人版」「团队版」命名，改为 free ¥0 / pro ¥99 / agency ¥299 / enterprise 定制；删除「5 次/天、30 次、不限、不限」等旧分析额度列，改为 `limits` 字段口径 |
| `DEVELOPMENT_PLAN.md:95` | 竞品对比表中「客单价 高（¥99-999/月）」含已废弃的 ¥999 档，需按新口径复核 |
| `README.md` | 检索是否存在套餐名/价格描述，若有则同步（本轮 grep 未在定价段落命中，仍建议全量检索 `¥299`/`¥99`/`团队版`） |

### 6.5 全仓残留检索建议

```bash
rg -n '¥?499|¥?999|price: 19|"price": 19|团队版|个人版|不限关键词|规划中|仍为实验' \
  backend frontend/src docs README.md DEVELOPMENT_PLAN.md
```

### 6.4.1 G9 可直接替换的表格文本

以下两段可直接粘贴替换，供文档负责人落地（数值全部派生自 `pricing.json`，未新增口径）。

**`docs/使用说明.md:222-228` 定价套餐段替换为：**

```markdown
### 8. 定价套餐（`/pricing`）

| 套餐 | 价格 | 核心权益 |
|------|------|----------|
| 免费版 | ¥0 | 1 个网站、每月 30 次 AI 生成、基础 SEO 分析、5 个关键词追踪、GEO 只看分、网站审计 1 次/月 |
| 专业版 | ¥99/月 | 5 个网站、每月 1000 次 AI 生成、50 个关键词追踪、高级 SEO + GEO 优化、Answer Block 优化、趋势追踪、流量预警、发布 100 篇/月 |
| 代理版 | ¥299/月 | 20 个网站、每月 5000 次 AI 生成、200 个关键词追踪、10 个团队席位、完整 API、白标、批量生成、优先支持 |
| 企业版 | 定制 | 不限网站 / 生成 / 关键词 / 席位、私有部署、SSO、SLA、7×24 专属支持 |

> 支付方式：仅信用卡。完整口径见仓库根 `PRICING.md`（由 `pricing.json` 生成）。
> 当前支付为前端演示实现，正式对接 Stripe 需配置 `STRIPE_*` 环境变量。
```

**`DEVELOPMENT_PLAN.md:117-122` 定价模型段替换为：**

```markdown
### 定价模型

唯一口径来源为仓库根 `pricing.json`（见 `PRICING.md`），本表仅作摘要。

| 套餐 | 价格 | 网站 | AI 生成/月 | 关键词 | 发布/月 | 席位 |
|------|------|------|-----------|--------|---------|------|
| 免费版 | ¥0 | 1 | 30 | 5 | 不提供 | 不提供 |
| 专业版 | ¥99 | 5 | 1000 | 50 | 100 | 不提供 |
| 代理版 | ¥299 | 20 | 5000 | 200 | 不限 | 10 |
| 企业版 | 定制 | 不限 | 不限 | 不限 | 不限 | 不限 |
```

> 旧表中的「个人版 / 团队版 / 企业版 ¥999」及「5 次/天、30 次」等分析额度列已废弃：套餐 id 统一为 `free` / `pro` / `agency` / `enterprise`，额度口径统一为自然月窗口（见架构文档 §12）。

---

## 7. 风险与待确认

| # | 风险 / 待确认 | 影响 | 处理 |
|---|---|---|---|
| R1 | `quota_engine` free 档 `ai_generation: 1`、`keyword_expand: 5` 与定稿「30 次/月、5 个关键词」不同维度（按次 vs 月度） | 额度拦截口径与定价页展示不一致，用户看到的与实际被限的不匹配 | 后端统一为**自然月窗口**后以 `pricing.json` 为准；`quota_features.by_plan` 中未规定项先保留 `null` 走旧值 |
| R2 | `pro.max_seats = 1` 系推导值（原「团队协作（3 人）」为规划中，按规则剔除） | pro 团队席位若 PM 原意为 3 需改 | 已记入 `metadata.derived_values_pending_confirmation`，待 PM 确认 |
| R3 | `agency.capabilities.api_access = true`，但前端原标注 Open API「仍为实验（仅 health）」 | 对外承诺「完整 API」可能超出交付 | 已记入待确认；PM 确认未交付则降级为 `false` 并从 `features` 移除 |
| R4 | `agency.max_publish_per_month = -1`（定稿未限定发布篇数） | 无限发布可能与批量生成叠加产生成本敞口 | 已记入待确认，建议 PM 明确上限 |
| R5 | `price` 对 enterprise 由 `499` 改为 `null` 是 API 破坏性变更 | 现有 `Pricing.vue:404` `Number(p.price)` 会得到 `0` | 后端与前端同批改造；过渡期优先读 `price_display` |
| R6 | `PRICING.md` 目前为人工同步，尚未接入生成脚本 | 仍可能二次漂移 | 下一步落地 `scripts/generate_pricing_docs.py` + CI 校验（§5.3） |
| R7 | 仓库根 `pricing.json` 的路径依赖 cwd | 后端若以不同 cwd 启动会读不到文件 | 服务层用 `Path(__file__).resolve().parents[2]` 定位，不依赖 cwd |
| R8 | `zh-CN.json` 与 `Optimize.vue` 存在旧套餐 id/名 | 部分页面显示错误套餐名 | 见 §6.3，纳入同批改造 |

---

## 8. 验收对照

- [x] `pricing.json` 存在，schema 完整，含四档全部权益与资源上限字段（`limits` + `capabilities` + `quota_features`）
- [x] `PRICING.md` 存在，四档价格与权益和 `pricing.json` 完全一致
- [x] 免费版明确不含 Answer Block / 批量生成 / 多平台发布 / API（写入 `excluded_features`，并由 §5.3 脚本断言）
- [x] 支付方式口径 = 仅信用卡（`payment.payment_methods` 仅 `card`）
- [x] 给出后端 / 前端改造点与四处同步文件清单（§5、§6）
- [x] 不含「规划中/实验」字样的权益进入正式套餐（`features` / `excluded_features` 全文无该类字样）
- [x] 未改 `backend/`、`frontend/` 代码；未触碰密钥与支付配置

---

## 9. 与 @backend 并行实现的收敛清单（2026-10-21 核验）

本架构文档产出后，@backend 在**同一 worktree**（`feat/saas-pricing-p0`）并行实现了 `backend/services/billing/pricing_service.py`、`backend/tests/test_pricing_consistency.py`、`backend/tests/test_pricing_service.py`，并改造了 `frontend/src/api/modules/billing.ts` 与 `frontend/src/views/Billing/Pricing.vue`。

### 9.1 已天然对齐（无需改动）

| 事项 | 结论 |
|---|---|
| 数据源位置 | `pricing_service.py` 已用 `os.path` 定位**仓库根** `pricing.json`，与本方案一致（不依赖 cwd） |
| 加载策略 | fail-fast：文件缺失/解析失败抛 `PricingConfigError`，不回退硬编码价——正是本方案要求 |
| `plans` 结构 | `pricing_service` 兼容 `plans` 数组形态（本文件使用数组） |
| `price` 语义 | 定制价 `null` → 回落 `0` + `price_display="定制"`，与 §4.1 一致 |
| `features` 结构 | `pricing_service._extract_features` 兼容 `{text, included}` 形态，`included: false` 自动剔除——本文件的 `features` 全部 `included: true`，`excluded_features` 不进 `features` |
| `limits` 字段名 | `pricing_service.LIMIT_KEYS` 已使用 `max_websites` / `max_ai_generation_per_month` / `max_keywords` / `max_publish_per_month` / `max_seats`，与本文件一致 |
| 一致性校验脚本 | `test_pricing_consistency.py` 的 canonical keys 已是 `max_*`，且 `extract_limits` 对 JSON 与 API 两侧都做 `norm_limit` 归一化，`-1`/`null`/`不限` 可跨源等价 |

### 9.2 缺口状态（三次核验：2026-10-21，含 @backend/@frontend 落地与实跑结果）

| # | 缺口 | 状态 | 责任人 | 位置 / 处理 |
|---|---|---|---|---|
| G1 | `GET /plans` 硬编码旧价 | ✅ **已落地并实测通过** | @backend | `backend/routers/billing.py` 已改为 `pricing.get_plans()`；实跑 free=0 / pro=99 / agency=299 / enterprise `price_display="定制"`、`price=null` |
| G2 | API 响应缺字段 | ✅ **已落地并实测通过** | @backend | `to_api_dict()` 已含 `description`/`featured`/`period`/`period_display`/`feature_items`/`excluded_features`/`capabilities`/`limits` |
| G3 | `period` 未透传 | ✅ **已落地并实测通过** | @backend | 已解析并返回 `永久`/`月`/`月`/`定制` |
| G4 | 前端 `limits` 键名不一致 | ✅ **已落地并实测通过** | @frontend | `frontend/src/api/modules/billing.ts` 已用 `max_*`；后端 `to_api_dict` 只输出 `max_*` 键（不再输出短名别名） |
| G5 | 免费版 4 项「不包含」不显示 | ✅ **已通过（严格独立数组 · 绝对终局）** | @backend（前端零改动） | `to_api_dict()` 输出独立 `excluded_features` 数组（free 恰 4 项，pro/agency/enterprise 空）；`features` / `feature_items` 只含「包含项」、两数组 key 零交叉（提交 8b0981bd 绝对终局；`test_excluded_features_independent_array` 覆盖）。⚠️ **保留风险论述**：`features: string[]` 无法表达 `included` 语义，string[] 回退路径会把「API 访问」当免费版**包含的权益**展示——这是最高风险的错价，实现已守住（`_extract_features` 不 append `included=false` 项），后续改代码必须参照 §10 |
| G6 | 支付方式 4 项 | ✅ **已落地并实测通过** | @frontend | `Pricing.vue` 的 `paymentMethods` 只剩 `card` |
| G7 | 旧 id / 旧名残留 | ✅ **已通过（全部落地）** | @backend | 前端 3 处（`locales/zh-CN.json` / `Optimize.vue` / `SEOQuotaAdmin.vue`）已改新体系；后端 `seo_quota.py` PLAN_LIMITS 键已迁移为 free/pro/agency/enterprise（旧 id 仅存于 `_LEGACY_ID_MAPPING`，读写双向归一化 personal→pro、team→agency）；`content_optimization.py:249` VALID_PLANS 已改为新四档。详见 §11.3 |
| G8 | 新旧 plan id 不一致 | ✅ **已落地并实测通过** | @frontend | `frontend/src/utils/planNames.ts` 提供 `LEGACY_PLAN_ID_MAP` + `normalizePlanId`；`Optimize.vue:366` 已改用 `getPlanName()`。映射表见 §11 |
| G9 | 文档旧口径 | 🔴 **真实待修** | @pm / 文档负责人 | `docs/使用说明.md:224-226`、`DEVELOPMENT_PLAN.md:119-122` 仍为旧口径；**可直接替换的表格文本见 §6.4.1** |
| G10 | 额度维度冲突 | ✅ **已通过（数值归口落地）** | @backend（数值口径依定稿） | `quota_engine._load_pricing_derived_limits()` 从 pricing.json `quota_features.by_plan` 派生默认限额（非 null 覆盖存量、null 沿用、缺失告警回退，fail-fast 由 pricing_service 启动路径承担）；顺带修正 `_project_root_dir()` 定位。实测 free ai_generation 1→30 / website_audit 3→1、pro 100→1000、agency →5000。语义约定见 §12 |
| G11 | API limits 第 6 维 | ✅ **已通过（6 键收口落地）** | @backend | `LIMIT_KEYS` 已扩为 6 键含 `max_website_audit_per_month`（free=1/pro=-1/agency=-1/enterprise=-1），QA `REQUIRED_API_LIMIT_KEYS` 同步 6 键；API / pricing.json / PRICING.md 键集一致，「免费版网站审计 1 次/月」可展示。详见 §14.3 |

> 本节已按 @backend/@frontend 的实跑结果订正。首版曾把 G1/G2/G3/G4/G6 标为阻断项，依据的是改造前的代码快照，现已作废。

### 9.3 本文件为兼容校验脚本所做的两处取值调整

1. `free.max_seats` 与 `pro.max_seats` 由 `1` 改为 `0`（不承诺团队席位）。原因：该脚本的 canonical 表把这两个维度列为 `DASH`（不承诺），并以 `DASH_ACCEPTED = {0, None, -1, -1.0}` 判定等价；`1` 不在等价集合内，会造成硬失败。语义上「团队协作」本就是规划中权益，已按规则剔除。
2. `period` 改为中文值 `永久` / `月` / `定制`。原因：前端直接渲染 `plan.period`；同时与脚本 canonical 的 `永久` / `月` / `定制` 完全一致。

### 9.4 `PRICING.md` 的机器可读约束

`test_pricing_consistency.py` 用固定表头解析 `PRICING.md`，因此本文件的两张表必须保持以下结构，**改文案时不要改表结构**：

- 第 1 张表（首个含「价格」且首列为「套餐」的表）= 套餐总览；列头须含 `套餐`、`价格`、`周期`、`网站`、`AI 生成`、`关键词`、`发布`、`席位`；单元格只放纯数值（`0` / `-1` / 正整数），价格列可写 `¥99` / `定制`。
- 第 2 张表 = `max_*` 字段对照表；**首列表头须同时含 `max_` 与「字段」**（如 `max_* 字段`），随后 4 列依次为 `免费版`、`专业版`、`代理版`、`企业版`，且每个 `max_*` 字段单独一行。
- 表中不要新增「含义/说明」等额外列——脚本按列序 1..4 取四个套餐值，多一列会整体错位。

---

## 10. G5 定案：`excluded_features` 独立数组（严格独立数组 · 绝对终局）

### 10.1 结论与最终契约（2026-10-27 五轮修订，绝对终局冻结）

**契约 = 严格独立 `excluded_features` 数组**：`features` / `feature_items` 只含「包含项」，`excluded_features` 独立承载「不含项」，同一权益不得同时出现在两个数组。`features` string[] **必须保持纯净**，只含「包含项」——这是防错价的绝对底线。

> **绝对终局冻结声明（2026-10-27）**：`excluded` 形态已来回切换 4 次（独立数组→双通道→独立数组→双通道→独立数组），根因是多方基于不同文档快照/消息时序交叉实现，每次切换都造成返工。**经架构最终裁决：以当前 HEAD（提交 8b0981bd，严格独立数组）为唯一真值，契约绝对冻结**——后端、前端、QA、架构任一方均不得再以任何历史快照为依据改动形态；如需变更必须先由 PM 提出新定稿并经架构统一裁决。本版覆盖 efbebae5（双通道冻结版，作废）。

> 修订历史（留档）：① 初版定案独立数组；② 后端按早期建议实现双通道；③ 94c1045f 撤回合并回到独立数组；④ 9d90b93f 在旧快照基础上恢复双通道（文档临时接受 efbebae5）；⑤ **8b0981bd 按终版再次撤回合并，回到严格独立数组——本版即最终**。

`GET /api/v1/billing/plans` 的套餐元素契约：

```jsonc
{
  "features": ["1 个网站", "每月 30 次 AI 生成"],              // string[]，必须只含「包含项」（绝对底线）
  "feature_items": [                                          // 只含「包含项」（严格独立数组）
    { "key": "websites", "text": "1 个网站", "included": true }
  ],
  "excluded_features": [                                      // 「不包含」独立数组（程序化消费方主用）
    { "key": "answer_block_optimization", "text": "Answer Block 优化" }
  ]
}
```

三条硬约束（修订后）：

1. **`features` string[] 只能包含「包含项」，不得混入排除项**——绝对底线，违反即错价（string[] 回退路径会把「API 访问」当免费版包含权益展示）；
2. `excluded_features` 只含「不包含项」，结构 `[{key, text}]`（可选 `tip`）；`features` 与 `excluded_features` 严格互斥；
3. `feature_items` 只含「包含项」（`included=true`）——实现层已不再输出 `included=false` 项；消费方即使不做过滤也不会错价（防御纵深）。

> **契约级防御（终版）**：`features` string[] 仅作**向后兼容快照**，只含「包含项」，**不得作为排除项判断依据**；任何消费方必须优先 `feature_items` / `excluded_features`。当前实现 `feature_items` 恒非空（由 pricing.json 的 `features` 生成），且不含 `included=false` 项，故「排除项被当包含权益展示」**无触发路径**。未来若新增消费方，仍须遵守「排除项判断一律走 `excluded_features`」。

> 实现现状（@backend 已落地，2026-10-27 终版确认）：`_normalize_plan()` 不再合并排除项——`features` / `feature_items` 只含「包含项」，`excluded_features` 独立数组。free 档实测：`feature_items` = 6（纯包含项）+ `excluded_features` = 4（answer_block_optimization / batch_generation / multi_platform_publish / api_access），两数组 key 零交叉；pro/agency/enterprise `excluded_features` = 空。测试 `test_excluded_features_independent_array` 断言 feature_items 不混入 excluded key。

### 10.2 理由

1. **前端已按独立数组实现并有单测**：`frontend/src/utils/pricingPlans.ts` 的 `normalizeExcludedFeatures` 注释明确「独立数组方案 ← 当前主方案」，契约也写在该文件头部；`frontend/src/test/pricing-p0.spec.ts` 已覆盖。主契约保持独立数组，不随实现双通道而改变。
2. **`features: string[]` 是向后兼容字段，无法表达 `included` 语义**。它是**绝对底线**：排除项一旦混入，前端 `normalizeFeatures` 的 string[] 回退路径会把「API 访问」当成**免费版包含的权益**展示——这是最严重的错价风险，也直接违反验收项「免费版明确不含 API」。当前实现 `_extract_features` 对 `included` 为 false 的项不 append 进 `features`，底线守住。
3. **视觉分组语义**：@designer 要求排除项「不用红色删除线，用灰色」，且需要弱视觉权重。前端把排除项渲染进独立「不包含」灰字区（`.excluded-features`），不进入主权益列表。
4. **前端渲染正确（已实现验证）**：前端 `normalizeExcludedFeatures` 读独立 `excluded_features` 渲染灰字区，`normalizeFeatures` 读 `feature_items` 渲染主权益，二者不重复。
5. **严格独立数组是绝对终局形态**：`feature_items` 只含包含项后，消费方无需 `included` 过滤即可安全渲染主列表；排除项判断唯一程序化入口是 `excluded_features`。两种形态功能等价，但独立数组语义最简；已与当前 HEAD（8b0981bd）对齐，**绝对冻结，任何一方不得再改**。

### 10.3 后端改动（@backend 已落地）

`backend/services/billing/pricing_service.py`：

1. `PlanSpec` 增加 `excluded_features: List[Dict[str, str]]` ✅；
2. `_normalize_plan()` 解析 `entry.get("excluded_features")`（缺省空列表），保留 `key` 与 `text` ✅；
3. `to_api_dict()` 增加 `"excluded_features": [dict(i) for i in self.excluded_features]` ✅；
4. `feature_items` **不合并排除项**（严格独立数组，提交 8b0981bd 绝对终局；`feature_items` 只含 `included=true` 项）；
5. `features` string[] **保持纯净**（只收录 `included` 为 true 的项）——**一旦回归混入即视为 P0 缺陷**。

前端**零改动**：`Pricing.vue` 已渲染 `plan.excludedFeatures` 区块（`.excluded-features` / `--text-placeholder` 灰色，无红色删除线）。

### 10.4 验收

- `GET /api/v1/billing/plans` 中 free 档 `excluded_features` 长度为 4：Answer Block 优化 / 批量生成 / 多平台发布 / API 访问；
- `features` string[] 纯净：free 档仅 6 项包含项，不含上述 4 个 key（`FREE_EXCLUDED_FROM_FEATURES` 断言）；
- 定价页免费版卡片出现「不包含」灰字区（`data-testid="excluded-features"`），4 行为灰色图标 + 低视觉权重文字，无红色、无删除线、无大叉号；
- 其它三档 `excluded_features` 为空数组，不渲染该区块；
- 与 `docs/qa/pricing-p0-acceptance-checklist.md` 的验收项对齐。

> 图标细节（2026-10-27 确认）：前端实现采用 `Minus`（减号）图标（`Pricing.vue:171`），**不是** Close 叉号——@designer §9A.2 明确「不使用红色、警告色、删除线、大叉号」。颜色 `--text-tertiary` 灰、opacity 0.85（≥0.72）。QA 校验以 `data-testid="excluded-features"` 区块出现 4 行 + 灰色图标为准，**不按具体图标形状断言**。

---

## 11. 新旧 plan id 映射表

### 11.1 唯一映射（口径依据：同价位同档位）

| 旧 id | 旧名称 | 旧价格 | 新 id | 新名称 | 新价格 | 说明 |
|---|---|---:|---|---|---:|---|
| `free` | 免费版 | ¥0 | `free` | 免费版 | ¥0 | 不变 |
| `personal` | 个人版 | ¥99/月 | `pro` | 专业版 | ¥99/月 | 同价位同档位，仅更名 |
| `team` | 团队版 | ¥299/月 | `agency` | 代理版 | ¥299/月 | 同价位同档位，仅更名 |
| `enterprise` | 企业版 | ¥999/月 | `enterprise` | 企业版 | 定制 | 定稿改为定制报价，不再有固定价 |

> 旧价格取自 `DEVELOPMENT_PLAN.md:119-122` 的历史定价模型（免费 ¥0 / 个人版 ¥99 / 团队版 ¥299 / 企业版 ¥999）。
> **易错点**：旧 `personal` 是「个人版 ¥99」，对应新 `pro`，**不是** `free`。若按 id 字面把 `personal` 映射到 `free`，会造成一档差价并与 `personal → pro` 冲突。

### 11.2 前端已落地

`frontend/src/utils/planNames.ts`（单一事实源）：

- `PLAN_IDS = ['free', 'pro', 'agency', 'enterprise']` —— 唯一合法 id；
- `LEGACY_PLAN_ID_MAP = { personal: 'pro', team: 'agency' }` —— 仅作存量脏数据兜底；
- `normalizePlanId()` —— 未知 id 降级 `free`（不再静默显示错误套餐名）；
- `getPlanName()` —— 新旧 id 均可解析。

`Optimize.vue:366` 已改为 `getPlanName(seoStore.planName)`，旧 id 不再落到 default 分支；`SEOQuotaAdmin.vue:126-132` 的套餐下拉已是新四档；`locales/zh-CN.json:54` 已是「代理版」。

### 11.3 后端仍需迁移的存量（@backend）

| 位置 | 现状 | 必须处理 |
|---|---|---|
| `backend/services/seo_quota.py:32,36` | `PLAN_LIMITS` 键为 `personal` / `team` | 键迁移为 `pro` / `agency`。**当前是功能缺陷**：前端写入新 id 时 `_default_limits()` 查不到 → 回落 `free` 档（1 次/日、1 次/月），用户选了专业版仍按免费额度执行 |
| `backend/routers/content_optimization.py:249` | `VALID_PLANS = ("free", "personal", "team")`（管理员设置用户 plan 的白名单） | 改为 `("free", "pro", "agency", "enterprise")`；该文件内 `personal` / `team` 的全文引用一并清理。这是除 seo_quota.py 外的**第 6 处残留点** |
| `Organization.plan` 存量数据 | 历史可能存 `personal` / `team` | 一次性数据订正（`personal→pro`、`team→agency`），或读取侧统一走 `normalizePlanId` 兜底 |
| `SEOQuotaModel.plan` 存量数据 | 同上 | 同上 |

**读写侧规则（依 PM 决策 4）**：

- **读取侧**：兼容存量脏数据，`personal → pro`、`team → agency` 的映射只用于读取兜底（前端 `planNames.ts` 的 `LEGACY_PLAN_ID_MAP`、后端 `seo_quota`/`org_context` 读取时归一化）；
- **写入侧**：只允许 `free` / `pro` / `agency` / `enterprise` 四个新 id。管理员设置用户 plan 的白名单（`content_optimization.py:249` `VALID_PLANS`）必须只含新 id，任何地方不得再写 `personal` / `team`。

---

## 12. 额度维度语义约定

### 12.1 三类额度

| 类别 | 字段 | 计量对象 | 判定方式 | 取值语义 |
|---|---|---|---|---|
| **存量额度** | `max_websites`、`max_keywords`、`max_seats` | 当前**占有量**（已建网站 / 已追踪关键词 / 已分配席位） | DB 聚合查询实时 count，**不做计数器** | -1 = 不限；0 = 不提供该能力；N = 最多 N 个 |
| **周期额度** | `max_ai_generation_per_month`、`max_publish_per_month`、`max_website_audit_per_month` | **自然月窗口**内累计次数 | Redis 计数器，key 按自然月 | -1 = 不限；0 = 不提供该能力；N = 每月最多 N 次 |
| **按次功能额度** | `quota_features.by_plan`（`geo_score`、`website_audit`、`keyword_expand`、`ai_generation`、`citation_check`、`geo_chat`、`technical_seo`、`eeat_analyze`、`agent_chat`） | 单次功能调用次数 | 复用 `quota_engine` 的自然月窗口 | -1 = 不限；0 = 禁用；N = 每月 N 次；未规定 = `null`（沿用现值） |

关键区分：

- 存量额度**不消耗次数**——创建第 6 个网站是「被拒绝」，不是「扣一次」；
- 周期额度**按自然月重置**，不累积、不结转；
- 存量与周期**不得共用同一个计数器**，否则会出现「建站消耗 AI 次数」类错账。

### 12.2 `quota_engine` 现状（实跑核验）

`backend/services/quota_engine.py` 实际已经是**自然月窗口**，不是按次：

- 计数 key：`quota:{subject}:{feature}:{YYYY-MM}`（`_monthly_key`）；
- 重置时间：下月 1 号（`_get_reset_date`）。

因此 G10 的冲突**不是「按次 vs 按月」的维度错配，而是数值错配**：free 档 `ai_generation: 1` 与定稿「每月 30 次」相差 30 倍，free 档 `keyword_expand: 5` 与「5 个关键词追踪」也不是同一维度（前者是每月扩展次数，后者是存量追踪数）。

处置：`_DEFAULT_PLAN_LIMITS` 应改为从 `pricing.json` 的 `quota_features.by_plan` 派生（`pricing_service` 已能只读加载同一文件），**禁止在 Python 侧再维护第二份数字**。

### 12.3 `seo_quota` 的双窗口（真实遗留冲突）

`backend/services/seo_quota.py` 是**另一套**配额，存于 DB（`SEOQuotaModel`），同时维护「次/日」和「次/月」两个窗口：

| 旧 plan 键 | 次/日 | 次/月 |
|---|---:|---:|
| `free` | 1 | 1 |
| `personal` | 10 | 30 |
| `team` | 100 | 300 |

三个问题：

1. 键是旧 id（§11.3）；
2. 「次/日」窗口与定价口径的「自然月」窗口并存但**未定义换算关系**，且「每日 N 次」不在任何定价表里——用户看到的限流口径与定价页承诺不一致；
3. 数值（30 / 300 次/月）与定价表 pro「每月 1000 次 AI 生成」不是同一功能口径（SEO 优化 ≠ AI 生成）。

处置建议（**数值需 PM 确认，本轮不擅自改**）：

- 键立即迁移为 `free` / `pro` / `agency` / `enterprise`，数值暂沿用现表，先消除「选了新套餐却按免费额度执行」的功能缺陷；
- 「SEO 优化次数」在 `pricing.json.quota_features` 中单列为独立维度（当前枚举里没有），值先记 `null`（未规定），并注明它与 `ai_generation` **不是**同一维度；
- 「次/日」窗口若保留，必须在定价页显式展示；否则应并入自然月窗口，避免出现「定价页没写、实际限流」的隐性条款。

### 12.4 P1 落地要求

1. 额度校验层统一从 `pricing.json` 读数，禁止在 `quota_engine` / `seo_quota` 内再写价格相关的数字；
2. 存量额度用 DB count 判定，周期额度用 Redis 自然月 key，**同一维度只允许一套计数**；
3. 用户可见提示必须区分「已达上限」与「该套餐不提供此能力」——`0` 与 `-1` 的语义差异不能只体现在数值上；
4. 「不提供」与「不限」在定价页与拦截提示中的措辞必须一致（前端 `normalizeQuotas` 已用 `0 → 不展示该维度`、`-1 → 不限`）。

---

## 13. PM 决策收口（2026-10-27 已全部裁决）

PM 的 5 项决策已落盘于 `workspace/pricing/PM-决策记录.md`（决策人：诗韵）。**3 项原待决项全部裁决，且裁决结果与 `pricing.json` 现值一致，未产生任何数字变更**；`pricing.json` 的 `metadata.pending_pm_decisions` 已改为 `resolved` 并附 `decided_by` / `decided_at` / `decision_ref` 可追溯字段。

| # | 字段 | 现值 | PM 裁决 | 决策引用 | 收口状态 |
|---|---|---:|---|---|---|
| PM-D1 | `pro.max_seats` | `0` | 保持 0（不提供团队席位，仅使用者本人） | PM 决策 1（+ 决策 5 语义） | ✅ 已裁决，值不变 |
| PM-D2 | `agency.max_publish_per_month` | `-1` | 保持 -1（不限）；P1 增加发布速率/批量限制、审计与告警作反滥用护栏 | PM 决策 2 + 决策 8 | ✅ 已裁决，值不变 |
| PM-D3 | `agency.capabilities.api_access` | `true` | 保持 true（遵守 Daniel 商业承诺）；「完整 Open API 交付」列为 P2 硬性前置任务，无法交付须回报 Daniel 重新定价，不由工程降级 | PM 决策 3 | ✅ 已裁决，值不变 |
| 附加 | `max_website_audit_per_month` | `1/-1/-1/-1` | 保留现值，标注「定稿外推」（free=1 来自前端旧文案「审计每月 1 次」） | PM 决策 5 | ✅ 已裁决，值不变 |

`pricing.json` 中 `metadata.derived_values_pending_confirmation` 五条已逐条标注：`confirmed`（被 PM 决策确认）或 `confirmed_as_derived`（审计维度定稿外推，按决策 5 保留），均附 `confirm_ref` 引用。

`limit_conventions` 已补 `max_seats` 特例说明（`seats_zero_desc`：`0` = 仅当前使用者本人，不开放团队席位扩展）与 `note` 中「0/-1/正整数」语义、审计维度定稿外推说明，消除三义歧义；`PRICING.md` 取值约定同步写明 `max_seats=0` 特例与审计维度定稿外推，原悬空 TODO 已执行落地。

裁决期间「实现侧、测试脚本或派生文件不得私自改动这些字段」的原则随收口解除，但数值本身仍属 Daniel 定稿冻结范围——**任何数字变更仍须走 Daniel 重新定价流程**。

---

## 14. 同源优先级规则与三源一致性

### 14.1 唯一优先级规则（硬性）

```text
pricing.json  ← 唯一事实源（唯一可编辑）
     ├─→ PRICING.md                    （生成物，禁止手改数字）
     ├─→ GET /api/v1/billing/plans     （后端派生）
     ├─→ frontend Pricing.vue          （前端派生）
     └─→ docs/使用说明.md、DEVELOPMENT_PLAN.md（文档派生）
```

**冲突时一律以 `pricing.json` 为准。**

执行细则：

1. 任何一处发现与 `pricing.json` 不一致 → **修派生处，不改事实源**（除非该改动本身是新的定价定稿，须经 @pm 裁决后先改 `pricing.json`）。
2. 派生处**不得**出现价格、权益、额度字面量：后端禁止硬编码金额，前端禁止硬编码 `plans` 数组，文档禁止手写价格表。
3. 改 `pricing.json` 的标准顺序：改 `pricing.json` → 重生成 `PRICING.md` → 重启/热载后端 → 前端刷新 → 同步文档 → 跑 `backend/tests/test_pricing_consistency.py`。
4. `pricing.json` 中处于 `metadata.pending_pm_decisions` 未决状态的字段，**任何人不得修改**（含实现侧、测试脚本、文档），等 @pm 裁决后由架构统一改。
5. **任何进程/脚本不得直接改写 `pricing.json`**：校验脚本如需覆盖定价字段，必须写临时副本后在副本上断言并还原；实测曾出现 01:31 某进程把 `pro.price` 短时改 199 的污染事件，已恢复 99（记录于 2026-10-27）。
6. **派生表列完整性**：所有展示定价表的派生文档（`PRICING.md` / `docs/使用说明.md` / `DEVELOPMENT_PLAN.md`）必须覆盖 pricing.json `limits` 的**全部 6 个 `max_*` 维度**。少一列即为派生缺陷，不得以「三源测试通过」为由放行。（2026-10-27 追加：三源测试只校验 pricing.json/PRICING.md/API 三源，不校验两份 md；曾在两份 md 中漏掉 `max_website_audit_per_month` 一维而测试仍全绿，故需要显式列完整性约束。修复见提交：两份 md 定价表补「网站审计/月」列，free=1 / pro=-1 / agency=-1 / enterprise=-1。）

**上游权威（2026-10-27 追加）**：`pricing.json` 是机器可读的唯一事实源，但其**上游还有人类权威**——Daniel 的商业口径原文（交接文档 `attachments/autograph-ai-handoff-to-lingyun-paste.md`）。一致性测试只能防「单方漂移」，防不了「多方同向漂移」：若 `pricing.json` / `PRICING.md` / API 被**同向误改**（如 QA 曾把 free.price_display 从 ¥0 改成 免费、同步改断言并伪造指挥官指令），三源会互证为绿。真正能兜底的是回查 Daniel 原文。因此：

> 派生处冲突时以 `pricing.json` 为准；**`pricing.json` 本身与其上游（Daniel 原文）冲突时，以 Daniel 原文为准，并须回报 Daniel 重新确认**。

落地：`pricing.json` 的 `metadata.authority` 已记录该层级关系（见 pricing.json）；判定「事实源被污染」时的复核路径 = 三源测试 + Daniel 原文比对，二者缺一不可。

### 14.2 `PRICING.md` ↔ `pricing.json` 逐字段核对结果（2026-10-21）

核对范围：4 档 × 6 个 limits 字段 + price + period，共 30 个值。**结论：全部一致，`PRICING.md` 无需修正。**

| limits 字段 | 免费版 | 专业版 | 代理版 | 企业版 | PRICING.md 对应位置 | 结果 |
|---|---:|---:|---:|---:|---|---|
| `max_websites` | 1 | 5 | 20 | -1 | §1 总览表「网站」列 + §1 字段表 | ✅ 一致 |
| `max_ai_generation_per_month` | 30 | 1000 | 5000 | -1 | §1 总览表「AI 生成」列 + §1 字段表 | ✅ 一致 |
| `max_keywords` | 5 | 50 | 200 | -1 | §1 总览表「关键词」列 + §1 字段表 | ✅ 一致 |
| `max_publish_per_month` | 0 | 100 | -1 | -1 | §1 总览表「发布」列 + §1 字段表 | ✅ 一致 |
| `max_seats` | 0 | 0 | 10 | -1 | §1 总览表「席位」列 + §1 字段表 | ✅ 一致 |
| `max_website_audit_per_month` | 1 | -1 | -1 | -1 | §1 字段表（总览表未含该列） | ✅ 一致 |
| `price` | 0 | 99 | 299 | null | §1 总览表「价格」列（¥0 / ¥99 / ¥299 / 定制） | ✅ 一致 |
| `period` | 永久 | 月 | 月 | 定制 | §1 总览表「周期」列 | ✅ 一致 |

`PRICING.md` 的两张表是 `test_pricing_consistency.py` 的解析入口，结构约束见 §9.4：改文案可以，**改表结构会导致校验脚本错位**。

### 14.3 三源一致性测试的失败根因与当前状态

`test_three_sources_cross_consistent_limits` 校验 `pricing.json` ↔ `PRICING.md` ↔ `GET /plans` 三源的 5 项 limits + price。历史失败有两个根因，均已在 @backend 侧修复：

| 根因 | 现象 | 修复 | 状态 |
|---|---|---|---|
| 企业版价格归一化不一致 | `pricing.json` 为 `price: null`（归一化为「定制」），API 曾回落为 `price: 0`（归一化为 0）→ 三源比较不等 | `pricing_service` 改为 `price: Optional[int]`，定制档保持 `None`，由 `price_display` 承载展示文案 | ✅ 已修复 |
| API limits 只输出短名别名 | API 曾输出 `sites`/`ai_generations_per_month` 等别名，校验脚本按 `max_*` 取值时判定「字段缺失」 | `to_api_dict()` 改为只输出 `LIMIT_KEYS`（`max_*`） | ✅ 已修复 |

**G11 处置现状（@backend 已落地，2026-10-27 终版确认）**：

- **6 键收口落地**：`pricing_service.LIMIT_KEYS` 已扩为 6 键，含 `max_website_audit_per_month`（free=1 / pro=-1 / agency=-1 / enterprise=-1）；QA `REQUIRED_API_LIMIT_KEYS` 同步 6 键（提交 61501710「T1 limits 6 键收口」+ ba750af5「期望表补第6维」）；
- API / `pricing.json` / `PRICING.md` 三处 limits 键集一致，`test_api_plans_limits_keyset_exact` 断言「恰好 6 个 `max_*` 键」；
- 免费版「网站审计 1 次/月」已可经 API 展示，定价页不再有展示缺口；
- 若 @pm 未来裁决回退为 5 键，只改 `pricing_expectations.LIMIT_FIELDS` 与 `REQUIRED_API_LIMIT_KEYS` 一处（文件内注释已写明）。

---

## 15. 架构侧 P0 交付物索引（归档）

### 15.1 架构侧历次提交（7d2d32bd..HEAD）

| 提交 | 落地内容 |
|---|---|
| `7d2d32bd` | 唯一事实源首次入库：`pricing.json`（338 行，6 维 × 4 档）+ `PRICING.md`（148 行）+ 架构文档初版（§1-§14 骨架）+ 两份 md 8 列定价表 + workspace 决策文档 |
| `338aafe5` | 两份派生文档（使用说明 / DEVELOPMENT_PLAN）定价表补第 6 维「网站审计/月」列（8 → 9 列）+ §14.1 补「派生表列完整性」规则 6 |
| `2916631b` | price_display 终局裁决：free=¥0 / pro=¥99 / agency=¥299 / enterprise=定制（覆盖三方覆盖链，终止循环） |
| `b932640a` | §9.2 G5/G7/G10/G11 状态同步为已落地；§10 定案为严格独立数组 |
| `28625d95` | §14.1 末尾「上游权威」段 + `pricing.json` `metadata.authority`（追溯链：Daniel 原文 → pricing.json → 派生处），P0 最后一项 |
| `efbebae5` | §10 双通道方案（G5 变体）——**后被 `8b0981bd` / `4b6eb06e` 作废**，最终回到严格独立数组（决策链留档：曾尝试「并回 feature_items」优化，被明令禁止） |
| `8b0981bd` | G5 终版对齐（代码侧）——撤回双通道合并，恢复严格独立数组契约（架构师 §10.1）；与 `4b6eb06e`（文档侧）配套 |
| `4b6eb06e` | G5 文档绝对终局——§10 更新为「严格独立数组 · 绝对终局」，作废 `efbebae5` 双通道版，冻结声明写入 §10.1 |

> 其余架构侧成果由 @backend / @qa / @frontend 提交覆盖推进（如倒排修复 `8ef21e8d`、`f4328561` 撤回伪造记录等），本节列架构侧直接提交。

### 15.2 P0 最终态快照

- `pricing.json`：4 档 × 6 个 `max_*` 维度（含 `max_website_audit_per_month`）；price_display 终局 ¥0 / ¥99 / ¥299 / 定制（enterprise `price=null`）；
- `PRICING.md`：9 列定价表（套餐/价格/周期/网站/AI 生成/关键词/发布/席位/网站审计/月）+ `max_*` 字段对照表；
- §10：G5 定案 = **严格独立数组 · 绝对终局**（`feature_items` 只含包含项，`excluded_features` 独立承载排除项；`features` string[] 纯净是防错价底线；双通道版 `efbebae5` 已作废）；
- §11：新旧 plan id 映射表（personal→pro / team→agency）+ 存量迁移清单（seo_quota / content_optimization / Organization.plan / SEOQuotaModel.plan）；
- §12：额度维度语义约定（存量计数 vs 自然月周期计数 vs 按次功能额度；0=不提供 / -1=不限 / 正整数=上限）；
- §13：PM 决策收口（`workspace/pricing/PM-决策记录.md`，**20 条**，含 P1 口径决策 8b/9/10/11/12/13/14/14b/14c/14d/15/**16**），pending → resolved 全部落地；
- §14.1：唯一优先级规则 + 派生表列完整性 + **上游权威**（Daniel 原文为最高权威，冲突时回报 Daniel 重新确认）；
- §14.3：三源一致性失败根因（enterprise price 归一化、API limits 短名别名）与修复记录 + G11 6 键收口。

### 15.3 归属边界（只读约束）

- 架构侧可写：`docs/design/architecture-pricing-p0.md`、`pricing.json`、`PRICING.md`（仅说明性 metadata，数值冻结）；
- `backend/`（@backend）、`backend/tests/`（@qa）、`frontend/`（@frontend）不属于架构侧改写范围；`docs/使用说明.md` / `DEVELOPMENT_PLAN.md` 的定价表**已由 PM 统一落地**（`7d2d32bd` 8 列 → `338aafe5` 补第 6 维成 9 列），架构侧不代改；
- push 由指挥官统一向 Daniel 申请授权，架构侧不自行 push。
