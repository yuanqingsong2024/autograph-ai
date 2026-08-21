# 主题与 CSS 架构深度重构设计

## 状态

已确认，进入实施前设计阶段。

## 背景

当前前端主题样式已经完成第一轮变量化和重复规则清理，但仍存在多套主题机制并行、页面级暗色覆盖过多、`dark-unified.css` 体量过大等问题：

- `design-system/colors.css`、`tokens/colors.css`、`theme-base.css` 存在变量职责重叠。
- 主题状态同时使用 `html.dark`、`.dark`、`body.dark`、`[data-theme="dark"]` 等选择器。
- `dark-unified.css` 仍是大型单文件，混合 Element Plus 覆盖、组件规则、页面规则和可访问性规则。
- `data-collection-dark-theme.css` 等页面级覆盖用于解决 scoped 样式优先级问题，不能在未迁移组件样式前直接删除。

## 目标与非目标

### 目标

1. 建立唯一的语义化主题变量契约。
2. 保留当前视觉效果，优先做结构收敛而非视觉重做。
3. 将大型暗色主题文件拆成职责清晰、可独立验证的模块。
4. 逐步减少重复主题选择器和 `!important` 覆盖。
5. 在每个阶段保留可回滚点，并通过类型检查、构建和主题回归验证。

### 非目标

1. 本阶段不重新设计产品整体视觉风格。
2. 不一次性删除页面级覆盖文件。
3. 不改变主题偏好存储、系统主题监听和主题切换交互。
4. 不在没有对应组件迁移和回归验证时修改复杂页面布局。

## 设计原则

- **视觉基本不变**：颜色、层级、间距和交互保持现状，除非当前规则明显冲突。
- **单一来源**：新增样式只使用语义变量，不再新增独立颜色体系。
- **兼容优先**：旧变量先变为别名，消费者迁移完成后再删除。
- **分层覆盖**：基础变量 < Element Plus 主题 < 通用组件 < 页面例外。
- **小步验证**：每一组规则迁移后立即执行前端类型检查和生产构建。

## 目标架构

### 主题入口

`frontend/src/styles/index.css` 保持为唯一全局样式入口，但只负责按层级导入：

```text
styles/
├── design-system/
│   ├── colors.css          # 原始色板与语义变量
│   ├── typography.css
│   ├── shadows.css
│   └── glass.css
├── themes/
│   ├── light.css           # 亮色主题变量
│   ├── dark/
│   │   ├── variables.css   # 暗色语义变量
│   │   ├── element-plus.css
│   │   ├── components.css
│   │   ├── pages.css
│   │   ├── accessibility.css
│   │   └── index.css
│   └── theme-transition.css
├── components/
├── layout/
└── pages/
```

### 主题状态

- DOM 状态以 `html.dark` 为主选择器。
- 保留 `body.dark` 和 `data-theme` 的兼容行为，直到所有消费者迁移完成。
- `ThemeSystemManager` 继续负责：
  - 用户偏好加载与保存
  - 系统主题监听
  - `html/body` 状态更新
  - `meta[name="theme-color"]` 更新
- CSS 负责颜色和组件视觉，不再由多个 JavaScript 配置类重复写入同一套颜色变量。

### 变量层级

1. 原始色板：`--color-*`
2. Element Plus 兼容变量：`--el-*`
3. 语义变量：
   - `--surface-page`
   - `--surface-card`
   - `--surface-elevated`
   - `--text-primary`
   - `--text-secondary`
   - `--border-default`
   - `--action-primary`
   - `--status-success`
   - `--status-warning`
   - `--status-danger`
   - `--shadow-card`
   - `--glass-background`
4. 组件变量：如 `--collection-card-background`，仅在确有组件特有语义时使用。

旧的 `--theme-*`、`--page-*`、`--card-*`、`--button-*` 变量先映射到语义变量，避免一次性修改所有消费者。

## 实施阶段

### 阶段 A：主题契约收敛

1. 盘点实际加载的 CSS 文件和变量消费者。
2. 在 design-system 入口建立亮色和暗色语义变量。
3. 将旧变量转为兼容别名。
4. 统一 Element Plus 关键变量的映射。
5. 保持主题切换 JavaScript API 不变。

验收：类型检查、构建、主题变量快照测试通过；不删除页面覆盖。

### 阶段 B：拆分 dark-unified.css

按内容迁移，不改变规则值：

- `variables.css`：暗色变量和兼容映射
- `element-plus.css`：MessageBox、表单、表格、Dialog、Tooltip 等
- `components.css`：卡片、导航、统计卡片、标签、按钮
- `pages.css`：Dashboard、AI 生成、发布、设置等页面规则
- `accessibility.css`：高对比度、减少动画、打印和焦点样式

迁移完成后由 `themes/dark/index.css` 统一导入。旧入口保留为过渡文件，确认无重复加载后再删除或改为兼容入口。

### 阶段 C：页面覆盖收敛

优先处理数据采集页面：

1. 将 `CollectionForm`、`CollectionHistory`、`CollectionProgress` 的 scoped 样式改用语义变量。
2. 使用页面级覆盖只保留 Element Plus teleport、第三方组件和确实无法由 scoped 样式覆盖的规则。
3. 逐组删除 `data-collection-dark-theme.css` 中已无消费者的规则。
4. 再评估 `collection-form-themes.css` 和 `components/dark-theme-unified.css` 的合并或删除。

### 阶段 D：主题选择器和工具清理

1. 用统一选择器辅助层减少 `body.dark/html.dark/[data-theme]` 重复。
2. 删除未加载的孤儿主题文件，或将其有用内容迁移后删除。
3. 统计并持续降低 `!important` 和硬编码颜色。
4. 更新 CSS 架构文档和维护规范。

## 测试与验证

### 自动验证

每个阶段必须运行：

```bash
cd frontend
npx vue-tsc --noEmit
npm run build
```

后端相关改动运行：

```bash
cd backend
python3 -m pytest tests -q --disable-warnings
```

### 主题回归

- 亮色主题初始加载。
- 暗色主题初始加载。
- 亮色/暗色切换无明显布局抖动。
- MessageBox、Dialog、Tooltip、Table、Form 在两种主题下可读。
- DataCollection、AIGeneration、Publishing、Settings 核心页面无明显颜色或层级回归。
- `prefers-reduced-motion` 和打印样式保持有效。

## 风险与回滚

| 风险 | 控制措施 |
|---|---|
| CSS 导入顺序改变导致覆盖失效 | 每个模块迁移后保留旧入口并对比构建产物 |
| scoped 样式重新覆盖全局主题 | 先迁移组件变量，再删除页面覆盖 |
| Element Plus teleport 样式失效 | 将 Dialog/MessageBox/Tooltip 规则集中在 element-plus 层并保留 `:deep`/全局选择器 |
| 亮暗主题变量语义不一致 | 先建立兼容别名，不直接替换所有消费者 |
| 主题切换闪烁或布局抖动 | 保留现有 transition 和 layout-stability 文件，阶段末再合并 |

## 完成标准

本阶段完成不是以删除 CSS 行数为唯一指标，而以以下条件同时满足为准：

1. 主题变量有单一契约和清晰层级。
2. `dark-unified.css` 已按职责拆分并不重复加载。
3. 页面级暗色覆盖只保留有明确消费者的规则。
4. 主要页面亮暗主题视觉无明显回归。
5. 前端 `vue-tsc`、生产构建和后端全量测试通过。
6. 设计文档与代码结构一致，后续新增样式有明确放置位置。
