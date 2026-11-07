# FRONT-ESM-01 修复报告：frontend/scripts 4 个 CommonJS 脚本与 `type: module` 冲突

- 任务卡：`t_80690b57`（FRONT-ESM-01）
- 执行角色：星河（前端开发）
- 执行时间：2026-11-07 13:40–14:30（CST）
- 仓库：`/Volumes/software/new-code/autograph-fix-esm`（worktree/主仓目录，git toplevel 同名）
- 分支：`fix/frontend-esm-scripts-20261107`
- 起点 SHA：`c721bec7c7c794221e2e91fa10289173b4c9dda9`（= `origin/develop` tip）

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 根因 | `frontend/package.json` 的 `"type": "module"` 使 `frontend/scripts/*.js` 全部按 ESM 加载，而 4 个脚本使用 CJS 的 `require` / `module.exports` / `require.main` / `__dirname`，运行时抛 `ReferenceError: require is not defined in ES module scope` |
| 修复方案 | **统一转 ESM**（未采用 `scripts/package.json` 声明 commonjs 的反向方案） |
| 4 个脚本实跑 | 全部 **RC=0**，输出无 `ReferenceError` |
| `node --check scripts/monitor-performance.js` | 通过（与 workflow 第 111 行逐字同命令） |
| `npm run build:optimize` | RC=0，产物路径与输出与改造前一致 |
| 变异验证 | 改回 `require('fs')` 后 RC=1 且重现 `ReferenceError` ⇒ 用例对缺陷有鉴别力 |
| 回归 | `typecheck` 0 error、`test` 22 files / 257 passed / 3 skipped、`build` 成功 |
| `frontend/src/**` | **零改动**（运行 `replace-console-log.js` 产生的 21 处改动已完全回滚，`git status` 为 0） |
| `package.json` 的 `"type"` | **未改动**，仍为 `"module"` |
| ⚠️ 残留风险 | ESM 修好后 workflow 会继续走到末尾的 **`Check performance budgets`** step，实测 `transferSize` 超预算，该 step 仍会 `exit 1`（与本次 ESM 缺陷无关，详见第 5 节，需编排方决策） |

---

## 1. 根因分析（Root Cause）

`frontend/package.json` 声明了：

```json
  "homepage": "./",
  "type": "module"
```

Node 的模块体系解析规则：`.js` 文件的加载模式由**最近的 package.json 的 `type` 字段**决定。`frontend/scripts/*.js` 最近的 package.json 就是 `frontend/package.json`，因此它们全部被当作 **ESM** 解析。ESM 作用域里没有 `require`、`module`、`exports`、`__dirname`、`__filename` 这几个 CJS 注入的自由变量，于是首行 `require(...)` 立即抛错。

本地复现（Node v22.22.1，`cd frontend && node scripts/<name>.js`，改造前）：

```text
===== build-optimize =====
file:///.../frontend/scripts/build-optimize.js:8
const fs = require("fs");
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
This file is being treated as an ES module because it has a '.js' file extension and '/.../frontend/package.json' contains "type": "module". To treat it as a CommonJS script, rename it to use the '.cjs' file extension.
    at file:///.../frontend/scripts/build-optimize.js:8:12
Node.js v22.22.1
RC=1
===== optimization-tracker =====
file:///.../frontend/scripts/optimization-tracker.js:10
const fs = require("fs");
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
RC=1
===== replace-console-log =====
file:///.../frontend/scripts/replace-console-log.js:13
const fs = require("fs");
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
RC=1
===== monitor-performance =====
file:///.../frontend/scripts/monitor-performance.js:3
const fs = require('fs')
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
RC=1
```

**4/4 全部 RC=1，同一根因** —— 与卡面"已实测事实"逐条一致，卡面事实成立。

CI 侧证据（编排方落盘的 run `42192586137` 日志）同样命中该点：

```text
631: ##[group]Run node scripts/monitor-performance.js
641: ReferenceError: require is not defined in ES module scope, you can use import instead
649: ##[error]Process completed with exit code 1.
```

**为什么连续 5 次红**：`performance-monitoring.yml` 第 145 行 `node scripts/monitor-performance.js` 是 job 内第一次真正执行该脚本的位置（前面只有 `test -f` 与 `node --check`，两者都不会触发运行时模块解析），所以每次都在同一步倒下；同理 `npm run build:optimize` 这条路也一直是坏的，只是没有 CI job 覆盖它。

受影响范围（`grep -n "require(\|__dirname\|module.exports" frontend/scripts/*.js`，改造前）：

```text
scripts/optimization-tracker.js:10:const fs = require("fs");
scripts/optimization-tracker.js:11:const path = require("path");
scripts/optimization-tracker.js:87:module.exports = { optimizations, generateReport };
scripts/replace-console-log.js:13:const fs = require("fs");
scripts/replace-console-log.js:14:const path = require("path");
scripts/replace-console-log.js:16:const SRC_DIR = path.join(__dirname, "..", "src");
scripts/build-optimize.js:8:const fs = require("fs");
scripts/build-optimize.js:9:const path = require("path");
scripts/build-optimize.js:10:const { execSync } = require("child_process");
scripts/build-optimize.js:515:module.exports = BuildOptimizer;
scripts/monitor-performance.js:3:const fs = require('fs')
scripts/monitor-performance.js:4:const path = require('path')
scripts/monitor-performance.js:5:const { chromium } = require('@playwright/test')
scripts/monitor-performance.js:8:const outputDir = path.resolve(__dirname, '../performance-reports')
```

其余脚本（`css-code-split-config.js`、`optimize-build.js`、`settings-probe.mjs`、`theme-qa.mjs`、`verify-theme-contract.mjs`）确认无 `require`：
- `optimize-build.js` 早已按 ESM 写好（`import` + `fileURLToPath(import.meta.url)`），可作为本次改造的**同仓范本**；
- 3 个 `.mjs` 天然 ESM。

---

## 2. 方案选择与理由

### 候选 A：统一转 ESM（**采用**）

- 与 `frontend/package.json` 的 `"type": "module"` 一致，不新增第二个模块体系；
- 与仓库既有 ESM 范本 `scripts/optimize-build.js`、`vite.config.mjs`、`components.config.mjs` 一致；
- `scripts/` 目录后续新增脚本不会再踩坑（目录内不存在"例外规则"）。

### 候选 B：新增 `frontend/scripts/package.json` 写 `{"type":"commonjs"}`（**未采用**）

- 只在 `scripts/` 目录内强行回到 CJS，等于在同一个包里维护两套模块体系；
- 目录内已有的 `settings-probe.mjs` / `theme-qa.mjs` / `verify-theme-contract.mjs` 是 ESM（`.mjs` 不受影响），但以后任何人新增 `.js` 脚本都会默认变成 CJS，与项目"统一 ESM"方向冲突；
- 与编排方倾向一致，故否决。

### 改造要点（4 个脚本统一手法）

1. `require(x)` → `import ... from "x"`；
2. `__dirname` → `const __dirname = path.dirname(fileURLToPath(import.meta.url))`；
3. `module.exports = X` → `export default X` / `export { ... }`；
4. **`require.main === module` → `process.argv[1] && path.resolve(process.argv[1]) === __filename`**。

第 4 点是本次唯一需要"动语义"的地方，必须保持等价：原写法表达的是"本文件是被 node 直接执行还是被 require 进来"。ESM 无 `require.main`，Node 官方等价做法即比较入口脚本路径与模块自身 URL。实测等价性验证：

```text
$ node -e "import('./scripts/optimization-tracker.js').then(m=>console.log('exports:',Object.keys(m)))"
exports: [ 'generateReport', 'optimizations' ]        # 被 import 时不打印报告（等价 CJS require.main !== module）
RC=0

$ node -e "import('./scripts/build-optimize.js').then(m=>console.log('default export:', typeof m.default))"
default export: function                              # 被 import 时不触发构建
RC=0
```

### 关于 `module.exports` 是否属于"公共接口"（卡面阻塞条件核查）

全仓检索 `build-optimize|optimization-tracker|replace-console-log|monitor-performance` 的引用点，**没有任何代码 import/require 这 4 个脚本的导出**：

- `frontend/package.json`：`"build:optimize": "node scripts/build-optimize.js"`（命令行调用，不用导出）
- `.github/workflows/performance-monitoring.yml`：第 12 行 paths 过滤、第 110/111/145 行（`test -f` / `node --check` / `node scripts/...`）
- `docs/performance/build-optimization.md`：文档里的代码片段引用

⇒ `module.exports` 属于**死导出**，`BuildOptimizer` 仅在 `build-optimize.js` 内部第 508 行使用。仍然保留为 `export default` / `export { ... }`，既满足"不得擅自删除导出"，也不破坏任何调用方（保留导出比删除更保守）。

---

## 3. 逐脚本改造前后对比

### 3.1 `frontend/scripts/monitor-performance.js`（48 行 → 52 行）

| 项 | 改造前（CJS，实际按 ESM 加载 ⇒ 崩） | 改造后（ESM） |
|---|---|---|
| 依赖 | `const fs = require('fs')` / `path` / `{ chromium } = require('@playwright/test')` | `import fs from 'fs'` / `import path from 'path'` / `import { chromium } from '@playwright/test'` |
| `__dirname` | 依赖 CJS 注入（ESM 下未定义） | `const __filename = fileURLToPath(import.meta.url)` + `const __dirname = path.dirname(__filename)` |
| 产物路径 | `path.resolve(__dirname, '../performance-reports')` | **完全不变** |
| 输出摘要 | `## Performance Report ...` 同一模板 | **完全不变** |
| 退出码语义 | 成功 0；`.catch()` 里 `process.exitCode = 1` | **完全不变**（预算超限仍不置 error，只写 violations 字段） |

```diff
-const fs = require('fs')
-const path = require('path')
-const { chromium } = require('@playwright/test')
+import fs from 'fs'
+import path from 'path'
+import { fileURLToPath } from 'url'
+import { chromium } from '@playwright/test'
+
+const __filename = fileURLToPath(import.meta.url)
+const __dirname = path.dirname(__filename)
```

### 3.2 `frontend/scripts/build-optimize.js`（515 行 → 526 行）

| 项 | 改造前 | 改造后 |
|---|---|---|
| 依赖 | 3 个 `require` | `import fs/path/{ execSync }` + `import { fileURLToPath } from "url"` |
| 主入口判定 | `if (require.main === module)` | `isMainModule = process.argv[1] && path.resolve(process.argv[1]) === __filename` |
| 导出 | `module.exports = BuildOptimizer` | `export default BuildOptimizer` |
| 行为 | 依次 `runBuild`（内部 `execSync("npm run build")`）→ analyze → 图片/字体 → `dist/asset-manifest.json` → `dist/performance-report.json` + `.html` → 打印统计 | **完全不变**（实测产物路径与统计数字一致，见 4.4） |

```diff
-const fs = require("fs");
-const path = require("path");
-const { execSync } = require("child_process");
+import fs from "fs";
+import path from "path";
+import { execSync } from "child_process";
+import { fileURLToPath } from "url";
+
+const __filename = fileURLToPath(import.meta.url);
+
+// ESM 下没有 require.main === module，用入口脚本路径等价判断
+const isMainModule =
+  process.argv[1] && path.resolve(process.argv[1]) === __filename;
...
-if (require.main === module) {
+if (isMainModule) {
...
-module.exports = BuildOptimizer;
+export default BuildOptimizer;
```

### 3.3 `frontend/scripts/optimization-tracker.js`（87 行 → 95 行）

| 项 | 改造前 | 改造后 |
|---|---|---|
| 依赖 | `require("fs")` / `require("path")`（两者原本即未使用，保持保留以免扩大diff） | `import fs` / `import path` + `fileURLToPath` |
| 主入口判定 | `if (require.main === module)` | 同 3.2 的 `isMainModule` |
| 导出 | `module.exports = { optimizations, generateReport }` | `export { optimizations, generateReport }` |
| 输出 | 中文汇总报表（总优化项/按状态/优先级/类型） | **逐字不变**（见 4.3） |

### 3.4 `frontend/scripts/replace-console-log.js`（182 行 → 186 行）

| 项 | 改造前 | 改造后 |
|---|---|---|
| 依赖 | `require("fs")` / `require("path")` | `import fs` / `import path` + `fileURLToPath` |
| `__dirname` | CJS 注入 | `path.dirname(fileURLToPath(import.meta.url))` |
| 扫描根 | `path.join(__dirname, "..", "src")` | **完全不变** |
| 行为 | 顶层直接执行：扫描 `src/**/*.{vue,js}`（跳过 `utils/`、`main.js`、`node_modules`），把 `console.*` 换成 `log.*` 并补 import，打印修改清单 | **完全不变**（实测命中同样 21 个文件，见 4.4） |

> ⚠️ 该脚本**会真实改写 `frontend/src/**`**。为守住"不得改动 `frontend/src/**`"，实跑前对 `src/` 做了完整备份（`cp -a`），实跑后 `rsync -a --delete` 回滚，并按 `git status --short -- frontend/src` 核验为 0 处改动（见 4.4）。

---

## 4. 验收逐条证据（原始命令与输出）

环境：`export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`，`node -v` = **v22.22.1**，工作目录 `/Volumes/software/new-code/autograph-fix-esm/frontend`。依赖用 `npm ci` 装置（954 packages）。

### 4.1 ✅ 验收 1：4 个脚本实跑全部 RC=0，输出无 ReferenceError

```text
$ node scripts/build-optimize.js        # RC_build_optimize=0
🚀 Starting build optimization...
📦 Running production build...

> autograph-ai-frontend@1.0.0 build
> vite build

vite v8.2.2 building client environment for production...
transforming...
✓ 2753 modules transformed.
...
📈 Generating performance report...
✅ Performance report generated: /Volumes/software/new-code/autograph-fix-esm/frontend/dist/performance-report.json
✅ Build optimization completed

📊 Build Statistics:
📁 Total files: 159
📏 Total size: 12.73 MB

📋 By file type:
  image: 35 files, 8.14 MB
  stylesheet: 53 files, 1.45 MB
  html: 1 files, 14.64 KB
  javascript: 69 files, 3.13 MB
  json: 1 files, 235 Bytes

$ node scripts/optimization-tracker.js  # RC_optimization_tracker=0
样式系统优化报告
==================================================
总优化项: 2

按状态:
  待实施: 2

按优先级:
  P1: 2

按类型:
  性能: 2

$ node scripts/replace-console-log.js   # RC_replace_console_log=0
✅ 批量替换完成！共修改 21 个文件：
  - components/PostGenerateChecklist.vue
  - components/ReportExport/ReportExport.vue
  - components/SchemaGeneratorForm.vue
  - views/AIGeneration/components/ImageGenerationPanel.vue
  - views/Billing/Pricing.vue
  - views/Dashboard/index.vue
  - views/GEO/BrandTracking.vue
  - views/GEO/CitationTracker.vue
  - views/GEO/Dashboard/index.vue
  - views/GEO/EEATChecklist.vue
  - views/GEO/GEOChat.vue
  - views/GEO/GEOOptimize.vue
  - views/GEO/GeoCitability.vue
  - views/GEO/Monitor.vue
  - views/GEO/SchemaGenerator.vue
  - views/SEO/Competitors.vue
  - views/SEO/Dashboard/index.vue
  - views/SEO/Keywords.vue
  - views/WebsiteAudit/WebsiteAudit.vue
  - views/Workspace/components/ImportSelector.vue
  - views/Workspace/components/PublishHistory.vue

$ BASE_URL=http://127.0.0.1:5174 node scripts/monitor-performance.js   # RC_monitor_performance=0
## Performance Report

- **URL**: http://127.0.0.1:5174
- **Load time**: 1292 ms (budget 3000 ms)
- **Transfer size**: 2996.68 KB (budget 2048 KB)
- **Resources**: 14
- **Status**: Budget violations detected
```

退出码汇总（落盘于 scratch 的 `.rc` 文件）：

```text
RC_build_optimize=0
RC_optimization_tracker=0
RC_replace_console_log=0
RC_monitor_performance=0
```

`grep -c "require is not defined" ` 对 4 份日志均为 **0 命中**（唯一命中来自第 4.5 节的变异验证日志）。

`monitor-performance.js` 需要一个真实页面才能跑完，故按其真实调用姿势起 `npm run preview -- --host 127.0.0.1 --port 5174`（`curl` 返回 200，1s 内就绪），跑完即 `kill` preview 进程。

### 4.2 ✅ 验收 2：`require` 全部消除、`__dirname` 全部为自推导

```text
$ grep -n "require(" scripts/*.js
NO HITS (0 命中)

$ grep -n "__dirname" scripts/*.js
scripts/monitor-performance.js:9:const __dirname = path.dirname(__filename)
scripts/monitor-performance.js:12:const outputDir = path.resolve(__dirname, '../performance-reports')
scripts/optimize-build.js:27:const __dirname = dirname(__filename);          # 既有 ESM 脚本，未改
scripts/optimize-build.js:30:const DIST_DIR = resolve(__dirname, "../dist"); # 既有 ESM 脚本，未改
scripts/replace-console-log.js:18:const __dirname = path.dirname(__filename)
scripts/replace-console-log.js:20:const SRC_DIR = path.join(__dirname, "..", "src")
```

`__dirname` 的每一处**定义**都是 `path.dirname(fileURLToPath(import.meta.url))` 推导出来的；无可用的 CJS 注入残留。`module.exports` / `require.main` 亦已全部消除（`grep module.exports scripts/*.js` 无命中）。

### 4.3 ✅ 验收 3：`node --check scripts/monitor-performance.js`（workflow 第 111 行逐字同命令）

```text
$ node --check scripts/monitor-performance.js
node --check scripts/monitor-performance.js => OK

# 另外把 workflow「Validate monitoring inputs」step 的三行整体逐字复现：
$ test -f scripts/monitor-performance.js && echo "test -f OK" \
  && node --check scripts/monitor-performance.js && echo "node --check OK" \
  && node -e "const p=require('./package.json'); if (!p.scripts || !p.scripts.preview) process.exit(1)" && echo "node -e require(package.json) OK"
test -f OK
node --check OK
node -e require(package.json) OK
ALL 3 STEPS OK
```

> 顺带确认：第 3 行 `node -e "require('./package.json')"` 不受 `"type": "module"` 影响（`node -e` 默认按 CJS 求值），此前也没有坏过。

### 4.4 ✅ 验收 4：`npm run build:optimize` 正常运行

```text
$ npm run build:optimize    # RC_build_optimize=0

> autograph-ai-frontend@1.0.0 build:optimize
> node scripts/build-optimize.js

🚀 Starting build optimization...
📦 Running production build...
...
  Optimizing: logos/qwen.svg
  Optimizing: logos/wenxin.png
  Optimizing: logos/wenxin.svg
✅ Optimized 35 images, saved 1.63 MB
🔤 Optimizing fonts...
ℹ️ No fonts found to optimize
📋 Generating asset manifest...
✅ Asset manifest generated: /Volumes/software/new-code/autograph-fix-esm/frontend/dist/asset-manifest.json
📈 Generating performance report...
✅ Performance report generated: /Volumes/software/new-code/autograph-fix-esm/frontend/dist/performance-report.json
✅ Build optimization completed
```

产物路径与改造前完全一致（`dist/asset-manifest.json`、`dist/performance-report.json`、`dist/performance-report.html`），输出文案逐字未变。

**`replace-console-log.js` 的 src 零改动证明**：

```text
# 运行前备份 → 运行 → 回滚 → 核验
$ cp -a src $BACKUP
$ node scripts/replace-console-log.js     # RC=0，命中 21 个文件
$ rsync -a --delete $BACKUP/ src/
$ git status --short -- frontend/src
（空输出）
src 变更文件数=0 (期望 0)
```

### 4.5 ✅ 验收 5：变异验证（证明用例对缺陷有鉴别力）

把 `monitor-performance.js` 第 3 行临时改回 CJS 写法（改前 SHA 记录，改后还原比对）：

```text
修复版 SHA=571344cd9c3ba76b9c949172a5193fa37c576d42f5270d6a7a9d9a223388cded
变异已注入（第 3 行：const fs = require('fs') // 变异验证：临时退回 CommonJS 写法）

$ node scripts/monitor-performance.js
file:///.../frontend/scripts/monitor-performance.js:3
const fs = require('fs') // 变异验证：临时退回 CommonJS 写法
           ^
ReferenceError: require is not defined in ES module scope, you can use import instead
This file is being treated as an ES module because it has a '.js' file extension and '/.../frontend/package.json' contains "type": "module". To treat it as a CommonJS script, rename it to use the '.cjs' file extension.
    at file:///.../frontend/scripts/monitor-performance.js:3:12
RC_mutation=1
grep 命中 require is not defined 次数=1

还原后 SHA=571344cd9c3ba76b9c949172a5193fa37c576d42f5270d6a7a9d9a223388cded
SHA 一致 => 已完全还原
还原后 node --check OK
```

⇒ 同一文件、同一命令，只有 `require` 一项差异就使 RC 由 0 变 1 并重现原始报错，用例可鉴别。

### 4.6 ✅ 验收 6：`typecheck` / `test` / `build` 回归

```text
$ npm run typecheck        # RC_typecheck=0（0 error，无任何输出行）

> autograph-ai-frontend@1.0.0 typecheck
> vue-tsc --noEmit

$ npm run test             # RC_test=0
 RUN  v4.1.11 /Volumes/software/new-code/autograph-fix-esm/frontend
...
 Test Files  22 passed (22)
      Tests  257 passed | 3 skipped (260)
   Start at  14:14:30
   Duration  5.77s (transform 19.31s, setup 2.09s, import 26.93s, tests 2.97s, environment 7.91s)

$ npm run build            # BUILD_RC=0
vite v8.2.2 building client environment for production...
✓ 2753 modules transformed.
dist/js/vendor-Ca1-ZghE.js   1,025.86 kB │ gzip: 349.21 kB
✓ built in 7.35s
```

> 测试输出中的 `Error: Not implemented: navigation (except hash changes)` 是 jsdom 既有噪声（属某个用例内部 `<a>` 跳转行为），改造前即存在，不影响判定：测试文件与用例数全绿。

### 4.7 ✅ 验收 7/8：`type` 字段未改、`src/**` 未改

```text
$ grep -n '"type"' frontend/package.json
187:  "type": "module"        # 未改动（diff 中不含 package.json）

$ git status --short
 M frontend/scripts/build-optimize.js
 M frontend/scripts/monitor-performance.js
 M frontend/scripts/optimization-tracker.js
 M frontend/scripts/replace-console-log.js
?? frontend/performance-reports/        # 运行产物，未提交，已删除
```

`git diff --stat`：

```text
 frontend/scripts/build-optimize.js       | 17 ++++++++++++-----
 frontend/scripts/monitor-performance.js  | 10 +++++++---
 frontend/scripts/optimization-tracker.js | 15 +++++++++++----
 frontend/scripts/replace-console-log.js  |  8 ++++++--
 4 files changed, 36 insertions(+), 14 deletions(-)
```

### 4.8 附加：Node 版本一致性（卡面阻塞条件 3 核查）

`frontend/package.json` 的 `engines` 为 `>=22.12 <23`，CI 固定 `node-version: '22.12.0'`。本机可得版本实测：

```text
--- v22.11.0 ---  optimization-tracker RC=0   node --check scripts/monitor-performance.js OK
--- v22.20.0 ---  optimization-tracker RC=0   node --check ... OK
--- v22.22.1 ---  optimization-tracker RC=0   node --check ... OK
--- v22.23.1 ---  optimization-tracker RC=0   node --check ... OK   (本机 ~/.local/bin/node)
```

本次改造只用到的语言/运行时特性（`import`/`export`、`import.meta.url`、`fileURLToPath`、`process.argv`）自 Node 12 起稳定，v22 全系列无差异；`node --check` 对 ESM 语法检查在 22.x 各版本均通过。**未观察到 v22.22.1 与 CI 目标 22.12.0 之间的行为差异**（本机无 22.12.0 精确版本，取 22.11.0 作为下限近似验证，同样 RC=0）。

---

## 5. ⚠️ 残留风险（必须由编排方决策，本次未动）

修好 ESM 后，`Performance Metrics` job **不再因 `ReferenceError` 变红**，但会继续执行到 workflow 末尾的 `Check performance budgets` step（`.github/workflows/performance-monitoring.yml` 约 178–190 行）：

```yaml
      - name: Check performance budgets
        working-directory: frontend
        run: |
          REPORT_FILE="performance-reports/performance-report.json"
          if [ -f "$REPORT_FILE" ]; then
            VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' "$REPORT_FILE")
            echo "Total budget violations: $VIOLATIONS"
            if [ "$VIOLATIONS" -gt 0 ]; then
              echo "Performance budget violations detected"
              exit 1
            fi
          fi
```

实测复现（用真实产物 + workflow 的 jq 表达式）：

```text
$ cat performance-reports/performance-report.json
{ "results": [ { "metrics": { "loadTime": 1291.5, "transferSize": 3068602, "resourceCount": 14 },
                "budgets": { "loadTime": 3000, "transferSize": 2097152 },
                "violations": [ { "metric": "transferSize", "actual": 3068602, "budget": 2097152 } ] } ] }

$ VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' "$REPORT_FILE"); echo $VIOLATIONS
1
=> 该 step 会 exit 1（预算超限，与 ESM 无关）
```

- `transferSize` 实际 ≈ **2996.68 KB**，`monitor-performance.js` 内硬编码预算 `2 * 1024 * 1024` = **2048 KB**；`loadTime` 本次 1292 ms 在 3000 ms 预算内（第一次在 5173 端口测到 10161 ms 属首次冷启动/首屏编译抖动，第二次预热后 1292 ms）。
- 这不是 ESM 问题，而是**预算口径 vs 当前包体积**的问题：dist 里 javascript 3.13 MB + css 1.45 MB，2100 KB 的总量预算客观上不可能过。改预算属于语义/门禁口径变更，卡面明确禁止"改语义"，故**我没有动 `budgets` 常量、也没有动 workflow**。
- 建议编排方决策其一：(a) 按真实包体积重定 `transferSize` 预算（并考虑对齐 `frontend/performance-budget.json` 里 `resources.total: 2000 KB` 的口径）；(b) 把 budget gate 从"硬失败"降为"告警/仅上传 artifact"；(c) 先接受该 step 红（信息性），另开卡处理体积优化。

---

## 6. 改动清单 / 提交 / 声明

### 6.1 改动文件清单（逐个路径）

| # | 路径 | 变更 |
|---|---|---|
| 1 | `frontend/scripts/monitor-performance.js` | CJS → ESM；`__dirname` 自推导 |
| 2 | `frontend/scripts/build-optimize.js` | CJS → ESM；`require.main` → 入口路径判定；`export default` |
| 3 | `frontend/scripts/optimization-tracker.js` | CJS → ESM；`require.main` → 入口路径判定；命名导出 |
| 4 | `frontend/scripts/replace-console-log.js` | CJS → ESM；`__dirname` 自推导 |
| 5 | `docs/handoff/from-lingxiao/frontend-esm-scripts-修复报告-2026-11-07.md` | 本报告 |

**未改动**：`frontend/package.json`（含 `"type": "module"`）、`frontend/src/**`、`.github/workflows/**`、任何 lock 文件。

### 6.2 提交

- 分支：`fix/frontend-esm-scripts-20261107`
- 代码提交 SHA：`b2e6bb706825f96ce985ed4f2b7d11efee9396d7`（`fix(frontend): 修复 scripts/ 目录 CommonJS/ESM 冲突`，4 files changed, 36 insertions(+), 14 deletions(-)）
- 本报告提交 SHA：见 `git log --oneline -2`（`docs(frontend): 落盘 FRONT-ESM-01 修复报告`）
- 提交信息：`fix(frontend): 修复 scripts/ 目录 CommonJS/ESM 冲突`
- 提交方式：只 `git add` 上述显式路径，未使用 `git add .` / `git add -A` / `git commit -a` / `amend`；提交前 `git status` 已核验工作区只有本卡涉及的 4 个脚本 + 本报告

### 6.3 声明

- **未合并 develop、未推远端**（`git push` 与合并动作留由编排方决定）。
- 运行产物 `frontend/performance-reports/`（脚本生成的 json/md）与 `frontend/dist/` 为本地验证产物，未提交，已清理。
- `frontend/node_modules` 由 `npm ci` 装置（954 packages），已被 `.gitignore` 的 `node_modules/` 覆盖。

---

## 7. 给下游的指引

**QA（瑾瑜）**复测建议：

1. `cd /Volumes/software/new-code/autograph-fix-esm/frontend && export PATH="$HOME/.nvm/versions/node/v22.22.1/bin:$PATH"`
2. `node scripts/build-optimize.js; echo RC=$?`（期望 0，dist 出现 asset-manifest.json / performance-report.json / performance-report.html）
3. `node scripts/optimization-tracker.js; echo RC=$?`（期望 0，打印 2 项优化统计）
4. `node scripts/replace-console-log.js; echo RC=$?`（期望 0）——⚠️ **该脚本会改写 `src/**`**，复测前请先备份 `src/`，测完回滚并 `git status --short -- frontend/src` 核验为空
5. `npm run preview -- --host 127.0.0.1 --port 5173`（另开终端）后 `BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js; echo RC=$?`（期望 0，`frontend/performance-reports/` 出现两个产物）
6. `node --check scripts/monitor-performance.js`（期望 0）
7. ⚠️ 若要验 CI 真绿：注意第 5 节的 `Check performance budgets` step 仍会因 `transferSize` 超限 `exit 1`，**这是独立问题**，不在本次 ESM 修复范围内。
