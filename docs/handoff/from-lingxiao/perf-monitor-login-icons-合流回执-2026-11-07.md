# 凌霄 → 林辰 回执（PERF-MONITOR-01 + PERF-LOGIN-ICON-03 合流 develop）

- **状态**：**完成** —— A（登录页图标）+ B（监控盲区修补）均已合入 `develop`，两端 remote 一致，真实 CI 全绿；本地独立复核全部通过；合流当时尚未闭环的两项口径已于 **2026-11-08 10:04 由用户正式签字**（见 §九.1），另有两项外部信息仍阻塞
- **develop tip**：`81a9e8f129746c1d7bf9d5a94b3eaa7652622644`（Gitee `origin` 与 GitHub `github` 两端一致，已实跑核对）
- **本次合流 tip**：`a8cddcd590f81c5096453375357409f82c8cf95f`（= 本卡产出；其后被 C 项 PR #9 推进到 `81a9e8f1`）
- **合流分支**：`feat/merge-perf-monitor-login-icons-20261107`（已推两端）
- **来源分支**：`feat/perf-login-icons-20261107`（`f3e7a767`）、`feat/perf-monitor-gate-20261107`（`95e0e3c0` + `656f74a5`）
- **合流方式**：`git merge --no-ff` 两次，**零冲突**
- **Kanban**：`t_44d9193b`（本卡）done；上游 `t_177ad8e3`、`t_699f597b` done；C 项 `t_8e352e97`（PERF-MERGE-02）已 done 并于本卡之后并入 develop

---

## 一、登录页图标方案简述（PERF-LOGIN-ICON-03）

**未新增独立品牌小标**（遵 PM 口径清单 §5 判定：登录页已有 `Autograph.ai` + `logo2` 两套品牌资产，再加第三套会削弱识别，且渐变笔触插画与 tabler 单色线性语言冲突）。

**方案 = 复用 tabler 本地子集，扩到 33 码位**，全部走 `frontend/src/styles/tabler-icons-subset.css` + `frontend/public/fonts/tabler-icons-subset.{woff,woff2}`，**零外部 CDN**。

| 项 | 合流前 | 合流后 |
|---|---|---|
| 子集码位数 | 18 | **33** |
| woff2 | 4,272 B | **7,108 B**（+2,836 B） |
| woff | 4,884 B | **8,092 B**（+3,208 B） |
| 对比全量 woff2（825,116 B） | 省 820,844 B | 省 **818,008 B** |

**落位**（PM 口径清单 §3 的 23 行落位表）：品牌特性条 3 个（`ti-seo` / `ti-sparkles` 复用 / `ti-clipboard-check`）、账号输入框 `ti-user`、密码框 `ti-lock`、忘记密码链接 `ti-key`、主按钮 `ti-login`、注册链接 `ti-user-plus`、忘记密码弹窗 `ti-mail`、注册弹窗 `ti-lock-check` 等。element-plus 原 `User`/`Lock`/`Message` 图标**二选一替换、不并存**（遵 §2 约束 6）。

**同轮修掉的存量缺陷**（PM 口径 §6）：`Toast.vue` 的假图标名 `ti-alert` → `ti-alert-triangle`；补齐 `ti-check` / `ti-info-circle` / `ti-inbox` / `ti-alert-triangle` / `ti-dashboard` 五个存量缺口码位。

---

## 二、monitor 采样点与 font 上限数字（PERF-MONITOR-01）

唯一真值源 `frontend/performance-budget.json`（`schemaVersion` 2 → 3），**无第二套数值**。

| 项 | 值 |
|---|---|
| `measurement.samplePoints` | **root（`/`）+ login（`/login`）**，各用独立 browser context（缓存隔离） |
| `measurement.iconProbe` | 注入离屏 `.ti` 字形节点（font-family `tabler-icons`，码位 `\f6d7`）强制加载图标字体 ⇒ **font 桶恒可测** |
| `assetBudgets.fontsDirBytes` | **61,440 B**（= 60 KB，对齐 PM「图标新增传输 ≤60 KB」裁决；当前实际 15,200 B，余量 4 倍） |
| `assetBudgets.fontBucketBytes` | **61,440 B**（拦截误链 jsdelivr 全量字体） |
| 硬上限 `budgets.transferSizeBytes` | **2,097,152 —— 一字未动** |
| 预警线 `budgets.warnAtBytes` | **1,950,000 —— 一字未动** |
| ratchet `targetBytes` / `deadline` | **2,097,152 / 2026-12-15 —— 一字未动** |

**workflow `paths` diff 摘要**（`push` + `pull_request` **两处同步**补齐）：
- `frontend/vite.config.js` → `frontend/vite.config.mjs`（修正死过滤，仓库实际文件名是 `.mjs`）
- 新增 `frontend/public/**`、`frontend/index.html`、`frontend/src/**`、`.github/workflows/performance-monitoring.yml` 自身
- ⚠️ `frontend/src/**` 会显著增加 CI 触发面（分钟数上升），属有意为之，理由：监控采样入口随源码变化必须重跑

---

## 三、编排方独立复核（全部实跑，未直接采信 worker 自述）

### 3.1 构建 / 类型 / 单测（合并后 develop）

| 项 | 结果 |
|---|---|
| `npm run build` | **RC=0** |
| `npm run typecheck` | **RC=2，1 个错误**：`src/views/SEO/components/BriefEditorDrawer.vue(173,24) TS7016 markdown-it 缺声明` |
| `npm run test` | **RC=1，Test Files 2 failed / 20 passed（22），Tests 1 failed / 253 passed / 3 skipped（257）** |

⚠️ **上述 typecheck / vitest 失败已实跑基线对照，证明非本次合流引入**：在**合并前的 `8384cca3`** 单独开 worktree 用同一套 `node_modules`、同一 Node v22.22.1 复跑，结果**完全一致**（typecheck RC=2、同一处 markdown-it 错误；vitest 同样 2 failed / 253 passed / 3 skipped）。⇒ 基线本来就有这 2 处失败（`src/test/vite-config.spec.ts` 因 esbuild/TextEncoder 环境不变量、`src/stores/geo.spec.ts` PDF 报告用例），与 A+B 无关。
⇒ 真实 CI 的 `Frontend · quality and build` job **success**，说明 CI 环境（`npm ci` + `vue-tsc`）不出现这两处本地失败。

### 3.2 合流后 develop 实测（monitor + workflow gate 逐字复跑）

| 项 | 实测值 |
|---|---|
| `node scripts/monitor-performance.js` | **MONITOR_RC=0**，Status: **Within budgets** |
| workflow gate（jq 表达式逐字复跑） | **`Total budget violations: 0` ⇒ GATE_RC=0** |
| **登录页 `budgetBreakdown.font`** | **7,408 B（> 0 ⇒ 盲区已修）**；root 与 login 两采样点均 7,408 B |
| transferSize | root/login 各 743.91 KB（C 项并入后降至 **602.13 KB**），硬上限 2,097,152 ⇒ 余量充足 |
| 分桶 | js 444,556 / css 155,861 / image 153,942 / font 7,408 / other 0（C 项后 js 323,985 / css 131,250） |
| `public/fonts` 目录 | 15,200 B ≤ 61,440 B |

### 3.3 三方集合一致性（CSS ↔ 全仓引用 ↔ 字体 cmap）

编排方**亲自重算**，非引述：

- `tabler-icons-subset.css` 的 `.ti-*` 规则 = **33**
- 全仓 `ti-*` 引用（排除 PM §6.3 三个 CSS 类名假阳性 `ti-select` / `ti-platform` / `ti-platform-progress`）= **33**
- 双向差集 = **空**
- `woff2` / `woff` 的 fontTools cmap 码位 = **33 / 33**，missing=0、extra=0

⇒ **CSS 提供的 `.ti-*` 集合 == 全仓引用集合 == 字体 cmap 码位集合，三者严格相等。**

### 3.4 变异验证（合流后在合流分支上实跑，证明门禁有鉴别力）

| # | 变更 | 结果 |
|---|---|---|
| 1 | 把全量 tabler woff2（825,116 B）塞进 `public/fonts/` 并重新 build | **Status: Budget violations detected (fontsDirBytes)**，`actual=840316 budget=61440`，violations **0 → 1**，GATE 判红 ⇒ **命中** |
| 2 | `assetBudgets.fontBucketBytes` 1000（< 实测 7,408） | violations **0 → 2**（root + login 各 1），`fontBucket: actual=7408 budget=1000` ⇒ **命中** |
| — | 还原后复测 | **violations = 0**，font 桶回到 **7,408 B** ⇒ 门禁可逆、无残留 |

---

## 四、真实 CI（run id 与绿红）

| run | 结论 |
|---|---|
| CI `42401446825`（合流分支 `feat/merge-perf-monitor-login-icons-20261107`，head `a8cddcd5`） | **success，5/5 job 全绿**（Backend pytest / Content SDK pytest / PostgreSQL·Alembic / Frontend·Playwright E2E / Frontend·quality and build） |
| CI `42401455772`（develop，head `a8cddcd5`） | **success，5/5 job 全绿** |
| Performance Monitoring `42401455800`（develop，head `a8cddcd5`） | **success**（Performance Metrics ✅ / Lighthouse CI ✅ / Compare Performance skipped） |
| CI `42401605094`（develop，head `81a9e8f1` = C 项并入后最终 tip） | **success** |
| Performance Monitoring `42401605083`（develop，head `81a9e8f1`） | **success** |

**CI artifact 与本地逐字节一致**（下载 `42401455800` 的 artifact 核对）：fonts dir 15,200 B、font bucket **7,408 B**、js 444,556 / css 155,861 / image 153,942、violations `[]`，与本地实跑完全相同。

---

## 五、两端 remote 推送

| remote | 分支 | 结果 |
|---|---|---|
| `github`（GitHub） | `feat/merge-perf-monitor-login-icons-20261107` | 新分支推送成功 |
| `origin`（Gitee） | `feat/merge-perf-monitor-login-icons-20261107` | 新分支推送成功 |
| `github` | `develop` | `8384cca3..a8cddcd5` 成功 |
| `origin` | `develop` | `8384cca3..a8cddcd5` 成功 |

⚠️ **编排方另发现并修好一处两端不一致**：C 项（`t_8e352e97` / PR #9）经 GitHub 合入 develop 后，**Gitee `origin/develop` 仍停在 `a8cddcd5`**，GitHub 已到 `81a9e8f1`。已由本卡补推 `81a9e8f1:develop` 到 Gitee，现两端 **develop tip 完全一致 = `81a9e8f1`**。

---

## 六、未越界核对（逐条）

- ✅ **未建 / 未推 `release` 分支**（`git ls-remote` 确认两端均无 `refs/heads/release`）
- ✅ **未合 `main`**（两端均无 `refs/heads/main`；所有改动只进 develop）
- ✅ **未改 Railway 面板**
- ✅ **未碰 `.env*`**（本次 diff 无任何 `.env` 文件）
- ✅ **未臆造 P3 四项外部信息**（见 §八）
- ✅ **未 `git add .` / `git commit -a` / `git commit --amend`**；合流全部用 `git merge --no-ff`，工作区 `git status --porcelain` 除既有未跟踪文档外无残留
- ✅ **未改预算硬上限 / 预警线 / ratchet deadline**（§二 已逐值核对）
- ✅ 唯一的 `performance-budget.json` 数值改动是 `schemaVersion` 2→3、`rationale` 文案、`assetBudgets` 新增、`measurement` 扩展；**`budgets` 三个数值与 `ratchet` 三项一字未动**

---

## 七、C 项状态（林辰交接卡 §C）

| 子项 | 状态 |
|---|---|
| PERF-BUNDLE-02（代码桶瘦身） | **已做** —— 卡 `t_3a0e1464` done，PR #9 并入 develop；实测 js 桶 444,556 → **323,985 B**（已 ≤400 KB 目标） |
| 统一第三套预算口径（`build-optimize.js` 内联预算） | **已做** —— 卡 `t_4e291cac` done，新增 `frontend/scripts/verify-budget-align.js` |
| 清理未引用大图（约 5.5 MB） | **已做** —— 卡 `t_5ed0c79e` done，删除 `logo3.png` 1,261,916 B / `Gemini_Generaten.png` 1,046,264 B / `app-logo.png` 721,235 B / `login-bg-ai-tech.png` 753,962 B / `logo4.png` 474,222 B / `login-bg-light.png` 466,980 B（共 4,724,579 B）；⚠️ `logo.png` 811,027 B **未删**（不在该 PR 范围） |
| 合流 develop（C 项） | **已做** —— 卡 `t_8e352e97` done，GitHub PR #9 → develop `81a9e8f1`；⚠️ Gitee 端由本卡补推对齐 |

⚠️ **C 项并入后对 A+B 的影响已实测复核**（在最终 tip `81a9e8f1` 上重跑）：`performance-budget.json`、`monitor-performance.js`、`tabler-icons-subset.css`、`Login.vue`、`Toast.vue`、字体产物 **逐文件与本卡合流 tip `a8cddcd5` 完全相同（diff 为空）** ⇒ C 项没有触碰 A+B 的任何口径。

---

## 八、仍需用户/面板操作与仍阻塞项（非代码）

1. **Railway 生产 Trigger Branch 改为 `release`** —— 代码守卫不能替代面板设置；不改则守卫 fail-closed 阻塞生产部署（可临时 `RAILWAY_BRANCH_GATE=off` 回滚旧行为）。**本卡未建 release 分支，即按林辰交接卡要求等此项。**
2. **P3 四项外部信息**（仍阻塞，本卡未臆造）：真实生产 `DATABASE_URL`（值 `[REDACTED]`）、只读核验授权、Railway 实际部署分支名、生产库当前 `alembic_version` —— 本机 `railway status` 为 `Unauthorized`，无法自证。

## 九、字体上限与 workflow 触发：2026-11-08 10:04 用户正式签字（本节保留 2026-11-07 当时状态）

> **时间线**：以下两条记录的是 **2026-11-07 合流当时**的状态与提法（当时两点均未闭环，本卡未自行裁决）。**2026-11-08 10:04 用户正式签字**，结论见本节末 §九.1。

1. **`assetBudgets.fontsDirBytes = 61,440` 与 `fontBucketBytes = 61,440`** —— 由 PERF-MONITOR-01 worker 提出，理由是对齐 PM「图标新增传输 ≤60 KB」裁决。编排方已实跑确认当前实际 fonts 目录 15,200 B、font 桶 7,408 B，两个上限都有 4 倍以上余量。（2026-11-07 状态：数值已落地到真值源，签字环节当时尚未闭环。）
2. **workflow `paths` 新增 `frontend/src/**`** —— 会显著扩大 CI 触发面（只改任一前端源码即跑 Performance Monitoring，CI 分钟数与配额上升）。这是有意的正确性取舍（监控采样入口随源码变化必须重跑），代价需知情确认。

### 九.1 签字结论（2026-11-08 10:04 Asia/Shanghai，用户）

1. `assetBudgets.fontsDirBytes` / `fontBucketBytes` = **61,440 B（= 60 KB）正式签字**，为**已签字的权威上限**，数值保持不变；落档于 `frontend/performance-budget.json` 的 `assetBudgets` 数值 + 新增 `signOff` 字段 + `rationale` ④ 说明。
2. **Performance Monitoring workflow 保留 `frontend/src/**` 触发**：用户接受 CI 分钟数上升，属**已签字 · 有意为之**；`push.paths` 与 `pull_request.paths` 两处均保留，未删除、未收窄。

## 十、已知偏差（承接 PERF-MONITOR-01 worker 自述，编排方复核成立）

- **root 与 login 两个采样点当前测的是同一页**（未登录访问 `/` 被路由守卫重定向到 `/login`）。该偏差**不影响**盲区已修的结论：`font` 桶由 iconProbe 强制注入，恒为 7,408 B > 0；且 CI artifact 与本地逐字节一致。
- **`fontBucketEmpty` backstop 分支缺变异实证**（上游 3 次构造尝试失败）。编排方未重复该实验，但变异 2 已从另一路径证明 font 桶断言对真实数值有鉴别力。

---

## 十一、关键产出路径

- `docs/handoff/from-lingxiao/perf-login-icon-实现报告-2026-11-07.md`
- `docs/handoff/from-lingxiao/perf-monitor-gate-修复报告-2026-11-07.md`
- `docs/handoff/from-lingxiao/交接说明-PERF-MONITOR-01.md`
- `frontend/performance-budget.json`（唯一真值源，schemaVersion 3）
- `frontend/src/styles/tabler-icons-subset.css`（33 码位子集，含「新增图标必须同步改三处」维护说明）
- 合流分支 `feat/merge-perf-monitor-login-icons-20261107`（两端已推）
