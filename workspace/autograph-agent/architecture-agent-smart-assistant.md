# 架构设计文档 - Autograph.ai Agent 智能助手

## 1. 评审范围与结论

本方案基于需求文档 `workspace/autograph-agent/requirement-agent-smart-assistant.md` 第 6 节技术可行性评估，并核验当前仓库实现：

- `backend/routers/seo_chat.py`：已有 `/api/v1/chat/message` 和配额闸。
- `backend/services/seo_chatbot.py`：已有规则型 `IntentClassifier`、GSC 查询和建议回复。
- `backend/services/ai_model_manager.py`：统一管理 Qwen、文心、OpenAI、Anthropic 等模型适配器。
- `backend/services/quota_engine.py`、`quota_middleware.py`：已有 `QuotaFeature` 和 FastAPI 依赖式扣费。
- `backend/services/skills/multi_agent_orchestrator.py`：已有任务编排能力，但不是面向 HTTP 会话的工具注册表。
- `frontend/src/views/GEO/GEOChat.vue`：已有 Markdown、图表、建议标签、打字状态和聊天交互基建。
- `examples/strands_demo*.py`：仅有 Strands Agents SDK 演示，当前依赖清单未发现其被业务链路正式引用。

架构裁决：

1. 新增独立 Agent 路由和 Agent 服务，不直接改变现有 `/api/v1/chat` 的 GEO 专属语义。
2. Agent 采用“规则快速路由 + LLM 结构化路由 + 规则兜底”的三段式策略。
3. 首期采用项目内自研 `ToolRegistry`，统一复用 `ai_model_manager`、auth 中间件和 quota_engine。
4. Strands 不作为 MVP 运行时硬依赖；保留 `AgentRuntime` 抽象，后续可增加 Strands adapter 做 A/B 或复杂编排实验。
5. MVP 支持对话、会话持久化、只读数据解读、页面导航建议和临时内容预览；持久化写入、发布、品牌创建、引用追踪、Schema 写入等动作归入 P1，并必须二次确认。

## 2. 系统架构图

```mermaid
flowchart LR
    UI[Vue 3 全局 Agent 面板\nAgentLauncher + AgentPanel] --> Store[Pinia Agent Store\n会话/消息/路由上下文]
    Store --> API[Agent API Client]
    API --> Router[FastAPI\n/api/v1/agent]

    Router --> Auth[auth_middleware\n用户身份/组织边界]
    Router --> Quota[quota_middleware\nQuotaFeature.AGENT_CHAT]
    Router --> Session[Session Service\n会话与消息持久化]
    Router --> Runtime[Agent Runtime]

    Runtime --> Pre[输入规范化/安全策略]
    Pre --> Rule[规则路由\nIntentClassifier 兼容层]
    Rule -->|低置信度/复杂意图| LLM[LLM Intent Router\nai_model_manager.chat]
    Rule -->|高置信度| Policy[Intent & Tool Policy]
    LLM --> Policy
    Policy --> Registry[ToolRegistry\n白名单工具元数据]
    Registry --> Read[只读工具\nGSC/SEO/GEO/内容查询]
    Registry --> Preview[临时预览工具\n生成草稿预览]
    Registry -. P1 二次确认 .-> Write[写入/发布工具]
    Read --> Domain[现有领域 Service/API]
    Preview --> Domain
    Write --> Domain
    Runtime --> Compose[回复组装\nMarkdown/附件/建议/来源]
    Compose --> Session
    Compose --> Router
```

边界原则：

- UI 不直接调用领域服务，只调用 Agent API。
- Agent 不复制领域算法，工具只封装已有服务调用。
- ToolRegistry 是唯一工具白名单，禁止模型通过字符串或动态 import 访问任意函数。
- 所有工具上下文由服务端注入 `user_id`、组织主体、会话 ID 和路由上下文，不能信任客户端提交的用户身份。
- 模型只负责理解和规划，不直接拥有数据库连接、文件系统权限或外部凭据。

## 3. 模块划分

| 模块 | 职责 | 技术选型 | 边界 |
|---|---|---|---|
| Agent API | 创建会话、发送消息、读取历史、返回统一消息 | FastAPI + Pydantic | 不实现意图或领域算法 |
| Agent Session Service | 会话归属校验、消息落库、历史裁剪、并发控制 | SQLAlchemy + chat_sessions/chat_messages | 只处理会话生命周期 |
| Agent Runtime | 组织一次 Agent 请求的完整生命周期 | Python async service | 不绕过 auth/quota |
| Rule Router | 快速识别稳定意图、敏感动作和导航请求 | 复用 IntentClassifier，扩展规则 | 低成本、可解释、不可覆盖权限策略 |
| LLM Intent Router | 处理复杂、多意图、自然语言表达 | `ai_model_manager.chat` + JSON Schema 约束 | 只输出结构化路由，不执行工具 |
| Policy Engine | 校验意图、工具、权限、风险和确认状态 | 自研纯策略模块 | 拒绝越权和未确认写操作 |
| ToolRegistry | 注册工具元数据、schema、handler 和风险等级 | 自研注册表 | 只允许静态白名单工具 |
| Tool Executor | 超时、重试、幂等、审计和结果归一化 | async handler wrapper | 不接受任意函数名 |
| Response Composer | 统一回复正文、图表、建议、来源 | 自研 DTO 组装 | 不拼接未脱敏内部异常 |
| AI Model Gateway | 将 Agent 推理统一转发到模型适配层 | `AIModelManager.chat` | 不在 Agent 内部实例化供应商 SDK |
| Quota Gate | Agent 每次调用配额扣减与失败回退 | `QuotaFeature.AGENT_CHAT` | 与 GEO_CHAT 分开计量 |
| Global Agent UI | 悬浮入口、侧边面板、输入和消息渲染 | Vue 3 + Element Plus | 只持有 UI 状态和路由上下文 |
| Agent Store | 跨页面保持面板、会话和消息状态 | Pinia | 不保存访问令牌或服务端秘密 |
| GEO Chat Adapter | 复用 GEOChat 的消息渲染和图表能力 | 组件/样式抽取 | 不把全局 Agent 强耦合为 GEO 页面 |

## 4. Agent 意图路由架构

### 4.1 请求生命周期

```text
客户端消息
  -> 长度/格式/编码校验
  -> 当前用户和组织上下文注入
  -> 会话锁与并发限制
  -> quota_engine 扣减 AGENT_CHAT
  -> 规则路由
      -> 高置信度稳定意图：直接进入策略层
      -> 低置信度、跨模块或多意图：调用 LLM Router
  -> 策略层校验工具白名单、权限、数据范围、风险和确认状态
  -> 执行只读工具或临时预览工具
  -> 组装 Markdown、附件、建议、来源
  -> 用户消息和助手消息同事务落库
  -> 返回统一响应
```

模型调用或工具执行产生 5xx 时，quota 依赖负责 refund；业务上的“没有数据”不能退款，因为请求已正常完成并返回可解释空态。

### 4.2 路由层级

第一层为确定性前置规则：

- 空消息、超长消息、注入式工具指令、明显敏感动作先拦截；
- 已知导航意图，例如“打开 GEO 仪表盘”，直接生成路由建议；
- 已知只读问题，例如“本周关键词机会”，直接映射现有查询工具；
- 明确写入或发布动词标记为高风险，禁止直接执行。

第二层为 LLM 结构化路由：

```json
{
  "intent": "seo.query | geo.analyze | content.create_preview | product.navigate | general.help | unsupported",
  "confidence": 0.0,
  "entities": {
    "keyword": null,
    "property_url": null,
    "platform": null,
    "content_topic": null,
    "time_range": null
  },
  "tool_ids": ["seo.gsc.performance.read"],
  "requires_clarification": false,
  "requires_confirmation": false,
  "reason": "只读查询当前用户的 GSC 数据"
}
```

约束：

- 只接受 JSON 对象，不接受模型返回的 Python 代码、SQL、URL 回调或任意函数名。
- `tool_ids` 必须存在于服务端 ToolRegistry；不存在即拒绝并走兜底回复。
- `confidence < 0.70` 或结构校验失败时转规则兜底，不自动执行工具。
- 复杂多意图先拆分为只读计划；MVP 不做跨工具写操作编排。

第三层为规则兜底：

- 返回能力菜单和可点击建议；
- 不猜测缺少的 `property_url`、平台、内容类型或目标对象；
- 明确提示用户配置 GSC、AI 模型或进入对应模块。

### 4.3 意图目录

| 意图 | 默认工具 | 风险 | MVP |
|---|---|---:|---:|
| `product.navigate` | 无，生成内部路由建议 | 低 | 支持 |
| `general.help` | 无 | 低 | 支持 |
| `seo.query` | GSC 性能/关键词只读查询 | 低 | 支持 |
| `seo.quick_win` | Quick-Win 只读分析 | 低 | 支持 |
| `geo.query` | 最近 GEO 报告/评分只读查询 | 低 | 支持 |
| `content.create_preview` | 生成临时内容预览 | 中 | 建议支持 |
| `content.save_draft` | 保存内容草稿 | 中 | P1，确认后 |
| `citation.start_tracking` | 创建引用追踪 | 高 | P1，确认后 |
| `brand.create` | 创建品牌档案 | 高 | P1，确认后 |
| `schema.generate_and_save` | 生成并保存 Schema | 高 | P1，确认后 |
| `content.publish` | 发布内容 | 极高 | P1 后续，强制二次确认 |
| `unsupported` | 无 | 低 | 支持兜底 |

## 5. ToolRegistry 设计

### 5.1 工具规格

每个工具必须声明完整元数据，避免把普通 Python 函数直接暴露给模型：

```typescript
interface AgentToolSpec {
  id: string;
  version: string;
  name: string;
  description: string;
  category: 'navigation' | 'seo' | 'geo' | 'content' | 'citation' | 'schema';
  readOnly: boolean;
  riskLevel: 'low' | 'medium' | 'high' | 'critical';
  inputSchema: Record<string, unknown>;
  outputSchema: Record<string, unknown>;
  requiredScopes: string[];
  quotaFeature?: string;
  timeoutMs: number;
  idempotencyRequired: boolean;
  confirmation: 'never' | 'on_write' | 'always';
}
```

服务端 handler 采用固定上下文：

```typescript
interface AgentToolContext {
  userId: number;
  organizationId?: number;
  sessionId: string;
  routePath?: string;
  requestId: string;
  confirmed: boolean;
  timezone: string;
}
```

实际 Python 实现可使用 `dataclass + Pydantic input/output model`，但接口语义保持上述字段。

### 5.2 注册与执行规则

1. 应用启动时静态注册工具；运行时不接受客户端上传 handler。
2. 工具 ID 使用命名空间和版本，例如 `seo.gsc.performance.read@v1`。
3. Registry 返回给模型的仅是描述、输入 schema 和能力范围，不返回内部路径、SQL 或凭据。
4. 执行前再次校验 `user_id`、组织范围、required scopes、风险等级和确认 token。
5. 写工具使用一次性确认 token，绑定 `session_id + message_id + tool_id + input_hash`，有效期建议 5 分钟。
6. 写工具必须幂等；通过 `idempotency_key` 防止客户端重试造成重复创建或发布。
7. 每个工具记录审计事件：工具 ID、输入摘要、结果状态、耗时、模型请求 ID；敏感正文和凭据不得写日志。
8. 工具异常转换为稳定错误码，不把数据库堆栈或供应商响应原样返回给用户。

### 5.3 MVP 首批工具

只注册以下工具：

- `product.navigate@v1`：将能力映射到现有前端路由，不访问数据库。
- `seo.gsc.performance.read@v1`：复用 GSC 数据服务，支持自然周/月和用户配置 property。
- `seo.quick_win.read@v1`：复用 QuickWinDetector，只读。
- `geo.audit.latest.read@v1`：读取当前用户最近有效 GEO 报告。
- `content.generate.preview@v1`：通过 `AIModelManager` 生成临时结果，不写 `generated_content` 表。
- `help.capabilities.read@v1`：返回 Agent 能力与配置引导。

P1 再注册保存草稿、品牌创建、引用追踪、Schema 保存、发布等写工具，并接入确认流程。

## 6. 后端扩展设计

### 6.1 路由

新增模块：`backend/routers/agent.py`

路由前缀：`/api/v1/agent`

| 方法 | 路径 | 描述 | 优先级 |
|---|---|---|---|
| POST | `/api/v1/agent/sessions` | 创建 Agent 会话 | P0 |
| GET | `/api/v1/agent/sessions` | 获取当前用户会话列表 | P0 |
| GET | `/api/v1/agent/sessions/{session_id}` | 获取会话元数据 | P0 |
| GET | `/api/v1/agent/sessions/{session_id}/messages` | 分页读取消息 | P0 |
| POST | `/api/v1/agent/sessions/{session_id}/messages` | 发送消息并获取回复 | P0 |
| DELETE | `/api/v1/agent/sessions/{session_id}` | 删除/归档会话 | P1 |
| POST | `/api/v1/agent/sessions/{session_id}/confirmations` | 确认一个待执行动作 | P1 |
| GET | `/api/v1/agent/capabilities` | 返回当前用户可用能力 | P0 |

发送消息请求：

```typescript
interface AgentMessageRequest {
  content: string;
  routePath?: string;
  routeName?: string;
  routeQuery?: Record<string, string>;
  propertyUrl?: string;
  timezone?: string;
  clientMessageId?: string;
}
```

统一响应：

```typescript
interface AgentMessageResponse {
  success: boolean;
  data: {
    sessionId: string;
    userMessage: AgentMessage;
    assistantMessage: AgentMessage;
    route: {
      intent: string;
      confidence: number;
      requiresClarification: boolean;
    };
    quota?: {
      feature: 'agent_chat';
      remaining: number;
      resetAt: string;
    };
  };
}

interface AgentMessage {
  id: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  attachments: Array<Record<string, unknown>>;
  suggestions: Array<{
    id: string;
    label: string;
    action: 'send_message' | 'navigate' | 'confirm';
    payload: Record<string, unknown>;
  }>;
  citations: Array<{
    sourceType: string;
    sourceId?: string;
    label: string;
    href?: string;
  }>;
  createdAt: string;
}
```

返回 `429` 时沿用现有 `QuotaExceededError` 统一错误格式。返回 `503` 时使用稳定错误码 `AGENT_UNAVAILABLE`；没有数据使用正常 `200` 和可解释空态。

### 6.2 服务层

建议新增以下模块：

```text
backend/services/agent/
  __init__.py
  runtime.py                 # 一次请求的编排生命周期
  intent_router.py           # 规则 + LLM 路由
  policy_engine.py           # 权限、风险、确认策略
  tool_registry.py           # 工具注册与查找
  tool_executor.py           # 超时、幂等、审计、结果包装
  response_composer.py       # 统一消息 DTO
  session_service.py         # 会话和消息仓储
  tools/
    navigation.py
    seo_read.py
    geo_read.py
    content_preview.py
```

`runtime.py` 不直接导入供应商 SDK，只依赖抽象 `ModelGateway`。`ModelGateway` 的默认实现调用 `get_model_manager().chat(messages=..., user_id=...)`，模型配置、供应商回退和使用量记录全部沿用现有管理器。

### 6.3 认证与配额

路由至少注入：

```python
current_user = Depends(get_current_user)
quota = Depends(require_quota(QuotaFeature.AGENT_CHAT))
```

实施要点：

- `QuotaFeature` 增加 `AGENT_CHAT = "agent_chat"`。
- `_DEFAULT_PLAN_LIMITS` 的 free/pro/agency/enterprise 均增加 `agent_chat` 键，避免启动自检失败。
- `AIModelManager.chat(..., user_id=current_user["id"])` 负责模型使用记录；Agent 配额负责产品功能调用次数，两者不可混为一项。
- P1 动作工具的内部调用不重复扣 `AGENT_CHAT`，但写工具可按产品决策另设 `AGENT_ACTION`；MVP 不新增第二个动作配额。
- 会话和工具查询必须同时按 `user_id` 或配额主体过滤，不能仅凭客户端 `session_id` 查询。

## 7. 会话存储设计

### 7.1 数据模型

项目生产环境使用 Alembic，SQLite/PostgreSQL 兼容；新增模型后必须配套 Alembic 单头迁移。建议 UUID 字符串作为外部会话/消息标识，避免暴露连续整数 ID。

```typescript
interface ChatSession {
  id: string;                    // UUID
  userId: number;
  organizationId?: number;
  title: string;
  scope: 'global_agent';
  status: 'active' | 'archived' | 'deleted';
  routeContext: Record<string, unknown>;
  messageCount: number;
  lastMessageAt?: Date;
  createdAt: Date;
  updatedAt: Date;
}

interface ChatMessage {
  id: string;                    // UUID
  sessionId: string;
  userId: number;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  messageType: 'text' | 'tool_call' | 'tool_result' | 'error';
  intent?: string;
  model?: string;
  provider?: string;
  toolCalls: Array<Record<string, unknown>>;
  attachments: Array<Record<string, unknown>>;
  suggestions: Array<Record<string, unknown>>;
  citations: Array<Record<string, unknown>>;
  promptTokens?: number;
  completionTokens?: number;
  status: 'pending' | 'completed' | 'failed';
  errorCode?: string;
  createdAt: Date;
}
```

### 7.2 SQL 结构

```sql
CREATE TABLE chat_sessions (
  id VARCHAR(36) PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  organization_id INTEGER NULL,
  title VARCHAR(200) NOT NULL DEFAULT '新会话',
  scope VARCHAR(32) NOT NULL DEFAULT 'global_agent',
  status VARCHAR(16) NOT NULL DEFAULT 'active',
  route_context TEXT NOT NULL DEFAULT '{}',
  message_count INTEGER NOT NULL DEFAULT 0,
  last_message_at TIMESTAMP NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT ck_chat_sessions_scope CHECK (scope = 'global_agent'),
  CONSTRAINT ck_chat_sessions_status CHECK (status IN ('active', 'archived', 'deleted'))
);

CREATE INDEX idx_chat_sessions_user_updated
  ON chat_sessions(user_id, updated_at DESC);
CREATE INDEX idx_chat_sessions_org_updated
  ON chat_sessions(organization_id, updated_at DESC);

CREATE TABLE chat_messages (
  id VARCHAR(36) PRIMARY KEY,
  session_id VARCHAR(36) NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role VARCHAR(16) NOT NULL,
  content TEXT NOT NULL,
  message_type VARCHAR(16) NOT NULL DEFAULT 'text',
  intent VARCHAR(64) NULL,
  model VARCHAR(128) NULL,
  provider VARCHAR(64) NULL,
  tool_calls TEXT NOT NULL DEFAULT '[]',
  attachments TEXT NOT NULL DEFAULT '[]',
  suggestions TEXT NOT NULL DEFAULT '[]',
  citations TEXT NOT NULL DEFAULT '[]',
  prompt_tokens INTEGER NULL,
  completion_tokens INTEGER NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'completed',
  error_code VARCHAR(64) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT ck_chat_messages_role CHECK (role IN ('user', 'assistant', 'system', 'tool')),
  CONSTRAINT ck_chat_messages_type CHECK (message_type IN ('text', 'tool_call', 'tool_result', 'error')),
  CONSTRAINT ck_chat_messages_status CHECK (status IN ('pending', 'completed', 'failed'))
);

CREATE INDEX idx_chat_messages_session_created
  ON chat_messages(session_id, created_at ASC);
CREATE INDEX idx_chat_messages_user_created
  ON chat_messages(user_id, created_at DESC);
```

说明：JSON 字段采用 Text 存储以兼容现有 SQLite 模式；迁移到 PostgreSQL 时可升级为 JSONB，但 API 语义不变。`chat_messages.user_id` 与 session 的用户必须一致，服务层创建和查询时强制校验。

### 7.3 一致性与并发

- 创建用户消息、助手消息和更新 session 计数在同一事务中提交；模型执行期间先写 `pending` 用户消息，失败时更新为 `failed`，避免客户端重试产生无边界重复。
- 同一 session 使用数据库锁或应用层短锁，默认禁止两个请求同时改写上下文。
- 上下文发送给模型前按最近消息窗口截断，并保留系统提示、最近一条用户消息和工具结果；完整历史始终保存在数据库。
- `clientMessageId` 建立用户级幂等约束或短期缓存，网络重试返回原结果。

## 8. 前端全局面板方案

### 8.1 组件树

在 `frontend/src/layout/Layout.vue` 的全局 shell 中挂载：

```text
Layout
├── Sidebar
├── Navbar
├── router-view
├── AgentLauncher
└── AgentPanel
    ├── AgentPanelHeader
    ├── AgentSessionDrawer
    ├── AgentMessageList
    │   ├── MarkdownRenderer
    │   ├── ChartAttachment
    │   ├── SourceCitation
    │   └── SuggestionActions
    └── AgentComposer
```

组件建议放在：

```text
frontend/src/components/Agent/
  AgentLauncher.vue
  AgentPanel.vue
  AgentMessageList.vue
  AgentComposer.vue
  AgentSessionDrawer.vue
  AgentSuggestionActions.vue
  agent-types.ts
frontend/src/stores/agent.ts
frontend/src/api/modules/agent.ts
```

### 8.2 状态与路由感知

Pinia `useAgentStore` 管理：

- `visible`、`panelMode`、`loading`、`sending`；
- `activeSessionId`、session 列表、当前消息；
- `routeContext`：`path`、`name`、`meta.title`、安全的 query 白名单；
- `pendingConfirmation`（P1 预留）；
- `lastError` 和 quota 状态。

在 `router.afterEach` 中只更新 Agent Store 的页面上下文，不自动发送消息。上下文使用白名单：

```typescript
interface AgentRouteContext {
  path: string;
  name?: string;
  title?: string;
  module?: 'dashboard' | 'creation' | 'seo' | 'geo' | 'settings' | 'other';
}
```

不得将 token、完整 query、表单正文、API 配置、用户密码或外部密钥上传给 Agent。

### 8.3 复用 GEOChat 基建

可直接复用：

- `MarkdownRenderer`；
- Bar/Line/Radar 图表组件；
- 消息气泡、打字指示器、建议标签的视觉和交互模式；
- `seoChat.send` 的 Axios/错误处理思路。

不直接复用 `GEOChat.vue` 作为全局组件，原因是其请求固定为 `/api/v1/chat/message`、上下文固定为 GEO、会话状态为组件局部状态。建议抽取消息渲染子组件，Agent 使用新的 `/api/v1/agent` API 模块。

### 8.4 交互与错误状态

- 桌面端右侧面板宽度约 380px，遮挡层级低于全局认证/错误模态框；
- 面板打开不改变当前路由；建议动作 `navigate` 才触发路由跳转；
- 输入框 Ctrl+Enter 发送，Enter 换行行为需与设计稿确认；
- 首次打开创建或恢复最近一个 Agent 会话；关闭面板不清空会话；
- 429 显示剩余配额和重置时间；503 显示重试；无数据显示配置引导；
- P1 写操作建议必须渲染为明确确认卡片，不能把普通建议标签当作确认。

## 9. Strands Agents SDK 与自研 ToolRegistry 评估

### 9.1 当前仓库证据

`examples/strands_demo.py`、`strands_demo_local.py` 和 `strands_gemini_demo.py` 展示了：

- `@tool` 装饰器注册函数；
- `Agent(model, tools, system_prompt)` 创建代理；
- 直接使用 Strands 的 OpenAI 兼容或 Gemini 模型对象；
- 演示包含同步调用和示例模型密钥读取。

当前业务代码和依赖清单未发现 Strands 已接入 `ai_model_manager`、auth 或 quota 链路。因此 examples 证明 SDK 可运行，不证明它满足生产边界。

### 9.2 对比

| 维度 | 自研 ToolRegistry | Strands Agents SDK |
|---|---|---|
| 现有适配层复用 | 直接调用 `AIModelManager.chat` | 需实现自定义模型 adapter 或绕过现有管理器 |
| auth/quota | 可在 Agent API 和 executor 统一控制 | 需额外包裹 SDK 执行生命周期 |
| 工具白名单/租户隔离 | 元数据和策略完全可控 | 需确认 SDK 工具暴露和上下文隔离模型 |
| 多轮持久化 | 直接绑定 chat 表 | 需自行同步 SDK memory 与数据库 |
| 可观测性 | 按现有日志/usage_tracker 设计 | 需适配 SDK 回调和 tracing |
| 依赖风险 | 无新增运行时依赖 | 增加版本、模型 provider 和异步兼容风险 |
| 复杂编排 | 首期需自行实现简单计划 | SDK 可能更适合工具循环/复杂编排 |
| MVP 交付速度 | 高 | 需先打通 adapter、quota、持久化 |

### 9.3 结论

MVP 选择自研 ToolRegistry。保留如下扩展点：

```python
class AgentRuntime(Protocol):
    async def run(self, request: AgentRequest, context: AgentContext) -> AgentResult:
        ...

class DefaultAgentRuntime(AgentRuntime):
    # 规则/LLM 路由 + 自研 ToolRegistry
    pass

class StrandsAgentRuntime(AgentRuntime):
    # 后续实验；必须通过 ModelGateway、ToolPolicy 和 QuotaContext
    pass
```

只有在下列条件同时满足时再引入 Strands 运行时：

- 能将模型调用接入 `AIModelManager`，不在 SDK 内另建供应商凭据链；
- 工具调用前后仍经过统一 Policy Engine；
- 会话消息、配额、审计和失败回退可被外层接管；
- 通过同一组路由、越权、重复执行和配额测试；
- 复杂多工具编排收益足以抵消运行时依赖和调试成本。

## 10. MVP 范围界定

### 10.1 推荐范围：MVP A+

为同时满足需求中的 P0 对话和内容创作体验，建议采用以下边界：

包含：

- 全局悬浮入口和桌面侧边面板；
- 单用户多轮会话和历史持久化；
- 规则 + LLM 意图路由；
- 产品功能导航建议；
- GSC/SEO/GEO 只读分析和空态引导；
- 复用已有消息建议、Markdown 和图表附件；
- `content.generate.preview` 临时内容预览；生成结果不直接写入内容库、不发布；
- AGENT_CHAT 配额计量、429 处理和模型使用记录。

不包含：

- 保存草稿、创建品牌、发起引用追踪、保存 Schema；
- 一键发布或任何外部平台写操作；
- 多 Agent 编排和定时推送；
- SSE/WebSocket 流式输出；
- 移动端全屏抽屉；
- 企业知识库/RAG。

### 10.2 为什么不在 MVP 开放动作执行

动作执行会同时引入权限、确认、幂等、回滚、审计和外部副作用。需求文档已将 REQ-010 标为 P1，而 AC-2 的“生成草稿”可以由临时预览满足；“保存草稿”必须等 P1 确认协议完成后再开放。

若产品坚持 MVP 直接包含保存或发布动作，必须先补充：

- 每个动作的对象选择和输入确认；
- 一次性 confirmation token；
- 写工具幂等键和重试语义；
- 操作审计和撤销/补偿策略；
- 失败后配额 refund 与用户可见状态；
- QA 的越权、重复提交和跨用户访问用例。

## 11. API 设计清单

### 11.1 接口列表

| 方法 | 路径 | 描述 | 优先级 |
|---|---|---|---|
| POST | `/api/v1/agent/sessions` | 创建全局 Agent 会话 | P0 |
| GET | `/api/v1/agent/sessions` | 当前用户会话列表，支持 limit/cursor | P0 |
| GET | `/api/v1/agent/sessions/{id}` | 会话详情和统计 | P0 |
| GET | `/api/v1/agent/sessions/{id}/messages` | 按时间游标读取消息 | P0 |
| POST | `/api/v1/agent/sessions/{id}/messages` | 发送消息，执行路由和只读工具 | P0 |
| GET | `/api/v1/agent/capabilities` | 返回功能、配置缺口和可用工具摘要 | P0 |
| DELETE | `/api/v1/agent/sessions/{id}` | 归档会话，不立即物理删除 | P1 |
| POST | `/api/v1/agent/sessions/{id}/confirmations` | 执行已展示的写动作 | P1 |

所有接口都需要 Bearer auth；除创建会话外均必须校验会话属于当前用户或当前配额主体。

### 11.2 错误码

| 错误码 | HTTP | 说明 |
|---|---:|---|
| `AGENT_UNAVAILABLE` | 503 | 模型或 Agent 运行时暂不可用 |
| `AGENT_QUOTA_EXCEEDED` | 429 | `agent_chat` 配额耗尽 |
| `AGENT_SESSION_NOT_FOUND` | 404 | 会话不存在或不属于当前用户 |
| `AGENT_INTENT_UNCLEAR` | 200 | 正常响应，要求用户澄清 |
| `AGENT_TOOL_NOT_ALLOWED` | 403 | 工具不在白名单或权限不足 |
| `AGENT_CONFIRMATION_REQUIRED` | 409 | 写动作需要二次确认 |
| `AGENT_DUPLICATE_REQUEST` | 409 | 幂等键已处理 |
| `AGENT_INPUT_TOO_LONG` | 422 | 输入超过限制 |

## 12. ADR

### ADR-001：全局 Agent 独立路由，保留 GEO Chat

状态：已接受

背景：现有 `/api/v1/chat` 与 GEOChat 页面有明确 SEO/GEO 专属语义；需求要求全局助手覆盖创作、SEO、GEO 和产品导航。

决策：新增 `/api/v1/agent` 路由和 Agent Runtime，复用底层模型、配额和消息渲染能力，不改变现有 GEO Chat API 合同。

后果：新增少量路由和服务层，但可以独立演进、灰度和回滚；同时避免全局场景污染 GEO 专属会话。

### ADR-002：MVP 采用自研 ToolRegistry，不把 Strands 作为硬依赖

状态：已接受

背景：Strands examples 已存在，但当前业务模型调用经过 `AIModelManager`，配额和认证在 FastAPI 依赖层，Strands 直接创建 provider model 会形成第二套运行时链路。

决策：MVP 采用自研注册表和执行器，通过 `ModelGateway` 复用 `AIModelManager.chat`；保留 `StrandsAgentRuntime` 扩展点，待完成适配和安全验证后再评估。

后果：首期实现工作量可控、可观测性和租户边界清晰；复杂多工具编排需要后续自行补齐或引入 SDK。

### ADR-003：MVP 禁止无确认的写工具

状态：已接受

背景：Agent 可能执行生成、创建、追踪、Schema 和发布等有副作用操作；模型意图识别存在误判，重试也可能重复执行。

决策：MVP 仅开放只读工具和不落库的内容预览。写工具统一延后到 P1，通过一次性确认 token、权限校验和幂等键执行。

后果：MVP 不能完成全自动业务闭环，但避免数据污染、重复发布和越权；为 P1 动作执行保留明确协议。

### ADR-004：会话使用 UUID 外部标识并按用户强隔离

状态：已接受

背景：会话需要跨页面、可恢复和可分页读取；连续整数 ID 易被枚举，且会话属于敏感业务上下文。

决策：`chat_sessions`、`chat_messages` 使用 UUID 字符串外部标识，所有读取和写入同时校验 user/org 归属。

后果：URL 和日志不泄漏可枚举序号；索引略大，但对会话规模可接受。

## 13. 技术风险

| 风险 | 影响 | 应对措施 |
|---|---|---|
| LLM 意图误路由 | 调错模块或给出错误建议 | 规则前置、JSON Schema、置信度阈值、unsupported 兜底、路由日志 |
| 提示词注入诱导工具调用 | 越权或数据泄露 | 模型只输出路由；ToolRegistry 白名单；Policy Engine 二次校验；不允许任意代码/SQL |
| 写工具重复执行 | 重复创建、重复发布 | MVP 禁止写工具；P1 使用确认 token、幂等键、状态机 |
| 多租户数据越权 | 严重隐私和合规风险 | user/org 上下文服务端注入；每个 repository 查询带归属条件；安全集成测试 |
| AIModelManager 未配置模型 | Agent 无法回复 | 返回 `AGENT_UNAVAILABLE`；提供设置页导航；保留规则帮助能力 |
| provider 能力不一致 | function calling 或结构化输出失败 | MVP 先用文本/JSON 路由；记录模型能力；不依赖供应商原生工具调用 |
| 配额扣减与异常不一致 | 用户额度损失或绕过 | 使用 `require_quota`；5xx refund；成功空态不退款；幂等请求不重复扣费 |
| 会话并发写入冲突 | 消息顺序错乱 | session 锁、pending 状态、clientMessageId 幂等、事务更新 |
| 上下文无限增长 | 成本上升、延迟增加 | 最近消息窗口、摘要压缩预留、输入/输出长度上限 |
| Strands 引入第二套模型链路 | 认证、成本和观测分裂 | MVP 不引入；后续只通过 ModelGateway 和统一 executor 接入 |
| 既有 GEOChat 改造回归 | GEO 专属功能受影响 | 维持旧路由合同；抽取展示组件而非重写 GEOChat；回归测试 |
| 外部 GSC/GEO 数据不可用 | 回复不完整 | 工具返回结构化 unavailable；Agent 给配置引导，不伪造数据 |

## 14. 验收与验证建议

后端：

- `QuotaFeature.AGENT_CHAT` 在所有 plan 限额中存在，配额自检通过；
- 未认证、跨用户 session、越权 tool_id、重复 clientMessageId 均有测试；
- 路由 JSON 无效、低置信度、模型不可用时规则兜底；
- 工具超时、领域服务异常、5xx 时配额 refund；
- Alembic 迁移可升级/回滚，SQLite 测试和 PostgreSQL CI 均通过；
- 会话消息按创建顺序返回，分页不重复不遗漏。

前端：

- 登录后任意受保护路由可打开/关闭全局面板；
- 路由切换更新上下文但不自动发送请求；
- 消息、Markdown、图表附件、建议标签和错误状态正确渲染；
- 429、503、无数据和会话恢复状态可见；
- 刷新页面后能从会话列表恢复历史；
- GEO Chat 原有路由和测试不回归。

安全与质量：

- 不记录 API key、Bearer token、密码或完整敏感正文；
- 工具日志只保存输入摘要和结构化状态；
- 单用户活跃会话数量、输入长度和请求超时有明确限制；
- Agent API 端到端延迟和模型 token 使用量进入现有监控。

## 15. 交付顺序

1. 后端先完成 QuotaFeature、会话模型/迁移、Agent API 契约和只读 ToolRegistry。
2. 前端抽取 GEOChat 通用展示组件，挂载全局 Agent 面板和 Pinia store。
3. 接入 `AIModelManager` 的 LLM 路由，并实现规则兜底。
4. 接入 SEO/GEO 只读工具和临时内容预览工具。
5. QA 完成鉴权、配额、会话隔离、模型故障、工具白名单和 GEOChat 回归验证。
6. P1 再单独评审写工具确认协议，不与 MVP 合并发布。

## 16. 待产品确认项

以下问题不阻塞本架构落地，但需要 PM 在开发前定稿：

- Agent 正式产品名称；
- `content.generate.preview` 是否纳入 MVP A+；
- free 套餐 `agent_chat` 月度配额具体数值；
- 会话保留周期和删除/导出策略；
- 是否将 Agent 纳入付费套餐门槛；
- 流式输出是否在 MVP 后立即进入 M2。
