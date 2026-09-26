# 设计系统契约 — 仪表盘可读性 + 中文用户信息重设计

> 本文档是仪表盘 ULW（可读性 / 用户信息）重设计的设计契约（单一真相源）。
> 所有 UI 颜色、间距、排版、组件原语必须追溯到这里，禁止散落临时值。
> 状态：本重设计的目标由 `src/test/dashboard-ulw-redesign.spec.ts` 的 RED→GREEN 测试锁定。

## 1. 设计方向：暖炭 / 墨色可读性（Warm Charcoal Readability）

现有仪表盘的问题是「近白底 + 近白卡片 + 低对比标签」导致表面层次与文字可读性不足。
本次引入一组语义化「墨色（ink）」表面与文字令牌，在保持暖白基底的同时，用清晰的
明暗台阶建立表面层级，用高对比文字保证 WCAG AA（正文 ≥ 4.5:1）。

原则：
- 只使用语义令牌（`--surface-*` / `--text-*` / `--action-*`），不新增散落十六进制。
- 深色主题保持连贯：同一令牌在 `html.dark` 下映射到深色表面 / 浅色文字。
- 不动摇全局 `--page-bg-*`（其它页面照旧），仅在仪表盘根容器作用域内下沉底色。

## 2. 语义调色板（Composed Palette）

| 令牌 | 浅色值 | 深色映射 | 用途 |
|------|--------|----------|------|
| `--surface-page` | `var(--color-bg-page)` | 同（深色反转） | 页面基底 |
| `--surface-sunken` | `#f2f4f7` | `var(--color-bg-page)` | 仪表盘下沉底色 / 卡片头部 |
| `--surface-card` | `var(--color-bg-base)` 白 | 同（深色反转） | 卡片表面 |
| `--surface-elevated` | `var(--color-bg-overlay)` 白 | 同（深色反转） | 悬浮 / 弹层表面 |
| `--text-ink` | `#172033` | `var(--color-text-primary)` | 主标题 / 数值（最高对比） |
| `--text-body` | `#475569` | `var(--color-text-regular)` | 正文 / 标签 |
| `--text-muted` | `#64748b` | `var(--color-text-secondary)` | 弱化说明文字 |
| `--action-accent` | `#2563eb` | `var(--color-info-400)` | 强调 / 可交互蓝 |

边界：`--border-default`（基础）与 `--border-subtle`（弱化）沿用现有语义令牌。

## 3. 排版（Typography）

沿用项目既有字号体系，仅用语义文字令牌提升对比，不新增字体：

- 页面标题 / 卡片标题：16–20px，`--text-ink`，`font-weight: 600–700`。
- 统计数值：20px，`--text-ink`，`font-weight: 700`。
- 统计标签：11–12px，`--text-muted`（不再用 `#8a97a8` 等低对比值）。
- 快捷操作项：图标 24px + 标签 12px，标签 `--text-body`。

## 4. 间距（Spacing）

网格一律使用项目 `l-grid` 响应式体系（`minmax(0, 1fr)` 流体网格，杜绝固定像素列宽与横向溢出）：

| 区块 | 桌面 | 平板 | 移动端 |
|------|------|------|--------|
| 统计卡片 `stats-grid` | `l-grid-cols-3 l-grid-desktop-3` | `l-grid-tablet-2` | `l-grid-mobile-1` |
| 快捷操作 `quick-actions` | `l-grid-cols-4 l-grid-desktop-4` | `l-grid-tablet-2` | `l-grid-mobile-2` |

卡片内部使用 4px/8px 基准（gap 12–16px、padding 14–16px、radius 10px，沿用现状）。

## 5. 仪表盘快捷操作原语（Quick Action Primitive）

- 容器：`data-testid="quick-actions"` + `l-grid` 响应式类。
- 每一项是真实 `<button type="button" role="button">`（键盘 / 屏幕阅读器可达）。
- 表面钩子：`data-action="<机器可读名>"`；中文可读标签放 `aria-label` 与文本内容。
- 交互状态：
  - hover：表面轻微抬升（`box-shadow` / 背景加深），仅用 `transform` 位移（非布局属性）。
  - active：按下时 `transform: scale(0.98)`。
  - focus-visible：可见焦点环（`outline`），浅色 `#2563eb` / 深色 `#60a5fa`。
  - reduced-motion：`transition` / `transform` 归零。

## 6. 账户菜单原语（Account Menu Primitive，Navbar）

- 触发：头像 + 用户名（用户名回退为中文「未登录用户」）。
- 菜单头部：紧凑身份区（头像 + 用户名），仅展示已有数据，不改数据契约。
- 菜单项（全部中文）：
  - 个人资料 → `goToProfile`（既有路由）
  - 系统设置 → `goToSettings`（既有路由）
  - 退出登录 → `handleLogout`（既有流程）
- 退出确认（ElMessageBox，中文）：
  - 正文包含「退出登录」；标题「退出登录确认」；
  - `confirmButtonText: "确定"`、`cancelButtonText: "取消"`。
- 交互：菜单项 hover 背景、active 按压、focus-visible 焦点环、reduced-motion 归零。

## 7. 状态 / 无障碍 / 减少动态（States / A11y / Reduced Motion）

- 所有可交互元素（快捷操作、用户菜单、导航控件）提供 hover / active / focus-visible。
- 焦点环使用 `:focus-visible`，不破坏鼠标点击的视觉。
- `@media (prefers-reduced-motion: reduce)`：关闭过渡与位移，保留功能性状态颜色。
- 图标使用项目既有 Tabler 图标类（`ti ti-*`），不使用 emoji 作图标。

## 8. 非目标（Out of Scope）

- 不改后端、路由、依赖、其它页面。
- 不做框架迁移 / 无关联重构。
- 不新增任何 `as any` / `@ts-ignore` / `@ts-expect-error`。

---

## 9. 全站浅/深主题可读性契约（Theme Contract，本重构）

> 单一真相源：`src/styles/theme-contract.css`。语义令牌在浅色与深色两个模式下都直接给出
> 显式十六进制值（不依赖下层 `--color-*` 重复令牌层），并由
> `src/test/theme-contract.spec.ts` 的可读性断言锁定。

### 9.1 状态源（State Source）

- 唯一规范浅/深状态：`html[data-theme="light" | "dark"]`。
- 同时保留 `html.dark` 类以兼容既有的 `.dark` 选择器主题层（`dark-unified.css` /
  `dark/*.css` 迁移完成前不可删除）。
- `ThemeSwitcher.vue` 与 `utils/theme-system.ts`（`updateBodyClasses`）统一写同一处
  `data-theme`，`system` 模式 / 持久化均遵循此单一来源。

### 9.2 语义令牌（两套模式）

| 令牌 | 用途 | 浅色 | 深色 |
|------|------|------|------|
| `--surface-page` | 页面基底 | `#f7f8fa` | `#0f1420` |
| `--surface-card` | 卡片表面 | `#ffffff` | `#1a2233` |
| `--surface-elevated` | 弹层/下拉表面 | `#ffffff` | `#232d40` |
| `--surface-sunken` | 下沉/头部底色 | `#f2f4f7` | `#0a0e16` |
| `--surface-overlay` | 遮罩 | `rgba(2,6,23,.55)` | `rgba(2,6,23,.6)` |
| `--text-strong` | 标题/数值 | `#111827` | `#f3f6fb` |
| `--text-primary` | 正文 | `#1f2937` | `#e2e8f0` |
| `--text-secondary` | 次级正文 | `#475569` | `#cbd5e1` |
| `--text-tertiary` | 辅助说明 | `#64748b` | `#94a3b8` |
| `--text-muted` | 弱化说明 | `#64748b` | `#94a3b8` |
| `--text-placeholder` | 占位符 | `#9ca3af` | `#64748b` |
| `--text-disabled` | 禁用 | `#9ca3af` | `#475569` |
| `--text-inverse` | 强调底上的反色 | `#ffffff` | `#0f172a` |
| `--border-strong/default/subtle` | 边框 | `#cbd5e1/#dbe2ec/#e6ebf3` | `#334155/#2b3648/#222c3c` |
| `--action-primary(-hover/-active/-focus)` | Google Blue | `#1a73e8/#1967d2/#1557b0/#1a73e8` | `#8ab4f8/#aecbfa/#669df6/#8ab4f8` |
| `--status-success/warning/danger/info` | 状态 | `#188038/#e37400/#d93025/#1a73e8` | `#81c995/#fdd663/#f28b82/#8ab4f8` |

WCAG 断言（`theme-contract.spec.ts`）：
- 正文令牌（`text-strong` / `text-primary` / `text-secondary`）相对 `surface-card` ≥ 4.5:1；
- 弱化 / 状态令牌相对 `surface-card` ≥ 3:1；
- 两套模式取值必须不同，且 `html[data-theme]` 切换会改变计算出的令牌值。

### 9.3 Element Plus 映射

`src/styles/themes/element-plus-overrides.css` 将 `--el-text-*` / `--el-bg-*` /
`--el-border-*` / `--el-fill-*` 与 `--el-table-*` / `--el-dialog-*` / `--el-input-*` /
dropdown / tabs / disabled / focus 统一映射到上面的语义令牌，使控制件在两套模式下均保持可读。

### 9.4 宽选择器清理

`themes/light.css` 原先用 `:not(.dark) p/span/div/label { color }` 全局强制正文色，
会污染组件自身强调/状态色。已替换为仅作用于 `#app` / `body` 与 `p` / `label` 的基座规则，
统计标签等弱色（`#8b92c4` 等）改用语义 `text-muted`。该文件目前未在 `index.css` 导入链路上
（经 `theme-base.css` 引用，而后者未加载），属遗留死代码，仅作一致性保留。

### 9.5 遗留债务（诚实记录）

- `themes/dark-unified.css`（→ `dark/*.css`）与 `pages/data-collection-dark-theme.css`、
  `components/dark-theme-unified.css` 仍以硬编码深色字面量与大量 `!important` 覆盖组件，
  且晚于 `element-plus-overrides.css` 加载，会优先于语义映射生效。迁移完成前保持兼容导入
  （不删除 `dark-unified.css` / `data-collection-dark-theme.css`）。
- 硬编码深色值（`#1f2937` / `#374151` / `#e5e7eb` 等）在深色模式下对比度尚可，暂不逐一替换。
- 页面级遗留样式（settings.css、stat-card.css 等的 `!important`）未在本轮全量迁移，
  属后续增量改进目标。
