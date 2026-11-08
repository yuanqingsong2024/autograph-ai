# PERF-VERIFY-01 · 回归验收报告（QA 独立复跑）

- **验收对象**：A（登录页 ti-* 图标）+ B（Performance Monitoring 监控盲区修补）+ C 项落地状态
- **验收环境**：`github/develop` tip = `81a9e8f129746c1d7bf9d5a94b3eaa7652622644`（= `origin/develop`，两端一致）
- **验收人**：QA（瑾瑜）
- **日期**：2026-11-08
- **执行方式**：主工作区 `/Volumes/software/new-code/autograph.ai`（develop 主工作区，只读验证 + 可逆变异）＋ **CI 等价纯净环境** `/Volumes/software/new-code/autograph-qa-verify-20261108`（`git archive 81a9e8f1` 导出 + `npm ci`，Node v22.23.1）
- **结论**：**验收通过（Accept）**。A/B 全部判据在 develop tip 上成立；C 项 3/3 已合入并冒烟通过；鉴别力变异 4 条全部命中（hit=True）且可逆。附带 **P3 环境偏差 1 条 + P3/P2 观察项 5 条**，均不阻塞验收（详见 §六/§七）。

---

## 〇、执行摘要（关键数值）

| 判据 | 实测值（develop tip `81a9e8f1`） | 结论 |
|---|---|---|
| 登录页 font 桶 | **7,408 B**（root 与 login 两个采样点均为 7,408 B；文件本体 7,108 B + 300 B 响应头） | ✅ > 0 |
| 图标可见性 | 登录态 8/8；忘记密码弹窗 10/10；注册弹窗 13/13（祖先可见范围内） | ✅ 全部可见 |
| 外部 CDN 字体请求 | **0**（`cdn.jsdelivr.net` / `fonts.googleapis` / `gstatic` / `unpkg` 抓取均为空） | ✅ 零 CDN |
| 字体请求 | 仅 `http://127.0.0.1:5388/fonts/tabler-icons-subset.woff2` | ✅ 本地子集 |
| 子集差集 | CSS 33 条 == 全仓图标引用 33 个，双向差集 **[] / []** | ✅ 差集为空 |
| fontTools cmap | woff2 cmap=33，woff cmap=33，`missing_in_font=[]`，`extra_in_font=[]` | ✅ 零缺失 |
| 字体体积 | woff2 **7,108 B** + woff **8,092 B** = **15,200 B**（≤61,440 B = 60 KB） | ✅ 远低于上限 |
| monitor 采样点 | `root`(/) + `login`(/login)，`requireFont=true`，`fontProbeLoaded=true` | ✅ 含图标页且 font>0 |
| workflow paths | push 10 条 / pull_request 9 条，均含 `frontend/public/**`、`frontend/index.html`、`frontend/src/**` | ✅ 只改 public 即触发 |
| 变异 M1（全量字体） | violations **0 → 3**，GATE_RC **0 → 1**，font 桶 **7,408 → 825,416 B**，fonts 目录 **15,200 → 833,208 B** | ✅ hit=True |
| 变异 M2（上限调小） | violations **0 → 1**（fontsDirBytes actual=15,200 budget=1,000），GATE_RC **0 → 1** | ✅ hit=True |
| 变异 M3（上限抬高容纳全量） | violations **3 → 0**，GATE_RC **1 → 0**（全量字体在盘时） | ✅ hit=True |
| 变异 M4（还原复测） | violations **0**，GATE_RC **0**，`git status --porcelain` 与执行前快照**逐字节一致** | ✅ hit=True |
| 构建 | `npm run build` RC=**0**（主工作区 + CI 等价环境） | ✅ |
| 类型检查 | CI 等价环境 RC=**0**（0 error）；主工作区 RC=2（**基线 8384cca3 同环境同样 RC=2，同一错误**，环境问题） | ✅（附 P3） |
| 单元测试 | CI 等价环境 **23 files / 259 passed / 3 skipped / 0 failed**；主工作区 1 failed（基线同环境同样 2 个文件失败） | ✅（附 P3） |
| monitor | `node scripts/monitor-performance.js` RC=**0**，`Within budgets` | ✅ |
| workflow gate | 逐字复跑 ⇒ `Total budget violations: 0` ⇒ GATE_RC=**0** | ✅ |
| transferSize | **616,585 B**（CI artifact 与本机逐字节一致；前置回执 753,975 B ⇒ **−137,390 B**） | ✅ 偏差已解释 |
| 真实 CI | CI run `42401605094` 5/5 success；Perf Monitoring `42401605083` success（gate 行 `Total budget violations: 0`） | ✅ |
| C 项落地 | PERF-BUNDLE-02 / BUDGET-ALIGN-01 / PURGE-IMG-01 **3/3 已合入 develop** | ✅ |

---

## 一、A. 登录页图标（§A）逐条实测

### A1. 登录页加载后 `budgetBreakdown.font` > 0

实跑命令（CI 等价环境，preview 端口 5389；主工作区同样结果）：

```
BASE_URL=http://127.0.0.1:5389 node scripts/monitor-performance.js
```

报告原始输出（`frontend/performance-reports/performance-report.json`）：

```json
{"samplePoint":"root","budgetBreakdown":{"js":323985,"css":131250,"image":153942,"font":7408,"other":0}}
{"samplePoint":"login","budgetBreakdown":{"js":323985,"css":131250,"image":153942,"font":7408,"other":0}}
```

- **font = 7,408 B > 0**（两个采样点一致）。
- 构成：字体文件 7,108 B + HTTP 响应头 300 B（`transferSize` 含响应头，同口径下此前 4,572 = 4,272 + 300）。
- 与 CI artifact（run `42401605083`）**逐字节一致**：`font=7408`、`transferSize=616585`。

### A2. `ti-*` 图标真实可见（Playwright 断言原始输出）

探针：`probe_login_icons.mjs` / `probe_login_dialogs.mjs`（workspace 内，逐实例读 `getComputedStyle(el,'::before')`）。

| 页面状态 | 可见/计数 | 可见图标 |
|---|---|---|
| 登录页默认态 | **8/8** | `ti-seo` `ti-sparkles` `ti-clipboard-check` `ti-user` `ti-lock` `ti-key` `ti-login` `ti-user-plus` |
| 忘记密码弹窗打开 | **10/10** | 上述 8 + `ti-mail` `ti-send` |
| 注册弹窗打开 | **13/13**（祖先可见范围内） | 上述 8 + `ti-user` `ti-mail` `ti-lock` `ti-lock-check` `ti-user-plus` |

每个实例的四重断言（原始 JSON `login-icons-report.json` / `login-dialogs-report.json`）：

1. `::before content` 非空（如 `ti-user` = `"\ueb4d"`、`ti-seo` = `"\uf26b"`）；
2. `::before font-family` 解析为 `tabler-icons`；
3. 元素盒模型 `width/height > 0`（可见，非 `display:none`）；
4. canvas 绘制该码位后存在墨迹（`ink > 0`，排除"豆腐块/空白字形"）。

失败项：**[]**（探针退出码 0）。截图：`login-page-qa.png` / `login-dialog-qa-forgot.png` / `login-dialog-qa-register.png`。

> 注：注册弹窗打开时 DOM 中仍留有**已关闭的忘记密码弹窗**节点（`.el-overlay display:none`），其 `ti-mail` / `ti-send` 不可见；这是 Vue/Element Plus 的常规 DOM 保留，不是图标缺陷。按"最近 `.el-overlay` 是否可见"口径过滤后，注册弹窗自身 5 个图标与基础 8 个图标全部可见（13/13）。

### A3. 零外部 CDN 字体请求（Network 抓取）

Playwright 记录整页全部请求（`allRequestsCount=14`），字体类请求仅 1 条：

```
fontRequests = ["http://127.0.0.1:5388/fonts/tabler-icons-subset.woff2"]
cdnRequests  = []            // cdn.jsdelivr.net / fonts.googleapis.com / fonts.gstatic.com / unpkg.com / cdnjs.cloudflare.com
```

✅ 零外部 CDN 字体请求，且字体来自本地子集 `/fonts/tabler-icons-subset.woff2`。

### A4. 子集差集为空（CSS 条目集合 == 全仓引用集合）

探针 `probe_set_cmap.py`（按 PM 口径 §6.3「图标类名口径」，剥离注释后再比对）：

```
[CSS] rules = 33
[refs] raw ti-* tokens = 33; icon-class refs = 33
[refs] false positives excluded = []
[diff] refs - css (0): []
[diff] css - refs (0): []
VERDICT: PASS
```

- CSS 提供条目：**33**（`frontend/src/styles/tabler-icons-subset.css`）
- 全仓真实图标引用：**33**（`frontend/src/**` + `frontend/index.html`，排除 `ti-select` / `ti-platform` / `ti-platform-progress` 三个 CSS 类名假阳性，本轮实测未产生假阳性命中）
- **双向差集均为空** ⇒ 无"引用有、CSS 无"的空白图标，也无冗余规则。

### A5. fontTools 校验子集 cmap：零缺失

```
[cmap] tabler-icons-subset.woff2: bytes=7108 cmap=33 missing_in_font=[] extra_in_font=[]
[cmap] tabler-icons-subset.woff:  bytes=8092 cmap=33 missing_in_font=[] extra_in_font=[]
```

解释器：`/Users/yuanqingsong/.pyenv/versions/3.12.11/bin/python3`（fontTools 4.60.0 + brotli）。CSS 的 33 个码位全部存在于两个字体产物的 cmap，零缺失、零多余。

### A6. 字体体积 ≤ 60 KB

| 文件 | 字节数 |
|---|---|
| `frontend/public/fonts/tabler-icons-subset.woff2` | **7,108 B** |
| `frontend/public/fonts/tabler-icons-subset.woff` | **8,092 B** |
| 合计（`fontsDirBytes` 实测） | **15,200 B** |
| 上限（`assetBudgets.fontsDirBytes`） | 61,440 B（= 60 KB） |
| 全量对照（官方 woff2） | 825,116 B（本卡实测下载校验，sha256 前 24 位 `8b10186607747b05e09d4b65`） |

✅ 15,200 B ≤ 61,440 B（余量 75.3%）；相对全量字体省 **818,008 B**。

---

## 二、B. 监控盲区（§B）逐条实测

### B1. monitor 采样点含含图标页面，且该点 font 桶 > 0

`frontend/performance-budget.json` → `measurement.samplePoints`：

```json
[{"name":"root","path":"/","requireFont":true},
 {"name":"login","path":"/login","requireFont":true}]
```

`measurement.iconProbe = {className:"ti", fontFamily:"tabler-icons", codepoints:["f6d7"]}`。

- 登录页本身已含 8 个可见 `ti-*` 图标 ⇒ 页面加载即请求本地子集字体（A3 的 Network 证据）；探针 `fontProbeLoaded=true` 作为兜底。
- 采样结果：root / login 两个点 `font = 7,408 B > 0`，`violations=0`。
- 采样点使用独立 browser context（缓存隔离），两点互不串量。

### B2. `public/fonts/` 独立体积上限已写入真值源，超限判红（非仅告警）

真值源新增（`schemaVersion` 2→3，数值见下）：

```json
"assetBudgets": { "fontsDir": "public/fonts", "fontsDirBytes": 61440, "fontBucketBytes": 61440 }
```

判红路径（代码级）：`monitor-performance.js` 在 `fontsDir.bytes > assetBudgets.fontsDirBytes` 时向 `violations` 推 `fontsDirBytes`（门禁 `exit 1`），同类还有 `fontBucket` / `fontBucketEmpty`。**不是告警**——实测由变异 M1/M2 证明（见 §三）：

- M1：目录 833,208 B > 61,440 ⇒ violations 0→3、GATE_RC 0→1；
- M2：目录 15,200 B > 1,000 ⇒ violations 0→1、GATE_RC 0→1。

### B3. 上限数字与理由已写清

`performance-budget.json` 的 `rationale` 原文（节选）：

> ②新增 assetBudgets：public/fonts 目录体积上限 61,440 B（= 60 KB，与 PM「图标相关新增传输 ≤60 KB」裁决对齐，当前子集实际 9,156 B，余量 6.7 倍）与 font 桶上限 61,440 B（拦截误链 jsdelivr 全量字体）

对照（本卡实测）：

| 口径 | 数值 |
|---|---|
| 上限 | 61,440 B（60 KB） |
| 当前实际（33 码位子集） | **15,200 B**（woff2 7,108 + woff 8,092） |
| 全量对照（woff2+woff） | **1,991,312 B**（825,116 + 1,166,196） |
| 余量 | 上限 / 实际 ≈ 4.04 倍；距全量回退差 1,929,872 B |

> 说明：`rationale` 中「当前子集实际 9,156 B」是 PERF-MONITOR-01 落盘时（18 码位）的数字；登录页图标卡把子集扩到 33 码位后实际为 15,200 B，仍远低于上限。**建议 PM 在下次更新时把 rationale 的当前值刷新为 15,200 B（纯文案，不影响判定）**。

### B4. workflow `paths`（push + pull_request 两处）已含 public/index.html 等；只改 public 即触发的判据演示

`performance-monitoring.yml` 实测：push 段 **10 条** paths、pull_request 段 **9 条** paths，两处均含：

```
- 'frontend/public/**'
- 'frontend/index.html'
- 'frontend/src/**'
- '.github/workflows/performance-monitoring.yml'
```

判据演示（`probe_workflow_paths.py`，直接读 workflow 的两段 paths 列表，按 GitHub Actions glob 语义判定）：

| 示例改动 | push | pull_request |
|---|---|---|
| 只改 `frontend/public/fonts/tabler-icons-subset.woff2` | **TRIGGER**（`frontend/public/**`） | **TRIGGER** |
| 只改 `frontend/public/login-bg.webp` | TRIGGER | TRIGGER |
| 只改 `frontend/index.html` | TRIGGER | TRIGGER |
| 只改 `frontend/src/views/Login.vue` | TRIGGER | TRIGGER |
| 只改 `frontend/performance-budget.json` | TRIGGER | TRIGGER |
| 只改 workflow 自身 | TRIGGER | TRIGGER |
| 对照：只改 `backend/app/main.py` | no-trigger | no-trigger |
| 对照：只改 `README.md` | no-trigger | no-trigger |
| 对照：只改 `frontend/package-lock.json` | no-trigger | no-trigger |

`VERDICT: PASS`。⇒ **只改 public 下字体/图片文件即会触发 Performance Monitoring**（此前是盲区），对照组不会误触发。

---

## 三、C. 鉴别力变异验证（逐条：变异前 → 变异后 → 命中）

执行方式：主工作区 `/Volumes/software/new-code/autograph.ai`，先备份 `performance-budget.json` 与 `public/fonts/`，每条变异后 `npm run build` + `monitor-performance.js` + **逐字复跑 workflow gate 表达式**，最后全部还原并重建。驱动脚本 `run_mutations.py`，证据 `mutation-results.json` + `mut-{m0..m4}-{monitor,gate,report}.log/json`。

### 变异 1：放入全量字体文件（825,116 B 覆盖 `public/fonts/tabler-icons-subset.woff2`）+ 重建，预算保持原值

| 项 | 变异前（M0 基线） | 变异后（M1） |
|---|---|---|
| font 桶（root/login） | **7,408 / 7,408 B** | **825,416 / 825,416 B** |
| fonts 目录体积 | **15,200 B** | **833,208 B** |
| `Total budget violations` | **0** | **3** |
| GATE_RC | **0** | **1** |
| 具体违规 | — | `fontBucket` actual=825416 budget=61440（root）<br>`fontsDirBytes` actual=833208 budget=61440（全局）<br>`fontBucket` actual=825416 budget=61440（login） |
| 总 transferSize | 1,080,346 B（主工作区口径） | **1,898,354 B**（仍 < 硬上限 2,097,152，且 < 预警线 1,950,000） |

**命中判定：True**。关键价值：全量字体回退时**总 transferSize 既没破硬上限、也没触预警线**，唯一把门禁打红的就是本轮新增的 `fontBucket` / `fontsDirBytes` 两条断言 ⇒ 新断言确实补上了"字体回退测不出"的盲区。

### 变异 2：`fontsDirBytes` 调到小于当前实际值（1000 < 15,200），字体还原子集

| 项 | 变异前 | 变异后（M2） |
|---|---|---|
| `fontsDirBytes` | 61,440 | **1,000** |
| fonts 目录实际 | 15,200 B | 15,200 B |
| `Total budget violations` | **0** | **1**（`fontsDirBytes` actual=15200 budget=1000） |
| GATE_RC | **0** | **1** |

**命中判定：True** ⇒ 新断言**有鉴别力**（不是永远为 0 的空断言）。

### 变异 3：把上限抬高到能容纳全量（fontsDirBytes / fontBucketBytes 均 2,000,000），全量字体仍在盘

| 项 | 变异前（M1） | 变异后（M3） |
|---|---|---|
| 上限 | 61,440 / 61,440 | **2,000,000 / 2,000,000** |
| fonts 目录 / font 桶 | 833,208 / 825,416 B | 833,208 / 825,416 B |
| `Total budget violations` | **3** | **0** |
| GATE_RC | **1** | **0** |

**命中判定：True** ⇒ M1 的红来自这两条新断言本身（抬高上限即转绿），而非其它判据的连带效应。

### 变异 4（还原）：子集字体 + 原预算 + 重建

| 项 | 还原前（M3） | 还原后（M4） |
|---|---|---|
| font 桶 | 825,416 B | **7,408 B** |
| fonts 目录 | 833,208 B | **15,200 B** |
| `Total budget violations` | 0（抬高上限态） | **0**（原上限 61,440 态） |
| GATE_RC | 0 | **0** |

**命中判定：True**。还原后 `git status --porcelain` 与变异前快照 **sha256 完全一致**（`aca8b6d654759993313110d5ff87e9eb1aaeaca498a522950a7624ee8ace62b2`，21 条均为执行前既有未跟踪文档，**0 条 tracked 修改**），`frontend/performance-budget.json` / `frontend/public/fonts/` 均无 diff。

> 说明：变异过程中 `dist/` 被重建（gitignored），不属于工作区改动；预算文件与字体文件已按字节还原。

---

## 四、D. 全链回归

### D1. build / typecheck / vitest

| 门禁 | 主工作区 `/Volumes/software/new-code/autograph.ai` | **CI 等价环境**（`git archive 81a9e8f1` + `npm ci`） | 基线 8384cca3（同主工作区 node_modules 环境） |
|---|---|---|---|
| `npm run build` | **RC=0**（13.5s，dist 生成） | **RC=0** | — |
| `npm run typecheck` | RC=**2**，1 error（`BriefEditorDrawer.vue(173,24) TS7016: Could not find a declaration file for module 'markdown-it'`） | **RC=0，0 error** | **RC=2，1 error（同一文件同一错误）** |
| `npx vitest run` | **1 failed / 255 passed / 3 skipped**（2 个文件失败：`vite-config.spec.ts` TextEncoder 环境断言、`geo.spec.ts` PDF `URL.createObjectURL` 不存在） | **23 files / 259 passed / 3 skipped / 0 failed，RC=0** | **1 failed / 253 passed / 3 skipped**（同样 2 个文件失败） |

判定：**build ✅；typecheck / vitest 在 CI 等价环境 ✅**（0 error、259 passed ≥ 基线 257）。

主工作区的偏差是 **P3 环境问题**，不是本次代码引入：
- 主工作区 `frontend/node_modules` 是 **pnpm 布局**（存在 `node_modules/.pnpm/`，缺 `node_modules/@types/markdown-it`），而 CI 与 `package-lock.json` 走 `npm ci`（CI 等价环境有 `@types/markdown-it`，typecheck 0 error）。
- **同一 pnpm 环境**在基线 `8384cca3` 上复跑得到**同样的 TS7016 与同样的 2 个测试文件失败** ⇒ 与 A+B / C 合入无关，属既有环境偏差。建议由运维/开发在工作区执行一次 `npm ci` 重建 node_modules（不影响代码与 CI）。
- 主工作区 pnpm 布局还导致 `manualChunks` 的目录分组失效，build 产物 js 桶虚高（790,573 B vs CI 口径 323,985 B，见 §四 D4），**一切性能数值请以 CI 等价环境 / CI artifact 为准**。

### D2. preview + monitor

```
BASE_URL=http://127.0.0.1:5389 node scripts/monitor-performance.js   ⇒ MONITOR_RC=0
Status: Within budgets
```

### D3. 逐字复跑 workflow gate 表达式

用 workflow 原文表达式（`jq '[.results[]?.violations? // [] | length] | add // 0'`）复跑：

```
Total budget violations: 0
GATE_RC=0
```

CI 日志同样由 `gh run view 42401605083 --log` 实测到 `Total budget violations: 0`。

### D4. transferSize / image / js 与前置回执基线对照（列出偏差 + 解释）

| 桶 | 前置回执基线 | 本次实测（CI 等价环境 / CI artifact） | 偏差 | 解释 |
|---|---|---|---|---|
| transferSize | 753,975 B | **616,585 B** | **−137,390 B** | C 项 PERF-BUNDLE-02 瘦身（js −120,404）＋ CSS 拆分（css −24,351）＋ 新增图标子集（font +2,836）+ 图片不变 |
| js | 444,389 B（A+B 前）/ 323,985（合流回执） | **323,985 B** | 与合流回执一致 | PERF-BUNDLE-02 生效 |
| css | 155,601 B | **131,250 B** | **−24,351 B** | 同上（CSS 拆分/去重） |
| image | 153,942 B | **153,942 B** | **0** | PERF-IMG-01 后未再变，符合预期 |
| font | 4,572 B | **7,408 B** | **+2,836 B** | 子集 18→33 码位（woff2 4,272→7,108 B），与 PM 口径预测 +2,836 B 一致 |
| other | 0 | 0 | 0 | — |

> 组合校验：基线 C 前四桶和 758,504 B；本次四桶和 **616,585 B**（−141,919 B）；与回执 753,975 B 的差 −137,390 B 来自回执中 `other`/响应头口径差异。**方向与幅度均可解释，无异常膨胀**。
>
> 已知偏差：采样点 `root` 未登录时被路由守卫重定向到 `/login`，root 与 login **当前测同一页**（两行数值完全相同）。这是 PERF-MONITOR-01 已记录的既有设计，不影响 A/B 判据，但意味着「首页（登录态）」仍未被独立采样。

### D5. 真实 CI（develop tip）

| workflow | run id | headSha | 结论 | job |
|---|---|---|---|---|
| CI | **42401605094** | `81a9e8f1` | **success** | Backend·pytest / Content SDK·pytest / Frontend·Playwright E2E / PostgreSQL·Alembic / Frontend·quality and build —— **5/5 success** |
| Performance Monitoring | **42401605083** | `81a9e8f1` | **success** | Lighthouse CI success / Performance Metrics success / Compare Performance skipped（非 PR） |
| （上游合流点）CI | 42401455772 | `a8cddcd5` | success | 5/5 |
| （上游合流点）Perf | 42401455800 | `a8cddcd5` | success | — |

CI artifact（run 42401605083 的 `performance-reports/performance-report.json`）与本机 CI 等价环境**逐字段一致**：`transferSize=616585`、`js=323985`、`css=131250`、`image=153942`、`font=7408`、`fontsDir=15200`、`violations=0`。

### D6. 未越界核对

| 项 | 实测 | 结论 |
|---|---|---|
| 建/推 `release` 分支 | 本地与两端均无 `release` 引用（`git for-each-ref` / `git ls-remote --heads github main release` 均为空） | ✅ 未建未推 |
| 合 `main` | 仓库**不存在 `main` 分支**（本地/github/origin 均无） ⇒ 无合并动作 | ✅ 未合 |
| Railway 面板 | 本卡未执行任何 Railway 操作 | ✅ 未碰 |
| `.env*` | `git diff 8384cca3 81a9e8f1 -- '.env*'` 输出 0 文件 | ✅ 未碰 |
| `performance-budget.json` 既有数值 | diff 仅 `schemaVersion` 2→3、`rationale`、新增 `assetBudgets`、`measurement`；`transferSizeBytes=2,097,152`、`warnAtBytes=1,950,000`、`ratchet.targetBytes=2,097,152`、`deadline=2026-12-15` **一字未动** | ✅ 未改 |
| `build-optimize.js` | 允许修改（BUDGET-ALIGN 卡已合），实测 `node scripts/build-optimize.js` RC=0 且 `Budget source: frontend/performance-budget.json` | ✅ |
| develop 工作区 | 变异后 `git status --porcelain` 与执行前快照 sha256 一致；tracked 修改 0 条 | ✅ 干净 |

---

## 五、E. C 项落地状态核对（PERF-BUNDLE-02 / BUDGET-ALIGN / PURGE-IMG）

### E1. 三张子卡合入状态表

| 卡片 | 看板卡号 | 状态 | 合入 develop 的 merge commit |
|---|---|---|---|
| PERF-BUNDLE-02（代码桶瘦身） | `t_3a0e1464` | **已合** | `7f410d40`（merge: feat/perf-bundle-02-20261107） |
| PERF-BUDGET-ALIGN-01（预算口径统一） | `t_4e291cac` | **已合** | `32aedeb1`（merge: feat/perf-budget-align-20261107） |
| PERF-PURGE-IMG-01（未引用大图清理） | `t_5ed0c79e` | **已合** | `070b64ad`（merge: feat/perf-purge-unused-img-20261107） |

三卡成果经 PR #9 合入，当前 tip `81a9e8f1` 已包含全部三项。**无未合项**，因此不存在"未合项是否影响 A+B"的论证需求。

### E2. 已合项冒烟

**(a) js 桶字节数（perf-bundle-02）**

- 单桶口径：**323,985 B** ≤ 409,600 B（400 KB）✅ 余量 85,615 B。
- JS+CSS 合计口径：323,985 + 131,250 = **455,235 B** > 409,600 B（**超 45,635 B**）。这是合流回执已如实上报的口径偏差：卡面「599,574 B → ≤400 KB」中的 599,574 实为 JS+CSS 合计；单桶已达标，合计未达标。根因为 `vite.config.mjs` 的 `manualChunks` 按目录分组，卡面明令不碰构建目标。**属已知偏差，不影响 A+B 验收**，需 PM 决定是否放行改 `manualChunks`（另开卡）。

**(b) 预算口径唯一性 grep 证据（perf-budget-align）**

- `node scripts/verify-budget-align.js` ⇒ **11/11 PASS**（含 3 条 fail-closed、3 条变异可逆、源码「不含任何内联字节预算字面量」断言 0 hit）。
- `build-optimize.js` 内联预算字面量：`grep -rnE 'budget:[ ]*[0-9]' frontend/scripts` ⇒ **0 hit**；`node scripts/build-optimize.js` 输出 `Budget source: frontend/performance-budget.json`（读取真值源、fail-closed）。
- 残留：`frontend/scripts/optimize-build.js:33` 仍有一组 **CSS 拆分配置**常量（`MAX_CRITICAL_CSS_SIZE=14KB` / `MAX_CSS_CHUNK_SIZE=50KB` / `MAX_TOTAL_CSS_SIZE=200KB`）。属**构建期 CSS 拆分策略**，与真值源「首屏 transferSize 求和」不同维度，BUDGET-ALIGN 报告 §494 已明确不在该卡范围。**记为 P3 残留（建议另卡归一或标注废弃）**。

**(c) `public/` 大图回收字节数（perf-purge-img）**

| 已删除文件 | 字节数 |
|---|---|
| `frontend/public/Gemini_Generaten.png` | 1,046,264 |
| `frontend/public/logo3.png` | 1,261,916 |
| `frontend/public/login-bg-ai-tech.png` | 753,962 |
| `frontend/public/app-logo.png` | 721,235 |
| `frontend/public/logo4.png` | 474,222 |
| `frontend/public/login-bg-light.png` | 466,980 |
| **合计回收** | **4,724,579 B** |

- 与林辰卡目标 5,535,506 B 差 811,027 B，差额即保留的活资源 `logo.png`（811,027 B，`Navbar.vue` 运行时引用），属预期保留而非漏删。
- `git diff --diff-filter=D 8384cca3 81a9e8f1 -- frontend/public` 实测 6 个文件删除、0 新增。
- 注意：主工作区 `frontend/dist/` 里仍残留旧构建产物中的这些图片（dist 为 gitignored 的历史构建），**不入库、不影响发布产物**；本卡重建后已刷新。

### E3. 未合项

无（3/3 已合）。

---

## 六、已知偏差（P3，环境类，不阻塞）

| # | 偏差 | 证据 | 影响 | 建议 |
|---|---|---|---|---|
| 1 | **主工作区 node_modules 为 pnpm 布局，与 CI 的 `npm ci` 不一致** | 有 `node_modules/.pnpm/`、缺 `@types/markdown-it`；主工作区 typecheck RC=2 / vitest 1 failed；CI 等价环境 RC=0 / 259 passed；基线 `8384cca3` 同环境同样失败 | 仅本地复核口径；CI 不受影响；本地 build 产物 js 桶虚高（790,573 vs 323,985） | 在该工作区执行 `npm ci` 重建；在此之前本地性能数值请用 `git archive + npm ci` 环境 |
| 2 | root 采样点被重定向到 /login，root/login 测同一页 | 两行数值完全相同 | 登录态首屏未独立采样（PERF-MONITOR-01 已记录） | 若需覆盖登录后首屏，另开卡增加带会话的采样点 |
| 3 | `fontBucketEmpty` 兜底逻辑未被变异证明 | PERF-MONITOR-01 记录构造困难；本卡未构造 | 兜底存在但缺实证 | 可另卡构造（如删 `@font-face`）验证 |
| 4 | `assetBudgets` 61,440 两值当时尚未闭环签字（2026-11-07 状态） | 合流回执 `needs_pm_decision` | 数值与 PM「≤60 KB」裁决一致 | **2026-11-08 10:04 用户已正式签字：维持 61,440 B（= 60 KB），流程闭环** |
| 5 | workflow paths 新增 `frontend/src/**` 扩大 CI 触发面 | paths 实测含该条 | CI 分钟数上升 | **2026-11-08 10:04 用户已签字：保留该触发（不删、不收窄），接受 CI 分钟数上升，属有意为之** |
| 6 | `optimize-build.js` CSS 阈值仍是独立口径 | 见 E2(b) | 与首屏预算不同维度，无门禁冲突 | 另卡归一或标注废弃 |

## 七、残留风险（P2，需跟进而非返工）

1. **C 项「代码桶 ≤400 KB」在 JS+CSS 合计口径下未达标**（455,235 > 409,600）。单桶已达标；合计口径需放行改 `vite.config.mjs` 的 `manualChunks` 才能压进 400 KB。**不影响 A+B 验收结论**。
2. **`logo.png` 811 KB PNG 渲染 48×48 顶栏 logo**：已被 C 项按"被引用则保留"规则保留，但仍是一个潜在预算风险点（当前不在首屏，未计入 transferSize）。
3. **favicon 存量损坏**（`index.html` 指向不存在的 `/vite.svg` 等）——属 A+B 之外资产问题，建议另卡。

---

## 八、结论

**验收通过（Accept）**：

- **A**：6/6 判据成立——登录页 font 桶 **7,408 B > 0**；图标 **8/8（默认）+10/10（忘记密码）+13/13（注册）** 真实可见；**零 CDN**；CSS/引用/cmap **33==33==33**，双向差集为空、cmap 零缺失；字体 **15,200 B ≤ 60 KB**。
- **B**：4/4 判据成立——多采样点含图标页且 font>0；`fontsDirBytes`/`fontBucketBytes` 61,440 写入真值源且**超限判红**；数字与理由（对照 15,200 / 1,991,312 B）写清；workflow push/PR 两处 paths 补齐并有"只改 public 即触发"判据演示。
- **C**：4 条变异全部 **hit=True** 且可逆：全量字体 ⇒ violations 0→3、GATE 0→1（**总 transferSize 仍未破限，唯新断言拦截**）；上限调小 ⇒ 0→1；上限抬高 ⇒ 3→0；还原 ⇒ 0→0 且工作区与快照逐字节一致。
- **D**：build RC=0；CI 等价环境 typecheck 0 error、vitest 259 passed/3 skipped；monitor RC=0；gate `Total budget violations: 0`；transferSize 616,585 B（与 CI artifact 逐字节一致，偏差已解释）；真实 CI run `42401605094`（5/5）与 Perf `42401605083` 全绿；未越界。
- **E**：C 项 3/3 已合入 develop；js 单桶 323,985 B ≤400 KB、预算口径唯一性 11/11 PASS、大图回收 4,724,579 B 均冒烟通过。

**建议（不阻塞）**：①主工作区执行 `npm ci` 修复本地环境口径；②（**已闭环**）`assetBudgets` 61,440 与 workflow paths 扩大已于 2026-11-08 10:04 由用户正式签字；③另卡处理 JS+CSS 合计口径（manualChunks）、`optimize-build.js` 阈值归一、`logo.png` 与 favicon。

---

## 九、证据文件清单（workspace `t_26b90adf`）

| 文件 | 说明 |
|---|---|
| `build.log` / `build-clean.log` | 主工作区 / CI 等价环境 build |
| `typecheck.log` / `typecheck-clean.log` | 类型检查（RC=2 vs RC=0） |
| `vitest.log` / `vitest-clean.log` | 单测（环境差异对照） |
| `monitor.log` / `monitor-clean.log` | monitor 原始输出 |
| `login-icons-report.json` / `login-dialogs-report.json` | 图标逐实例断言原始 JSON |
| `login-page-qa.png` / `login-dialog-qa-forgot.png` / `login-dialog-qa-register.png` | 截图 |
| `set-cmap-report.json` | 33==33==33 + cmap |
| `mutation-results.json` / `mut-m0..m4-*.log|json` | 变异全量证据 |
| `gate-check.sh` | workflow gate 表达式逐字复刻 |
| `ci-artifact/performance-report.json` | CI artifact（run 42401605083） |
| `probe_workflow_paths.py` / `probe_set_cmap.py` / `probe_login_icons.mjs` / `probe_login_dialogs.mjs` / `run_mutations.py` | 探针与驱动脚本 |
| `state-before.txt` / `state-after.txt` | 变异前后 `git status --porcelain` 快照 |
