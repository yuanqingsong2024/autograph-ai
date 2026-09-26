# Autograph.ai 全局 UI 设计系统

版本：v1.1
适用范围：Dashboard、创作中心、SEO、GEO、设置、登录注册及通用组件

## 0. 已确认布局方案：整体居中，内容左对齐

所有业务页面采用“外层居中、内层左对齐”的结构：

```text
视口
└── page-track（默认 max-width: 1180px; margin-inline: auto）
    或 page-track page-track--wide（数据密集页 max-width: 1440px）
    └── page-content（width: 100%; text-align: left）
        ├── 标题/副标题：左对齐
        ├── 段落与表单：左对齐
        └── 卡片/表格/图表：从同一左边界开始排列
```

规则：

- `.page-track` 负责页面级宽度、居中和响应式 padding（唯一来源）。
- `.page-track--wide` 仅用于数据密集页（审计、多列表格等）；默认业务页用 1180。
- 内容组件不得再次设置页面级左右 padding 或独立 max-width。
- `text-align` 默认保持 `left`；只有登录欢迎页、空状态等明确的展示型区域才允许居中。
- Dashboard、创作中心、SEO、GEO、设置均使用同一轨道边界。
- 组件内部网格仍按内容需要使用 1/2/3/4 列，但网格整体从轨道左边界开始。
- App shell（`Layout.app-main`）只负责背景与滚动，不叠加业务垂直 padding。



Autograph.ai 面向 SEO/GEO 专业用户，核心体验是“研究关键词 → 生产内容 → 优化可引用性 → 追踪表现”。界面应优先保证信息密度、状态可读性和任务连续性，而不是装饰性堆叠。

设计原则：

- 内容优先：标题、任务状态、评分、趋势和下一步动作具有明确层级。
- 单一轨道：同一页面的标题、卡片、表格和图表共享同一内容边界。
- 令牌单源：组件只消费语义令牌，不直接写主题专属布局或颜色。
- 主题同构：浅色/深色只改变颜色和阴影，不改变尺寸、间距、网格和结构。
- 状态诚实：无数据、加载、成功、失败必须有不同视觉和行动文案。

## 2. 竞品调研与设计借鉴

### Ahrefs

参考：

- https://ahrefs.com/media-kit
- https://pageflows.com/web/products/ahrefs/

借鉴结论：工具型导航覆盖 SEO 核心任务，界面重视数据密度、严格列对齐和清晰的报告结构。Autograph.ai 不复制其蓝色/橙色品牌组合，保留“强对齐、低装饰、数据优先”。

### Semrush

参考：

- https://www.semrush.com/
- https://databox.com/dashboard-examples/semrush-dashboards

借鉴结论：将 SEO、品牌可见性和 AI 搜索表现纳入同一增长视图；指标卡应同时展示数值、口径、更新时间和行动入口。

### Surfer SEO

参考：

- https://surferseo.com/updates/april2026-1
- https://surferseo.com/

借鉴结论：按 Content、Visibility、More tools 分组，使用持久顶栏、面包屑和任务上下文降低复杂工具的认知负担。Autograph.ai 采用创作中心置顶、SEO/GEO 分组和四步工作流。

### Clearscope

参考：

- https://clearscope.io/blog/content-seo-checker
- https://clearscope.io/blog/seo-monitoring-tools

借鉴结论：编辑体验应把内容评分、推荐词、可读性和竞争基准放在同一工作流中；推荐结果要能解释，而不是只给单一分数。

## 3. 页面分层标准

页面 DOM/视觉层级统一如下：

```text
应用层（App）
└── 顶层导航层（Sidebar + Navbar）
    └── 页面背景层（page-background）
        └── 内容轨道层（page-track）
            ├── 页面标题层（PageHeader / dashboard-toolbar）
            ├── 任务操作层（PageCard / toolbar）
            ├── 数据卡片层（StatCard / stats-grid）
            ├── 主内容层（表格、编辑器、图表、工作流）
            └── 辅助状态层（空态、加载、错误、提示）
```

### 层级职责

- 顶层导航层：全局导航、用户操作、主题切换；不承载业务内容。
- 页面背景层：主题背景和滚动上下文；不设置业务卡片间距。
- 内容轨道层：统一宽度、水平居中和页面边距；页面只能有一个主轨道。
- 标题层：页面名称、说明、必要的更新时间或状态。
- 任务操作层：当前页面最重要的动作，避免和指标卡重复入口。
- 数据卡片层：少量高价值指标；必须有标签、数值、口径或更新时间。
- 主内容层：完成任务所需的核心内容。
- 辅助状态层：不可用数据必须说明原因和下一步动作。

## 4. 内容轨道与响应式

统一语义类名：`.page-track`。

### 桌面端（>1024px）

```css
/* 默认 */
.page-track {
  width: 100%;
  max-width: 1180px;
  margin-inline: auto;
  padding: 32px 24px;
}

/* 数据密集页 */
.page-track--wide {
  max-width: 1440px;
}
```

### 平板端（769–1024px）

```css
width: 100%;
padding: 24px;
```

### 移动端（≤768px）

```css
width: 100%;
padding: 16px 12px 24px;
```

约束：

- 内容轨道内部子容器不得再次增加页面级左右 padding。
- 禁止使用负 margin、绝对定位来拼接同级业务区域。
- `box-sizing: border-box` 全局启用。
- 侧栏展开 240px、收缩 64px；主内容必须同步计算宽度。
- 登录页属于全屏认证布局，不套用业务页面轨道。

## 5. 间距系统

以 4px 为基准：

| 令牌 | 值 | 用途 |
|---|---:|---|
| space-1 | 4px | 图标与文字、微小状态间距 |
| space-2 | 8px | 卡片内部、按钮组 |
| space-3 | 12px | 同级组件、卡片网格 |
| space-4 | 16px | 区块间距、表单组 |
| space-5 | 20px | 标题与主操作 |
| space-6 | 24px | 桌面水平边距、主要分组 |
| space-8 | 32px | 页面顶部安全间距、主要区块 |

推荐：

- 同级卡片 gap：8–12px
- 页面主要区块 gap：12–16px
- 标题与内容：16–20px
- 顶栏与页面标题：至少 32px 安全距离

## 6. 颜色令牌

品牌主色统一为 **Google Blue 600**（`#1a73e8`），经 `theme-contract.css` 单源消费。
禁止再引入第二套品牌色体系（旧靛紫 `#667eea` / `#764ba2` 已废弃，仅遗留渐变兼容）。

### 浅色主题

| 语义 | 色值 | 用途 |
|---|---|---|
| surface-page | #f7f8fa | 页面底色 |
| surface-sunken | #f2f4f7 | Dashboard 下沉背景 |
| surface-card | #ffffff | 卡片/表格/弹层 |
| surface-elevated | #ffffff | 悬浮层 |
| text-strong | #111827 | 主标题 |
| text-primary | #1f2937 | 正文/数值 |
| text-secondary | #475569 | 辅助文字 |
| text-tertiary | #64748b | 次要说明 |
| border-default | #dbe2ec | 普通边框 |
| border-subtle | #e6ebf3 | 弱分隔线 |
| action-primary | #1a73e8 | 主按钮/激活态（Google Blue 600） |
| action-primary-hover | #1967d2 | 悬停（Blue 700） |
| action-primary-active | #1557b0 | 按下（Blue 800） |
| status-success | #188038 | 成功（Material-like） |
| status-warning | #e37400 | 警告 |
| status-danger | #d93025 | 错误 |
| status-info | #1a73e8 | 信息 |

### 深色主题

| 语义 | 色值 | 用途 |
|---|---|---|
| surface-page | #0f1420 | 页面底色 |
| surface-sunken | #0a0e16 | 下沉背景 |
| surface-card | #1a2233 | 卡片/表格 |
| surface-elevated | #232d40 | 悬浮层 |
| text-strong | #f3f6fb | 主标题 |
| text-primary | #e2e8f0 | 正文/数值 |
| text-secondary | #cbd5e1 | 辅助文字 |
| text-tertiary | #94a3b8 | 次要说明 |
| border-default | #2b3648 | 普通边框 |
| border-subtle | #222c3c | 弱分隔线 |
| action-primary | #8ab4f8 | 主按钮/激活态（Blue 300） |
| action-primary-hover | #aecbfa | 悬停 |
| action-primary-active | #669df6 | 按下 |
| status-success | #81c995 | 成功 |
| status-warning | #fdd663 | 警告 |
| status-danger | #f28b82 | 错误 |
| status-info | #8ab4f8 | 信息 |

### 对比度规则

- 主文字与背景：至少 4.5:1。
- 深色辅助文字优先使用 #cbd5e1；弱提示不得低于 #94a3b8。
- 状态色不得仅依赖颜色，必须同时有文字、图标或形状。
- 图表坐标、图例、表头属于信息文字，不能使用 placeholder 色。

## 7. 组件层规范

### PageHeader

- 标题 18–24px，副标题 12–14px。
- 不重复显示同一页面名称。
- 支持更新时间、状态和主要操作，但不塞入业务指标矩阵。

### PageCard

- 卡片圆角 10–12px。
- 标题、操作、内容三段结构固定。
- 卡片背景使用 `surface-card`，不在组件内硬编码浅色/深色背景。

### StatCard

- 标签 → 数值 → 口径/更新时间 → 行动入口。
- 桌面 3–4 列，平板 2 列，移动 1 列。
- 无数据时显示原因和配置/重试动作，不显示虚假的涨幅。

### Button / Input

- 主按钮使用 `action-primary`。
- hover/focus/disabled 必须有明确状态。
- 输入框焦点环使用品牌紫，不能使用 EP 默认蓝。

### DataTable / Chart

- 表头、坐标、图例统一使用 text-secondary。
- 图表容器预留底部图例空间，避免截图裁切。
- 移动端表格转换为卡片或横向滚动，并明确滚动提示。

## 8. 主题切换验收

每个页面必须在 1440px、1024px、375px 下分别验证浅色和深色：

- 页面结构、列数、尺寸和间距不因主题切换改变。
- `.page-track` computed padding 符合三档标准。
- 无横向滚动条。
- 无白色卡片残留在深色页面。
- 无蓝色 EP 默认行动色残留。
- 标题、辅助文字、图表坐标/图例可读。
- hover、focus、active、disabled 状态可识别。

## 9. 当前落地状态

- Dashboard：已完成主题收口与 P2 对比度修复。
- 侧栏：240/64 宽度和品牌紫令牌已统一。
- 创作中心：已迁移至全局主题令牌，`page-track` 负责页面边距。
- SEO/GEO/设置：已迁移至统一内容轨道。
- 登录：保留全屏认证布局，但行动色已统一品牌紫。

## 10. 参考资料

- Ahrefs Media Kit：https://ahrefs.com/media-kit
- Ahrefs 产品流程：https://pageflows.com/web/products/ahrefs/
- Semrush：https://www.semrush.com/
- Surfer 导航重构：https://surferseo.com/updates/april2026-1
- Surfer SEO：https://surferseo.com/
- Clearscope 内容检查器：https://clearscope.io/blog/content-seo-checker
- Clearscope 监控工具：https://clearscope.io/blog/seo-monitoring-tools
