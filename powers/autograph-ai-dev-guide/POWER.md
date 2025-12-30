---
name: "autograph-ai-dev-guide"
displayName: "Autograph.ai 开发指南"
description: "Autograph.ai 智能内容创作平台的完整开发指南，包含项目架构、开发环境搭建、常用命令和最佳实践"
keywords: ["autograph", "内容创作", "ai生成", "vue3", "fastapi", "全栈开发"]
author: "Autograph.ai Team"
---

# Autograph.ai 开发指南

## Overview

Autograph.ai 是一个基于 AI 的智能内容创作与多平台发布系统，专为个人创作者和小团队设计。本 Power 提供完整的开发指南，帮助开发者快速上手项目开发。

**核心功能模块：**
- 📊 智能数据采集 - 支持微博、知乎、抖音等多平台热点采集
- 🧠 AI 内容生成 - 集成通义千问、文心一言、智谱AI等国产大模型
- 📤 多平台发布 - 一键发布到微信公众号、微博、知乎等平台
- ⚙️ 智能管理后台 - 可视化数据面板和配置管理

## 技术栈

### 前端
- **框架**: Vue.js 3.4 + Composition API
- **构建工具**: Vite 5.0
- **UI 组件库**: Element Plus 2.4
- **状态管理**: Pinia 2.1
- **路由**: Vue Router 4.2
- **HTTP 客户端**: Axios 1.6
- **图表**: ECharts 5.4

### 后端
- **框架**: FastAPI 0.104
- **服务器**: Uvicorn
- **ORM**: SQLAlchemy 2.0
- **数据验证**: Pydantic 2.5
- **数据库**: SQLite (开发) / PostgreSQL (生产)

### AI 集成
- 通义千问 (DashScope)
- 文心一言 (百度千帆)
- 智谱AI (GLM-4)
- OpenAI (备用)

## Onboarding

### 环境要求

```
Node.js: >= 18.0
Python: >= 3.9
Git: 最新版本
内存: 8GB+ (推荐 16GB)
```

### 快速开始

**1. 克隆项目**
```bash
git clone https://github.com/your-org/autograph-ai.git
cd autograph-ai
```

**2. 后端设置**
```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 复制环境变量
cp .env.example .env
# 编辑 .env 配置必要的 API 密钥

# 启动后端
python main.py
```

**3. 前端设置**
```bash
cd frontend

# 安装依赖
npm install

# 复制环境变量
cp .env.example .env

# 启动前端
npm run dev
```

**4. 访问应用**
- 前端: http://localhost:5173
- 后端 API 文档: http://localhost:8888/docs

## 项目结构

```
autograph-ai/
├── frontend/                 # 前端 Vue.js 应用
│   ├── src/
│   │   ├── views/           # 页面视图
│   │   │   ├── Dashboard/   # 仪表盘
│   │   │   ├── DataCollection/  # 数据采集
│   │   │   ├── AIGeneration/    # AI 生成
│   │   │   ├── Publishing/      # 内容发布
│   │   │   ├── CreationCenter/  # 创作中心
│   │   │   └── Settings/        # 系统设置
│   │   ├── components/      # 公共组件
│   │   ├── composables/     # 组合式函数
│   │   ├── stores/          # Pinia 状态
│   │   ├── api/             # API 接口
│   │   ├── utils/           # 工具函数
│   │   └── styles/          # 样式文件
│   └── vite.config.js
│
├── backend/                  # 后端 FastAPI 应用
│   ├── routers/             # API 路由
│   ├── services/            # 业务服务
│   │   ├── crawlers/        # 爬虫适配器
│   │   ├── ai_adapters/     # AI 模型适配器
│   │   ├── collectors/      # 数据采集器
│   │   └── storage/         # 存储服务
│   ├── models/              # 数据模型
│   ├── middleware/          # 中间件
│   ├── migrations/          # 数据库迁移
│   └── main.py              # 应用入口
│
├── database/                 # 数据库文件和迁移
├── docs/                     # 项目文档
├── scripts/                  # 脚本工具
└── docker-compose.yml        # Docker 配置
```

## 常用命令

### 前端命令

```bash
# 开发服务器
npm run dev

# 构建生产版本
npm run build

# 代码检查
npm run lint

# 代码格式化
npm run format

# 运行测试
npm run test

# 预览构建结果
npm run preview
```

### 后端命令

```bash
# 启动开发服务器
python main.py

# 或使用 uvicorn（支持热重载）
uvicorn main:app --reload --host 0.0.0.0 --port 8888

# 运行测试
pytest

# 运行数据库迁移
python run_migrations.py
```

### 数据库命令

```bash
# 初始化数据库
python scripts/init_database.py

# 运行迁移
python backend/run_migrations.py

# AI 模型配置迁移
python backend/migrations/migrate_ai_models_from_env.py
```

## 环境变量配置

### 必需配置

```env
# 数据库
DATABASE_TYPE=sqlite
SQLITE_DATABASE_PATH=./database/autograph_ai.db

# 安全密钥
SECRET_KEY=your-secret-key-here

# AI 模型（至少配置一个）
DASHSCOPE_API_KEY=your_dashscope_api_key
# 或
ZHIPU_API_KEY=your_zhipu_api_key
```

### 可选配置

```env
# PostgreSQL（生产环境）
DATABASE_URL=postgresql://user:pass@host:5432/autograph

# Redis 缓存
REDIS_ENABLE=true
REDIS_HOST=localhost
REDIS_PORT=6379

# 数据采集 API
JUHE_API_KEY=your_juhe_api_key
JINA_READER_API_KEY=your_jina_api_key

# RSSHub
RSSHUB_BASE_URL=http://localhost:1200
RSSHUB_ENABLED=true
```

## API 端点概览

### 认证
| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/auth/login` | 用户登录 |
| POST | `/api/auth/register` | 用户注册 |
| GET | `/api/auth/me` | 获取当前用户 |

### 数据采集
| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/data-collection/collect` | 执行数据采集 |
| GET | `/api/data-collection/history` | 采集历史 |
| GET | `/api/data-collection/platforms` | 支持的平台 |

### AI 生成
| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/ai-generation/generate` | 生成内容 |
| GET | `/api/ai-generation/contents` | 内容列表 |
| GET | `/api/ai-models/list` | AI 模型列表 |

### 发布
| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/publishing/publish` | 发布内容 |
| GET | `/api/publishing/records` | 发布记录 |

## 开发规范

### 前端规范

**组件命名**
- 使用 PascalCase: `DataCollectionForm.vue`
- 组合式函数使用 `use` 前缀: `useDataCollection.js`

**目录组织**
```
views/DataCollection/
├── index.vue              # 主页面
├── components/            # 页面专用组件
│   ├── CollectionForm.vue
│   └── CollectionHistory.vue
└── composables/           # 页面专用组合式函数
    └── useDataCollectionToolbar.js
```

**状态管理**
```javascript
// stores/user.js
import { defineStore } from 'pinia'

export const useUserStore = defineStore('user', {
  state: () => ({
    userInfo: null,
    token: null
  }),
  actions: {
    async login(credentials) {
      // 登录逻辑
    }
  }
})
```

### 后端规范

**路由组织**
```python
# routers/data_collection.py
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/api/data-collection", tags=["数据采集"])

@router.post("/collect")
async def collect_data(request: CollectRequest):
    # 采集逻辑
    pass
```

**服务层模式**
```python
# services/collector_manager.py
class CollectorManager:
    async def collect(self, platform: str, params: dict):
        adapter = self._get_adapter(platform)
        return await adapter.collect(params)
```

## Troubleshooting

### 前端问题

**端口被占用**
```bash
# 修改 .env
VITE_PORT=5174

# 或启动时指定
npm run dev -- --port 5174
```

**依赖安装失败**
```bash
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

### 后端问题

**虚拟环境激活失败 (Windows PowerShell)**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**数据库连接失败**
```bash
# 检查数据库文件路径
# 确保 database 目录存在
mkdir -p database
```

**AI API 调用失败**
- 检查 API 密钥是否正确配置
- 检查网络连接
- 查看后端日志获取详细错误

### 常见错误

**CORS 错误**
确保后端 CORS 配置正确：
```python
# main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**JWT Token 过期**
```env
# 增加 token 有效期（分钟）
ACCESS_TOKEN_EXPIRE_MINUTES=10080  # 7天
```

## Best Practices

### 开发建议

1. **使用 TypeScript 类型提示** - 前端组件 props 使用 defineProps 类型定义
2. **组合式函数复用** - 将可复用逻辑抽取到 composables
3. **API 错误处理** - 统一使用 request.js 中的错误处理
4. **主题适配** - 新组件需同时支持亮色和暗色主题
5. **性能优化** - 大列表使用虚拟滚动，图片使用懒加载

### Git 提交规范

```
feat: 新功能
fix: Bug 修复
docs: 文档更新
style: 代码格式
refactor: 重构
test: 测试相关
chore: 构建/工具
```

### 测试建议

- 前端使用 Vitest 进行单元测试
- 后端使用 pytest + hypothesis 进行属性测试
- E2E 测试使用 Playwright

## Available Steering Files

本 Power 包含以下详细指南，可按需加载：

| 文件 | 描述 | 适用场景 |
|------|------|----------|
| **crawler-development.md** | 爬虫开发指南 | 添加新平台爬虫、降级策略、合规性 |
| **ai-integration.md** | AI 模型集成指南 | 添加新 AI 模型、提示词管理、成本控制 |
| **design-system.md** | 主题系统和设计规范 | 主题开发、样式规范、响应式设计 |
| **database-migrations.md** | 数据库迁移指南 | 迁移脚本编写、SQLite/PostgreSQL 切换 |
| **deployment.md** | 部署和运维指南 | Docker 部署、MinIO、生产环境配置 |
| **coding-standards.md** | 代码规范指南 | 前后端代码规范、命名约定、Git 提交规范 |

使用方式：
```
Call action "readSteering" with powerName="autograph-ai-dev-guide", steeringFile="crawler-development.md"
```

## 相关资源

- [Vue 3 文档](https://vuejs.org/)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Element Plus 文档](https://element-plus.org/)
- [Pinia 文档](https://pinia.vuejs.org/)

---

**项目**: Autograph.ai  
**技术栈**: Vue 3 + FastAPI + SQLite/PostgreSQL
