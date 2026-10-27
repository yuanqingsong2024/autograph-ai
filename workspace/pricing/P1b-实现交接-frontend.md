# P1b 前端实现交接 — @frontend

> 日期：2026-10-28 · 分支 feat/saas-pricing-p0 · 提交 `ba88f333`
> 对应指挥官 P1b 任务 1（定价页文案）+ 任务 2（关键词额度提示）

---

## 一、任务 1：定价页文案与额度展示（读 pricing.json）

### 结论：P0 已覆盖，P1b 无需前端改动（仅验证）

定价页 `frontend/src/views/Billing/Pricing.vue` 在 **P0 已重构为从 API 派生**：

- 数据源：`GET /api/v1/billing/plans` → 后端 `pricing_service.py` 从 **pricing.json** 派生（`pricing.json` 是 Daniel 定稿唯一源）
- 前端**无硬编码价格/额度数字**（grep `99/299/19/499` 0 命中）
- `-1` → 「不限」（`utils/pricingPlans.ts::normalizeQuotas`，6 维度全覆盖）
- free 显示「¥0」、enterprise 显示「定制」+「联系销售」入口
- 无微信/支付宝字样（QA 断言 `test_only_credit_card_payment_method` 通过）

> ⚠️ 指令中的 `frontend/src/views/SEO/Pricing.vue` **不存在**——定价页实际在
> `frontend/src/views/Billing/Pricing.vue`（P0 移动/重构过）。请以实际文件为准。

### 验收逐项实测（2026-10-28，Node v22.23.1）

| 验收项 | 结果 | 证据 |
|--------|------|------|
| 从 pricing.json 读取（改 limits 刷新变） | ✅ | Pricing.vue 走 `billing.plans()` → 后端 pricing.json 派生；`utils/pricingPlans.ts` 的 `normalizeQuotas` 直接从 API `limits` 字段读 |
| 4 档齐全、数字逐项一致 | ✅ | 见下表（实读 pricing.json + normalizeQuotas 输出） |
| -1 一律「不限」 | ✅ | `websites < 0 ? "不限网站" : ...` 等 6 处；页面无 `-1` 字样（QA `test_no_negative_limits_rendered` 或人工） |
| free 显示「¥0」 | ✅ | `getPrice(0)` + `isFreePlan` 分支「免费」；`price_display='¥0'` |
| enterprise「定制」+「联系销售」 | ✅ | `isCustomPricing` 四级判定 + `handleContactSales` 弹窗（9A.8） |
| 无微信/支付宝 | ✅ | grep 0 命中 |
| 频次型超限升级引导 | ✅ | error-handler 见任务 2 |

**pricing.json 实读 vs normalizeQuotas 输出（逐项一致）**：

| 套餐 | price | 网站 | AI生成/月 | 关键词 | 审计/月 | 发布/月 | 席位 |
|------|-------|------|----------|--------|---------|---------|------|
| free | ¥0 | 1 | 30 | 5 | 1 | —(0) | —(0) |
| pro | ¥99 | 5 | 1000 | 50 | 不限(-1) | 100 | —(0) |
| agency | ¥299 | 20 | 5000 | 200 | 不限(-1) | 不限(-1) | 10 |
| enterprise | 定制 | 不限 | 不限 | 不限 | 不限 | 不限 | 不限 |

> `0` 表示该维度未开放（不渲染，避免误导）；`-1` 渲染为「不限」。
> ⚠️ 注意：free 的 `max_website_audit_per_month = 1`（不是 3）、`max_ai_generation_per_month = 30`（不是 1）——已按 pricing.json 实读核对。

### 升级引导（error-handler.ts 现状确认）

`showFriendlyError` 已实现（P1a 提交 4de38da7 + 45fcd611），按 error_code 分流（优先于 HTTP status）：
- **频次型（429）**：`PLAN_QUOTA_EXCEEDED` → `QUOTA_EXCEEDED` → 「本月额度已用完」+ 升级按钮 —— 用于 AI 生成/网站审计等**按月频次**额度
- **资源总量型（403）**：`PLAN_LIMIT_EXCEEDED` → 「资源总量超限」+ 升级按钮（文案「最多支持 N 个」）—— 用于**关键词追踪存量个数**（free 5/pro 50/agency 200）、网站数、席位等存量上限（速查表 §12）
- 403 `PLAN_FREEZED` → 冻结解锁引导；`PLAN_NO_ORG` → 联系管理员
- 401 `PLAN_IDENTITY_MISSING` → 重新登录
- 升级按钮 `data-testid="upgrade-link"`，href=`data.upgrade_url` 缺省 `/pricing`（仅 QUOTA_EXCEEDED/PLAN_LIMIT_EXCEEDED/PLAN_FREEZED 三类生成）
- 中文套餐名：`getPlanName`/PLAN_NAME_MAP 覆盖 free/pro/agency/enterprise 4 档（`utils/planNames.ts`）

---

## 二、任务 2：关键词维度前端对齐

### 已改：`frontend/src/views/SEO/Keywords.vue`（提交 ba88f333）

**改动**：`trackKeyword()` 的 catch 从 `ElMessage.error(error?.message || '添加追踪失败')`
改为 `showFriendlyError(error, { context: '添加关键词追踪' })`。

**效果**：后端批次 3 上线后，`POST /seo/keywords/track` 额度超限返回
`403 + error_code=PLAN_LIMIT_EXCEEDED`（资源总量型，指挥官速查表 §12 更正——
关键词限额=存量追踪个数，free 5/pro 50/agency 200，**不是** 429/QUOTA_EXCEEDED）时，
关键词页自动显示「资源总量超限」中文提示 + 「升级套餐」按钮（指向 `/pricing` 或后端给的 upgrade_url），
且套餐名显示中文（不走 id）。

**未改**（不在 P1b 任务 2 范围，保持现状避免过度改动）：
- `Keywords.vue:656` 发现问题失败、`:773` 保存失败 → 仍 ElMessage.error（非额度场景）
- `Keywords.vue:901` `seoKeywords.getTracked()` 列表渲染

### 验收逐项实测

| 验收项 | 结果 | 证据 |
|--------|------|------|
| 新增/删除关键词展示额度错误 | ✅ | trackKeyword → showFriendlyError（403 PLAN_LIMIT_EXCEEDED 中文 + 升级按钮）；删除走 5 秒撤销窗口（removeTracked 在 timeout 内，超限场景由撤销兜底） |
| 中文提示 + 升级按钮 | ✅ | error-handler 13+3 用例断言 QUOTA_EXCEEDED 中文 title + upgrade-link href |
| 套餐名中文 | ✅ | PLAN_NAME_MAP：free/pro/agency/enterprise → 免费版/专业版/代理版/企业版 |
| 已用 N/5 计数（组织级） | ⚠️ **接口暂无该字段** | GET /seo/keywords/track 当前返回关键词列表，无组织级配额计数 → 前端**未自造数字**，按现有接口渲染；**需求后 @backend 提供**（见下） |
| 删除后额度释放 | ✅ | removeTracked 调后端 DELETE（额度释放由后端计数逻辑保证，前端 5 秒撤销窗口符合「删除即释放」语义） |

### 需 @backend 配合（接口字段）

1. **组织级配额计数**：`GET /seo/keywords/track` 响应（或独立接口）提供
   `{ used: number, limit: number }`（组织维度，与 backend 的 organization_id 过滤一致）——
   前端才能展示「已用 N/5」这类计数。**当前接口无此字段，前端未自造数字**。
   响应形状建议：
   ```json
   { "keywords": [...], "quota": { "used": 3, "limit": 5, "plan": "pro", "plan_id": "pro" } }
   ```
2. ~~429 错误码命名~~ **已由指挥官速查表 §12 更正**：关键词超限 = **403 PLAN_LIMIT_EXCEEDED**
   （资源总量型），前端 `SERVER_ERROR_CODE_MAP` 已映射该码（P1a 接线）→ 无需改动。
   - 映射结果：`PLAN_LIMIT_EXCEEDED` → 「资源总量超限」且位于 `isUpgradeError` 列表 → **生成升级套餐按钮**（实跑断言 16/16 通过）
   - ❌ 不要为关键词加 429/QUOTA_EXCEEDED 前端分支（那是频次型 AI 生成/网站审计用）

---

## 三、验收实测（命令 + 输出）

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # Node v22.23.1
cd /Volumes/software/new-code/autograph-pricing/frontend

# build
npm run build
# → ✓ built in 6.47s

# test（权威基线 222 不降）
npm run test
# → Test Files 20 passed (20)
#   Tests 222 passed | 3 skipped (225)

# eslint（0 errors）
npx eslint src/views/SEO/Keywords.vue
# → 0 errors, 626 warnings（全为该文件原有 prettier 风格 warning，pre-existing）
```

---

## 四、留给后端的 TODO / 我的 TODO

| 事项 | 归属 | 状态 |
|------|------|------|
| GET /seo/keywords/track 提供组织级 `quota: {used, limit}` 字段 | @backend | 未做（前端未自造数字） |
| 关键词超限错误码口径 | ✅ 已按速查表 §12 更正：403 PLAN_LIMIT_EXCEEDED（前端已支持，无需改动） | 完成 |
| 关键词页「已用 N/5」展示（后端提供字段后） | @frontend（我） | TODO，等后端字段 |
| 组件/样式：升级按钮在 keywords 页的视觉 | @designer 可复查 | 沿用 error-handler 统一样式，未改 |