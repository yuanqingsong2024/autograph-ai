# UI 设计说明 — 定价页 API 派生改造（P0）

## 1. 背景与目标

定价页此前把四档套餐（价格、权益文案）硬编码在 `Pricing.vue` 里，后端 `/billing/plans` 只在 `onMounted` 里被用来**覆盖 price 字段**，权益文案则完全以前端为准。这导致：

- 价格口径有两处真相（前端硬编码 + 后端 pricing.json），改价必须改两处
- 后端 `/plans` 返回的 `features` 被前端忽略
- 任务单 P2 要求的"无支付信息也提示已开通"的演示逻辑仍在

本次改造目标：**价格与权益只在后端 `pricing.json` 一处定义，前端自动跟随**。

## 2. 现状问题定位

| # | 问题 | 位置 | 严重度 |
|---|------|------|--------|
| 1 | 四档套餐价格/权益全量硬编码 | `Pricing.vue:210-291` | P0 |
| 2 | `/plans` 响应只被用于覆盖 price，features 被丢弃 | `Pricing.vue:400-414` | P0 |
| 3 | 支付方式含钱包/微信/支付宝 | `Pricing.vue:294-299` | P0 |
| 4 | FAQ 第 4 条宣传微信/支付宝/银行转账 | `Pricing.vue:321` | P1 |
| 5 | checkout 无 `client_secret` 时仍 emit('select') + 提示"已成功开通" | `Pricing.vue:377-381` | P0 |
| 6 | API 失败时静默 catch，页面显示过期硬编码价格 | `Pricing.vue:411-413` | P1 |

## 3. 设计方案

### 3.1 数据流

```
后端 pricing.json
   ↓ @architect 产出
后端 GET /api/v1/billing/plans
   { plans: [{ id, name, price, price_display?, features[], feature_items?, limits?, period?, description?, featured? }] }
   ↓ axios 拦截器解包 body
billing.plans() → { plans: [...] }
   ↓ normalizeFeatures() 归一化
PlanView[] { ...plan, featureItems: [{ text, included, tip? }] }
   ↓ v-for
定价卡片
```

### 3.2 权益结构适配层

后端 `PricingService.to_api_dict()`（`backend/services/billing/pricing_service.py:97-115`）当前返回：

```json
{
  "id": "free",
  "name": "免费版",
  "price": 0,
  "price_display": "免费",
  "features": ["1 个网站", "每月 30 次 AI 生成", "..."],
  "limits": { "max_websites": 1, "max_ai_generation_per_month": 30, ... }
}
```

即 `features` 是**字符串数组**（后端 `_extract_features` 会把 `included: false` 的项直接剔除）。

任务单要求后端另加可选的结构化数组 `feature_items: [{text, included, tip?}]`，前端 `normalizeFeatures(plan)` 归一化规则：

| 后端字段 | 前端行为 |
|---------|---------|
| `feature_items` 存在且非空 | 直接使用，`included !== false` 视为 true，`tip` 透传 |
| `feature_items` 缺失/为空 | 回退：`features: string[]` 每项转成 `{ text, included: true }` |

**为什么不让后端只返回 `feature_items`**：`features: string[]` 已被现有接口契约与其他消费方依赖，不能破坏。两者并存、前端优先结构化字段，是兼容性最好的方案。

⚠️ **注意**：当前后端 `_extract_features` 会把 `included: false` 的权益**直接丢弃**（`pricing_service.py:331-332`）。因此在 `feature_items` 上线前，前端无法渲染灰色叉号的"未包含"权益 —— 这是后端行为，不是前端 bug。`pricing.json` 里的 `excluded_features` 数组目前也未透传到 API 响应。

### 3.3 价格展示

| 情形 | 判定 | 展示 |
|------|------|------|
| 定制定价 | `price_display` 含"定制"，**或** `id === 'enterprise'` | `定制` + "联系我们" |
| 免费 | `price === 0` | `免费` + "永久使用" |
| 付费 | 其他 | `¥ 99` + "/ 月" |

`period` 缺失时回退为 `月`。

⚠️ 后端 `price_display` 对付费档返回的是 `"¥99"` / `"¥299"`（**已含货币符号**）。前端只在定制价分支使用 `price_display`，付费档仍用 `currencySymbol + price` 自行拼接，避免出现 `¥¥99`。

### 3.4 支付方式

只保留信用卡：

```javascript
const paymentMethods = ref([
  { id: 'card', name: '信用卡', icon: CreditCard }
])
```

同时移除 `Wallet` / `Goods` / `Shop` 三个 icon import。支付方式网格从 `repeat(4, 1fr)` 改为 `repeat(auto-fit, minmax(140px, 1fr))`，避免单卡片时占满整行过宽。

### 3.5 checkout 演示逻辑清理

**改造前**（错误）：

```javascript
if (res?.client_secret) {
  emit('select', id); ElMessage.success('已创建支付会话…')
} else {
  emit('select', id)          // ← 假装开通成功
  ElMessage.success('已成功开通 X')
}
```

**改造后**：

```javascript
if (res?.client_secret || res?.data?.client_secret) {
  emit('select', id); ElMessage.success('已创建支付会话，请完成支付')
  showPaymentDialog.value = false
  return
}
// 无 client_secret：支付未配置，绝不能假装开通成功
ElMessage.error('支付渠道未配置，暂时无法完成支付。请联系客服协助开通。')
```

关键点：**无 `client_secret` 时不 `emit('select')`**，对话框保持打开，用户可重试或取消。免费版（`price === 0`）走 `handleSelectPlan` 的直接切换分支，不进 checkout。

### 3.6 加载态 / 错误态

三态互斥渲染，避免空白页：

| 状态 | 条件 | 渲染 |
|------|------|------|
| 加载中 | `loading === true` | `.pricing-skeleton` — 4 个骨架卡片（`el-skeleton`） |
| 失败 | `loadError !== null` | `.pricing-error` — 图标 + 标题 + 具体错误 + "重新加载"按钮 |
| 正常 | 其余 | `.pricing-cards` 套餐卡片 |

骨架屏与卡片网格共用 `repeat(4,1fr)` / `repeat(2,1fr)` / `1fr` 断点，切换时不产生布局跳动。

## 4. 交互流程

### 4.1 页面加载

```
mount
 → loading = true
 → GET /billing/plans
    ├─ 成功且 plans 非空 → plans = 归一化结果，loading = false
    ├─ 成功但 plans 为空 → loadError = '暂未获取到套餐信息'，loading = false
    └─ 失败 → loadError = 后端 message / 网络错误，loading = false
```

### 4.2 开通付费套餐

```
点击"立即开通"(price > 0)
 → 打开支付对话框
 → 点击"确认支付"
 → POST /billing/checkout
    ├─ 返回 client_secret → emit('select') + 提示"已创建支付会话，请完成支付" + 关闭对话框
    └─ 无 client_secret → ElMessage.error('支付渠道未配置…')，对话框保持打开
```

### 4.3 开通免费套餐

```
点击"立即开通"(price === 0)
 → 不弹支付对话框
 → emit('select', 'free') + 提示"已切换到 免费版"
```

## 5. 组件接口

### 5.1 API 类型（`api/modules/billing.ts`）

```typescript
export interface BillingPlanFeatureItem {
  text: string;
  included: boolean;
  tip?: string;
}

export interface BillingPlanLimits {
  sites?: number;
  ai_generations_per_month?: number;
  keywords?: number;
  seats?: number;
  articles_per_month?: number;
  [key: string]: number | undefined;
}

export interface BillingPlan {
  id: string;
  name: string;
  price: number;
  price_display?: string;          // 新增：后端格式化价格（如 "定制"）
  features: string[];             // 保留：向后兼容
  feature_items?: BillingPlanFeatureItem[];  // 新增：结构化权益
  limits?: BillingPlanLimits;     // 新增：限额
  period?: string;
  description?: string;
  featured?: boolean;
}
```

所有新增字段均为**可选**，旧后端返回也能正常工作。

### 5.2 视图模型

```typescript
interface PlanView extends BillingPlan {
  featureItems: BillingPlanFeatureItem[];  // 归一化后的结构化权益
}
```

## 6. 视觉规范

### 6.1 骨架屏

| 属性 | 值 |
|------|-----|
| 容器 | `.pricing-skeleton`，grid 4 列 / gap 24px / margin-bottom 64px |
| 卡片 | `.skeleton-card`，白底 / `var(--radius-lg, 16px)` 圆角 / 32px 内边距 / `var(--shadow-md)` |
| 内容 | `el-skeleton :rows="5" animated` |

### 6.2 错误态

| 元素 | 样式 |
|------|------|
| 容器 | `.pricing-error`，flex 纵向居中 / 64px 32px 内边距 / 白底卡片 |
| 图标 | 48px，`var(--el-color-danger)` |
| 标题 | 20px / 700 / `var(--text-strong)` |
| 描述 | 14px / `var(--text-secondary)` |
| 按钮 | `el-button type="primary"` |

## 7. 响应式

| 断点 | 卡片/骨架列数 |
|------|--------------|
| > 1024px | 4 |
| 641–1024px | 2 |
| ≤ 640px | 1 |

支付方式网格：`repeat(auto-fit, minmax(140px, 1fr))`，单信用卡时自适应宽度。

## 8. 可访问性

| 要求 | 实现 |
|------|------|
| 加载/错误语义 | `data-testid="pricing-skeleton"` / `data-testid="pricing-error"` 供测试定位 |
| 错误可恢复 | 提供"重新加载"按钮，键盘可达 |
| 图标语义 | 错误图标 `aria-hidden` 由 Element Plus 处理，按钮文案完整 |
| 对比度 | 复用既有 `--text-strong` / `--text-secondary` 令牌，主题自适应 |

## 9. 验收映射

| 验收项 | 实现 |
|--------|------|
| 无硬编码价格 | `grep -nE "\b(99|299|19|499)\b" Pricing.vue` → 无匹配 |
| 价格来自 API | `fetchPlans()` 单一数据源 |
| 支付方式只有信用卡 | `paymentMethods` 仅 1 项，FAQ 第 4 条已改 |
| checkout 无 client_secret 不假装开通 | 删除 else 分支的 emit，改为错误提示 |
| 免费版不弹支付对话框 | `handleSelectPlan` 中 `price === 0` 提前返回 |
| API 失败显示错误 | `loadError` + `.pricing-error` 区块 + 重试按钮 |
| 构建/ lint 通过 | 见交接文档 |
| 布局不破 | 沿用既有 `.pricing-cards` 网格与断点 |

## 10. 已知限制与后续

1. **后端 `/plans` 需改造**：当前后端返回的是旧硬编码数据（free 0 / pro 19 / agency 99 / enterprise 499），且不返回 `feature_items`。需 @backend 按 pricing.json 派生后前端才能显示正确价格。
2. **`/plans` 公开性**：已核查 `backend/routers/billing.py:161` 的 `list_plans()` **没有** `Depends(get_current_user)`，其余 billing 端点（checkout/portal/cancel）都有。`main.py` 未注册全局鉴权中间件（仅 CatchAllException / CORS / APIVersionCompat）。**结论：`/api/v1/billing/plans` 当前已是公开端点**，public landing 页可直接使用。
3. **USD 换算**：`getPrice()` 用固定 7.0 汇率在前端换算，属演示逻辑。若需真实多币种，应由后端返回换算后价格或价格矩阵。
4. **部分成功 UI**：`content.publish` 多平台部分成功的展示不在本次范围。
