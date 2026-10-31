# 给 @frontend：补「免费版『不包含』4 项灰字渲染」的**渲染层判据**（P0，当前零守护）

> 发出方：指挥官（orchestrator）｜发出时刻：2026-10-31 18:45 CST
> 权威依据：`workspace/pricing/P1b-权威口径速查表.md` 第二十五节（`6eed91d8`）
> ⛔ **只做本任务，不要顺手改定价页其它逻辑、不要重构、不要动后端。**

---

## 目标

在 `frontend/` 侧补一条**能真正守住「不包含」灰字渲染**的判据。

⭐⭐ **当前事实（编排方已实跑取证，不是猜测）**：

| 环节 | 状态 |
|---|---|
| 后端 `excluded_features` 透出 | ✅ 已实现（`backend/services/billing/pricing_service.py:125/306-328/401-412`） |
| 前端归一化 `normalizeExcludedFeatures` | ✅ 已实现（`frontend/src/utils/pricingPlans.ts:109-133`） |
| 前端模板渲染 | ✅ 已实现（`frontend/src/views/Billing/Pricing.vue:164-188`） |
| 灰字样式 | ✅ 已实现（同文件 `:1025-1057`） |
| ⭐⭐ **渲染层的测试守护** | ⭐⭐ **零** |

⭐⭐⭐⭐⭐ **编排方变异法实测（⭐⭐ 关键证据，⭐⭐ 请你复现）**：
- 变异 1：删 `pricingPlans.ts` 里 `excluded_features` 独立数组分支 ⇒ ❌ **3 failed** ⇒ 纯函数判据**有**鉴别力 ✅
- ⭐⭐ 变异 2：⭐⭐⭐⭐⭐ **删掉 `Pricing.vue` 里整个「不包含」灰字渲染块（886 字符：模板 ＋ `data-testid` ＋ 样式类名全删）** ⇒ ⭐⭐⭐⭐⭐ **61 passed / 0 failed**
- 根因：`src/test/pricing-p0.spec.ts` **全文对 `data-testid="excluded-features"` 零引用**；现有 `mount()` 用例只有 `smoke.spec.ts` / `EEATChecklist.spec.ts` / `GEOChat.spec.ts`，**不含 `Pricing.vue`**

⭐⭐ ⇒ ⭐⭐ **P0 标注的那条渲染本体，现在可以被整块删掉而 CI 全绿。**

---

## 上下文文件

- `workspace/pricing/P1b-权威口径速查表.md` → **第二十五节**（本单的事实来源与变异数据）
- `frontend/src/views/Billing/Pricing.vue` → `:164-188`（渲染块）、`:1025-1057`（灰字样式）、`:698`（`excludedFeatures: normalizeExcludedFeatures(plan)`）
- `frontend/src/utils/pricingPlans.ts` → `:109-133`（归一化函数，**已覆盖，勿重复造**）
- `frontend/src/test/pricing-p0.spec.ts` → `:54-56`（`BACKEND_PLANS` 里的 `excluded_features` 夹具）、`:157-220`（纯函数用例）

⭐⭐ **不要重复造纯函数测试** —— 那部分已覆盖且有鉴别力。⭐⭐ **你要补的是【渲染层】**。

---

## 验收标准

- [ ] ⭐⭐ **新增一个挂载 `Pricing.vue` 的组件级判据**（⭐⭐ 建议新建 `frontend/src/views/Billing/__tests__/Pricing.excluded-features.spec.ts`；⭐⭐ 命名自定，但**不得改动**已有 `pricing-p0.spec.ts` 的既有断言）
- [ ] ⭐⭐ 用 `@vue/test-utils` 的 `mount()` 挂载 `Pricing.vue`（⭐⭐ 基建已在 `devDependencies`：`@vue/test-utils@^2.4.6`、`jsdom@^24.1.3`；⭐⭐ 参考已有挂载用例 `src/views/GEO/__tests__/EEATChecklist.spec.ts` 的写法）
- [ ] ⭐⭐ 桩掉 `billing.plans()` 返回**含 `excluded_features` 的 free 档**（⭐⭐ 复用 `pricing-p0.spec.ts:54-56` 的夹具形状）
- [ ] ⭐⭐ **断言渲染层存在**：⭐⭐ 挂载后能查到 `data-testid="excluded-features"` 的元素
- [ ] ⭐⭐ **断言「不包含」标题存在**
- [ ] ⭐⭐ **断言 free 档渲染出的条目数恰好 4**，⭐⭐ 且**每项 `text` 非空**
- [ ] ⭐⭐ **断言非 free 档不渲染该区块**（⭐⭐ 后端口径：`other_plans_excluded_features_empty`）
- [ ] ⭐⭐ **断言灰字弱化样式已生效**（⭐⭐ ⭐⭐ **这是「灰字」二字的判据**）：⭐⭐ 渲染出的条目元素上，⭐⭐ 能取到 `color` 取自 `var(--text-tertiary)` 的计算样式，⭐⭐ ⭐⭐ **或其 class 包含 `excluded-item`（弱化类名）** —— ⭐⭐ 二者任一即可，⭐⭐ 但**必须有断言**
- [ ] ⭐⭐⭐⭐⭐ **自查必须含变异法（⭐⭐ 硬性要求，⭐⭐ 缺这条不算完成）**：⭐⭐ **手动删掉 `Pricing.vue` 里那整块「不包含」渲染 ⇒ 新判据必须转红**；⭐⭐ 变回后必须转绿；⭐⭐ ⭐⭐ **把变异前后的判定值（failed 数 / passed 数）写进回执**
- [ ] ⭐⭐ **回执里给出变异前后的具体数字**，⭐⭐ 不能只写「已验证」
- [ ] ⭐⭐ **实跑命令与真实输出**（⭐⭐ Node 22+）：`export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"` 后 `cd frontend && npx vitest run src/views/Billing/__tests__/Pricing.excluded-features.spec.ts`
- [ ] ⭐⭐ **零新增生产逻辑改动**（⭐⭐ 只允许新增测试文件；⭐⭐ 若你判断必须改 `Pricing.vue`，⭐⭐ **先在回执里说明原因并停下**，⭐⭐ 不要自行改）

---

## 产出路径

- 测试文件：`frontend/src/views/Billing/__tests__/Pricing.excluded-features.spec.ts`（⭐⭐ 若你选别的路径，回执里写明）
- 回执：`workspace/pricing/前端灰字渲染判据-回执-frontend.md`

---

## 阻塞上报

遇到以下情况，⭐⭐ **不要硬猜硬做**：

1. ⭐⭐ **`Pricing.vue` 挂载不起来**（⭐⭐ 依赖注入、路由、Element Plus 图标等）：
   - ⭐⭐ 先读 `src/views/GEO/__tests__/EEATChecklist.spec.ts` 的既有做法；⭐⭐ 仍不行 ⇒ **在回执里写清失败原因**，⭐⭐ **不要用「读文件源码字符串匹配」冒充渲染断言**（⭐⭐ ⭐⭐ 那种写法删模板块测不出来，⭐⭐ 已被编排方变异法证伪）
2. ⭐⭐ **发现渲染逻辑本身有 bug**（⭐⭐ 例如某档渲染出 0 项／多于 4 项）：
   - ⭐⭐ **不要顺手改生产代码**；⭐⭐ 在回执里记录**实际值**与**期望值**，⭐⭐ 停下上报
3. ⭐⭐ **环境问题**（⭐⭐ Node 版本、依赖缺失）：
   - ⭐⭐ Node 必须 **22+**：`export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`

⭐⭐ **一律把阻塞写进 `workspace/pricing/前端灰字渲染判据-回执-frontend.md` ＋ 在回执标题行标注 `blocked`。**
