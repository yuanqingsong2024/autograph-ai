# PERF-PURGE-IMG-01 · 清理 `frontend/public/` 未引用大图 — 修复报告

- **日期**：2026-11-07（本机 2026-11-08 00:xx 完成）
- **看板卡**：`t_5ed0c79e`（PERF-PURGE-IMG-01）
- **分支**：`feat/perf-purge-unused-img-20261107`
- **工作区**：`/Volumes/software/new-code/autograph-purge-img`（唯一改动区，未碰其它 worktree）
- **起点**：`8384cca37cbd4fd561b5b401031a87eae738d249`（= develop tip）
- **Node**：v22.23.1（`/Users/yuanqingsong/.local/bin/node`）

---

## 零、结论摘要（先看这里）

| 项 | 结果 |
|---|---|
| 候选 7 个 | **6 个可删（运行时零引用）** / **1 个不可删** |
| 不可删的那一个 | **`logo.png`（811,027 B）** —— `frontend/src/layout/components/Navbar.vue:23` 运行时 `<img src="/logo.png">`，且构建产物 `dist/js/Layout-*.js` 中真实存在该字符串 |
| 实际删除 | 6 个文件，**回收 4,724,579 B（4.51 MiB）** |
| 卡面预期回收 | 5,535,506 B —— **未达成，差额 811,027 B 就是 `logo.png`**；卡面明确要求「不得为了凑回收量而删活资源」，故保留 |
| 卡面字节合计勘误 | 卡面 7 项逐项字节数与实测**完全一致**，但合计应为 **5,535,606 B**（卡面写 5,535,506 B，差 100 B，属加总笔误；本文一律用实测值） |
| `dist/` 影响 | **11,358,524 B → 6,633,945 B（−4,724,579 B，与删除量逐字节相等）** |
| 首屏传输量 | **删除前后均为 753,975 B**（image 桶均 153,942 B）—— 零变化，符合预期（被删文件本就不在登录页资源集内） |
| 构建 / 类型 / 单测 | `npm run build` RC=0；`typecheck` RC=0；`vitest` **257 passed / 3 skipped**（= 基线） |
| 变异验证 | 放回 `logo3.png` 重建 ⇒ `dist` **6,633,945 → 7,895,861**（+1,261,916，精确等于该文件字节数）⇒ 删除项确实参与构建产物；已还原 |
| CI | 见 §八 |

---

## 一、候选清单复现（自己实测，未采信卡面数值）

命令：
```
$ cd /Volumes/software/new-code/autograph-purge-img/frontend/public && ls -l
```
原始输出（节选，`/bin/ls` 字节列为精确值）：
```
-rw-r--r--@  1 yuanqingsong  staff    721235 Nov  7 23:18 app-logo.png
-rw-r--r--@  1 yuanqingsong  staff   1046264 Nov  7 23:18 Gemini_Generaten.png
-rw-r--r--@  1 yuanqingsong  staff    753962 Nov  7 23:18 login-bg-ai-tech.png
-rw-r--r--@  1 yuanqingsong  staff    466980 Nov  7 23:18 login-bg-light.png
-rw-r--r--@  1 yuanqingsong  staff    811027 Nov  7 23:18 logo.png
-rw-r--r--@  1 yuanqingsong  staff   1261916 Nov  7 23:18 logo3.png
-rw-r--r--@  1 yuanqingsong  staff    474222 Nov  7 23:18 logo4.png
```

| 文件 | 卡面字节 | 实测字节 | 一致 |
|---|---|---|---|
| `logo3.png` | 1,261,916 | 1,261,916 | ✅ |
| `Gemini_Generaten.png` | 1,046,264 | 1,046,264 | ✅ |
| `logo.png` | 811,027 | 811,027 | ✅ |
| `login-bg-ai-tech.png` | 753,962 | 753,962 | ✅ |
| `app-logo.png` | 721,235 | 721,235 | ✅ |
| `logo4.png` | 474,222 | 474,222 | ✅ |
| `login-bg-light.png` | 466,980 | 466,980 | ✅ |
| **合计** | 卡面 5,535,506 | **实测 5,535,606** | ⚠️ 加总差 100 B |

sha256（取证留痕）：
```
ed1ded225d1eae27784adc3b546eecbc94f6fca127eeda2beacfc326beef752a  public/logo3.png
557f550f7a66314fdd0e35d494663ea1814f328e19085f2b86f4ae79c35f2d3e  public/Gemini_Generaten.png
ac3b86afc1ce981b502bbd3876d8fe08a6b0f81e7219bb92e81d4bbfe50eec0f  public/logo.png
1831c5e5cf5c698072e10e5ada34cf1aa5494f931c72ebc90038e139adcb2bd7  public/login-bg-ai-tech.png
d1e4effb3342003ce391ea976211bd5ffcca29460aafb455db4bd334c91d627d  public/app-logo.png
8c7707f86ccccf6ad8f7196c79dab79ebe0eef202d7083cc4db7c4d976571a21  public/logo4.png
2bc04c007a100e79b27408957802c61fdf78af51a0371fba3243fa7ec72d9e56  public/login-bg-light.png
```

---

## 二、引用取证（逐个文件 · 命令 + 原始输出 + 结论）

### 2.1 全仓字面量检索

命令（对 7 个候选逐个执行，覆盖 `frontend/src/**`、`frontend/index.html`、`frontend/public/**`、样式、`scripts/`、`e2e/`、`backend/`、`docs/`、根级脚本；排除 `node_modules` / `.git` / `dist`）：

```
$ grep -rn --binary-files=without-match -F "<name>" . \
    --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist --exclude-dir=coverage
```

原始输出（已剔除「命中文件自身路径」这类噪声行）：

```
########## logo3.png ##########
(no match)

########## Gemini_Generaten.png ##########
./docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md:178: …`Gemini_Generaten.png` 1,046,264 B…

########## logo.png ##########
./autograph-content-sdk/tests/test_geo_enhancement.py:286:                "logo": "https://example.com/logo.png",
./autograph-content-sdk/tests/test_geo_enhancement.py:291:        assert schema["publisher"]["logo"]["url"] == "https://example.com/logo.png"
./autograph-content-sdk/examples/geo_enhancement_demo.py:461:        <img src="logo.png" />
./frontend/vite.config.mjs:107:    //         src: 'logo.png',            <-- 注释（VitePWA 已禁用）
./frontend/src/layout/components/Navbar.vue:23:          <img src="/logo.png" alt="Logo" class="logo-image" />   <== 运行时引用
./docs/PROJECT_OPTIMIZATION_SUMMARY.md:52:- logo.png: 3.59 MB → 1.02 MB (-71.6%)
./docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md:178: …（文档提及）
./docs/architecture/system-design.md:128:│   └── app-logo.png
./docs/geo-enhancement/GEO功能增强开发任务文档_v1.0.md:542: publisher={… "logo": "https://example.com/logo.png" }
./scripts/optimize_images.py:81:        frontend_dir / "public/logo.png",

########## login-bg-ai-tech.png ##########
./docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md:178: …`login-bg-ai-tech.png` 753,962 B…

########## app-logo.png ##########
./docs/PROJECT_OPTIMIZATION_SUMMARY.md:53:- app-logo.png: 3.04 MB → 1.43 MB (-53.0%)
./docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md:178: …`app-logo.png` 721,235 B…
./docs/architecture/system-design.md:128:│   └── app-logo.png
./scripts/optimize_images.py:75:（本次新增的说明注释）

########## logo4.png ##########
(no match)

########## login-bg-light.png ##########
./docs/handoff/from-lingxiao/performance-budget-裁决-2026-11-07.md:178: …`login-bg-light.png` 466,980 B…
```

### 2.2 「文档提及」vs「运行时引用」的判定

| 命中种类 | 出现在哪里 | 是否运行时可达 | 判定 |
|---|---|---|---|
| `Navbar.vue:23` `<img src="/logo.png">` | `frontend/src/layout/components/` | **是**（`router` 根路由 `component: Layout` → `Layout.vue:23 <Navbar />`） | **运行时引用 ⇒ 保留** |
| `docs/*.md`（4 处提及 4 张图） | `docs/` | 否，纯文档描述 | 文档提及，不构成保留理由 |
| `autograph-content-sdk/tests|examples` 里的 `logo.png` | SDK 示例/断言里的 `https://example.com/logo.png` 与 HTML demo | 否，是**外部示例 URL/示例 HTML**，不指向本站 `public/` | 无关 |
| `frontend/vite.config.mjs:107` | `VitePWA({… icons: [{ src: 'logo.png' }] })` | **否 —— 整段被注释且插件未启用**（该文件 67–113 行全为注释；`plugins` 数组里没有 `VitePWA`） | 非运行时 |
| `scripts/optimize_images.py` | 手动运维脚本（**不在** `npm run build`、**不在** CI、**不在** deploy 链路） | 否；且脚本对不存在文件是 `continue` 跳过 | 非运行时（已顺手清理陈旧条目，见 §三.2） |
| `frontend/.mimosa/hook-state/**.source` | 工具 hook 快照 | 否 —— 详见 §2.3 | 非运行时 |

### 2.3 动态引用专项排查（卡面要求逐项显式排查）

| 动态引用机制 | 排查命令 | 结果 |
|---|---|---|
| `import.meta.glob` | `grep -rn "import.meta.glob" frontend/src` | **0 处**（glob 不存在 ⇒ 不存在「按目录批量引入 public 图片」） |
| `new URL('...', import.meta.url)` | `grep -rn "new URL(" frontend/src` | 8 处，全部是 `new URL(url)` / `new URL(window.location.href)` 等**业务 URL 解析**（validators.ts:23、browser.ts:106、ConfigForm.vue:294、ImageDisplay.vue:277、GEOSiteAudit.vue:549、TechnicalSEO.vue:477、WebsiteAudit.vue:534,689）——**无一处**用于静态资源定位 |
| 字符串拼接 / 模板串 | `grep -rn '\`/\$\{' frontend/src` + `grep -rn "logo[0-9]?"` 全量 | 未发现 `/` + 变量 拼出候选文件名的写法；`platformLogos.ts` 是**静态字面量**数组（`'/logos/*.svg'`），与本卡候选无关 |
| `public/assets/` 目录内引用 | `grep -rn "['\"\(]/(logos|assets)/" frontend/src frontend/index.html` | 只命中 `platformLogos.ts` 的 8 条 `/logos/*.svg`（`.svg`，非本卡候选） |
| `manifest.json` / PWA | 读 `frontend/public/manifest.json` | `"icons": []` —— **空数组**，不引用任何 PNG |
| PWA 插件 | `vite.config.mjs` | `VitePWA` 整段注释、未启用；注释里的 `icons[].src: 'logo.png'` 不生效 |
| favicon | `frontend/index.html:6` | `<link rel="icon" … href="/vite.svg" />` —— 指向 `vite.svg`，与 7 个候选**全部无关** |
| 构建期按文件名扫描 | `grep -rn "readdir\|glob" frontend/scripts` | 4 个脚本有 `readdirSync`，但均扫描**构建产物/源码目录**（`build-optimize.js` 扫 `dist`、`optimize-build.js` 扫 `dist`、`replace-console-log.js` 扫 `src`、`verify-theme-contract.mjs` 扫指定目录），**没有**按名字扫描 `public/` 图床 |
| electron-builder `build.icon` | 见下 | 见下 |

**`app-logo.png` 的「疑似构建期引用」专门交代**（卡面阻塞条款要求排查）：

- 唯一一处把 `app-logo.png` 当构建输入的地方，出现在 `frontend/.mimosa/hook-state/**/*.source` 里，内容是一份带 `"build": { "icon": "public/app-logo.png" }` 的 **package.json 快照**。
- 实证这份快照**不是活的构建输入**：
  ```
  $ node -e "const p=require('./package.json'); console.log('main:',p.main||'(none)'); console.log('build:',p.build||'(none)'); console.log(Object.keys(p.devDependencies||{}).filter(k=>/electron/.test(k)))"
  main: (none)
  build: (none)
  []
  $ ls -d electron   → no electron/ dir
  $ grep -c electron package.json → 0
  ```
  ⇒ 活仓库的 `frontend/package.json` **既无 `main`、也无 electron-builder 的 `build` 段、也无 electron 依赖**，目录里没有 `electron/`。`.mimosa/` 是某工具记录的**历史基线快照**（178 个已被 git 跟踪的工具态文件），不参与 `vite build`。
- 结论：`app-logo.png` **无活的构建期消费者**，可删；同时把 `scripts/optimize_images.py` 里对它的陈旧条目清掉，避免留悬空引用。

### 2.4 逐文件结论表

| 文件 | 字节 | 运行时引用 | 结论 | 依据 |
|---|---|---|---|---|
| `logo3.png` | 1,261,916 | 无 | **可删** | 全仓零命中 |
| `Gemini_Generaten.png` | 1,046,264 | 无 | **可删** | 仅 1 处 docs 提及 |
| `logo.png` | 811,027 | **有** | **不可删（保留）** | `Navbar.vue:23`；且 `dist/js/Layout-ybxLG5Kh.js` 内含 `"/logo.png"` |
| `login-bg-ai-tech.png` | 753,962 | 无 | **可删** | 仅 1 处 docs 提及（登录页实际用 `login-bg.webp/png`） |
| `app-logo.png` | 721,235 | 无 | **可删** | docs 提及 + 死工具快照；无 electron/构建消费者 |
| `logo4.png` | 474,222 | 无 | **可删** | 全仓零命中 |
| `login-bg-light.png` | 466,980 | 无 | **可删** | 仅 1 处 docs 提及 |

**保留 `logo.png` 的运行时证据链**（三条独立证据）：

1. 源码：`frontend/src/layout/components/Navbar.vue:23` → `<img src="/logo.png" alt="Logo" class="logo-image" />`
2. 可达性：`frontend/src/router/index.ts:87` `component: Layout`（根路由 `/` → `/dashboard` 重定向）→ `frontend/src/layout/Layout.vue:23` `<Navbar />`
3. 构建产物：`$ grep -o '"/logo.png"' dist/js/*.js` ⇒ `dist/js/Layout-ybxLG5Kh.js:"/logo.png"`（1 处）——**已进入出厂 JS**，删文件必 404

---

## 三、删除方式与清单

### 3.1 方式选择：直接 `git rm`（而非移入 `frontend/_unused-assets/`）

**理由**：
1. 6 个文件**全仓零运行时引用**，且其中 4 个连文档都只是「历史上提到过」，没有任何再启用计划；
2. git 历史完整保留可恢复性（删除 commit 即恢复入口），另建 `_unused-assets/` 等于把 4.5 MB 死重量长期留在工作树里，反而给后来者留了「再加回去」的诱因；
3. `public/` 是 Vite 的**原样拷贝**目录，`git rm` 后天然不会进入 `dist/`（§四已实测证明），无需额外 exclude 配置——少一处配置就少一处漂移。

### 3.2 附带的一处必要清理

`scripts/optimize_images.py` 原第 79–80 行把 `public/logo.png`、`public/app-logo.png` 列为待优化图；`app-logo.png` 删除后该条目成悬空引用。已从列表移除并加一行说明注释（防止后人误加回）。此脚本**不在** `npm run build` / CI / deploy 任何链路内，属手动运维工具。

### 3.3 删除清单与回收量

```
$ git rm frontend/public/logo3.png frontend/public/Gemini_Generaten.png \
         frontend/public/login-bg-ai-tech.png frontend/public/app-logo.png \
         frontend/public/logo4.png frontend/public/login-bg-light.png
```

| 删除文件 | 字节 |
|---|---|
| `frontend/public/logo3.png` | 1,261,916 |
| `frontend/public/Gemini_Generaten.png` | 1,046,264 |
| `frontend/public/login-bg-ai-tech.png` | 753,962 |
| `frontend/public/app-logo.png` | 721,235 |
| `frontend/public/logo4.png` | 474,222 |
| `frontend/public/login-bg-light.png` | 466,980 |
| **回收总量** | **4,724,579 B（4.51 MiB）** |

**保留**：`frontend/public/logo.png` 811,027 B（运行时引用，见 §2.4）。

向 `frontend/public/` 根目录唯一新增/修改的**非删除**动作：无。目录内其它 11 个文件（`Autograph.ai.{png,webp}`、`login-bg.{png,webp,svg}`、`logo.svg`、`logo-mini.svg`、`logo2.{png,webp}`、`manifest.json`）与 `fonts/`、`logos/`、`assets/` 均未改动。

---

## 四、`dist/` 产物验证

`public/` 会被 Vite 原样拷进 `dist/`，因此「文件在不在 `dist/`」可逐字节核对。

### 4.1 删除前（基线）

```
$ cd frontend && rm -rf node_modules/.vite dist && npm run build   → BUILD_RC=0
$ find dist -type f -print0 | xargs -0 stat -f%z | awk '{s+=$1} END {print s}'
11358524
$ for f in logo3.png …; do [ -f dist/$f ] && echo "IN-DIST $f $(stat -f%z dist/$f)"; done
IN-DIST  logo3.png  1261916
IN-DIST  Gemini_Generaten.png  1046264
IN-DIST  logo.png  811027
IN-DIST  login-bg-ai-tech.png  753962
IN-DIST  app-logo.png  721235
IN-DIST  logo4.png  474222
IN-DIST  login-bg-light.png  466980
```

### 4.2 删除后

```
$ cd frontend && rm -rf node_modules/.vite dist && npm run build   → BUILD_RC=0 (✓ built in 7.22s)
$ find dist -type f -print0 | xargs -0 stat -f%z | awk '{s+=$1} END {print s}'
6633945
$ for f in logo3.png Gemini_Generaten.png login-bg-ai-tech.png app-logo.png logo4.png login-bg-light.png; do
    [ -f dist/$f ] && echo "STILL-PRESENT $f" || echo "ABSENT        $f"; done
ABSENT         logo3.png
ABSENT         Gemini_Generaten.png
ABSENT         login-bg-ai-tech.png
ABSENT         app-logo.png
ABSENT         logo4.png
ABSENT         login-bg-light.png
$ ls dist/logo.png
-rw-r--r--@ 1 yuanqingsong  staff  811027 Nov  8 00:00 dist/logo.png      <-- 保留下来的仍在
```

**`dist/` 总字节差**：`11,358,524 − 6,633,945 = 4,724,579 B`，**与 §3.3 删除量逐字节相等**（无任何其它产物被波及）。

### 4.3 预览服务器上的实际可达性（`vite preview` @ 127.0.0.1:5223）

⚠️ 端口说明：**5173 被兄弟卡 `autograph-bundle02` 的 preview 占用**（`lsof` 证实 `PID 60436 … autograph-bundle02/frontend/… vite preview --port 5173`），为免测到别人产物，本卡一律用独立端口 **5223**（`--strictPort`）。

```
$ for f in logo3.png Gemini_Generaten.png login-bg-ai-tech.png app-logo.png logo4.png login-bg-light.png logo.png; do
    curl -s -o /dev/null -w "$f status=%{http_code} type=%{content_type} size=%{size_download}\n" http://127.0.0.1:5223/$f; done
logo3.png               status=200 type=text/html  size=15399     <-- SPA fallback（= index.html 大小）
Gemini_Generaten.png    status=200 type=text/html  size=15399
login-bg-ai-tech.png    status=200 type=text/html  size=15399
app-logo.png            status=200 type=text/html  size=15399
logo4.png               status=200 type=text/html  size=15399
login-bg-light.png      status=200 type=text/html  size=15399
logo.png                status=200 type=image/png  size=811027    <-- 仍在，正确 MIME
```
说明：被删文件已**不再作为 PNG 提供**；返回的是 `vite preview` 的 SPA 兜底 `index.html`（15,399 B = `dist/index.html` 大小），不是图片。这是一段**历史遗留行为**（见 §七.2），不是本卡引入。

---

## 五、回归

### 5.1 构建 / 类型 / 单测

| 项 | 命令 | RC | 结果 |
|---|---|---|---|
| 构建 | `rm -rf node_modules/.vite dist && npm run build` | **0** | `✓ built in 7.22s` |
| 类型 | `npm run typecheck`（`vue-tsc --noEmit`） | **0** | 0 error |
| 单测 | `npx vitest run` | **0** | **22 files / 257 passed | 3 skipped (260)** = 基线，无新增失败 |

> 注：vitest 的 stderr 里有一条 `Error: Not implemented: navigation (except hash changes)`（jsdom 对 `location.href=` 的既有噪音），属**存量**输出，RC=0、不影响用例数。

### 5.2 首屏传输量 / 分桶（preview + monitor）

```
$ BASE_URL=http://127.0.0.1:5223 node scripts/monitor-performance.js   → MONITOR_RC=0
- Load time: 91 ms (budget 3000 ms)
- Transfer size: 736.30 KB (hard 2048 KB, warn 1904 KB)
- Breakdown (B): js 444389 / css 155644 / image 153942 / font 0 / other 0
- Resources: 13
- Status: Within budgets
```

与删除前逐桶对比（同一端口、同一 dist 结构，Playwright 实数 `performance.getEntriesByType('resource')` 求和）：

| 指标 | 删除前 | 删除后 | 差 |
|---|---|---|---|
| transferTotal | 753,975 B | **753,975 B** | **0** |
| js | 444,389 B | 444,389 B | 0 |
| css | 155,644 B | 155,644 B | 0 |
| image | 153,942 B | **153,942 B** | **0** |
| font | 0 | 0 | 0 |
| 资源条数 | 13 | 13 | 0 |

**为什么「零变化」是正确的**：被删的 6 个文件**从未出现在登录页资源集**中（登录页只吃 `logo2.webp`、`login-bg.webp`、`Autograph.ai.webp` + js/css）。所以本次回收的是**仓库体积 / 部署包体积 / 磁盘与 CDN 存量**，不是首屏传输量；首屏预算（2,097,152 B）本就已由 PERF-IMG-01 压到 753,975 B。**若首屏数字发生变化，反而说明删错了东西。**

### 5.3 登录页 + 资源实际加载（Playwright 实跑）

探针脚本：`workspace/t_5ed0c79e/probe-login.mjs`（真 Chromium headless，监听 `response` / `requestfailed` + 读 `performance` 资源条目 + 读 DOM `img/link`）。

| 检查项 | 删除前 | 删除后 |
|---|---|---|
| `/login` HTTP | 200 | 200 |
| 页面标题 / `#app` 挂载 | 正常 / `true` | 正常 / `true` |
| 登录 logo `/logo2.webp` | 200 `image/webp` 51,542 B，`naturalWidth=1200×386` | 同样 200，尺寸一致 |
| 品牌标 `/Autograph.ai.webp` | 200 `image/webp` 16,004 B，`512×512` | 同样 200，尺寸一致 |
| 背景图 `/login-bg.webp` | 200（transferSize 85,796） | 200（85,796） |
| `manifest.json` | 200 `application/json` 235 B | **200 `application/json` 235 B** |
| 4xx/5xx 响应 | `[]` | **`[]`** |
| 失败请求 `requestfailed` | `[]` | **`[]`** |

favicon 单独说明（**存量问题，非本卡引入**）：`frontend/index.html:6` 指向 `/vite.svg`，而 `vite.svg` **在 `frontend/public/` 里不存在**（`git ls-tree -r HEAD --name-only frontend/public` 无该文件），`vite preview` 由 SPA 兜底返回 `index.html`：
```
vite.svg            status=200 type=text/html  bytes=15399   <-- 200 但内容是 index.html，不是图标
apple-touch-icon.png status=200 type=text/html  bytes=15399   <-- 同上（index.html:36 引用）
```
⇒ 站点 favicon 目前**实际是坏的**（浏览器拿到 HTML 当图标）。**HEAD 就没有这些文件**，与本次删除无关，且修复需要新增图标资产（属设计/产品决定，见 §七.2）。

---

## 六、变异验证（证明「删的确实是会进产物的东西」）

**手法**：把 `logo3.png` 放回 `frontend/public/` ⇒ 重建 ⇒ 看 `dist` 是否按该文件字节数变大 ⇒ 再删回去、重建回归终态。

```
# 1) 放回（worktree 复原）
$ git restore --source=HEAD -- frontend/public/logo3.png
# 2) 重建
$ cd frontend && rm -rf node_modules/.vite dist && npm run build
MUTATION_BUILD_RC=0
MUTATION_DIST_TOTAL=7895861
MUTATION_LOGO3_SIZE=1261916
# 3) 再删回并重建终态
FINAL_BUILD_RC=0
FINAL_DIST_TOTAL=6633945
logo3_in_dist=ABSENT
```

| 状态 | `dist` 总字节 |
|---|---|
| 基线（7 个候选都在） | 11,358,524 |
| 删除后（终态） | **6,633,945** |
| 变异（放回 `logo3.png`） | **7,895,861** |

**判定**：
- `7,895,861 − 6,633,945 = 1,261,916` **精确等于** `logo3.png` 字节数 ⇒ 该文件的去留 **1:1 反映在构建产物上**，删除项确属「会进 `dist/` 的死重量」，不是删了个不相干的文件。
- 变异态 `build` 仍 RC=0 ⇒ 也是「构建能过但产物变大」，满足卡面任一分支。
- 终态已还原：`dist=6,633,945`、`dist/logo3.png` 不存在、worktree 无残留 `logo3.png`（`git status` 已核对）。

---

## 七、已知偏差与残留风险

### 7.1 偏差 1：回收量 4,724,579 B，未达卡面 5,535,506 B（差 811,027 B）

- **原因**：候选清单里的 `logo.png` **是活资源**——`Navbar.vue:23` 在**每个登录后页面**渲染 `<img src="/logo.png">`，且该字符串已编进 `dist/js/Layout-*.js`。删它会直接让全站顶栏 logo 404。
- **处置**：按卡面「若某文件其实被引用 ⇒ 保留，并写明引用点；不得为了凑回收量而删活资源」保留，不计入回收量。
- **附带发现（建议后续卡，本次未动）**：`logo.png` 用 **811,027 B 的 PNG** 去渲染一个 **48×48**（移动端 36×36）的顶栏 logo，是**登录后页面**的实打实浪费——但它**不在登录页**，所以现有 monitor 采样点（只测 `/login`）**测不到它**，属监控盲区。这与回执 §5.1 记的「登录页 font 桶恒 0」是同一类问题。**本轮未改**（改它属于「被引用资源的重新优化」，越出本卡「只清理零引用文件」的范围，且 `_unused` 与否的判定标准会变）。建议单独开卡：顶栏 logo 换 SVG/webp + monitor 增补一个登录后采样点。

### 7.2 残留风险 1（存量，非本卡引入）：favicon / OG / apple-touch-icon 指向不存在的文件

`frontend/index.html` 引用了 4 个 `public/` 里**从来不存在**的文件：
```
:6  <link rel="icon" … href="/vite.svg">
:17 <meta property="og:image" content="/og-image.png">
:24 <meta name="twitter:image" content="/twitter-image.png">
:36 <link rel="apple-touch-icon" href="/apple-touch-icon.png">
```
外加 `frontend/src/stores/auth.ts:33` 的 `"/default-avatar.png"` 兜底头像。`git ls-tree HEAD frontend/public` 可证这些文件在**改动前就不存在** ⇒ 生产站点 favicon 目前返回的是 `index.html`（200 `text/html`），浏览器解析失败、无图标；OG/Twitter 卡片图也是空的。
**风险**：用户视角「网页没图标」；社媒分享无缩略图。**非本卡范围**（需要新增品牌图标资产 = 设计/产品决定，前端不得自造设计稿）。建议开卡由设计师出图标、前端接入。

### 7.3 残留风险 2：`vite preview` 的 SPA 兜底会「200 掩盖 404」

任何不存在的**静态文件**路径都会拿到 `200 + index.html`，而不是 404。后果：
- 好处：不会出现肉眼可见的 404 断链；
- 坏处：**「资源 404」这类回归无法靠状态码发现**，必须靠 MIME / `naturalWidth` / `requestfailed` 判定。本卡探针已按 MIME + 图片实际尺寸校验（§5.3），故结论不受该兜底影响。
- 该行为是 Vite preview 既有行为，**未改**（改 preview 行为属基建变更）。

### 7.4 残留风险 3：被删文件在 git 历史中仍占体积

`git rm` 不会收缩历史包体（clone 体积不变）。若目标是**缩减仓库本身**，需 `git filter-repo` / BFG 重写历史 —— 属破坏性操作、会影响所有协作者与 CI，**本卡不做**，明确留给用户决策。

### 7.5 范围外发现（卡面要求「另行在报告列出」，本次**未删**）

`frontend/public/logos/` 与 `frontend/public/assets/` 按卡面属**范围外**。已额外取证这两处的引用情况，供后续卡参考（**未做任何改动**）：

| 路径 | 字节 | 引用情况 |
|---|---|---|
| `logos/baidu.svg` | 16,958 | 零引用（`platformLogos.ts` 只用 doubao/wenxin/qwen/kimi/chatgpt/claude/gemini/perplexity 的 `.svg`） |
| `logos/chatgpt.png` | 8,539 | 零引用（同目录已改用 `chatgpt.svg`） |
| `logos/gemini.png` | 1,615 | 零引用（同目录已改用 `gemini.svg`） |
| `logos/wenxin.png` | 18 | 零引用（18 B 的坏占位；已改用 `wenxin.svg`） |
| **小计** | **27,130** | |
| `assets/*.svg`（10 个：`autograph-logo.svg` + 9 个 `autograph-logo-candidate-*.svg`） | 12,347 | 零引用（全仓无 `autograph-logo` 匹配） |
| **总计（范围外，未删）** | **39,477** | |

### 7.6 其它说明

- **未越界**：未碰其它 worktree（发现 5173 被 `autograph-bundle02` 占用后改用 5223，未 kill 他人进程）；未 `git add .` / `commit -a`；未动 `performance-budget.json`（本卡无需改预算——首屏未变）；未动 `.env*`；未建/推 `release`；未合 `main`。
- **node_modules**：本 worktree 原本没有 `node_modules`，为跑构建/测试执行了 `npm ci`（954 包，不影响仓库内容）。

---

## 八、CI

### 8.1 `CI`（push 触发，特性分支）

| 项 | 值 |
|---|---|
| run id | **`42392313402`**（代码提交 `ba9676b0`） |
| 结论 | **success**（5/5 job 全绿，耗时 5m28s） |
| 复跑 | **`42393950744`**（文档回填提交 `4bd6f1f6`）⇒ **success，5/5 全绿**（`headSha=4bd6f1f627bbee9ed99b665b75577c3fa2424db5`） |

```
$ gh run view 42392313402 --json conclusion,status,jobs --jq '{conclusion,status, jobs:[.jobs[]|{name,conclusion}]}'
{"conclusion":"success","jobs":[
  {"conclusion":"success","name":"Content SDK · pytest"},
  {"conclusion":"success","name":"PostgreSQL · Alembic migrations"},
  {"conclusion":"success","name":"Backend · pytest"},
  {"conclusion":"success","name":"Frontend · Playwright E2E"},
  {"conclusion":"success","name":"Frontend · quality and build"}
],"status":"completed"}
```
⇒ 其中 `Frontend · quality and build`（含 `vue-tsc --noEmit` / `npm test` / `eslint src` / `npm run build`）与 `Frontend · Playwright E2E` 均绿。

### 8.2 `Performance Monitoring`（**必须手动 dispatch**，原因见 §8.3）

| 项 | 值 |
|---|---|
| run id | **`42393100678`** |
| 触发方式 | `gh workflow run performance-monitoring.yml --ref feat/perf-purge-unused-img-20261107`（`workflow_dispatch`） |
| 结论 | **success**（`Lighthouse CI` / `Performance Metrics` 均 success；`Compare Performance` skipped——无基线可比，属正常） |

CI 侧实测（与本机 §5.2 逐值一致）：
```
- **Transfer size**: 736.30 KB (hard 2048 KB, warn 1904 KB)
- **Breakdown (B)**: js 444389 / css 155644 / image 153942 / font 0 / other 0
Total budget violations: 0
```
⇒ 门禁 `Total budget violations: 0`，预算唯一真值源 `performance-budget.json` **未改动**（本卡首屏量未变，无需动预算）。

### 8.3 ⚠️ 发现的监控门禁漏洞（**本轮未修，按「不擅改监控口径」处置**）

我的改动全部落在 `frontend/public/**`，而 `performance-monitoring.yml` 的 `paths` 至今**不含** `frontend/public/**`：

```
$ sed -n '1,20p' .github/workflows/performance-monitoring.yml
  push:
    branches: [main, develop]
    paths:
      - 'frontend/src/styles/**'
      - 'frontend/vite.config.js'          <-- 实际文件名是 vite.config.mjs（又一处失效路径）
      - 'frontend/package.json'
      - 'frontend/scripts/monitor-performance.js'
      - 'frontend/performance-budget.json'
      - 'frontend/.lighthouserc.cjs'
```
两处问题：
1. **缺 `frontend/public/**` 与 `frontend/index.html`** ⇒ 只改图片/图标（正是 PERF-IMG-01、PERF-ICON-01、本卡这类改动）**不会触发** Perf Monitoring。本次我的 push 也只触发了 `CI`，Perf Monitoring 是我**手动 dispatch** 才跑的。
2. **`frontend/vite.config.js` 指向不存在的文件**（真实文件是 `vite.config.mjs`）⇒ 改 Vite 配置同样不触发。

这与前置回执 §5.2 记的问题是同一条，**至今仍未落地**。属**监控口径变更**，与本卡「只清理零引用文件」不重叠，且同期有其它卡在处理 B 项（monitor 采样点 / paths），故本卡**不改 workflow**，只在此登记，交由编排方裁决。


---

## 九、产出物

| 类型 | 路径 |
|---|---|
| 代码提交 | 分支 `feat/perf-purge-unused-img-20261107` |
| 本报告 | `docs/handoff/from-lingxiao/perf-purge-img-报告-2026-11-07.md` |
| 引用取证原始输出 | 本文 §二（命令内联，可逐条复跑） |
| Playwright 探针脚本 | `~/.hermes/kanban/boards/autograph-ai/workspaces/t_5ed0c79e/probe-login.mjs` |
| 探针基线/终态数据 | 同目录 `baseline.json` / `after.json` / `final.json` |
