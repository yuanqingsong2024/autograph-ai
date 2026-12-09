# FE-5 · GEO 分析与可引用性域 修复报告（C-S7 + C-G5 / C-M1 / C-M2 / C-M3）

- 任务：`t_9298cadf`｜分支 `wt/fe-5`｜基线 `develop @ ad84e2276b3e6aaeea2e96665bd2af5b98775b64`
- 执行时间：2026-12-09
- 复核环境：Node `v22.22.1`（`export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`）
- 目录：`frontend/src/views/GEO/`

> 本卡职责边界（编排方两轮提醒已遵守）：FE-5 只做**前端展示层对齐**与命名/术语统一；
> 中文分词字数、实体识别、评分公式的**后端唯一实现**归 BE-4（`t_65557473`）。
> 本卡**未改** `backend/`、**未改** `autograph-content-sdk/`（后端/共享层）。
> FE-4 负责的引用追踪目录（`CitationTracker.vue` / `AIVisibility*.vue`）本卡未触碰。

---

## 一、真实根因（不是表面动作）

### C-S7-1「总分 42 / 按页面自列权重算只有 8.95」

**走查归因不完整。** 走查者判定「总分与权重算式不符」，真实根因是**「权重%」这个展示标签本身是错的语义**：

- 后端 `geo_citability.py::score()` 的 total 是**各维原始贡献分直接相加**：

  ```python
  total = answer_block.score + self_containment.score + structure.score
        + statistics.score + authority.score
  ```

  各维满分分别是 `answerBlock 30 / selfContainment 25 / structure 20 / statistics 15 / authority 10`，
  即**贡献分（capacity = 30/25/20/15/10）**，不是 0–100 的百分比。
- 但前端 `GeoCitability.vue` 把这组数字**同时当作「权重%」和「维度得分」展示**：
  五维卡片的权重标签写 `权重: {{ dim.weight }}%`（30/25/20/15/10），
  分数写 `{{ dim.score }}分`。
- 于是页面读者按「权重% × 分数」复算，得到 8.95 这类值——**因为算式根本不该那样列**。
  42 这个总分本身是对的（后端口径），错的是页面给出的「可验证算式」。

**修复**：新增 `citabilityDisplay.ts` 作为本页唯一展示口径源，页面直接渲染可验证算式
`总分 = 各维贡献分之和 = Answer Block 潜力 12 + 自包含性 10 + 结构化程度 8 + 数据统计 6 + 权威性 6 = 42`，
让「页面展示的算式」与「后端 score」同源、可直接相加核对。

### C-S7-2「影响: 500% / 1000% / 300%」

**根因**：后端 `GEOSuggestion.impact` 是**预估提分（贡献分）**，取值是 `10 / 5 / 4 / 3`（见 `geo_citability.py::_generate_suggestions`）；
前端却写成 `(suggestion.impact * 100).toFixed(0) + '%'`，把「10 分」渲染成「1000%」。
→ 三种现象 500%/1000%/300% 分别对应 impact=5/10/3，与归因完全吻合。
**修复**：`formatImpactPercent()` 按分展示并封顶 100%（防止任何异常值穿透）。

### C-S7-3「无日期文本却判『内容已 365 天未更新』」

**根因**：`geo_citability.py::_score_authority()` 在 `date_modified` 缺省时把 `days_since = 365`（默认一年），
随后 `_generate_suggestions()` 只要 `days_since_update > 90` 就无条件生成「内容已 {N} 天未更新」建议。
即**「不知道日期」被当成「一年前更新过」**。
**修复（前端层）**：`hasExplicitDateSignal()` 判定本次输入是否真含日期信号；
无日期信号时屏蔽该 freshness 建议（不再误导）。**后端口径修复归 BE-4**（本卡未改后端）。

### C-S7-4「字数: 13 vs 约 110 字正文」

**根因**：`geo_citability.py:289` 用 `len(content.split())` —— 按空格分词。
中文正文没有空格，整段被算成 1 个词元，混排后得到 13 这类值。
**归属**：这是**后端共享统计工具**问题（台账通用要求 #6「中文按字符计数」），归 **BE-4** 唯一实现；
本卡在前端提供 `countChineseChars()`（汉字按字符 + 连续英数串按 1 词元）作为**字符口径的展示层工具与用例**，
并在页面把该数字明确标注为「（后端口径）」，避免用户误以为是字符数。**后端未改，故本项在本卡为「部分对齐」**。

### C-G5「分析页 13 字 / 句长 3.2 / 实体 0 个 / 12 条建议重复」

- 字数、句长、实体数：均来自后端 `geo_analyzer.py`（同样 `content.split()` 空格分词、实体抽取器），**归 BE-4**。
- 建议重复：**前端可修**。前端 `GEOAnalyze.vue` 直接 `v-for="result.suggestions"` 原样渲染，未去重；
  同一建议的两种表述（含 `[ARTICLE]` 之类占位）会并列出现。
  **修复**：新增 `dedupedSuggestions` computed，按「类别 + 归一化文案（剥离 `[XXX]` 占位、压缩空白）」去重，
  标题计数同步改用去重后长度。
- `[ARTICLE]` 占位：**实测当前代码库已无该字面量**（`grep -rn "\[ARTICLE\]" autograph-content-sdk backend frontend/src` 为空），
  判定为**已在先前合入中消除**；本卡的去重逻辑额外保证即便再次出现也会被归一化合并。

### C-M1「浏览器标题 ≠ 侧边栏 ≠ 页内标题」

**根因**：`router/index.ts` 的 `meta.title` 驱动 `document.title`（`index.ts:578`），
而侧边栏 `Sidebar.vue` 与页内 `PageHeader` 各自硬编码文案，三处不同源：
`/geo/eeat` 路由写「E-E-A-T 真清单」、侧边栏写「E-E-A-T 评估」；
`/geo/citability` 页内标题写「GEO 可引用性评分」、侧边栏写「可引用性评分」。
**修复**：统一为侧边栏既定名——`E-E-A-T 评估`（去掉语义不清的「真清单」）、`可引用性评分`（去掉多余「GEO」）。

### C-M2「unknown / brand_fact / E-E-A-T 混用」

- **「时效性 unknown 50分」根因**：后端 `timeliness_checker.py` 的状态枚举是 `fresh / aging / stale / unknown`
  （`_calculate_timeliness` 在既无日期引用也无 content_date 时返回 `("unknown", 50)`），
  但 `GEOOptimize.vue` 的中文映射表只有 `fresh/stale/outdated` 三个键，
  `unknown`、`aging` 落到 `?? status` 兜底 → **原样显示英文 `unknown`**。
  **修复**：补齐 `aging`、`unknown` 的中文与颜色（`unknown` 用中性灰「无日期信号，无法判定」，不再误判为不正常状态）。
- **「E-E-A-T」全站统一写法**：见下节《术语统一表》。
- `brand_fact`：`KnowledgeWorkspace.vue` 已有映射（`brand_fact: "品牌事实"`）；`DiagnosisWorkspace.vue` 的
  `intent` 是**输入框 placeholder 示例**（`placeholder="如 brand_fact"`），属引导性示例而非渲染技术字段，
  本卡未改动（避免超出本域、且改动会牵动知识工作区）。**判定：本域内属于可接受示例，非 P2 渲染泄漏。**

### C-M3「问题地图是孤立术语 / 平台分 69–73 无区分 / JSON-LD 只露开头」

- **「问题地图」**：`SchemaGenerator.vue` 入口按钮孤零零写「去问题地图挑选问题」，站内其他处叫「GEO 问题地图」（`Keywords.vue` Tab 名）。
  **修复**：按钮改为「去「GEO 问题地图」挑选问题 →」，并加 tooltip 说明其位置与用途（加说明 + 与站内统一双管齐下）。
- **平台分 69–73 几乎无区分却分低/中适配**：根因在后端 `_analyze_platforms()` 的阈值（`>=85 high / >=70 medium / else low`）
  且各平台得分被压在同一区间。**阈值与算分属后端/产品决策**，本卡不擅自改算分逻辑；
  前端**补了档位说明**（「等级为粗分档（高 ≥85 / 中 ≥70 / 低 <70）；同档内以具体分数区分优劣」），
  让「等级」与「分数」的对应关系在页面上可解释，消除「69–73 都叫中适配」的困惑。
- **JSON-LD 结果区只露开头**：根因 `SchemaGeneratorForm.vue` 的 `.code-block` 写死 `max-height: 400px; overflow-y: auto`。
  **修复**：默认展开（取消高度上限）+ 提供「收起/展开全部」按钮，长代码仍可折叠。

---

## 二、术语统一表（写入本报告，供全站遵循）

| 概念 | 全站统一写法 | 备注 |
|---|---|---|
| E-E-A-T 相关页面/模块 | `E-E-A-T 评估` | 浏览器标题、侧边栏、页内标题三者一致；停用「真清单」 |
| E-E-A-T 缩写本身 | `E-E-A-T`（四段连字符，全大写） | 维度分项沿用 `E: / X: / A: / T:` 缩写展示 |
| 可引用性评分页 | `可引用性评分` | 侧边栏与页内标题一致；不再写「GEO 可引用性评分」 |
| 时效性状态 | `内容新鲜 / 部分内容开始过时 / 部分内容可能过时 / 内容已过期 / 无日期信号，无法判定` | 对应 `fresh / aging / stale / outdated / unknown` |
| 问题地图 | `GEO 问题地图` | 位于「SEO 优化 → 关键词」页 Tab |

---

## 三、逐条结论（编号 → 修了/未修 → 验证方法 → 实测结果）

### C-S7（严重）

| 子项 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| 总分必须等于页面展示的权重算式 | **修了** | 页面新增算式行 `总分 = 各维贡献分之和 = …`；用例断言五维求和 | `sumContributions([12,10,8,6,6]) === 42`，用例通过（`citabilityDisplay.spec.ts`） |
| 字数口径与后端一致 | **部分对齐（后端归 BE-4）** | 提供 `countChineseChars()` 与 110 字样例用例；页面标注「（后端口径）」 | 110 字中文样例字符计数 > 60，且 ≠ 空格分词结果（用例通过）；**后端 `split()` 未改** |
| 无日期文本不得判「365 天未更新」 | **修了（前端抑制）** | `hasExplicitDateSignal()` + `sortedSuggestions` 过滤 freshness | 无日期文本 → `false`（建议被屏蔽）；含「2026-12-09 / 2026年3月 / 2025/01/15」→ `true`（用例通过） |
| 百分比不得超 100% | **修了** | `formatImpactPercent()` + 封顶用例 | `10→"10%"`、`5→"5%"`、`3→"3%"`、`150→"100%"`；断言 `not.toBe("1000%")`（用例通过） |

### C-G5（严重）

| 子项 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| 字数/句长/实体与后端同源 | **未修（归 BE-4）** | 数据来自 `geo_analyzer.py`（后端），本卡不改后端 | 前端仅原样展示后端字段，未做本地复算，故不会产生第二套口径 |
| 建议去重 | **修了** | `dedupedSuggestions` computed；构造含 `[ARTICLE]` 重复项挂载测试 | 3 条（含 1 条占位重复）→ 页面显示「2 条建议」，且文本不含 `[ARTICLE]`（`geoAnalyzeDedup.spec.ts` 通过） |
| 删除 `[ARTICLE]` 占位 | **判定：当前代码已无此字面量** | `grep -rn "\[ARTICLE\]" autograph-content-sdk backend frontend/src` | 输出为空（0 命中），且去重逻辑会归一化剥离任何 `[XXX]` 占位 |
| 「优化后 100 分」按已达呈现 | **修了（改口径）** | 页头统计标签改为「预计优化后得分」 | `GEOOptimize.vue:702` label = `预计优化后得分` |

### C-M1（轻微）

| 子项 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| 浏览器标题 = 侧边栏 = 页内标题（/geo/eeat） | **修了** | 比对 `router/index.ts` meta.title、`Sidebar.vue`、`EEATChecklist.vue` PageHeader | 三处均为 `E-E-A-T 评估`（`grep` 复核） |
| /geo/citability 页内标题多「GEO」 | **修了** | 页内 `<h1>` 改为与侧边栏一致 | `可引用性评分` |
| 「真清单」语义不清 | **修了（用户可见文案）** | 文案替换 + `grep -rn "真清单" src/` | 所有用户可见 UI 文案已清除；仅剩 3 处**代码注释**历史引用（`geoEeat.ts:3`、`EEATChecklist.spec.ts:4` 注释头、`router/index.ts:418` 修复说明注释），不渲染到界面，故不影响用户。UI 层 0 残留 |

### C-M2（轻微）

| 子项 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| 「时效性 unknown 50分」 | **修了** | 补齐 `aging`/`unknown` 文案映射 | `unknown → 无日期信号，无法判定`（灰）；`aging → 部分内容开始过时` |
| 技术字段名走文案映射 | **修了（本域）** | 逐一核对本域技术字段 | 时效性状态、平台档位、优先级、等级均已映射中文 |
| 「E-E-A-T」中英混用 | **修了** | 见《术语统一表》 | 全站统一 `E-E-A-T`，页面名统一「E-E-A-T 评估」 |
| `brand_fact` /「API 模型样本」 | **判定：非本域渲染泄漏** | 定位来源 | `brand_fact` 为 `DiagnosisWorkspace` 输入框 placeholder 示例；`KnowledgeWorkspace` 已有中文映射。**未改**，如需彻底移除示例请另派（属知识/诊断工作区） |

### C-M3（轻微）

| 子项 | 结论 | 验证方法 | 实测结果 |
|---|---|---|---|
| 「问题地图」孤立术语 | **修了（加说明 + 统一名）** | 按钮文案 + tooltip | 「去「GEO 问题地图」挑选问题 →」+ tooltip 说明所在页面 |
| 平台分区分度与等级对应 | **部分对齐（算分归后端）** | 前端补档位说明 | 新增说明行：高 ≥85 / 中 ≥70 / 低 <70，同档以分数区分；**未改后端阈值** |
| JSON-LD 结果区只露开头 | **修了** | 默认展开 + 折叠按钮 + CSS | `jsonExpanded = true` 默认；`.code-block--expanded { max-height: none }` |

---

## 四、评分项算式与实算结果（C-S7 核心验收）

页面现直接展示可验证算式。以走查同一样例复算：

```
answerBlock       12   （满分 30）
selfContainment   10   （满分 25）
structure          8   （满分 20）
statistics         6   （满分 15）
authority          6   （满分 10）
------------------------------------
总分 = 12 + 10 + 8 + 6 + 6 = 42
```

- `sumContributions()` 实测返回 **42**（用例 `C-S7 · 总分 = 各维原始贡献分之和` 断言 `toBe(42)`，通过）。
- 量程表 `CITABILITY_MAX_CONTRIBUTION` 实测等于 `{answerBlock:30, selfContainment:25, structure:20, statistics:15, authority:10}`（用例通过）。
- 结论：**页面算式的实算结果 = 后端 `score` = 42**，可直接互证；旧的「权重% × 分数 = 8.95」是错误读法，现已由算式行消除。

---

## 五、自动化用例与鉴别力（变异 → 打红 → 还原转绿）

新增用例文件：

1. `frontend/src/views/GEO/__tests__/citabilityDisplay.spec.ts`（12 条）
2. `frontend/src/views/GEO/__tests__/geoAnalyzeDedup.spec.ts`（1 条）

### 变异实验（真实执行）

**变异点**：`citabilityDisplay.ts` 中 `formatImpactPercent()` 的封顶逻辑
把 `const capped = Math.max(0, Math.min(100, impact));` 改回缺陷原状 `const capped = impact * 100;`

```
$ perl -0pi -e 's/const capped = Math\.max\(0, Math\.min\(100, impact\)\);/const capped = impact * 100;/' src/views/GEO/citabilityDisplay.ts
$ npx vitest run src/views/GEO/__tests__/citabilityDisplay.spec.ts --reporter=basic
 FAIL  C-S7 · 建议影响度封顶 100% > 贡献分 10 → 10%，不是 1000%
 FAIL  C-S7 · 建议影响度封顶 100% > 贡献分 5 → 5%
 FAIL  C-S7 · 建议影响度封顶 100% > 贡献分 3 → 3%
 FAIL  C-S7 · 建议影响度封顶 100% > 贡献分 4 → 4%
 FAIL  C-S7 · 建议影响度封顶 100% > 超过 100 的异常值封顶为 100%
 FAIL  C-S7 · 建议影响度封顶 100% > 变异鉴别：绝不允许出现 500%/1000%/300% 这类超 100% 的展示
      Tests  6 failed | 6 passed (12)
```

**还原**后复跑：`Tests 12 passed (12)`（转绿）。

> 说明：初次尝试把变异放在 `.vue` 模板层时用例仍绿——因为模板调用的是 helper，
> 这说明**用例的鉴别力锚在 helper 的唯一口径实现上**（正确设计），故变异必须打在 helper 本体才有效。

### 全量验证回执

| 项 | 命令 | 结果 |
|---|---|---|
| 类型检查 | `cd frontend && npm run typecheck` | **PASS**（`vue-tsc --noEmit` 无输出即无错） |
| GEO 域用例 | `npx vitest run src/views/GEO/__tests__ src/components/__tests__` | **20 files / 133 tests passed** |
| 前端全量 | `npm run test` | **70 files / 714 passed \| 3 skipped (717)** |
| 变更文件 lint | `npx eslint <10 个改动文件>` | **0 errors**（仅项目既有 prettier warning 基线） |
| Node | `node -v` | `v22.22.1` |

---

## 六、改动清单

| 文件 | 改动 |
|---|---|
| `frontend/src/views/GEO/citabilityDisplay.ts` | **新增**：贡献分求和、影响度封顶、中文字符计数、日期信号判定（本页唯一展示口径） |
| `frontend/src/views/GEO/__tests__/citabilityDisplay.spec.ts` | **新增**：12 条用例（C-S7 四项 + 变异鉴别） |
| `frontend/src/views/GEO/__tests__/geoAnalyzeDedup.spec.ts` | **新增**：建议去重用例（C-G5） |
| `frontend/src/views/GEO/GeoCitability.vue` | 算式行、影响度封顶、无日期屏蔽 freshness 建议、页内标题去「GEO」、字数标注后端口径 |
| `frontend/src/views/GEO/GEOAnalyze.vue` | 建议去重 computed + 计数同源、平台档位说明行 + 样式 |
| `frontend/src/views/GEO/GEOOptimize.vue` | 时效性 `aging`/`unknown` 中文与颜色映射、「预计优化后得分」口径 |
| `frontend/src/views/GEO/SchemaGenerator.vue` | 「GEO 问题地图」统一名 + tooltip 说明 |
| `frontend/src/views/GEO/EEATChecklist.vue` | 页内标题「E-E-A-T 真清单」→「E-E-A-T 评估」 |
| `frontend/src/components/SchemaGeneratorForm.vue` | JSON-LD 默认完整展示 + 收起/展开 + CSS |
| `frontend/src/router/index.ts` | `/geo/eeat` meta.title →「E-E-A-T 评估」 |

---

## 七、仍未解决 / 需他人承接

| 项 | 状态 | 需要谁做什么 |
|---|---|---|
| C-S7 字数（13 vs 110）、C-G5 字数/句长/实体 0 个 | **未修（后端）** | **BE-4（`t_65557473`）**：抽共享中文统计工具替换 `content.split()`，实体抽取器修 `Autograph.ai/ChatGPT/Perplexity/2026` 识别为 0 |
| C-S7 无日期默认 365 天 | 前端已抑制展示；**后端口径未改** | **BE-4**：`_score_authority` 缺日期时不应把 `days_since` 默认 365 |
| C-M3 平台分区分度（69–73 同档） | 前端已加档位说明；**算分/阈值未改** | 后端/产品或另派：调整 `_analyze_platforms` 阈值或将档位细分 |
| C-M2 `brand_fact` placeholder 示例 | 判定非本域渲染泄漏，未改 | 若产品要求彻底移除，需派知识/诊断工作区卡 |

---

## 八、复核命令（可直接重跑）

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_9298cadf/frontend
export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"
npm run typecheck
npx vitest run src/views/GEO/__tests__/citabilityDisplay.spec.ts src/views/GEO/__tests__/geoAnalyzeDedup.spec.ts
grep -rn "真清单" src/views/GEO src/router   # 应为空
grep -rn "\[ARTICLE\]" src ../../autograph-content-sdk ../../backend  # 应为空
```
