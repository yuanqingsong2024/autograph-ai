# 🤖 Autograph.ai

> AI 内容创作 + SEO/GEO 优化 + 多平台发布系统（SEO SaaS 方向）

一个基于 AI 的智能内容创作平台，支持 SEO 关键词研究、GEO（生成式引擎优化）、AI 内容生成与优化、多平台发布。面向独立博主和内容营销团队设计。

## ✨ 核心功能

### 📊 SEO 关键词研究
- 关键词挖掘与竞争度分析
- 搜索趋势追踪与热点发现
- 内容策略建议

### 🎯 GEO 生成式引擎优化
- **E-E-A-T 评估**：经验、专业性、权威性、可信度分析
- **结构化数据生成**：自动生成 JSON-LD Schema（Article/FAQ/HowTo）
- **主题集群分析**：语义覆盖度评估与缺口识别
- **权威性评分**：数据来源权威等级评估
- **时效性检测**：内容数据过期预警
- **语义关键词分析**：AI 搜索引擎友好度优化
- **多媒体适配**：图片 Alt、视频结构分析
- **竞品对比分析**：GEO 得分横向对比

### 🧠 AI 内容生成
- **多模型支持**：Claude、文心一言、智谱 AI、OpenAI GPT 系列
- **SEO 优化内容**：根据目标关键词生成搜索引擎友好的文章
- **内容改写与优化**：一键优化现有内容质量
- **批量生成**：支持批量内容生产

### 🔍 网站审计
- 页面级审计与报告生成
- 技术 SEO 问题检测
- 批量网站健康检查

### 📤 多平台发布
- **多平台支持**：微信公众号、微博、知乎、小红书等
- **格式自动适配**：不同平台内容格式自动转换
- **发布历史追踪**：完整的发布记录与状态监控

### ⚙️ 智能管理后台
- **配额管理**：用户额度追踪与限制
- **API 密钥管理**：多 AI 模型密钥统一管理（加密存储）
- **系统配置**：灵活的系统参数配置

## 🔧 技术架构

### 核心技术栈

| 层级 | 技术选型 | 说明 |
|---|---|---|
| 前端 | Vue 3 + TypeScript + Vite | Composition API + Pinia + Tiptap 富文本 |
| 后端 | FastAPI (Python 3.12) | 异步 API + SQLAlchemy 2.0 + Alembic |
| 数据库 | PostgreSQL（生产）/ SQLite（开发）| 统一数据库连接池 |
| AI 集成 | DashScope / OpenAI / ZhipuAI / Ernie | 统一 SDK 抽象层 |
| 数据采集 | 自研爬虫 + Jina Reader + 聚合数据 API | |
| 对象存储 | MinIO（可选）/ Railway 内置 PostgreSQL | |
| 部署 | Vercel（前端）+ Railway（后端 + PostgreSQL）| ~$10/月 |

### 系统架构

```
                         用户浏览器
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│   Vercel（前端）                              Vue 3 SPA │
│   *.vercel.app                                 axios 直连│
└────────────────────────┬────────────────────────────────┘
                         │ HTTP / Authorization: Bearer
                         ▼
┌─────────────────────────────────────────────────────────┐
│   Railway（后端）                 FastAPI + uvicorn      │
│   *.up.railway.app       JWT 认证 / 速率限制 / Alembic  │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  SEO 路由     │  │  AI 内容路由  │  │  发布路由    │  │
│  │  /api/seo/*   │──│  /api/ai/*   │──│  /api/pub/*  │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│   Railway PostgreSQL add-on  │  MinIO（可选）│  Redis（可选）│
└─────────────────────────────────────────────────────────┘
```

### 项目结构

```
autograph.ai/
├── backend/                    # FastAPI 后端
│   ├── main.py                 # 应用入口（启动命令: uvicorn main:app）
│   ├── alembic/                # 数据库迁移（Alembic）
│   │   └── versions/           # 迁移脚本（26 张表，一次性 initial_schema）
│   ├── routers/                # API 路由
│   │   ├── seo.py              # SEO 关键词/内容路由
│   │   ├── ai_content.py       # AI 生成路由
│   │   ├── auth.py             # 注册/登录/配额路由
│   │   ├── publish.py          # 发布管理路由
│   │   └── health.py           # 健康检查
│   ├── services/               # 业务逻辑层
│   │   ├── seo_analyzer.py     # SEO 分析服务
│   │   ├── ai_generators/      # AI 模型适配器（Claude/文心/智谱/OpenAI）
│   │   ├── collectors/         # 数据采集器（微博/知乎/抖音/通用）
│   │   ├── publishers/          # 多平台发布器（公众号/微博/小红书等）
│   │   └── workflow_engine.py  # 工作流引擎
│   ├── core/                   # 核心模块
│   │   ├── database.py         # 数据库连接（统一连接池）
│   │   ├── security.py         # JWT 认证 + API Key 加密
│   │   ├── limiter.py          # 速率限制（slowapi）
│   │   └── config.py           # 配置管理（pydantic-settings）
│   └── tests/                  # pytest 测试
│       └── unit/               # 单元测试（368 passed）
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面视图
│   │   │   ├── Dashboard/      # 仪表盘
│   │   │   ├── CreationCenter/ # 创作中心（AI 生成/改写）
│   │   │   ├── SEOContent/     # SEO 内容管理
│   │   │   └── Settings/       # 系统配置
│   │   ├── components/         # 可复用组件
│   │   ├── composables/        # 组合式函数（Pinia store 替代方案）
│   │   ├── api/                # API 调用封装
│   │   └── stores/             # Pinia 状态管理
│   ├── styles/                 # 样式系统
│   │   ├── dark-unified.css    # 暗色主题核心
│   │   └── *.module.css        # CSS 模块化拆分
│   └── package.json
│
├── autograph-content-sdk/      # Python SDK（已解耦，可独立发布）
│   ├── pyproject.toml          # Poetry 包配置
│   ├── src/
│   │   ├── analyzers/         # 分析器（SEO/GEO/E-E-A-T/Schema/主题集群）
│   │   ├── processors/         # 处理器（优化/改写/生成）
│   │   └── adapters/           # AI 适配器
│   └── tests/                  # SDK 测试（33 passed）
│
├── docs/
│   ├── DEPLOYMENT.md           # 生产部署指南
│   └── GEO功能增强开发文档.md   # GEO 功能详细设计
│
├── .github/workflows/ci.yml    # CI 配置（pytest + vue-tsc）
├── railway.json                # Railway 部署配置
├── Procfile                    # Railway 启动命令
└── DEVELOPMENT_PLAN.md         # 开发规划（单一规划真相源）
```

## 🚀 快速开始

### 环境要求

- **Python**: 3.12（后端）
- **Node.js**: 18+（前端）
- **Docker Desktop**: 仅本地开发需要（MinIO / RSSHub / Browserless 可选）

### 一键部署（本地开发，推荐）

**macOS / Linux：**
```bash
chmod +x deploy.sh && ./deploy.sh
```

**Windows：**
```cmd
deploy.bat
```

脚本自动完成：环境检查 → 安装依赖 → 初始化数据库 → 构建前端 → 启动后端 + 前端。

### 手动启动

**后端：**
```bash
cd backend
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8888
```

**前端（新窗口）：**
```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

### 验证启动成功

| 服务 | 地址 | 说明 |
|---|---|---|
| 前端 | http://localhost:4173 | Vite preview（生产构建）|
| 前端开发服务器 | http://localhost:5173 | Vite dev（热更新）|
| 后端 API | http://localhost:8888 | FastAPI |
| API 文档 | http://localhost:8888/docs | Swagger 文档 |
| 健康检查 | http://localhost:8888/api/health | 返回 200 即正常 |

### 数据库初始化

首次启动后端时，Alembic 自动执行迁移（如使用 SQLite）：
```bash
cd backend && alembic upgrade head
```

## 🌐 生产部署

生产环境使用 **Vercel（前端）+ Railway（后端 + PostgreSQL）** 架构，预估成本 **$10/月**。

详细部署步骤见 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)。

## 🧪 测试

```bash
# 后端测试（368 个测试用例）
cd /Volumes/software/new-code/autograph.ai
python -m pytest backend/tests/ -v

# 前端类型检查
cd frontend && npx vue-tsc --noEmit

# SDK 测试（33 个测试用例）
cd autograph-content-sdk && python -m pytest tests/ -v
```

## 🗺️ 开发路线图

| 版本 | 状态 | 内容 |
|---|---|---|
| v0.9 | ✅ 完成 | SDK 解耦 + SEO SaaS MVP 代码切片 |
| v1.0 | ✅ 完成 | GEO 功能增强（E-E-A-T/Schema/主题集群/权威性/时效性） |
| v2.0 | 📋 规划中 | 网站审计 + 多用户支持 + 团队协作 |

当前开发进度详见 [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md)。

## 📂 相关文档

| 文档 | 用途 |
|---|---|
| `DEVELOPMENT_PLAN.md` | 开发规划总览（单一规划真相源）|
| `ITERATION_PLAN.md` | 迭代执行追踪（2 周里程碑）|
| `docs/DEPLOYMENT.md` | Vercel + Railway 生产部署指南 |
| `docs/GEO功能增强开发文档.md` | GEO 功能详细设计文档 |
| `docs/roadmap/implementation-tasks.md` | 12 个月功能路线图（远期参考）|
| `autograph-content-sdk/REFACTORING_PLAN.md` | SDK 解耦重构记录 |

---

⭐ **提示**：首次部署完成后，请访问系统配置页面配置 AI API 密钥（至少一个），才能正常使用内容生成功能。

---

📝 **最后更新**：2026-08-22
