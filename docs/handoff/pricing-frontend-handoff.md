# 定价页前端改造交接说明（P0 — API 派生定价）

## 1. 交付概览

| 项 | 内容 |
|----|------|
| 仓库 | `/Volumes/software/new-code/autograph-pricing` |
| 分支 | `feat/saas-pricing-p0` |
| 改动范围 | 仅 `frontend/` 目录 |
| 设计说明 | `docs/design/ui-design-pricing-p0.md` |
| 本文档 | `docs/handoff/pricing-frontend-handoff.md` |

## 2. 改动文件

| 文件 | 改动 |
|------|------|
| `frontend/src/views/Billing/Pricing.vue` | 套餐数据改为 API 派生；删微信/支付宝/钱包；清 checkout 演示逻辑；加骨架屏与错误态 |
| `frontend/src/api/modules/billing.ts` | 扩展 `BillingPlan` 类型（新增 `price_display` / `feature_items` / `limits` / `period` / `description` / `featured`），新增 `BillingPlanFeatureItem`、`BillingPlanLimits` |

## 3. 验收标准逐条对照

| # | 验收项 | 状态 | 验证方式 |
|---|--------|------|---------|
| 1 | Pricing.vue 无任何硬编码价格数字 | ✅ | `grep -nE "\b(99\|299\|19\|499)\b" frontend/src/views/Billing/Pricing.vue` → 无匹配 |
| 2 | 页面价格来自 API | ✅ | `fetchPlans()` 单一数据源，模板只读 `plans` |
| 3 | 支付方式只有信用卡 | ✅ | `paymentMethods` 仅 `{id:'card'}`；FAQ 第 4 条改为只提信用卡 |
| 4 | checkout 无 client_secret 时不再"已成功开通" | ✅ | 删除 else 分支的 `emit('select')`，改为 `ElMessage.error('支付渠道未配置…')` |
| 5 | 免费版 price 0 不弹支付对话框，正常开通 | ✅ | `handleSelectPlan()` 中 `plan.price === 0` 提前 return，走 `emit('select')` |
| 6 | API 失败显示错误提示而非空白页 | ✅ | `loadError` → `.pricing-error` 区块 + "重新加载"按钮 |
| 7 | `npm run build` 通过 | 见 §7 | — |
| 8 | `npm run lint` 无新增错误 | 见 §7 | — |
| 9 | 桌面/移动端布局不破 | ✅ | 沿用 `.pricing-cards` 网格断点（4/2/1）；骨架屏共用同一断点 |

## 4. 关键实现说明

### 4.1 权益结构适配层

后端契约兼容两种形态，前端 `normalizeFeatures()` 归一化：

```javascript
function normalizeFeatures(plan: BillingPlan): BillingPlanFeatureItem[] {
  if (plan.feature_items && plan.feature_items.length) {
    return plan.feature_items.map((item) => ({
      text: item.text,
      included: item.included !== false,
      tip: item.tip,
    }))
  }
  // 回退：string[] → 结构化项
  return (plan.features || []).map((text) => ({ text, included: true }))
}
```

**给 @backend 的请求**：请在 `/plans` 响应中返回 `feature_items: [{text, included, tip?}]`（可选字段），同时保留 `features: string[]`。前端优先用 `feature_items`，缺失时回退解析 `features`。

⚠️ 当前后端 `PricingService._extract_features()`（`backend/services/billing/pricing_service.py:331-332`）会把 `included: false` 的权益**直接丢弃**，`pricing.json` 的 `excluded_features` 数组也未透传到响应。因此在 `feature_items` 上线前，前端**无法渲染灰色叉号的"未包含"权益** —— 这是后端行为，不是前端 bug。

### 4.2 响应体解包

`frontend/src/api/client.ts` 的响应拦截器已 `return response.data` 解包 body，因此 `billing.plans()` 返回的是 `{ plans: [...] }` 而非 AxiosResponse。前端已兼容两种形态：

```javascript
const list = res?.plans || res?.data?.plans || []
```

### 4.3 定制定价展示

```javascript
function isCustomPricing(plan: BillingPlan): boolean {
  if (plan.price_display && plan.price_display.includes('定制')) {
    return true
  }
  return plan.id === 'enterprise'
}
```

命中时展示 `price_display || '定制'` + "联系我们"。

⚠️ 后端 `price_display` 对付费档返回的是 `"¥99"` / `"¥299"`（**已含货币符号**），对免费档返回 `"免费"`，对 enterprise 返回 `"定制"`。前端**只在定制价分支**使用 `price_display`；付费档仍用 `currencySymbol + price` 自行拼接，避免出现 `¥¥99`。

### 4.4 支付方式网格

从 `repeat(4, 1fr)` 改为 `repeat(auto-fit, minmax(140px, 1fr))`，避免只剩一个信用卡时占满整行过宽。

## 5. `/api/v1/billing/plans` 公开性核查结论

**结论：当前已是公开端点，无需 @backend 改动。**

核查证据：

1. `backend/routers/billing.py:161-171` — `list_plans()` 签名**没有** `Depends(get_current_user)`：

   ```python
   @router.get("/plans")
   async def list_plans() -> Dict[str, list]:
       """获取可用套餐列表"""
       return {"plans": [...]}
   ```

2. 同文件其余端点（`/checkout` L98、`/portal` L117、`/cancel` L131）**都有** `current_user: dict = Depends(get_current_user)`。

3. `backend/routers/billing.py:23` — `router = APIRouter(prefix="/api/v1/billing", tags=["计费管理"])`，router 级别**无** `dependencies=[...]`。

4. `backend/main.py:735` — `app.include_router(billing.router, tags=["计费管理"])`，include 时**未**传 `dependencies`。

5. `backend/main.py` 中 `app.add_middleware(...)` 仅注册了 `CatchAllExceptionMiddleware`、CORS、`APIVersionCompatMiddleware` —— **没有全局鉴权中间件**。鉴权是通过 FastAPI `Depends` 逐端点挂载的。

6. `backend/middleware/quota_middleware.py` 存在但**未在 main.py 注册**。

**因此 public landing 页（P4）可直接调用 `GET /api/v1/billing/plans` 取价，无需登录。**

⚠️ 唯一的例外路径：前端 axios 请求拦截器在有 token 时会带 `Authorization` 头，无 token 时不带 —— 后端忽略该头，行为一致。

## 6. 与 @backend / @architect 的接口对齐情况

### 6.1 已就绪（无需前端再改）

| 项 | 状态 | 证据 |
|----|------|------|
| `/plans` 从 `pricing.json` 派生 | ✅ 后端已接 | `backend/routers/billing.py:169-172` 调用 `pricing.get_plans()`；`backend/services/billing/pricing_service.py` 已存在 |
| 价格口径 | ✅ 与 Daniel 定稿一致 | `pricing.json`：free `price=0` / pro `price=99` / agency `price=299` / enterprise `price_display=定制` |
| `price_display` 字段 | ✅ 已有 | free=`免费`、pro=`¥99`、agency=`¥299`、enterprise=`定制` |
| `limits` 字段 | ✅ 已有 | `BillingPlanLimits` 类型已对齐 `max_websites` / `max_ai_generation_per_month` / `max_keywords` / `max_publish_per_month` / `max_seats` |
| `/plans` 公开可访问 | ✅ 公开 | 见 §5 |

### 6.2 仍需 @backend 跟进

| # | 事项 | 优先级 | 说明 |
|---|------|--------|------|
| 1 | 返回 `feature_items` 字段 | P1 | 见 §4.1。前端已支持，缺失时回退 `features` |
| 2 | 透传 `excluded_features` | P1 | `pricing.json` 已有该数组，但 `to_api_dict()` 未输出；不补则前端无法渲染灰色叉号权益 |
| 3 | `_extract_features` 保留 `included:false` 项 | P1 | 当前会直接丢弃（`pricing_service.py:331-332`），同上 |
| 4 | 返回 `period` / `description` / `featured` | P2 | 前端已支持，缺失时有回退（period 默认 "月"） |
| 5 | 付费档 `price_display` 是否含货币符号 | — | 当前为 `"¥99"`（含符号）。前端已规避 `¥¥99`，但建议后端统一为纯数字或前端专用字段 |

**前端已完全移除硬编码价格**，后端 `pricing.json` 一改，页面自动跟随，无需再动前端。

## 7. 构建与 lint 结果（实测）

| 命令 | 结果 | 实测输出 |
|------|------|---------|
| `npm run build` | ✅ 通过 | `✓ 1519 modules transformed.` / `✓ built in 6.68s` |
| `npx eslint src/views/Billing/Pricing.vue src/api/modules/billing.ts` | ✅ 0 errors / 259 warnings | 全部为 prettier 格式化提示（`delete the extra line break` / `insert a line break`） |
| `npx vitest run src/test/pricing-p0.spec.ts` | ✅ 16/16 通过 | `Test Files 1 passed (1)` / `Tests 16 passed (16)` / `Duration 483ms` |

**lint 基线对比**（用 `git stash` 暂存改动后跑同一命令）：

| 状态 | errors | warnings |
|------|--------|----------|
| 改造前（基线） | 0 | 289 |
| 改造后 | 0 | 259 |

→ **无新增 error，warning 减少 30 条**，全部 warning 均为 prettier 排版类，非本次引入。

> 注：本 worktree 初始状态**没有 `node_modules`**，首次构建前需执行 `npm install`（约 3 分钟）。
> 另：构建前建议 `rm -rf node_modules/.vite` 清缓存，避免 dist 不更新。
> 构建会自动改写 `frontend/components.d.ts`（unplugin-vue-components）与 `frontend/package-lock.json`，提交前请 `git checkout` 还原这两个文件。

### 7.1 新增单元测试

文件：`frontend/src/test/pricing-p0.spec.ts`（16 个用例）

| 分组 | 覆盖点 |
|------|-------|
| 定价页数据归一化 | feature_items 优先 / features 回退 / 空数组不抛错 |
| 定制定价判定 | `price_display` 含"定制" / `id==='enterprise'` 兜底 / 普通付费档不命中 / free 不命中 |
| 后端返回数据（价格口径） | free=0 / pro=99 / agency=299 / enterprise 定制 |
| 定价页交互 | 加载成功 / 加载失败显示错误态 / 免费版不开支付对话框 / 付费版开对话框 / enterprise 走联系销售 / 有 client_secret 提示已创建会话 / **无 client_secret 不 emit select 且不提示"已成功开通"** / checkout 抛错不 emit select |

### 7.2 自动化 grep 检查（全部通过）

```bash
$ grep -nE "\b(99|299|19|499)\b" frontend/src/views/Billing/Pricing.vue
（无输出）

$ grep -nE "微信|支付宝|钱包|wechat|alipay|wallet" frontend/src/views/Billing/Pricing.vue
（无输出）

$ grep -n "已成功开通" frontend/src/views/Billing/Pricing.vue
（无输出）
```

## 8. 已知限制

| # | 限制 | 说明 |
|---|------|------|
| 1 | USD 汇率为固定 7.0 | `getPrice()` 硬编码除以 7，属演示逻辑。真实多币种应由后端返回价格矩阵 |
| 2 | 骨架屏卡片数固定 4 | `skeletonCount = 4`，后端返回不同数量时骨架数量不跟随（可接受，避免布局抖动） |
| 3 | `featured` 徽标依赖后端 | 后端未返回 `featured` 时无"最受欢迎"徽标，`pro` 卡片也不会高亮 |
| 4 | 部分成功 UI 不在范围 | `content.publish` 多平台部分成功展示未实现 |

## 9. 给 QA 的验证指引

### 9.1 前端单点验证（mock / 拦截）

| 场景 | 做法 | 期望 |
|------|------|------|
| 正常加载 | 拦截 `/api/v1/billing/plans` 返回四档套餐 | 卡片显示 API 价格；骨架屏先出现后消失 |
| API 失败 | 拦截返回 500 | 显示 `.pricing-error`，出现"重新加载"按钮；**不出现空白页** |
| 空响应 | 拦截返回 `{plans: []}` | 显示"暂未获取到套餐信息" |
| feature_items 缺失 | 拦截只返回 `features: string[]` | 权益项全部以 included=true 勾选展示，不报错 |
| feature_items 存在 | 拦截返回含 `included:false` 的项 | 对应权益显示灰色叉号 |
| 无 client_secret | 拦截 `/checkout` 返回 `{status:'x'}` | 弹错误提示"支付渠道未配置…"，**不出现"已成功开通"**，对话框保持打开 |
| 有 client_secret | 拦截返回 `{client_secret:'cs_xxx'}` | 提示"已创建…支付会话，请完成支付"，对话框关闭 |
| 免费版 | 点击 free 卡片 | 不弹支付对话框，直接提示"已切换到 免费版" |

### 9.2 关键 grep 检查

```bash
# 无硬编码价格
grep -nE "\b(99|299|19|499)\b" frontend/src/views/Billing/Pricing.vue

# 无微信/支付宝/钱包
grep -nE "微信|支付宝|钱包|wechat|alipay|wallet" frontend/src/views/Billing/Pricing.vue

# 无假开通提示
grep -n "已成功开通" frontend/src/views/Billing/Pricing.vue
```

三条均应无输出。

## 10. 变更影响面

| 范围 | 影响 |
|------|------|
| 其他页面 | 无。`Pricing.vue` 仅被 `router/index.ts:43` 引用；`billing.ts` 新增字段全部可选，向后兼容 |
| 后端 | 未改动任何文件 |
| 数据库 | 无 |
| 公共 API | 未改动 |
