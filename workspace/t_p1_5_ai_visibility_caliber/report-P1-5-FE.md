# P1-5-FE · AI 可见度口径说明卡 + 趋势「采集模型变化」标注（前端）— 交接报告

- 分支：`wt/t_p1_5_fe_ai_vis_caliber`
- 上游依赖：`P1-5-BE`（t_dd826ea3，commit `6fda8be1`）已落地，`_trend_runs()` 已输出 `provider`/`model`
- 前端 Node：`/Users/yuanqingsong/.local/bin/node`（v22.23.1），符合 engines `>=22.12 <23`

---

## 一、做了什么

### A. 结果页固定口径说明卡
1. `aiVisibilityConstants.ts` 新增文案常量（文案落地裁判，页面不散写）：
   - `CALIBER_CARD_TITLE = "数据口径说明"`
   - `CALIBER_CARD_POINTS`（固定三条）：
     1. 「这里采到的是模型接口返回的结果，不等同于用户在某个消费端界面里看到的内容。」→ **API 采样 ≠ 消费端界面**
     2. 「数据用于观察变化方向，不代表任何榜单或名次。」→ **方向参考，非排名**（措辞避开 BANNED_PHRASES，不含「官方收录/排名/已被引用」类表述）
     3. 「每题样本数：每个问题按追踪器配置被重复采样，下列样本量即为口径分母（含失败与无回答）。」→ **每题样本数**
   - `CALIBER_SAMPLE_SIZE_LABEL` / `CALIBER_SAMPLE_SIZE_EMPTY`（未加载/无数据时占位「暂无」，不编造数字）
2. `AIVisibilityResults.vue` 新增说明卡（`data-testid="caliber-card"`）：
   - 放在 `v-if="tracker"` 区块**之外**（63 行已闭合），**固定呈现**，不随 tracker/数据状态消失
   - 每题样本数用真实数据：`coverage && coverage.expected > 0 ? coverage.expected : 「暂无」`，`coverage` 来自 `data.coverage` 回填的 ref（586 行），**不编造样本数**

### C. 趋势「采集模型变化」标注
1. `api/modules/aiVisibility.ts` 的 `TrendRunPoint` 同步新增 `provider?: string | null` / `model?: string | null`（可选可空，因历史空行缺省）。
2. `aiVisibilityConstants.ts` 新增：
   - `TREND_MODEL_CHANGE_NOTE = "采集模型变化，前后不可直接比较"`
   - `TREND_MODEL_CHANGE_TESTID = "trend-model-change"`
   - 纯函数 `hasTrendModelChange(runs)`：仅当**相邻两次采样 model 均非空且不等**才返回 true；任一缺 model ⇒ false
3. `AITrendChart.vue` 新增标注条（`v-if="modelChanged"`，`role="note"`）：
   - `modelChanged` computed：按 `created_at` 时间升序排序后调用 `hasTrendModelChange`（与图表 x 轴一致）
   - **是图上额外可见提示，不是第 6 个 comparison 状态**；未改 `TREND_COMPARISON_VIEWS` 五态语义、未接第三方引擎

---

## 二、与 BE 字段的核对结论

| 项 | BE 实测（6fda8be1） | 前端假设 | 结论 |
|---|---|---|---|
| 字段名 | `_trend_runs` 输出 `"provider": run.provider` / `"model": run.model`（service.py:1237-1238）；schema `TrendRunPoint.provider/model: Optional[str]` | `provider?/model?` | **完全一致，无差异** |
| 可空性 | 历史空行不回填 ⇒ 可为 null | `string \| null` 可选 | 一致，防御式可选处理正确 |

⇒ 无需按「以 BE 实测为准」调整字段名，前端假设与 BE 落地字段名吻合。

---

## 三、实测验证

### 1. 前端 typecheck（Node 22）
```
> vue-tsc --noEmit
exit 0
```

### 2. 目标两套件实跑
```
npx vitest run src/views/GEO/__tests__/aiVisibilityCaliber.spec.ts src/views/GEO/__tests__/aiVisibilityCopyRules.spec.ts
Test Files  2 passed (2)
     Tests  22 passed (22)
```
- `aiVisibilityCaliber.spec.ts`（新增，8 测）：
  - 说明卡结果页可见：`expect(text).toContain(CALIBER_CARD_TITLE)` + 遍历 `CALIBER_CARD_POINTS` 逐条 `toContain`（**文本断言**，mount 后 `wrapper.text()`）
  - 每题样本数用真实 `coverage.expected=7` 呈现（`data-testid="caliber-sample-size"` 文本为 `"7"`）
  - coverage 未加载不编造：样本数不匹配 `/^\d+$/`
  - 模型变化**出现**（相邻换模型，含乱序按时间升序判定）
  - 模型**相同**不出现；相邻 run **缺 model**（null/undefined）不出现；单 run 无相邻对不出现
  - `hasTrendModelChange` 纯函数真值表
  - 断言 comparison 仍为 comparable（不污染 5 态）
- `aiVisibilityCopyRules.spec.ts`（既有红线）：说明卡文案被「页面可见文本红线扫描」扫到，未命中 `BANNED_PHRASES`。

### 3. 变异测试（打红验证）
把 `hasTrendModelChange` 判定改成恒 `return false` 后重跑 caliber spec：
```
FAIL ... > 趋势 · 采集模型变化标注 > 相邻 run 换模型 → 显示标注条
  expect(note.exists()).toBe(true)   // 收到 false
FAIL ... > hasTrendModelChange 纯函数：换模型 true / 相同或缺省 false
  expect(...).toBe(true)             // 收到 false
Test Files  1 failed (1)
     Tests  2 failed | 6 passed (8)
```
- 变异前：目标两套件 **22 passed**
- 变异后：**2 failed**（组件级 + 纯函数级模型变化断言同时变红，正是标注失效的捕获点）
- 变异已还原，还原后重跑 **22 passed**。

### 4. GEO 全量回归
```
npx vitest run src/views/GEO
Test Files  17 passed (17)
     Tests  115 passed (115)
```

---

## 四、产出物路径
- 源码（本分支工作区，未提交）：
  - `frontend/src/api/modules/aiVisibility.ts`
  - `frontend/src/views/GEO/aiVisibilityConstants.ts`
  - `frontend/src/views/GEO/AIVisibilityResults.vue`
  - `frontend/src/views/GEO/components/AITrendChart.vue`
  - `frontend/src/views/GEO/__tests__/aiVisibilityCaliber.spec.ts`（新增）
- 交接文档：`workspace/t_p1_5_ai_visibility_caliber/report-P1-5-FE.md`（本文件）

## 五、给下游（reviewer / qa）的指引
1. 验证顺序：`npm run typecheck` → `npx vitest run src/views/GEO/__tests__/aiVisibilityCaliber.spec.ts src/views/GEO/__tests__/aiVisibilityCopyRules.spec.ts` → 需要更广回归时 `npx vitest run src/views/GEO`。
2. 红线复核：确认说明卡三条文案 + 模型变化提示均无「官方收录/排名/已被 AI 引用」类被禁表述（已通过 copy-rules 红线扫描）。
3. 变异复核：如需复现打红，临时把 `hasTrendModelChange` 改恒 false，caliber spec 应 2 failed；验证完还原。
4. 边界说明：模型变化标注依赖 runs[].model 回填（BE 6fda8be1 起）。存量历史空行 model 为空 ⇒ 按「缺 model 不显示」不标注，符合验收。标注是额外可见提示，不进入 5 种 comparison 状态。
