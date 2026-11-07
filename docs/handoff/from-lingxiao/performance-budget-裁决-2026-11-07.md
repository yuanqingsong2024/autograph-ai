# 性能预算口径裁决 · `performance-monitoring` / `Check performance budgets`

| 项 | 值 |
|---|---|
| 裁决人 | 诗韵（产品经理，profile `pm`） |
| 裁决时间 | 2026-11-07 15:10 +0800 |
| 看板卡 | `t_9952cc3a` · PERF-BUDGET-01 |
| 仓库 / 分支 | `/Volumes/software/new-code/autograph-fix-esm` @ `fix/frontend-esm-scripts-20261107` |
| 代码基线 | `68b806ec`（其父 `b2e6bb70` = ESM 修复；`origin/develop` tip = `c721bec7`） |
| 本卡性质 | **只出裁决，不改任何代码**。判据落地由编排方另派执行卡（见 §六） |

数字来源标注：**[S1]** 本卡自跑（本机 Node v22.23.1）；**[S2]** 编排方 §235 落档／14:53 实跑产物；**[S3]** 本卡对 `frontend/dist` 的 stat 汇总；**[S4]** `gh run view` 实取；**[S5]** 本卡对 CDN 的 curl 实测。除标注外无外部引用，无估算。

---

## 〇、先纠正本卡的前提（这决定裁决方向）

卡面事实 4 写的是「dist 里 javascript ≈3.13 MB + css ≈1.45 MB」，因此读起来像「JS/CSS 包体积超预算」。**这个因果是错的**，我必须先纠正，否则后面的预算值会定错：

| 口径 | 数值 | 来源 |
|---|---|---|
| dist 共 162 个文件，其中 js 合计 | 3,281,420 B（3.13 MiB） | [S3] |
| dist 中 css 合计 | 1,522,444 B（1.45 MiB） | [S3] |
| **实际被加载的 14 个资源** transferSize 合计 | **3,068,602 B（2996.68 KB）** | [S1][S2] |
| 其中 **图片** | **2,469,028 B（80.46%）** | [S1] |
| 其中 JS | 444,351 B（14.48%） | [S1] |
| 其中 CSS | 155,223 B（5.06%） | [S1] |
| 其中 CDN 图标 webfont CSS（当前 404） | 0 B | [S1][S5] |

被加载的 JS 只占 dist 全部 JS 静态量的 **13.5%**（登录页只用到 `rolldown-runtime/index/auth/element-plus/settings/data-collection` **6 个 JS chunk**，其余 chunk 根本没下载）。所以：

> **超预算的 80.46% 来自 3 张图片，其中 `login-bg.png` 单文件 1,873,629 B（占总量 61.06%）。这不是"包体积"问题，是"登录页背景图未优化"问题。**

再看压缩口径——我逐文件 `gzip -c | wc -c` 实测：加载集合按生产 gzip 传输合计 **3,028,598 B（2,957.6 KB）**，**仍然超 2,048 KB**。原因是 PNG 本身已压缩，gzip 几乎无效（`login-bg.png` 1,873,329 → gzip 1,861,261，只省 0.6%）。**所以"改成度量压缩后体积"这个方案救不了这个 gate，可以排除。**

### 逐资源实测明细（[S1]，`performance.getEntriesByType('resource')`，字段原样）

| transferSize | encodedBody | decodedBody | initiator | 资源 |
|---|---|---|---|---|
| 1,873,629 | 1,873,329 | 1,873,329 | css | `/login-bg.png` ← **61.06%** |
| 413,212 | 412,912 | 412,912 | link | `/logo2.png` |
| 201,084 | 200,784 | 659,229 | script | `/js/element-plus-Rr3mpAKK.js` |
| 182,187 | 181,887 | 181,887 | link | `/Autograph.ai.png?v=2` |
| 160,081 | 159,781 | 507,633 | script | `/js/data-collection-CvrMGMIz.js` |
| 75,070 | 74,770 | 599,793 | link | `/assets/index-B1pcRkiF.css` |
| 74,606 | 74,306 | 236,193 | script | `/js/settings-BjObMBC8.js` |
| 50,338 | 50,038 | 369,308 | link | `/assets/element-plus-CwnqtcOU.css` |
| 15,201 | 14,901 | 98,843 | link | `/assets/settings-CqBZ4OeI.css` |
| 14,614 | 14,314 | 99,166 | link | `/assets/data-collection-BcPkcpYD.css` |
| 6,290 | 5,990 | 23,918 | script | `/js/index-Dl5_Gg2n.js` |
| 1,279 | 979 | 1,972 | script | `/js/auth-ezlREIZC.js` |
| 1,011 | 711 | 711 | script | `/js/rolldown-runtime-DwynqlJ6.js` |
| 0 | 0 | 0 | link | `cdn.jsdelivr.net/.../@tabler/icons-webfont@3.7.0/tabler-icons.min.css`（404） |
| **3,068,602** | | | | **14 个资源合计** |

分桶闭合校验（[S1] 原始 probe 输出逐项求和）：图片 413,212＋182,187＋1,873,629 ＝ **2,469,028**；JS 1,011＋6,290＋74,606＋160,081＋201,084＋1,279 ＝ **444,351**；CSS 14,614＋15,201＋50,338＋75,070 ＝ **155,223**；2,469,028＋444,351＋155,223＋0 ＝ **3,068,602** ✓。

### 副产品发现（不在本卡范围，但必须上报）

`frontend/index.html:33` 引用 `https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/tabler-icons.min.css` —— **该 URL 实测 404**（缺 `/dist/` 段）。正确 URL 实测 200：CSS 222,497 B、`tabler-icons.woff2` **825,116 B**；而 `src/**/*.vue` 中有 **20 处** `ti ti-*` 图标类的使用 [S5]。

后果有两层，都必须让编排方知道：
1. **当前线上图标是坏的**（字体文件根本加载不到），这是独立 UI 缺陷；
2. **谁"顺手修好"这个 URL，transferSize 会立刻 +1.05 MB 左右**（222,497＋825,116），任何 3.5 MB 级别的预算都会当场红。因此 §二.1 的预算值已把这一层写进"硬约束"里：**图标修复必须走子集化/自托管（≤60 KB），禁止直接换成全量 webfont 链接**。

---

## 一、本卡自己的复跑取证（不引用别人结论）

复跑步骤与原始输出：

```
# 1) 构建（RC=0）
cd /Volumes/software/new-code/autograph-fix-esm/frontend && npm run build      → BUILD_RC=0

# 2) 起 preview（与 CI 同一脚本：vite preview，不带 Content-Encoding）
npx vite preview --host 127.0.0.1 --port 5299                                 → wait-on RC=0
curl -sI -H "Accept-Encoding: gzip, deflate, br" .../js/vendor-Ca1-ZghE.js    → 无 Content-Encoding 头（未压缩）

# 3) 跑监控脚本（与 CI 同一条命令，只换 BASE_URL）
BASE_URL=http://127.0.0.1:5299 node scripts/monitor-performance.js            → MONITOR_RC=0
  Load time: 1186 ms (budget 3000 ms)
  Transfer size: 2996.68 KB (budget 2048 KB)
  Resources: 14
  Status: Budget violations detected

# 4) 逐字复跑 workflow 的 Check performance budgets（第 179–193 行原表达式）
VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json)
→ Total budget violations: 1
→ Performance budget violations detected
→ GATE_RC=1
```

`performance-report.json` 关键字段（[S1]，2026-11-07T07:05:28Z）：

```json
{"metrics":{"loadTime":1186.2,"transferSize":3068602,"resourceCount":14},
 "budgets":{"loadTime":3000,"transferSize":2097152},
 "violations":[{"metric":"transferSize","actual":3068602,"budget":2097152}]}
```

**一致性核验**：本卡（端口 5299）与编排方 [S2]（端口 5199）两次独立运行的 transferSize **逐字节相同 = 3,068,602**；loadTime 有波动（1,186 / 1,327 / 1,469 ms）但均远低于 3000 ms 预算。=> **transferSize 是文件尺寸决定的确定性量，可作为门禁判据；loadTime 是抖动量，不作为本次裁决对象。**

**CI 侧数据缺口（必须声明）**：`gh run view` 实取 [S4]，最近 3 次 run（`42192586137`/`42000794781`/`41802683125`）的 `Performance Metrics` job 全部在 ESM 阶段就崩了，**从未产出过 CI 侧的性能报告**，因此 CI 的 transferSize 至今**无实测**。本卡据以定值的只有本地实测 3,068,602 B；CI 与本地唯一已知差异是那条 404 的 CDN 链接（CI 有公网，会得到约 300 B 的 404 响应体），量级可忽略，故 §二.1 的余量是充分的——但执行卡首次 CI 实跑仍必须回读 artifact 做一次校准对账（见 §四.3）。

---

## 二、五条裁决（逐条给出可执行结论）

### 裁决 1 · `transferSize` 预算定多少

**结论：定 3,584,000 B（= 3,500 KB，按 1024 进制；≈3.42 MiB）为硬失败上限；另设 3,276,800 B（= 3,200 KB）为告警线。同时内置"阶梯回落（ratchet）"：PERF-IMG-01 完成后，硬上限必须回落到 2,097,152 B（= 2,048 KB，即原预算）。**

| 参数 | 字节 | KB(1024) | 相对当前实际 3,068,602 B |
|---|---|---|---|
| `warnAtBytes` | 3,276,800 | 3,200 | +6.78%（208,198 B 余量） |
| `transferSizeBytes`（硬失败） | **3,584,000** | **3,500** | **+16.80%（515,398 B 余量）** |
| `ratchet.targetBytes`（图标/图片优化后回落） | 2,097,152 | 2,048 | 需下降 31.66% |

理由（按重要性排序）：
1. **不能把 2,048 KB 直接删掉换成"实际值"**：2,048 KB 的原始意图是对的（≈2 MB 首屏），错的是实现侧从未有人去治理那 1.87 MB 的背景图。若直接把预算抬到实际值并停手，等于用配置掩盖一个真实的移动端首屏缺陷。
2. **也不能保持 2,048 KB 让 CI 继续红**：该 workflow 已连续 **8 次**失败（`gh run list` 实取：2026-10-30 至 11-06 全部 failure，不止卡面说的 5 次 [S4]），红的时间已远长于它暴露问题的时间；门禁长期红 = 团队学会忽略它 = 门禁失效。且这次红与"包体积/ESM"都无关，会误导后续排查。
3. **+16.8% 余量是"回归探测"而非"放行"**：门禁的职责是抓"翻倍/夹带大文件"这类事故。当前 3 张图片 2.47 MB，只要有人再塞一张 500 KB 以上的图就会触发告警线，塞一张 1 MB 的图就会硬红。
4. **3,584,000 B 这个具体数**取 3,500 KB，是为了与现有代码约定（`2 * 1024 * 1024` 即 KB=1024）保持同一进制，避免"3500 KB 到底是 3,500,000 还是 3,584,000"的口径歧义。**报告与配置里一律写字节数为主值**。
5. **余量必须优先留给"图标修复"**：如 §〇 所述，图标 webfont 一旦按全量链接修好就是 +1.05 MB。3,584,000 覆盖不了"全量 webfont"这种修法，所以裁决里同时禁止那种修法（子集化，≤60 KB）。这不是预算留得不够，而是修法本身不该那么做。

### 裁决 2 · 预算 gate 是硬失败还是告警

**结论：保持硬失败（`exit 1`），本次不降级为告警。但必须同时落地三件事，否则这条裁决不成立：**

1. **`::warning::` 提前预警线**：`transferSize > 3,276,800 B` 但 `≤ 3,584,000 B` 时，脚本在 stdout 打印
   `::warning file=frontend/performance-budget.json::transferSize 3,4xx,xxx B 已超预警线 3,200 KB（硬上限 3,500 KB）`
   让"还没红但已经开始胖"的状态在 Actions 摘要里可见。
2. **防止"告警被忽略 ⇒ 永久静默退化"的机械手段（关键）**：`performance-budget.json` 必须带两个字段
   - `ratchet.targetBytes: 2097152` + `ratchet.deadline: "2026-12-15"`：**脚本里做硬校验——若 `now > deadline` 且生效预算仍 > `targetBytes`，判 `budgetReviewOverdue` 违规，gate `exit 1`。** 即"临时放宽"有到期日，到期不收紧就自动红。这是把"以后再说"变成"不说就红"。
   - `reviewBy: "2026-12-15"`：到期同样判违规（与 ratchet 共用一次校验即可）。
   这样即使没人 review 告警，门禁也会在到期日自己叫醒团队；不会出现"临时预算变成永久预算"。
3. **保留 `if: always()` 的 artifact 上传**（现有行为，workflow 第 149–158 行），并让 `performance-report.json` 新增 `budgetBreakdown: {js, css, image, font, other}` 与 `warned: true/false` 字段——告警不被忽略的前提是"打开 artifact 就能看到是谁胖了"，而不是只有一行 annotation。

**为什么不做成纯告警**：若 gate 只告警不失败，`transferSize` 这一项就再没有任何自动闸门了。旁证：同一 workflow 的 `lighthouse-ci` job 在 3 次失败 run 里**全部 success** [S4]（它只卡 performance 分数 ≥50），也就是说 3 MB 的登录页 Lighthouse 并不拦。**如果 transferSize 也改成告警，整个性能口径就只剩"分数别低于 50"这一条兜底，等于没有体积约束。**

### 裁决 3 · `frontend/performance-budget.json` 怎么处理

**先说核实结果：它确实无人读取。**

检索命令（本卡实跑，排除 `node_modules`/`.git`/`dist`）：

```
cd /Volumes/software/new-code/autograph-fix-esm
grep -rn "performance-budget" . --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist
```

输出只有 **1 条命中，且是文档**：`docs/handoff/from-lingxiao/frontend-esm-scripts-修复报告-2026-11-07.md:522`。补充 `grep -rn "budget" --include=*.js --include=*.ts --include=*.cjs --include=*.mjs --include=*.json --include=*.yml --include=*.yaml` 后，除该 JSON 自身与报告产物外，唯一相关的代码引用是 `frontend/scripts/monitor-performance.js:13` 的**硬编码常量**，以及 `frontend/scripts/build-optimize.js:354-360` 的**另一套内联预算**（javascript 500 KB / stylesheet 100 KB / images 1 MB / fonts 200 KB / total 3 MB，只标记 `status: "fail"` 但**不 `exit 1`**，仅生成报告）。

**结论：全仓存在三套预算口径，只有一套（`monitor-performance.js:13` 的 2 MB）真正卡 CI；`performance-budget.json` 是死配置。**

**处理裁决：选 ①「让它成为单一真值源」，但必须先瘦身成"只描述真正会被执行的预算"，并把未执行项归档删除。**

- `performance-budget.json` 瘦身为 4 个字段组：`schemaVersion / updatedAt / budgets{loadTimeMs, transferSizeBytes, warnAtBytes} / ratchet{...}` + `measurement`（写明"vite preview 未压缩、14 类资源 transferSize 求和口径"）。
- `monitor-performance.js` 改为**运行时读取该文件**（`fs.readFileSync` + `JSON.parse`，Node 22 下 ESM 直接用 `fs` 即可，无需 import assertion），**fail-closed**：文件缺失／JSON 解析失败／缺 `budgets.transferSizeBytes` ⇒ 打印明确错误并 `exit 2`（不得静默回落到内置默认值——静默回落就是第四套口径）。
- 原文件里 `timing/webVitals/network/rendering/targets` 等 **几十项从未被执行**的预算**从 JSON 中删除**，原文完整归档到本文 §附录 A，并注明"未执行、不代表现状"。理由：没人执行的预算比没有预算更有害，它会让读文件的人以为 WebVitals / DOM 节点数 / 第三方请求数已经被守住了（实际一项都没有）。
- **`not continuous integration` 的标注不如删除**：这个文件本身就在 `frontend/` 根目录、被架构师和后来者当作真值源读取的概率很高，靠注释挡不住误读。删掉未执行项 + 保留唯一判据，才是单一真值源。

> 附带必做的第 4 件事：`performance-budget.json` **必须加进 workflow 的 `paths` 过滤**（现有 push 过滤只含 `frontend/src/styles/**`、`vite.config.js`、`package.json`、`scripts/monitor-performance.js`；PR 过滤**连 `monitor-performance.js` 都没有**）。否则"只改预算值"的提交**根本不会触发这个 workflow**，改了也无从验证——这是比数字口径更容易踩的坑。

### 裁决 4 · 是否单开「包体积优化」卡

**结论：要开，但拆成"图片"和"代码"两张，且图片这张是 P0 且是上面 ratchet 的解锁条件。**

| 卡（建议标题） | 优先级 | 目标预算（transferSize，实测口径） | 拆分边界（只写方向） |
|---|---|---|---|
| **PERF-IMG-01 · 登录页 3 张图片优化，解锁 Budget Ratchet** | **P0** | 图片合计 **2,469,028 B → ≤ 600 KB**；`login-bg.png` ≤ 300 KB、`logo2.png` ≤ 60 KB、`Autograph.ai.png` ≤ 60 KB；达成后**总 transferSize ≤ 2,097,152 B 且 gate RC=0**，随即把 `transferSizeBytes` 收紧回 2,048 KB | 只动 `frontend/public/` 下 3 个图片资源与其引用处（`index.html` / 引用它的 CSS 或组件模板）。手段限：转 WebP/AVIF（带原格式回退或直接替换）、按实际渲染尺寸缩放（禁止 4 倍图投放到 1 倍位）、必要时 `loading`/`preload` 策略。**不碰** JS 打包、不碰 `src/**` 业务逻辑 |
| **PERF-ICON-01 · 修 tabler 图标 404（子集化，不得全量 webfont）** | **P1** | 图标相关新增传输 **≤ 60 KB**（当前 0 B 因为 404；若按全量链接修 = +1.05 MB，直接破坏预算，禁止） | 只动 `index.html:33` 那一行 + 子集化产物落到本地 `public/` 或改为内联 SVG。验收要截图证明 20 处 `ti ti-*` 图标真实可见（`src/components/ThemeSwitcher.vue` 等） |
| **PERF-BUNDLE-02 · JS/CSS 按路由瘦身** | **P2** | 代码桶（JS+CSS）transferSize **599,574 B → ≤ 400 KB** | 只做：`element-plus`（200,784 B，且 `element-plus` CSS 50,038 B）按需引入收口、`data-collection` 507,633 B decoded 的路由级懒加载、`index` CSS 599,793 B decoded 的拆分。**不碰** Vite 主配置的构建目标/多入口改造（那是架构师决策） |

说明：P0/P1 的差别不是"重要程度"，而是**是否阻塞本卡裁决的闭环**——只有 PERF-IMG-01 完成后 ratchet 才能落地，若它被无限期拖延，2026-12-15 的门禁到期红就是必然结果（这是设计出来的，不是事故）。

补充事实（避免执行卡漏看）：`frontend/public/` 下另有 4 张图**未在登录路由被加载**——`Gemini_Generaten.png` 1,046,264 B、`login-bg-ai-tech.png` 753,962 B、`app-logo.png` 721,235 B、`login-bg-light.png` 466,980 B。它们**不计入当前 3,068,602 B**（[S1] 资源列表里没有它们），因此**不在 PERF-IMG-01 的验收范围内**；但其中任一被新页面引用都会立刻吃掉预算余量（`Gemini_Generaten.png` 一张就 1.0 MB），执行卡与后续需求都必须先做尺寸/格式治理再引用。

### 裁决 5 · 口径适用范围与紧急覆盖

**结论：一套值，适用所有分支（`main` / `develop` / PR / schedule），不做分支差异化预算。**

- **不做分支差异化**的理由：预算值应表达"我们对首屏的承诺"，而不是"某条分支的现状"。一旦允许 `develop` 一套、`main` 一套，PR 阶段的判据就会和合并后不一致，出现"PR 绿、合并后红"的经典错配（本 workflow 已经在 PR 路径过滤上踩过类似坑）。
- **允许紧急覆盖，但边界收紧到"只能在 CI 之外"**：
  1. 环境变量名 `PERF_BUDGET_TRANSFER_BYTES`（覆盖生效值），**仅用于本地复现与 `workflow_dispatch` 手动排查**。
  2. 生效时必须同时满足三个条件，否则视为违规：① stdout 打印 `::warning::` 说明"预算被环境变量覆盖为 X B，默认 Y B"；② 覆盖值原样写入 `performance-report.json` 的 `override: {from, to, by:"env"}`；③ 若 `GITHUB_EVENT_NAME` ∈ `push|schedule` 而检测到该变量，判 `overrideNotAllowedInCI` 违规 ⇒ gate `exit 1`。**即：绕过只能靠改 workflow 文件（进 git diff、必须人审），不能在 CI 里靠环境变量静默绕过。**
  3. 覆盖只允许**上调**（放宽）；低于默认值的一律拒绝并报错，避免有人用覆盖把门禁悄悄调紧后忘记回收（那样会制造另一类"莫名奇妙红"）。
- 任何把覆盖值固化进 workflow 的提交，**视为口径变更**，需本 PM 复核，不接受"顺手加上去"。

---

## 三、裁决后的目标形态（执行卡照此实现，避免二次解释）

`frontend/performance-budget.json`（v2，**唯一真值源**）：

```json
{
  "schemaVersion": 2,
  "updatedAt": "2026-11-07",
  "rationale": "2026-11-07 PM 裁决：临时放宽至 3500 KB 以解除因 login-bg.png(1.87MB) 造成的持续红；PERF-IMG-01 完成后回落 2048 KB",
  "budgets": {
    "loadTimeMs": 3000,
    "transferSizeBytes": 3584000,
    "warnAtBytes": 3276800
  },
  "ratchet": {
    "targetBytes": 2097152,
    "blockedBy": "PERF-IMG-01",
    "deadline": "2026-12-15"
  },
  "reviewBy": "2026-12-15",
  "measurement": {
    "script": "scripts/monitor-performance.js",
    "url": "http://127.0.0.1:5173 (vite preview, 无 Content-Encoding)",
    "scope": "performance.getEntriesByType('resource') 的 transferSize 求和（含同源与跨源条目）",
    "note": "未压缩体积，不等于生产 gzip 体积；不要用 gzip 值套此预算"
  }
}
```

`monitor-performance.js` 需满足的行为（逐条可验收）：
1. 读 JSON；缺失／解析失败／缺 `budgets.transferSizeBytes` ⇒ `exit 2`，且不产出"看起来通过"的报告。
2. `loadTimeMs`、`transferSizeBytes`、`warnAtBytes` 全部来自 JSON，**脚本内不得再有字面量数字**（现有 `2 * 1024 * 1024` 必须消失）。
3. 报告新增：`budgetSource`（文件路径+schemaVersion）、`budgetBreakdown{js,css,image,font,other}`、`warned`、`override`。
4. 超 `warnAtBytes` 未超硬上限 ⇒ 打印 `::warning::` 并继续（RC=0）。
5. 超硬上限 ⇒ 记 violation（脚本本身仍 RC=0，由 gate step 判红，保证 artifact 一定被上传）。
6. `now > ratchet.deadline` 且生效上限 > `ratchet.targetBytes` ⇒ 记 `budgetReviewOverdue` violation。
7. `PERF_BUDGET_TRANSFER_BYTES` 覆盖逻辑按 §裁决 5 执行（只上调、必告警、CI 内禁用）。

`Check performance budgets` step：**jq 表达式保持不变**（`[.results[]?.violations? // [] | length] | add // 0`），只在 `exit 1` 前多打印一行"哪几条违规"，避免下游继续靠猜。

workflow `paths` 增补（缺这两个，改预算不触发 workflow）：
```yaml
# push.paths 与 pull_request.paths 都要加
- 'frontend/performance-budget.json'
- 'frontend/scripts/monitor-performance.js'   # 目前只有 push 有，PR 没有
```

---

## 四、裁决后的判据如何验证（可复制执行）

> 执行者：**编排方另派前端执行卡**（本卡不改代码）。以下命令在 `/Volumes/software/new-code/autograph-fix-esm/frontend` 下执行；预期输出已写明，凡不符即为未通过。

### 4.1 正向验证：改完之后 gate 必须 RC=0

```bash
cd /Volumes/software/new-code/autograph-fix-esm/frontend

# 1) 构建
npm run build; echo "BUILD_RC=$?"                     # 期望 BUILD_RC=0

# 2) 起 preview（与 CI 同一条命令）
npx vite preview --host 127.0.0.1 --port 5173 > /tmp/pm-preview.log 2>&1 &
npx --yes wait-on --timeout 60000 http://127.0.0.1:5173; echo "WAIT_RC=$?"   # 期望 0

# 3) 跑监控（与 CI 同一条命令）
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js; echo "MONITOR_RC=$?"   # 期望 0
jq '{transferSize:.results[0].metrics.transferSize, budgets:.results[0].budgets, violations:.results[0].violations}' performance-reports/performance-report.json

# 4) 逐字复跑 workflow 的 gate 表达式（第 179–193 行）
REPORT_FILE="performance-reports/performance-report.json"
VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' "$REPORT_FILE")
echo "Total budget violations: $VIOLATIONS"
if [ "$VIOLATIONS" -gt 0 ]; then echo "GATE_RC=1"; else echo "GATE_RC=0"; fi
```

期望：`transferSize = 3068602`、`budgets.transferSizeBytes = 3584000`、`Total budget violations: 0`、`GATE_RC=0`。

### 4.2 变异验证（必须有，否则无法证明 gate 还有鉴别力）

```bash
cd /Volumes/software/new-code/autograph-fix-esm/frontend
cp performance-budget.json /tmp/pb.bak
jq '.budgets.transferSizeBytes = 1000000' /tmp/pb.bak > performance-budget.json   # 故意调到 1MB
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
VIOLATIONS=$(jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json)
echo "MUTATION_VIOLATIONS=$VIOLATIONS"      # 期望 1
cp /tmp/pb.bak performance-budget.json      # 还原
BASE_URL=http://127.0.0.1:5173 node scripts/monitor-performance.js
jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json   # 期望 0
git diff --exit-code performance-budget.json; echo "RESTORE_RC=$?"          # 期望 0（确认已还原）
```

这一步同时证明两件事：**（a）JSON 真的被脚本读取（唯一真值源成立）；（b）gate 对超限仍有鉴别力（不是把门禁焊死为 0）。**

### 4.3 CI 侧对账（首次跑必须做，只允许做一次校准）

```bash
gh run list --workflow=performance-monitoring.yml --limit 5
gh run watch <新 run id>
# 从 artifact 回读 CI 侧真实值
gh run download <run id> -n performance-reports -D /tmp/ci-perf && jq '.results[0].metrics.transferSize' /tmp/ci-perf/performance-report.json
```

- 若 CI 实测 ≤ 3,584,000 ⇒ 口径确认，本裁决永久生效。
- 若 CI 实测 > 3,584,000（只可能来自 CI 与本地环境差异，例如那条 CDN 链接在 CI 解析成 404 之外的响应）⇒ **不得自行改数**，把实测值贴回本卡，由 PM 一次性校准并补记 `updatedAt/rationale`（这是唯一允许的二次调整，且必须留证）。

---

## 五、这次裁决后，`performance-monitoring` 能不能在 develop 上真正跑绿

**分 job 回答，不含糊：**

| job | 现在 | 裁决后 | 还差什么 |
|---|---|---|---|
| `performance-monitoring` / `Performance Metrics`（预算 step 所在 job） | failure（最近 3 次都在 ESM 阶段崩，见 [S4]） | **能绿** | ① ESM 修复（`b2e6bb70`）**必须先进 develop**——本卡实测 `git merge-base --is-ancestor b2e6bb70 origin/develop` → **RC=1，即尚未合入**；② 预算口径执行卡合入；③ workflow `paths` 补两个文件（否则只改预算的提交不触发，无法验证）；④ §4.3 首次 CI 对账通过 |
| `lighthouse-ci` / `Lighthouse CI` | success（3 次实取全 success [S4]） | 能保持绿 | 无需改动；注意它只卡 performance 分数 ≥50，**不构成体积约束**（这正是裁决 2 坚持硬失败的理由） |
| `performance-comparison` / `Compare Performance` | skipped（`if: pull_request`） | 不阻塞 | 它只 `echo` 前后 dist 字节差、**没有任何 `exit 1`**（workflow 第 240–246 行），不构成红点来源 |

**结论：本卡裁决 + ESM 修复都合入 develop 之后，`Performance Metrics` 与整个 workflow 可以在 develop 上真正跑绿。** 但请注意三点保真声明：
1. **本卡没有、也不能让它现在就绿**——ESM 修复尚未合入 develop（实测 RC=1），任何"已经绿了"的说法都是假的；
2. 绿的前提是 §4.3 的 CI 侧对账通过，而 CI 侧 transferSize 至今**无任何实测数据**（5 次 run 全部死在 ESM 阶段）；
3. 若 CI 上 `loadTime` 抖动超过 3000 ms（本地 1,186–1,469 ms，余量看似足够但 CI runner 未见实测），那是**另一条判据**的问题，本裁决明确**不改 loadTime 预算**，届时另行裁决，不得用这次的口径放宽顺手把 loadTime 抬上去。

---

## 六、不做什么（本裁决的边界，执行卡不得越界）

1. **不做包体积优化**。本卡只改口径与预算值；图片/JS/CSS 优化分别由 PERF-IMG-01 / PERF-BUNDLE-02 承接。
2. **不改 ESM 修复**。`b2e6bb70` 的 4 个脚本改造已实跑 RC=0，本裁决不触及 `scripts/*.js` 的模块化方式。
3. **不动 `frontend/src/**`**。本次裁决与前端业务代码零关系。
4. **不改 `loadTime` 预算**（维持 3000 ms）。它是抖动量，不承担本次裁决职责。
5. **不改 gate 的 jq 表达式**。`[.results[]?.violations? // [] | length] | add // 0` 逻辑正确，问题在喂给它的预算数字，不在判据本身。
6. **不改 `build-optimize.js` 的内联预算**（第三套口径，javascript 500 KB 等）。它不参与 CI、超标只标 `status:"fail"` 不 `exit 1`，本次不动，避免一次改动同时触碰两个门禁；但它与 `performance-budget.json` 的口径漂移已记录在案，后续如需统一另开卡。
7. **不把预算降级为纯告警**（见裁决 2）。
8. **不用"改度量口径"绕过**：不改成只统计同源、不改用 gzip 体积、不改统计资源类型集合——一旦改了度量定义，历史对比就断了，且 gzip 实测仍需 2,957.6 KB，绕不过去。

---

## 七、风险与后续观察项

| 风险 | 影响 | 处置 |
|---|---|---|
| 图标 webfont 若被"顺手按全量链接修好" | transferSize +1.05 MB（222,497 CSS + 825,116 woff2，[S5] 实测）⇒ 立刻超硬上限 | 已写入裁决 4：必须子集化 ≤60 KB；执行卡不得改用全量 CDN 链接 |
| 2026-12-15 ratchet 到期而 PERF-IMG-01 未完成 | 门禁自动红（`budgetReviewOverdue`） | **这是设计行为**，不是事故；如确需延期，只能由 PM 改 `deadline` 并写明理由（留痕） |
| CI 侧 transferSize 从未实测 | 首次跑可能出现与本地不一致 | §4.3 一次性校准，禁止自行改数 |
| 三套预算口径（脚本/JSON/build-optimize）长期并存 | 后续再出现"改了没生效" | 本裁决已把脚本+JSON 合成一套；`build-optimize.js` 记为已知漂移，另卡处理 |
| `login-bg.png` 1.87 MB 在小程序/弱网端 | 首屏真实体验差，且预算放宽后无人感知 | PERF-IMG-01 为 P0，是 ratchet 解锁条件 |
| `loadTime` 在 CI 抖动 >3000 ms | 另一条判据可能再红 | 不在本次范围；出现则单独裁决，不得混入本次放宽 |

---

## 附录 A · 原 `performance-budget.json` 中被归档的"未执行预算"

原文（`frontend/performance-budget.json`，4,270 B，`version: 1.0.0`）声明了以下**从未被执行**的预算。已核实无任何代码读取该文件（§裁决 3 的 grep），因此它们**不代表当前状态**，执行卡应将其从 JSON 删除、原文保留在本文此处备查：

- `timing`：domContentLoaded 1500ms、load 3000ms、firstPaint 1000ms、FCP 1500ms、LCP 2500ms、TTI 3500ms、TBT 300ms、speedIndex 3000ms
- `resources`：css total 150KB / individual 50KB / critical 14KB / count 5；javascript total **500KB** / count 10；images total 1000KB；fonts total 200KB；**total 2000KB**
- `webVitals`：CLS 0.1、FID 100ms
- `network`：requests total 50、thirdParty 5
- `rendering`：domSize 1500 nodes、criticalRequestChains 2、mainThreadWork 4000ms、bootupTime 3500ms
- `targets.lighthouse`：performance/accessibility/bestPractices/seo 各 90

对照现实：`resources.total 2000KB` 与脚本硬编码 `2 MB` 量级一致（说明 2 MB 是有意为之，不是随手写的），但 `javascript.total 500KB` 与"仅 element-plus 一个 chunk 就 200,784 B、加载 JS 合计 444,351 B"相比尚可，而 `images.total 1000KB` 与现实 2,469,028 B 差 2.4 倍——**若当初真有人执行这份文件，这个 gate 从第一天就该是红的**。这反证"死配置"的危害。

## 附录 B · 取证命令清单（可重放）

```bash
# 复跑监控 + gate（本卡实跑，见 §一）
cd /Volumes/software/new-code/autograph-fix-esm/frontend
npm run build && npx vite preview --host 127.0.0.1 --port 5299 &
npx --yes wait-on --timeout 60000 http://127.0.0.1:5299
BASE_URL=http://127.0.0.1:5299 node scripts/monitor-performance.js
jq '[.results[]?.violations? // [] | length] | add // 0' performance-reports/performance-report.json

# 资源级明细（本卡用同目录 resource-probe.cjs，输出 §〇 表）
NODE_PATH=$PWD/node_modules BASE_URL=http://127.0.0.1:5299 node <probe.cjs>

# dist 静态量
find dist -type f \( -name '*.js' -o -name '*.css' \) -exec stat -f "%z %N" {} \;

# 压缩后体积（证明"改度量救不了"）
gzip -c dist/login-bg.png | wc -c

# 死配置核实
grep -rn "performance-budget" . --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist

# ESM 修复是否已进 develop
git merge-base --is-ancestor b2e6bb70 origin/develop; echo "RC=$?"   # RC=1 ⇒ 未合入

# CI 事实
gh run list --workflow=performance-monitoring.yml --limit 8
gh run view 42192586137 --json jobs -q '.jobs[] | "\(.name)\t\(.conclusion)"'

# 图标 CDN 实测
curl -s -o /dev/null -w "%{http_code}\n" "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/tabler-icons.min.css"        # 404
curl -s -o /dev/null -w "%{http_code} %{size_download}\n" "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/tabler-icons.min.css"  # 200 222497
curl -sI "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/fonts/tabler-icons.woff2?v3.7.0" | grep -i content-length  # 825116
```

---

**一句话结论**：预算从 2,048 KB 临时放宽到 **3,584,000 B（3,500 KB）**、**保持硬失败**、**JSON 收为唯一真值源并带 2026-12-15 到期 ratchet**、**图片优化（PERF-IMG-01，P0）担起回落到 2,048 KB 的责任**；配合 ESM 修复合入 develop 后，`performance-monitoring` 可在 develop 上真正跑绿，但 CI 侧数字必须按 §4.3 做一次性对账，届时不得把未实测的东西说成已实测。

---

## 追加闭环 · PERF-IMG-01 已完成（2026-11-07）

PERF-IMG-01 已完成：登录页实际加载的 3 张图片已切换为 WebP 主资源，并保留 PNG 回退；监控实测图片分桶 `153,942 B`、总 `transferSize=753,597 B`，均满足图片 ≤600 KB 与 ratchet ≤2,097,152 B。`frontend/performance-budget.json` 已将硬上限收紧回 `2,097,152 B`，预警线设为 `1,950,000 B`，`ratchet.deadline` / `reviewBy` 保持 `2026-12-15`。

本次已达成 ratchet 目标，硬上限回落至 2,048 KB（2,097,152 B）。PERF-IMG-01 完成后 ratchet 已解锁，2026-12-15 到期不再自动红；脚本在生效上限等于 ratchet 目标时不会触发 `budgetReviewOverdue`。
