---
inclusion: always
---

# Autograph.ai 项目上下文

## 项目概述

Autograph.ai 是一个基于 AI 的智能内容创作与多平台发布系统。

## 技术栈速查

### 前端
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue.js | 3.4 | 核心框架 |
| Vite | 5.0 | 构建工具 |
| Element Plus | 2.4 | UI 组件库 |
| Pinia | 2.1 | 状态管理 |
| Axios | 1.6 | HTTP 客户端 |
| ECharts | 5.4 | 图表 |

### 后端
| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.104 | Web 框架 |
| SQLAlchemy | 2.0 | ORM |
| Pydantic | 2.5 | 数据验证 |
| SQLite/PostgreSQL | - | 数据库 |

### AI 模型
- 通义千问 (DashScope)
- 文心一言 (百度千帆)
- 智谱AI (GLM-4)

## 核心模块

### 1. 数据采集 (DataCollection)
- 路径: `frontend/src/views/DataCollection/`
- 后端: `backend/services/crawlers/`
- 支持平台: 微博、知乎、抖音

### 2. AI 生成 (AIGeneration)
- 路径: `frontend/src/views/AIGeneration/`
- 后端: `backend/services/ai_adapters/`
- 功能: 内容生成、改写、优化

### 3. 内容发布 (Publishing)
- 路径: `frontend/src/views/Publishing/`
- 后端: `backend/routers/publishing.py`
- 支持: 多平台一键发布

### 4. 创作中心 (CreationCenter)
- 路径: `frontend/src/views/CreationCenter/`
- 功能: 整合采集、生成、发布流程

## 关键文件位置

### 配置文件
- 前端环境: `frontend/.env`
- 后端环境: `backend/.env` 或根目录 `.env`
- MCP 配置: `.kiro/settings/mcp.json`

### 样式系统
- 设计令牌: `frontend/src/styles/tokens/`
- 主题文件: `frontend/src/styles/themes/`
- 组件样式: `frontend/src/styles/components/`

### API 接口
- 前端 API: `frontend/src/api/index.js`
- 后端路由: `backend/routers/`

### 组合式函数
- 公共: `frontend/src/composables/`
- 页面专用: `frontend/src/views/*/composables/`

## 常用命令

```bash
# 前端开发
cd frontend && npm run dev

# 后端开发
cd backend && python main.py

# 运行测试
cd frontend && npm run test
cd backend && pytest

# 数据库迁移
python backend/run_migrations.py
```

## 端口配置

- 前端: 5173
- 后端: 8888
- API 文档: http://localhost:8888/docs

## 数据库

### 开发环境
- 类型: SQLite
- 路径: `database/autograph_ai.db`

### 生产环境
- 类型: PostgreSQL
- 配置: `DATABASE_URL` 环境变量

## 测试框架

### 前端
- 单元测试: Vitest
- 属性测试: fast-check
- E2E: Playwright

### 后端
- 单元测试: pytest
- 属性测试: hypothesis

## 注意事项

1. **主题适配**: 所有新组件必须支持亮色/暗色主题
2. **响应式**: 考虑移动端适配
3. **错误处理**: 使用统一的错误处理机制
4. **API 格式**: 遵循 `{ code, data, message }` 格式
5. **类型安全**: 避免使用 `any` 类型
