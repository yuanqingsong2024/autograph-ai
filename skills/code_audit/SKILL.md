---
name: code_audit
description: 基于项目全局规则进行代码质量、规范和安全审计
---

# 代码审计 (Code Audit) Skill

此 Skill 旨在指导 AI 严格按照 `Autograph.ai` 项目的核心强制规则进行代码审查。

## 🎯 核心审计清单

在审查代码时，请逐项检查以下规则的合规性。

### 1. 语言与文档 (Language & Docs)
- [ ] **强制中文**: 所有代码注释、文档、Git 提交信息必须使用**中文**。
- [ ] **文档完整性**: 复杂逻辑是否有清晰的“Why”注释。

### 2. 类型安全 (Type Safety)
- [ ] **TypeScript**:
    - [ ] 🚫 严禁使用 `any` 类型。
    - [ ] ✅ 必须使用 `interface` 或 `type` 定义所有数据结构。
    - [ ] ✅ props 必须使用 `defineProps` 并包含类型定义。
- [ ] **Python**:
    - [ ] ✅ 使用 Pydantic 模型 (`ResponseModel[T]`) 定义响应。
    - [ ] ✅ 函数参数和返回值必须有完整的类型注解。

### 3. 代码整洁与结构 (Clean Code)
- [ ] **DRY 原则**: 重复逻辑超过 3 行应提取为函数或组件。
- [ ] **复杂度控制**:
    - 单函数建议 < 50 行。
    - 单文件建议 < 500 行。
- [ ] **Vue 规范**:
    - 必须使用 Composition API + `<script setup lang="ts">`。
    - 状态管理必须使用 Pinia。
- [ ] **FastAPI 规范**:
    - 所有 I/O 操作必须使用 `async/await`。

### 4. 错误处理与安全 (Error Handling & Security)
- [ ] 🚫 禁止使用裸露的 `console.log` 或 `print`。
- [ ] ✅ 使用结构化日志记录 (Frontend: console.error / Backend: structlog)。
- [ ] ✅ SQL 查询必须防注入（使用 ORM 或参数化查询）。
- [ ] ✅ 所有的异常必须被捕获并转换为统一的错误响应格式。

### 5. 项目特定规范 (Project Specifics)

#### 前端 (Frontend)
- [ ] **目录结构**:
    - 页面组件必须位于 `views/模块名/index.vue`。
    - 页面专用组件放入 `views/模块名/components/`。
    - 页面逻辑提取到 `views/模块名/composables/`。
- [ ] **状态管理**: 必须使用 Pinia (`stores/`)，严禁使用 Vuex。
- [ ] **组件命名**: 文件名和组件名必须使用 PascalCase (e.g., `UserCard.vue`)。

#### 后端 (Backend)
- [ ] **分层架构**: 遵循 Router -> Service -> Repository/Adapter 调用链。
    - Router: 仅处理 HTTP 请求/响应。
    - Service: 处理核心业务逻辑。
    - Repository: 处理数据库交互。
- [ ] **数据库 (PostgreSQL)**:
    - 必须使用 SQLAlchemy 2.0 异步语法 (`await session.execute(select(...))`)。
    - 禁止同步 IO 操作。

#### 全局 (Global)
- [ ] **文件位置**: 新增文件必须放置在正确的子目录中，禁止在根目录或父级目录乱放文件。

## 🛠️ 审查输出模板

如果发现问题，请使用以下格式输出审查建议：

```markdown
### 🚨 代码审计发现

#### [文件名/模块名]

**1. 类型安全问题**
- ❌ 第 X 行:使用了 `any` 类型，建议定义接口 `UseXxxProps`。

**2. 规范违规**
- ❌ 第 Y 行: 注释使用了英文，请改为中文。
- ❌ 第 Z 行: `console.log` 应移除或改为日志记录。

**3. 优化建议**
- 💡 该段逻辑重复出现，建议提取为 `useXxx` hook。
```
