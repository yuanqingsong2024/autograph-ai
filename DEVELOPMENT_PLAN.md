# Autograph.ai 开发规划总览

> 本文是项目的**单一规划真相源**，整合自以下分散文档：
> - `autograph-content-sdk/REFACTORING_PLAN.md` — SDK 解耦重构方案
> - `autograph-content-sdk/PRODUCT_DIRECTION_ANALYSIS.md` — 产品方向选型
> - `autograph-content-sdk/docs/MVP_TECHNICAL_PLAN.md` — SaaS MVP 技术方案
> - `frontend/OPTIMIZATION_*.md` — 前端交互动效优化
>
> 当本文件与上述文档冲突时，以本文件为准。各文档保留作为细节参考。

**最近更新**：2026-07-13
**当前分支**：`feat/content-sdk-decouple`

---

## 一、规划全景

三条主线 + 一条支线，按优先级排列：

| 优先级 | 主线 | 状态 | 文档 |
|:---:|------|------|------|
| P0 | SDK 解耦重构 | 🟢 完成 | REFACTORING_PLAN.md |
| P0 | 产品方向选型 | 🟢 已决策（SEO SaaS） | PRODUCT_DIRECTION_ANALYSIS.md |
| P1 | SEO SaaS MVP | ⚪ 待启动（2 周计划） | docs/MVP_TECHNICAL_PLAN.md |
| P2 | 前端交互动效优化 | 🟢 已完成 | frontend/OPTIMIZATION_*.md |

---

## 二、主线一：SDK 解耦重构（P0，🟢 完成）

### 目标
把 `backend/services/content_optimizer.py` / `content_rewriter.py` / `content_generator.py` / `content_analyzer.py` 等内容处理模块，从全栈 FastAPI 后端解耦成**独立可安装的 Python 库**。

### 解决的三层紧耦合
1. **全局单例** `get_model_manager()` → 注入式 `ai_adapter=...`
2. **SQLAlchemy 绑定** 的历史记录 → 可选回调（`HistorySink` 协议）
3. **backend 包导入链** → 零框架依赖（仅 `jieba`）

### SDK 结构
```
autograph-content-sdk/                  ← 发行目录（连字符，Python 标准约定）
├── autograph_content_sdk/              ← 导入包（下划线）
│   ├── adapters/      OpenAI / Qwen / Wenxin 适配器 + 工厂
│   ├── analyzers/     content/quality/seo/readability/sentiment/sensitive/stats（纯计算）
│   ├── processors/    optimizer/rewriter/generator（需 AI 适配器）
│   ├── protocols.py   AIAdapter / ChatCapable / ImageCapable / HistorySink
│   └── exceptions.py
├── tests/             33 个用例全部通过
└── pyproject.toml
```

### ⚠️ 重要约定
SDK **发行目录用连字符** `autograph-content-sdk/`，**导入包用下划线** `autograph_content_sdk/`，两者不可同名。曾尝试统一为下划线，导致顶层目录名遮蔽 editable 安装、backend 导入失败（`__file__=None`），已回退。

### 能力协议演进
- `AIAdapter`（核心）：`generate_text` —— 最小契约，所有适配器必须实现
- `ChatCapable`（可选）：`chat` —— 多轮对话，OpenAI/Wenxin 已实现
- `ImageCapable`（可选）：`generate_image` —— 文生图，由后端 `ModelManagerAIAdapter` 桥接

### 后端薄壳化进度
后端逐链路改为"薄壳"：路由 -> backend service（薄壳）-> SDK。

| 链路 | 状态 | 提交 |
|------|------|------|
| 内容分析 / SEO 分析 | ✅ | `0accc404` |
| 内容生成 `/generate` | ✅ | `42aee5c4` |
| 敏感词过滤 `content_filter` | ✅ | `80fdccd8` |
| 图片生成 / 提示词优化 | ✅ | `1f1a50b8` |
| 内容改写 `/rewrite` | ✅ 已验收（6 测试通过） | - |
| 工作流 AI 节点 | ✅ | `0687153d` |

### 关于 `model_manager` 残留调用
并非所有 `model_manager` 直调都该清理。分类如下：
- **合理保留**：`ai_models.py`（模型 init/health/CRUD）、`ai_generation.py` 的健康检查与模型列表端点 -- 属"模型基础设施"职责，SDK 内容处理层不管
- **薄壳内部桥接**（合理）：`content_generator.py` 的 `has_available_model`/`default_model` 探测
- **已收口**：`workflow_engine.py` 的 AI 文本/图片节点（原直调，现走 `ContentGenerator` 薄壳）

### 待办
- [x] 改写链路（`/rewrite`）端到端验收
- [x] backend 内容生成链路 `model_manager` 直接调用收口（workflow_engine）
- [ ] SDK 打包发布到内网源 / PyPI（可选）

---

## 三、主线二：产品方向选型（P0，🟢 已决策）

对比两个候选方向：

| 维度 | 🥇 SEO 内容工作室 SaaS | 🥈 内容清洗流水线 |
|------|:---:|:---:|
| 市场空间 | 中（垂直细分） | 大（MCN 刚需） |
| 竞争烈度 | 中 | 高（红海） |
| 合规风险 | **低** | **高（洗稿灰色）** |
| 技术壁垒 | 中（SEO know-how） | 低 |
| 客单价 | 高（¥99-999/月） | 低（¥49-149/月） |

**决策**：首选 **SEO 内容工作室 SaaS**
- 差异化明确：竞品要么"分析工具不含 AI"，要么"AI 写作不专注 SEO"，本产品正处交集
- SDK 契合度高：`ContentOptimizer` + `SEOAnalyzer` 本就为此设计
- 合规风险低、客单价高、SEO 规则库可沉淀为数据资产

---

## 四、主线三：SEO SaaS MVP（P1，⚪ 待启动）

### 架构
```
Vue 3 SPA ──HTTP──► FastAPI（薄壳路由）──► autograph_content_sdk
                          └──► sdk_bridge（包装 AIModelManager 为 AIAdapter）
```

### 复用策略
- **直接复用**：auth / config / middleware / sdk_bridge / 前端 client.ts / stores / 样式 / 骨架屏组件
- **新写**：4 个 SEO 路由（analyze / optimize / history / quota / payment）+ 3 张新表 + 2 个前端页面 + Pinia store

### 定价模型

唯一口径来源为仓库根 `pricing.json`（见 `PRICING.md`），本表仅作摘要。

| 套餐 | 价格 | 周期 | 网站 | AI 生成 | 关键词 | 发布 | 席位 | 网站审计/月 |
|------|------|------|------|--------|--------|------|------|--------|
| 免费版 | ¥0 | 永久 | 1 | 30 | 5 | 0 | 0 | 1 |
| 专业版 | ¥99 | 月 | 5 | 1000 | 50 | 100 | 0 | -1 |
| 代理版 | ¥299 | 月 | 20 | 5000 | 200 | -1 | 10 | -1 |
| 企业版 | 定制 | 定制 | -1 | -1 | -1 | -1 | -1 | -1 |

### 2 周里程碑
```
Day 4  → 后端 4 路由完成（analyze/optimize/history/quota）
Day 7  → 前端页面完成（SEOAnalyze / SEOOptimize），可本地测试
Day 11 → 部署上线（Vercel + Railway，~$10/月）
Day 14 → 收集反馈迭代
```

### 待办
- [x] 数据库迁移（alembic 统一 `initial_schema.py` 含 25 表，清理 4 个服务的 `_ensure_table_exists`）
- [x] 后端 SEO 路由首切片（复用 `content-optimization`，已补真实认证 / optimize / history / quota / delete）
- [x] 前端 SEOAnalyze / SEOOptimize 页面 + Pinia store
- [x] 配额系统（MVP 已落地按次配额 `seo_quota` 服务自建表）
- [x] 后台套餐管理（admin `require_admin` 守卫 + `list_all_quota_status` + 2 个 admin 端点 + Settings 页 admin 专属 tab）
- [x] 部署配置（Vercel 前端 + Railway 后端 + PostgreSQL，见 `docs/DEPLOYMENT.md`）

> 详细路由/前端代码设计见 `autograph-content-sdk/docs/MVP_TECHNICAL_PLAN.md`。

---

## 五、支线：前端交互动效优化（P2，🟢 已完成）

为 SaaS 前端体验铺路，已落地：
- **Stagger 动画**（`useStaggerAnimation.ts`）：fade/slide/scale，自动检测 `prefers-reduced-motion`
- **骨架屏组件**（`SkeletonCard/Table/Grid.vue`）：流光闪烁 + 深色主题
- **涟漪效果**（`useRipple.ts`）
- 应用到 7 大页面：内容库 / 数据采集 / AI 生成 / 仪表盘 / 创作中心 / 发布 / 设置

> 各页面细节见 `frontend/OPTIMIZATION_*.md`。

---

## 六、当前状态快照（2026-07-19）

### 里程碑进度
- **M1（阻断修复 + 可运行基线）**：✅ 已完成
  - `uvicorn main:app` 启动成功，`/api/health` 200
  - `pytest --collect-only` 0 error（307 测试可采集）
  - `useDataCollection.ts` / `usePublishing.ts` parse 级错误清零
- **M2（测试补齐 + CI 转绿）**：✅ 已完成
  - CI 在 PR 上自动运行且通过（274 passed, 32 skipped, 2 xfailed）
  - vue-tsc 0 error（2635→0 预存 strict 类型债全部清零）
- **M3（TODO 债务清理 + 文档对齐）**：🔄 进行中
  - ContextMenu.vue 子菜单功能 ✅ 已实现
  - roadmap 文档头注 ✅ 已添加
  - test_auth.py 重写待处理
- **M4（部署就绪 checklist）**：🔄 部分完成
  - DEPLOYMENT.md ✅ 完成
  - 本地 PG dry-run 待验证

### 代码健康
- SDK 测试：33/33 通过
- backend 测试：200 passed / 9 skipped；4 个失败为预存问题（MinIO 远端连不上 / 发布审批 / 文件统计），与 SDK 改动无关
- 本轮新增后端 SEO 首切片测试：`test_seo_quota.py` + `test_content_optimization_routes.py`，连同相邻回归共 35/35 通过
- 前端 SEO 切片：`api/modules/seo.ts` + `stores/seo.ts` + `views/SEO/Analyze.vue` + `views/SEO/Optimize.vue`，vue-tsc 类型检查无新增报错（仅预存 `useDataCollection.ts` / `usePublishing.ts` 报错）
- 前端构建已恢复：修复 `RichTextEditor.vue` 的 `BubbleMenu` 导入（`@tiptap/vue-3` v3.10.1 将其移至 `@tiptap/vue-3/menus` 子路径），`npm run build` ✓ built in 9.07s，SEO chunks 正常产出

### Alembic 迁移统一化（本次完成）
将 backend 分散的 4 个服务自建表（`ai_provider_service`、`ai_model_service`、`api_key_manager`、`usage_tracker`、`content_optimizer`、`seo_quota`）统一为 Alembic 管理：
- 新建 `backend/alembic/versions/initial_schema.py`：单次 `create_all` 包含全部 25 张表
- 删除旧 4 个 revision 文件（`2024_*.py`）
- `env.py` 导入全部服务模型，触发其 Base 注册以支持 autogenerate diff
- 现有 DB 执行 `alembic stamp initial_schema` 标记到新版本
- 清理了 4 个服务的 `_ensure_table_exists` 调用（统一由 Alembic 接管）

### 已知预存问题（非本次范围）
- backend 缺可选依赖：`playwright_stealth` / `bs4` / `feedparser`，导致 5 个测试模块收集失败
- ~~`useDataCollection.ts` / `usePublishing.ts` 存在预存类型错误~~ ✅ 已清零（M2 完成）
- ~~`RichTextEditor.vue` 的 `BubbleMenu` 导入导致 `npm run build` 失败~~ ✅ 已修复
- 工作区杂项已清理（`deploy.sh/.bat`、`status.*`、`stop.*`、`DEPLOY.md`、`.zcode/`）

---

## 七、下一步建议

1. ~~收尾 SDK 解耦~~ ✅ 已完成
2. ~~前端 SEO 页面~~ ✅ 已完成
3. ~~修复 `RichTextEditor.vue` tiptap 导入~~ ✅ 已完成
4. ~~统一 Alembic 迁移~~ ✅ 已完成
5. ~~M2 类型债清理~~ ✅ 已完成（2635→0）
6. **M3 TODO 清理**：完成 test_auth.py 重写
7. **M4 本地 PG dry-run**：Docker PostgreSQL 建表验证
8. **SaaS MVP 部署上线**：按 `docs/DEPLOYMENT.md` 部署 Vercel + Railway + PostgreSQL（~$10/月）
