# PERF-LOGIN-ICON-02 · 登录页图标「视觉方案」规范（designer）

- **产出人**：designer（洛璃）
- **日期**：2026-11-07
- **看板卡**：`t_003cead3`
- **上游口径**：`docs/handoff/from-lingxiao/perf-login-icon-口径清单-2026-11-07.md`（PM 诗韵，339 行，**唯一权威口径**）
- **下游**：`t_177ad8e3`（frontend 实现 + 子集扩展）
- **本文档性质**：**PM 口径的视觉细化**。**不新增/不替换任何 `ti-*` 类名**，只规定「画法、尺寸、颜色、对齐、交互态」。

---

## 0. 一句话结论

> **9 个必放位全部替换为 `ti-*` 线性图标**（`User`/`Lock`/`Message` 三个 element-plus 图标**被替换，不并存**）；
> 尺寸档位 **输入框前缀 20px / 特性条 14px / 按钮 16px / 链接 13px**；
> 颜色**全部复用登录页现有 CSS 变量**（`#64748b` → `var(--action-primary)` 聚焦态 / `#e2e8f0` / `#ffffff`），**零新增色值**；
> **不需要新增独立品牌小标**（同意 PM §5 结论）；
> **loading 态保留现有 CSS spinner**（同意 PM §3.6）；
> 另发现 **3 个 PM 口径未覆盖的真实缺陷**（见 §7），需同轮修，否则前端照做会踩空。

---

## 1. 本方案的实测基线（全部本机实跑，非引述）

### 1.1 图标字形实测（fontTools 直读官方 woff2）

| 项 | 实测 |
|---|---|
| 官方全量 CSS | `222,497 B` / 5,377 条 |
| 官方全量 woff2 | `825,116 B` |
| 字体 metrics | `unitsPerEm=1000`，`ascent=900`，`descender=-100`，`lineGap=0` |
| 本文全部 43 个类名 | **逐个命中官方 CSS，ABSENT = []**（码位与 PM §9 完全一致） |

### 1.2 子集体积独立复测（fontTools.subset，等价 `pyftsubset --layout-features= --flavor=woff2`）

| 档 | 码位 | 本卡实测 woff2 | PM 口径 | 结论 |
|---|---|---|---|---|
| T0 现状 | 18 | **4,264 B** | 4,264 B | ✅ 一致（仓库现文件 4,272 B，差 8 B = 管线噪声） |
| T1 = T0+P0(10) | 28 | **6,348 B** | 6,348 B | ✅ 一致 |
| **T2 = T1+FIX(5) ← 推荐** | 33 | **7,108 B** | 7,108 B | ✅ **字节级一致** |
| T3 = T2+P1(10) | 43 | **9,352 B** | 9,352 B | ✅ 一致 |

> ✅ **designer 独立复测 T2 = 7,108 B，与 PM 口径字节级一致。** 增量 +2,836 B = transferSize 硬上限 2,097,152 B 的 **0.14%**，远低于 60 KB 上限。

### 1.3 真实登录页 CSS 变量实测（起 vite dev server，浏览器 `getComputedStyle`）

| 变量 | 声明值 | **实际解析值** | 说明 |
|---|---|---|---|
| `--action-primary` | `hsl(214 82% 51%)` | **`rgb(28,116,233)` = #1c74e9（蓝）** | ⚠️ **不是品牌紫** |
| `--color-primary-500` | `hsl(214 82% 51%)` | **`rgb(28,116,233)` = #1c74e9（蓝）** | ⚠️ 同上 |
| `--color-secondary-500` | `#764ba2` | `rgb(118,75,162)` | 品牌紫 |
| `--f-primary` | `#667eea` | `rgb(102,126,234)` | 登录页局部变量，**仅在 `.future-login-root` 内生效** |
| `--f-accent` | `#764ba2` | `rgb(118,75,162)` | 同上 |
| `--f-text-light` | `#64748b` | `rgb(100,116,139)` | 同上 |

> ⚠️ **实测发现（PM 口径 §2.3 表述需修正）**：登录页**聚焦态图标色** `var(--action-primary)` 实际解析为**蓝色 #1c74e9**，不是品牌紫 #667eea。
> 本方案**照实沿用 `var(--action-primary)`**（不改口径、不新造色值），但前端须知道**聚焦后图标会变蓝**，这是**既有行为**，不是本次引入。
> 登录页主按钮实测渐变 = `linear-gradient(135deg, rgb(28,116,233), rgb(118,75,162))` ⇒ **左蓝右紫**，与品牌紫 `#667eea` 渐变不同。图标用白色前景，与该渐变同语境，不冲突。

### 1.4 现有登录页图标相关样式实测（`Login.vue` scoped）

| 元素 | 实测 |
|---|---|
| `.icon-wrapper` | 28×28，`margin-right:10px`，`display:flex` + `align-items:center` |
| `.input-icon` | `font-size:20px !important`，`color:#64748b !important` |
| 聚焦规则 `:deep(.future-input .el-input__wrapper:focus-within .input-icon)` | `color: var(--action-primary) !important` |
| 聚焦环 `:deep(.future-input .el-input__wrapper.is-focus)` | `box-shadow: 0 0 0 2px var(--action-primary), 0 4px 12px rgba(102,126,234,.15)`；`background:#fff` |
| `.feature-tag` | `padding:6px 14px`，`font-size:12px`，`color:#e2e8f0`，`display:flex`，`align-items:center`，`gap:6px`，圆角 16px |
| `.tag-dot` | 6×6 圆点，`background:#94a3b8`；hover 时 `background:var(--f-primary)` + `box-shadow:0 0 5px var(--f-primary)` |
| `.future-link` | `display:block`（**不是 flex**），`color:var(--action-primary)`，`font-size:13px`，`font-weight:600` |
| `.primary-btn` | `height:46px`，`font-size:15px`，`color:#fff`，`display:flex` + `align-items:center` + `justify-content:center` |
| `.el-checkbox__inner`（`--large`） | Login.vue 声明 `18px`，element-plus `--large` 声明 `14px` ⇒ **实测生效 18px**（scoped `:deep` 特异性更高） |
| `.el-checkbox__inner::after` | CSS 边框做勾（`border-width:0 1px 1px 0` + `transform:rotate(45deg)`），**不是图标** |

### 1.5 关键几何实测（决定尺寸档位的依据）

**（a）tabler 字形墨迹盒（浏览器光栅化 @20px，DPR=4）**

| 图标 | 墨迹宽 | 墨迹高 | 墨迹中心 Y 偏移（相对 em 中心） |
|---|---|---|---|
| `ti-user` | 11.50 | 16.50 | −0.13 px |
| `ti-lock` | 13.50 | 16.75 | 0.00 |
| `ti-mail` | 16.75 | 13.50 | −0.13 |
| `ti-key` | 16.75 | 16.75 | 0.00 |
| `ti-login` | 15.75 | 15.00 | −0.13 |
| `ti-user-plus` | 14.75 | 17.25 | **+0.25** |
| `ti-lock-check` | 11.00 | 13.75 | **+1.75**（勾伸出锁外） |
| `ti-check` | 14.25 | 10.00 | −0.13 |
| `ti-seo` | **16.75** | **8.50** | −0.13 |
| `ti-sparkles` | 16.00 | 15.00 | −0.13 |
| `ti-clipboard-check` | 13.50 | 17.00 | −0.13 |

> ✅ **绝大多数图标墨迹中心与 em 中心偏差 ≤ 0.25 px** ⇒ 放进 28px 的 `.icon-wrapper` 用 `align-items:center` 即天然居中，**无需逐图标微调**。

**（b）墨迹重量对比（element-plus 实心 vs tabler 线性 @20px）**

| 对位 | element-plus 墨迹占比 | tabler 墨迹占比 | 比值 | 判定 |
|---|---|---|---|---|
| `User` vs `ti-user` | 0.1591 | 0.1645 | **1.03** | ✅ 视觉重量**几乎相同**，直接替换不显突兀 |
| `Lock` vs `ti-lock` | 0.2131 | 0.2553 | **1.20** | ⚠️ tabler 略重（线性但笔画密集），可接受 |
| `Message` vs `ti-mail` | 0.1913 | 0.3166 | **1.66** | ⚠️ tabler 明显更重，见 §3.2 尺寸修正 |

**（c）`ti-seo` 是「字母形」而非「象形图标」** —— 实测 ASCII 光栅：

```
 seo@14:   |  #####. ######.  ##### |      ← 读作 "SEO" 三个字母
           |  ######  ######. #######|
           |  ##      ##.     ##. .##|
           |  ######  ######  ##. .##|
           |    ..### ##...   ##. .##|
           |  .###### ######. #######|
```

> ⚠️ **`ti-seo` 墨迹高仅 8.50 px @20px（宽度 16.75）** —— 它是**扁长的字母组合**，不是方形图标。
> 在 14px 下墨迹高只有 **6.00 px**，比同排的 `ti-clipboard-check`（11.75 px）**矮一半** ⇒ **三枚 tag 图标并排时 `ti-seo` 视觉上会明显"塌"下去**。
> **处置见 §3.1。**

---

## 2. 与 element-plus `User`/`Lock`/`Message` 的共存关系（消除二义）

### 2.1 结论：**全部替换，不并存**（PM §3.2 硬约束 6）

| 现有 element-plus 图标 | 位置 | 处置 | 替换为 |
|---|---|---|---|
| `User` | 登录页 `#username` 前缀（`Login.vue:75`） | **替换** | `ti-user` |
| `Lock` | 登录页 `#password` 前缀（`Login.vue:93`） | **替换** | `ti-lock` |
| `Message`（信封） | 忘记密码弹窗邮箱前缀（`Login.vue:142`） | **替换** | `ti-mail` |
| `User` | 注册弹窗 用户名前缀（`Login.vue:182`） | **替换** | `ti-user` |
| `Message` | 注册弹窗 邮箱前缀（`Login.vue:193`） | **替换** | `ti-mail` |
| `Lock` | 注册弹窗 密码前缀（`Login.vue:206`） | **替换** | `ti-lock` |
| `Lock` | 注册弹窗 确认密码前缀（`Login.vue:219`） | **替换** | `ti-lock-check` |

### 2.2 替换理由（4 条，前端实现时不再需要二次判断）

1. **同一位置不得出现两套图标语言**（PM 硬约束 6）。element-plus 是**实心填充**（`fill:currentColor`），tabler 是**2px 线性描边**。实心 + 线性并排 = 两套视觉语言打架，登录页又是玻璃拟态 + 渐变按钮的高视觉密度区，最不能容忍。
2. **字体桶从 0 变正**：登录页当前**零 `ti-*`** ⇒ `budgetBreakdown.font` 恒为 0（前置回执 §5.1 的监控盲区）。引入 `ti-*` 后登录页才开始真实加载字体子集，监控口径才成立。
3. **语义更准**：`Message`（element-plus）画的是**信封**，但登录页/注册页里「消息」语义并不存在，实际表达的是**邮箱** ⇒ `ti-mail` 语义正确；`ti-lock-check`（锁+勾）表达「确认密码」比重复 `ti-lock` 精确。
4. **光学重量实测接近**（§1.5b）：`ti-user` 与 element-plus `User` 墨迹占比比值 **1.03**，替换后输入框视觉密度**几乎不变**，不会因为换了图标风格而"变轻/变重"。

### 2.3 **必须保留**的 element-plus 图标（明确写"不换"，前端勿误删）

| 元素 | 位置 | 理由 |
|---|---|---|
| **密码可见性「眼睛」** | `#password` 的 `show-password` suffix | ① element-plus 自带**可点击切换**的交互控件，`ti-eye` 是纯字形，**替换会丢掉点击切换功能**；② 密码框同时放「前缀锁」+「后缀眼睛」是**行业标准双语义**（凭据类型 + 显隐控制），二者**不是重复语义**；③ 实测眼睛图标 `font-size:14px`、`color:#7b8798`，与前缀图标不同位、不同色，**不构成双图标重叠**。**`ti-eye`/`ti-eye-off` 保持 P1 不启用**（同意 PM §7.C）。 |
| **checkbox 勾选标记** | `.future-checkbox` / `.terms-check` | element-plus 的勾是**CSS 边框旋转**（`::after`，`border-width:0 1px 1px 0` + `rotate(45deg)`），**不是图标字体**。用 `ti-check` 替换需要改 element-plus 内部 `::after`，**属于侵入式改造**，且 18px 勾选框内塞 12px 线性图标会与边框粗细打架。**保留现状。**（PM §3.2 #10 的 `ti-check` **仅用于补子集缺口**，本轮**不在登录页出现**。） |

---

## 3. 逐图标视觉规范（**前端照此实现即可**）

### 3.0 通用规则（全部图标适用）

| 项 | 规定 | 依据 |
|---|---|---|
| 字体族 | `font-family: "tabler-icons" !important`（由 `.ti` 类提供，**不要覆盖**） | 子集 CSS `.ti` 已内置 |
| 描边 | 官方 2px 线性，`currentColor`，**禁止**描边/渐变/填充改造 | PM §2.1 |
| 行高 | `line-height: 1`（`.ti` 已内置，**不要改**） | PM §2.5 |
| 显示 | `display: inline-block` + `vertical-align: middle`（**inline 元素必加**，否则基线错位，见 §3.5） | 本卡实测 |
| 图标↔文字间距 | **6px**（tag / 按钮内）/ **5px**（链接内） | PM §2.5 + 实测 |
| 颜色 | **一律 `currentColor`**，由父级文字色决定 ⇒ 不新增任何色值 | PM §2.3 |
| 禁止 | 一个位置同时出现 element-plus 与 `ti-*`；禁止渐变/填充/拟物/插画风 | PM §2.1/2.2/2.6 |

### 3.1 左侧品牌区 `.interface-left`

| # | 位置 | 类名 | 尺寸 | 颜色 | 对齐 | 交互 |
|---|---|---|---|---|---|---|
| 1 | `.feature-tag` 第 1 个 tag「GEO/SEO 优化」 | `ti-seo` | **20px**（⚠️ 见下方说明） | `#e2e8f0` | `align-items:center`，gap **6px** | hover：图标 → `var(--f-primary)` |
| 2 | `.feature-tag` 第 2 个 tag「AI 内容生成」 | `ti-sparkles` | **14px** | `#e2e8f0` | 同上 | 同上 |
| 3 | `.feature-tag` 第 3 个 tag「网站审计」 | `ti-clipboard-check` | **14px** | `#e2e8f0` | 同上 | 同上 |
| 4 | `.system-status` 第 1 项「系统运行中」 | `ti-activity` | **14px** | `#94a3b8`（继承 `.status-item`） | `align-items:center`，gap **6px** | 无（P1 可选） |
| 5 | `.system-status` 第 2 项「Autograph.ai」 | **不放图标** | —— | —— | —— | 纯文字（PM #5，本品牌非 OpenAI） |

#### 3.1.1 `ti-seo` 尺寸修正（**本方案与 PM §2.4 的唯一差异，请 frontend 注意**）

PM 给的档位是「特性条 tag 内 14px」。实测 `ti-seo` 在 14px 下**墨迹高仅 6.00 px**，而同排 `ti-clipboard-check` 是 11.75 px、`ti-sparkles` 是 10.50 px：

```
 14px 实测墨迹高：  ti-seo 6.00   |  ti-sparkles 10.50  |  ti-clipboard-check 11.75
```

三枚图标并排时 `ti-seo` **视觉塌陷近一半**，与另外两枚不在同一视觉基线。

**处置（推荐，不改类名、不改口径语义）**：

- **方案 A（推荐）**：`ti-seo` 用 **20px**，另两枚用 **14px**。
  实测 20px 时 `ti-seo` 墨迹高 8.50px、宽 16.75px —— 仍比另两枚矮，但**字母形本就该矮**（它是一行字母不是方块），20px 是三者中"看起来最接近齐平"的档位。
  ⚠️ 代价：第 1 个 tag 宽度会变大。实测 tag 宽度：`ti-seo@20` → **134.75px**（14px 时 116.61px），**+18px**。三个 tag 合计宽度仍远小于左栏（实测左栏可用宽 ≈ 340px），**不溢出**。
- **方案 B（若前端要求三枚严格同尺寸）**：三枚统一 **14px**，接受 `ti-seo` 偏矮。视觉上「SEO 字母条」比两个象形图标矮一截，但**不破坏对齐**（都是居中对齐，不会错位）。

> 📌 **建议前端采用方案 A**。若选方案 B 也完全可接受，**两者都不违反 PM 口径**（PM 只给了档位上限「designer 细化」）。

#### 3.1.2 `.tag-dot` 的处置：**替换为图标，圆点样式废弃**

```html
<!-- 现状 -->
<div class="feature-tag">
  <div class="tag-dot"></div>
  <span>GEO/SEO 优化</span>
</div>
<!-- 改为 -->
<div class="feature-tag">
  <span class="ti ti-seo feature-tag-icon" aria-hidden="true"></span>
  <span>GEO/SEO 优化</span>
</div>
```

- `.tag-dot` 与 `.feature-tag:hover .tag-dot` **两条 CSS 规则一并删除**（不再有圆点）。
- hover 态改为图标变色：
  ```css
  .feature-tag:hover .feature-tag-icon { color: var(--f-primary); }
  ```
  （与原 `.feature-tag:hover .tag-dot { background: var(--f-primary) }` 的视觉意图一致，只是从"圆点点亮"改为"图标点亮"。）
  ⚠️ 用 `color` 而非 `background` —— 字体图标只能改 `color`。
- ⚠️ `.feature-tag` 的 `gap:6px` **已存在且已生效**（实测 tag 内元素间距 6px），**无需新增 gap**。

### 3.2 右侧表单区 `.interface-right`

| # | 位置 | 类名 | 尺寸 | 颜色（常态） | 颜色（聚焦） | 对齐 | 交互 |
|---|---|---|---|---|---|---|---|
| 6 | `#username` 前缀 | `ti-user` | **20px** | `#64748b` | `var(--action-primary)` | 居中于 28px `.icon-wrapper` | 随输入框聚焦变蓝 |
| 7 | `#password` 前缀 | `ti-lock` | **20px** | `#64748b` | `var(--action-primary)` | 同上 | 同上 |
| 8 | 验证码输入框前缀 | `ti-key` | 20px | `#64748b` | `var(--action-primary)` | 同上 | **当前无验证码 ⇒ 不放** |
| 9 | 「忘记密码？」链接前缀 | `ti-key` | **13px** | `var(--action-primary)` | —— | inline-flex + gap 5px | hover 随文字色 |
| 10 | 「记住我」勾选态 | `ti-check` | —— | —— | —— | —— | **不落地**（保留 element-plus CSS 勾，见 §2.3） |
| 11 | 主按钮「立即登录」文字前 | `ti-login` | **16px** | `#ffffff` | —— | flex + gap 8px | 随按钮 |
| 12 | 「注册新账户」链接前缀 | `ti-user-plus` | **13px** | `var(--action-primary)` | —— | inline-flex + gap 5px | hover 随文字色 |
| 13 | `.auth-header`「欢迎回来」旁 | `ti-sparkles` | —— | —— | —— | —— | **不放**（标题区不加更干净） |
| 14 | 第三方登录入口 | `ti-brand-github`/`ti-brand-google` | —— | —— | —— | —— | **本轮不做**（PM §7.A） |

#### 3.2.1 输入框前缀图标 —— **必须复用现有 `.input-icon` 与 `.icon-wrapper`**

```html
<!-- 现状 -->
<div class="icon-wrapper">
  <el-icon class="input-icon user-icon"><User /></el-icon>
</div>
<!-- 改为（保留 icon-wrapper 与 input-icon 两个类名） -->
<div class="icon-wrapper">
  <span class="ti ti-user input-icon user-icon" aria-hidden="true"></span>
</div>
```

**关键点：**

- ✅ **保留 `.icon-wrapper`（28×28 容器）与 `.input-icon`（20px + `#64748b`）** ⇒ 现有 `:focus-within .input-icon { color: var(--action-primary) !important }` 规则**自动生效，无需新增任何聚焦 CSS**。
  实测验证：`ti-user` 在聚焦时 `color` = `rgb(28,116,233)` = `var(--action-primary)` ✅。
- ❌ **不要新建 `.ti-user-icon` 之类的新类名** —— 会绕过现有 `.input-icon` 的 `!important` 颜色规则，聚焦态就废了。
- ⚠️ `.user-icon` / `.lock-icon` 两个类名**当前全仓无任何 CSS 规则命中**（实测 `cssRulesForClasses = []`）⇒ 纯属语义标记，**可保留也可删**，建议保留以维持可读性。
- ✅ **实测几何**：`ti-user` 在 20px 下盒宽 20px，在 28px wrapper 内**居中偏差 = 0.00 px**（水平与垂直均为 0）⇒ 完美居中，**不需要任何微调**。
- ✅ 实测图标右缘到占位文字左缘 **14 px**（= 10px wrapper margin + 4px 侧边距），与现状一致 ⇒ **文字起始位置不变，零布局位移**。

#### 3.2.2 ⚠️ `ti-mail` 在 20px 下墨迹比 element-plus `Message` 重 **1.66 倍**

实测：`ti-mail@20` 墨迹占比 **0.3166** vs element-plus `Message@20` **0.1913**。

**处置**：

- 忘记密码/注册弹窗的输入框图标**沿用 20px**（与登录页两个输入框保持同一档位，视觉统一优先）。
- `ti-mail` 是**矩形信封实心块**（墨迹高 13.50、宽 16.75），本身墨迹面积就大；**在同一行里只有它一个图标时不会显突兀**（无并排对比）。
- **不需要**为此降到 16px —— 那会让弹窗输入框与登录页输入框图标大小不一致，反而更跳。
- 📌 若前端觉得重，唯一可接受的做法是**弹窗输入框整体降到 18px**（而非只降 `ti-mail`），但**本方案不建议**，保持 20px。

#### 3.2.3 链接前缀图标（#9 忘记密码 / #12 注册新账户）

`.future-link` 当前是 `display: block`，**不能直接放 inline 图标**（会基线错位）。实测 baseline 对齐 vs flex 对齐：

| 方案 | 图标↔文字间距 | 中心 Y 偏差 |
|---|---|---|
| ❌ 纯 inline（现状 `display:block` 直接塞 span） | 0 px | −0.5 px（且图标底比文字底高 3px） |
| ✅ **inline-flex + align-items:center + gap:5px** | **5 px** | **0.00 px** |

```html
<span class="future-link bold" @click="showRegister">
  <span class="ti ti-user-plus" aria-hidden="true"></span>注册新账户
</span>
```
```css
.future-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.future-link .ti { font-size: 13px; }
```

⚠️ `.auth-footer` 是 `text-align:center` 的 `display:block`，改成 `inline-flex` 后**居中依然成立**（inline-flex 参与行内布局，`text-align:center` 对其生效）。
⚠️ `.form-actions` 是 `display:flex` + `justify-content:space-between`，`.future-link` 变 `inline-flex` **不影响**该行布局（实测 `.form-actions` 为 flex，子项对齐不变）。

#### 3.2.4 主按钮内图标（#11）

```html
<button class="primary-btn" :class="{ loading: loading }" @click="handleLogin">
  <template v-if="!loading">
    <span class="ti ti-login" aria-hidden="true"></span>
    <span>立即登录</span>
  </template>
  <div v-else class="spinner"></div>
</button>
```
```css
.primary-btn { gap: 8px; }        /* 现有 .primary-btn 已是 flex + align-items:center */
.primary-btn .ti { font-size: 16px; }
```

- ✅ `.primary-btn` **已是 `display:flex; align-items:center; justify-content:center`** ⇒ **只需加 `gap:8px`**。
- ✅ 实测：`ti-login@16` 与 15px 文字**中心 Y 偏差 0.00 px**，垂直完美居中。
- ⚠️ **loading 态**：`<template v-if="!loading">` 包裹 ⇒ loading 时**图标与文字一起消失**，只剩 spinner（20×20 纯 CSS 动画）。**不需要 `ti-refresh`**（同意 PM §3.6 #23：spinner 零字体请求、零布局抖动）。

### 3.3 忘记密码弹窗 `.future-dialog`（`forgotPasswordVisible`）

| # | 位置 | 类名 | 尺寸 | 颜色 | 对齐 | 交互 |
|---|---|---|---|---|---|---|
| 15 | 邮箱输入框前缀 | `ti-mail` | **20px** | `#7b8798`（继承 element-plus 默认前缀色） | 居中 | 无独立聚焦色（弹窗输入框**无** `.future-input` 聚焦规则 ⇒ 保持默认） |
| 16 | 「发送链接」按钮文字前 | `ti-send` | **14px** | `#ffffff` | flex + gap 6px | 随按钮 |

```html
<!-- 邮箱输入框 -->
<el-input v-model="forgotForm.email" placeholder="请输入您的注册邮箱" class="future-input">
  <template #prefix><span class="ti ti-mail" aria-hidden="true"></span></template>
</el-input>
<!-- 发送链接按钮 -->
<button class="primary-btn small" :loading="forgotLoading" @click="handleForgotPassword">
  <span class="ti ti-send" aria-hidden="true"></span>发送链接
</button>
```

- ⚠️ **弹窗输入框前缀当前是裸 `<el-icon>`（无 `.icon-wrapper`/`.input-icon`）**，实测 `font-size:14px`、`color:#7b8798`。
  ⚠️ **如果直接放 20px 的 `ti-mail`，会和登录页输入框的 20px 冲突吗？不会** —— 但**弹窗输入框高度与登录页一致（实测均 42px）**，所以 20px 反而一致。
  📌 **本方案建议弹窗输入框前缀统一用 20px**，并**补上 `.icon-wrapper` 结构**，与登录页输入框**完全同构**：
  ```html
  <template #prefix>
    <div class="icon-wrapper"><span class="ti ti-mail input-icon" aria-hidden="true"></span></div>
  </template>
  ```
  ⚠️ **注意**：`.icon-wrapper` 宽 28px + `margin-right:10px`，会让弹窗输入框的**文字起始位置右移 18px**（现状弹窗无此缩进）。
  → **若要保持弹窗文字起始位置不变**，用**轻量版**（不要 `.icon-wrapper`）：
  ```html
  <template #prefix><span class="ti ti-mail dialog-input-icon" aria-hidden="true"></span></template>
  ```
  ```css
  .dialog-input-icon { font-size: 20px; color: #7b8798; margin-right: 8px; }
  ```
  📌 **本方案推荐后者（轻量版）** —— 弹窗是次级层级，保持紧凑；且避免动 element-plus 的 prefix 结构。

### 3.4 注册弹窗 `.future-dialog`（`registerVisible`）

| # | 位置 | 类名 | 尺寸 | 颜色 | 对齐 |
|---|---|---|---|---|---|
| 17 | 用户名输入框前缀 | `ti-user` | 20px | `#7b8798` | 轻量版（同 §3.3） |
| 18 | 邮箱输入框前缀 | `ti-mail` | 20px | `#7b8798` | 轻量版 |
| 19 | 密码输入框前缀 | `ti-lock` | 20px | `#7b8798` | 轻量版 |
| 20 | 确认密码输入框前缀 | `ti-lock-check` | 20px | `#7b8798` | 轻量版 |
| 21 | 协议勾选态 | `ti-shield-check` | —— | —— | **不落地**（保留 element-plus CSS 勾，同 §2.3） |
| 22 | 「立即注册」按钮文字前 | `ti-user-plus` | 14px | `#ffffff` | flex + gap 6px |

- ⚠️ **`ti-lock-check` 墨迹中心 Y 偏移 +1.75 px @20px**（勾伸出锁外）⇒ 比 `ti-lock` 视觉重心偏下 **1.75 px**。
  - 处置：**接受**（1.75px 在 20px 图标上肉眼几乎不可辨），或对确认密码框单独 `transform: translateY(-1px)`。
  - 📌 **建议：不做微调**，保持与 `ti-lock` 同一档位与同一基线规则。
- ⚠️ 「立即注册」用 `ti-user-plus` 与登录页「注册新账户」(#12) **同图标** —— PM §3.4 #22 已注明「与 #12 视觉重复，二选一」。
  - 📌 **本方案：两处都用 `ti-user-plus`**（语义都是"创建新用户"，复用同一码位零新增体积），**视觉重复不是缺陷而是语义一致**。

### 3.5 「一位置一图标」与 inline 元素的基线陷阱（通用）

⚠️ `.ti` 是 `<span>`（inline）。**inline 元素内的字体图标会坐在基线上**，与旁边文字产生基线错位（实测：图标底比文字底高 3px，中心偏差 −0.5px）。

**强制规定**：

```css
/* 所有 .ti 默认 */
.ti {
  display: inline-block;
  vertical-align: middle;
}
```

或在每个使用处显式加 `display:inline-block; vertical-align:middle`。
**验收点**：图标中心 Y 与相邻文字中心 Y 偏差 **≤ 0.5 px**。

> 实测（用 flex 容器 `align-items:center`）：`ti-login`@16 与 15px 文字偏差 **0.00**；`ti-user`@20 在 28px wrapper 内偏差 **0.00**；tag 内 14px 图标与 12px 文字偏差 **0.00**。

---

## 4. 品牌点缀小标：**不需要新增**（明确结论）

### 4.1 结论：**❌ 本轮不新增独立品牌小标（SVG/webp）到 `frontend/public/`**

**同意 PM §5**，并补充 designer 侧的视觉论证：

| # | 论据 | 实测支撑 |
|---|---|---|
| 1 | **登录页已有 2 套品牌资产，再加第 3 套会削弱识别** | `.logo-contain` 用 `Autograph.ai.webp`（512×512 方形主视觉）；`index.html` 预加载 `logo2.webp`（1200×386 横版 icon+字标）。品牌层级已完整。 |
| 2 | **视觉语言冲突**（决定性理由） | tabler = **单色线性**（2px 描边、`currentColor`）；现有品牌图 = **渐变笔触插画**（实测主色含琥珀 `#F4A846`、砖红 `#B74926`、玫红 `#E42999`、青绿 `#58ED9A`）。把渐变小标插进线性图标阵列 = **另起一套插画风**，直接违反 PM 硬约束 2。 |
| 3 | **体积收益为零** | `public/logo-mini.svg`（1,001 B）已存在但**全仓无引用**；`public/assets/autograph-logo.svg` 是**导航层级**资产（240×48 展开态），降格复用为登录页小标是层级错配。引入新文件只会**增加一个未引用资产**（与 PERF-IMG-01 的清理方向相反）。 |
| 4 | **层级关系** | `logo2` = 横版 icon+字标（加载页/顶栏）｜`Autograph.ai` = 512×512 方形主视觉（登录页左侧）｜`public/assets/autograph-logo.svg` = 240×48 导航展开态。**三者层级不同、不可互换**。 |

### 4.2 若将来确需（仅备案，不在本轮范围）

- 语义：**「Autograph.ai 品牌徽标 · 收缩态」**，非功能图标，**禁止**用于任何输入框/按钮语境
- 文件名：`frontend/public/brand-mark.svg`（或复用 `public/assets/autograph-logo.svg` 的 `#mark` 分组）
- 体积：≤ 16 KB（实测现有 SVG 为 1.0–1.8 KB，远低于上限）
- 尺寸：24–32px 收缩态单色徽标（导航侧栏折叠态）
- ⚠️ 走此路径**必须先经 PM/江予拍板**（林辰交接卡 §A.2 原文要求）

### 4.3 品牌区视觉层级（登录页左侧，**本轮不动**）

```
┌─ .interface-left (rgba(15,23,42,.6)) ─────────────────┐
│                                                     │
│              ┌─ .logo-contain (280×280) ─┐           │
│              │  Autograph.ai 512×512      │  ← ① 品牌主视觉（不动）
│              │  + .logo-ring 虚线环        │  ← ② 装饰（不动）
│              │  + .floating-orb 光晕球     │  ← ③ 装饰（不动）
│              └────────────────────────────┘           │
│                                                     │
│         ④ 特性条：图标 + 文案（tag 样式）            │
│         [ti-seo] GEO/SEO 优化                        │
│         [ti-sparkles] AI 内容生成                     │
│         [ti-clipboard-check] 网站审计                 │
│                                                     │
│  ── .system-status (绝对定位 bottom:30px) ──        │
│   ⑤ [绿点] 系统运行中        Autograph.ai           │
└─────────────────────────────────────────────────────┘
```

**层级规则**：
- ① 品牌主视觉 **最大权重**（260px 宽 + drop-shadow + 6s 浮动动画）—— 不与任何图标竞争
- ④ 特性条 = **次级信息层**（12px 文字 + 14~20px 图标）—— 图标**不得**抢过品牌主视觉
- ⑤ 系统状态 = **最弱层**（12px 等宽字体 + 6px 绿点 + `opacity:.8`）
- ④ 与 ⑤ 的图标**永不并排**（分属不同区块）

---

## 5. 登录页整页视觉示意（前端可照此排版）

### 5.1 整体结构（现有布局**不变**，仅图标替换）

```
┌──────────────────────────────────────────────────────────────────────┐
│  .future-login-root (fixed, 100vw×100vh, bg #0f172a)                 │
│   └─ .future-bg  (login-bg.webp/png 全屏 cover + overlay 混合)      │
│                                                                       │
│   ┌─ .glass-interface (900×550, radius 30, backdrop-blur 12px) ───┐  │
│   │                                                                │  │
│   │  ┌─ .interface-left (flex:1, rgba(15,23,42,.6)) ────────────┐  │  │
│   │  │                                                           │  │  │
│   │  │              ╭─────────────────────────╮                │  │  │
│   │  │              │   Autograph.ai 512×512   │ ← 不动        │  │  │
│   │  │              │   (260px + 虚线环 + 光晕) │                │  │  │
│   │  │              ╰─────────────────────────╯                │  │  │
│   │  │                                                           │  │  │
│   │  │   ┌──────────────┐ ┌──────────────┐ ┌────────────┐    │  │  │
│   │  │   │◧ ti-seo      │ │✧ ti-sparkles │ │☑ ti-clipboard│   │  │  │
│   │  │   │  GEO/SEO 优化│ │  AI 内容生成 │ │  网站审计    │   │  │  │
│   │  │   └──────────────┘ └──────────────┘ └────────────┘    │  │  │
│   │  │        ④ 特性条 tag (h 32, radius 16, gap 6)           │  │  │
│   │  │                                                           │  │  │
│   │  │   ● 系统运行中        Autograph.ai   ← ⑤ 绝对定位底部   │  │  │
│   │  └───────────────────────────────────────────────────────────┘  │  │
│   │                                                                │  │
│   │  ┌─ .interface-right (flex:1, rgba(255,255,255,.65), blur 25) ┐  │  │
│   │  │                                                             │  │  │
│   │  │                    欢迎回来        ← 30px 蓝 (#1c74e9)     │  │  │
│   │  │          登录以访问 GEO/SEO 内容优化平台   ← 14px #475569    │  │  │
│   │  │                                                             │  │  │
│   │  │   ┌───────────────────────────────────────────────────┐    │  │  │
│   │  │   │ [◉ ti-user]  请输入用户名或邮箱            👁    │    │  │  │
│   │  │   └───────────────────────────────────────────────────┘    │  │  │
│   │  │    ↑ prefix 28px wrapper / 20px 图标 / 文字 15px #0f172a    │  │  │
│   │  │                                                             │  │  │
│   │  │   ┌───────────────────────────────────────────────────┐    │  │  │
│   │  │   │ [🔒 ti-lock] 请输入密码                   👁     │    │  │  │
│   │  │   └───────────────────────────────────────────────────┘    │  │  │
│   │  │                                                             │  │  │
│   │  │   ☑ 记住我              [🔑 ti-key] 忘记密码？            │  │  │
│   │  │   ↑ el-checkbox CSS 勾    ↑ 13px 图标 + 5px gap            │  │  │
│   │  │                                                             │  │  │
│   │  │   ┌───────────────────────────────────────────────────┐    │  │  │
│   │  │   │        [🚪 ti-login]  立即登录                   │    │  │  │
│   │  │   └───────────────────────────────────────────────────┘    │  │  │
│   │  │    ↑ 46px 高 / 16px 白色图标 + 8px gap / 135° 蓝→紫渐变   │  │  │
│   │  │                                                             │  │  │
│   │  │     还没有账号？ [👤+ ti-user-plus] 注册新账户              │  │  │
│   │  └─────────────────────────────────────────────────────────────┘  │  │
│   └────────────────────────────────────────────────────────────────┘  │
│                                                                       │
│   [忘记密码弹窗 .future-dialog 400px]                                 │
│    重置密码 (20px)                                                    │
│    我们将向您的邮箱发送恢复链接。(14px)                                 │
│    [✉ ti-mail] 请输入您的注册邮箱                                     │
│                            [取消]  [✈ ti-send 发送链接]                │
│                                                                       │
│   [注册弹窗 .future-dialog 450px]                                     │
│    创建账户 (20px)                                                    │
│    [◉ ti-user] 设置用户名                                             │
│    [✉ ti-mail] 电子邮箱                                               │
│    [🔒 ti-lock] 设置密码                            👁                 │
│    [🔒✓ ti-lock-check] 确认密码                       👁                 │
│    ☑ 我已阅读并同意用户协议与隐私政策                                  │
│                            [放弃]  [👤+ ti-user-plus 立即注册]         │
└──────────────────────────────────────────────────────────────────────┘
```

### 5.2 区块顺序（**完全不变**，前端只需原地换图标）

1. `.future-bg`（背景图）
2. `.glass-interface`
   - **左**：`.brand-display`（logo + 特性条） → `.system-status`
   - **右**：`.auth-header` → 表单（用户名 → 密码 → 操作行 → 主按钮） → `.auth-footer`
3. 弹窗（忘记密码 / 注册），`append-to-body`

### 5.3 移动端（`max-width: 480px`）

- `.interface-left` **整体 `display:none`** ⇒ **特性条（#1–#4）不渲染**，其图标自然消失。
- ⚠️ **不得**为此在右侧表单区补一个图标位（PM §3.5 明示）。
- 弹窗输入框图标 20px 在 400px/450px 宽弹窗内正常（实测输入框高 42px，图标 20px 居中偏差 0.00px）。

---

## 6. 颜色令牌对照表（**零新增色值**）

| 用途 | 值 | 来源 | 实测解析值 |
|---|---|---|---|
| 输入框前缀图标（常态） | `#64748b` | 现有 `.input-icon` | `rgb(100,116,139)` |
| 输入框前缀图标（聚焦） | `var(--action-primary)` | 现有 `:focus-within .input-icon` | `rgb(28,116,233)` ⚠️ 蓝 |
| 特性条 tag 图标 | `#e2e8f0` | 现有 `.feature-tag` 文字色 | `rgb(226,232,240)` |
| 特性条 tag 图标（hover） | `var(--f-primary)` | 现有 `.feature-tag:hover .tag-dot` | `rgb(102,126,234)` |
| 系统状态图标 | `#94a3b8` | 现有 `.status-item` 文字色 | `rgb(148,163,184)` |
| 主按钮内图标 | `#ffffff` | 现有 `.primary-btn` 文字色 | `rgb(255,255,255)` |
| 链接前缀图标 | `var(--action-primary)` | 现有 `.future-link` | `rgb(28,116,233)` |
| 弹窗输入框前缀图标 | `#7b8798` | element-plus 默认前缀色（实测） | `rgb(123,135,152)` |

> 📌 **所有图标统一 `color: currentColor`（继承）**，不写死 `color`。唯一例外是弹窗输入框前缀沿用 element-plus 默认色 `#7b8798`（现有行为，不改）。

---

## 7. ⚠️ 本卡发现的 3 个真实缺陷（**需同轮修，否则前端照做会踩空**）

### 7.1 🔴 **现有 18 码位子集渲染 `ti-user` 等新图标 = 完全空白**

**实测（决定性证据）**：用**仓库现有的 18 码位子集字体**（`frontend/public/fonts/tabler-icons-subset.woff2`）渲染 `ti-user`（`\eb4d`）：

```
仓库现有 18 码位子集 → ti-user 墨迹像素数 = 0   ← 完全空白
T2 档 33 码位子集      → ti-user 墨迹像素数 = 67  ← 正常渲染
```

⇒ **前端必须先按 PM §4.3 把子集扩到 T2（33 码位），再在 Login.vue 里用 `ti-*`**，否则 9 个必放位**全部空白**（与 `ti-alert` / `ti-brand-ai` 同类事故）。

**验收顺序（前端必守）**：
1. 先扩子集（三处同改，见 §9.1）→ 实测字体含 33 个码位
2. 再改 `Login.vue` 引用 `ti-*`
3. **顺序反了 ⇒ 登录页 9 个图标全空白**

### 7.2 🟡 `ti-lock-check` 墨迹中心比 `ti-lock` 低 **1.75 px**

见 §3.4。**建议不微调**（20px 下肉眼不可辨），若前端要极致对齐可对确认密码框图标单独 `translateY(-1px)`。

### 7.3 🟡 `ti-seo` 是**字母形**（墨迹高仅 6.00px @14px），与另两枚 tag 图标不等高

见 §3.1.1。**已给方案 A/B 两选项**，不阻塞实现。

> **以上 3 项均不构成"与 PM 口径冲突"**：① 是实施顺序约束；② 是可忽略的亚像素级偏差；③ 是 designer 在 PM 给定的尺寸档位内的细化（PM §2.4 明示"designer 细化"）。**故本卡不写阻塞说明，判定为可交付。**

---

## 8. 明确「不另起一套插画风」

| 维度 | 现有登录页 | 本方案 | 判定 |
|---|---|---|---|
| 图标语言 | element-plus 实心填充 | **tabler 2px 线性** | ⚠️ **由实心变线性 = 风格变更** —— 见下方说明 |
| 与品牌主视觉关系 | `Autograph.ai` 渐变插画（琥珀/砖红/玫红/青绿） | 品牌主视觉**完全不动** | ✅ 不冲突 |
| 与玻璃拟态关系 | `backdrop-filter: blur` 卡片 | 线性细描边在毛玻璃上**更清晰** | ✅ 提升 |
| 与主按钮关系 | `135deg` 蓝→紫渐变 + 白色文字 | **白色线性图标** + 白色文字 | ✅ 同语境 |
| 是否引入新插画风 | —— | **❌ 无**：全部 tabler 官方单色线性 | ✅ 合规 |

> **关于「实心 → 线性」的风格变更**（designer 主动声明，避免前端误判为 bug）：
> 登录页左侧品牌主视觉是**插画**，右侧表单区是**功能区**。功能区的图标语言由**输入框控件**决定 —— element-plus 的输入框/按钮/复选框**全是线性细描边**风格。
> ⇒ 把输入框前缀图标从**实心**换成**线性**，实际上是**回归输入框控件自身的语言**，让前缀图标与同一行的输入框边框、复选框勾**同属一套线性体系**。
> 实测佐证：`ti-user` 与 element-plus `User` 的**墨迹占比比值 1.03**（§1.5b）⇒ 视觉重量几乎不变，**不会有"突然变轻"的割裂感**。
> ⇒ 判定：**这是收敛而非另起一套**，符合 PM 硬约束 2。

---

## 9. 前端可直接执行的改动清单

### 9.1 步骤 ①（**必做，先于步骤 ②**）：子集扩展 —— 三处同改

**文件**：`frontend/src/styles/tabler-icons-subset.css`

| 改哪 | 做什么 | 附注 |
|---|---|---|
| ① 码位 | 从官方全量 CSS 取码位 | **PM §9 已给全部 43 个码位，直接取用，不必再上网查** |
| ② 字体 | `pyftsubset` 重生成 woff2/woff | `--layout-features=` **必须置空**；`--flavor=woff2` 需 brotli |
| ③ CSS 规则 | 补 15 条 `.ti-<name>:before { content: "\xxxx" }` | 复用 18 个**不动**；新增 **P0 10 条 + FIX 5 条 = 15 条** |

**新增 15 条规则（完整内容，码位已 PM 实测）**：

```css
/* —— P0 必放 10 个 —— */
.ti-user:before { content: "\eb4d"; }
.ti-lock:before { content: "\eae2"; }
.ti-mail:before { content: "\eae5"; }
.ti-seo:before { content: "\f26b"; }
.ti-clipboard-check:before { content: "\ea6c"; }
.ti-key:before { content: "\eac7"; }
.ti-login:before { content: "\eba7"; }
.ti-user-plus:before { content: "\eb4b"; }
.ti-send:before { content: "\eb1e"; }
.ti-lock-check:before { content: "\f926"; }
/* —— FIX 存量缺口 5 个 —— */
.ti-check:before { content: "\ea5e"; }
.ti-info-circle:before { content: "\eac5"; }
.ti-inbox:before { content: "\eac4"; }
.ti-alert-triangle:before { content: "\ea06"; }
.ti-dashboard:before { content: "\ea87"; }
```

> 同步更新该文件**头部注释**里的「18 个 / 4,272 B」为「**33 个 / 7,108 B**」。

**目标体积**：T2 档 woff2 **≈ 7,108 B**（本卡独立复测字节级一致）。即使 P1 全开也仅 9,352 B。

**同轮必须修的存量缺陷**（PM §6，**不改则下游差集验收必红**）：

| 文件 | 改动 |
|---|---|
| `frontend/src/components/Toast.vue:30` | `ti-alert` → **`ti-alert-triangle`**（`ti-alert` 官方不存在，当前渲染空白） |
| `frontend/src/styles/tabler-icons-subset.css` | 补 `ti-check` / `ti-info-circle` / `ti-inbox` / `ti-alert-triangle` / `ti-dashboard` 5 个码位 |
| `frontend/src/components/EmptyState.vue:4` | `ti-inbox` 码位补齐后即自动生效（**无需改代码**） |

> ⚠️ **子集差集比对口径**：按「图标类名」比对，**排除** `ti-select` / `ti-platform` / `ti-platform-progress` 三个 CSS 类名假阳性（PM §6.3）。

### 9.2 步骤 ②：`frontend/src/views/Login.vue` 模板改动

| 行号 | 现状 | 改为 | 用哪个类名 |
|---|---|---|---|
| **22** | `<div class="tag-dot"></div>` | `<span class="ti ti-seo feature-tag-icon" aria-hidden="true"></span>` | `ti-seo`（**20px**，见 §3.1.1） |
| **26** | `<div class="tag-dot"></div>` | `<span class="ti ti-sparkles feature-tag-icon" aria-hidden="true"></span>` | `ti-sparkles`（14px） |
| **30** | `<div class="tag-dot"></div>` | `<span class="ti ti-clipboard-check feature-tag-icon" aria-hidden="true"></span>` | `ti-clipboard-check`（14px） |
| **38** | `<div class="status-indicator"></div>` | **保持**（绿点是语义化的"在线"，不是图标位）＋ 可选加 `ti-activity` | `ti-activity`（14px，P1） |
| **75** | `<el-icon class="input-icon user-icon"><User /></el-icon>` | `<span class="ti ti-user input-icon user-icon" aria-hidden="true"></span>` | `ti-user`（20px） |
| **93** | `<el-icon class="input-icon lock-icon"><Lock /></el-icon>` | `<span class="ti ti-lock input-icon lock-icon" aria-hidden="true"></span>` | `ti-lock`（20px） |
| **103-105** | `<span class="future-link" @click="showForgotPassword">忘记密码？</span>` | 内嵌 `<span class="ti ti-key" aria-hidden="true"></span>` | `ti-key`（13px） |
| **113** | `<span v-if="!loading">立即登录</span>` | `<template v-if="!loading"><span class="ti ti-login" aria-hidden="true"></span><span>立即登录</span></template>` | `ti-login`（16px） |
| **120** | `<span class="future-link bold" @click="showRegister">注册新账户</span>` | 内嵌 `<span class="ti ti-user-plus" aria-hidden="true"></span>` | `ti-user-plus`（13px） |
| **142** | `<el-icon><Message /></el-icon>` | `<span class="ti ti-mail dialog-input-icon" aria-hidden="true"></span>` | `ti-mail`（20px） |
| **151** | `发送链接` 按钮文本 | 前置 `<span class="ti ti-send" aria-hidden="true"></span>` | `ti-send`（14px） |
| **182** | `<el-icon><User /></el-icon>` | `<span class="ti ti-user dialog-input-icon" aria-hidden="true"></span>` | `ti-user`（20px） |
| **193** | `<el-icon><Message /></el-icon>` | `<span class="ti ti-mail dialog-input-icon" aria-hidden="true"></span>` | `ti-mail`（20px） |
| **206** | `<el-icon><Lock /></el-icon>` | `<span class="ti ti-lock dialog-input-icon" aria-hidden="true"></span>` | `ti-lock`（20px） |
| **219** | `<el-icon><Lock /></el-icon>` | `<span class="ti ti-lock-check dialog-input-icon" aria-hidden="true"></span>` | `ti-lock-check`（20px） |
| **241** | `立即注册` 按钮文本 | 前置 `<span class="ti ti-user-plus" aria-hidden="true"></span>` | `ti-user-plus`（14px） |
| **258** | `import { User, Lock, Message } from "@element-plus/icons-vue";` | **删除该 import**（三个组件全部不再使用） | —— |
| **114** | `<div v-else class="spinner"></div>` | **保持不变**（同意 PM §3.6，不用 `ti-refresh`） | —— |

### 9.3 步骤 ③：`frontend/src/views/Login.vue` 样式改动

| 位置 | 动作 |
|---|---|
| `.tag-dot`（第 594-599 行） | **删除** |
| `.feature-tag:hover .tag-dot`（第 601-604 行） | **删除**，改为 `.feature-tag:hover .feature-tag-icon { color: var(--f-primary); }` |
| `.icon-wrapper`（第 743 行） | **不动**（28×28 容器，已实测完美居中） |
| `.input-icon`（第 752 行） | **不动**（20px + `#64748b`），聚焦规则（第 757 行）**不动** |
| **新增** | `.feature-tag .feature-tag-icon { font-size: 14px; color: #e2e8f0; }` ＋ `.feature-tag .feature-tag-icon.ti-seo { font-size: 20px; }`（或改用 §3.1.1 方案 B：统一 14px） |
| **新增** | `.future-link { display: inline-flex; align-items: center; gap: 5px; }`（改现有 `.future-link` 第 760 行块，追加这 3 条）＋ `.future-link .ti { font-size: 13px; }` |
| **新增** | `.primary-btn { gap: 8px; }`（追加进第 680 行块）＋ `.primary-btn .ti { font-size: 16px; }` |
| **新增** | `.dialog-input-icon { font-size: 20px; color: #7b8798; margin-right: 8px; }` |
| **新增** | `.status-item .ti { font-size: 14px; }`（若启用 `ti-activity`） |
| **新增（全局）** | `.ti { display: inline-block; vertical-align: middle; }` —— 放 `frontend/src/styles/tabler-icons-subset.css` 的 `.ti` 规则里更合适（全局生效） |

### 9.4 步骤 ④：全局 `.ti` 规则加固（`frontend/src/styles/tabler-icons-subset.css`）

现有 `.ti` 规则已有 `line-height:1` 等，**追加**：

```css
.ti {
  /* ...existing... */
  display: inline-block;      /* 新增：保证 inline 场景基线正确 */
  vertical-align: middle;     /* 新增 */
}
```

### 9.5 ❌ 明确**不要**做的

| 不要做 | 理由 |
|---|---|
| 不要改 `.input-icon` 的 `font-size` / `color` | 现有 20px + `#64748b` 已实测完美，换档会破坏与 42px 输入框的比例 |
| 不要给输入框前缀新建 `.ti-user-icon` 之类新类 | 会绕过 `.input-icon` 的 `!important` 颜色规则 ⇒ 聚焦态失效 |
| 不要用 `ti-eye`/`ti-eye-off` 替换密码框眼睛 | 眼睛是**可点击切换控件**，`ti-eye` 是纯字形，替换会丢功能 |
| 不要用 `ti-check` 替换 checkbox 勾 | element-plus 勾是 CSS `::after` 边框旋转，替换属侵入式改造 |
| 不要在输入框前缀**再加**一个 `ti-eye`/`ti-lock` | 违反"一位置一图标" |
| 不要动 `.logo-contain` / `.logo-ring` / `.floating-orb` | 品牌主视觉，本轮不动（PM 硬约束 7） |
| 不要动 `login-bg.*` / `logo2.*` / `Autograph.ai.*` 三张图 | PERF-IMG-01 已优化，动了会破 image 预算 |
| 不要给 `ti-select`/`ti-platform`/`ti-platform-progress` 加码位 | CSS 类名假阳性（PM §6.3） |
| 不要链 jsdelivr 全量字体 | +1.05 MB，直接破预算 |
| 不要在移动端补特性条图标位 | `.interface-left` 在 ≤480px 整体隐藏 |
| 不要给图标加渐变/填充/阴影 | 违反 tabler 单色线性语言 |

---

## 10. 验收清单（前端自测可用）

| # | 验收项 | 期望值 |
|---|---|---|
| 1 | 子集字体码位数 | **33**（`fontTools` 实测） |
| 2 | 子集 woff2 体积 | **≈ 7,108 B**（±数十字节） |
| 3 | 登录页 `ti-*` 引用数 | ≥ 9（必放位全覆盖） |
| 4 | 每个 `ti-*` 的 `::before` content | **非 `none`**（防空白回归 —— §7.1） |
| 5 | `document.fonts.check('20px tabler-icons')` | `true` |
| 6 | 聚焦输入框时前缀图标 color | `rgb(28,116,233)`（= `var(--action-primary)`） |
| 7 | 聚焦时输入框 `box-shadow` | `0 0 0 2px var(--action-primary), 0 4px 12px rgba(102,126,234,.15)` |
| 8 | 图标中心与相邻文字中心 Y 偏差 | **≤ 0.5 px** |
| 9 | 图标↔文字间距 | tag **6px** / 按钮 **8px** / 链接 **5px** |
| 10 | 一位置一图标 | 无 element-plus 与 `ti-*` 同位并存 |
| 11 | 密码框眼睛仍可点击切换 | `show-password` 仍生效 |
| 12 | 子集差集 | 空（按图标类名口径，排除 3 个假阳性） |
| 13 | 移动端 ≤480px | 特性条不渲染，表单正常 |
| 14 | `monitor-performance.js` 的 `budgetBreakdown.font` | **由 0 变为非 0**（登录页开始真实加载字体） |

---

## 11. 给下游（frontend `t_177ad8e3`）的三条硬指令

1. **顺序不可颠倒**：先扩子集（T2 33 码位）→ 再改 `Login.vue`。反了则 9 个必放位**全部空白**（§7.1 实测：现有 18 码位子集渲染 `ti-user` 墨迹像素 = **0**）。
2. **复用现有类名，不要新造**：`.icon-wrapper` / `.input-icon` / `.feature-tag` / `.future-link` / `.primary-btn` **一律沿用**，只加 `ti-*` 与必要的修饰类（`.feature-tag-icon` / `.dialog-input-icon`）。
3. **颜色一律 `currentColor` 继承，零新增色值**；**三处必须保留的 element-plus 元素**（密码眼睛、checkbox 勾、loading spinner）**不得替换**（§2.3）。

---

## 12. 本卡自测记录（全部实跑，非引述）

| # | 实测项 | 方法 | 结果 |
|---|---|---|---|
| 1 | 43 个 `ti-*` 码位存在性 | 官方全量 CSS 5,377 条正则命中 | **ABSENT = []**，码位与 PM §9 完全一致 |
| 2 | 子集 T0/T1/T2/T3 体积 | `fontTools.subset`（等价 pyftsubset） | 4,264 / 6,348 / **7,108** / 9,352 B |
| 3 | 现有 18 码位子集渲染 `ti-user` | Canvas 光栅化墨迹计数 | **0 像素（空白）** ← §7.1 决定性证据 |
| 4 | T2 子集渲染 `ti-user` | 同上 | **67 像素（正常）** |
| 5 | 全部 19 个 P0/FIX 图标字形 | Canvas 光栅化 → **ASCII art 逐个目视确认** | 形状与语义一致（`ti-seo` = "SEO" 字母、`ti-clipboard-check` = 剪贴板+勾、`ti-lock-check` = 锁+勾） |
| 6 | 26 个图标墨迹盒 + 中心偏移 | Canvas @DPR=4 | 中心偏移 ≤ **0.25 px**（`ti-lock-check` 除外 = 1.75 px） |
| 7 | element-plus vs tabler 墨迹重量 | Canvas 光栅化占比 | `ti-user` 1.03 / `ti-lock` 1.20 / `ti-mail` 1.66 |
| 8 | CSS 变量实际解析值 | vite dev server + `getComputedStyle` | `--action-primary` = **rgb(28,116,233)**（⚠️ 蓝） |
| 9 | 登录页聚焦态图标色 | 真实鼠标点击 + 计算样式 | `rgb(28,116,233)` ✅ 与 `--action-primary` 一致 |
| 10 | 聚焦环实际生效 | 真实点击（需关闭 transition，否则后台标签页 rAF 冻结导致过渡不推进） | `0 0 0 2px rgb(28,116,233), 0 4px 12px rgba(102,126,234,.15)` ✅ |
| 11 | `ti-*` 在 28px wrapper 内居中 | `getBoundingClientRect` | 中心偏差 **0.00 px**（水平+垂直） |
| 12 | 图标右缘到文字左缘 | 实测 | **14 px**（与现状一致，零布局位移） |
| 13 | tag 内图标↔文字间距 | 实测 | **6 px** ✅（`.feature-tag` 已有 gap，无需新增） |
| 14 | 链接 inline vs inline-flex | 实测对比 | inline: 间距 0 / 偏差 −0.5px；**inline-flex: 间距 5 / 偏差 0.00** |
| 15 | 按钮内 `ti-login@16` 对齐 | 实测 | 中心偏差 **0.00 px** |
| 16 | 弹窗输入框前缀实测 | 打开注册弹窗 | 现有裸 `el-icon` = 14px / `#7b8798`；输入框高 42px |
| 17 | 弹窗 checkbox 实测 | 打开注册弹窗 | **18px**（Login.vue `:deep` 覆盖生效） |
| 18 | 密码眼睛渲染条件 | 输入密码值后观察 DOM | 仅当**有值**时渲染（`showPwdVisible` computed）；14px / `#7b8798` |
| 19 | checkbox 勾的实现 | `::after` 计算样式 | CSS 边框旋转，**非图标** |
| 20 | 现有 `ti-*` 引用审计 | `grep` 去注释去假阳性 | 真实引用 22 个；CSS 类名假阳性 3 个 |
| 21 | E2E 测试是否断言图标 | `e2e/auth.spec.ts` + `smoke.spec.ts` 检索 | **无任何图标断言** ⇒ 本次改动**不会破坏现有 E2E** |

> ⚠️ **测量方法说明**：浏览器自动化标签页处于 `visibilityState: hidden` 状态，`requestAnimationFrame` 被冻结 ⇒ CSS transition **不推进**。本卡所有「过渡后终态」测量均在**注入 `transition:none !important`** 后复测，避免读到过渡中间值（如第 10 项：初测读到未推进的过渡值，复测后确认终态正确）。

---

## 13. 产出路径

- **本文档**：`docs/handoff/from-lingxiao/perf-login-icon-视觉方案-2026-11-07.md`
- **上游口径**：`docs/handoff/from-lingxiao/perf-login-icon-口径清单-2026-11-07.md`
- **待前端实现**：见 §9（改动清单）

---

## 附：本文档未改动任何代码

本卡为 **designer 视觉方案**产出，**未修改** `frontend/src/` 下任何文件（`git status frontend/src frontend/public` 为空）。
所有测量均为只读 + 临时探针（探针文件已删除），仓库无残留。
