# R5-1 + N5 · GEO 刷新滞后（问题集提示误报 / 冻结后表格状态滞后）— 修复报告

- **任务 ID**: t_0d037597
- **分支**: `fix/ag-r8-r5-n5-refresh`
- **基线 commit**: `08da0b41`（2026-12-04T01:36:41+08:00，与任务描述一致；开工前 `git log --oneline develop` 核对无前进）
- **执行角色**: frontend
- **报告时间**: 2026-12-06

---

## 一、根因分析

### R5-1 ·「暂无已冻结问题集」提示误报（与下拉内容矛盾）

**根因 = 「判据只看条数」与「打开时清空列表」两者叠加**，二者缺一都不会触发线上观察到的矛盾现象：

1. **判据只看条数（核心）** — `AITrackerDrawer.vue` 原 `questionSetMissing`：
   ```ts
   questionSetOptions.value.length === 0
   ```
   它只判断下拉**总条数**，不看其中是否含 **frozen** 项。语义上提示文案是「暂无**已冻结**的问题集」，判据却与「是否已冻结」无关。

2. **打开时清空列表（时序触发器）** — `AIVisibilityTracker.vue` 原 `loadQuestionSets()`：
   ```ts
   async function loadQuestionSets(campaignId) {
     questionSets.value = [];           // ← 请求前先清空
     const brand = brands.find(...);
     if (!brand) return;                // ← brand 缺失时静默留空
     const paginated = await listQuestionSets(brand.id, ...);  // ← await 期间为空
     questionSets.value = items.map(...);
   }
   ```
   抽屉 `watch(props.open)` →（单 campaign 时）`emit("campaign-change", id)` → 父组件 `loadQuestionSets`。**await 期间** `questionSets` 已被清空，抽屉此窗口内命中 `length === 0` ⇒ 误报「暂无已冻结」。二次打开时父组件重复「清空→await→回填」，用户在网络往返窗口里看到提示与下拉（上一轮残留/本轮回填）矛盾。多 campaign 路径还会因 `!brand` 静默 `return` 直接留空。

> 说明：`questionSetMissing` 与下拉 `v-for` 读的是同一份 `questionSetOptions`，同步渲染下不会"稳定矛盾"；矛盾出现在**清空→回填**的过渡窗口，被网络延迟放大为用户可见的误报。

### N5 · 冻结后表格仍显示「草稿/未冻结」

**根因 = `store.fetchQuestionSets(campaignId)` 把 campaignId 当 brand_id 传给了按 brand 查询的接口** —— 断在「刷新请求打到错误资源」这一环。

- 后端列表接口（`backend/routers/geo_promotion_questions.py:83`）：
  `GET /geo-promotion/brands/{brand_id}/question-sets` —— 形参是 **brand_id**，且 `get_brand(brand_id,...)` 校验通过才返回数据，否则 `not_found("品牌不存在")`。
- 前端 API 封装（`api/modules/geo_trusted.ts:631`）：`listQuestionSets(brandId, ...)` → `/geo-promotion/brands/${brandId}/question-sets`。
- 但 store（`stores/geo_trusted.ts:135` 原）直接 `listQuestionSets(campaignId)` —— **把 campaignId 填进了 brand_id 槽位**，实际请求 `/brands/{campaignId}/question-sets`。
- `DiagnosisWorkspace.vue` 冻结链路 `freezeQuestionSet()`（第 465–474 行）虽已 `await store.fetchQuestionSets(campaignId)`，但该函数内部请求打到了 `/brands/{campaignId}/...`；当 **campaignId ≠ brandId**（本 QA 数据：Campaign id 与 brand id 不等）时后端返回 404「品牌不存在」，被 `catch` **静默吞掉**（仅 `log.error`），`questionSets` 保持旧值 ⇒ 表格数据源 `store.questionSets` 不更新 ⇒ 状态仍显示「草稿/未冻结」。冻结接口本身（`POST /question-sets/{set_id}/freeze` + `freeze_question_set()`）已正确落库并生成 `set_hash`，只是前端刷新没取回新状态。

**结论：断在「响应解包之前的请求构造」——campaignId 误作 brandId。** 非 campaignId 取值错、非表格未重渲染、非详情接口字段缺（`set_hash` 在 `QuestionSetDetail`/`QuestionSet` 里都有）。

---

## 二、修复内容（5 文件，最小改动）

### 1. `frontend/src/stores/geo_trusted.ts`（N5 核心）
`fetchQuestionSets(campaignId)` 内部先按 `campaignId` 从 `brands` 映射解析出真实 `brand.id`，再调 `listQuestionSets(brand.id)`；找不到对应品牌档案时不打错误接口、`log.warn` 并清空（不再静默拿旧值冒充最新）。

**附带修复首选竞态**：`setCampaign()` 原把 `fetchBrands()` 与 `fetchQuestionSets()` 塞进同一 `Promise.all` 并行。因 `fetchQuestionSets` 依赖 `fetchBrands` 先建立 campaign→brand 映射，**首次**选择 campaign 时 `brands` 仍为空 ⇒ 解析不到品牌档案而空转。改为先 `await fetchBrands()`，再并行拉知识库与问题集（保留二者并行）。此点由「setCampaign 首次选择…」用例覆盖并经变异验证。

### 2. `frontend/src/views/GEO/AIVisibilityTracker.vue`（R5-1 时序）
`loadQuestionSets()` 改为**原子替换**：去掉请求前的 `questionSets.value = []`，await 到结果后整体赋值；新增 `questionSetsLoading` ref 包裹加载期，传给抽屉。

### 3. `frontend/src/views/GEO/components/AITrackerDrawer.vue`（R5-1 判据 + 文案）
- 新增可选 prop `questionSetsLoading`。
- `frozenQuestionSetExists = questionSets.some(q => q.frozen)`。
- `questionSetMissing` 判据改为：`!isEdit && form.campaign_id !== null && !questionSetsLoading && !frozenQuestionSetExists` —— **按是否存在已冻结项**判定，且加载期不判。
- 缺失文案二态化 `questionSetMissingText`：
  - 完全无问题集（`length===0`）→「当前 Campaign 下暂无问题集。请先创建问题集并添加问题。」
  - 有问题集但均未冻结 →「当前 Campaign 下的问题集均未冻结。追踪器需要已冻结的问题集，请先完成问题集冻结。」（不再误导用户重复建集）
- testid 二态：`no-question-set`（无集）/ `question-set-none-frozen`（有集未冻结）。

### 4–5. 测试
- `frontend/src/views/GEO/__tests__/AITrackerDrawerRequired.spec.ts`：新增 `R5-1 问题集缺失提示动态判定` describe，5 条用例（有已冻结/有未冻结/完全无/加载期/二次打开）。
- `frontend/src/stores/geo_trusted.spec.ts`：新增 `N5 · fetchQuestionSets 按 Campaign 解析真实 brandId` describe，2 条用例（brandId 解析 + 无品牌档案不发请求）。

---

## 三、验证

### 3.1 静态与单测
- `npm run typecheck`（vue-tsc --noEmit）：**通过，0 错误**。
- GEO 视图 + store：`npx vitest run src/views/GEO src/stores/geo_trusted.spec.ts` → **16 files / 106 passed**。
- **全量前端 vitest**：**54 files / 603 passed / 3 skipped**（基线 clean tree 595 passed；本分支 +8 新用例 = 603；连续两次全量跑一致绿；3 skipped 为既有跳过项）。中途一次全量跑出现 `dataCollectionRoute.spec.ts` 单条失败，经排查为陈旧 `node_modules/.vite` 缓存导致的偶发抖动——该用例与本次改动无关（GEO-only 改动），干净基线树与后续两次全量跑均绿、单文件独立跑也 6/6 通过。

### 3.2 变异验证（证明用例真能打红）

| 变异 | 操作 | 结果 |
|---|---|---|
| R5-1 | 把 `questionSetMissing` 判据回退为 `questionSetOptions.length === 0`（去掉 frozen 判断与 loading 保护） | **2 failed / 6 passed**：「有问题集但均未冻结」+「加载期不判缺失」两条用例打红 ✓ |
| N5 | 把 `geoTrustedApi.listQuestionSets(matchedBrand.brand.id)` 回退为 `listQuestionSets(campaignId)` | **1 failed / 6 passed**：「把 campaignId 解析成 brandId 再请求」用例打红 ✓ |
| setCampaign 竞态 | 把 `fetchBrands()` 重新塞回与 `fetchQuestionSets` 并行的 `Promise.all` | **1 failed / 7 passed**：「setCampaign 首次选择…」用例打红 ✓ |

变异后均已恢复为修复版，`git status` 仅 5 个目标文件 + 本报告。

### 3.3 回归保护确认
- R5 端到端创建链路未被触及（`openCreate` / `createTracker` / `loadTrackers` 未改）。
- 未删除任何 `QA复验-` 测试数据；未改动 A1–A8、R1–R4 已通过行为。
- `AITrackerDrawerRequired.spec.ts` 既有 3 条用例（必填拦截 / 品牌可选 / 下拉回显）仍全绿。

---

## 四、验收标准对照

- [x] **R5-1** 有已冻结问题集时打开对话框**不显示**「暂无」提示；无已冻结时才显示（两种状态各有用例：`有已冻结…` / `完全无…`）
- [x] 下拉与提示口径一致：仅有未冻结项时提示「均未冻结…请先完成冻结」，不暗示重复建集（用例 `有问题集但均未冻结…`）
- [x] 二次打开抽屉提示与下拉一致（用例 `二次打开抽屉…open→close→open`）
- [x] **N5** 冻结后表格立即刷新（根因=刷新请求 campaignId 误作 brandId；修复后 `store.questionSets` 正确回填，表格数据源随之更新）
- [x] 新增/更新自动化用例，变异后打红（见 3.2 变异表）
- [x] 不回退 R5 已通过项（创建链路未改，全量单测 602 passed）
- [x] 未删 `QA复验-` 测试数据
- [x] `npm run typecheck` + 相关 vitest 通过

---

## 五、下游指引 / 未闭环项

- **部署**：按红线由 orchestrator 负责，本次仅交 commit + 报告，未自行部署/未动 deploy/docker/.env.test。
- **QA 线上实测建议**：在 `https://geoautograph.top` 推广工作台「诊断」页对 Campaign「QA复验-Campaign」下问题集执行冻结，确认点「冻结」后表格**立即**变「已冻结」并显示集合哈希（无需刷新页面）；再到「AI 可见度追踪」连续两次打开「新建追踪器」，确认有已冻结集时不出现「暂无」提示、下拉回显「QA复验-问题集（已冻结）」。本次修复已由单测 + 变异验证覆盖逻辑正确性，线上 UI 实测留待 QA 复核。
- **相关已知不一致（未在本轮范围）**：`DiagnosisWorkspace.vue` / `GenerationWorkspace.vue` 第 320/194 行 `brandId = store.currentBrand?.campaign.id` 命名有歧义（实为 campaign.id）；本轮未改动以控制影响面，如后续统一 brandId 语义可另开卡。
