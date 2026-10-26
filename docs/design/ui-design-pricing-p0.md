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

同时移除 `Wallet` / `Goods` / `Shop` 三个 icon import。页面不再展示支付方式网格；付费 CTA 打开的支付对话框内只展示一个 100% 宽的信用卡支付卡片，默认选中。企业版直接走联系销售，不打开信用卡支付对话框。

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

支付方式不再作为页面级网格展示。最终方案（见 9A.3）：**支付对话框内单张 100% 宽信用卡卡片**，默认选中，右侧品牌图标组总宽 ≤ 112px。

`.payment-methods` 网格样式处置：该容器仍在支付对话框内（`<el-dialog>` 的 `.payment-content` 中），但**样式改为单卡片布局**，删除 `repeat(auto-fit, minmax(140px, 1fr))`；保留容器类名以便前端最小改动，内部渲染单个 `.payment-method`，宽度 100%，高度 64px，border 1px `border-default`，选中态 `border-color: var(--action-primary)` + 2px 内描边。若前端希望彻底简化，可移除 `.payment-methods` 网格容器，直接渲染单张卡片，二选一均可，视觉结果一致。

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
| 支付方式只有信用卡 | `paymentMethods` 仅 1 项，FAQ 第 4 条已改；对话框单信用卡卡片 100% 宽 |
| checkout 无 client_secret 不假装开通 | 删除 else 分支的 emit，改为错误提示 |
| 免费版不弹支付对话框 | `handleSelectPlan` 中 `price === 0` 提前返回 |
| API 失败显示错误 | `loadError` + `.pricing-error` 区块 + 重试按钮 |
| 构建/ lint 通过 | 见交接文档 |
| 布局不破 | 沿用既有 `.pricing-cards` 网格与断点 |

## 9A. P0 视觉与信息架构补充规范

> 本节对齐 Daniel 唯一口径（¥0/99/299/定制），补充四档卡片的视觉分区、不包含项处理、单信用卡支付布局、企业版定制价格位与响应式策略。前端实现以本节为准；上文 §6/§7 属于既有 API 派生改造，继续有效。

### 9A.1 资源额度 + 功能权益双区结构

每张卡片将权益拆为两段，避免“数字额度”与“功能权益”混排错位：

```text
┌─────────────────────────────┐
│ Pro 专业版        最受欢迎  │
│ 高级 SEO/GEO 内容增长       │
│ ¥99 / 月                    │
├─────────────────────────────┤
│ 资源额度                    │  ← 标题 12px/600, text-secondary
│ 最多 5 个网站               │  ← 数字 15-16px/700
│ 每月最多 1000 次 AI 生成     │
│ 最多 50 个关键词            │
│ 每月 100 篇发布             │
├─────────────────────────────┤  ← 1px border-subtle 分隔
│ 功能权益                    │
│ ✓ 高级 SEO + GEO 优化       │
│ ✓ Answer Block 优化         │
│ ✓ 趋势追踪 / 流量预警       │
│ [立即开通]                  │
└─────────────────────────────┘
```

- 资源额度区与功能权益区之间使用 `border-subtle` 分隔线和 16px 间距。
- 额度行高 32px；数字单位不换行，`white-space: nowrap`。
- 企业版额度区显示“不限网站 / 不限生成 / 不限关键词 / 不限席位”，不用 `∞`。
- 卡内使用 flex column，CTA `margin-top: auto` 保证四卡 CTA 底部对齐。

### 9A.2 不包含项视觉（禁用红色删除线）

free 明确不包含：Answer Block 优化、批量生成、多平台发布、API。

- 不包含项使用 16px `text-tertiary` 图标 + 14px `text-tertiary` 文案，透明度 ≥ 0.72。
- 不使用红色、警告色、删除线、大叉号。
- 正式套餐不出现“规划中/实验/即将推出”。
- tip 文案只用于解释差异，例如“升级专业版以使用此功能”。
- 移动端默认折叠“查看全部权益”，但关键不包含项仍展示。

### 9A.3 单信用卡支付布局

- 页面套餐卡不展示支付方式网格。
- 支付对话框内使用单个横向信用卡卡片，宽度 100%，高度 64px，默认选中。
- 右侧可放 Visa/Mastercard/UnionPay 图标组，总宽 ≤ 112px。
- 企业版不进入支付对话框，点击“联系销售”走销售邮箱/表单。

### 9A.4 企业版“定制”价格位

- 价格位主文本：`定制`，字号 32–40px/700，与其它价格金额基线对齐。
- 次级文本 13px：`按部署规模与服务范围评估`。
- CTA 固定为“联系销售”，与其它卡片 CTA 底部对齐。
- 页面底部企业 CTA 可保留，但行为与卡片 CTA 一致，不重复权益/价格。

### 9A.5 响应式策略

| 断点 | 布局 |
|------|------|
| > 1024px | 四列等高，gap 16px，padding 24px |
| 641–1024px | 2×2 网格，pro 保持 featured 标记 |
| ≤ 640px | Pro 默认展开置顶；free/agency/enterprise 折叠为摘要条（名称/价格/1 行额度/展开按钮），一次只展开一张非 Pro 卡；若产品不接受折叠则四卡纵列，首屏仅显示价格+额度+CTA，权益区“查看全部权益”折叠 |

移动端卡片 padding 16px、gap 12px；页面左右 padding 12px。支付对话框宽度 `calc(100vw - 24px)`。

### 9A.6 额度文案

卡片直接展示“最多 5 个网站”“每月最多 1000 次 AI 生成”等带数字的硬额度；企业版使用“不限”。避免“无限”表述。数字与单位不得拆行。

### 9A.7 验收补充

- 四档卡片均含资源额度 + 功能权益两区。
- 数字型额度完整：1/5/20 个网站、30/1000/5000 次生成、5/50/200 关键词、10 席位、100 篇/月。
- free 不包含项为灰色弱化，无红色删除线；无“规划中/实验”。
- 支付对话框只展示一个信用卡支付方式。
- 企业版价格位“定制”+“联系销售”。
- 1440/1024/375 三档策略符合 9A.5。
- 未擅自修改 Daniel 定稿数字。

### 9A.8 企业版「联系销售」接邮箱交互

**形态：联系销售弹窗（Dialog），最小可用**

不建议仅使用裸 `mailto:` 链接：用户场景是“咨询定制报价”，需要上下文（规模/需求）才能让销售跟进。采用 400px 弹窗表单，提交后由前端组装 mailto 链接或调用配置的销售接口。MVP 最小可用：弹窗 + 表单 + 组装 mailto。

**弹窗结构**

```text
┌──────────────────────────────────┐
│ 联系销售                          │
│ 获取企业版定制方案报价             │
│                                   │
│ 姓名          [输入]             │
│ 公司/团队     [输入]             │
│ 邮箱          [输入]             │
│ 需求描述      [textarea 3行]      │
│                                   │
│         [取消]   [提交意向]       │
└──────────────────────────────────┘
```

**字段与校验**

| 字段 | 类型 | 校验 | 占位 |
|---|---|---|---|
| 姓名 | input | 必填，≤30 字 | 请输入您的姓名 |
| 公司/团队 | input | 可选，≤60 字 | 公司或团队名称 |
| 邮箱 | input | 必填，邮箱格式 | 用于接收报价 |
| 需求描述 | textarea | 可选，≤500 字 | 部署规模、所需能力、时间计划 |

- 失焦 + 提交双时机校验，错误 12px `--el-color-danger`。
- 提交按钮：`提交意向`，loading 状态。

**提交与反馈**

- 提交成功后组装 `mailto:sales@example.com?subject=企业版定制咨询&body=…`（邮箱从后端配置读取，前端不硬编码），并 `window.location.href` 触发默认邮件客户端。
- 反馈：Toast 成功提示“已为您打开邮件客户端，提交后销售将在 1 个工作日内联系您”。
- 若 `mailto` 不可用（如桌面 Electron 环境无默认邮件客户端）：显示内联提示“无法打开邮件客户端，请直接发送邮件至 sales@example.com 或使用下方复制按钮”。
- 复制按钮：复制完整 mailto 正文到剪贴板，成功 Toast“已复制咨询内容”。
- 失败提示：提交中网络错误（若调用销售接口）显示页内 Alert + 重试，不关闭弹窗。
- 取消/关闭：未完成提交不执行任何动作。

**视觉**

- 弹窗宽度 400px（移动端 `calc(100vw - 24px)`）。
- 表单 label 13px `text-secondary`，输入框标准 EP 样式 + 品牌紫焦点环。
- 主按钮品牌紫 `--action-primary`；次级按钮 default。
- 深色主题与支付对话框一致，仅切换令牌。

**触发**：企业版卡片 CTA“联系销售”与页面底部企业 CTA 均打开同一弹窗，不重复出现第二套表单。

### 9A.9 移动端折叠态视觉细节

**折叠摘要条（free / agency / enterprise）**

```text
┌────────────────────────────────────┐
│ 免费版              ¥0     ＋      │
│ 1 网站 · 30 次/月 生成              │
└────────────────────────────────────┘
```

- 摘要条高度 64px，横向：左 = 套餐名（15px/600），中 = 关键额度摘要 1 行（12px `text-tertiary`，最多 2 个关键额度，用 `·` 分隔），右 = 价格（14px/600）+ 展开图标。
- 默认展开的 Pro 卡使用完整卡片样式（与桌面一致，padding 16px）。

**展开/折叠交互**

- 点击**整条摘要条**可展开/收起（整行可点，符合移动端触控）。
- 右侧 chevron 图标：收起状态 `ArrowDown`，展开状态 `ArrowUp`；图标 16px `text-tertiary`，不单独作为按钮（整条点击），但保留 `aria-expanded` 状态和按钮语义。
- 折叠条与展开内容为**同一张卡**，展开时内容区以高度过渡展开，不用独立新卡片；动画 180ms ease-out，`prefers-reduced-motion` 时直接切换无动画。

**互斥行为**

- 同一时间只展开一张非 Pro 卡；展开新卡时旧卡自动收起。
- 收起动画与展开动画可重叠（旧卡先收、新卡后开，各 180ms），避免视觉跳变；实现简单时可采用 220ms 交错。
- 当前展开的卡片：`aria-expanded="true"`，其余为 `false`；折叠条 `aria-label="展开{套餐名}详情"`。
- Pro 卡固定展开，不受互斥影响，始终完整展示资源额度 + 功能权益 + CTA。
- 折叠状态下 CTA 不展示（避免用户在未比较权益时误点开通）；展开后才出现 CTA。

**关键额度摘要规则**

| 套餐 | 摘要文案 |
|---|---|
| 免费版 | `1 网站 · 30 次/月 生成` |
| 代理版 | `20 网站 · 5000 次/月 生成` |
| 企业版 | `定制 · 不限资源` |

摘要文案使用后端 limits 派生，不硬编码数字；未提供 limits 时回退为价格行。


## 10. 已知限制与后续

1. **后端 `/plans` 需改造**：当前后端返回的是旧硬编码数据（free 0 / pro 19 / agency 99 / enterprise 499），且不返回 `feature_items`。需 @backend 按 pricing.json 派生后前端才能显示正确价格。
2. **`/plans` 公开性**：已核查 `backend/routers/billing.py:161` 的 `list_plans()` **没有** `Depends(get_current_user)`，其余 billing 端点（checkout/portal/cancel）都有。`main.py` 未注册全局鉴权中间件（仅 CatchAllException / CORS / APIVersionCompat）。**结论：`/api/v1/billing/plans` 当前已是公开端点**，public landing 页可直接使用。
3. **USD 换算**：`getPrice()` 用固定 7.0 汇率在前端换算，属演示逻辑。若需真实多币种，应由后端返回换算后价格或价格矩阵。
4. **部分成功 UI**：`content.publish` 多平台部分成功的展示不在本次范围。
