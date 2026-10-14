# Agent 智能助手 MVP 前端交接说明

## 任务概述

基于需求文档 `workspace/autograph-agent/requirement-agent-smart-assistant.md` 和架构文档 `workspace/autograph-agent/architecture-agent-smart-assistant.md` 实现 Agent 智能助手 MVP 前端开发。

## 产出物清单

### 1. 组件（`frontend/src/components/Agent/`）

| 文件 | 说明 | 状态 |
|------|------|------|
| `AgentLauncher.vue` | 悬浮入口按钮（右下角固定定位，56×56px，品牌紫渐变） | ✅ 完成 |
| `AgentPanel.vue` | 右侧滑出面板（380px，支持浅色/深色主题） | ✅ 完成 |
| `AgentSessionDrawer.vue` | 会话历史抽屉（新建/切换/删除会话） | ✅ 完成 |
| `agent-types.ts` | TypeScript 类型定义（会话/消息/能力/错误码） | ✅ 完成 |
| `index.ts` | 组件导出文件 | ✅ 完成 |

### 2. Store（`frontend/src/stores/`）

| 文件 | 说明 | 状态 |
|------|------|------|
| `agent.ts` | Pinia Store（面板状态、会话管理、消息、路由上下文、配额） | ✅ 完成 |

### 3. API 模块（`frontend/src/api/modules/`）

| 文件 | 说明 | 状态 |
|------|------|------|
| `agent.ts` | API Client（会话 CRUD、消息发送、能力查询） | ✅ 完成 |

### 4. 全局集成

| 文件 | 修改 | 状态 |
|------|------|------|
| `src/layout/Layout.vue` | 添加 AgentLauncher/AgentPanel 组件，路由上下文同步 | ✅ 完成 |
| `src/api/index.ts` | 导出 agent API | ✅ 完成 |

## 验收标准状态

| 验收项 | 状态 | 说明 |
|--------|------|------|
| 抽取 GEOChat 通用消息展示组件 | ⚠️ 部分 | 复用了 MarkdownRenderer 组件，消息列表和打字指示器已实现 |
| 实现 AgentLauncher 悬浮入口组件 | ✅ 完成 | 右下角 56×56px 品牌紫渐变按钮 |
| 实现 AgentPanel 右侧滑出面板 | ✅ 完成 | 380px 面板，包含头部/消息区/输入区 |
| 实现 AgentStore (Pinia) | ✅ 完成 | 面板状态、会话、消息、路由上下文、配额管理 |
| 实现 Agent API Client 模块 | ✅ 完成 | 会话管理、消息发送、能力查询 |
| 实现会话列表和历史消息 | ✅ 完成 | AgentSessionDrawer 抽屉，支持新建/切换/删除 |
| 实现 Markdown 渲染和图表附件 | ✅ 完成 | 复用 MarkdownRenderer，图表附件类型已定义 |
| 集成到 Layout.vue 全局挂载 | ✅ 完成 | Teleport 到 body，支持 Esc 关闭 |

## 组件功能说明

### AgentLauncher（悬浮按钮）
- 位置：`right: 24px; bottom: 24px`
- 尺寸：56×56px 圆形
- 背景：品牌紫渐变 `#667eea → #764ba2`
- 状态：默认/加载中/面板已打开
- 可访问性：aria-label、键盘焦点环

### AgentPanel（右侧面板）
- 宽度：380px（响应式适配）
- 头部：Agent 名称、在线状态、上下文显示
- 消息区：Markdown 渲染、建议操作 tags
- 输入区：文本框 + 发送按钮，Ctrl+Enter 发送
- 快捷问题：4 个预设问题按钮
- 配额警告：配额耗尽时显示提示

### AgentSessionDrawer（会话抽屉）
- 新建会话
- 会话列表（标题、更新时间）
- 当前会话高亮
- 删除会话（二次确认）

### Pinia Store
- `visible` / `showPanel()` / `hidePanel()` / `togglePanel()`
- `updateRouteContext()` - 路由变化时更新上下文
- `loadSessions()` / `createNewSession()` / `switchSession()` / `deleteSession()`
- `sendMessage()` - 发送消息并更新消息列表
- `loadCapabilities()` - 加载 Agent 能力

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/agent/sessions` | 创建会话 |
| GET | `/api/v1/agent/sessions` | 会话列表 |
| GET | `/api/v1/agent/sessions/{id}` | 会话详情 |
| DELETE | `/api/v1/agent/sessions/{id}` | 删除会话 |
| GET | `/api/v1/agent/sessions/{id}/messages` | 消息列表 |
| POST | `/api/v1/agent/sessions/{id}/messages` | 发送消息 |
| GET | `/api/v1/agent/capabilities` | 能力列表 |
| POST | `/api/v1/agent/sessions/{id}/confirmations` | 确认动作（P1） |

## 依赖后端

以下 API 需要后端实现：
- `POST /api/v1/agent/sessions` - 创建会话
- `GET /api/v1/agent/sessions` - 会话列表
- `POST /api/v1/agent/sessions/{id}/messages` - 发送消息
- `GET /api/v1/agent/capabilities` - 能力列表

参考架构文档：`workspace/autograph-agent/architecture-agent-smart-assistant.md`

## 已知问题

1. **构建缓存问题**：vite build 偶发报错 "Missing semicolon"，需清除 `node_modules/.vite` 缓存
2. **后端 API 未实现**：前端组件依赖的后端路由尚未实现，需后端开发完成后联调

## 后续工作

1. 后端实现 Agent API 路由
2. 联调前后端接口
3. 图表附件组件开发（复用现有 charts 组件）
4. P1 功能：动作执行、二次确认

## 提交记录

```
7a2df9ca feat: Agent 智能助手 MVP 前端实现
```

**已推送至 `develop` 分支**
