# 「深空霓虹 / Deep-Space Neon」设计规范

> Autograph.ai 全站 UI 设计系统 · v1.0 · 2026-08-03
>
> 本文档是「未来科技感」UI 重构后的**唯一设计事实来源**，涵盖色板、令牌、组件用法与主题机制。
> 所有新页面/组件必须遵循本规范；修改样式时优先改令牌层，而非散落的具体选择器。

---

## 目录

1. [设计理念](#1-设计理念)
2. [色彩系统](#2-色彩系统)
3. [设计令牌（Tokens）](#3-设计令牌tokens)
4. [Element Plus 换肤](#4-element-plus-换肤)
5. [核心组件规范](#5-核心组件规范)
6. [质感与特效](#6-质感与特效)
7. [主题机制（明/暗双主题）](#7-主题机制明暗双主题)
8. [工具类速查](#8-工具类速查)
9. [开发指南 / 常见问题](#9-开发指南--常见问题)

---

## 1. 设计理念

**「深空霓虹」** 以 AI/GEO（生成引擎优化）产品调性为核心：

- **深空蓝黑** 为主背景（非纯黑），营造"数据深空"的沉浸感
- **霓虹青 + 品牌紫** 双色渐变，传递 AI 的能量感与科技感
- **玻璃拟态（Glassmorphism）** + 半透明霓虹描边，层次轻盈通透
- **微辉光（Glow）** 用于交互反馈，让操作有"能量流动"的感知
- **等宽数字** 突出数据的专业感

设计关键词：`深空` `霓虹` `玻璃` `辉光` `网格` `极光`

---

## 2. 色彩系统

### 2.1 品牌核心色

| 色板 | 色值 | 用途 |
|---|---|---|
| **霓虹青（主色）** | `#00f0ff` | 主交互、激活态、辉光、焦点 |
| 霓虹青-亮 | `#5ef7ff` | hover 提亮 |
| 霓虹青-暗 | `#00c2d1` | 浅色主题下的主色（保证对比度） |
| **品牌紫（副色）** | `#7b61ff` | 品牌渐变副色、品牌标识 |
| 品牌紫-亮 | `#a78bfa` | hover 提亮 |
| 品牌紫-暗 | `#5b3df0` | 深色下渐变起点 |

### 2.2 品牌主渐变

```
青 → 紫：linear-gradient(135deg, #00f0ff 0%, #7b61ff 100%)
```

用于 Logo、标题、激活态、主按钮、进度条、图表高光。

### 2.3 深空背景色阶（暗色主题）

| 令牌 | 色值 | 用途 |
|---|---|---|
| `--space-bg-deep` | `#05070f` | 最深层（页面最底） |
| `--space-bg-base` | `#0a0e1a` | 页面主背景 |
| `--space-bg-elev` | `#0f1526` | 抬升层（卡片底） |
| `--space-bg-panel` | `#141b30` | 面板层 |
| `--space-bg-hover` | `#1a2340` | hover 层 |
| `--space-bg-active` | `#1f2b4d` | active 层 |

### 2.4 深空文字色阶

| 令牌 | 色值 | 用途 |
|---|---|---|
| `--space-text-primary` | `#e8edf7` | 主文字 |
| `--space-text-regular` | `#b8c0d4` | 常规文字 |
| `--space-text-secondary` | `#7f8aa3` | 次要文字 |
| `--space-text-placeholder` | `#4a5468` | 占位文字 |
| `--space-text-disabled` | `#3a4254` | 禁用文字 |

### 2.5 语义色（功能色）

| 用途 | 色值 |
|---|---|
| 成功 Success | `#10b981` |
| 警告 Warning | `#f59e0b` |
| 危险 Danger | `#f471b5 → #e11d48`（渐变） |
| 信息 Info | `#7b61ff`（品牌紫） |

### 2.6 平台品牌色（保持不变）

微信 `#07C160` · 微博 `#E6162D` · 知乎 `#0084FF` · 头条 `#FF6B35` · 小红书 `#FF2442` · 抖音 `#000000` · B站 `#00A1D6` · 快手 `#FF6600`

---

## 3. 设计令牌（Tokens）

### 3.1 令牌文件位置

**唯一事实来源**：`frontend/src/styles/themes/neon-theme.css`

> 它在 `styles/index.css` 中**最后加载**，通过 CSS 变量覆盖历史样式（tokens/colors.css、design-system/、themes/dark-unified.css 等）。
> **改样式先改这里**，不要散落修改具体组件选择器。

### 3.2 霓虹核心令牌

```css
/* 品牌色 */
--neon-primary: #00f0ff;              /* 霓虹青 */
--neon-primary-rgb: 0, 240, 255;      /* 供 rgba() 使用 */
--neon-primary-light: #5ef7ff;
--neon-primary-dark: #00c2d1;
--neon-primary-dim: rgba(0, 240, 255, 0.12);

--neon-secondary: #7b61ff;            /* 品牌紫 */
--neon-secondary-rgb: 123, 97, 255;
--neon-secondary-light: #a78bfa;
--neon-secondary-dark: #5b3df0;
--neon-secondary-dim: rgba(123, 97, 255, 0.12);

/* 渐变 */
--neon-gradient: linear-gradient(135deg, #00f0ff 0%, #7b61ff 100%);
--neon-gradient-soft: linear-gradient(135deg, rgba(0,240,255,.15) 0%, rgba(123,97,255,.15) 100%);
--neon-gradient-line: linear-gradient(90deg, #00f0ff 0%, #7b61ff 50%, #00f0ff 100%);
```

### 3.3 玻璃拟态令牌

```css
--glass-bg-dark: rgba(15, 21, 38, 0.72);        /* 深色玻璃 */
--glass-bg-dark-strong: rgba(10, 14, 26, 0.88); /* 深色玻璃-强 */
--glass-bg-light: rgba(255, 255, 255, 0.72);    /* 浅色玻璃 */
--glass-bg-light-strong: rgba(255,255,255,0.88);/* 浅色玻璃-强 */
--glass-blur: 18px;                              /* 模糊半径 */
```

### 3.4 辉光阴影令牌

```css
--glow-primary: 0 0 20px rgba(0,240,255,.35), 0 0 40px rgba(0,240,255,.12);
--glow-primary-soft: 0 0 12px rgba(0,240,255,.22);
--glow-primary-strong: 0 0 30px rgba(0,240,255,.5), 0 0 60px rgba(0,240,255,.2);
--glow-secondary: 0 0 20px rgba(123,97,255,.35), 0 0 40px rgba(123,97,255,.12);
--glow-text: 0 0 8px rgba(0,240,255,.6);                       /* 文字发光 */
--glow-card-hover: 0 8px 32px rgba(0,240,255,.14), 0 0 0 1px rgba(0,240,255,.25);
```

### 3.5 深空边框令牌

```css
--space-border-base: rgba(0, 240, 255, 0.10);    /* 基础描边 */
--space-border-light: rgba(0, 240, 255, 0.06);   /* 弱描边 */
--space-border-strong: rgba(0, 240, 255, 0.22);  /* 强描边（hover） */
--space-border-neutral: rgba(255, 255, 255, 0.06);/* 中性描边 */
```

### 3.6 字体令牌

```css
--font-mono-number: 'SF Mono', 'JetBrains Mono', 'Fira Code', Consolas, monospace;
/* 用于统计数字、数据展示，配合 font-variant-numeric: tabular-nums */
```

### 3.7 网格背景纹理

```css
--bg-grid-dark:  radial-gradient(circle at 1px 1px, rgba(0,240,255,.06) 1px, transparent 0);
--bg-grid-light: radial-gradient(circle at 1px 1px, rgba(123,97,255,.05) 1px, transparent 0);
/* 配合 background-size: 28px 28px 使用 */
```

---

## 4. Element Plus 换肤

全站 EP 组件（`el-button` / `el-table` / `el-dialog` / `el-form` / `el-tabs` 等 300+ 处）通过 CSS 变量**自动换肤**，无需逐页修改。

### 4.1 浅色主题（默认值）

```css
--el-color-primary: #00c2d1;        /* 浅色下用稍深的青保证对比度 */
--el-color-primary-light-3 ~ -9     /* 自动映射青色系 */
--el-color-primary-dark-2: #0095a3;
```

### 4.2 暗色主题（`html.dark`）

```css
--el-color-primary: #00f0ff;        /* 霓虹青 */
--el-bg-color: #141b30;             /* 组件底 */
--el-bg-color-page: #0a0e1a;        /* 页面底 */
--el-text-color-primary: #e8edf7;   /* 文字 */
--el-border-color: rgba(0,240,255,.12); /* 边框 */
/* … 完整映射见 neon-theme.css */
```

### 4.3 组件细节（已内置）

- **主按钮**：深色下深色文字保证对比 + hover 辉光 `var(--glow-primary)`
- **输入框**：深空底 + 聚焦时霓虹描边 + 软辉光
- **表格**：深空透明底 + 行 hover 霓虹高亮（`rgba(0,240,255,.06)`）
- **卡片**：深色玻璃拟态 + hover 边框发光
- **对话框**：深空玻璃 + 青紫渐变头部
- **Tabs**：激活项文字发光 + 渐变 active-bar
- **进度条**：青紫渐变填充

---

## 5. 核心组件规范

### 5.1 布局（Layout）

- **主背景**：深空渐变 + 28px 网格纹理 + 青紫极光晕（`Layout.vue` `.app-main`）
- **侧边栏**：深色玻璃 `rgba(10,14,26,.78)` + 右侧 1px 霓虹描边
- **顶栏**：深色玻璃 `rgba(10,14,26,.72)` + 底部青紫渐变线
- 保留 Electron 桌面端 `-webkit-app-region: drag` 拖拽区

### 5.2 侧边栏菜单（Sidebar）

- **默认**：文字 `--space-text-secondary`，圆角 12px
- **hover**：`rgba(0,240,255,.06)` 底 + 内描边 + 图标微旋转
- **激活态**：
  - 左侧 3px 青紫渐变光条（带辉光）
  - 青紫渐变填充底
  - 文字霓虹青 + 发光 `text-shadow`
  - 图标霓虹青 + drop-shadow

### 5.3 页面头部横幅（PageHeader）

每页顶部的渐变横幅，全站统一：

- **浅色**：青紫渐变 `#00c2d1 → #7b61ff`
- **深色**：深空底 + 左上青光晕 + 右下紫光晕 + 内描边 + 标题发光
- **头部统计卡**：深色玻璃 + 霓虹描边 + hover 发光

### 5.4 统计卡（StatCard / StatsCards）

- 深色玻璃底 + 1px 霓虹描边
- **顶部 4px 渐变彩条**（`--card-gradient`）
- hover：上浮 `translateY(-5px)` + 边框发光 `--glow-card-hover`
- **图标**：四色霓虹渐变（青/紫/绿/橙）+ 对应辉光
- **数字**：等宽字体 + hover 发光

四张卡固定配色（与图表一致）：
1. 霓虹青 `#00f0ff → #00c2d1`
2. 品牌紫 `#7b61ff → #5b3df0`
3. 翠绿 `#10b981 → #059669`
4. 橙黄 `#f59e0b → #d97706`

### 5.5 图表（ECharts）

- 折线：青 `#00f0ff` / 紫 `#7b61ff`，`shadowBlur: 10` 辉光 + 渐变面积
- 饼图：青 / 粉 `#f471b5` / 紫 / 绿
- 网格线：`rgba(0,240,255,.08)` 半透明
- tooltip：深空玻璃 `rgba(15,21,38,.92)` + 霓虹描边
- 跟随 `appStore.isDark` 自动切换文字/网格色

### 5.6 骨架屏

深色下 shimmer 颜色：`--el-skeleton-color: #1a2340` → `#141b30`

---

## 6. 质感与特效

### 6.1 玻璃拟态用法

```css
.glass-panel {
  background: var(--glass-bg-dark);
  backdrop-filter: blur(var(--glass-blur));
  -webkit-backdrop-filter: blur(var(--glass-blur));
  border: 1px solid var(--space-border-base);
}
```

### 6.2 辉光使用原则

| 场景 | 令牌 |
|---|---|
| 主按钮 hover | `--glow-primary` |
| 输入框聚焦 | `--glow-primary-soft` |
| 卡片 hover | `--glow-card-hover` |
| 激活文字/图标 | `--glow-text` |
| 强强调（品牌紫） | `--glow-secondary` |

> ⚠️ 辉光宜少而精，仅用于**交互反馈**和**激活态**，避免全屏滥用导致视觉疲劳。

### 6.3 动效

- 统一过渡：`0.3s cubic-bezier(0.4, 0, 0.2, 1)`
- hover 上浮：`translateY(-1px ~ -5px)`
- 图标交互：`scale(1.05 ~ 1.1)` 或 `rotate(5deg)`
- 遵循 `prefers-reduced-motion`，动画可降级

---

## 7. 主题机制（明/暗双主题）

### 7.1 切换原理

- 通过 `<html>` 上的 **`.dark` class** 切换（`appStore.setTheme()`）
- Cookie `theme` 持久化（`"light" | "dark"`）
- CSS 命中选择器：`html.dark` / `.dark` / `[data-theme="dark"]`（三套兼容）

### 7.2 编写双主题样式

```css
/* 浅色（默认） */
.my-card {
  background: rgba(255, 255, 255, 0.85);
  color: #303133;
}

/* 深色 */
.dark .my-card {
  background: var(--glass-bg-dark);
  color: var(--space-text-primary);
  border: 1px solid var(--space-border-base);
}
```

### 7.3 主题分工

- **暗色**：主打主题，"深空霓虹"完整体验，精心设计
- **浅色**：保留可用，主色用 `#00c2d1`（深青）保证对比度，融入青紫品牌元素

---

## 8. 工具类速查

定义于 `neon-theme.css`，可直接在模板中使用：

| 类名 | 作用 |
|---|---|
| `.neon-text` | 青紫渐变文字 |
| `.neon-glow-text` | 霓虹青发光文字（深色下） |
| `.mono-number` | 等宽数字（数据展示） |
| `.neon-border-card` | 霓虹描边卡片 + hover 发光 |
| `.tech-grid-bg` | 科技感网格背景层 |

示例：

```html
<div class="stat-value mono-number">1,234</div>
<h2 class="neon-text">GEO 分析</h2>
<div class="neon-border-card">...</div>
```

---

## 9. 开发指南 / 常见问题

### 9.1 新增一个页面/组件，怎么配色？

1. 背景/边框/文字 → 用深空色阶令牌（`--space-bg-*` / `--space-text-*` / `--space-border-*`）
2. 主交互/激活/按钮 → 交给 EP 换肤（用 `type="primary"` 即可），自定义处用 `--neon-primary`
3. 渐变标题/品牌元素 → `--neon-gradient`
4. 玻璃面板 → 玻璃令牌 + `--glass-blur`

### 9.2 想改全站主色？

只改 `neon-theme.css` 顶部的 `--neon-primary` / `--neon-secondary` 及其 RGB 变体，全站（含 EP 组件、图表、布局）自动跟随。

### 9.3 为什么旧文件（dark-unified.css 等）还在？

本次采用**渐进覆盖**策略：新令牌层（neon-theme.css 最后加载）覆盖历史样式，旧文件未删除，出问题可快速回退。后续可逐步清理，但不是必须。

### 9.4 浅色主题下主色为什么不是 `#00f0ff`？

`#00f0ff` 在浅色底上对比度不足（WCAG 不达标），浅色主题统一用 `#00c2d1`（深青）作为主交互色，深色主题才用 `#00f0ff`（霓虹青）。两者通过 `--el-color-primary` 的主题分支自动切换。

### 9.5 相关文件索引

| 内容 | 路径 |
|---|---|
| 核心令牌（唯一来源） | `frontend/src/styles/themes/neon-theme.css` |
| 样式注册入口 | `frontend/src/styles/index.css` |
| TS 令牌 | `frontend/src/config/design-tokens.ts`、`frontend/src/config/theme.ts` |
| 布局 | `frontend/src/layout/Layout.vue`、`components/Sidebar.vue`、`components/Navbar.vue` |
| 统计卡 | `frontend/src/components/StatCard.vue`、`views/Dashboard/components/StatsCards.vue` |
| 图表 | `frontend/src/views/Dashboard/components/ChartsSection.vue` |
| 页面头部 | `frontend/src/components/PageHeader.vue` + `styles/components/page-header.css` |
| 登录页 | `frontend/src/views/Login.vue` |

---

> 维护说明：本规范随「深空霓虹」重构（2026-08-03）建立。后续修改视觉体系时，请同步更新本文档与 `neon-theme.css`，保持"文档 ↔ 令牌"一致。
