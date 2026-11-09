# PERF-LOGIN-ICON-01 · 登录页图标「落位与语义口径」清单（PM 裁决）

- **产出人**：PM（诗韵）
- **日期**：2026-11-07
- **看板卡**：`t_94a2d5a9`（上游事实源：林辰交接卡 `perf-monitor-login-icons-followup-20261107.md` §A / 用户裁决 1）
- **下游**：`t_003cead3`（designer 视觉方案）→ `t_177ad8e3`（frontend 实现 + 子集扩展）
- **本文档性质**：**唯一权威口径**。前端/designer 不得自行更换图标类名、不得臆造 `ti-*` 名。

---

## 0. 一句话结论

> 登录页共 **13 个可放图标位**，其中 **9 个必放**、4 个可选。
> 推荐交付态 = **复用现有子集 18 个码位（零新增体积）+ 新增 10 个必放码位 + 补 5 个存量缺口码位 = 33 码位**，
> 子集 woff2 实测 **7,108 B**（现状 4,272 B，**+2,836 B**），**远低于 PM 60 KB 上限**，占 transferSize 硬上限 0.14%。
> **不需要新增独立品牌小标**（理由见 §5）。
> 本轮**顺手发现 1 个假图标名 + 3 个空白图标**（见 §6），需在同一卡内一并修。

---

## 1. 核验方法与事实基线（本卡实测，非引述）

### 1.1 图标名存在性核验（防 `ti-brand-ai` 事故重演）

| 项 | 实测结果 |
|---|---|
| 官方全量 CSS | `https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/tabler-icons.min.css`，**222,497 B**（与 PERF-ICON-01 回执一致） |
| 全量 CSS 内图标条目数 | **5,377**（正则 `\.ti-([a-z0-9-]+):before\{content:"\\([0-9a-f]+)"\}` 解析，去重后 5,377，**与卡上「5,377」一致**） |
| 本文档表中全部类名 | **逐个正则命中官方全量 CSS，ABSENT = []**（详见 §3 各行的码位列） |
| 官方全量 woff2 | **825,116 B**（`dist/fonts/tabler-icons.woff2`） |

### 1.2 登录页现状实测

| 项 | 实测结果 |
|---|---|
| 登录页文件 | `frontend/src/views/Login.vue`（1,004 行） |
| 现有图标 | **仅 element-plus**：`User` / `Lock` / `Message`（`el-icon`），来自 `@element-plus/icons-vue` |
| `ti-*` 数量 | **0 个** ⇒ 登录页不触发 tabler 子集字体加载 ⇒ `budgetBreakdown.font` 恒为 0（与前置回执 §五.1 一致） |
| 品牌图片 | `.logo-contain` 用 `Autograph.ai.webp`（512×512 纯品牌图标）；`index.html` 预加载 `logo2.webp`（1200×386 横版 icon+`autograph.ai` 字标） |
| 主题色 | `--f-primary: #667eea` / `--f-accent: #764ba2` / `--f-text-light: #64748b`；主按钮渐变 `135deg, #667eea → #764ba2` |
| 输入框图标既有样式 | `.icon-wrapper`（28×28 容器，margin-right 10px）+ `.input-icon`（`font-size:20px !important; color:#64748b !important`）；`:focus-within` 时 `color: var(--action-primary)` |
| 元素兼容 | `el-input` 的 `show-password` 自带 element-plus 眼睛图标 ⇒ **密码框不得再放第二个"眼睛"** |

### 1.3 全仓 `ti-*` 真实引用审计（去注释后）

| 项 | 实测 |
|---|---|
| 原始 token 数（含注释、含 CSS 类名假阳性） | **26 个**（卡上写「28」，实测为 26；差异 2 个，卡上数字以本表为准） |
| 去掉注释 + 去掉 CSS 类名假阳性后的**真实图标引用** | **22 个** |
| **已有子集 CSS 规则**（零新增体积） | **18 个** |
| **官方存在但子集无 CSS 规则 ⇒ 当前渲染为空白** | **3 个**：`ti-check`(`\ea5e`)、`ti-info-circle`(`\eac5`)、`ti-inbox`(`\eac4`) |
| **官方 3.7.0 根本不存在 ⇒ 当前渲染为空白** | **1 个**：`ti-alert`（`Toast.vue` warning 分支）—— **与 `ti-brand-ai` 同类事故** |
| 仅出现在**代码注释**里的示例类名 | **1 个**：`ti-dashboard`（`PageTemplate.vue:39` 注释 `// Tabler icon class, e.g., 'ti-dashboard'`） |
| **CSS 类名假阳性**（根本不是图标，误匹配 `ti-` 前缀） | **3 个**：`ti-select`(`platform-multi-select`)、`ti-platform`(`multi-platform`)、`ti-platform-progress`(`multi-platform-progress`) —— **不需进子集，不得为它们加码位** |

### 1.4 子集体积实测方法

用 `fontTools.subset` 对官方 woff2 直接子集化，参数等价 `pyftsubset --layout-features= --flavor=woff2`（PERF-ICON-01 已踩的两个坑已规避）。
**同一 18 码位复现出 4,264 B，仓库现有文件为 4,272 B（差 8 B）** ⇒ 两条管线基本一致；下游实跑 pyftsubset 的绝对值可能差数十字节，**以下游实跑值为准**，但增量结论不会变。

---

## 2. 视觉一致性约束（**硬约束，前端/designer 必须遵守**）

1. **只允许用 tabler 线性图标语言**（2px 描边、单色、`currentColor`）。**禁止**渐变、填充、拟物、3D、插画风图标。
2. **禁止另起一套插画风**：所有图标与现有 `Autograph.ai` 品牌图、玻璃拟态卡片（`backdrop-filter: blur`）、靛紫渐变主按钮属同一套「未来感玻璃 UI」语境。
3. **颜色一律复用登录页既有 CSS 变量，不新增色值**：
   - 输入框前缀图标：`#64748b`（继承现有 `.input-icon`），聚焦时 `var(--action-primary)`（继承现有 `:focus-within` 规则）
   - 品牌区特性条图标：`#e2e8f0`（继承 `.feature-tag` 文字色）/ hover 时 `var(--f-primary)`
   - 主按钮内图标：`#ffffff`（继承 `.primary-btn` 文字色）
4. **尺寸档位**（designer 细化，PM 给上限）：
   - 输入框前缀：`20px`（与现有 `.input-icon` 一致，**不得改**）
   - 特性条 tag 内：`14px`（`font-size:12px` 的文字旁的图标）
   - 按钮内：`16px`
   - 品牌区装饰级：`18px`
5. **对齐**：所有图标 `line-height:1`（tabler `.ti` 已内置）+ 光学居中；容器内 icon 与文字间距 **6px**。
6. **一位置一图标**：任何位置**不得**同时出现 element-plus 图标与 `ti-*` 图标（下游卡验收项）。
7. 登录页左侧品牌主视觉（`Autograph.ai` 图片 + 虚线圆环 + 光晕球）是**既有品牌资产，本轮不动**，不参与图标化改造。

---

## 3. 登录页图标落位表（**权威口径，前端照单实现**）

> 图标类名列的码位 `\xxxx` 为官方 tabler 3.7.0 全量 CSS 实测值，前端可直接取用。
> 「新增码位」列写明**本次交付新增几个**；「复用」= 现有子集已有该码位，零新增体积。

### 3.1 左侧品牌区（`.interface-left`）

| # | 位置（区块/元素） | 建议图标类名 | 语义一句话 | 必放/可选 | 新增码位 |
|---|---|---|---|---|---|
| 1 | `.brand-features` 第 1 个 tag「GEO/SEO 优化」 | `ti-seo` | GEO/SEO 搜索可见性优化 | **必放** | 是（1 个，`\f26b`） |
| 2 | `.brand-features` 第 2 个 tag「AI 内容生成」 | `ti-sparkles` | AI 生成与魔法能力 | **必放** | 否（**复用现有子集** `\f6d7`） |
| 3 | `.brand-features` 第 3 个 tag「网站审计」 | `ti-clipboard-check` | 逐项审计与合规检查清单 | **必放** | 是（1 个，`\ea6c`） |
| 4 | `.system-status` 第 1 项「系统运行中」绿点旁 | `ti-activity` | 服务在线、指标活跃 | 可选 | 是（1 个，`\ed23`，随 P1 档） |
| 5 | `.system-status` 第 2 项「Autograph.ai」 | `ti-brand-openai` ⚠️**不适用** | —— | **不放** | —— |

> **#5 明确不放图标**：`Autograph.ai` 是**本品牌**不是 OpenAI，`ti-brand-openai` 语义完全相反（`ti-brand-openai` 只允许出现在 `OnboardingGuide.vue` 的「OpenAI 模型」语境）。此处保留纯文字。

**替换说明**：#1–#3 三个 tag 现在只有 `.tag-dot`（6px 圆点）。口径 = **圆点替换为图标**，圆点样式保留或废弃由 designer 定；三条文案不变。

### 3.2 右侧表单区（`.interface-right`）

| # | 位置（区块/元素） | 建议图标类名 | 语义一句话 | 必放/可选 | 新增码位 |
|---|---|---|---|---|---|
| 6 | 账号输入框 `#username` 前缀 | `ti-user` | 身份主体：用户名或邮箱 | **必放** | 是（1 个，`\eb4d`） |
| 7 | 密码输入框 `#password` 前缀 | `ti-lock` | 受保护的凭据 | **必放** | 是（1 个，`\eae2`） |
| 8 | 验证码输入框前缀（**仅当引入图形/短信验证码**） | `ti-key` | 一次性验证凭据 | 可选（无验证码则不放） | 是（1 个，`\eac7`） |
| 9 | `.form-actions`「忘记密码？」链接前缀 | `ti-key` | 密钥/找回入口 | **必放** | 是（同 #8 复用该码位，不重复计） |
| 10 | `.form-actions`「记住我」checkbox 勾选态 | `ti-check` | 已记住此设备 | 可选 | 是（1 个，`\ea5e`，与 §6 存量缺口共用） |
| 11 | 主按钮「立即登录」文字前 | `ti-login` | 进入系统 | **必放** | 是（1 个，`\eba7`） |
| 12 | `.auth-footer`「注册新账户」链接前缀 | `ti-user-plus` | 创建新用户 | **必放** | 是（1 个，`\eb4b`） |
| 13 | `.auth-header`「欢迎回来」标题旁 | `ti-login` / `ti-sparkles` | 欢迎回归 | 可选（标题区不加更干净） | 复用（`ti-sparkles` 已有） |
| 14 | 第三方 / 消息登录入口（**当前产品无此入口**） | `ti-brand-github` / `ti-brand-google` | 第三方身份登录 | 可选 · **需产品拍板后才可做**，见 §7 | 是（1 个，`\ec1c`，随 P1 档） |

**替换说明**：#6、#7 与现有 element-plus `User` / `Lock` **同位置二选一，不并存**。designer 须在视觉方案中明确「替换 / 并用」，但**不得出现双图标重叠**（下游卡硬验收项）。

### 3.3 忘记密码弹窗（`.future-dialog`，`forgotPasswordVisible`）

| # | 位置 | 建议图标类名 | 语义一句话 | 必放/可选 | 新增码位 |
|---|---|---|---|---|---|
| 15 | 邮箱输入框前缀 | `ti-mail` | 接收重置链接的邮箱 | **必放** | 是（1 个，`\eae5`） |
| 16 | 「发送链接」按钮文字前 | `ti-send` | 发送邮件 | 可选 | 是（1 个，`\eb1e`） |

> 现状用 element-plus `Message`（信封）⇒ 与 `ti-mail` 语义重复，**替换，不并存**。

### 3.4 注册弹窗（`.future-dialog`，`registerVisible`）

| # | 位置 | 建议图标类名 | 语义一句话 | 必放/可选 | 新增码位 |
|---|---|---|---|---|---|
| 17 | 用户名输入框前缀 | `ti-user` | 设置用户名 | **必放** | 复用 #6 码位 |
| 18 | 邮箱输入框前缀 | `ti-mail` | 电子邮箱 | **必放** | 复用 #15 码位 |
| 19 | 密码输入框前缀 | `ti-lock` | 设置密码 | **必放** | 复用 #7 码位 |
| 20 | 确认密码输入框前缀 | `ti-lock-check` | 凭据已确认 | **必放** | 是（1 个，`\f926`） |
| 21 | 「我已阅读并同意用户协议/隐私政策」勾选态 | `ti-shield-check` | 合规确认与隐私保护 | 可选 | 是（1 个，`\eb22`，随 P1 档） |
| 22 | 「立即注册」按钮文字前 | `ti-user-plus` | 创建账号 | 可选（与 #12 视觉重复，二选一） | 复用 #12 码位 |

### 3.5 底部特性条（feature list）

登录页的底部特性条**即 §3.1 的 `.brand-features`**（GEO/SEO 优化 / AI 内容生成 / 网站审计 三条），已由 #1–#3 覆盖，**不另设图标位**。
⚠️ 移动端 `max-width:480px` 时 `.interface-left` 整体 `display:none` ⇒ 特性条在移动端不渲染，**不得为此单独加图标位**。

### 3.6 主按钮周边

| # | 位置 | 建议图标类名 | 语义一句话 | 必放/可选 | 新增码位 |
|---|---|---|---|---|---|
| 23 | 主按钮 loading 态（现有 `.spinner`） | `ti-refresh` | 正在处理 | 可选（**建议保留现有 CSS spinner**，不换） | 是（1 个，`\eb13`，随 P1 档） |

> 口径：**loading 态保留现有 CSS spinner，不改用图标旋转**。理由：spinner 是纯 CSS 动画，零字体请求、零布局抖动；换图标动画需额外 keyframes 与降级处理，收益为负。

### 3.7 落位表覆盖度自查

| 卡上要求的覆盖区块 | 对应行 |
|---|---|
| 品牌点缀区 | #1–#5 |
| 账号输入 | #6 |
| 密码 / 验证码输入 | #7、#8、#19、#20 |
| 记住我 / 忘记密码 | #9、#10 |
| 第三方 / 消息登录入口 | #14（当前产品无，标为待拍板）、#16（发送链接） |
| 底部特性条 | §3.1 #1–#3（即 `.brand-features`） |
| 主按钮周边 | #11、#16、#22、#23 |

**登录页全部可放图标位 = 23 行，已 100% 覆盖。**

---

## 4. 码位清单：复用 vs 新增（含实测体积）

### 4.1 复用现有子集（18 个，**零新增体积**）

`ti-arrow-right` `ti-ai` `ti-brand-openai` `ti-chart-line` `ti-chevron-down` `ti-device-desktop` `ti-keyboard` `ti-layout-grid` `ti-layout-sidebar` `ti-minus` `ti-moon` `ti-pencil` `ti-rocket` `ti-search` `ti-settings` `ti-sparkles` `ti-sun` `ti-x`

### 4.2 新增码位分层

| 档 | 数量 | 类名 | 理由 |
|---|---|---|---|
| **P0 必放** | **10** | `ti-user` `ti-lock` `ti-mail` `ti-seo` `ti-clipboard-check` `ti-key` `ti-login` `ti-user-plus` `ti-send` `ti-lock-check` | 登录页 9 个必放位直接依赖，无替代 |
| **FIX 存量缺口** | **5** | `ti-check` `ti-info-circle` `ti-inbox` `ti-alert-triangle` `ti-dashboard` | 见 §6：不补则全仓 3 个图标继续空白 + 1 个假名继续空白 + 子集差集不为空（下游卡硬验收项） |
| **P1 可选** | **10** | `ti-activity` `ti-alert-circle` `ti-brand-github` `ti-brand-google` `ti-qrcode` `ti-message` `ti-shield-check` `ti-device-mobile` `ti-eye` `ti-eye-off` | 仅在对应可选位真上线时才需要 |

### 4.3 子集体积实测（真跑 `fontTools.subset`）

| 档 | 码位数 | woff2 | woff | vs 现状(4,272/4,884) | vs 全量 woff2(825,116) |
|---|---|---|---|---|---|
| T0 现状 | 18 | 4,264 B | 4,852 B | −8 / −32 B | 省 820,852 B |
| **T1 = T0 + P0(10)** | 28 | **6,348 B** | 7,216 B | **+2,076 / +2,332 B** | 省 818,768 B |
| **T2 = T1 + FIX(5) ← 推荐交付** | **33** | **7,108 B** | **8,092 B** | **+2,836 / +3,208 B** | 省 818,008 B |
| T3 = T2 + P1(10) 全开 | 43 | 9,352 B | 10,556 B | +5,080 / +5,672 B | 省 815,764 B |

**判定**：
- ✅ **T2 = 7,108 B woff2 = 6.9 KB**，远低于 PM 60 KB 上限（余量 88%）。
- ✅ T2 增量 **2,836 B = transferSize 硬上限 2,097,152 B 的 0.14%**。实测 transferSize 基线 735,930 B ⇒ T2 后 ≈ **738,766 B**，余量 **1,358,386 B**。
- ✅ 即使 T3 全开也仅 9.1 KB，**子集化路线在任何档位都不会破预算**（全量 825,116 B 才是破预算的那个）。
- 🚫 **禁止**链 jsdelivr 全量 `@tabler/icons-webfont`（≈ +1.05 MB，直接破预算）。

---

## 5. 是否需要新增独立品牌小标？—— **不需要**（PM 判定）

**结论：❌ 本轮不新增独立品牌小标（SVG/webp）放 `frontend/public/`。**

**理由**：
1. **登录页已有品牌层级，且不止一处**：`.logo-contain` 的 `Autograph.ai`（512×512 纯品牌图标，登录页左侧主视觉）＋ `index.html` 预加载的 `logo2`（1200×386 横版 icon + `autograph.ai` 字标）。再加一枚"小标"会让登录页出现**三个品牌图形并存**，反而削弱识别。
2. **`public/` 已有品牌资产但未被登录页引用**：`public/assets/autograph-logo.svg`（240×48 展开态，签名增长轨迹概念，配套 `docs/design/autograph-logo-spec.md`）。它是**侧边栏/导航**层级的资产，登录页左侧主视觉另有其图，**不应把导航 logo 降格复用为登录页小标**。
3. **视觉语言冲突**：tabler 是**单色线性图标语言**；现有品牌图是**渐变笔触插画**（实测主色含琥珀 `#F4A846`、砖红 `#B74926`、玫红 `#E42999`、青绿 `#58ED9A`）。新增一枚渐变小标插进线性图标阵列 = 另起一套风格，**违反 §2 硬约束 2**。
4. **体积收益为零**：`logo-mini.svg`（1,001 B）已在 `public/` 但**全仓无引用**；引入它不会解决 font 桶问题（那是字体的活），只会增加一个未引用资产（PERF-IMG-01 之后正在清理未引用大图，不应反向新增）。

**若将来确需**（仅作备案，不在本轮范围）：
- 语义：「Autograph.ai 品牌徽标 · 收缩态」，**非**功能图标，**不得**用于任何输入框/按钮语境
- 文件名建议：`frontend/public/brand-mark.svg`（或复用既有 `public/assets/autograph-logo.svg` 的 `#mark` 分组）
- 体积：≤ 16 KB（SVGs 实测 1.0–1.8 KB，远低于上限）
- 与 `logo2` / `Autograph.ai` 的区别：`logo2` = 横版 icon+字标（1200×386，用于加载页/顶栏）；`Autograph.ai` = 512×512 方形主视觉（登录页左侧）；本建议 = 24–32px 收缩态单色徽标（导航侧栏折叠态）。**三者层级不同，不可互换。**
- ⚠️ 走此路径必须先经 PM/江予过目语义（林辰交接卡 §A.2 原文要求）

---

## 6. 本卡顺手发现的两个真实缺陷（**需在同一轮修，否则下游验收会红**）

### 6.1 `ti-alert` 是**假图标名**（与 `ti-brand-ai` 同类事故）

`frontend/src/components/Toast.vue:30` → `case 'warning': return 'ti-alert'`
**官方 tabler 3.7.0 的 5,377 个条目里没有 `ti-alert`**（只有 `ti-alert-circle` / `ti-alert-triangle` / `ti-alert-square` / `ti-alert-hexagon` / `ti-alert-octagon` / `ti-alert-small` 等）。
⇒ Toast 的 warning 图标**当前渲染为空白**（且从未有人发现，因为 CSS 长期 404）。

**PM 口径**：**改类名，不自造 CSS 规则**。
`ti-alert` → **`ti-alert-triangle`**（`\ea06`，官方存在）。
- ✅ 理由：三角形是 warning 的通用语义，且 `ti-alert-triangle` 在官方包内真实存在。
- ❌ 不选 `ti-alert-circle`：circle 在本产品语义体系里已被 `ti-info-circle` 占用（info），warning 与 info 会撞形。
- 影响面：`Toast.vue` 单文件单行；`Toast` 组件不属登录页，但**必须同轮修**，否则 §6.2 的子集差集验收项仍不为空。

### 6.2 3 个官方存在、但子集无 CSS 规则的引用（当前渲染为空白）

| 类名 | 官方码位 | 引用位置 | 说明 |
|---|---|---|---|
| `ti-check` | `\ea5e` | `Toast.vue:28`（success 分支） | Toast 成功图标当前空白 |
| `ti-info-circle` | `\eac5` | `Toast.vue:31`（default 分支） | Toast 默认图标当前空白 |
| `ti-inbox` | `\eac4` | `EmptyState.vue:4`（空状态默认图标） | 全站空状态图标当前空白 |

⇒ 这 3 个码位**必须**补进子集（已计入 §4.2 的 FIX 档）。

### 6.3 口径澄清：什么**不**算 `ti-*` 引用（避免前端误加码位）

| token | 实际是什么 | 处理 |
|---|---|---|
| `ti-select` | CSS 类名 `platform-multi-select`（CitationTracker.vue） | **不加码位** |
| `ti-platform` | CSS 类名 `multi-platform`（ContextActionsContent.vue） | **不加码位** |
| `ti-platform-progress` | CSS 类名 `multi-platform-progress`（CollectionProgress.vue） | **不加码位** |

⇒ 下游卡「子集差集为空」验收时，**必须按"图标类名"口径比对，不要按裸字符串 `ti-` 匹配**，否则会被这 3 个假阳性带偏。

### 6.4 `ti-dashboard` 的处理

`PageTemplate.vue:39` 注释 `icon?: string // Tabler icon class, e.g., 'ti-dashboard'` —— 仅注释、**无运行时使用**（`PageTemplate` 全仓无调用方传 `icon="ti-dashboard"`）。
**PM 口径**：**补进子集**（1 个码位 `\ea87`，成本 ~250 B），理由 = 让"裸字符串 grep"口径的差集也为空，避免下游按不同口径卡住；但**不要求**前端为此改任何代码。

---

## 7. 待拍板项（**不阻塞本链**）

| # | 事项 | 现状 | 建议 | 需谁拍板 |
|---|---|---|---|---|
| A | **第三方登录入口**（#14） | 产品**当前没有** GitHub/Google 登录入口；后端只有 `users.github_id` 字段与 `config/api.ts` 里的 `/auth/github/login`、`/auth/callback/github` **路径常量**，**后端未实现对应路由**（全仓无 `auth/github/login` 实现） | **本轮不做**。若要做，属新增功能（需后端 + 产品范围），不是"补图标" | 用户 / 产品 |
| B | **是否新增独立品牌小标** | 见 §5 | **本轮不做**（已有两套品牌资产够用） | PM 已定（可推翻） |
| C | **元素兼容图标是否保留** | 密码框 `show-password` 的 element-plus 眼睛图标 | **保留**（不换成 `ti-eye`），避免密码框双"眼睛"；`ti-eye`/`ti-eye-off` 列入 P1 档不启用 | designer 定视觉，PM 已给语义约束 |
| D | **`ti-ai` 的语义近似** | tabler 无 Anthropic 品牌图标，`ti-ai` 是包内最接近项（PERF-ICON-01 遗留） | 沿用现状，**本轮不动**；若要精确 Anthropic 标识需引入 SVG（另议） | 用户/江予（低优先） |

> 以上 4 项**均不阻塞** PERF-LOGIN-ICON-02/03。**能定的已定**，下游可立即开工。

---

## 8. 给下游的两条硬指令

### 给 designer（`t_003cead3`）
1. 按本文档 §3 的 **23 行落位表**逐行给视觉规范（尺寸/颜色/对齐/hover-focus 态），**不得更换任何 `ti-*` 类名**。
2. 明确回答：element-plus `User`/`Lock`/`Message` 与对应 `ti-*` 是**替换**还是**并存**（§2 约束 6：不得双图标重叠）。
3. 品牌小标：**按 §5 结论，不做**；若不同意请在视觉方案中给出替代论证供 PM 复核。

### 给 frontend（`t_177ad8e3`）
1. **落位**：按 §3 实现，**必放位 9 个必须全落地**；可选位按 P1 档取舍并在报告中说明。
2. **子集扩展三处同改**（子集 CSS 头注释已写明，勿漏）：
   - ① 从官方全量 CSS 取码位 → **本表已给出全部码位**，直接取用，**不必再上网查**
   - ② `pyftsubset` 重生成字体（`--layout-features=` **必须置空**；`--flavor=woff2` 需 brotli，用 `/Users/yuanqingsong/.pyenv/versions/3.12.11/bin/python3 -m pip install brotli`）
   - ③ 在 `frontend/src/styles/tabler-icons-subset.css` 补 `.ti-<name>:before { content: "\xxxx" }` 规则
3. **必改的存量缺陷（§6）**：
   - `Toast.vue:30` `ti-alert` → `ti-alert-triangle`
   - 子集补 `ti-check` / `ti-info-circle` / `ti-inbox` / `ti-alert-triangle` / `ti-dashboard` 5 个码位
4. **子集差集比对口径**：按「图标类名」比对，**排除** `ti-select` / `ti-platform` / `ti-platform-progress` 三个 CSS 类名假阳性（§6.3）。
5. **目标体积**：T2 档 woff2 期望 ≈ **7,108 B**（±数十字节以内）；即使 P1 全开也 ≈ 9.4 KB，**均远低于 60 KB 上限**。
6. **禁止**：链 jsdelivr 全量字体；动 `login-bg.*` / `logo2.*` / `Autograph.ai.*` 三张已优化图片；动 `monitor-performance.js` / `performance-budget.json` / workflow `paths`。
7. **额外提醒**：`monitor-performance.js` 采样的是 `baseURL` 根路径 → 经路由守卫重定向到 `/login` ⇒ **登录页就是 font 桶的采样页**，登录页加图标后 `budgetBreakdown.font` 应自然变为非 0。

---

## 9. 附：本表全部 `ti-*` 类名 → 官方码位对照（43 个，全部命中官方 5,377 条，ABSENT = []）

**复用 18**：`ti-arrow-right` `\ea1f`｜`ti-ai` `\fee7`｜`ti-brand-openai` `\f78e`｜`ti-chart-line` `\ea5c`｜`ti-chevron-down` `\ea5f`｜`ti-device-desktop` `\ea89`｜`ti-keyboard` `\ebd6`｜`ti-layout-grid` `\edba`｜`ti-layout-sidebar` `\eada`｜`ti-minus` `\eaf2`｜`ti-moon` `\eaf8`｜`ti-pencil` `\eb04`｜`ti-rocket` `\ec45`｜`ti-search` `\eb1c`｜`ti-settings` `\eb20`｜`ti-sparkles` `\f6d7`｜`ti-sun` `\eb30`｜`ti-x` `\eb55`

**P0 必放 10**：`ti-user` `\eb4d`｜`ti-lock` `\eae2`｜`ti-mail` `\eae5`｜`ti-seo` `\f26b`｜`ti-clipboard-check` `\ea6c`｜`ti-key` `\eac7`｜`ti-login` `\eba7`｜`ti-user-plus` `\eb4b`｜`ti-send` `\eb1e`｜`ti-lock-check` `\f926`

**FIX 存量 5**：`ti-check` `\ea5e`｜`ti-info-circle` `\eac5`｜`ti-inbox` `\eac4`｜`ti-alert-triangle` `\ea06`｜`ti-dashboard` `\ea87`

**P1 可选 10**：`ti-activity` `\ed23`｜`ti-alert-circle` `\ea05`｜`ti-brand-github` `\ec1c`｜`ti-brand-google` `\ec1f`｜`ti-qrcode` `\eb11`｜`ti-message` `\eaef`｜`ti-shield-check` `\eb22`｜`ti-device-mobile` `\ea8a`｜`ti-eye` `\ea9a`｜`ti-eye-off` `\ecf0`

---

## 9.5 待核实项 —— **本表为空**

卡上要求：「若无法确认某图标名是否在 tabler 包内 ⇒ 不要写进表，列入『待核实』小节并说明核实方法」。

**本表无待核实项**：§3 落位表的 23 行、§9 对照表的 43 个类名，**全部已在本机用官方 tabler 3.7.0 全量 CSS（5,377 条）逐个正则命中并取到码位**（`ABSENT = []`，见 §1.1 与 §10 的复核命令）。

**下游若遇到包内查不到的图标名，处理方法**（不用回来问 PM，直接照此办）：
1. **不要臆造** `ti-<name>`，**不要**自己往子集 CSS 里补一条自造规则（这正是 `ti-brand-ai` / `ti-alert` 事故的成因）。
2. 在官方全量 CSS 里搜相近候选：
   ```bash
   grep -o '\.ti-[a-z0-9-]*<keyword>[a-z0-9-]*:before{content:"\\[0-9a-f]*"}' /tmp/tabler-full.css
   ```
3. 从候选里挑**语义最接近**的（例：想要 warning → `ti-alert-triangle`；想要 Anthropic → `ti-ai`；想要 shield → `ti-shield-check` / `ti-shield-lock`）。
4. 把「原名 → 选定名 + 理由」写进实现报告的「需 PM 确认项」，**不阻塞交付**。

---

## 10. 附：本卡的实测命令（供下游复核）

```bash
# ① 官方全量 CSS（222,497 B，5,377 条）
curl -sL -o /tmp/tabler-full.css \
  "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/tabler-icons.min.css"

# ② 解析全部类名 + 码位（本表 §9 即由此生成）
grep -o '\.ti-[a-z0-9-]*:before{content:"\\[0-9a-f]*"}' /tmp/tabler-full.css   # ⇒ 5,377 条

# ③ 官方全量 woff2（825,116 B）
curl -sL -o /tmp/tabler_measure/full.woff2 \
  "https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.7.0/dist/fonts/tabler-icons.woff2"

# ④ 子集体积实测（本表 §4.3 即由此生成；等价 pyftsubset --layout-features= --flavor=woff2）
/Users/yuanqingsong/.pyenv/versions/3.12.11/bin/python3 - <<'PY'
import os
from fontTools import subset
SRC='/tmp/tabler_measure/full.woff2'
def build(uni, out):
    o=subset.Options(); o.layout_features=[]; o.flavor='woff2'
    o.desubroutinize=True; o.notdef_outline=True
    f=subset.load_font(SRC,o); s=subset.Subsetter(options=o)
    s.populate(unicodes=sorted(set(uni))); s.subset(f)
    subset.save_font(f,out,o); return os.path.getsize(out)
# T2 = 18 复用 + 10 P0 + 5 FIX
u=[0xea1f,0xfee7,0xf78e,0xea5c,0xea5f,0xea89,0xebd6,0xedba,0xeada,0xeaf2,0xeaf8,0xeb04,
   0xec45,0xeb1c,0xeb20,0xf6d7,0xeb30,0xeb55,            # 复用 18
   0xeb4d,0xeae2,0xeae5,0xf26b,0xea6c,0xeac7,0xeba7,0xeb4b,0xeb1e,0xf926,  # P0 10
   0xea5e,0xeac5,0xeac4,0xea06,0xea87]                   # FIX 5
print('T2 woff2 =', build(u,'/tmp/t2.woff2'), 'B')
PY
```

**核验结论**：`T2 woff2 = 7,108 B`（本卡 §4.3 实测值），**≤ 60 KB PM 上限 ✅**。
