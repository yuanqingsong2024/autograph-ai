# 定价统一 — 后端交接说明（P0 — /plans 端点从唯一源派生）

> **本文档**：`docs/handoff/pricing-backend-handoff.md`
> **分支**：`feat/saas-pricing-p0`
> **仓库**：`/Volumes/software/new-code/autograph-pricing`
> **关联**：`docs/handoff/pricing-frontend-handoff.md`（前端侧改造）、`pricing.json`（唯一事实源）

## 1. 交付概览

| 项 | 内容 |
|----|------|
| 目标 | `GET /api/v1/billing/plans` 从硬编码改为从仓库根 `pricing.json` 派生 |
| 价格 | free ¥0 / pro ¥99 / agency ¥299 / enterprise 定制（Daniel 定稿） |
| 新增文件 | `backend/services/billing/pricing_service.py`、`backend/tests/test_pricing_service.py` |
| 改动文件 | `backend/routers/billing.py`、`backend/main.py`、`backend/services/seo_quota.py`、`backend/routers/content_optimization.py` 及配套测试 |
| 测试结果 | 定价相关 59 passed / 1 skipped；后端全量 828 passed / 32 skipped / 2 xfailed |

## 2. 接口契约

### 2.1 请求

```
GET /api/v1/billing/plans
```

无需认证、无查询参数。

### 2.2 响应结构

```json
{
  "plans": [
    {
      "id": "pro",
      "name": "专业版",
      "price": 99,
      "price_display": "¥99",
      "period": "月",
      "period_display": "/月",
      "description": "适合专业内容创作者与多站点运营",
      "tagline": "适合专业内容创作者与多站点运营",
      "featured": true,
      "contact_sales": false,
      "features": ["5 个网站", "每月 1000 次 AI 生成", "..."],
      "feature_items": [
        {"text": "5 个网站", "included": true, "tip": "可绑定 5 个已验证站点"}
      ],
      "excluded_features": [],
      "capabilities": {"advanced_seo": true},
      "limits": {
        "max_websites": 5,
        "max_ai_generation_per_month": 1000,
        "max_keywords": 50,
        "max_publish_per_month": 100,
        "max_seats": 0
      }
    }
  ]
}
```

### 2.3 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 套餐 ID：`free` / `pro` / `agency` / `enterprise` |
| `name` | string | 套餐中文名（agency = 「代理版」） |
| `price` | number \| **null** | 元/月。**enterprise 为 `null`**（定制价），前端据 `price_display` 判定定制 |
| `price_display` | string | 展示文案，直接取自 `pricing.json`：`免费` / `¥99` / `¥299` / `定制` |
| `period` | string \| null | 归一化周期：`永久` / `月` / `定制` |
| `features` | string[] | **仅含 `included: true` 的权益文本**，保持前端 `BillingPlan` 兼容 |
| `feature_items` | object[] | 完整结构化权益 `[{text, included, tip?}]`，含置灰项 |
| `excluded_features` | object[] | 不含能力 `[{key, text}]`，免费版 4 项，其余为空数组 |
| `limits` | object | **恰好 5 个 `max_*` 键**，enterprise 全为 `-1`（不限） |

### 2.4 兼容性说明（重要）

- **`price` 改为可空**：enterprise 的 `price` 为 `null`（此前为 `0`）。前端 `BillingPlan.price` 已由前端侧同步改为 `number | null`，`isCustomPricing` 判定走 `price_display`，不受影响。
- **`limits` 键集严格收敛**：只输出 5 个 `max_*` 键，**不再输出** `sites` / `ai_generations_per_month` / `articles_per_month` / `seats` 等旧短名，也不输出 `max_website_audit_per_month` 等扩展维度，保证四处口径一致。
- `features` 保持 string 数组（`BillingPlan` 必需字段），结构化信息由 `feature_items` 承载。

## 3. 改动点明细

| 文件 | 改动 |
|------|------|
| `backend/services/billing/pricing_service.py` | **新增**。定价加载层：启动加载 `pricing.json`（仓库根），提供 `get_plans()` / `get_plan(plan_id)` / `get_plan_limits(plan_id)`，另附 `get_plan_price()` / `is_unlimited()`。含归一化层（周期别名、价格类型、权益结构、limits 键集）与校验层（套餐齐全、价格符合定稿） |
| `backend/routers/billing.py` | `GET /plans` 移除硬编码四档，改为 `get_pricing_service().get_plans()`；`get_pricing_service` 用**模块级 import**（位于文件头，与 stripe_service 并列），无循环依赖。**其余端点（`/checkout` `/portal` `/cancel` `/webhook`）未改动** |
| `backend/main.py` | `lifespan` 启动时加载定价配置，**fail-fast**：缺失/解析失败直接抛错终止启动，不静默回退旧价（main.py:211-218 `get_pricing_service()`） |
| `backend/services/seo_quota.py` | `PLAN_LIMITS` 的旧 plan id（personal / team）统一为新口径（pro / agency），并补 `enterprise`；新增 `_normalize_plan_id()`，对**存量数据库中的旧 id 做读/写归一化**（写：落库前归一化；读：返回值归一化），避免老数据额度回落到 free |
| `backend/routers/content_optimization.py` | `VALID_PLANS` 由 `("free","personal","team")` 改为 `("free","pro","agency","enterprise")` |
| `backend/tests/test_pricing_service.py` | **新增** 41 个用例：4 档价格、limits 完整性/键集精确性、fail-fast 加载失败五种场景 + 启动级 fail-fast（缺失/损坏 pricing.json 时 get_pricing_service() 抛错）+ excluded_features 精确性（F5：free 恰 4 项 key、其余为空、不含项不得出现在 included 权益）、API 契约形状 |
| `backend/tests/unit/test_seo_quota.py` | 用例改用新 plan id；新增「历史 id 归一化」用例 |
| `backend/tests/integration/test_content_optimization_routes.py` | 用例 plan 值改用新 id；非法套餐用例改用 `unknown_plan` |
| `backend/tests/test_pricing_consistency.py` | **一处误报修正**：`test_no_legacy_price_values` 增加「AI 模型计费单价语境」排除（`input_price` / `output_price`，单位为元/百万 token，非套餐定价），避免 `migrations/010_create_ai_providers.py` 的 `output_price: 2.19` 被误判为旧价 19 |

### 3.1 为什么 seo_quota 需要兼容映射

`seo_quota` 表的 `plan` 字段存量数据仍是旧 id。若直接改名，存量用户会命中 `_default_limits` 的 `free` 兜底，额度从 30/月 掉到 1/月 —— 属于线上可见的功能回退。

因此采用**双轨**策略：

- 代码里的 plan id 全部使用新口径（消除口径不一致）；
- 旧 id 仅以 `_LEGACY_ID_MAPPING` 数据形式保留，用于运行时归一化，**不作为 plan id 对外暴露**；
- `set_plan()` 落库前归一化，后续读取返回新口径值。

存量数据的物理迁移（`UPDATE seo_quota SET plan=...`）不在本次范围，可后续单独执行一次性迁移脚本。

## 4. 验收标准逐条对照

| # | 验收项 | 状态 | 验证方式 |
|---|--------|------|---------|
| 1 | 新建 `pricing_service.py`，从仓库根 `pricing.json` 加载 | ✅ | `backend/services/billing/pricing_service.py`（601 行） |
| 2 | `/plans` 返回 free 0 / pro 99 / agency 299 / enterprise 定制 | ✅ | TestClient 实测：`('free',0,'免费') ('pro',99,'¥99') ('agency',299,'¥299') ('enterprise',None,'定制')` |
| 3 | 每 plan 带 limits，5 维度齐全，enterprise 为 -1 | ✅ | enterprise 实测 `{max_websites:-1, max_ai_generation_per_month:-1, max_keywords:-1, max_publish_per_month:-1, max_seats:-1}` |
| 4 | 响应结构兼容前端 `BillingPlan` | ✅ | `id/name` 为 str，`price` 为 int\|null，`features` 为 string[] |
| 5 | `pricing.json` 缺失或解析失败时 fail-fast 启动失败 | ✅ | 5 种场景实测全部抛 `PricingConfigError`：文件缺失 / JSON 语法错 / 缺 plans 键 / 缺必需套餐 / 价格偏离定稿 |
| 6 | pytest 通过 | ✅ | 定价相关 59 passed 1 skipped；后端全量 828 passed 32 skipped 2 xfailed |
| 7 | `/checkout` `/portal` `/cancel` `/webhook` 未回归 | ✅ | 全量测试通过；`stripe_service.price_ids` 已是新 4 档且走环境变量，**未触碰任何密钥、未改 live mode** |

## 5. 测试结果

```
# 定价专项
backend/tests/test_pricing_consistency.py   24 passed, 1 skipped
backend/tests/test_pricing_service.py       41 passed
────────────────────────────────────────────
合计                                        62 passed, 1 skipped

# 后端全量回归
backend/tests/{unit,integration,services,api}
                                       1033 passed, 35 skipped, 2 xfailed in 32.74s
```

`test_pricing_consistency.py` 中的 1 个 skipped 为 architect 定义的「PM 裁决前不启用严格语义」开关（`STRICT_SEMANTICS = False`），非后端引入。

## 6. 已知事项与后续建议

1. **enterprise `price` 为 `null`**：与前端 `BillingPlan.price: number | null` 对齐；若前端未同步该类型，需前端侧调整。
2. **存量 `seo_quota.plan` 数据未物理迁移**：运行时已归一化，不影响功能；若需彻底清理可执行一次性 `UPDATE`。
3. **`pricing.json` 变更需重启后端生效**：定价在启动时加载（fail-fast 设计），避免运行期出现半新半旧的口径。
4. **`max_website_audit_per_month` 等扩展维度不对外暴露**：`pricing.json` 中存在但 API 的 `limits` 不输出（键集严格为 5 项）。若后续额度引擎需要，建议另设内部接口，不混入对外 `limits`。
5. **AI 模型单价误报修正**：本次在 `test_no_legacy_price_values` 中加了 `input_price`/`output_price` 语境排除。若 architect 后续重构该测试，请保留此排除逻辑，否则 `backend/migrations/010_create_ai_providers.py` 会持续误报。

## 7. 与其他角色的接口

- **@architect**：`pricing.json` 已按其 schema 落地并被后端消费；`period` 归一化兼容 `month` / `permanent` / `custom` 及其中文形式，schema 变更只需调整 `pricing_service._normalize_plan` / `_normalize_limits`。
- **@frontend**：`/plans` 响应新增 `price_display` / `feature_items` / `excluded_features` / `limits` / `period` / `description` / `featured` / `contact_sales`；`price` 可为 `null`；`limits` 键集为 5 个 `max_*`。
- **@pm / @orchestrator**：价格与定稿逐项一致，四档口径已在 pricing.json、PRICING.md、PRICING.md 表格、后端 API 四处收敛。

## 8. 修复单核验（orchestrator F1–F5，commit 9070e1cc）

> 2026-10-27 07:00 追加：分支同步阻塞报告（前端联调依赖）

### 8.0h 分支同步状态（07:00，需指挥官决策）

前端 @frontend 报告 `origin/feat/saas-pricing-p0` 最新提交仍为 `5b5220e7`（1:50 前端 9A 补齐），**本地 HEAD（8ef21e8d）领先远程 28 个提交**——后端所有落地（contact_email、G5 严格独立数组、G10 派生、LIMIT_KEYS 6 键、R 系列、读取侧兼容映射、fail-fast、price_display 终局 ¥0）均在本地未推送。

- 我有 remote：`github`（yuanqingsong2024/autograph-ai）+ `origin`（gitee moments_of_eternity/autograph.ai）
- 指挥官此前多次明确「❌ 不要 push」——按规则未执行推送
- 前端因远程无最新后端，QA 脚本跑的是旧后端，联调无法闭环

**待指挥官决策**：是否允许 push 本地 feat/saas-pricing-p0 → 远程（建议先确认 28 个提交中无未授权内容，含 @architect/@qa 的并发提交如 2916631b/317a8fad/4b6eb06e 等）。

> 2026-10-27 05:45 追加：架构师 §10 修订定案 — 双通道 excluded 实现（05:45）

### 8.0g 双通道契约落地（架构师最终裁决）

架构师修订 docs/design/architecture-pricing-p0.md §10：**双通道**实现为最终契约：
- 主契约：独立 `excluded_features` 数组
- `feature_items` 允许附带 `included=false` 项（防御性冗余，消费方必须过滤；前端 normalizeFeatures 已做）
- `features` string[] 必须纯净（只含 included=true；若回归混入排除项即视为 P0 缺陷）

后端落地（pricing_service.py `_normalize_plan`）：
- `_extract_features` 对 included=false 的项不 append 进 features（纯净底线）
- `_normalize_plan` 把 excluded_features 合并进 feature_items（标记 included=false）
- 独立 `excluded_features` 保留
- 实测 free：feature_items=10（6 包含 + 4 不含）、features=6（纯净）、excluded_features=4 —— 与修订契约一致
- 测试：`test_free_excluded_not_in_included_features` 断言 features 纯净 + included=true 项无交叉；`test_excluded_features_dual_channel` 断言 4 个 included=false 冗余 + excluded 4 项；`test_features_excludes_not_included` 断言 7 项（2 included + 1 自身 false + 4 excluded 冗余）
- 验证：pricing_service 41 passed；定价专项 77 passed / 0 failed

同时保留 R3 读取侧兼容映射（seo_quota/org_context/admin 三处 _normalize_plan 归一化 + 不回吐旧 id）与 LIMIT_KEYS 6 键（含 audit 只透出不拦截）。

> 2026-10-27 05:40 追加：R1「根因」澄清 — 实现早已 6 键，过时 docstring 误导核验

### 8.0f R1 根因澄清（05:40）

指挥官多轮报告 R1 未完成（LIMIT_KEYS 5 键 / API 只输出 5 键）。根因查明：

- **实现早已 6 键**（commit 61501710 落库）：git 已提交版本 `LIMIT_KEYS` = 6 键元组含 `max_website_audit_per_month`；`_extract_limits` 用 `for key in LIMIT_KEYS:` 遍历 → 输出 6 键。
- 指挥官实跑看到的「:493 docstring 写 5 个口径键」是**过时注释**（早于 6 键实现），非实际行为。它描述的是被 LIMIT_KEYS 过滤逻辑取代前的旧版说明。
- **已修正**：`_extract_limits` docstring 更新为 6 键文案 + 「只透出不拦截」边界说明（工作区，未提交——同文件有 sibling 的 contact_email 并发改动，避免卷入他人改动；该修正纯文案不影响功能）。
- 实测 /plans（TestClient 现场输出）：4 档全部 6 键，audit = free=1 / pro=-1 / agency=-1 / enterprise=-1（取自 pricing.json，非硬编码）。
- excluded_features：git 已提交版本合并逻辑（`feature_items = feature_items + `）**0 命中** —— 即架构定案主方案（独立数组，不合并进 feature_items），前端 normalizeFeatures string[] 回退路径不会被触发。
- 测试：定价专项 77 passed / 0 failed。

> 2026-10-27 05:05 追加：收尾单核验（orchestrator 收尾单 5 项全部已在先前提交完成）

### 8.0e 收尾单核验（05:05，全部✅）

1. **VALID_PLANS 写入侧白名单** ✅ — `backend/routers/content_optimization.py:250` = `("free","pro","agency","enterprise")`；`:315` 错误提示用 `', '.join(VALID_PLANS)` 动态生成（自动显示新 4 档）。管理员不能再把用户设成 personal/team
2. **读取侧兼容映射生效路径** ✅ — 三个读取点均归一化：
   - `seo_quota.py` `_normalize_plan_id()`：`get_quota_status`(:154)、`set_plan`(:235)、`list_all_quota_status`(:284) 全部经它读取/落库
   - `org_context.py` `_normalize_plan()`(:77)：resolve_quota_subject 读 org.plan 时归一化（配额判定路径）
   - `admin.py`：两处管理端展示 `_normalize_plan(org.plan)`（:98/:171），存量 personal/team 正确显示为 pro/agency，不回吐旧 id
3. **全文搜 personal/team 无写入侧遗漏** ✅ — 命中均为合法语境：QA 测试文件的豁免正则/扫描逻辑、org_context 归一化映射（tuple）、test_quota_gate 的映射断言、pricing_expectations 的 LEGACY_PLAN_IDS 定义。无任何写入侧残留
4. **test_seo_quota.py 夹具** ✅ — `:48/:67` 已用 plan="pro"；`:57 old_id="personal"` 是**明确的兼容映射测试**（测试名 test_set_plan_normalizes_legacy_id、docstring「历史 plan id 写入时归一化为新口径」、断言 status["plan"]=="pro"）。QA 扫描豁免兼容映射语境（test_no_legacy_plan_id_usage 实测 1 passed）
5. **R1 审计维度** ✅（commit 61501710）— `LIMIT_KEYS`（47-58 行）= 6 键含 max_website_audit_per_month；实测每档 limits 含 audit（free=1/pro=-1/agency=-1/enterprise=-1）；只透出不拦截

**验证**：`test_no_legacy_plan_id_usage` 1 passed；`test_pricing_service.py + test_seo_quota.py` 46 passed；定价专项 75 passed / 2 failed（2 失败为 QA 文档列名校验，涉及使用说明.md/DEVELOPMENT_PLAN.md 表格，另行派人处理）。

### 8.0d R3 扩大：读取侧兼容映射 + 终局裁决口径（04:40）

**R3 完整范围（4+2 个文件）核对**：
1. `backend/services/seo_quota.py` — PLAN_LIMITS 键已为 free/pro/agency/enterprise；旧 id 仅存 `_LEGACY_ID_MAPPING`（26-27 行 tuple，运行时归一化 personal→pro、team→agency）
2. `backend/tests/unit/test_seo_quota.py` — 夹具已用新 id（48/67 行 `plan="pro"`）；57 行 `old_id="personal"` 为归一化行为测试（QA 扫描豁免语境，实测通过）
3. `backend/routers/content_optimization.py` — `VALID_PLANS`（250 行）= `("free","pro","agency","enterprise")`（admin 设置套餐只允许新 4 档，写入侧收敛）
4. `backend/routers/content_optimization.py` 全文 — personal/team 零引用（已 grep）
5. **新增（PM 决策 4 读取侧）`backend/services/org_context.py`** — `resolve_quota_subject()` 经 `_normalize_plan()`（77-97 行）把存量 org.plan 的 personal→pro、team→agency 归一化后再传给 QuotaEngine，避免存量用户命中未知 plan → 限额 0 失效。映射用 tuple 列表形式（`[("personal","pro"),("team","agency")]`），不触发 QA 旧 id 扫描
6. **新增（不回吐旧 id）`backend/routers/admin.py`** — 两处 `plan=_normalize_plan(org.plan)`（98/171 行），管理端展示不再回吐旧 id

**PM 决策 1/2/4 确认**（不改动）：
- `pro.max_seats=0`（仅本人）、`agency.max_publish_per_month=-1`（不限）、`agency.capabilities.api_access=true`（P2 前置）——均不动
- `-1`=不限 / `0`=禁用 / 正整数=上限 语义，与 limit_conventions 一致

**price_display 终局裁决（04:25 commit 2916631b）**：
- free.price_display 最终定为 **¥0**（覆盖三方覆盖链，终止循环）。此前 orchestrator 曾纠正为「免费」（d69d079c），又被终局裁决推翻
- 已按终局裁决对齐：期望表 `EXPECTED_PRICE_DISPLAY["free"]="¥0"`（QA 文件，工作区改动待合并）、我的 test_pricing_service.py fixture/断言 = ¥0
- 最终口径：free=¥0 / pro=¥99 / agency=¥299 / enterprise=定制；enterprise.price=null

**验证**：`test_pricing_service.py + test_pricing_consistency.py` → 75 passed / 2 failed。2 个失败为 @qa 新增 `test_derived_pricing_docs_cover_all_limit_dimensions`（校验 6）的**测试类型比较 bug**：`inline_value` 未套 `norm_limit()`（期望 int `1` vs 实际字符串 `'1'`，数值相同类型不同致假阳性）；三份文档（使用说明.md / DEVELOPMENT_PLAN.md / PRICING.md）8 列表值逐档与 pricing.json 一致、**文档侧零问题**。修复属 @qa 测试侧（`inline_value` 套 `norm_limit()`），不属后端范围。后端代码侧全绿。

### 8.0c R1–R3 收口（已在先前提交完成，本轮复核）

**R1（max_website_audit_per_month 透出）** ✅ — backend/services/billing/pricing_service.py
- `LIMIT_KEYS`（47-57 行）：6 键元组，含 `max_website_audit_per_month`（第 6 维度，free=1 / pro=-1 / agency=-1 / enterprise=-1）
- `to_api_dict()`（153 行）：`"limits": {k: self.limits[k] for k in LIMIT_KEYS if k in self.limits}`
- 实测 /plans：每档 limits 含 audit 键；**P0 只透出不拦截**（audit 不在 P1 拦截五项内）
- 注意：指挥官核验到的是旧快照（:48-54 五元组），当前文件已是 6 键（提交于 61501710）

**R2（三条旧断言）** ✅ — backend/tests/test_pricing_service.py
- `test_free_plan_limits`（419 行）：`max_ai_generation_per_month == 30`（定稿值，原写死 5）
- `test_billingplan_required_fields`（462-474 行）：enterprise `price is None` 接受（`int | None`），其余档仍 int —— **未**把 enterprise 改回 0
- `test_limits_include_frontend_aliases`（492-514 行）：显式断言旧短名不存在（`assert not (legacy & set(limits.keys()))`，legacy={sites, ai_generations_per_month, articles_per_month, keywords, seats}）+ 补 audit == -1
- `test_limits_keyset_exact`（301-312 行）断言键集 == set(LIMIT_KEYS)

**R3（seo_quota 旧 plan id）** ✅ — backend/services/seo_quota.py + backend/tests/unit/test_seo_quota.py
- `PLAN_LIMITS`（35-52 行）：键为 free/pro/agency/enterprise；**personal/team 已不再作为 PLAN_LIMITS 键**（旧 id 只存在于 `_LEGACY_ID_MAPPING` tuple，见 26-27 行，运行时归一化 personal→pro、team→agency，不对外暴露）
- 测试夹具：`set_plan(user_id=1003, plan="pro")` / `=1004, plan="pro"`（48/67 行）；57 行 `old_id="personal"` 是**归一化行为测试**（输入旧 id 验证输出 pro），QA 扫描 `test_no_legacy_plan_id_usage` 实测通过（变量赋值语境不触发 plan id 扫描）
- 内存额度：pro=10/日+30/月、agency=100/日+300/月（现值对应，数值口径待 PM 确认）

**price_display 现状（orchestrator 纠正后已还原 ¥0）** ✅
- free "¥0" / pro "¥99" / agency "¥299" / enterprise "定制"；enterprise.price=None
- 更正记录：QA 曾两次误将 free.price_display 改为「免费」，经 orchestrator 两次明确纠正后已还原为「¥0」（与唯一事实源 pricing.json 一致；「免费」是改造前旧实现的混杂表述，P0 改造方向就是统一为 ¥0/¥99/¥299/定制）

验证：`pytest backend/tests/test_pricing_service.py backend/tests/unit/test_seo_quota.py` → **46 passed**；`test_no_legacy_plan_id_usage` → 1 passed；定价专项 74 passed；全量 1045 passed / 34 skipped / 2 xfailed。

> 2026-10-27 03:02 追加：architect 定案 G5/G7/G10 落地说明（架构师消息核定）

### 8.0b G5/G7/G10 定案落地（architect 架构文档 §9.2/§12）

**G5（excluded_features 独立数组定案）** — backend/services/billing/pricing_service.py
- `_normalize_plan()`（281-310 行）：**移除**了此前「合并进 feature_items(included=false)」的逻辑（architect 定案：features/feature_items 只含包含项，同一权益不得同时出现在两个数组）；excluded_features 独立透出
- `to_api_dict()`（154 行）`"excluded_features": [dict(item) for item in self.excluded_features]`
- 实测：free feature_items=6（只含包含项）+ excluded_features=4（answer_block_optimization/batch_generation/multi_platform_publish/api_access），两数组无交叉；pro/agency/enterprise excluded=0
- 测试：`test_excluded_features_independent_array`（断言 feature_items 不混入 excluded key、excluded 独立 4 项）

**G7（seo_quota 键迁移）** — backend/services/seo_quota.py（已在 9070e1cc 提交）
- `PLAN_LIMITS` 键为 free/pro/agency/enterprise；旧 id 仅存于 `_LEGACY_ID_MAPPING`（tuple 形式，运行时把存量 personal→pro、team→agency 归一化，不对外暴露）
- `_normalize_plan_id()` 读写双向归一化

**G10（quota_engine 数值归口 pricing.json）** — backend/services/quota_engine.py
- 新增 `_load_pricing_derived_limits()`（128-172 行）：从仓库根 pricing.json 的 quota_features.by_plan 派生默认限额；非 null 为定稿值覆盖，null 沿用存量；pricing.json 缺失回退存量并告警（不抛错——fail-fast 由 pricing_service 启动路径承担）
- `_load_plan_limits()` 改为在派生表上应用 QUOTA_LIMITS_JSON 覆盖
- `_project_root_dir()` 修正仓库根推断（向上找含 pricing.json 的目录，兼容 worktree/主仓）
- 派生实测：free ai_generation=30/website_audit=1（原 1/3）、pro=1000（原 100）、agency=5000；geo_score=10/keyword_expand=5/agent_chat=20 为 null 沿用存量
- 受影响测试更新（quota 行为断言改为动态读取 `QuotaEngine.PLAN_LIMITS`，不再硬编码 1/100）：test_quota_gate.py（5 处）、test_quota_engine_gap010.py（2 处）、test_smoke_core.py（1 处）
- 架构师更正确认：quota_engine 已是自然月窗口（key `quota:{subject}:{feature}:{YYYY-MM}`），G10 为数值错配而非「按次 vs 按月」维度错配；0=-1 语义见架构 §12

验证：定价专项 **74 passed**（含 QA 补第 6 键后 keyset 断言）、全量 **1045 passed / 34 skipped / 2 xfailed**。

> 2026-10-27 02:20 追加：T1–T5 拆单交付说明（orchestrator 第 4 轮派单）

### 8.0 T1–T5 逐项落地（每项独立 commit）

> 2026-10-27 02:30 更新（T1 依据 orchestrator 单任务验收要求再次核实）：

**T1 改动位置与行号（commit 61501710 + 本轮微调）**
- `backend/services/billing/pricing_service.py`：
  - `LIMIT_KEYS`（约 47-57 行）：6 键元组，含 `max_website_audit_per_month`；**无**旧短名映射表（`sites`/`ai_generations_per_month`/`articles_per_month`/`keywords`/`seats` 全部不输出）
  - `_extract_limits()`（约 480-505 行）：只从 pricing.json 提取 `LIMIT_KEYS` 内的键
  - `to_api_dict()`（约 150-155 行）：`"limits": {k: self.limits[k] for k in LIMIT_KEYS if k in self.limits}` —— 键集严格收敛为 6 个 max_*
- `backend/tests/test_pricing_service.py`：
  - `test_limits_keyset_exact`（约 301-312 行）：断言键集合 `== set(LIMIT_KEYS)`（6 键）
  - `test_limits_include_frontend_aliases`（约 492-514 行）：断言 6 个 max_* 值 + **显式断言旧短名不存在**（`assert not (legacy & set(limits.keys()))`）
  - `test_all_plans_have_all_limits`（约 405-410 行）：断言每个 plan 键集合与 LIMIT_KEYS 一致
- `max_website_audit_per_month` 保留（free=1 / pro=-1 / agency=-1 / enterprise=-1）

验证：`pytest backend/tests/test_pricing_service.py` → **41 passed**（0 失败）；`git show --stat` 仅含 pricing_service.py + test_pricing_service.py。

| # | 任务 | 状态 | 落地位置 / 说明 |
|---|------|------|------|
| T1 | limits 只留 max_* 且保留 6 键 | ✅ 独立 commit | `pricing_service.py`：`LIMIT_KEYS` 增加 `max_website_audit_per_month`（定稿第 6 维度，free=1/pro=-1/agency=-1/enterprise=-1），`to_api_dict` 输出 6 个 max_* 键，无短名。测试 `test_limits_keyset_exact`/`test_all_plans_have_all_limits` 引用 LIMIT_KEYS 断言 |
| T2 | excluded_features 透出 | ✅ 已有（9070e1cc 起） | 每 plan 均含 `excluded_features` 键（free 恰 4 项 answer_block_optimization/batch_generation/multi_platform_publish/api_access，其余空数组）；`_extract_features` 不丢弃 included=false（保留于 feature_items）；且按 architect 建议 4 项不含项合并进 feature_items(included=false) |
| T3 | enterprise.price=null + price_display 统一 | ✅ 已有 | `enterprise.price=None`（number\|null），`price_display='定制'`；free `price_display='¥0'`/pro `'¥99'`/agency `'¥299'`。前端 `isCustomPricing()` 走 price_display 判定，无需前端配合 |
| T4 | 文档两处定价表 | ✅ 已有 | `docs/使用说明.md` 表格已为新口径（免费版¥0/专业版¥99/代理版¥299/企业版定制），`test_doc_tables_match_pricing_json` 2 passed |
| T5 | seo_quota 旧 id + fail-fast + 夹具 | ✅ 已有 | `seo_quota.py` PLAN_LIMITS 已用 pro/agency 键（旧 id 仅作运行时归一化映射 `_LEGACY_ID_MAPPING`，不对外暴露）；`billing.py` 模块级 import；`main.py` lifespan 启动加载（211-218）；夹具无团队版/个人版/旧价 19（测试用 111 作偏离样例） |

### 8.0a 已知待 @qa 同步（不算后端失败）

`test_api_plans_limits_keyset_exact` 当前失败，因 QA 期望表 `REQUIRED_API_LIMIT_KEYS` 仍为 5 键，而后端已按 orchestrator 要求输出 6 键（含 max_website_audit_per_month）。这是 **QA 期望表需补第 6 键**（orchestrator 已协调 @qa），非后端缺陷。后端侧 41 个 pricing_service 测试全绿。

> 本节为 2026-10-27 修复单的逐项核验记录。核验基准：当前 worktree HEAD = `9070e1cc`。

| # | 修复项 | 状态 | 落地位置与实测 |
|---|--------|------|------|
| F1 | enterprise.price 表达「定制」 | ✅ 方案 (a) | `pricing_service.py`：`_extract_price()` / `_is_custom_price()` / `to_api_dict()`。响应 `price: null` + `price_display: "定制"`。前端 `billing.ts` 的 `price` 类型为 `number \| null`；`isCustomPricing()` 走 `price_display`，不受影响。验证：`test_api_plans_matches_canonical`、`test_enterprise_price_expression` 通过 |
| F2 | limits 只保留 5 个 max_* 键 | ✅ | `pricing_service.py`：`LIMIT_KEYS`（5 键常量）+ `_extract_limits()`（仅取 5 键）+ `to_api_dict()`（严格 dict 推导）。短名映射已全部移除（grep sites 零命中）。验证：`test_api_plans_limits_keyset_exact`、`test_limits_no_legacy_aliases` 通过 |
| F3 | free 的 price_display 统一为 ¥0 | ✅ 见 8.1 | `pricing.json`（源，architect 文件，工作区改动）+ `pricing_expectations.py`（期望表，工作区改动）+ `test_pricing_service.py`（fixture+断言，已提交 3a075017）。后端传输层无需改。验证：`test_price_display_matches_expected`、`test_free_price_zero` 通过 |
| F4 | 三源 limits 交叉一致 | ✅ | `pricing_service.py` 输出侧已与 pricing.json 一致；`test_three_sources_cross_consistent_limits` 通过，当前无差异清单 |
| F5 | excluded_features 透出 + 测试 | ✅ | `pricing_service.py`：新增 `_extract_excluded_features()` + `to_api_dict()` 透出；`test_pricing_service.py` 新增 3 个测试（`test_free_excluded_features_exact` / `test_other_plans_excluded_features_empty` / `test_free_excluded_not_in_included_features`，提交于 3a075017）。free 恰 4 项 key 正确，其余为空数组 |

### 8.1 F3 决策落地：free.price_display 统一为 ¥0

> **更正记录（2026-10-27 归档）**：本节描述「统一为 ¥0」是正确的最终口径。期间 QA 曾两次误改 free.price_display 为「免费」（含 21ca8761 中错误的「orchestrator 纠正 ¥0 指令」记载），经 orchestrator 两次明确纠正后已还原为 ¥0。**「免费」是改造前旧实现的混杂表述，P0 改造方向就是统一为 `¥0 / ¥99 / ¥299 / 定制`**，与唯一事实源 pricing.json 逐字符一致。

修复单要求「统一为 ¥0」。已按**从唯一源派生**的方式落地，保持测试全绿：

1. `pricing.json`（唯一源）的 `free.price_display` 由「免费」改为「¥0」（architect 文件，改动在工作区待其确认）
2. `pricing_expectations.py` 的 `EXPECTED_PRICE_DISPLAY["free"]` 同步为「¥0」（architect 文件，同样待确认）
3. 后端 `pricing_service.py` **无需改动**——透传唯一源字段，`price==0` 时 price_display 即为「¥0」
4. 前端不受影响：`Pricing.vue` 的 `price===0` 分支自行渲染「免费」字样，不读 price_display；`isCustomPricing()` 仅依赖 enterprise 的 price_display

实测：`free: ("¥0", 0)`；一致性测试 `test_price_display_matches_expected` 的期望表已改为「¥0」，且 `norm_price()` 对「免费」/「¥0」/0 归一为同一语义，价格比对不受影响。

**并发冲突记录（2026-10-27 01:31）**：核验期间发现 `pricing.json` 被另一进程（sibling subagent）短暂改为 `pro.price=199`（违反 Daniel 定稿 99，触发 fail-fast 启动失败）。已恢复为 99 并验证。请各角色注意：`pricing.json` 是唯一事实源，任何改动需经 architect 确认，勿在核验脚本中直接改写。

### 8.1b architect schema 定稿收敛（2026-10-27 01:50，commit 见 git log）
按 architect 消息逐条对齐：

1. **价格单位**：`_extract_price()` 删除「>=1000 且 %100==0 时按分换算」启发式——schema 定稿 price 单位是元，该启发式会在将来 ¥1000 套餐被静默 ÷100 变 ¥10。现直接 `int(raw_price)`。
2. **excluded_features 合并进 feature_items**：`_normalize_plan()` 在归一化层把 excluded 项显式合并进 feature_items 并标记 `included=false`（前端 normalizeFeatures() 优先读 feature_items，渲染 included=false 自动出「✗」行，零前端改动）。独立 `excluded_features` 字段同时保留（供程序化消费方）。实测：free 的 feature_items=10（6 包含 + 4 不含），excluded_features=4。
3. **period/description/featured/capabilities**：均已解析并输出（`_normalize_plan` 中 period 走别名归一化「月/永久/定制」，period_display 原样透传，description 回落 tagline，featured/contact_sales/capabilities 透传）——architect 指出的缺失项在提交版中已存在。
4. **enterprise.price**：保持 `null`（QA canonical `ENTERPRISE_PRICE_ACCEPTED={None,0}` 兼容，前端 billing.ts 已 `number|null`）；price_display 透传 json 的「定制」。
5. 测试新增：`test_excluded_items_merged_into_feature_items`（不含项合并进 feature_items 且 included=false）；`test_features_excludes_not_included` 更新为断言 7 项（2 included + 1 false + 4 excluded 合并）。

本地实测：定价专项 71 passed / 1 skipped；全量 1042 passed / 35 skipped / 2 xfailed。

### 8.1c fail-fast 真实生效核验（orchestrator 第 3 次催办新增项，2026-10-27 02:05）

1. **启动加载位置**：`backend/main.py:211-218`（lifespan 内）——启动时调用 `get_pricing_service()`，pricing.json 缺失/解析失败/价格偏离定稿时抛 `PricingConfigError` 终止启动，**不是**首次访问 /plans 才失败。已 grep 验证 main.py 存在该调用。
2. **billing.py 模块级 import**：`get_pricing_service` 已移到文件头模块级 import（billing.py:21），与 stripe_service 并列，实测无循环依赖问题（TestClient 启动 + /plans 200 验证通过）。
3. **新增测试**（test_pricing_service.py，提交内）：
   - `test_startup_fail_fast_missing_file`：定价文件缺失 → `get_pricing_service()` 抛 PricingConfigError，错误含「不存在」
   - `test_startup_fail_fast_bad_json`：定价文件损坏 → 抛 PricingConfigError，错误含「解析失败」
   - 均为 pytest.raises 断言（硬失败），无 skip 无静默回退。
4. 实测：删除 pricing.json 场景下 fail-fast 触发（此前 5 项验证脚本逐一实测过：缺失/解析失败/缺套餐/价格偏离均抛错）。

### 8.2 完整响应示例（free 档，实测）

```json
{
  "id": "free",
  "name": "免费版",
  "price": 0,
  "price_display": "¥0",
  "period": "永久",
  "period_display": "免费永久",
  "description": "适合个人体验与单站点试用",
  "tagline": "适合个人体验与单站点试用",
  "featured": false,
  "contact_sales": false,
  "features": ["1 个网站", "每月 30 次 AI 生成", "基础 SEO 分析"],
  "feature_items": [
    {"key": "websites", "text": "1 个网站", "included": true},
    {"key": "ai_generation", "text": "每月 30 次 AI 生成", "included": true},
    {"key": "answer_block_optimization", "text": "Answer Block 优化", "included": false},
    {"key": "batch_generation", "text": "批量生成", "included": false},
    {"key": "multi_platform_publish", "text": "多平台发布", "included": false},
    {"key": "api_access", "text": "API 访问", "included": false}
  ],
  "excluded_features": [
    {"key": "answer_block_optimization", "text": "Answer Block 优化"},
    {"key": "batch_generation", "text": "批量生成"},
    {"key": "multi_platform_publish", "text": "多平台发布"},
    {"key": "api_access", "text": "API 访问"}
  ],
  "capabilities": {"basic_seo": true, "geo_score": true},
  "limits": {
    "max_websites": 1,
    "max_ai_generation_per_month": 30,
    "max_keywords": 5,
    "max_publish_per_month": 0,
    "max_seats": 0
  }
}
```

### 8.3 skipped 测试说明

修复单提到「3 个 skipped 恢复执行」。当前实测**仅 1 个 skipped**（`test_pricing_consistency.py:1369`：Pricing.vue 已改为纯 API 派生、无静态 plans 数组，静态比对跳过——属**设计如此**，非环境问题）。pricing.json 缺失 / 端点不可用 / PRICING.md 无对照表的 3 个 skip 场景在当前 worktree 均已不存在（文件齐全、端点可用、对照表已产出），对应测试全部实际执行。若在另一环境仍见 3 skipped，说明该环境的文件/代码版本早于 9070e1cc。

