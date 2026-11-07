# PERF-BUDGET-ALIGN-01 · 统一预算口径 修复报告

- **卡号**：`t_4e291cac`（看板 `autograph-ai`）
- **角色**：前端（凌霄）
- **工作区**：`/Volumes/software/new-code/autograph-budget-align`
- **分支**：`feat/perf-budget-align-20261107`（起点 `8384cca3` = develop tip）
- **日期**：2026-11-07
- **Node**：`v22.23.1`（`/Users/yuanqingsong/.local/bin/node`）

---

## 一、结论摘要

| 项 | 结果 |
|---|---|
| 选定方案 | **方案 B（明确废弃内联预算 —— 但保留了运行时读取真值源的能力，见 §二）** |
| `build-optimize.js` 内联预算字面量 | **已全部删除**（`500*1024 / 100*1024 / 200*1024 / 1024*1024 / 3*1024*1024 / 5*1024*1024` → 0 处） |
| 是否仍判字节预算 | **否**（判定职责唯一归属 `monitor-performance.js`） |
| 是否读取真值源 | **是**，运行时读取 `frontend/performance-budget.json`，读不到 **fail-closed `exit 2`** |
| 变异命中 | **True**（真值源上限 2,097,152 B → 1 B，判定 `warn` → `exceed`） |
| `performance-budget.json` 是否被改 | **未改动**（`git diff` 为空） |
| `npm run build` | **RC=0** |
| `npm run typecheck` | **RC=0，0 error** |
| `npx vitest run` | **257 passed / 3 skipped / 22 files**（达标） |
| 变异/门禁自检脚本 | `verify-budget-align.js` → **11/11 PASS，RC=0** |
| CI | **run `42393171394` → `success`（5/5 job 全绿）**，见 §八.3 |

---

## 二、选定方案与理由（**写死：方案 B 的实质 + 方案 A 的 fail-closed 保障**）

### 2.1 为什么不是纯方案 A

卡面给的方案 A 是「删除内联字面量，改为运行时读 `performance-budget.json`，分桶口径与 JSON 字段**一一对应**」。

**这条在真值源当前的 schema 下无法诚实完成**，理由是硬事实：

`frontend/performance-budget.json`（唯一真值源）**只有 3 个预算字段**，且口径是**首屏 `transferSize` 求和**，没有任何分桶预算：

```json
"budgets": {
  "loadTimeMs": 3000,
  "transferSizeBytes": 2097152,
  "warnAtBytes": 1950000
}
```

要做「分桶与 JSON 字段一一对应」，就必须给真值源**新增** `javascript / stylesheet / images / fonts / total` 五个分桶上限字段。而：

1. 卡面明确警告 —— **PERF-MONITOR-01 正在另一分支给 `performance-budget.json` 增加字段**，并明令「**不要猜字段名**」「你的实现必须**不依赖**那些新字段，且合并时不得冲突」。凭空造五个分桶字段名 = 直接违反该约束，且必然与 PERF-MONITOR-01 的字段设计撞车。
2. 这两套口径**本来就不是同一个指标**：真值源是「首屏浏览器 `transferSize` 求和」（未压缩、含跨源），而 `build-optimize.js` 的数的是「`dist` 目录全量文件字节数」。把后者套上前者的数值做判定，本身就是**制造新的口径漂移**——正是本卡要消灭的东西。
3. 历史上这套内联预算的真实处境：**不参与 CI、不 `exit 1`**，`images`/`fonts` 两个桶还因为桶名不匹配（`image` vs `images`）**恒为 0**，是一段**从未真正生效的死口径**。给它补字段相当于复活一个没人用的门禁。

### 2.2 因此采用：**方案 B（明确废弃内联预算）**

按卡面方案 B 的要求执行：

- **删掉** `build-optimize.js` 里全部内联预算阈值字面量；
- 文件头**明确注明**「预算唯一真值源 = `performance-budget.json`，本脚本不再判预算」；
- 判定职责**唯一**归属 `frontend/scripts/monitor-performance.js`（它已经运行时读真值源、读不到 `exit 2`）。

### 2.3 但方案 B 里额外做了一件「方案 A 式」的事，且它带来两个好处

仅仅「删掉」会让报告的预算段落变成空白（信息损失）。所以本实现**同时**让 `build-optimize.js`：

1. **运行时读取** `frontend/performance-budget.json`（与 monitor 同源）；
2. **读不到即 fail-closed `exit 2`**（沿用 monitor 既有约定，绝不静默回落内置默认值）；
3. 只在报告里**引用**真值源的数值（硬上限 / 预警线 / 数据来源 / schemaVersion）供人查阅，**不做通过-失败判定**。

这样既满足方案 B「明确废弃判定」的语义，又拿到了方案 A 的两个可验证好处：

- **可变异验证**：脚本的判定级别确实随真值源数值变化 ⇒ 证明它真读了真值源，而不是还在用字面量（§五）；
- **单一真值源**：预算数字只存在于 JSON 一处，脚本没有任何第二份数值。

### 2.4 与真值源新字段的兼容策略（防 PERF-MONITOR-01 冲突）

`loadBudgetSource()` 的字段依赖被刻意收窄：

- **强依赖（缺失即 fail-closed）**：只有 `budgets.transferSizeBytes` 一个字段；
- **可选引用（缺失即显示「未设置」）**：`budgets.warnAtBytes`、`budgets.loadTimeMs`；
- **完全忽略**：任何新增字段（如 fonts 目录体积上限等）。

⇒ PERF-MONITOR-01 往真值源里加多少字段都不会让本脚本报错或漂移；本脚本也**不写入**该 JSON，`git diff` 对该文件为空 ⇒ **合并零冲突**。

---

## 三、改动前 `build-optimize.js` 行为实测（**复现编排方结论**）

命令（`frontend/` 目录）：

```bash
rm -rf node_modules/.vite
node scripts/build-optimize.js; echo RC=$?
```

### 3.1 退出码

```
RC=0
```

⇒ **确认：不判红、不 `exit 1`**，与编排方预期一致。

### 3.2 输出（结尾部分，节选原文）

```
🔤 Optimizing fonts...
✅ Analyzed 2 font files
📋 Generating asset manifest...
✅ Asset manifest generated: .../dist/asset-manifest.json
📈 Generating performance report...
✅ Performance report generated: .../dist/performance-report.json
✅ Build optimization completed

📊 Build Statistics:
📁 Total files: 164
📏 Total size: 10.81 MB

📋 By file type:
  image: 38 files, 6.23 MB
  stylesheet: 54 files, 1.36 MB
  font: 2 files, 8.94 KB
  html: 1 files, 15.01 KB
  javascript: 68 files, 3.2 MB
  json: 1 files, 235 Bytes
RC=0
```

**关键事实：控制台一行预算告警都没有**——`checkPerformanceBudgets()` 的结果只写进 `dist/performance-report.json`，从不打印、从不让进程失败。

### 3.3 改动前的判定结果（`dist/performance-report.json` 的 `budgets` 段，原文）

```json
{
  "javascript": { "budget": 512000, "actual": 3353559, "status": "fail", "overage": 2841559 },
  "stylesheet": { "budget": 102400, "actual": 1430322, "status": "fail", "overage": 1327922 },
  "images":     { "budget": 1048576, "actual": 0,       "status": "pass" },
  "fonts":      { "budget": 204800,  "actual": 0,       "status": "pass" },
  "total":      { "budget": 3145728, "actual": 11337268,"status": "fail", "overage": 8191540 }
}
```

⇒ 三个桶 `status: "fail"`，**进程依然 RC=0**。这就是「第三套口径」的实际状态：**红着也不会拦任何人**。

### 3.4 改动前还实测到的一个隐藏 bug（本卡顺带消除）

`images` / `fonts` 桶 `actual` **恒为 0**，尽管 `dist` 里实际有 38 张图（6.23 MB）和 2 个字体（8.94 KB）。

根因：`getFileType()` 返回的类型名是**单数** `"image"` / `"font"`，而 `checkPerformanceBudgets()` 的桶键是**复数** `"images"` / `"fonts"`，于是 `budgets[type]` 永远匹配不上，累加从未发生。这段死口径已随本卡整体删除。

---

## 四、预算文件读取失败时的行为证据（**fail-closed**）

### 4.1 端到端：真值源被挪走，跑真实脚本

```bash
mv performance-budget.json /tmp/pb-moved.json
node scripts/build-optimize.js; echo RC=$?
mv /tmp/pb-moved.json performance-budget.json
```

实测输出（原文）：

```
🚀 Starting build optimization...
::error file=frontend/performance-budget.json::性能预算读取失败：文件缺失或不可读（ENOENT）
[build-optimize] 无法取得唯一真值源 /Volumes/software/new-code/autograph-budget-align/frontend/performance-budget.json（文件缺失或不可读（ENOENT））。按 fail-closed 策略退出，不使用内置默认值。
RC=2
```

⇒ **RC=2（非 0）**；
⇒ **在建构建之前就退出**（读真值源是第 0 步，先于 `npm run build`）——预算源都拿不到就不浪费一次全量构建；
⇒ 退出码 `2` 与 `monitor-performance.js` 的 fail-closed 约定一致；
⇒ **没有任何「回落默认值」的分支**（代码里不存在默认预算常量）。

### 4.2 三种读不到的情形（自检脚本 `verify-budget-align.js` 实测）

```
✅ PASS · fail-closed: 文件缺失必须抛错（不回落默认值） · threw BudgetSourceError: 文件缺失或不可读（ENOENT）
✅ PASS · fail-closed: JSON 解析失败必须抛错 · threw BudgetSourceError: JSON 解析失败（Expected property name or '}' in JSON at position 2 (line 1 column 3)）
✅ PASS · fail-closed: 缺少 budgets.transferSizeBytes 必须抛错 · threw BudgetSourceError: 缺少 budgets.transferSizeBytes（或不是正整数）
```

---

## 五、变异验证（**命中 True**）

### 5.1 端到端：把真值源上限改到 `1 B`，跑真实脚本

改前（真值源原值）：`budgets.transferSizeBytes = 2,097,152`，`warnAtBytes = 1,950,000`

```bash
node -e "…j.budgets.transferSizeBytes=1; j.budgets.warnAtBytes=1; …"
node scripts/build-optimize.js
```

实测 stdout（原文，真值源被改到 1 B 后）：

```
📐 Budget source: frontend/performance-budget.json (schemaVersion 2, hard limit 1 B)
...
📐 Budget source: frontend/performance-budget.json
  hard limit (transferSize): 1 Bytes
  warn line: 1 Bytes
  build output total (另一口径，仅参考): 10.81 MB
  reference level: exceed
```

实测 `dist/performance-report.json` 的 `budgetReference` 段（原文）：

```json
{
  "hardLimitBytes": 1,
  "warnAtBytes": 1,
  "level": "exceed",
  "headroom": -11337267,
  "measured": {
    "image":      { "count": 38, "size": 6528623, "referenceLevel": "exceed" },
    "stylesheet": { "count": 54, "size": 1430322, "referenceLevel": "exceed" },
    "font":       { "count": 2,  "size": 9156,    "referenceLevel": "exceed" },
    "html":       { "count": 1,  "size": 15373,   "referenceLevel": "exceed" },
    "javascript": { "count": 68, "size": 3353559, "referenceLevel": "exceed" },
    "json":       { "count": 1,  "size": 235,     "referenceLevel": "exceed" }
  }
}
```

### 5.2 变异前后判定值对照

| 项 | 变异前（真值源原值） | 变异后（上限改 1 B） | 是否随真值源变化 |
|---|---|---|---|
| `hardLimitBytes` | `2,097,152` | `1` | ✅ |
| `warnAtBytes` | `1,950,000` | `1` | ✅ |
| 判定级别 `level` | `exceed`（10.81 MB 远超 2 MB） | `exceed` | 同档（见下） |
| `hardLimitHeadroomBytes` | `-9,240,116`（= 2,097,152 − 11,337,268） | `-11,337,267`（= 1 − 11,337,268） | ✅ |
| 逐桶 `referenceLevel` | 部分 `normal`/`warn` | 全部 `exceed` | ✅ |

**变异命中判定 = True**（真值源数值 `2,097,152 → 1` 直接改变了脚本报告的 `hardLimitBytes` / `headroom` / 逐桶级别；若脚本仍在用内联字面量，这些值不会随 JSON 变化）。

> 说明：为什么主判定的 `level` 在「已超出状态下再改小上限」看起来同档 —— 因为两个上限都低于 10.81 MB 的构建产物体积，`exceed` 前后一致是**正确**行为，不是没读真值源。为了证明「上限变化确实会跨档」，自检脚本另做了**三档探针**（§5.3）。

### 5.3 三档探针：同一份产物体积 + 三个不同真值源 ⇒ 必须落到三个不同级别

```
✅ PASS · 变异：三档真值源 ⇒ 判定级别必须分别落到 exceed/warn/normal · exceed档=exceed / warn档=warn / normal档=normal
✅ PASS · 变异：真值源上限改到 1 B ⇒ 判定级别必须随之变化 · before level=warn (limit=2097152 B) → after level=exceed (limit=1 B)
✅ PASS · 变异：真值源上限抬到 1 GB ⇒ 判定级别必须回到 normal · level=normal
✅ PASS · 变异：数值差额（上限余量）必须随真值源变化 · before=97152 B → after=-1999999 B
```

### 5.4 自检脚本总结果

```
✅ ALL PASS (11/11)
VERIFY_RC=0
```

覆盖：3 条 fail-closed + 1 条基线读数 + 6 条变异（数值/级别/三档/差额）+ 1 条源码交叉证据。

**真值源已确认还原**：`git diff --exit-code frontend/performance-budget.json` → 通过（`BUDGET_FILE_UNCHANGED`）。

---

## 六、交叉证据：全仓 grep（命令 + 原文输出）

### 6.1 `build-optimize.js` 内不再有任何内联预算字面量

```bash
grep -nE "500|100|200|1024|3[[:space:]]*\*" frontend/scripts/build-optimize.js | grep -E "\*[[:space:]]*1024"
```

输出：
```
  << 0 hit >>
```

文件里 `1024` 的**唯一**残留是 `formatBytes()` 的单位换算常量（`const k = 1024;`），不是阈值：

```bash
grep -n "1024" frontend/scripts/build-optimize.js
```
输出：
```
707:    const k = 1024;
```

### 6.2 全仓：`budget: <数字>` 形式的阈值定义

```bash
grep -rn -E "budget[[:space:]]*:[[:space:]]*[0-9]" \
  --include="*.js" --include="*.ts" --include="*.mjs" --include="*.vue" . \
  | grep -v node_modules | grep -v "/dist/" | grep -v "^./docs/"
```

输出：
```
  << 0 hit >>
```

⇒ **全仓已不存在第二套 `budget: N` 口径**，唯一预算数值源就是 `frontend/performance-budget.json`。

### 6.3 全仓：任意 `N * 1024` 形式（宽口径，用来说明剩余命中均与性能预算无关）

```bash
grep -rn --include="*.js" --include="*.ts" --include="*.mjs" --include="*.cjs" \
  --include="*.vue" --include="*.json" --include="*.yml" --include="*.yaml" \
  -E "(500|100|200|1024|3|5)[[:space:]]*\*[[:space:]]*1024" . \
  | grep -v node_modules | grep -v "/dist/" | grep -v "^./docs/" | grep -v "package-lock.json"
```

输出（原文）：

```
./frontend/vite.config.mjs:72:    //     maximumFileSizeToCacheInBytes: 5 * 1024 * 1024, // 5 MB
./frontend/scripts/optimize-build.js:33:const MAX_TOTAL_CSS_SIZE = 200 * 1024; // 200 KB
./frontend/src/stores/workflow.ts:818:      if (serialized.length > 5 * 1024 * 1024) { // 5MB limit
./frontend/src/utils/theme-performance.ts:35:    memoryThreshold: 4 * 1024 * 1024 * 1024, // 4GB
./frontend/src/utils/handoff.ts:24:const MAX_SIZE_BYTES = 200 * 1024; // 200KB
./frontend/src/components/RichTextEditor/RichTextEditorAdvanced.vue:346:  if (file.size > 5 * 1024 * 1024) {
./frontend/src/views/Dashboard/components/RecentActivity.vue:138:                  (systemStatus.storageUsed || 2.1) * 1024 * 1024 * 1024,
./frontend/src/views/Dashboard/components/RecentActivity.vue:144:                  (systemStatus.storageTotal || 10) * 1024 * 1024 * 1024,
./frontend/src/views/UserProfile/components/AvatarUpload.vue:181:    default: 5 * 1024 * 1024, // 5MB
./frontend/src/views/UserProfile/components/AvatarUpload.vue:353:    const maxSizeMB = (props.maxSize / (1024 * 1024)).toFixed(1);
```

**逐条甄别（均与「首屏 transferSize 性能预算」无关，不属本卡范围）**：

| 命中 | 性质 | 是否与性能预算同口径 |
|---|---|---|
| `vite.config.mjs:72` | **注释掉的行**（PWA `maximumFileSizeToCacheInBytes`），且是注释 | 否（PWA 预缓存单文件上限） |
| `optimize-build.js:33` | 构建期 **CSS 拆分**约束（critical CSS / 单 chunk / CSS 总量） | 否（构建期 CSS 结构限制，非首屏传输预算） |
| `workflow.ts:818` | 工作流序列化数据大小校验 | 否（业务数据体积） |
| `theme-performance.ts:35` | 浏览器内存阈值 4 GB | 否（内存） |
| `handoff.ts:24` | 交接数据 200 KB 上限 | 否（业务数据） |
| `RichTextEditorAdvanced.vue:346` | 编辑器上传文件大小校验 | 否（用户上传） |
| `RecentActivity.vue:138/144` | 磁盘存储量展示默认值 | 否（磁盘容量显示） |
| `AvatarUpload.vue:181/353` | 头像上传 5 MB 限制 | 否（用户上传） |

> `optimize-build.js` 的 CSS 阈值属于「构建期 CSS 拆分策略」，与真值源的「首屏 transferSize 求和」是不同维度、不同指标的约束，本卡**未**纳入范围（卡面范围明确限定 `build-optimize.js`）。已在 §九 记为后续可选清理项，供编排方决定是否另开卡。

---

## 七、代码改动清单

`git diff --stat`（相对 `8384cca3`）：

```
 frontend/scripts/build-optimize.js          | 381 +++++++++++++++++++-------   (新增/改写)
 frontend/scripts/verify-budget-align.js     | 新增（自检脚本）
```

### 7.1 `frontend/scripts/build-optimize.js`

| 改动 | 说明 |
|---|---|
| 文件头 | 新增「预算口径声明」：唯一真值源 = `frontend/performance-budget.json`；本脚本**不再判字节预算**；判定职责属 `monitor-performance.js` |
| 新增 `loadBudgetSource()` | 运行时读取真值源；文件缺失 / JSON 坏 / 核心字段缺失 → 抛 `BudgetSourceError`（fail-closed，无默认值回落） |
| 新增 `BudgetSourceError` | 供调用方区分「预算源失败」与「其它构建失败」 |
| `optimize()` | 第 0 步先读真值源（早于构建）；捕获 `BudgetSourceError` → `exit 2` |
| **删除** `checkPerformanceBudgets()` | 整套内联预算（`javascript/stylesheet/images/fonts/total` 五桶 + 三处 `500/100/1024 KB` 字面量）**整体移除** |
| 新增 `collectBudgetReference()` | 只**引用**真值源数值 + 汇总构建产物各类型体积；给出参考级别（`normal/warn/exceed`）与余量；**不做门禁判定** |
| `generateRecommendations()` | 由「按内联字节阈值挑大文件」改为「取体积最大 N 个产物 + 按**格式/构成**给建议」，阈值字面量全部移除 |
| `optimizeImages()` / `optimizeFonts()` | 移除 `500*1024` / `100*1024` 阈值判断，改为按**格式**给建议 |
| `generatePerformanceReport()` | 报告字段 `budgets` → `budgetReference`（含 `source` / `hardLimitBytes` / `warnAtBytes` / `buildOutputTotalBytes` / `level` / `headroom` / `measured`），并写明两种口径的差异 |
| `generateHtmlReport()` | 预算段落改为「唯一真值源引用」，显式标注「不做门禁判定」，并展示 `source.path` + `schemaVersion` |
| `printStats()` | 追加真值源引用行（hard limit / warn line / reference level） |
| 导出 | 保留 `export default BuildOptimizer`（不破坏既有调用方）；新增 `export { loadBudgetSource, BudgetSourceError }`、`export { BUDGET_FILE, BUDGET_SOURCE_LABEL }` |

### 7.2 `frontend/scripts/verify-budget-align.js`（新增）

自检脚本，覆盖 fail-closed 3 例 + 基线读数 + 变异 6 例 + 源码交叉证据 1 例，共 **11 条断言**。可随时复跑：`node scripts/verify-budget-align.js`。

### 7.3 未改动

- **`frontend/performance-budget.json` 一个字都没动**（`git diff` 为空，`budgets.transferSizeBytes` / `warnAtBytes` / `ratchet` / `deadline` 数值全部保持原状）。
- **`frontend/scripts/monitor-performance.js` 未改动**（判定职责本来就正确，无需触碰）。
- CI workflow **未改动**。

---

## 八、门禁与 CI

### 8.1 本地门禁（仓库路径 + node 版本 + 快照时间）

- 仓库：`/Volumes/software/new-code/autograph-budget-align`（本卡工作区，分支 `feat/perf-budget-align-20261107`）
- `node -v`：`v22.23.1`（逐字取自 `node -v` 输出）
- 依赖安装：`npm ci` → `NPMCI_RC=0`（**与 CI 一致：CI 用 `npm ci` + `package-lock.json`**）

| 门禁 | 命令 | 结果 |
|---|---|---|
| Build | `npm run build` | **RC=0** |
| Typecheck | `npm run typecheck` | **RC=0，0 error**（`grep -c "error TS"` = 0） |
| Unit tests | `npx vitest run` | **257 passed / 3 skipped / 22 files**，RC=0 |
| 自检 | `node scripts/verify-budget-align.js` | **11/11 PASS**，RC=0 |
| 端到端脚本 | `node scripts/build-optimize.js` | **RC=0** |

### 8.2 重要说明：先前用旧 node_modules 跑出的红灯是环境问题，非代码回归

本工作区创建时带入的 `node_modules` 是 **pnpm 布局的旧安装（Oct 17）**，与 `package-lock.json`（npm，CI 口径）不一致，导致先出现：

- `vue-tsc` 报 `TS7016: Could not find a declaration file for module 'markdown-it'`（`@types/markdown-it` 在 lock 里但未被旧 pnpm 安装）
- `src/test/vite-config.spec.ts` 收集失败（`Invariant violation: new TextEncoder().encode("") instanceof Uint8Array`）
- `src/stores/geo.spec.ts` PDF 用例失败（jsdom 缺 `URL.createObjectURL`）

**已核实这与本卡改动无关**：先在**纯 HEAD 基线**（`git checkout -- scripts/build-optimize.js`、暂离自检脚本）用同一套旧 `node_modules` 复跑，结果**完全一致**（`TYPECHECK_BASE_RC=2`，`VITEST_BASE_RC=1`，同样 2 文件失败、同样 1 用例失败）。随后执行 CI 同口径的 `npm ci`，三项门禁全部转绿。

### 8.3 真实 CI（**run id + 绿红**）

- **分支**：`feat/perf-budget-align-20261107`（已推 `github` remote）
- **提交**：`34f8332b1d79cb9e74aa2375d28233a926a60717`
- **run id**：**`42393171394`**
- **URL**：https://github.com/yuanqingsong2024/autograph-ai/actions/runs/42393171394
- **结论**：**`success`（全绿）**

```
✓ feat/perf-budget-align-20261107 CI · 42393171394

JOBS
✓ Frontend · Playwright E2E            in 1m54s
✓ PostgreSQL · Alembic migrations      in 3m58s
✓ Frontend · quality and build         in 2m21s   ← 跑 typecheck + unit tests + lint + build
✓ Backend · pytest                     in 5m33s
✓ Content SDK · pytest                 in 33s
```

`gh run view 42393171394 --json conclusion,status,headSha` 原文：

```json
{"conclusion":"success","displayStatus":null,"status":"completed",
 "headSha":"34f8332b1d79cb9e74aa2375d28233a926a60717",
 "displayTitle":"refactor(perf): 统一预算口径，build-optimize.js 内联预算整体废弃",
 "url":"https://github.com/yuanqingsong2024/autograph-ai/actions/runs/42393171394"}
```

> 唯一出现的 annotation 是 GitHub 侧的 `Node.js 20 is deprecated`（actions 被强制跑在 Node 24）与 `ubuntu-latest label 迁移` 提示，**与本改动无关且非失败**，5 个 job 全部 `success`。

**最终 tip 复跑**（本报告回填 CI 数值后产生的第二个提交 `df0e1cfb`，仅改 Markdown 文档）：

- run id：**`42394966330`** → **`success`（5/5 job 全绿）**，`headSha = df0e1cfb`
- ⇒ 分支最终状态为绿，不只是代码提交那一刻绿。

**关于 Performance Monitoring workflow 未触发（正常）**：该 workflow 的 `paths` 过滤为
`frontend/src/styles/**`、`frontend/vite.config.js`、`frontend/package.json`、
`frontend/scripts/monitor-performance.js`、`frontend/performance-budget.json`、`.lighthouserc.cjs`。
本卡**未触碰其中任何一个文件**（尤其 `performance-budget.json` 与 `monitor-performance.js` 一字未改），
因此按设计不会触发——这正是「本卡不改变性能预算口径与监控逻辑，只消除第三套预算」的旁证。

---

## 九、与 PERF-MONITOR-01 的字段冲突风险说明

| 风险点 | 评估 | 结论 |
|---|---|---|
| 两卡同时写 `performance-budget.json` | 本卡对该文件 **`git diff` 为空**，一次都没写 | **零冲突** |
| 本卡是否依赖 PERF-MONITOR-01 新增字段 | `loadBudgetSource()` **强依赖仅 `budgets.transferSizeBytes`**；`warnAtBytes` / `loadTimeMs` 为可选；新增字段一律忽略 | **零依赖** |
| 字段名猜测 | 本卡**未新增任何预算字段**，也未给真值源定任何字段名 | **无猜测** |
| 合并后行为 | 不论 PERF-MONITOR-01 加什么字段，本脚本读完 `transferSizeBytes` 即可工作 | **向后兼容** |

> 刻意设计：本脚本**只读不写**该 JSON，且只认一个必填字段，因此不存在与 PERF-MONITOR-01 抢字段、抢语义的可能。

---

## 十、留档：如何复验

```bash
cd /Volumes/software/new-code/autograph-budget-align/frontend
export PATH="/Users/yuanqingsong/.local/bin:$PATH"   # node v22.23.1（>=22.12 <23）

# 1) 自检（fail-closed + 变异 + 源码交叉证据），11 条断言
node scripts/verify-budget-align.js          # 期望：✅ ALL PASS (11/11)，RC=0

# 2) 端到端：正常路径
rm -rf node_modules/.vite
node scripts/build-optimize.js; echo RC=$?   # 期望：RC=0，末尾打印 hard limit / warn line / reference level

# 3) 端到端：fail-closed（真值源读不到必须 exit 2）
mv performance-budget.json /tmp/pb.json
node scripts/build-optimize.js; echo RC=$?   # 期望：RC=2，且在建构建之前退出
mv /tmp/pb.json performance-budget.json

# 4) 门禁
npm run build && npm run typecheck && npx vitest run   # 期望 RC=0 / 0 error / 257 passed 3 skipped

# 5) 交叉证据
grep -nE "500|100|200|1024|3[[:space:]]*\*" scripts/build-optimize.js | grep -E "\*[[:space:]]*1024"   # 期望 0 hit
git diff --exit-code performance-budget.json          # 期望：无输出（文件未被改动）
```

---

## 十一、遗留 / 建议（非本卡范围）

1. **`frontend/scripts/optimize-build.js` 的 CSS 尺寸阈值**（`MAX_CRITICAL_CSS_SIZE = 14 KB` / `MAX_CSS_CHUNK_SIZE = 50 KB` / `MAX_TOTAL_CSS_SIZE = 200 KB`）—— 属**构建期 CSS 拆分配置**，与真值源的「首屏 `transferSize` 求和」不同维度，**本卡未动**。若编排方认为也需归一，建议另开卡（且需先明确 CSS 拆分目标与性能预算是否应共用口径）。
2. **`build-optimize.js` 的 `optimizeImages()` 仍是模拟优化**（`Math.floor(originalSize * 0.8)`，从不改文件）—— 这是既有行为，本卡未改动，避免扩大范围。其输出的「saved X MB」不具真实意义，建议后续卡清理或接真实 imagemin。
3. `dist/performance-report.json` 的字段由 `budgets` 改名为 `budgetReference` —— 经全仓检索，**无任何其它代码/CI/测试读取该字段**（`grep -rn "checkPerformanceBudgets\|performance-report"` 仅命中脚本自身与 `performance-monitoring.yml` 的 artifact 路径，后者读的是 `performance-reports/`（monitor 的输出，另一个目录）），故无下游破坏。
