# 🤖 Autograph.ai

> AI 内容创作 + SEO/GEO 优化 + 多平台发布系统（SEO SaaS 方向）

一个基于 AI 的智能内容创作平台，支持 SEO 关键词研究、GEO（生成式引擎优化）、AI 内容生成与优化、多平台发布。面向独立博主和内容营销团队设计。

**GEO 交付工作台**：支持品牌工作台、诊断、内容资产、评审与交付，以及 GEO 监控和复测流程。内部阶段验收材料不随本公开源码交接发布。

## ✨ 核心功能

### 📊 SEO 关键词研究
- 关键词挖掘与竞争度分析
- 搜索趋势追踪与热点发现
- 内容策略建议

### 🎯 GEO 生成式引擎优化
- **E-E-A-T 评估**：经验，专业性、权威性、可信度分析
- **结构化数据生成**：自动生成 JSON-LD Schema（Article/FAQ/HowTo）
- **主题集群分析**：语义覆盖度评估与缺口识别
- **权威性评分**：数据来源权威等级评估
- **时效性检测**：内容数据过期预警
- **语义关键词分析**：AI 搜索引擎友好度优化
- **多媒体适配**：图片 Alt、视频结构分析
- **竞品对比分析**：GEO 得分横向对比

### 🚀 SEO 增长功能（基于 Sorank 研究）
- **GEO Citability Score**：评估内容被 AI 搜索引擎引用的可能性（0-100 分）
  - 5 维度评分：Answer Block (30%) / Self-Containment (25%) / Structure (20%) / Statistics (15%) / Authority (10%)
- **Answer Block 检测**：自动识别内容中的 Answer Block 质量，提供优化建议
- **Quick-Win 关键词检测**：识别 4-20 名的潜在排名提升机会
- **流量波动预警**：自动检测流量异常（周/月/年对比），及时告警
- **AI 对话式分析**：自然语言查询 SEO 数据（"本周流量是多少？"）
- **MCP 兼容接口**：支持 Claude、Cursor 等 AI 工具直接查询 SEO 数据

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
- **多平台支持**：微信公众号、微博、小红书、今日头条（知乎仅支持采集，不支持发布）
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

> 时间约定：数据库中的时间统一按 **UTC** 存储（PostgreSQL 连接强制会话 `timezone=UTC`，SQLite 的 `CURRENT_TIMESTAMP` 本身为 UTC），详见 [DEPLOY.md](DEPLOY.md#33-配置环境变量) 中的"数据库时区"说明。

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
│   │   ├── geo_score.py        # GEO Citability Score 路由
│   │   ├── keyword_quick_wins.py # Quick-Win 关键词路由
│   │   ├── traffic_alerts.py   # 流量预警路由
│   │   ├── seo_chat.py         # SEO AI 聊天路由
│   │   ├── mcp_compatible.py   # MCP 兼容接口路由
│   │   └── health.py           # 健康检查
│   ├── services/               # 业务逻辑层
│   │   ├── seo_analyzer.py     # SEO 分析服务
│   │   ├── quick_win_detector.py   # Quick-Win 关键词检测
│   │   ├── traffic_alert_detector.py # 流量波动预警
│   │   ├── gsc_data_store.py   # GSC 历史数据存储
│   │   ├── geo_chatbot.py      # GEO AI 聊天机器人
│   │   ├── answer_block_optimizer.py # Answer Block 优化
│   │   ├── quota_engine.py     # 配额引擎（Redis 或开发内存回退）
│   │   ├── billing/stripe_service.py # Stripe 支付服务
│   │   ├── collectors/
│   │   │   └── unified_trending_adapter.py # 统一热点话题适配器
│   │   │       ├── GoogleTrendsAdapter # Google 趋势
│   │   │       ├── RedditRSSAdapter   # Reddit RSS
│   │   │       └── WeiboAdapter     # 微博热搜
│   │   ├── ai_generators/      # AI 模型适配器（Claude/文心/智谱/OpenAI）
│   │   ├── collectors/         # 数据采集器（微博/知乎/抖音/通用）
│   │   ├── publishers/         # 多平台发布器（公众号/微博/小红书等）
│   │   └── workflow_engine.py  # 工作流引擎
│   ├── core/                   # 核心模块
│   │   ├── database.py         # 数据库连接（统一连接池）
│   │   ├── security.py         # JWT 认证 + API Key 加密
│   │   ├── limiter.py          # 速率限制（slowapi）
│   │   └── config.py           # 配置管理（pydantic-settings）
│   └── tests/                  # pytest 测试（以本地/CI 实跑为准）
│       └── unit/               # 单元测试
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面视图
│   │   │   ├── Dashboard/      # 仪表盘
│   │   │   ├── CreationCenter/ # 创作中心（AI 生成/改写）
│   │   │   ├── GEO/           # GEO 相关视图
│   │   │   │   └── GEOChat.vue    # GEO 智能对话
│   │   │   ├── Billing/
│   │   │   │   └── Pricing.vue   # 定价套餐
│   │   │   └── Settings/       # 系统配置
│   │   ├── components/         # 可复用组件
│   │   │   ├── OrganizationSwitcher.vue # 组织切换器
│   │   │   └── charts/        # 图表组件
│   │   │       ├── BarChart.vue
│   │   │       ├── LineChart.vue
│   │   │       └── RadarChart.vue
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── locales/           # 国际化翻译
│   │   │   ├── zh-CN.json
│   │   │   ├── en.json
│   │   │   └── ja.json
│   │   └── router/index.ts    # 路由配置
│
├── autograph-content-sdk/      # Python SDK（已解耦，可独立发布）
│   ├── pyproject.toml          # Poetry 包配置
│   ├── src/
│   │   ├── analyzers/         # 分析器
│   │   │   ├── geo_citability.py   # GEO 可引用性评分
│   │   │   ├── answer_block.py     # Answer Block 检测
│   │   │   ├── seo.py          # SEO 评分
│   │   │   └── ...
│   │   ├── processors/         # 处理器（优化/改写/生成）
│   │   └── adapters/           # AI 适配器
│   └── tests/                  # SDK 测试（118 passed）
│
├── docs/
│   ├── DEPLOYMENT.md           # 生产部署指南
│   ├── design/
│   │   └── seo-geo-features-design.md # SEO/GEO 功能设计文档
│   └── GEO功能增强开发文档.md   # GEO 功能详细设计
│
├── .github/workflows/ci.yml    # CI 配置（pytest + vue-tsc + E2E）
├── railway.json                # Railway 部署配置
├── Procfile                    # Railway 启动命令
├── docker-compose.yml          # Docker 配置（精简版，无爬虫依赖）
└── DEVELOPMENT_PLAN.md         # 开发规划（单一规划真相源）
```

## 🚀 快速开始

> 📖 **完整使用说明**（环境搭建、功能使用、API 调用、测试、部署、常见问题）见 [docs/使用说明.md](docs/使用说明.md)。

### 环境要求

- **Python**: 3.12（后端）
- **Node.js**: 18+（前端）
- **Docker Desktop**: 仅本地开发需要（PostgreSQL / Redis / MinIO 可选）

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

> ⚠️ `pip install -r requirements.txt` **必须在 `backend/` 目录下执行**：其中的 `-e ../autograph-content-sdk`
> 是相对当前工作目录解析的，在仓库根目录执行会找不到 SDK。
> 在仓库根目录时请先 `cd backend` 再安装（或先单独执行 `pip install -e autograph-content-sdk`）。
>
> 热门话题后台调度器默认**不启用**，启动时不会访问 Reddit / Google Trends 等外部站点；
> 需要定时刷新时设置环境变量 `TRENDING_SCHEDULER_ENABLED=1`（`SKIP_SCHEDULER` 仍可强制跳过）。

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
# 后端测试（590+ 个测试用例）
cd /path/to/autograph-ai
python -m pytest backend/tests/ -v

# 后端集成测试（142 个）
python -m pytest backend/tests/integration/ -v

# 前端类型检查
cd frontend && npx vue-tsc --noEmit

# 前端构建
npm run build

# 前端类型检查
cd frontend && npx vue-tsc --noEmit

# SDK 测试（118 个测试用例）
cd autograph-content-sdk && python -m pytest tests/ -v
```

## 🗺️ 开发路线图

| 版本 | 状态 | 内容 |
|---|---|---|
| v0.9 | ✅ 完成 | SDK 解耦 + SEO SaaS MVP 代码切片 |
| v1.0 | ✅ 完成 | GEO 功能增强（E-E-A-T/Schema/主题集群/权威性/时效性） |
| v1.1 | ✅ 完成 | SEO 增长功能（GEO Citability Score/Quick-Win/流量预警/AI 聊天/MCP） |
| v2.0 | 📋 规划中 | 网站审计产品化加深 + 多用户/协作持久化 |

当前开发进度详见 [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md)。

## 📂 相关文档

| 文档 | 用途 |
|---|---|
| `docs/使用说明.md` | **使用说明（环境搭建 / 功能使用 / API / 测试 / 部署 / 排查）** |
| `docs/API_ENDPOINTS.md` | API 端点参考（热门话题等多数据源接口）|
| `DEVELOPMENT_PLAN.md` | 开发规划总览（单一规划真相源）|
| `DEVELOPMENT_TASKS.md` | 开发任务清单与执行状态 |
| `PRODUCT_ROADMAP.md` | 产品路线图（四阶段规划）|
| `ITERATION_PLAN.md` | 迭代执行追踪（2 周里程碑）|
| `docs/DEPLOYMENT.md` | Vercel + Railway 生产部署指南 |
| `docs/GSC_INTEGRATION.md` | Google Search Console 集成指南 |
| `docs/design/seo-geo-features-design.md` | SEO/GEO 功能设计文档 |
| `docs/GEO功能增强开发文档.md` | GEO 功能详细设计文档 |
| `docs/roadmap/implementation-tasks.md` | 12 个月功能路线图（远期参考）|
| `autograph-content-sdk/REFACTORING_PLAN.md` | SDK 解耦重构记录 |

> 📚 更多技术文档（架构 / 数据库 / 部署 / 功能 / 安全 / 测试等）见 [docs/README.md](docs/README.md)。

---

 **提示**：首次部署完成后，请访问系统配置页面配置 AI API 密钥（至少一个），才能正常使用内容生成功能。

---

📝 **最后更新**：2026-09-26（清理未交付实验特性：Open API/插件骨架/GEO3DRadar/离线工作流入口等已移除）
