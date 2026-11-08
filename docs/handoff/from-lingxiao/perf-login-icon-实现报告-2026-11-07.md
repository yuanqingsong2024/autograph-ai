# PERF-LOGIN-ICON-03 · 登录页 `ti-*` 图标实现报告（frontend）

- **产出人**：frontend（星河）
- **日期**：2026-11-07
- **看板卡**：`t_177ad8e3`
- **分支**：`feat/perf-login-icons-20261107`（起点 `8384cca3` = develop tip）
- **工作区**：`/Volumes/software/new-code/autograph-fix-login-icons`
- **上游口径**：PM `perf-login-icon-口径清单-2026-11-07.md`（唯一权威）+ designer `perf-login-icon-视觉方案-2026-11-07.md`（视觉细化）
- **环境**：node v22.23.1 / npm 10.9.8 / fontTools 4.60.0 / brotli 已装（pyenv 3.12.11）

---

## 0. 一句话结论 + 必要声明

> 登录页 **13 个必放位 + 2 个可选位（`ti-send`、`ti-user-plus` 二处）全部落地并实测可见**；tabler 子集由 **18 → 33 码位**，woff2 **4,272 B → 7,108 B**（+2,836 B，PM 上限 60 KB 的 11.8%）；登录页 `budgetBreakdown.font` **0 → 7,408 B**；Network **零 jsdelivr 请求**，字体请求只有本地 `/fonts/tabler-icons-subset.woff2`；子集 CSS 条目集合与全仓 `ti-*` 引用集合**完全一致（33 = 33，双向差集为空）**；构建 / 类型检查 / 单测 / 监控全绿；两条变异验证**均命中**（有鉴别力）。

> **声明：图标采用本地子集，未按全量链接修。** 全量 `@tabler/icons-webfont` 的 woff2 为 825,116 B，本卡实测会把 font 桶从 7,408 B 抬到 825,416 B（+818,008 B），故不采用。

---

## 1. 上游事实复现（自己实跑，非引述）

| 项 | 上游值 | 本卡复现值 | 方法 |
|---|---|---|---|
| 官方全量 CSS | 222,497 B | **222,497 B** | `os.path.getsize('/tmp/tabler-full.css')` |
| 官方图标条目数 | 5,377 | **5,377** | 正则 `\.ti-([a-z0-9-]+):before\{content:"\\([0-9a-f]+)"\}` 去重 |
| 官方全量 woff2 | 825,116 B | **825,116 B** | `dist/fonts/tabler-icons.woff2` |
| 仓库现有子集字体 | woff2 4,272 / woff 4,884 B | **4,272 / 4,884 B** | `ls -la frontend/public/fonts/` |
| 仓库现有子集码位 | 18 | **18**（cmap 实测） | fontTools `getBestCmap()` |
| 18 码位重跑子集 | 4,264 B | **4,264 B** | pyftsubset，见 §3.2 |
| 43 类名存在性 | ABSENT=[] | **ABSENT=[]** | 逐个命中官方 CSS |
| `ti-alert` 是否官方存在 | 不存在 | **不存在**（`'alert' in entries = False`）；`ti-alert-triangle = ea06` | 同上 |
| 登录页 `ti-*` 数量（改前） | 0 | **0** | `rg -c "ti-[a-z0-9-]+" src,views/Login.vue` → 无匹配 |
| 全仓真实图标引用（改前） | 22 | **22**（+ `ti-dashboard` 仅注释 = 23 token；另有 3 个 CSS 类名假阳性） | `rg -o ti-[a-z0-9-]+ src` 去注释/去假阳性 |

**与上游的差异**：无。所有字节级数字与 PM / designer 一致。

---

## 2. 实现范围

### 2.1 登录页必放位（PM §3 全部落地，element-plus `User`/`Lock`/`Message` 全部替换、不并存）

| # | 位置 | 类名 | 尺寸 | 颜色（实测） | 实测证据 |
|---|---|---|---|---|---|
| 1 | 特性条「GEO/SEO 优化」 | `ti-seo` | **20px**（方案 A） | `rgb(226,232,240)` | content=`f26b`，ink=489，20×20 |
| 2 | 特性条「AI 内容生成」 | `ti-sparkles` | 14px | `rgb(226,232,240)` | content=`f6d7`，ink=377，14×14 |
| 3 | 特性条「网站审计」 | `ti-clipboard-check` | 14px | `rgb(226,232,240)` | content=`ea6c`，ink=581，14×14 |
| 6 | `#username` 前缀 | `ti-user` | 20px | 常态 `rgb(100,116,139)` / 聚焦 `rgb(28,116,233)` | content=`eb4d`，ink=344，20×20 |
| 7 | `#password` 前缀 | `ti-lock` | 20px | 同上 | content=`eae2`，ink=548，20×20 |
| 9 | 「忘记密码？」链接前缀 | `ti-key` | 13px | `rgb(28,116,233)` | content=`eac7`，ink=487，13×13 |
| 11 | 主按钮「立即登录」文字前 | `ti-login` | 16px | `rgb(255,255,255)` | content=`eba7`，ink=463，16×16 |
| 12 | 「注册新账户」链接前缀 | `ti-user-plus` | 13px | `rgb(28,116,233)` | content=`eb4b`，ink=391，13×13 |
| 15 | 忘记密码弹窗邮箱前缀 | `ti-mail` | 20px | `rgb(123,135,152)` | content=`eae5`，ink=630，20×20 |
| 17 | 注册弹窗用户名前缀 | `ti-user` | 20px | `rgb(123,135,152)` | content=`eb4d`，ink=344，20×20 |
| 18 | 注册弹窗邮箱前缀 | `ti-mail` | 20px | `rgb(123,135,152)` | content=`eae5`，ink=630，20×20 |
| 19 | 注册弹窗密码前缀 | `ti-lock` | 20px | `rgb(123,135,152)` | content=`eae2`，ink=548，20×20 |
| 20 | 注册弹窗确认密码前缀 | `ti-lock-check` | 20px | `rgb(123,135,152)` | content=`f926`，ink=520，20×20 |

### 2.2 可选位取舍（逐条说明）

| PM # | 位置 | 处置 | 理由 |
|---|---|---|---|
| 4 | 系统状态「系统运行中」 | **未加** `ti-activity` | `.status-indicator` 绿点是「在线」语义指示 + `blink` 动画，非图标位；designer §3.1 #4 标 P1 可选（"保持绿点 + 可选加"）。保留绿点即符合口径 |
| 8 | 验证码输入框 | **未加** `ti-key` | 产品当前无图形/短信验证码（PM 明示"无验证码则不放"） |
| 10 | 「记住我」勾选态 | **未加** `ti-check` | designer §2.3：element-plus 勾是 CSS `::after` 边框旋转，替换属侵入式改造，**保留现状** |
| 13 | 「欢迎回来」标题旁 | **未加** | designer §3.2 #13：标题区不加更干净 |
| 14 | 第三方登录入口 | **未加** | 产品无此入口、后端未实现路由（PM §7.A，本轮不做） |
| 16 | 「发送链接」按钮 | **已加** `ti-send`（14px，白色） | designer §3.3 #16 明确实现 |
| 21 | 协议勾选态 | **未加** `ti-shield-check` | 同 #10，保留 element-plus CSS 勾（P1 档不启用） |
| 22 | 「立即注册」按钮 | **已加** `ti-user-plus`（14px，白色） | designer §3.4：两处都用 `ti-user-plus`，语义一致、零新增码位 |
| 23 | 主按钮 loading 态 | **不加**，保留 CSS spinner | PM §3.6 + designer §3.2.4：spinner 零字体请求、零布局抖动 |

**登录页实际出现的 `ti-*` 去重类名（11 个）**：`ti-seo` `ti-sparkles` `ti-clipboard-check` `ti-user` `ti-lock` `ti-key` `ti-login` `ti-user-plus` `ti-mail` `ti-send` `ti-lock-check`

### 2.3 必须保留的 element-plus 元素（未动）

| 元素 | 现状 | 校验 |
|---|---|---|
| 密码框「眼睛」（`show-password`） | 保留 element-plus 内置控件 | 模板未动 `show-password` |
| checkbox 勾选标记 | 保留 CSS `::after` 旋转 | 模板未动 `el-checkbox` |
| loading spinner | 保留 `.spinner` | `<template v-if="!loading">` 包住图标+文字，loading 时只剩 spinner |

**"一位置一图标"实测**：`.future-input .el-input__prefix .el-icon` 数量 = **0**（element-plus 图标已全部从输入框前缀移除，无同位双图标）。

---

## 3. 子集扩展（三处同改：码位 → 字体 → CSS）

### 3.1 新增码位来源（官方 tabler 3.7.0 全量 CSS，222,497 B / 5,377 条）

**P0 必放 10**：`ti-user` `\eb4d`｜`ti-lock` `\eae2`｜`ti-mail` `\eae5`｜`ti-seo` `\f26b`｜`ti-clipboard-check` `\ea6c`｜`ti-key` `\eac7`｜`ti-login` `\eba7`｜`ti-user-plus` `\eb4b`｜`ti-send` `\eb1e`｜`ti-lock-check` `\f926`

**FIX 存量缺口 5**：`ti-check` `\ea5e`｜`ti-info-circle` `\eac5`｜`ti-inbox` `\eac4`｜`ti-alert-triangle` `\ea06`｜`ti-dashboard` `\ea87`

**复用现有子集 18（零新增）**：`ti-arrow-right` `ti-ai` `ti-brand-openai` `ti-chart-line` `ti-chevron-down` `ti-device-desktop` `ti-keyboard` `ti-layout-grid` `ti-layout-sidebar` `ti-minus` `ti-moon` `ti-pencil` `ti-rocket` `ti-search` `ti-settings` `ti-sparkles` `ti-sun` `ti-x`

**未采纳（假阳性/假名）**：`ti-select` / `ti-platform` / `ti-platform-progress`（CSS 类名误匹配，不加码位）；`ti-alert`（官方不存在，已改为 `ti-alert-triangle`）

### 3.2 pyftsubset 命令原文与原始输出

源字体：`/tmp/tabler_measure/full.woff2`（官方 825,116 B）。所有档位均用 **`--layout-features=` 置空**（PERF-ICON-01 已踩坑）。

```bash
P=/Users/yuanqingsong/.pyenv/versions/3.12.11/bin/pyftsubset
SRC=/tmp/tabler_measure/full.woff2
T0="U+EA1F,U+FEE7,U+F78E,U+EA5C,U+EA5F,U+EA89,U+EBD6,U+EDBA,U+EADA,U+EAF2,U+EAF8,U+EB04,U+EC45,U+EB1C,U+EB20,U+F6D7,U+EB30,U+EB55"
P010="U+EB4D,U+EAE2,U+EAE5,U+F26B,U+EA6C,U+EAC7,U+EBA7,U+EB4B,U+EB1E,U+F926"
FIX5="U+EA5E,U+EAC5,U+EAC4,U+EA06,U+EA87"

# T0（复现 18 码位）
$P $SRC --unicodes="$T0" --layout-features= --desubroutinize --notdef-outline --flavor=woff2 --output-file=/tmp/t0_repro.woff2
# T1（28 码位）
$P $SRC --unicodes="$T0,$P010" --layout-features= --desubroutinize --notdef-outline --flavor=woff2 --output-file=/tmp/t1.woff2
# T2（33 码位 = 交付档）woff2
$P $SRC --unicodes="$T0,$P010,$FIX5" --layout-features= --desubroutinize --notdef-outline --flavor=woff2 --output-file=/tmp/t2.woff2
# T2（33 码位）woff
$P $SRC --unicodes="$T0,$P010,$FIX5" --layout-features= --desubroutinize --notdef-outline --flavor=woff --output-file=/tmp/t2.woff
# T3（43 码位，仅对照，不交付）
$P $SRC --unicodes="$T0,$P010,$FIX5,U+ED23,U+EA05,U+EC1C,U+EC1F,U+EB11,U+EAEF,U+EB22,U+EA8A,U+EA9A,U+ECF0" --layout-features= --desubroutinize --notdef-outline --flavor=woff2 --output-file=/tmp/t3.woff2
```

原始输出（每条命令均打印两行 timestamp WARNING，属官方字体元数据噪声，无影响）：

```
WARNING: 'created' timestamp seems very low; regarding as unix timestamp
WARNING: 'modified' timestamp seems very low; regarding as unix timestamp
4264 B  /tmp/t0_repro.woff2
6348 B  /tmp/t1.woff2
7108 B  /tmp/t2.woff2
8092 B  /tmp/t2.woff
9352 B  /tmp/t3.woff2
```

**与上游对照**：T0 4,264 / T1 6,348 / T2 7,108 / T3 9,352 B —— **与 PM §4.3、designer §1.2 字节级完全一致**。

### 3.3 交付字体

```
frontend/public/fonts/tabler-icons-subset.woff2   7,108 B   (原 4,272 B，+2,836 B)
frontend/public/fonts/tabler-icons-subset.woff    8,092 B   (原 4,884 B，+3,208 B)
```

7,108 B = PM 60 KB 上限的 **11.6%**；占 transferSize 硬上限 2,097,152 B 的 **0.34%**（字体桶 7,408 B 占 0.35%）。

### 3.4 CSS 规则（`frontend/src/styles/tabler-icons-subset.css`）

- 18 条复用规则不动；**新增 15 条**（P0 10 + FIX 5），合计 **33 条** `.ti-*:before`
- `.ti` 基础规则**追加** `display: inline-block; vertical-align: middle;`（designer §9.4，修内联基线陷阱）
- 头部维护注释同步改为「33 个图标 / 7,108 B（woff 8,092 B）」，保留"新增图标必须同步改三处"说明
- `@font-face` 仍只指向本地 `/fonts/...`，**无任何 CDN URL**

### 3.5 fontTools 校验子集 cmap（零缺失）

```
css_rules = 33 unique_names = 33
woff2 cmap_size = 33
missing_in_woff2 = []
woff  cmap_size = 33
missing_in_woff = []
```

（逐条把 CSS 的 `content` 码位与字体 cmap 求差，woff2 与 woff 均为空集。）

### 3.6 子集差集：CSS 条目集合 == 全仓图标类名引用集合

```
CSS .ti-* 条目数      = 33
全仓裸 token 数       = 36
CSS 类名假阳性(排除)  = ['ti-platform', 'ti-platform-progress', 'ti-select']
真实图标类名引用数    = 33
CSS 有 / 引用无 (差集) = []
引用有 / CSS 无 (差集) = []
集合完全一致          = True
```

比对口径按 PM §6.3：按「图标类名」比对，排除 3 个 CSS 类名假阳性；`ti-dashboard`（仅注释引用）按 PM §6.4 已补码位，故计入。

### 3.7 存量缺陷同轮修复

| 文件 | 改动 | 依据 |
|---|---|---|
| `frontend/src/components/Toast.vue:30` | `ti-alert` → **`ti-alert-triangle`** | `ti-alert` 官方 5,377 条中不存在（实测），warning 分支原渲染空白 |
| `tabler-icons-subset.css` | 补 `ti-check` / `ti-info-circle` / `ti-inbox` / `ti-alert-triangle` / `ti-dashboard` | 前 3 个为官方存在但子集无规则的空白图标；`ti-dashboard` 为差集口径对齐 |

`EmptyState.vue` 无需改代码（`ti-inbox` 码位补齐后自动生效）。

---

## 4. 渲染证据（Playwright `@playwright/test`，非 HTTP 200）

**断言设计**（探针脚本，跑完即删，未入库）：打开 `/login` 后，对每个 `.ti` 元素读取
① `getComputedStyle(el,'::before').content` ② 解析出的码位 ③ `::before` 的 `font-family`
④ Canvas 以 `40px tabler-icons` 光栅化同一字符并统计 alpha>8 的像素数（墨迹） ⑤ 元素 `getBoundingClientRect`。
**通过条件**：`content !== 'none'` 且 码位 == CSS 声明值 且 `ink > 0` 且 `fontFamily` 含 `tabler-icons` 且 `w,h > 0`。
另外断言 `document.fonts.check('20px tabler-icons') === true`。

**测试输出**：

```
Running 1 test using 1 worker
  ✓  1 .probe/probe.spec.ts:96:1 › login page ti-* icons: rendering + offline font evidence (2.3s)
  1 passed (3.8s)
PROBE_RC=0
```

**逐图标原始数据**（探针 JSON 摘录，`content` 为真实字符，此处显示码位）：

| 作用域 | 类名 | content 非空 | cp | ink(px) | font-family | 尺寸 | 颜色 | visible |
|---|---|---|---|---|---|---|---|---|
| 登录页 | `ti ti-seo feature-tag-icon` | ✓ | `f26b` | 489 | tabler-icons | 20×20 | rgb(226,232,240) | true |
| 登录页 | `ti ti-sparkles feature-tag-icon` | ✓ | `f6d7` | 377 | tabler-icons | 14×14 | rgb(226,232,240) | true |
| 登录页 | `ti ti-clipboard-check feature-tag-icon` | ✓ | `ea6c` | 581 | tabler-icons | 14×14 | rgb(226,232,240) | true |
| 登录页 | `ti ti-user input-icon user-icon` | ✓ | `eb4d` | 344 | tabler-icons | 20×20 | rgb(100,116,139) | true |
| 登录页 | `ti ti-lock input-icon lock-icon` | ✓ | `eae2` | 548 | tabler-icons | 20×20 | rgb(100,116,139) | true |
| 登录页 | `ti ti-key` | ✓ | `eac7` | 487 | tabler-icons | 13×13 | rgb(28,116,233) | true |
| 登录页 | `ti ti-login` | ✓ | `eba7` | 463 | tabler-icons | 16.5×16 | rgb(255,255,255) | true |
| 登录页 | `ti ti-user-plus` | ✓ | `eb4b` | 391 | tabler-icons | 13×13 | rgb(28,116,233) | true |
| 忘记密码弹窗 | `ti ti-mail dialog-input-icon` | ✓ | `eae5` | 630 | tabler-icons | 20×20 | rgb(123,135,152) | true |
| 忘记密码弹窗 | `ti ti-send` | ✓ | `eb1e` | 519 | tabler-icons | 14.5×14 | rgb(255,255,255) | true |
| 注册弹窗 | `ti ti-user dialog-input-icon` | ✓ | `eb4d` | 344 | tabler-icons | 20×20 | rgb(123,135,152) | true |
| 注册弹窗 | `ti ti-mail dialog-input-icon` | ✓ | `eae5` | 630 | tabler-icons | 20×20 | rgb(123,135,152) | true |
| 注册弹窗 | `ti ti-lock dialog-input-icon` | ✓ | `eae2` | 548 | tabler-icons | 20×20 | rgb(123,135,152) | true |
| 注册弹窗 | `ti ti-lock-check dialog-input-icon` | ✓ | `f926` | 520 | tabler-icons | 20×20 | rgb(123,135,152) | true |
| 注册弹窗 | `ti ti-user-plus` | ✓ | `eb4b` | 391 | tabler-icons | 14.5×14 | rgb(255,255,255) | true |

汇总字段：`pageFailures: []`、`forgotFailures: []`、`registerFailures: []`、`pageAllVisible: true`、`elementPlusIconInPrefix: 0`、`consoleErrors: []`、`fontCheck_20px_tabler: true`。

**截图**（本次运行产出，随看板卡附件提交）：
- `login-page.png`（登录页整页）
- `login-forgot.png`（忘记密码弹窗）
- `login-register.png`（注册弹窗）

**补充实测**（实时浏览器 `getComputedStyle`）：

| 项 | 实测 | 期望 |
|---|---|---|
| 输入框前缀常态色 | `rgb(100,116,139)` | `#64748b` ✓ |
| 输入框聚焦后前缀色 | **`rgb(28,116,233)`** | `var(--action-primary)` ✓（既有 `:focus-within` 规则自动生效，未新增 CSS） |
| 特性条图标↔文字间距 | **5.99 px** | 6px ✓（`.feature-tag` 原有 gap，未新增） |
| 主按钮图标↔文字间距 | **7.99 px** | 8px ✓（新增 `gap:8px`） |
| 主按钮图标与文字中心 Y 偏差 | **0.00 px** | ≤0.5px ✓ |
| 链接图标尺寸 / `.future-link` display / gap | 13px / `flex`（inline-flex 作为 flex 子项被 blockify）/ 5px | 13px / inline-flex / 5px ✓ |

---

## 5. 体积与离线字体

### 5.1 `budgetBreakdown.font`（登录页采样点，改前恒 0）

```
- **URL**: http://127.0.0.1:5223
- **Load time**: 84 ms (budget 3000 ms)
- **Transfer size**: 743.91 KB (hard 2048 KB, warn 1904 KB)
- **Breakdown (B)**: js 444556 / css 155861 / image 153942 / font 7408 / other 0
- **Resources**: 14
- **Status**: Within budgets
FINAL_MONITOR_RC=0
```

- **font 桶 = 7,408 B**（>0，改前为 0）。字体文件本体 7,108 B，transferSize 含本地 preview 的 HTTP 响应头约 300 B。
- 总 transferSize 761,767 B，对比 PERF-IMG-01 本地基线 753,597 B **+8,170 B**：字体桶 +7,408 B，其余 ≈762 B 为 CSS 桶增长（新增 15 条子集规则 + 登录页约 20 行 scoped 样式）。**无 JS/图片桶增长**（js 444,556 / image 153,942，图片桶与 PERF-IMG-01 基线 153,942 B 完全一致）。

### 5.2 零外部 CDN 字体（Network 抓取）

```
"fontRequests": ["http://127.0.0.1:5223/fonts/tabler-icons-subset.woff2"],
"cdnRequests": [],
"nonLocalFontRequests": []
```

- 全书请求 15 个，字体请求 **仅 1 个且只指向本地 `/fonts/`**；对 `cdn.jsdelivr.net` 的请求 **0 个**。
- 浏览器实际只取 `.woff2`（未回落 `.woff`）；`.woff` 仅为老浏览器兜底，体积同样受控（8,092 B）。

---

## 6. 构建与回归

| 项 | 命令 | 结果 |
|---|---|---|
| 构建 | `npm run build` | **RC=0**（✓ built in 6.34s） |
| 类型检查 | `npm run typecheck`（vue-tsc --noEmit） | **RC=0，0 error** |
| 单元测试 | `npx vitest run` | **257 passed / 3 skipped（260）/ 22 files**，与基线持平 |
| 性能监控 | `BASE_URL=http://127.0.0.1:5223 node scripts/monitor-performance.js` | **RC=0**，font 桶 7,408 B，Status: Within budgets |
| Playwright 渲染探针 | `npx playwright test`（临时探针） | **1 passed，RC=0** |

> **端口说明（已知偏差）**：卡面写 `BASE_URL=http://127.0.0.1:5173`，但实测 5173 被**兄弟 worktree** `autograph-fix-monitor` 的 preview 占用（`ps` 确认：`node /Volumes/software/new-code/autograph-fix-monitor/frontend/node_modules/.bin/vite preview --host 127.0.0.1 --port 5173`，PID 48972）。**未 kill 他人进程**，本卡 preview 用 `--port 5223 --strictPort`；`monitor-performance.js` 以 `BASE_URL` 入参，端口变化不改变度量口径。QA 复跑时请同样先确认端口归属。

---

## 7. 变异验证（§D，2 条均命中）

### 变异 1：删掉新图标的一条 CSS 规则 ⇒ 对应图标必须不可见

操作：从 `tabler-icons-subset.css` 删除 **`.ti-login:before { content: "\eba7"; }`** 一条 → `npm run build`（RC=0）→ 重跑同一探针。

| 判定 | 变异前 | 变异后 |
|---|---|---|
| `pageFailures` | `[]`（8/8 图标全可见） | `["ti-login: visible=false content=none cp=null(want eba7) ink=-1 font=tabler-icons"]` |
| 探针 RC | 0（passed） | **1（failed）** |
| `ti-login` 的 `content` 计算值 | `"\ueba7"` | **`none`** |
| `ti-login` 元素盒 | 16.5×16 | **0×0**（伪元素消失，inline-block 空盒塌陷） |

**命中 = True**：可见性断言对"少一条规则"有鉴别力，不是空断言。

原始失败输出：

```
Error: main page icon failures
expect(received).toEqual(expected) // deep equality
- Expected  - 1
+ Received  + 3
- Array []
+ Array [
+   "ti-login: visible=false content=none cp=null(want eba7) ink=-1 font=tabler-icons",
+ ]
  1 failed
MUT_PROBE_RC=1
```

**恢复验证**：还原 CSS → 重构建（RC=0）→ 探针重新 **1 passed / RC=0**；还原后文件 md5 与备份一致。

### 变异 2（可选）：字体链改回 jsdelivr 全量 ⇒ 传输量显著上升

操作：`@font-face` 的 `src` 临时改为 `https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/fonts/tabler-icons.woff2|.woff` → 构建 → 跑 monitor。

| 判定 | 子集（交付态） | 全量 CDN（变异） | 差值 |
|---|---|---|---|
| font 桶 | **7,408 B** | **825,416 B** | **+818,008 B（≈+798.8 KB）** |
| 总 transferSize | 743.91 KB | **1,542.79 KB** | **+798.88 KB** |
| Load time | 84 ms | 851 ms | +767 ms |

**命中 = True**：子集化实测省 **≈818 KB**（与 PM 预估 ≈+820 KB 一致）。恢复后 md5 与备份一致，最终 monitor 回到 743.91 KB / font 7,408 B。

---

## 8. 已知偏差与残留风险

1. **端口偏差（已说明）**：preview 用 5223 而非 5173（5173 被兄弟 worktree 占用），见 §6。
2. **`ti-seo` 用 20px（方案 A）**：designer §3.1.1 推荐方案 A（`ti-seo` 字母形，14px 下墨迹高仅 6px 会视觉塌陷）；实测 tag 宽度增加 +18px，不溢出左栏。方案 B（统一 14px）同样合规，如需可一行改回。
3. **弹窗输入框用"轻量版" `.dialog-input-icon`（不带 `.icon-wrapper`）**：按 designer §3.3 推荐，避免弹窗文字起始位置右移 18px；尺寸/颜色与登录页输入框一致（20px / `#7b8798`）。
4. **新增 `.primary-btn.small .ti { font-size: 14px }`**：designer §9.3 只给了全局 16px，但其 §3.3 #16 / §3.4 #22 明确弹窗按钮图标 14px；补这条修饰规则同时满足两处表述（主按钮 16px / 弹窗按钮 14px）。
5. **`.ti` 全局加了 `display:inline-block; vertical-align:middle`**（designer §9.4）：该规则对全站既有 33 个图标同样生效。它是"span 作图标"的标准加固（原本 inline），理论上只修正基线、不改变 flex/inline 布局；单测与登录页实测无回归，但**未对登录页以外的页面做逐页视觉复测**，属可接受的残留风险（QA 可在回归时顺带冒烟 Toast / ThemeSwitcher / DensitySelector）。
6. **`.woff` 未被实测触发**：Chromium 只取 woff2；woff 为兜底资产，cmap 校验同为 33/33 零缺失。
7. **移动端 ≤480px**：`.interface-left` 整体 `display:none`，特性条图标自然不渲染（PM §3.5 明确不得为此新增图标位），本次未做任何移动端特例。
8. **未改预算口径**：`performance-budget.json` 数值一字未动；`public/fonts/` 独立体积上限属 `PERF-MONITOR-01`/监控卡，本卡只提供实测体积 7,108 / 8,092 B 供其定上限。
9. **未做第三方登录入口**（产品无此功能，后端路由未实现，PM §7.A 本轮不做）。
10. **已澄清项（designer 已实测，非待拍板）**：无新增口径偏差。仅一条提示：PM §2.3 的"聚焦态图标为品牌紫"表述在登录页实际解析为蓝色 `rgb(28,116,233)`（designer 已实测澄清），本卡照实沿用既有变量，未改口径。

---

## 9. 改动文件清单（仅 5 个，无越界）

```
M frontend/public/fonts/tabler-icons-subset.woff     4,884 → 8,092 B
M frontend/public/fonts/tabler-icons-subset.woff2    4,272 → 7,108 B
M frontend/src/components/Toast.vue                  ti-alert → ti-alert-triangle
M frontend/src/styles/tabler-icons-subset.css        +15 规则 / .ti 加固 / 头部注释
M frontend/src/views/Login.vue                       +15 图标位 / 删 import / 样式微调
```

**边界自查**：`git status --porcelain` 除上述 5 个文件外为空；`frontend/public/` 下 `login-bg.*` / `logo2.*` / `Autograph.ai.*`、`scripts/monitor-performance.js`、`performance-budget.json`、`vite.config.mjs`、workflow `paths` **均未触碰**；未新增任何图片/品牌小标；未引入全量 tabler CSS/字体。

---

## 10. 给下游（QA / 编排方）的复跑指引

1. 先确认 preview 端口归属（`lsof -nP -iTCP:<port> -sTCP:LISTEN`），本卡用 5223，勿复用到兄弟 worktree 的 5173。
2. 复跑监控：`BASE_URL=http://127.0.0.1:5223 node scripts/monitor-performance.js` ⇒ 期望 `font` 分桶 **≈7,408 B（>0）**、Status: Within budgets、RC=0。
3. 图标可见性：任一 `.ti` 元素断言 `getComputedStyle(el,'::before').content !== 'none'` 且 `::before` `font-family` 含 `tabler-icons`；`document.fonts.check('20px tabler-icons') === true`。
4. 差集复核口径：按"图标类名"比对，排除 `ti-select`/`ti-platform`/`ti-platform-progress`；期望 **33 = 33**、双向差集为空。
5. 字体 cmap：`fontTools` 读 `frontend/public/fonts/tabler-icons-subset.woff2`，期望 33 码位、零缺失。
6. 变异复跑：删任一新图标 CSS 规则应使该图标 `content=none` 且断言失败；改字体链到 jsdelivr 全量应使 font 桶涨到 ≈825 KB。
