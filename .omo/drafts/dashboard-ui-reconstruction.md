---
slug: dashboard-ui-reconstruction
status: drafting
intent: clear
review_required: false
pending-action: write .omo/plans/dashboard-ui-reconstruction.md
approach: 以真实仪表盘信息架构重构 Dashboard 三个独立区域：统计概览改为占满内容区的响应式横向指标带；账户入口改为固定宽度、截断与身份层级明确的菜单；快捷操作改为带路由/反馈/加载态的真实动作入口。保留 Vue + Element Plus、现有路由与设计令牌，不扩展后端功能。
---

# Draft: dashboard-ui-reconstruction

## Components (topology ledger)
| id | outcome | status | evidence |
|---|---|---|---|
| C1 | 统计概览横向占满主内容区，文字在浅色主题清晰可读 | active | `frontend/src/views/Dashboard/index.vue`, `frontend/src/components/StatCard.vue`, `frontend/src/styles/layout/grid.css` |
| C2 | 用户入口显示稳定短名称/头像，菜单身份区不溢出且中文完整 | active | `frontend/src/layout/components/Navbar.vue`, `frontend/src/styles/components/navigation.css` |
| C3 | 快捷操作与新建内容都有真实导航或明确反馈/加载态 | active | `frontend/src/views/Dashboard/index.vue`, `frontend/src/router/index.ts`, `frontend/src/components/QuickActionPanel/QuickActionPanel.vue` |
| C4 | 设计说明、自动化契约和真实浏览器验收覆盖三端 | active | `frontend/DESIGN.md`, `frontend/src/test/dashboard-ulw-redesign.spec.ts` |

## Open assumptions (announced defaults)
| assumption | adopted default | rationale | reversible? |
|---|---|---|---|
| 统计区域布局 | 主内容区三列横向指标带；平板两列；移动单列 | 截图显示当前内容被挤在左侧，仪表盘指标应承担横向概览职责 | 是 |
| 用户名展示 | 顶栏短名称单行省略；菜单身份区同样最大宽度并省略；邮箱单独一行省略 | 防止名称与邮箱黏连/撑破菜单，保留完整身份信息的可访问文本 | 是 |
| 快捷操作行为 | AI 创作→`/creation-center` generation，SEO 分析→`/seo/analyze`，GEO 优化→`/geo/optimize`，AI 监控→`/geo/monitor`；导航前提供 pending/成功或失败反馈 | 现有路由已存在，避免新增后端接口；用户要求点击有反应 | 是 |
| 新建内容行为 | 进入 `/creation-center`，并显示“正在打开创作中心”或路由失败反馈 | 现有创作中心是最近的内容创建入口 | 是 |
| 方案范围 | 只重构三个指定区域，不重做推荐内容、图表和后端 | 控制风险，保持用户明确范围 | 是 |

## Findings (cited - path:lines)
- `frontend/src/views/Dashboard/index.vue:16-35` 当前统计网格声明了 `l-grid-cols-3`，但截图实际仍呈单列，说明需要核对最终 CSS 级联/容器宽度，而不是只改模板类。
- `frontend/src/views/Dashboard/index.vue:37-63` 快捷操作四项是按钮，但没有 `@click` 或路由处理；“新建内容”按钮同样没有 `@click`，因此点击静默。
- `frontend/src/components/StatCard.vue:1-47` `clickable` 只有组件内部 emit，Dashboard 没传 `clickable` 或 `@click`，统计卡片不是有效入口。
- `frontend/src/layout/components/Navbar.vue:231-249` 顶栏直接渲染用户名，菜单同时渲染用户名和邮箱；需要在展示层做宽度、截断和身份层级控制。
- `frontend/src/router/index.ts:100-224` 已存在创作中心、SEO 分析、SEO 优化、GEO 优化、AI 搜索监控等目标路由，可作为快捷操作目标。
- `frontend/src/components/QuickActionPanel/QuickActionPanel.vue:97-115` 已有可执行快速操作机制，可复用其动作执行/反馈模式，但 Dashboard 自己的四项目前未接入该机制。
- `frontend/src/styles/layout/grid.css:12-24,81-139` 已提供 `minmax(0,1fr)` 和桌面/平板/移动断点类；必须同时检查页面容器与后置全局样式，避免“类存在但视觉仍单列”。
- `frontend/src/styles/components/unified-cards.css:103-150` 是全局 `.stat-card` 样式入口，之前已发生过覆盖组件 scoped 背景的级联问题；本次方案要求以语义令牌为唯一来源。

## Decisions (with rationale)
- 采用“概览指标带 + 快捷动作工作台 + 账户身份菜单”的三块信息架构，而不是继续把内容当作普通纵向卡片列表。
- 快捷动作必须绑定现有真实路由；没有后端任务时用即时导航反馈，不制造假数据或空操作。
- 交互反馈统一使用按钮 loading/disabled、路由前后 Element Plus 消息或页面状态，禁止静默点击。
- 浅色主题正文/数值最低保持 WCAG AA 对比度，图标颜色不作为唯一信息载体。
- 方案先覆盖桌面 1280、平板 768、移动 375，并要求无横向溢出、CJK 不截断。

## Scope IN
- Dashboard 统计区域布局、宽度、响应式列数、浅色主题文字/表面层级。
- Navbar 顶栏用户名、头像展示宽度和用户菜单身份区。
- Dashboard 快捷操作卡片及“新建内容”按钮的真实点击链路、导航反馈和失败反馈。
- 必要的共享样式级联修复、设计契约更新、Vitest 契约测试和 Playwright 手动验收。

## Scope OUT (Must NOT have)
- 不改后端 API、数据库、认证协议或新增业务接口。
- 不重做推荐内容、图表、最近活动、成本监控等用户未指出的区域。
- 不迁移 Vue/Element Plus、不新增依赖、不删除现有路由。
- 不用静态图片模拟仪表盘、不用无动作的装饰动画、不保留无反馈按钮。

## Open questions
- 无。现有路由、组件和设计令牌足以确定默认实现方案；以上默认均为可逆的前端展示/交互决策。

## Approval gate
status: approved
approach: 先锁定 C1-C4 契约与失败测试，再按“布局级联 → 账户展示 → 快捷操作导航反馈”顺序实现，最后运行类型检查、构建、三断点真实浏览器和独立视觉 QA。
next-action: 计划已生成并通过双路高精度审查（Momus APPROVE、独立 Oracle APPROVE），交付执行会话使用。
review: momus=APPROVE (4 轮迭代)；independent_oracle=APPROVE (2 轮)；receive-1（REJECT×3）→ receive-2（REJECT×1）→ receive-3（REJECT×1）→ receive-4（REJECT×1）→ APPROVE。

<!-- When exploration is exhausted and unknowns are answered, set status: awaiting-approval. -->
<!-- That durable record is the loop guard: on a later turn read it and resume at the gate instead of re-running exploration. -->
