# autograph.ai UI/UX 问题清单

- 项目：autograph.ai
- 整理人：瑾瑜（QA）
- 日期：2026-09-22
- 基线：develop `9175ea12`
- 截图目录：`docs/design/ui-issues-screenshots/`

> 说明：本清单基于 QA 运行态实测（Playwright + DOM 对比度量化 + 后端 API 实测），不采信主观描述。每项标注证据来源。

---

## 优先级定义

- **P0（阻塞）**：影响核心功能的接口错误
- **P1（重要）**：影响用户体验的 UI 问题
- **P2（一般）**：视觉优化问题

---

## 一、接口问题（P0）

### P0-1 批量发布平台列表 500 【AG-P1-001】
- **端点**：`GET /api/v1/batch-publish/platforms`
- **错误**：`500 INTERNAL_ERROR: asdict() should be called on dataclass instances`
- **根因**：`content_adapter.py:253` `get_platform_info()` 返回 `dict`，`batch_publish.py:249` 却对它调用 `dataclasses.asdict()`
- **影响**：批量发布功能不可用
- **修复**：`batch_publish.py:249` 改 `return limits`
- **状态**：已派发 @backend

### P0-2 数据采集核心功能 500 【AG-P1-002】
- **端点**：`POST /api/v1/data-collection/collect`
- **错误**：`500: CollectionResult.__init__() got an unexpected keyword argument 'collected_count'`
- **根因**：`collector_types.py:30` `CollectionResult` 将 `collected_count` 改为 `@property`（`len(items)` 派生），但 `collector_manager.py` 8 处（L401/437/822/860/871/905/920/930）仍以 `collected_count=` 关键字构造
- **影响**：创作中心「采集」步骤不可用，阻断「采集→生成→采样→发布」完整工作流
- **修复**：`collector_manager.py` 移除这 8 处 `collected_count=` 传参
- **状态**：已派发 @backend

---

## 二、接口问题（P1/P2）

### P2-1 AI 生成未配置模型返回 500
- **端点**：`POST /api/v1/ai/generate`
- **错误**：`500: 生成失败: 未配置任何AI模型`
- **问题**：配置缺失应返回 503 而非 500（错误语义不准确）
- **影响**：错误码误导前端错误处理
- **建议**：改为 503 + 明确 code（如 `AI_MODEL_NOT_CONFIGURED`）

### P2-2 设置页普通用户触发 admin 接口 403
- **端点**：`GET /api/v1/content-optimization/admin/users`
- **现象**：普通账号 qatest 访问 `/settings` 时，`SEOQuotaAdmin.vue` 无条件挂载并调用 admin 端点，返回 403，console 报错
- **根因**：`frontend/src/views/Settings/components/SEOQuotaAdmin.vue` 未做权限判断
- **影响**：console 报错噪音，普通用户看到权限错误
- **建议**：按用户角色条件渲染，或静默处理 403
- **截图**：`06-settings.png`

---

## 三、UI/UX 问题

### P2-3 深色模式面包屑文字对比度不足
- **现象**：深色模式下面包屑「仪表盘」文字 `rgb(113,116,121)` 对比度 **3.81:1**（低于 WCAG AA 4.5:1）
- **实测**：DOM 对比度量化扫描，深色模式低对比度文字仅此 1 处（其余文字对比度合格）
- **影响**：面包屑次要文字偏暗，可读性略差
- **建议**：面包屑文字色提亮至 `rgb(148,163,184)` 以上（对比度 ≥4.5）
- **截图**：`03-dashboard-dark.png`、`04-sidebar-expanded-dark.png`

### P2-4 仪表盘布局（已部分修复）
- **现状**：提交 `9175ea12` 已修复 Dashboard 首屏顶部空白（实测首内容距 navbar gap=0）✅
- **遗留**：仪表盘功能区块布局仍较密集（统计卡 + 快捷操作 + 热门话题 + Tabs 纵向堆叠），信息层级可进一步优化
- **建议**：属视觉优化，不阻塞
- **截图**：`01-dashboard-light.png`

### P2-5 侧栏收缩态（已修复，回归通过）
- **现状**：提交 `9175ea12` 已修复侧栏三档宽度（展开 240px / 收缩 64px / 移动抽屉 x=-240）✅
- **实测**：Playwright 运行态三档宽度全部正确，无变形
- **结论**：此项已修复，列入清单供追溯
- **截图**：`02-sidebar-collapsed.png`

---

## 四、截图索引

| 文件 | 内容 |
|------|------|
| `01-dashboard-light.png` | 仪表盘浅色模式 |
| `02-sidebar-collapsed.png` | 侧栏收缩态（64px）|
| `03-dashboard-dark.png` | 仪表盘深色模式 |
| `04-sidebar-expanded-dark.png` | 侧栏展开 + 深色 |
| `05-creation-center-dark.png` | 创作中心深色模式 |
| `06-settings.png` | 设置页（触发 SEOQuotaAdmin 403）|

---

## 五、问题汇总

| 优先级 | 数量 | 明细 |
|--------|:---:|------|
| P0 | 2 | AG-P1-001 批量发布 500、AG-P1-002 数据采集 500 |
| P1 | 0 | — |
| P2 | 4 | AI 生成 500 语义、SEOQuotaAdmin 403、深色面包屑对比度、仪表盘布局优化 |

**阻塞项**：2 个 P0 接口错误（已派发 @backend），修复后需回归。
**UI 问题**：深色模式整体对比度合格（仅面包屑 1 处偏低），侧栏收缩与 Dashboard 首屏空白已在 9175ea12 修复并通过回归。

---

## 六、验收证据

- 接口错误：/tmp/autograph_*.py 脚本实测（curl 复现 + 源码根因）
- 深色对比度：frontend/e2e-qa-contrast.cjs DOM 量化（WCAG 相对亮度算法）
- 侧栏/首屏：9175ea12 视觉回归（Playwright 实测）
- 截图：docs/design/ui-issues-screenshots/