# PERF-MONITOR-01 · 监控盲区修补 · 修复报告

| 项 | 值 |
|---|---|
| 看板卡 | `t_699f597b` · PERF-MONITOR-01 |
| 执行角色 | 凌霄（前端 `frontend` profile） |
| 执行时间 | 2026-11-07 23:20 – 2026-11-08 01:30 +0800 |
| 工作区 | `/Volumes/software/new-code/autograph-fix-monitor`（唯一工作区，未碰其它 worktree） |
| 分支 | `feat/perf-monitor-gate-20261107`，起点 `8384cca3`（develop tip） |
| 提交 | `95e0e3c0`（3 文件，+379 / −58） |
| 远端 | 已推 `github` → `yuanqingsong2024/autograph-ai`（`origin` Gitee 未推，见 §九.3） |
| 真实 CI | run **`42395810556`** · `workflow_dispatch` · **SUCCESS（全绿）** |

---

## 〇、一句话结论

三处盲区全部修补并**用真实 CI + 4 条变异验证**证明门禁已有鉴别力：

- **font 桶从恒为 0 → 实测 4,572 B**（两个采样点都是），图标字体误链全量（+825 KB 级）现在**必然被打红**；
- `public/fonts/` 有了**目录级上限 61,440 B**（当前 9,156 B），超限进 `violations` ⇒ gate `exit 1`；
- workflow `paths` 补上 `frontend/public/**`、`frontend/index.html`、`frontend/src/**`，且顺手修掉一个**死过滤**（`vite.config.js` → 真实文件名是 `vite.config.mjs`）。

**未改动**：`budgets.transferSizeBytes=2,097,152`、`warnAtBytes=1,950,000`、`ratchet.targetBytes=2,097,152`、`ratchet.deadline=2026-12-15` —— 数值与语义一字未动；gate 的 jq 表达式**无需改动**即可正确统计（已在 CI 上验证）。

---

## 一、盲区原始取证（自己复现，不引用上游结论）

### 1.1 修补前：font 桶恒为 0

修补前只采样 `baseURL` 一个 URL。实测（起点 `8384cca3`，`vite preview`）：

```
- **URL**: http://127.0.0.1:5173
- **Transfer size**: 736.30 KB (hard 2048 KB, warn 1904 KB)
- **Breakdown (B)**: js 444389 / css 155644 / image 153942 / font 0 / other 0
- **Resources**: 13
```

`font = 0`。**根因不止「登录页没图标」**——我全仓扫了一遍，发现比卡面描述更严重：

```bash
cd frontend && grep -rnoE "\bti-[a-z0-9-]+" src --include=*.vue --include=*.ts | \
  awk -F: '{print $3}' | sort -u
# 输出 28 个类名，分布在 7 个组件里
```

但这 7 个组件（`OnboardingGuide` / `ThemeSwitcher` / `DensitySelector` / `ShortcutHint` / `Toast` / `EmptyState` / `PageCard`）**在当前代码里全部零引用**：

```bash
for c in OnboardingGuide ThemeSwitcher DensitySelector ShortcutHint Toast EmptyState; do
  n=$(grep -rn "$c" src --include=*.vue --include=*.ts | grep -v "src/components/$c" | wc -l)
  echo "$c -> refs=$n"
done
# OnboardingGuide -> refs=0
# ThemeSwitcher   -> refs=1   （唯一命中是 theme-system.ts 里的一句注释）
# DensitySelector -> refs=0
# ShortcutHint    -> refs=0
# Toast           -> refs=0
# EmptyState      -> refs=0
```

`PageCard` 有引用（Dashboard），但 `icon` 是可选 prop，Dashboard 两处 `<PageCard>` 都没传 `icon`。

> **结论：整个前端当前没有任何一个渲染路径会输出 `ti-*` 图标节点。**
> 「再加一个含图标的采样点」若按字面执行（挑一个已有图标的路由），在这个仓库里**根本挑不出来**。

### 1.2 修补前：fonts 目录无上限、workflow paths 缺 public

```bash
ls -l frontend/public/fonts/
# tabler-icons-subset.woff    4,884 B
# tabler-icons-subset.woff2   4,272 B   → 合计 9,156 B
```

`performance-budget.json` 里只有 `budgets.transferSizeBytes` 一个总量口径，**没有目录级上限** ⇒ 字体文件从 4,272 B 换成 825,116 B 时，只要总量还在 2 MB 内，门禁完全无感。

workflow `paths`（push 与 pull_request 两处）修补前：

```yaml
- 'frontend/src/styles/**'
- 'frontend/vite.config.js'        # ← 死过滤：真实文件名是 vite.config.mjs
- 'frontend/package.json'
- 'frontend/scripts/monitor-performance.js'
- 'frontend/performance-budget.json'
```

缺 `frontend/public/**`、`frontend/index.html` ⇒ **只改图标/图片/字体产物时该 workflow 根本不触发**。

---

## 二、方案：三条修补，逐条对应 §A / §B / §C

### A. 多采样点 + 图标字形探针

**为什么不能只「换个含图标的路由」**：§1.1 已证明没有这样的路由。我选了一个更强、且不依赖业务页面内容做法：

| 机制 | 配置项（真值源） | 作用 |
|---|---|---|
| 多采样点 | `measurement.samplePoints[]` | 从「一个 URL 写死在脚本里」改为真值源里声明的数组；base origin 仍由 `BASE_URL` 给，采样路径只从 JSON 来 |
| 独立 context | 脚本内实现 | 每个采样点 `browser.newContext()`，HTTP 缓存隔离，采样点之间互不串量（否则第 2 个点会因缓存命中而少报） |
| **图标字形探针** | `measurement.iconProbe` | 在每个采样点页面内注入一个视口外的 `.ti` 字形节点 + `document.fonts.load()`，**强制浏览器下载 `@font-face` 指向的图标字体** |

探针的关键细节（踩过才知道）：

1. **不能用 `display:none` / `visibility:hidden`** —— 浏览器会跳过该元素的字体加载，探针就变成了空断言。实测把节点放到 `left:-9999px`（仍在布局树里）才能触发下载。
2. **探针必须走真实 CSS 路径**：注入的节点带 `class="ti"`，而项目 CSS 里有 `.ti { font-family: "tabler-icons" !important; }`，`!important` 会覆盖内联 `font-family`。我一开始想让 `iconProbe.fontFamily` 决定字体族，实测被这条 `!important` 覆盖（这正是我要的：**探针量的必须是线上真正生效的那份字体**，不是合成的）。`iconProbe.fontFamily` 仍保留并传给 `document.fonts.load()` 作为显式触发。

**实测结果（本地 & CI 一致）**：

| 采样点 | URL | load time | transferSize | js | css | image | **font** | 探针加载 |
|---|---|---|---|---|---|---|---|---|
| `root` | `http://127.0.0.1:5173/` | 92 ms | 758,547 B | 444,389 | 155,644 | 153,942 | **4,572** | ✅ true |
| `login` | `http://127.0.0.1:5173/login` | 79 ms | 758,547 B | 444,389 | 155,644 | 153,942 | **4,572** | ✅ true |

`font 0 → 4,572 B`。补齐 758,547 − (444,389+155,644+153,942+4,572) = 0 ⇒ 分桶闭合 ✓。

> **已知偏差（必须知情）**：`root` 与 `login` 两点的数值完全相同，因为 `/` 在未登录状态下被路由守卫重定向到 `/login`（`router/index.ts` 的 `beforeEach`：无 token ⇒ `next({path:'/login'})`）。即**两点目前测的是同一个页面**。这不影响本卡目标（font 桶可测 + 目录上限 + paths 触发），但需在 PERF-LOGIN-ICON-03 合入后重新校准：届时 `/login` 会有真实 `ti-*` 图标，而 `/` 仍会重定向，两点数值仍会相同 ⇒ 建议后续卡把 `root` 采样点改成需要认证后的真实首页，或改为「登录后的 dashboard」。已列入 §八 残留风险。

### B. `public/fonts/` 独立体积上限

新增 `assetBudgets`（`performance-budget.json`）：

```json
"assetBudgets": {
  "fontsDir": "public/fonts",
  "fontsDirBytes": 61440,
  "fontBucketBytes": 61440
}
```

| 字段 | 值 | 执行方式 | 超标后果 |
|---|---|---|---|
| `fontsDirBytes` | **61,440 B（60 KB）** | 脚本递归 `stat` `frontend/public/fonts/` 全量文件求和 | 进 `violations`（`metric: fontsDirBytes`）⇒ gate `exit 1` |
| `fontBucketBytes` | **61,440 B（60 KB）** | 每个采样点实测 `budgetBreakdown.font` 与该值比较 | 进 `violations`（`metric: fontBucket`）⇒ gate `exit 1` |

**数字与理由**：

1. **对齐 PM 裁决**：`performance-budget-裁决-2026-11-07.md` 裁决 4 明写「图标相关新增传输 **≤60 KB**」，必须子集化、禁止全量 webfont。60 KB 就是 PM 定的那条线，不是我另起一套。
2. **当前实际 9,156 B，余量 6.7 倍**：留出的空间足够后续扩子集（PERF-LOGIN-ICON-03 要补登录页图标；按全量 18 → 28 个类名的增长比例估算，子集字号增长约 1.5 倍，仍远低于 60 KB）。
3. **全量对照 1,991,312 B（woff2 825,116 + woff 1,166,196）= 上限的 32 倍**：误链全量时**必然**打红，不是擦边判红。这一点由变异 1 实测确认（实际命中 825,416 B）。
4. **为什么同时保留 `fontBucketBytes`**：目录上限防「把大文件放进仓库」，font 桶上限防「不放进仓库而是链 CDN 全量」（jsdelivr 那份不进 `public/`，目录口径抓不到）。两道口径互补，缺一道就有一类回归漏网。

**目录口径的一个真实陷阱**（已在实现里处理）：`public/fonts/` 只有 2 个文件，但 `sumDirectoryBytes()` 写成了**递归**，避免以后有人建 `public/fonts/tabler/` 子目录时上限被绕过。

### C. workflow `paths`

push 与 pull_request **两处同步**，逐条理由：

| 路径 | 加它的理由 |
|---|---|
| `frontend/public/**` | **本卡核心**。图标字体、图片、SVG 全在这下面。此前只改这里 ⇒ workflow 完全不跑 ⇒ 「回退全量字体」无人拦。 |
| `frontend/index.html` | 历史上 tabler 全量 CSS 就是从 `index.html:33` 的 `<link>` 引入的（PERF-ICON-01 才改掉）。这个文件是「悄悄加一条 CDN 字体链」最容易被塞进去的位置。 |
| `frontend/src/**` | 采样点是真实页面，页面/组件/样式一变，监控结论就可能失效。**注意这条覆盖了原有的 `frontend/src/styles/**`**（保留是冗余但无害，已保留以避免改变既有条目语义）。 |
| `frontend/vite.config.mjs` | **修正死过滤**：原条目写的是 `vite.config.js`，而仓库里的真实文件是 `vite.config.mjs`（已核实：`ls vite.config*` → 只有 `.mjs`）。也就是说「改构建配置触发性能监控」这条**从来没有生效过**。顺带保留 `frontend/.lighthouserc.cjs`（只在 push 侧有，PR 侧原本就缺，本次未动，见 §九.4）。 |
| `.github/workflows/performance-monitoring.yml` | 改 workflow 自身（gate 表达式 / 阈值 / 采样命令）时**也应该跑一次自验证**，否则改完无从证明没改坏。这是本次新增，理由是原配置下「改门禁」是唯一不会触发门禁的改动类型。 |

**触发判据证据**（GitHub path-filter 等价语义：`**` 跨 `/`，`*` 不跨）：

```
=== push · paths (10 条) ===
    frontend/src/styles/**
    frontend/vite.config.mjs
    frontend/package.json
    frontend/scripts/monitor-performance.js
    frontend/performance-budget.json
    frontend/.lighthouserc.cjs
    frontend/public/**
    frontend/index.html
    frontend/src/**
    .github/workflows/performance-monitoring.yml
--- push 触发判据 ---
HIT  (expect HIT ) OK  frontend/public/fonts/tabler-icons-subset.woff2
HIT  (expect HIT ) OK  frontend/public/fonts/tabler-icons.woff2
HIT  (expect HIT ) OK  frontend/public/login-bg.webp
HIT  (expect HIT ) OK  frontend/public/logo2.png
HIT  (expect HIT ) OK  frontend/index.html
HIT  (expect HIT ) OK  frontend/src/styles/tabler-icons-subset.css
HIT  (expect HIT ) OK  frontend/src/views/Login.vue
HIT  (expect HIT ) OK  frontend/src/components/ThemeSwitcher.vue
HIT  (expect HIT ) OK  frontend/performance-budget.json
HIT  (expect HIT ) OK  frontend/scripts/monitor-performance.js
HIT  (expect HIT ) OK  frontend/vite.config.mjs
MISS (expect MISS) OK  backend/requirements.txt
MISS (expect MISS) OK  frontend/package-lock.json
MISS (expect MISS) OK  frontend/README.md
ALL_CASES_OK = True
```

`git diff --name-only` 对照（本次改动的 3 个文件全部命中）：

```
--- push ---
  TRIGGERS  .github/workflows/performance-monitoring.yml   <- ['.github/workflows/performance-monitoring.yml']
  TRIGGERS  frontend/performance-budget.json              <- ['frontend/performance-budget.json']
  TRIGGERS  frontend/scripts/monitor-performance.js       <- ['frontend/scripts/monitor-performance.js']
--- pull_request --- （同上，全部 TRIGGERS）
```

**注意一个 GitHub 行为**：`push.branches` 只含 `main` / `develop`，所以推特性分支**不会**由 push 触发（本次实测：推完 15 s 内 run list 无新记录）。本卡的真实 CI 是用 `workflow_dispatch` 跑的（`workflow_dispatch` 不受 `paths` 过滤）。`paths` 的实际生效场景是：① 特性分支 → develop 的 **PR**；② 合入 develop 后的 push。这两条都已由上面的判据表覆盖。

---

## 三、`performance-budget.json` diff

```diff
-  "schemaVersion": 2,
+  "schemaVersion": 3,
   "updatedAt": "2026-11-07",
-  "rationale": "2026-11-07 图片优化已完成：PERF-IMG-01 达成，硬上限回落至 2048 KB",
+  "rationale": "2026-11-07 PERF-MONITOR-01 监控盲区修补：①measurement.samplePoints 改为多采样点（root + login），并注入 .ti 图标字形探针强制加载图标字体，使 font 桶恒可测……②新增 assetBudgets：public/fonts 目录体积上限 61,440 B（= 60 KB，与 PM「图标相关新增传输 ≤60 KB」裁决对齐，当前子集实际 9,156 B，余量 6.7 倍）与 font 桶上限 61,440 B（拦截误链 jsdelivr 全量字体）；③既有 budgets.transferSizeBytes=2,097,152 / warnAtBytes=1,950,000 / ratchet.targetBytes=2,097,152 / deadline=2026-12-15 语义与数值一律未改动（PERF-IMG-01 已达成 ratchet，硬上限保持 2048 KB）",
   "budgets": { "loadTimeMs": 3000, "transferSizeBytes": 2097152, "warnAtBytes": 1950000 },   ← 未改
   "ratchet": { "targetBytes": 2097152, "blockedBy": "PERF-IMG-01 已完成", "deadline": "2026-12-15" },  ← 未改
   "reviewBy": "2026-12-15",                                                                   ← 未改
+  "assetBudgets": {
+    "fontsDir": "public/fonts",
+    "fontsDirBytes": 61440,
+    "fontBucketBytes": 61440
+  },
   "measurement": {
     "script": "scripts/monitor-performance.js",
     "url": "http://127.0.0.1:5173 (vite preview, 无 Content-Encoding)",
+    "samplePoints": [
+      { "name": "root",  "path": "/",      "requireFont": true },
+      { "name": "login", "path": "/login", "requireFont": true }
+    ],
+    "iconProbe": {
+      "className": "ti",
+      "fontFamily": "tabler-icons",
+      "codepoints": ["f6d7"],
+      "note": "……codepoint 取自当前子集已有的 ti-sparkles。"
+    },
     "scope": "……",
     "note": "……每个采样点使用独立 browser context（缓存隔离），互不串量；base origin 由 BASE_URL 环境变量给出，采样路径只在本文件里配置。"
   }
```

`schemaVersion` 2 → 3（新增 `assetBudgets` + `measurement.samplePoints`/`iconProbe`），`updatedAt` 更新为 `2026-11-07`，`rationale` 写明原因 —— 保持该文件既有惯例。

---

## 四、`monitor-performance.js` 关键实现（含 fail-closed 全量清单）

### 4.1 新增的 fail-closed 校验（`exit 2`，不静默回落）

原有 6 条校验（文件缺失 / JSON 解析失败 / `budgets.transferSizeBytes` / `loadTimeMs` / `warnAtBytes` / `ratchet.targetBytes` / `ratchet.deadline`）**全部保留**，新增 5 条：

| 校验 | 缺失时的报错 |
|---|---|
| `measurement.samplePoints` 非空数组 | `缺少 measurement.samplePoints（至少一个采样点；缺失即退回单点采样 ⇒ 监控盲区复发）` |
| 每个采样点有 `name` + `/` 开头的 `path` | `measurement.samplePoints[i]（name）的 path 必须是以 / 开头的字符串` |
| `measurement.iconProbe.className` / `.fontFamily` / `.codepoints[]` 合法 | `缺少 measurement.iconProbe.className（图标字形探针；缺失则 font 桶恒为 0）` |
| `assetBudgets` 对象存在 | `缺少 assetBudgets（目录/分桶体积上限；缺失即失去字体回退的目录级拦截）` |
| `assetBudgets.fontsDirBytes` / `fontBucketBytes` 正整数 + `fontsDir` 字符串 | 对应字段名逐条报错 |

**实测 5 条全为 RC=2**（见 §五.4）。

> 设计意图：这些新字段若被删掉，脚本**不能**悄悄退化成「只采样一个 URL、不看字体」的老行为——那正是本卡要修掉的盲区。所以缺字段必须硬退出，而不是「尽量跑」。

### 4.2 新增的 `violations` 项

| metric | 触发条件 | 是否判红 |
|---|---|---|
| `fontBucket` | 某采样点 `budgetBreakdown.font > assetBudgets.fontBucketBytes` | 是（进 `violations`） |
| `fontsDirBytes` | `public/fonts/` 递归字节和 > `assetBudgets.fontsDirBytes` | 是 |
| `fontsDirMissing` | `public/fonts/` 目录不存在 | 是（防止「删掉字体目录」这种更隐蔽的回退） |
| `fontBucketEmpty` | 采样点 `requireFont: true` 但 `font === 0` | 是（**盲区复发检测**：字体一个字节都没拉到 ⇒ 门禁又瞎了，必须自己叫） |
| `loadTime` / `transferSize` / `budgetReviewOverdue` / `overrideNotAllowedInCI` | 原有逻辑，未改 | 是 |

### 4.3 报告结构（gate 的 jq 表达式无需改动）

`performance-report.json` 顶层仍是 `{timestamp, results: [...]}`，`results[]` 里仍有 `violations[]`。每个采样点一个 `results[]` 条目 ⇒ 保留的 jq 表达式

```bash
jq '[.results[]?.violations? // [] | length] | add // 0'
```

**自动对全部采样点求和**，无需任何改动。已在本地和 CI 双跑验证：

- 正常态（2 个采样点、各 0 违规）⇒ `Total budget violations: 0`（正确，不是"只数了第一个点"）
- 变异 1（2 个点各 1 条 `fontBucket` + 全局 1 条 `fontsDirBytes`）⇒ `Total budget violations: 3`（求和正确）

顶层 `warned` 移入每个 `results[]` 条目（`results[i].warned`）+ summary 里逐行给出；workflow 不读该字段，无兼容性问题。新增顶层 `assetSizes`（`fontsDir` 明细 + `fontBucket`）便于打开 artifact 直接看到是谁胖了。

### 4.4 summary 结构

`performance-summary.md` 从「单页指标列表」改为「采样点表格」：

```markdown
## Performance Report

- **Base URL**: http://127.0.0.1:5173
- **Budget source**: frontend/performance-budget.json (schemaVersion 3)
- **Sample points**: root, login
- **Fonts dir**: public/fonts = 9156 B (limit 61440 B)
- **Font bucket**: 4572 B (limit 61440 B)
- **Override**: none
- **Status**: Within budgets

| Sample point | Load time | Transfer size | js | css | image | font | other | Violations |
|---|---|---|---|---|---|---|---|---|
| root  | 92 ms | 740.77 KB | 444389 | 155644 | 153942 | 4572 | 0 | 0 |
| login | 79 ms | 740.77 KB | 444389 | 155644 | 153942 | 4572 | 0 | 0 |
```

PR 评论步骤（`Comment PR with performance summary`）读同一个 `performance-summary.md`，无需改动。

---

## 五、验证证据

### 5.1 构建 / 类型 / 单测

| 命令 | 结果 |
|---|---|
| `npm run build` | **RC=0**（6.4 s，`dist/fonts/` 仍是 4,272 + 4,884 B） |
| `npm run typecheck` | **RC=0**，0 error |
| `npx vitest run` | **257 passed / 3 skipped**（22 files），与基线**完全持平** |
| `node --check scripts/monitor-performance.js` | OK |

### 5.2 监控 + gate（本地，干净树）

```
$ BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
- **Sample points**: root, login
- **Fonts dir**: public/fonts = 9156 B (limit 61440 B)
- **Font bucket**: 4572 B (limit 61440 B)
- **Status**: Within budgets
MONITOR_RC=0

$ VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json)
$ echo "Total budget violations: $VIOLATIONS"     → Total budget violations: 0
$ GATE_RC=0
```

（`node` 统一用 `export PATH="/Users/yuanqingsong/.local/bin:$PATH"` → v22.23.1，与本卡前序卡一致。）

### 5.3 变异验证（4 条，全部命中）

| # | 变异内容 | 变异前判定 | 变异后判定 | 命中 |
|---|---|---|---|---|
| 1 | **把全量字体放进 `public/fonts/`**（`tabler-icons-subset.woff2` ← 上游全量 825,116 B，重新 build 后 preview 实测） | `violations=0`、`font=4,572 B`、`fontsDir=9,156 B` | **`violations=3`**、`font=825,416 B`、`fontsDir=830,000 B`、**`GATE_RC=1`** | **True（实打实红）** |
| 2 | `assetBudgets.fontsDirBytes = 1000`（< 实际 9,156） | `violations=0` | **`violations=1`**，metric=`fontsDirBytes` | **True** |
| 3 | `assetBudgets.fontsDirBytes = 2000000`（可容纳全量） | — | `violations=0`（回到绿） | **True（对照项）** |
| 4 | `assetBudgets.fontBucketBytes = 1000`（< 实际 4,572） | `violations=0` | **`violations=2`**（两个采样点各 1 条 `fontBucket`） | **True** |

变异 1 的原始输出（重点看 `font` 与 `fontsDir` 两个数）：

```
[mutation1] MONITOR_RC=0 TOTAL_VIOLATIONS=3 FONTS_DIR_B=830000 FONT_BUCKET_B=825416
[mutation1] violation metrics: fontBucket,fontsDirBytes,fontBucket
[mutation1] per-sample-point font: root=825416 login=825416

$ jq '[.results[]?.violations? // [] | length] | add // 0'
Total budget violations: 3
- fontBucket:    actual=825416 budget=61440 (采样点 root 的字体传输量 825416 B 超上限 61440 B（疑似误链全量图标字体）)
- fontsDirBytes: actual=830000 budget=61440 (public/fonts 目录体积 830000 B 超上限 61440 B；文件明细：tabler-icons-subset.woff=4884B, tabler-icons-subset.woff2=825116B)
- fontBucket:    actual=825416 budget=61440 (采样点 login 的字体传输量 825416 B 超上限 61440 B（疑似误链全量图标字体）)
GATE_RC=1
```

> 全量字体的获取方式（真实上游，非伪造）：
> `curl -sL -o /tmp/tabler-full.woff2 "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/fonts/tabler-icons.woff2?v3.7.0"` → HTTP 200，**825,116 B**，与 PM 裁决里记录的字节数一致。
>
> 变异过程**已完全还原**：`git status --porcelain` 为空，`git diff --exit-code frontend/public/fonts/` 与 `frontend/src/styles/tabler-icons-subset.css` 均 RC=0。

### 5.4 fail-closed 回归（5 条，全部 RC=2）

| 场景 | 输出（摘要） | RC |
|---|---|---|
| 预算文件被移走 | `性能预算读取失败：文件缺失或不可读（ENOENT）` + `按 fail-closed 策略退出，不使用内置默认值` | **2** |
| JSON 写坏（`{ broken`） | `JSON 解析失败（Expected property name or '}' ...）` | **2** |
| `del(.assetBudgets)` | `缺少 assetBudgets（目录/分桶体积上限；缺失即失去字体回退的目录级拦截）` | **2** |
| `del(.measurement.samplePoints)` | `缺少 measurement.samplePoints（至少一个采样点；缺失即退回单点采样 ⇒ 监控盲区复发）` | **2** |
| `del(.measurement.iconProbe)` | `缺少 measurement.iconProbe.className（图标字形探针；缺失则 font 桶恒为 0）` | **2** |

### 5.5 真实 CI

| 项 | 值 |
|---|---|
| run id | **`42395810556`** |
| 触发 | `workflow_dispatch`，ref = `feat/perf-monitor-gate-20261107` |
| 结论 | **success（全绿）** |
| jobs | `Performance Metrics` **success** · `Lighthouse CI` **success** · `Compare Performance` **skipped**（`if: pull_request`，设计行为） |

CI 侧 `Check performance budgets` 原始日志：

```
Total budget violations: 0
```

CI 侧 artifact（`gh run download 42395810556 -n performance-reports`）关键字段 —— **与本地逐字节一致**：

```json
{"assetSizes":{"fontsDir":{"bytes":9156,"budget":61440,"exists":true,
   "files":[{"name":"tabler-icons-subset.woff","bytes":4884},{"name":"tabler-icons-subset.woff2","bytes":4272}]},
  "fontBucket":{"bytes":4572,"budget":61440}},
 "results":[
  {"samplePoint":"root","url":"http://127.0.0.1:5173/",
   "metrics":{"loadTime":251,"transferSize":758547,"resourceCount":14},
   "budgetBreakdown":{"js":444389,"css":155644,"image":153942,"font":4572,"other":0},
   "fontProbeLoaded":true,"violations":[]},
  {"samplePoint":"login","url":"http://127.0.0.1:5173/login",
   "metrics":{"loadTime":213,"transferSize":758547,"resourceCount":14},
   "budgetBreakdown":{"js":444389,"css":155644,"image":153942,"font":4572,"other":0},
   "fontProbeLoaded":true,"violations":[]}]}
```

**CI 与本地 transferSize 完全相同 = 758,547 B**（loadTime 有抖动：本地 92/79 ms、CI 251/213 ms，均远低于 3,000 ms 预算 —— loadTime 是抖动量，不作为本卡判据）。

---

## 六、与前置基线对照（列出偏差并解释）

| 指标 | 前置回执基线 | 本卡实测 | 偏差 | 解释 |
|---|---|---|---|---|
| transferSize | 753,975 B（CI artifact）/ 735.93 KB（本地） | **758,547 B** | **+4,572 B** | **正是新增的图标字体**。基线时 font 桶 = 0（字体从未被下载），探针上线后每次采样会真实拉 woff2 4,572 B。这是本卡的目标产物，不是回归。 |
| font 桶 | **0 B**（盲区） | **4,572 B** | +4,572 B | 同上，从「测不到」变成「测得到」。 |
| image 桶 | 153,942 B | **153,942 B** | **0** | 完全一致，图片侧无任何变化。 |
| js 桶 | — | 444,389 B | — | 与 PM 裁决记录的 JS 合计 444,351 B 差 38 B，属构建 chunk 名/hash 微变，量级可忽略。 |
| css 桶 | — | 155,644 B | — | 与裁决记录 155,223 B 差 421 B，同属构建差异。 |
| resourceCount | 13（修补前） | **14** | +1 | 多出的正是 `/fonts/tabler-icons-subset.woff2`。 |
| 硬上限 | 2,097,152 B | 2,097,152 B | 0 | 未改。 |
| 余量 | — | 2,097,152 − 758,547 = **1,338,605 B（63.8%）** | — | 误链全量字体（+825,416 B）后 = 1,583,963 B，**仍在硬上限内**，但会被 `fontBucket` / `fontsDirBytes` 判红 —— 这正是「总量口径打不出、必须靠分桶/目录口径」的那类回归。 |

> 这个偏差值得强调：**误链全量字体在总量口径下是「合规」的**（1.58 MB < 2 MB），如果只靠 `budgets.transferSizeBytes`，这类回归永远不会红。本卡新增的 `fontBucket` + `fontsDirBytes` 才是真正的拦截点 —— 变异 1 已实证。

---

## 七、边界自查（未越界）

| 项 | 状态 |
|---|---|
| 只在本卡工作区 `autograph-fix-monitor` 改代码 | ✅ 未碰其它 worktree |
| `git add <单个路径>` ×3，未用 `git add .` / `commit -a` | ✅ 提交只含我的 3 个文件（`git show --stat` 已核） |
| 未改 `budgets.transferSizeBytes` / `warnAtBytes` / `ratchet` 数值 | ✅ 逐字段 diff 确认 |
| 未改 gate 的 jq 表达式 | ✅ `[.results[]?.violations? // [] | length] | add // 0` 一字未动 |
| 未改 Lighthouse 阈值 | ✅ `.lighthouserc.cjs` 未碰 |
| 未改 `vite.config.mjs` | ✅ 只改了 workflow `paths` 里那条**指向它的字符串**（`vite.config.js` → `.mjs` 修死过滤） |
| 未碰 `build-optimize.js` 内联预算（属 PERF-BUDGET-ALIGN 卡） | ✅ 未碰 |
| 未碰 `frontend/public/` 大图删除（属 PERF-PURGE-IMG 卡） | ✅ 未删除任何图片；变异用的全量字体已还原 |
| 未改后端 / `.env*` / Railway / release 分支 / main | ✅ |
| 未提交 `frontend/performance-reports/**` | ✅ 已在 `.gitignore`（`6f66c4d3`），`git status` 干净 |

---

## 八、已知偏差与残留风险

| # | 风险 / 偏差 | 影响 | 建议处置 |
|---|---|---|---|
| 1 | **`root` 与 `login` 采样点当前测的是同一个页面**（`/` 未登录被守卫重定向到 `/login`） | 两点数值相同，多采样点的独立性未真正体现；「首页」这个最有价值的口径目前没覆盖到 | PERF-LOGIN-ICON-03 合入后，由后续卡把 `root` 改为登录后的真实首页（需在采样时注入 token，或改用一条 `requiresAuth: false` 且内容丰富的路由）。本卡已把 `samplePoints` 做成纯配置，改这个不需要动脚本 |
| 2 | **`fontBucketEmpty` 这条 backstop 未能用变异实证** | 我尝试了 3 种方式逼出 `font === 0`（把 `@font-face` 的 URL 改成不存在的文件；把 `iconProbe.fontFamily` 改成不存在的族；把 `iconProbe.className` 改成无字体规则的类），**三种都没能让 font 桶归零** —— 原因：改造后 `dist/` 里仍有真实字体请求（Vite 会把 `@font-face` 的字体 URL 打进 CSS，SPA fallback 又对不存在的 `.woff2` 返回 200 的 HTML，仍被扩展名归入 font 桶）；`.ti` 的 `font-family: tabler-icons !important` 又覆盖了我注入的内联字体族。**该断言逻辑存在但缺实证** | 记为**未验证分支**。若后续 QA 需要，可用「把整段 `@font-face` 从 `dist` 的 CSS 里删掉」来构造；本卡不为此扩大改动面 |
| 3 | **`origin`（Gitee）未推** | 只推了 `github`（CI 所在远端）。合流卡（PERF-MERGE-01）要求「两端 remote 一致推送」 | 由 PERF-MERGE-01 统一处理（该卡明确要求两端一致）。本卡只对自己分支的 CI 负责，未擅自推 Gitee 以免与合流卡节奏冲突 |
| 4 | `.lighthouserc.cjs` 只在 push 侧 `paths` 里，PR 侧原本也缺 | 改 Lighthouse 配置不会在 PR 上触发该 workflow | **不在本卡范围**（本卡不碰 Lighthouse 阈值）。已记录，建议后续「监控口径收口」卡一并补齐 |
| 5 | `paths` 新增 `frontend/src/**` 会让该 workflow 在几乎任何前端改动时都跑 | CI 分钟数上升（单次约 2–3 min） | 这是有意的：采样点是真实页面，源码一变监控结论就可能失效。若后续嫌吵，可收窄为 `frontend/src/views/**` + `frontend/src/components/**` + `frontend/src/styles/**`。**→ 2026-11-08 10:04 用户签字：保留 `frontend/src/**`（不删、不收窄），接受 CI 分钟数上升，属有意为之** |
| 6 | 每个采样点独立 `browser.newContext()` | 采样耗时从 1 页变 2 页；本地 658 ms / CI 约 2 s | 可接受。若采样点继续增加，需注意 `waitUntil: 'networkidle'` 的超时（当前 120 s） |
| 7 | `fontsDirBytes` 只覆盖 `public/fonts/` | 如果字体被放到别处（如 `public/assets/fonts/`）则目录口径失效，只剩 `fontBucketBytes` 兜底 | 双口径互补已覆盖主要场景；若后续字体目录迁移，需同步改 `assetBudgets.fontsDir` |

---

## 九、PM 签署项（2026-11-07 历史记录 + 2026-11-08 10:04 签字结论）

> 本卡**没有**改动 `budgets.transferSizeBytes` / `warnAtBytes` / `ratchet` 的任何数值（签字后复核仍成立）。
>
> **本节时间线（不追溯改写）**：下表是 **2026-11-07 签字前**的原始状态——两项字体上限由本卡提出、当时尚未获签字，表中「建议值」列即当时的提议值。**2026-11-08 10:04 用户正式签字**，结论追加在本节末尾与 `frontend/performance-budget.json` 的 `signOff` 字段。

| # | 建议 | 当前值（2026-11-07） | 建议值 | 理由 | 签字结论（2026-11-08 10:04 用户） |
|---|---|---|---|---|---|
| 1 | `assetBudgets.fontsDirBytes` | **61,440 B（已按 PM 裁决落地）** | 维持 61,440 B | 直接引用 `performance-budget-裁决-2026-11-07.md` 裁决 4 的「图标相关新增传输 ≤60 KB」，非新口径 | **已签字：维持 61,440 B（= 60 KB），为权威上限** |
| 2 | `assetBudgets.fontBucketBytes` | **61,440 B（新增，与目录口径同值）** | 维持 61,440 B | 与 #1 同源。两者同值便于解释「一个管仓库、一个管线上实际下载」 | **已签字：维持 61,440 B（= 60 KB），为权威上限** |
| 3 | `warnAtBytes` 是否随硬上限收紧 | 1,950,000 B（约硬上限的 93%） | 不动 | 本卡不碰 | 不涉及签字：数值未改动 |
| 4 | `ratchet.deadline` | 2026-12-15 | 不动 | PERF-IMG-01 已达成 ratchet，到期不再自动红 | 不涉及签字：数值未改动 |

### 九.1 签字结论（2026-11-08 10:04 Asia/Shanghai，用户）

- `assetBudgets.fontsDirBytes` / `fontBucketBytes` = **61,440 B（= 60 KB）正式签字**，即**已签字的权威上限**；签字时实测 `public/fonts/` 目录 15,200 B、font 桶 7,408 B，余量 4 倍以上，**数值本身保持 61,440 B 不变**。
- 落档位置：`frontend/performance-budget.json` 的 `assetBudgets`（数值不变）+ 新增 `signOff` 字段与 `rationale` ④ 说明。
- 本节上表的 2026-11-07 数值与结论原样保留，仅把最后一列替换为签字结论——历史记录仍是历史，签字发生在 2026-11-08 10:04。

---

## 十、复现命令（可逐条重放）

```bash
export PATH="/Users/yuanqingsong/.local/bin:$PATH"     # node v22.23.1
cd /Volumes/software/new-code/autograph-fix-monitor/frontend

# 1) 构建
npm ci && npm run build; echo "BUILD_RC=$?"                       # 0

# 2) 起 preview（另一个终端 / 后台）
npx vite preview --host 127.0.0.1 --port 5173

# 3) 监控 + gate
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js; echo "MONITOR_RC=$?"   # 0
jq '{assetSizes, results:[.results[]|{samplePoint,font:.budgetBreakdown.font}]}' performance-reports/performance-report.json
VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json)
echo "Total budget violations: $VIOLATIONS"                       # 0

# 4) 变异 1：全量字体入 public/fonts ⇒ 必须红
cp performance-budget.json /tmp/pb.bak; cp public/fonts/tabler-icons-subset.woff2 /tmp/subset.woff2.bak
curl -sL -o public/fonts/tabler-icons-subset.woff2 \
  "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/fonts/tabler-icons.woff2?v3.7.0"   # 825,116 B
npm run build && BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json   # 3 ⇒ 红
cp /tmp/subset.woff2.bak public/fonts/tabler-icons-subset.woff2 && npm run build   # 还原

# 5) 变异 2/3/4：直接改 performance-budget.json 的上限值
jq '.assetBudgets.fontsDirBytes = 1000'    /tmp/pb.bak > performance-budget.json   # ⇒ 1 条 fontsDirBytes
jq '.assetBudgets.fontsDirBytes = 2000000' /tmp/pb.bak > performance-budget.json   # ⇒ 0 条
jq '.assetBudgets.fontBucketBytes = 1000'  /tmp/pb.bak > performance-budget.json   # ⇒ 2 条 fontBucket
cp /tmp/pb.bak performance-budget.json

# 6) fail-closed
mv performance-budget.json /tmp/pb.hidden && node scripts/monitor-performance.js; echo "RC=$?"  # 2
mv /tmp/pb.hidden performance-budget.json

# 7) 真实 CI
gh workflow run performance-monitoring.yml --ref feat/perf-monitor-gate-20261107
gh run list --workflow=performance-monitoring.yml --branch feat/perf-monitor-gate-20261107 --limit 1
gh run download <run_id> -n performance-reports -D /tmp/ci-perf    # 回读 CI 侧实测值

# 8) paths 触发判据
python3 /tmp/paths-check2.py     # 或按本报告 §二.C 的表格逐条对照
```

---

## 十一、给下游（PERF-MERGE-01 / PERF-VERIFY-01）的对接要点

1. **合流时注意与 PERF-LOGIN-ICON-03 的 `performance-budget.json` 冲突**：登录页图标卡可能也会动这个文件（它被要求**不改**预算数值，但可能改子集声明）。合流时以「`budgets` / `ratchet` 数值一字不动 + `assetBudgets` 保留本卡的 61,440 B」为准。
2. **PERF-LOGIN-ICON-03 合入后必须重跑本卡的变异 1**：因为该卡会扩充子集 → `public/fonts/` 体积会变，需确认仍在 61,440 B 内（按当前 9,156 B 和 ≤12 个新增类名的增长，余量充足，但要实测）。
3. **`root` 采样点建议在登录页图标合入后调整**（见 §八.1）：改为登录后真实首页，否则两点永远同值。
4. **不要改 gate 的 jq 表达式**：它已能正确对多采样点求和（§5.2 / §5.5 双端验证）。
5. 若 QA 要复跑变异，直接照 §十 的命令执行；`/tmp/paths-check2.py` 是一次性的判据脚本，未入库。
