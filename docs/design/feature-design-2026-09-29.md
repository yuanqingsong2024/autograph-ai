# autograph.ai 下一阶段功能设计文档（F1–F7 · 工程可执行版）

> **文档类型**：功能设计（Feature Design / Tech Spec），**不含应用代码改动**  
> **仓库**：`/Volumes/software/new-code/autograph.ai`  
> **基线**：`develop` @ `06d3ad29`（`fix: 修复 Login.vue 模板语法错误`，父提交 `29802bcb`）  
> **日期**：2026-09-29（Asia/Shanghai）  
> **配套文档**：`docs/design/product-optimization-plan.md`（OPT-001～010 工单与 §2 现状能力快照，本文件的上游）  
> **读者**：接手实现的工程师 / 编码 agent。读完本文件 + 上游 plan + 代码即可开工，无需聊天上下文。

---

## 0. 阅读须知

- **代码实证优先**：本文 §各 Feature「现状」小节中所有路径、函数名、行为，均于 2026-09-29 在 `develop` 上以 `rg`/`cat` 读取确认。标注「⚠️ 实施前确认」的条目为调研时未能逐行核对，动手前请先 `rg` 一次。
- **示例 JSON 中的数值均为格式示意**，不是基准、不是观测指标，不得写进 UI 文案或营销材料。
- **命名约定**（已核对）：
  - 后端 FastAPI 路由文件：`backend/routers/*.py`，router 内自带完整前缀 `APIRouter(prefix="/api/v1/...")`，在 `backend/main.py` 用 `app.include_router(x.router, tags=[...])` 注册（新路由沿用此风格，**不要**在 include 时再加 prefix）。
  - 鉴权依赖：`from backend.middleware.auth_middleware import get_current_user`；返回 dict：`{"id", "username", "email", "role", "permissions"}`（**没有** `org_id` / `plan` / `user_id` 字段——F6 的关键发现）。
  - 统一响应：`backend.models.schemas.BaseResponse(success=True, message=..., data=...)`；部分较新路由直接返回 `{"success": True, "data": ...}`。新路由统一用 `BaseResponse`。
  - ORM：`backend/models/db_models.py`（`Base`、`SavedKeyword`、`GeneratedContent` 等）；会话 `backend.core.database.get_db` / `SessionLocal`。
  - 迁移：`backend/alembic/versions/`，文件名 `YYYY_MM_DD_<desc>.py`，`revision = "<desc>_v1"`，SQLite 兼容 `op.create_table`；当前链尾为 `add_share_audit_tables_v1`（`2026_09_18_add_share_audit_tables.py`）。新迁移前先跑 `alembic heads` 确认唯一 head。
  - SDK：`autograph-content-sdk/autograph_content_sdk/analyzers/*`（`EEATAnalyzer`、`SchemaGenerator`、`GEOCitabilityScorer`）；路由里用 try/except ImportError + `sys.path` 注入的现有模式导入。
  - 前端：Vue 3 `<script setup lang="ts">` + Element Plus；HTTP 统一用 `frontend/src/api/client.ts` 导出的 `service`（30s）/ `aiService`（120s）；`baseURL = VITE_API_BASE_URL || "/api/v1"`，所以模块内路径写 `/geo/...`（不带 `/api/v1`）。响应拦截器返回 `response.data`，且 `success === false` 时 reject。
  - 路由表：`frontend/src/router/index.ts`（Layout children，`path: "geo/citability"` 风格）；状态：Pinia `frontend/src/stores/*.ts`（跨页种子已有 `workflow.ts` 的 `setTopicDraftSeed` / `consumeTopicDraftSeed`）。
  - 测试：后端 `backend/tests/{unit,api,integration,services}`，`pytest`（`backend/pytest.ini`）；前端 `vitest`（`npm run test`）、`vue-tsc`（`npm run typecheck`）、Playwright（`npm run test:e2e`）。

---

## 1. 概览

### 1.1 目标

把 OPT 主线上「半成品 / 仍缺口」的 7 个点做成**用户可走通、数据真实、可回归**的闭环：

```
关键词问题地图 ──F2──▶ GEO Brief ──▶ 创作中心生成 ──F3──▶ 发布前清单
                                         │                 │
                                         ▼                 ▼
                          F1 E-E-A-T 清单   F4 Schema/FAQ 生成器   F5 Citability 复测对比
                                         └──── F6 配额统一闸（全敏感路由）────┘
                                                   F7 冒烟回归 + 最小 E2E
```

### 1.2 功能清单与优先级

| ID | 名称 | 对应工单 | 优先级 | 一句话 |
|----|------|----------|--------|--------|
| F1 | E-E-A-T 真清单 | OPT-004 | P0 | 删 Dashboard 写死分，新增 `/geo/eeat`：粘贴正文→四维自动检测（SDK `EEATAnalyzer`）→可勾选清单→保存 |
| F2 | GEO Brief 持久化与编辑 | OPT-003 收口 | P0 | 修复已坏的问题地图调用；Brief 落库（`geo_briefs`），列表/编辑/导出 md/一键转创作中心生成 |
| F3 | 生成后检查清单嵌入 + 深链修复 | OPT-006 | P0 | 把 `PostGenerateChecklist` 真正嵌进 AI 生成结果区；按内容启发式自动检测；深链带上正文到 Citability/E-E-A-T/Schema |
| F4 | Schema/FAQ 生成器闭环 | OPT-005 | P1 | 修 `geo_schema.py`（Python repr 冒充 JSON、HowTo 必崩）；新增生成器抽屉/页，从 Score/审计/Brief 预填，校验+复制 |
| F5 | Citability 复测对比 | OPT-001 衍生 | P1 | 修 URL 分析调用；每次评分落库 `geo_citability_runs`；同 URL 历史 + 五维 Δ |
| F6 | 配额统一闸 | OPT-008 | P0（上线前必须） | `require_quota(feature)` 改为 FastAPI 依赖，挂全部计费敏感路由；修 org/plan 解析与限额缺键；统一 429 `QUOTA_EXCEEDED` + 前端超额引导 |
| F7 | 统一冒烟回归 + 最小 E2E | OPT-010 | P1（质量门） | `docs/testing/smoke-checklist.md` + `pytest -m smoke` + Playwright 4 条主路径 |

> 执行顺序按用户指定 **F1 → F7**。F6 虽排第 6，但 F1/F2/F5 新增的敏感端点在 F6 合入时一并挂闸（见 §9 依赖）。

### 1.3 本次调研新发现的缺陷（已归入对应 Feature，不单独立项）

| # | 缺陷 | 证据 | 归属 |
|---|------|------|------|
| B1 | `GET /api/v1/geo/dashboard/eeat-analysis` 与 `/overview`、`/brand-mentions`、`/platforms`、`/check-brand` **全部写死样例数据**（72.5/78.3、156 篇、豆包 15 次提及…），且前端 `views/GEO/Dashboard/index.vue` 读取 `overview.eeat_average` 渲染 | `backend/routers/geo_dashboard.py` 全文 | F1 |
| B2 | `Keywords.vue` 问题地图调用 `seoKeywords.expand(...)`，但 `frontend/src/api/modules/seo.ts` 的 `seoKeywords` **没有 `expand` 方法** → 运行时 TypeError，问题地图实际不可用；且读取 `res.data.data.category_keywords.question`，而后端 `KeywordResearchService.expand_keywords` 返回字段是 `categories.question` | `Keywords.vue:476-478`；`seo.ts:227-249`；`keyword_research_service.py:105` | F2 |
| B3 | 问题来源 `KeywordResearchService` 为**模板扩展 + 百度页面正则**（`_expand_from_semantic` / `_expand_long_tail` 模板），不是搜索量数据；UI 必须如实标注 | `keyword_research_service.py:131-230` | F2 |
| B4 | `PostGenerateChecklist.vue` 无任何引用方；状态写入单一 localStorage key `post-generate-checklist` 且**从不读回**；props 只在初始化时读取（非响应式）；Schema/FAQ 深链指向 `/geo/citability`（错位） | 组件全文 | F3 |
| B5 | `GEOOptimize.vue` **不读取** `route.query.tab`，Citability 的「生成 Schema」CTA `/geo/optimize?tab=schema` 落到普通页面 | `rg "route.query" GEOOptimize.vue` 无结果 | F4 |
| B6 | `geo_schema.py` 用 `f'<script ...>{jsonld}</script>'` 拼接 **dict 的 Python repr**（单引号、`True`），不是合法 JSON；`HowTo` 分支调用 `generate_howto_schema` 缺必填 `steps` → 必然异常；参数错误返回 HTTP 200 `{"error": ...}` | `geo_schema.py:75-115`；`schema_generator.py:344-356, 921-960` | F4 |
| B7 | 前端 `geoScore.analyze(url: string)` 以 **query param + 空 body** 调 `POST /geo-score/analyze`，而后端要求 JSON body `GEOScoreRequest{url}`；`GeoCitability.vue` 还传入了对象 `{url}` → URL 模式大概率 422 | `seoGrowth.ts:44-48`；`GeoCitability.vue:534`；`geo_score.py:137-141` | F5 |
| B8 | `/geo-score/analyze` 有进程内 1 小时 URL 缓存，复测会拿到旧结果 | `geo_score.py:_geo_score_cache` | F5 |
| B9 | 配额：`get_current_user` 不返回 `org_id`/`plan` → 所有用户落到 `org_id=1`、`plan="free"` 同一个桶；`QuotaEngine.PLAN_LIMITS` **没有 `geo_score` 等键** → limit=0 → `consume_or_raise` 永远超额；每次请求 `QuotaEngine()` 新建实例，内存后端计数每次清零；`require_quota` 装饰器向端点注入 `_quota_info` kwarg（端点未声明则 TypeError）；429 走全局 `HTTPException` 处理器被改写成 `RATE_LIMIT_EXCEEDED`，丢失 `QUOTA_EXCEEDED` | `quota_engine.py`；`quota_middleware.py`；`geo_score.py:150-170`；`auth_middleware.py:51-57`；`main.py:461-500` | F6 |
| B10 | 仓库并存三套配额：`quota_engine.QuotaEngine`（月度计数，Redis/内存）、`seo_quota.QuotaManager`（DB 表 `seo_quota`，按用户日/月优化次数）、`geo_quota_service.GEOQuotaService`（工作流 token/cost） | 三个文件 | F6（只统一路由闸，不删另两套） |

---

## 2. F1 · E-E-A-T 真清单（OPT-004）

### 2.1 背景与用户价值

- 独立博主/内容团队需要知道「这篇文章在经验、专业、权威、可信四个维度缺什么、怎么补」，并能**勾掉已补的项**、下次回来接着改。
- 现状 GEO Dashboard 展示的 E-E-A-T 四维分是写死的样例值（B1），任何用户看到的都是同一组数字——这直接违反「路径证据 / 诚实」原则，是 P0。
- 真实能力已在 SDK：`EEATAnalyzer` 有四维 × 各 4 个子项的规则检测与 evidence，只是没有产品面。

### 2.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 假接口 | `backend/routers/geo_dashboard.py`：`APIRouter(prefix="/api/v1/geo/dashboard")`；`GET /eeat-analysis` 固定返回 experience 72.5 / expertise 78.3 / authoritativeness 65.2 / trustworthiness 80.1 / overall 74.0；`GET /overview` 的 `eeat_average` 同样写死；`/brand-mentions`、`/platforms`、`/check-brand` 也写死 | 必须去假 |
| 假数据消费方 | `frontend/src/api/modules/geoDashboard.ts`（`getOverview` / `getEeatAnalysis` 等）；`frontend/src/views/GEO/Dashboard/index.vue` 第 72-110 行 EEAT 卡片，第 376-380 行从 `overview.eeat_average` 赋值；`eeatLoaded` 以四维和>0 判定 | 需改为空态/真数据 |
| 真分析器 | `autograph-content-sdk/autograph_content_sdk/analyzers/eeat_analyzer.py`：`EEATAnalyzer.analyze(content, metadata)` → `{experience, expertise, authoritativeness, trustworthiness, overall_score, grade, suggestions, summary}`；每维 `{score, level, evidence[], issues[], suggestions[], breakdown{...}}`；空内容返回 `_empty_result()`（score 0、level `unknown`）；常量 `MIN_SCORE_THRESHOLD = 60`；单例 `get_eeat_analyzer()` | 直接复用 |
| 子项（breakdown 键） | experience：`first_person` `scene_details` `result_data` `process_details`；expertise：`technical_terms` `definitions` `logical_reasoning` `academic_references`；authoritativeness：`organization` `expert_quotes` `historical` `external_citations`；trustworthiness：`source_transparency` `update_time` `disclosures` `fact_checks` | 清单项来源 |
| metadata 键 | `author` `author_bio` `publish_date` `update_date` `organization` `organization_info` `url` `content_type` | 表单字段 |
| 已有真展示 | `GEOOptimize.vue` 第 291-340 行 `enhancement.eeat` 卡片（来自 `POST /api/v1/geo/optimize/local|ai` 的 `enhancement`） | 保留，加「转为清单」入口 |
| 路由 | 前端无 `/geo/eeat`；`router/index.ts` 有 `geo/dashboard` → `GeoDashboard` | 新增 |

### 2.3 用户流程

1. 用户从侧栏「E-E-A-T 清单」、GEO Dashboard 空态 CTA、GEOOptimize E-E-A-T 卡片「转为清单」、或 F3 发布前清单深链进入 `/geo/eeat`。
2. 粘贴正文（必填）+ 可选标题 / URL / 作者 / 作者简介 / 发布日期 / 更新日期 / 机构（折叠「补充元信息」）。
3. 点「自动检测」→ 调 `POST /geo/eeat/analyze` → 展示四维卡片（分数、level、evidence 片段）+ 16 条自动项（通过/未通过）+ 4 条人工项。
4. 用户逐条勾选「已修复 / 不适用」，可写备注。
5. 点「保存清单」→ `POST /geo/eeat/checklists`；之后在「我的清单」列表中可重新打开、改勾选（`PATCH`）、改正文后「重新检测」（`POST /geo/eeat/checklists/{id}/reanalyze`，保留人工勾选）。
6. GEO Dashboard 的 E-E-A-T 卡片改为「基于你保存的 N 份清单的最近检测均值」；N=0 显示空态 + 「去做第一份清单」。

### 2.4 UI 设计

**新页面** `frontend/src/views/GEO/EEATChecklist.vue`（路由 `/geo/eeat`，name `GeoEEAT`，meta.title「E-E-A-T 清单」）。布局：左 输入区 / 右 结果区；顶部 Tab「新建检测」|「我的清单」。

| 状态 | 表现 | 文案要点 |
|------|------|----------|
| 初始/空 | 输入框 + 说明卡 | 「E-E-A-T 是 Google 质量评估框架（经验、专业、权威、可信）。本页基于规则检测正文中的可见信号，**不等于** Google 的实际评分，也**不同于**『可引用性评分』的 Authority 维度。」 |
| 输入校验 | 正文 < 200 字时按钮禁用 + 提示 | 「正文太短，检测结果参考意义有限（建议 ≥ 200 字）」 |
| 加载 | 结果区骨架屏；按钮 loading | 「正在检测…」 |
| 成功 | 四维卡片（`el-progress` + level tag + 「查看证据」展开 evidence.text）；下方 `el-collapse` 四组清单，每项：状态图标（自动通过 ✓ / 自动未通过 ✗ / 人工 ○）、名称、说明、建议（来自该维 `suggestions`）、勾选框「已处理」、「不适用」、备注 | 自动项标签「自动检测（规则）」；人工项标签「需人工确认」 |
| 错误 | `el-result` icon=error + 重试 | 「检测失败：{message}」；429 走 F6 统一超额弹窗 |
| 我的清单-空 | `EmptyState` | 「还没有保存的清单」+「新建检测」 |
| 我的清单-列表 | `el-table`：标题/URL、最近检测总分、完成度 `已处理/总项`、更新时间、操作（打开 / 删除 二次确认） | |
| 保存成功 | `ElMessage.success('清单已保存')`，URL 变为 `/geo/eeat?id=123` | |

**GEO Dashboard 改造**（`views/GEO/Dashboard/index.vue`）：E-E-A-T 卡片数据源从 `overview.eeat_average` 改为 `GET /geo/eeat/summary`；`sample_count === 0` 时渲染空态「尚无 E-E-A-T 检测记录」+ 按钮 → `/geo/eeat`；删除 `eeatChanges`（变化值无真实来源时不显示）。Dashboard 其余写死区块（overview summary / platform_performance / recent_trends / brand-mentions / platforms）按 §2.8 处理为空态。

**GEOOptimize**：E-E-A-T 卡片 header 增加按钮「转为可勾选清单」→ 把当前正文与标题写入 handoff（§10.3）后 `router.push('/geo/eeat?handoff=<key>')`。

**侧栏**：GEO 分组内新增「E-E-A-T 清单」→ `/geo/eeat`（⚠️ 实施前确认 `Sidebar.vue` 实际路径：`rg -l "geo/citability" frontend/src/layout frontend/src/components`）。

### 2.5 API 设计

新路由文件 `backend/routers/geo_eeat.py`，`router = APIRouter(prefix="/api/v1/geo/eeat", tags=["E-E-A-T 清单"])`，在 `main.py` 与 `geo_schema` 同区块注册。

**2.5.1 `POST /api/v1/geo/eeat/analyze`**（只检测不落库；F6 后挂 `eeat_analyze` 配额）

Request：
```json
{
  "content": "正文……（必填，1–50000 字符）",
  "title": "可选标题",
  "url": "https://example.com/post",
  "metadata": {
    "author": "张三",
    "author_bio": "十年跨境电商运营",
    "publish_date": "2026-09-01",
    "update_date": "2026-09-20",
    "organization": "某某工作室",
    "organization_info": ""
  }
}
```
Response 200（数值仅示意）：
```json
{
  "success": true,
  "message": "检测完成",
  "data": {
    "engine": "rule_based",
    "engine_version": "sdk.eeat_analyzer",
    "overall_score": 58,
    "grade": "C",
    "summary": "……（SDK 原文）",
    "dimensions": {
      "experience": {"score": 45, "level": "moderate", "evidence": [{"type": "first_person", "text": "我在去年……"}], "suggestions": [{"priority": "high", "title": "增加第一人称实践经验", "action": "…", "example": "…"}]},
      "expertise": {"score": 62, "level": "good", "evidence": [], "suggestions": []},
      "authoritativeness": {"score": 50, "level": "moderate", "evidence": [], "suggestions": []},
      "trustworthiness": {"score": 70, "level": "good", "evidence": [], "suggestions": []}
    },
    "items": [
      {"key": "experience.first_person", "dimension": "experience", "label": "第一人称经验", "kind": "auto", "sub_score": 40, "auto_status": "fail", "hint": "……"},
      {"key": "manual.author_page", "dimension": "authoritativeness", "label": "作者介绍页可访问", "kind": "manual", "sub_score": null, "auto_status": "unknown", "hint": "……"}
    ],
    "threshold": 60,
    "disclaimer": "规则检测结果，不代表 Google 实际评估"
  }
}
```
错误：`422` 正文为空/超长（FastAPI 校验）；`429 QUOTA_EXCEEDED`（F6）；`500 EEAT_ANALYZE_FAILED`（SDK 异常，message 不暴露堆栈）。

**2.5.2 清单 CRUD**

| Method | Path | 说明 |
|--------|------|------|
| `POST` | `/api/v1/geo/eeat/checklists` | 保存：body = analyze 请求体 + `analysis`（analyze 返回的 `data`）+ `item_states`；**后端重新计算**不信任前端分数：实现上直接在服务端再跑一次 analyze（规则引擎开销小），前端传来的 `analysis` 仅用于比对/丢弃 |
| `GET` | `/api/v1/geo/eeat/checklists?page=1&page_size=20&q=` | 列表（仅本人） |
| `GET` | `/api/v1/geo/eeat/checklists/{id}` | 详情（含 content） |
| `PATCH` | `/api/v1/geo/eeat/checklists/{id}` | 改 `title` / `item_states` / `notes`；不改分 |
| `POST` | `/api/v1/geo/eeat/checklists/{id}/reanalyze` | body 可带新 `content`/`metadata`；重跑 analyzer，**保留** `item_states` 中 `done/na` 的人工状态，自动项状态刷新；F6 后计 `eeat_analyze` |
| `DELETE` | `/api/v1/geo/eeat/checklists/{id}` | 删除（硬删） |
| `GET` | `/api/v1/geo/eeat/summary` | Dashboard 用：`{"sample_count": 3, "avg": {"experience": ..}, "latest_updated_at": "..."}`；`sample_count=0` 时 `avg=null` |

`item_states` 结构：`{"experience.first_person": {"state": "done|na|todo", "note": "…", "updated_at": "…"}}`。

POST 保存 Response 201：`{"success": true, "message": "已保存", "data": {"id": 123, "overall_score": 58, "done_count": 0, "total_items": 20, "updated_at": "2026-09-29T18:40:00"}}`

错误码：`404 EEAT_CHECKLIST_NOT_FOUND`（非本人也返回 404，不泄露存在性）；`422` 校验；`429`（仅 analyze/reanalyze）。

**2.5.3 旧接口处置 `GET /api/v1/geo/dashboard/eeat-analysis`**

- 保留路径（避免前端旧调用 404），行为改为：
  - 无 `content_id`：返回 `{"success": true, "message": "暂无数据", "data": {"status": "empty", "scores": null, "overall_score": null, "cta": "/geo/eeat"}}`
  - 有 `content_id`：查 `generated_content`（`user_id` 必须等于当前用户，否则 404），对其 `content` 跑 `EEATAnalyzer`，返回与 2.5.1 相同 `data` 结构 + `content_id`。
- `GET /overview`：`eeat_average` 改为调用 summary 逻辑（无样本为 `null`）。

### 2.6 数据模型

新表 `geo_eeat_checklists`（模型 `GEOEEATChecklist` 放 `backend/models/db_models.py`）：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK autoincrement | |
| user_id | Integer, FK users.id ondelete CASCADE, index | |
| title | String(500) nullable | |
| url | String(1000) nullable | |
| content | Text not null | 用户正文（重测需要）|
| content_hash | String(64) index | sha256(normalized content)，用于去重提示 |
| metadata_json | Text nullable | JSON 字符串（SQLite 兼容，沿用仓库用 Text 存 JSON 的习惯，如 `SavedKeyword.tags`）|
| source | String(30) default "manual" | `manual` / `geo_optimize` / `post_generate` / `generated_content` |
| content_id | Integer nullable | 关联 `generated_content.id`（可空）|
| analysis_json | Text not null | 最近一次 analyze 的完整 data |
| overall_score | Integer | 冗余，便于列表/summary |
| experience_score / expertise_score / authoritativeness_score / trustworthiness_score | Integer | 冗余，summary 求均值 |
| item_states_json | Text not null default "{}" | |
| done_count / total_items | Integer | 冗余 |
| analyzed_at | DateTime | |
| created_at / updated_at | DateTime default now | |

索引：`idx_geo_eeat_checklists_user_updated (user_id, updated_at)`。  
迁移：`backend/alembic/versions/2026_09_30_add_geo_eeat_checklists.py`，`revision="add_geo_eeat_checklists_v1"`，`down_revision` = 实施时 `alembic heads` 的结果（调研时为 `add_share_audit_tables_v1`），`downgrade` drop index + table。

### 2.7 后端实现要点

- 新服务 `backend/services/eeat_checklist_service.py`：
  - `analyze(content, title, url, metadata) -> dict`：`get_eeat_analyzer().analyze(content, {**metadata, "url": url})` → `build_items(result)`。
  - `build_items(result)`：遍历四维 × breakdown 键生成 16 条 `kind=auto`，`auto_status = "pass" if sub_score >= EEATAnalyzer.MIN_SCORE_THRESHOLD else "fail"`；breakdown 缺失（如空结果）→ `unknown`。追加 4 条 `kind=manual`（固定常量，不打分）：`manual.author_page` 作者介绍页可访问；`manual.about_contact` 站点有关于/联系方式；`manual.peer_review` 发布前经第二人审校；`manual.sources_open` 引用链接均可打开。
  - 子项中文 label/hint 用一个常量字典 `EEAT_ITEM_LABELS`（放 service 内），**不**另造评分逻辑。
  - `merge_states(old_states, new_items)`：人工 `done/na` 保留；已删除的 key 丢弃。
- 路由用 `Depends(get_db)` + SQLAlchemy session（参考 `seo_keywords.py` 的 `SavedKeyword` 用法）；user_id 取 `int(current_user["id"])`。
- SDK 导入沿用 `geo_schema.py` 的 try/except + `sys.path` 注入模式。
- `geo_dashboard.py`：删除所有字面量样例；`/overview` 仅返回可真实计算的字段（`eeat_average` 来自 summary；其余见 §2.8）。

### 2.8 GEO Dashboard 其余写死数据的处置（同文件，F1 一并做）

`/overview` 的 `summary`、`platform_performance`、`recent_trends`，`/brand-mentions`，`/platforms`，`/check-brand` 均为字面量。处置原则：**不恢复 demo、不伪造**。

| 端点 | 处置 |
|------|------|
| `/overview.summary` | 若有真实来源则接（例如 `total_content` = 当前用户 `generated_content` count；⚠️ 实施前确认 `dashboard_summary_service.py` 是否已有同口径函数并复用）；无来源字段返回 `null` |
| `/overview.platform_performance` / `recent_trends` | 返回 `[]` + `data_status: "not_available"` |
| `/brand-mentions` | 返回 `{"mentions": [], "data_status": "not_available"}`，或代理到已存在的真实品牌提及接口（`GET /api/v1/geo/brand/mentions`，⚠️ 确认其数据来源真实后再代理） |
| `/platforms` | 返回平台清单时 `status` 只用 `listed`，删除伪造的 `last_checked` |
| `/check-brand` | 返回 `501 FEATURE_NOT_AVAILABLE`（与 `team_collaboration` 503 风格一致即可），前端隐藏入口 |

前端对应区块渲染 `EmptyState`，文案「暂无真实数据」，不画空图表。

### 2.9 前端实现要点

- `frontend/src/api/modules/geoEeat.ts`：`analyze`、`listChecklists`、`getChecklist`、`createChecklist`、`updateChecklist`、`reanalyze`、`deleteChecklist`、`getSummary`；全部用 `service`；类型 `EEATAnalysis`、`EEATItem`、`EEATChecklist` 定义在同文件。
- `frontend/src/views/GEO/EEATChecklist.vue` + 子组件 `views/GEO/components/EEATDimensionCard.vue`、`EEATItemList.vue`。
- 路由：`router/index.ts` Layout children 增加 `{ path: "geo/eeat", name: "GeoEEAT", component: () => import("@/views/GEO/EEATChecklist.vue"), meta: { title: "E-E-A-T 清单", requiresAuth: true } }`（⚠️ meta 键以相邻 `geo/citability` 条目为准）。
- query：`?id=` 打开已保存清单；`?handoff=` 消费一次性预填（§10.3）；`?content_id=` 从 generated_content 拉正文（调用 `content` 模块现有获取接口，⚠️ 确认 `frontend/src/api/modules/content.ts` 的方法名）。
- 不引入新 Pinia store；页面内 `ref` 足够。
- `geoDashboard.ts` 新增 `getEeatSummary` 或直接用 `geoEeat.getSummary`；`GEO/Dashboard/index.vue` 删除对 `overview.eeat_average` 的依赖。

### 2.10 权限与配额

- 全部端点 `Depends(get_current_user)`；行级隔离 `user_id`。
- `analyze` / `reanalyze` 计 `eeat_analyze`（F6 定义；F6 合入前不挂闸，但在代码中留 `# QUOTA: eeat_analyze (F6)` 注释以便 F6 grep）。CRUD/summary 不计。

### 2.11 测试

后端（`backend/tests/unit/test_eeat_checklist_service.py`、`backend/tests/api/test_geo_eeat_routes.py`）：
- [ ] `build_items` 对一段固定样例正文生成 16 auto + 4 manual，key 唯一
- [ ] sub_score = 60 → pass，59 → fail；breakdown 缺失 → unknown
- [ ] 空正文 → 422（路由层 `min_length`）
- [ ] `merge_states` 保留 done/na，丢弃不存在 key
- [ ] 保存后 `GET` 列表只含本人；他人 id → 404
- [ ] `reanalyze` 后人工状态保留、自动状态刷新
- [ ] `GET /geo/dashboard/eeat-analysis` 无参数 → `data.scores is None`，**响应体不包含 72.5 / 78.3 / 65.2 / 80.1**（回归防假测试）
- [ ] `GET /geo/dashboard/overview` 无样本 → `eeat_average is None`
- [ ] 迁移测试：参考 `backend/tests/migrations/test_brand_profile_migration.py` 写 upgrade/downgrade

前端（vitest，`frontend/src/views/GEO/__tests__/EEATChecklist.spec.ts`）：
- [ ] 正文 < 200 字按钮禁用
- [ ] mock analyze 成功 → 渲染 4 维卡 + 20 项
- [ ] 勾选后保存调用 `createChecklist` 且 payload 含 `item_states`
- [ ] Dashboard summary `sample_count=0` → 空态文案出现、无百分比数字

E2E：见 F7 `eeat` 用例。

### 2.12 验收标准

- [ ] 全仓 `rg -n "72\.5|78\.3|65\.2|80\.1" backend/routers frontend/src` 无 E-E-A-T 样例残留
- [ ] 空库新用户打开 `/geo/dashboard`：E-E-A-T 卡片为空态 + CTA，**无任何数字**
- [ ] `/geo/eeat` 粘贴正文得到四维分 + 16 条自动项（带通过/未通过）+ 4 条人工项
- [ ] 可勾选、备注、保存；刷新后从「我的清单」打开状态一致
- [ ] 重新检测保留人工勾选
- [ ] 页面文案明确「规则检测 ≠ Google 评分」且「≠ 可引用性评分 Authority」
- [ ] GEOOptimize E-E-A-T 卡片可「转为清单」并自动预填
- [ ] Dashboard 其余写死区块全部为空态或真实数据，无样例数字
- [ ] 后端 pytest、前端 vitest + typecheck 通过

### 2.13 Out of scope

- 不做人工专家审核市场 / 付费评审
- 不修改 `EEATAnalyzer` 的检测规则与权重
- 不接 LLM 做 E-E-A-T 打分（避免同一文章两种分）
- 不做团队共享清单（协作刻意 503）

### 2.14 依赖与顺序

- 无前置依赖；首个落地。
- 引入 §10.3 handoff 工具（F3/F4/F5 复用）。
- F6 合入时给 analyze/reanalyze 挂闸。

### 2.15 风险

| 风险 | 缓解 |
|------|------|
| 规则引擎对中文短文偏低分，用户误读 | 200 字门槛 + 免责文案 + 展示 evidence 让用户看到「为什么」 |
| 删除 Dashboard 假数据后页面「很空」 | 空态 CTA 引导到 `/geo/eeat`、`/geo/citability`；这是正确状态 |
| 旧前端/外部调用依赖 `eeat-analysis` 固定结构 | 保留路径与键名，`scores=null` 语义清晰 |
| 存正文涉及隐私 | 仅本人可读；删除为硬删；不进日志 |

---

## 3. F2 · GEO Brief 持久化与编辑（OPT-003 收口）

### 3.1 背景与用户价值

- 选题闭环「关键词 → AI 会问的问题 → Brief → 生成」是内容团队最常走的路径。现状 Brief 只能复制到剪贴板，关掉页面就丢；不能编辑、不能复用、不能一键送进创作中心。
- 更严重：问题地图调用的前端方法不存在（B2），这条路径**当前实际跑不通**。先修通，再落库。

### 3.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 页面 | `frontend/src/views/SEO/Keywords.vue`（998 行），Tab `name="questions"`「GEO 问题地图」；`discoverQuestions()` 第 471-493 行；`generateBrief()` 第 503-525 行拼 Markdown → `navigator.clipboard.writeText` | 入口保留 |
| 前端 API | `frontend/src/api/modules/seo.ts` `seoKeywords` 仅有 `discover/research/getTracked/addTracked/removeTracked/suggest`；**无 `expand`** | B2：需新增 |
| 旧模块 | `frontend/src/api/modules/keywordResearch.ts` 有 `expandKeywords` → `axios.post(`${BASE_URL}/keywords/expand`)`（裸 axios，不经 `client.ts` 拦截器，⚠️ 不带 Authorization 头的可能性高） | 不复用裸 axios |
| 后端 | `backend/routers/keyword_research.py`：`APIRouter(prefix="/api/v1/keywords")`，`POST /expand` body `{seed_keyword, max_results=50, language="zh"}` → `{"success": true, "data": {seed_keyword, keywords[], categories{exact_match, related, long_tail, question}, intent_distribution}}` | 复用 |
| 问题来源 | `KeywordResearchService.expand_keywords`：百度结果页正则 + 语义模板 + 长尾模板；问题归类规则 = 含 `?` 或以「如何/怎么/什么/为什么/哪个」开头 | B3：UI 标注「规则扩展候选」 |
| 占位接口 | `backend/routers/seo_keywords.py` `/discover`、`/research`、`/suggestions` 返回「provider 未配置」空结果 | 不动 |
| 问题集 | `backend/routers/geo_promotion_questions.py`：`/brands/{brand_id}/question-sets`、`/question-sets/{set_id}/questions`；模型 `GEOQuestionSet`/`GEOQuestion`（`geo_question_sets`/`geo_questions`，`backend/models/geo_trusted_models.py`）| 需 brand_id，本期不强绑（Out of scope，留外键位） |
| 生成入口 | `frontend/src/views/CreationCenter/components/AIGenerationTab.vue`：`onMounted` 消费 `workflowStore.consumeTopicDraftSeed()` 预填 title/summary/keywords；`canGenerate = dataSource.length > 0 && contentType`；`handleGenerate` 调 `api.aiGeneration.generateContent(payload)`（`aiService.post("/ai-generation/generate-content")`） | 复用 seed 机制，放宽 canGenerate |
| 生成后端 | `backend/routers/ai_generation.py` `POST /api/v1/ai-generation/generate-content`：`source_data_ids` 可选，支持 `additional_requirements` | Brief markdown 走 `additional_requirements` |
| Seed 类型 | `stores/workflow.ts` `TopicDraftSeed {sourceTopic, suggestedTitle, summary, keywords[], geoSuggestions[], generatedContent?}` | 扩展可选字段 |

### 3.3 用户流程

1. `/seo/keywords` →「GEO 问题地图」Tab → 输入种子词 →「发现问题」（调 `POST /keywords/expand`）。
2. 列表展示候选问题（标签「规则扩展候选，非搜索量数据」），可勾选，可手动「+ 添加问题」。
3. 点「保存为 Brief」（主按钮）→ 弹窗填标题（默认 `{种子词} · GEO Brief`）/目标平台 → `POST /geo/briefs` → 成功提示带「去编辑」链接。「复制 Markdown」保留为次按钮。
4. `/seo/briefs` 列表：搜索、状态筛选（草稿/就绪/已生成）、打开编辑抽屉。
5. 编辑抽屉：标题、种子词、问题列表（拖拽排序、增删改、每题可填「要点/答案草稿」）、内容建议（多行，默认 3 条模板建议可改）、目标平台、备注；实时 Markdown 预览；自动保存（debounce 1.5s，`PATCH`）。
6. 操作：「导出 .md」（`GET /geo/briefs/{id}/export`）、「复制 Markdown」、「生成 FAQ Schema」（F4 深链）、「送去创作中心生成」。
7. 送去生成：`POST /geo/briefs/{id}/generation-seed` 取 seed → `workflowStore.setTopicDraftSeed(seed)` → `router.push({ path: "/creation-center", query: { tab: "generation" } })` → 生成表单预填标题/关键词/摘要，并显示「来源：Brief #id」条；生成成功后前端 `PATCH /geo/briefs/{id}` `{status: "used", last_generated_content_id}`。

### 3.4 UI 设计

| 位置 | 组件 | 状态与文案 |
|------|------|-----------|
| Keywords 问题地图 | 现有卡片内 | 加载：按钮 loading「正在扩展…」；空：「未扩展出问句型候选。可换更具体的种子词（如『跨境电商 物流 怎么选』），或手动添加问题」；错误：「问题扩展失败：{message}」+ 重试；来源标注 tag「规则扩展候选」+ tooltip「由模板与公开搜索页相关词规则生成，不含搜索量」 |
| 保存弹窗 | `el-dialog` | 必填标题；成功 `ElMessage.success('已保存为 Brief')` + 链接 |
| Brief 列表 | 新 `frontend/src/views/SEO/Briefs.vue` | 空：「还没有 Brief。去关键词问题地图挑选问题 →」；列表列：标题、种子词、问题数、状态、更新时间、操作 |
| 编辑抽屉 | 新 `frontend/src/views/SEO/components/BriefEditorDrawer.vue`（`el-drawer size="60%"`） | 保存状态指示「已保存 / 保存中… / 保存失败（重试）」；关闭前若有未保存改动二次确认 |
| 生成表单 | `AIGenerationTab.vue` 现有 `source-topic` 区块复用 | 「来源：GEO Brief《标题》」，可点「移除」 |

### 3.5 API 设计

新路由 `backend/routers/geo_briefs.py`，`APIRouter(prefix="/api/v1/geo/briefs", tags=["GEO Brief"])`。

**Brief 对象**
```json
{
  "id": 42,
  "title": "跨境物流 · GEO Brief",
  "seed_keyword": "跨境物流",
  "target_platform": "wechat",
  "status": "draft",
  "questions": [
    {"id": "q1", "text": "跨境物流怎么选？", "source": "keyword_expand", "notes": "先给结论再列 3 个维度", "order": 0},
    {"id": "q2", "text": "海外仓和直邮有什么区别？", "source": "manual", "notes": "", "order": 1}
  ],
  "guidelines": ["开头使用 Answer Block 回答核心问题", "包含数据和统计信息（注明来源）", "添加 FAQ Section 覆盖相关问题"],
  "notes": "",
  "question_source_meta": {"engine": "keyword_research_service.expand_keywords", "language": "zh"},
  "question_set_id": null,
  "last_generated_content_id": null,
  "created_at": "2026-09-29T18:00:00",
  "updated_at": "2026-09-29T18:05:00"
}
```

| Method | Path | Request | Response / 说明 |
|--------|------|---------|-----------------|
| `POST` | `/api/v1/geo/briefs` | `{title, seed_keyword, target_platform?, questions[{text, source, notes?}], guidelines?[], notes?}` | 201 `BaseResponse{data: Brief}`；questions 1–50 条，text 1–300 字 |
| `GET` | `/api/v1/geo/briefs?page=&page_size=&q=&status=` | — | `{items: Brief[]（不含 notes 大字段可选）, total}` |
| `GET` | `/api/v1/geo/briefs/{id}` | — | Brief |
| `PATCH` | `/api/v1/geo/briefs/{id}` | 任意可改字段子集；`status ∈ draft/ready/used` | Brief；含 `updated_at` 乐观并发：请求可带 `if_updated_at`，不一致返回 `409 BRIEF_CONFLICT` |
| `DELETE` | `/api/v1/geo/briefs/{id}` | — | 204 |
| `GET` | `/api/v1/geo/briefs/{id}/export?format=md` | — | `text/markdown; charset=utf-8`，`Content-Disposition: attachment; filename="brief-42.md"`（文件名 ASCII，中文标题用 `filename*=UTF-8''...`） |
| `POST` | `/api/v1/geo/briefs/{id}/generation-seed` | — | `{suggestedTitle, summary, keywords[], geoSuggestions[], additionalRequirements, briefId, sourceTopic:{type:"geo_brief", id, title}}`（字段名对齐前端 `TopicDraftSeed`，camelCase 仅此端点，因为它是前端 store 载荷；注释说明） |

错误码：`404 BRIEF_NOT_FOUND`、`409 BRIEF_CONFLICT`、`422` 校验。

**问题扩展前端补齐**（后端不改）：`seo.ts` 的 `seoKeywords` 新增
```ts
expand: (seedKeyword: string, maxResults = 50, language: 'zh' | 'en' = 'zh') =>
  service.post('/keywords/expand', { seed_keyword: seedKeyword, max_results: maxResults, language })
```
`Keywords.vue` 读取改为 `res?.data?.categories?.question ?? []`（拦截器已剥一层 `response.data`，`res` 即 `{success, data}`）。

### 3.6 数据模型

新表 `geo_briefs`（模型 `GEOBrief`，`backend/models/db_models.py`）：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK | |
| user_id | Integer FK users.id CASCADE, index | |
| title | String(300) not null | |
| seed_keyword | String(255) not null, index | |
| target_platform | String(50) nullable | 仅 wechat/weibo/xiaohongshu/toutiao 或空（**无 zhihu**，知乎仅采集） |
| status | String(20) default "draft" | draft/ready/used |
| questions_json | Text not null | |
| guidelines_json | Text not null default "[]" | |
| notes | Text nullable | |
| question_source_meta_json | Text nullable | |
| question_set_id | Integer nullable | 预留关联 `geo_question_sets.id`，本期不写 |
| last_generated_content_id | Integer nullable | |
| created_at / updated_at | DateTime | |

索引 `idx_geo_briefs_user_updated (user_id, updated_at)`。迁移 `2026_09_30_add_geo_briefs.py`，`revision="add_geo_briefs_v1"`，`down_revision="add_geo_eeat_checklists_v1"`（F1 之后）。

### 3.7 后端实现要点

- `backend/services/geo_brief_service.py`：`create/list/get/update/delete`；`render_markdown(brief) -> str`（**唯一**的 Markdown 模板实现，导出/复制/seed 共用；前端 `generateBrief()` 的模板迁移到这里，前端「复制 Markdown」改为调用导出接口文本或共享同一模板的 TS 版本——择一，推荐后端为准，前端复制前先 GET export）。
- `build_generation_seed(brief)`：`suggestedTitle = brief.title 去掉 " · GEO Brief" 后缀`；`keywords = [seed_keyword]`；`summary = 首个问题`；`additionalRequirements = render_markdown(brief)`（截断到 4000 字符，超出提示）。
- 平台校验复用 `publisher_factory.py` 的平台枚举（⚠️ 确认导出名），不硬编码第二份列表。
- 不调用 LLM；不生成答案。

### 3.8 前端实现要点

- `frontend/src/api/modules/geoBriefs.ts`（service）；`seo.ts` 增 `expand`。
- `Keywords.vue`：修 `discoverQuestions`；新增手动添加问题；「保存为 Brief」主按钮；保留复制。
- 新路由 `{ path: "seo/briefs", name: "SeoBriefs", component: () => import("@/views/SEO/Briefs.vue") }`；侧栏 SEO 组「GEO Brief」。支持 `?id=` 直接打开抽屉。
- `stores/workflow.ts`：`TopicDraftSeed` 增加可选 `briefId?: number; additionalRequirements?: string`（向后兼容）。
- `AIGenerationTab.vue`：
  - seed 含 `additionalRequirements` 时保存到 `form.additionalRequirements`（新增字段，若表单已有「额外要求」输入则复用 ⚠️ 确认），payload 传 `additional_requirements`。
  - `canGenerate` 改为 `(form.dataSource.length > 0 || !!briefSeed.value) && form.contentType`，并在 UI 提示「基于 Brief 生成，无需选择数据源」。
  - 生成成功且有 `briefId` → `geoBriefs.update(briefId, { status: "used", last_generated_content_id: currentResult.id })`（失败只 `log.warn`，不影响生成结果）。

### 3.9 权限与配额

- CRUD/export/seed：登录即可，不计配额。
- 问题扩展 `POST /keywords/expand` 计 `keyword_expand`（F6）。
- 生成计 `ai_generation`（F6，已有路由）。

### 3.10 测试

后端：
- [ ] `render_markdown` 快照测试（固定输入→固定输出）
- [ ] CRUD 用户隔离；他人 id → 404
- [ ] `target_platform="zhihu"` → 422
- [ ] export 响应头 `text/markdown` + attachment；中文标题文件名不报错
- [ ] seed 字段名与 `TopicDraftSeed` 对齐（camelCase）
- [ ] 409 乐观锁
前端：
- [ ] `seoKeywords.expand` 存在且 POST `/keywords/expand` body 正确（mock service）
- [ ] `discoverQuestions` 读取 `data.categories.question`；空数组 → 空态文案
- [ ] 保存为 Brief 调用 `geoBriefs.create` 且 questions 为勾选项
- [ ] `AIGenerationTab` 有 brief seed 且无数据源时可点击生成，payload 含 `additional_requirements`
- [ ] `npm run typecheck` 通过（当前 `seoKeywords.expand` 缺失理应已导致类型错误，修复后应消失 ⚠️ 确认现状 typecheck 结果）

### 3.11 验收标准

- [ ] `/seo/keywords` 问题地图输入种子词可得到候选问题或明确空态（不再 TypeError）
- [ ] 候选问题有「规则扩展候选，非搜索量」标注
- [ ] 保存为 Brief 后在 `/seo/briefs` 可见、可编辑、刷新后内容不丢
- [ ] 导出 `.md` 文件内容与预览一致
- [ ] 「送去创作中心生成」后生成表单预填，无数据源也能生成，生成后 Brief 状态变为「已生成」
- [ ] 剪贴板复制仍可用
- [ ] 无知乎发布选项

### 3.12 Out of scope

- 同步到 `geo_question_sets`（需品牌维度设计，另立 OPT）
- 真实搜索量 / CPC 数据源
- LLM 自动写答案 / 自动扩写 Brief
- Brief 多人协作

### 3.13 依赖与顺序

- 依赖 F1 的迁移链（down_revision）；否则独立。
- F4 使用 Brief 问题预填 FAQ；F3 生成后清单在 Brief 生成的内容上生效。

### 3.14 风险

| 风险 | 缓解 |
|------|------|
| 模板扩展问题质量低 | 允许手动添加/编辑；如实标注来源 |
| 百度页面抓取被反爬导致结果少 | 已有模板兜底；空态文案引导手动添加 |
| `additional_requirements` 过长影响生成 | 4000 字符截断 + 提示 |
| 与 `keywordResearch.ts` 旧模块重复 | 本期不删旧模块（避免无关重构），在其文件头加 `@deprecated` 注释指向 `seoKeywords.expand` |

---

## 4. F3 · 生成后检查清单嵌入生成流 + 深链修复（OPT-006）

### 4.1 背景与用户价值

AI 写完 ≠ 可发布。用户需要在**生成结果旁边**看到「发布前还差什么」，并一键带着这篇正文去评分 / 补 E-E-A-T / 生成 Schema。组件已写好但没人用（B4）。

### 4.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 组件 | `frontend/src/components/PostGenerateChecklist.vue`（278 行）：10 项（title-h1 / answer-block / stats-data / schema / faq-section / author-date / images-alt / internal-links / word-count / citability-score）；props `contentUrl, hasAnswerBlock, hasSchema, hasStatistics, hasImages, hasInternalLinks, wordCount` | 复用并改造 |
| 缺陷 | 无引用方；`items` 用 `ref([...])` 在 setup 时读 props（**非响应式**）；`updateProgress` 写 `localStorage['post-generate-checklist']` 全局单 key 且**从不读回**；`schema`/`faq-section` 深链 `/geo/citability`（错位）；多项 `actionLink: undefined` | 需修 |
| 嵌入点 | `views/CreationCenter/components/AIGenerationTab.vue` 第 136-215 行结果区：`preview-meta` 之后、`next-step-actions`（「立即发布」）之前；`currentResult = {id, title, content, type, wordCount, qualityScore}` | 嵌这里 |
| 另一结果组件 | `views/AIGeneration/components/GenerationResult.vue`（498 行）；`router/index.ts` 中 `ai-generation` 条目指向 creation-center（⚠️ 确认为 redirect） | ⚠️ 实施前 `rg -n "GenerationResult" frontend/src` 确认是否仍被渲染；未被渲染则不改 |
| 深链目标 | `GeoCitability.vue` `onMounted` 为空壳（注释「可以添加 URL 参数预填充」）；`GEOOptimize.vue` 不读 query | 需加预填消费 |

### 4.3 用户流程

1. 创作中心生成成功 → 结果预览下方自动出现「发布前检查清单」卡片（默认展开；可折叠，折叠状态记忆）。
2. 自动项根据正文即时检测并打「自动」标签；用户可手动覆盖（勾上/取消），覆盖后标签变「已手动确认」。
3. 点任一项的动作按钮 → 携带当前正文与标题跳转：
   - 「去评分」→ `/geo/citability?mode=text&handoff=<key>`（自动填入正文，**不自动提交**，用户点分析才消耗配额）
   - 「补 E-E-A-T」→ `/geo/eeat?handoff=<key>`（F1）
   - 「生成 Schema / FAQ」→ `/geo/schema?type=FAQPage|Article&handoff=<key>`（F4；F4 合入前隐藏该按钮）
   - 「优化 Answer Block」→ `/geo/optimize?handoff=<key>`
4. 页面返回创作中心（现有 `ReturnToCreationCenter.vue` 组件若适用则复用 ⚠️ 确认），清单状态按 `content.id` 恢复。
5. 全部完成 → 「所有检查项已完成，可以发布了」；「立即发布」按钮始终可用（清单**不阻断**发布）。

### 4.4 UI 设计

- 卡片标题「发布前检查清单」+ 进度 `已完成 x/y`；进度条颜色改用 CSS 变量（仓库已做「颜色变量化」，禁止新写 `#67c23a` 等硬编码）。
- 每项三种状态徽标：`自动通过`（success）/ `自动未通过`（warning）/ `需人工确认`（info）；手动覆盖后显示 `已手动确认`。
- 说明文案需如实：「自动检测为启发式规则，仅检查正文文本，无法看到你最终发布页面的 HTML/Schema」。
- 空态：无 `currentResult` 不渲染。错误态：检测函数异常时整卡降级为全部「需人工确认」并 `log.warn`。

**清单项定义（v2）**

| id | 名称 | 自动检测（纯前端，基于 `content` 文本/HTML） | 动作 |
|----|------|---------------------------------------------|------|
| title-h1 | 标题与正文首个 H1 一致 | 解析首个 `<h1>`/`# `；无 H1 → manual | — |
| answer-block | 开头有直接回答段 | 首段（去标题）长度 40–300 字且含「是/指/意味着/可以」之一 → pass | 优化 Answer Block → `/geo/optimize` |
| stats-data | 含数据/统计 | 正则 `\d+(\.\d+)?\s*(%|％|万|亿|倍|元|美元)` ≥ 1 → pass | 去评分 |
| sources | 标注来源 | 含 `http(s)://` 链接或「来源：/据…报道/数据来自」→ pass | 补 E-E-A-T |
| faq-section | 含 FAQ 段落 | 标题含「常见问题/FAQ/Q&A」或 ≥2 个以 `？/?` 结尾的小标题 → pass | 生成 FAQ Schema（F4） |
| schema | 发布页添加 JSON-LD | 永远 manual（生成正文不含页面 head） | 生成 Schema（F4） |
| author-date | 作者与日期 | 永远 manual | 补 E-E-A-T |
| images-alt | 图片有 Alt | 无 `<img` → `na`（不计入总数）；有则全部含非空 alt → pass | — |
| internal-links | 内链 | 永远 manual（不知道站点域名） | — |
| word-count | 长度充足 | 中文按字符、英文按词；阈值为**可配置常量** `MIN_PUBLISH_LENGTH`（默认沿用组件现值 1500，注释「经验值，非平台规则」） | — |
| citability-score | 已跑可引用性评分 | F5 后：若 `geo_citability_runs` 有 `content_hash` 匹配记录 → pass，否则 manual | 去评分 |
| eeat | 已做 E-E-A-T 清单 | F1 后：`geo_eeat_checklists.content_hash` 匹配 → pass | 补 E-E-A-T |

> `citability-score` / `eeat` 的「已完成」查询：F3 首版只做 manual；F5/F1 合入后可加 `GET /geo-score/history?content_hash=` 与 `GET /geo/eeat/checklists?content_hash=` 查询（在对应 Feature 中提供参数）。

### 4.5 API 设计

**不新增后端 API**（首版）。持久化用 localStorage：key `pgc:v2:{contentId}`，值 `{version: 2, overrides: {itemId: boolean}, collapsed: boolean, updated_at}`；最多保留 50 个 key（LRU 清理），旧 key `post-generate-checklist` 启动时删除。

> 明确不落库的理由：清单状态是个人发布前的临时工作态，内容本身已落 `generated_content`；需要跨设备时再立项。

### 4.6 数据模型

不落库（见上）。

### 4.7 后端实现要点

无。

### 4.8 前端实现要点

- 新 composable `frontend/src/composables/usePostGenerateSignals.ts`：`detectSignals(content: string, title?: string) => Record<itemId, 'pass'|'fail'|'manual'|'na'>`，纯函数、无 DOM 依赖（用 `DOMParser` 解析 HTML 时要在 vitest `jsdom` 环境下可测；纯 Markdown 时走正则）。
- 新工具 `frontend/src/utils/handoff.ts`（§10.3），F1 已引入则复用。
- 改造 `PostGenerateChecklist.vue`：
  - props 改为 `{ contentId: string|number; title?: string; content: string }`，旧 props 移除（无引用方，安全）。
  - `items` 改 `computed`（signals × overrides）；`watch(() => props.content)` 重新检测。
  - 动作按钮统一 `navigateWithHandoff(target)`：`const key = handoff.put({ content, title, source: 'post_generate', contentId })` → `router.push({ path, query: { ...q, handoff: key } })`。
- `AIGenerationTab.vue`：在 `preview-meta` 与 `next-step-actions` 之间插入
  `<PostGenerateChecklist v-if="currentResult?.content" :content-id="currentResult.id" :title="currentResult.title" :content="currentResult.content" />`（`defineAsyncComponent` 懒加载）。
- 目标页预填：
  - `GeoCitability.vue` `onMounted`：读 `route.query.url` → `inputType='url'` + `inputUrl`；读 `handoff` → `inputType='text'` + `inputText`（不自动分析）。
  - `GEOOptimize.vue` `onMounted`：读 `handoff` 预填正文/标题（⚠️ 确认其正文 `ref` 名）。
  - `EEATChecklist.vue`（F1）：读 `handoff`。

### 4.9 权限与配额

纯前端；跳转后的分析动作按各自 Feature 计配额。清单本身不耗配额，**不自动触发任何分析请求**。

### 4.10 测试

vitest：
- [ ] `detectSignals` 各项正/反例（含中英文、Markdown/HTML 两种输入）
- [ ] 无 `<img` → images-alt 为 `na` 且不计入总数
- [ ] overrides 写入 `pgc:v2:{id}` 并在重新挂载后恢复
- [ ] 旧 key 被清理
- [ ] 点击「去评分」调用 `router.push` 且 query 含 `handoff`
- [ ] `AIGenerationTab` 有 `currentResult` 时渲染清单，无时不渲染
- [ ] `GeoCitability` 带 `handoff` 挂载时 `inputText` 被填充且**未**调用 `geoScore.analyzeText`

### 4.11 验收标准

- [ ] 创作中心生成成功后页面可见清单（S10）
- [ ] ≥ 5 项有可用深链，且目标页自动带入本篇正文
- [ ] 自动 / 人工 / 手动覆盖三态可区分
- [ ] 刷新或切 Tab 回来，同一内容的勾选状态保留；不同内容互不串
- [ ] 清单不阻断「立即发布」
- [ ] 无硬编码颜色；typecheck 通过

### 4.12 Out of scope

- 自动发布 / 自动修改正文
- 抓取已发布页面做 HTML 级检查
- 清单状态落库与跨设备同步

### 4.13 依赖与顺序

- 依赖 F1（E-E-A-T 深链目标页）；F4 合入后补 Schema 按钮；F5 合入后补「已评分」自动判定。

### 4.14 风险

| 风险 | 缓解 |
|------|------|
| 启发式误判 | 标「自动（启发式）」，允许手动覆盖 |
| handoff 正文过大撑爆 sessionStorage | 单条上限 200KB，超出提示「正文过长，请手动粘贴」 |
| 生成结果 `id` 为 `Date.now()` 兜底（非持久 id） | 该情况下 key 用 `tmp:{hash(content)}` |

---

## 5. F4 · Schema / FAQ 生成器闭环（OPT-005）

### 5.1 背景与用户价值

Citability 已能指出「缺 FAQPage / Article 结构化数据」，但用户点「生成 Schema」后落到一个不处理该意图的页面（B5）；后端生成的 `html_script_tag` 甚至不是合法 JSON（B6）。本 Feature 让「发现缺失 → 预填 → 生成 → 校验 → 复制」一条线跑通。

### 5.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 路由 | `backend/routers/geo_schema.py`：`APIRouter(prefix="/api/v1/geo/schema")`；`POST /generate`（FAQPage/Article/HowTo/BlogPosting）、`GET /types`；`main.py` 已 include | 修 |
| B6-1 | `html_script_tag = f'<script type="application/ld+json">{jsonld}</script>'`，`jsonld` 是 dict → Python repr | 改用 `generator.to_script_tag(jsonld)` |
| B6-2 | HowTo 调 `generate_howto_schema(title, author, date_published)`，SDK 签名要求 `steps: List[Dict]` 必填 | 请求体加 `steps` |
| B6-3 | 参数缺失 `return {"error": ...}`（HTTP 200、无 `success:false`，前端拦截器不会 reject） | 改 `HTTPException(422)` |
| B6-4 | 异常 `return {"success": False, "error": str(e)}` HTTP 200 | 改 500 + 统一错误体 |
| SDK | `SchemaGenerator`：`generate_{article,blog_posting,faq,howto,organization,person,breadcrumb,...}_schema`、`to_jsonld_string(schema, indent, minify)`、`to_script_tag(...)`、`validate_schema(schema, schema_type) -> {valid, errors, warnings}`（内置 Article/FAQPage/HowTo/BreadcrumbList 校验器） | 全部复用 |
| 前端 | **无**调用 `/geo/schema/*` 的模块；Citability `getActionLinks` → `/geo/optimize?tab=schema`；GEOOptimize 只展示 `enhancement.schema.suggestions`（静态建议 + example） | 新建 |
| 预填来源 | Citability 结果 `breakdown.structure.schemaTypes`（`seoGrowth.ts` `GEOBreakdown`）；F2 Brief `questions`；网站审计 `fix_categories`（`website_audit_service.py`，⚠️ 实施前 `rg -n "deep_link" backend/services/website_audit_service.py` 确认 schema 类行动卡的 `deep_link` 值） | 预填 |

### 5.3 用户流程

1. 入口（任一）：
   - Citability 建议卡「生成 Schema」→ 页内打开 `SchemaGeneratorDrawer`，预填：`type`（建议含 FAQ → FAQPage，否则 Article）、`title`、`url`、`date_modified`；若 `schemaTypes` 已含该类型则提示「页面已检测到 {type}，可能无需重复添加」。
   - 网站审计 schema 类行动卡 → `/geo/schema?type=Article&url=...`
   - Brief 编辑抽屉「生成 FAQ Schema」→ `/geo/schema?type=FAQPage&brief_id=42`（问题预填，答案取 Brief 每题 `notes`，为空则留空待填）
   - 发布前清单（F3）→ `/geo/schema?type=FAQPage&handoff=...`（从正文抽取 Q/A 候选，见 5.5.3）
   - GEOOptimize 旧链接 `?tab=schema` → 在 GEOOptimize `onMounted` 中 `router.replace('/geo/schema')`（兼容旧深链）
2. 表单：选择类型 → 动态字段（FAQPage：Q/A 列表；Article/BlogPosting：标题、作者、发布/修改日期、URL；HowTo：标题 + 步骤列表）。
3. 「生成」→ `POST /geo/schema/generate` → 右侧显示格式化 JSON-LD + 校验结果（errors 红 / warnings 黄）。
4. 「复制 `<script>` 标签」「复制 JSON」「下载 .json」；可选外链「在 Google 富媒体搜索结果测试中打开」（仅链接，不做探测）。
5. 用户也可在「校验」Tab 粘贴已有 JSON-LD → `POST /geo/schema/validate`。

### 5.4 UI 设计

- 可复用组件 `frontend/src/components/SchemaGeneratorDrawer.vue`（props：`modelValue`(显隐)、`prefill`）；独立页 `frontend/src/views/GEO/SchemaGenerator.vue`（路由 `/geo/schema`，name `GeoSchema`）内联同一表单组件 `SchemaGeneratorForm.vue`，两处共享。
- 状态：
  - 空/初始：类型卡片选择 + 说明「结构化数据帮助搜索引擎与 AI 理解页面结构；添加后仍需部署到页面 `<head>` 或正文」。
  - FAQPage 无任何完整 Q/A：生成按钮禁用，提示「至少需要 1 组完整的问题和答案。没有问题？去关键词问题地图挑选 →」（链接 `/seo/keywords?tab=questions` ⚠️ 确认 Keywords.vue 是否读 tab query，否则仅跳转）。
  - 加载：按钮 loading。
  - 成功：代码块（等宽、可滚动）+ 校验徽标「校验通过」或「{n} 个错误」。
  - 错误：422 显示字段级提示；500「生成失败，请稍后重试」。
- 文案：不承诺「添加后 AI 引用率提升 X%」（SDK 注释里的营销句不得上 UI）。

### 5.5 API 设计

**5.5.1 `POST /api/v1/geo/schema/generate`（修订）**

Request：
```json
{
  "type": "FAQPage",
  "title": "跨境物流怎么选",
  "faqs": [{"question": "海外仓和直邮有什么区别？", "answer": "……"}],
  "steps": null,
  "author_name": "张三",
  "date_published": "2026-09-01",
  "date_modified": "2026-09-20",
  "url": "https://example.com/post",
  "source": "citability"
}
```
- `type ∈ {FAQPage, Article, BlogPosting, HowTo}`（Pydantic `Literal`）。
- FAQPage：`faqs` 1–50 条，question/answer 均 `strip()` 后非空。
- HowTo：`steps: [{name, text}]` 1–30 条。
- `author_name` 缺省时**不再**填 `"Anonymous"`，改为不传 author（校验给 warning「缺少作者」），避免生成虚假作者。

Response 200：
```json
{
  "success": true,
  "data": {
    "type": "FAQPage",
    "jsonld": {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": []},
    "jsonld_string": "{\n  \"@context\": \"https://schema.org\", ...}",
    "html_script_tag": "<script type=\"application/ld+json\">{...}</script>",
    "validation": {"valid": true, "errors": [], "warnings": []}
  }
}
```
错误：`422 SCHEMA_INVALID_INPUT`（`detail` 含字段）；`500 SCHEMA_GENERATE_FAILED`。

**5.5.2 `POST /api/v1/geo/schema/validate`（新增）**

Request `{"jsonld": {...} | "字符串", "expected_type": "FAQPage"}` → 字符串先 `json.loads`，失败返回 `200 {valid:false, errors:["JSON 解析失败：…"]}`（校验结果不是服务错误）；成功调 `validate_schema`。支持 `@graph` 数组时逐项校验（⚠️ SDK 若不支持则仅校验顶层并在 warnings 说明）。

**5.5.3 `POST /api/v1/geo/schema/extract-faq`（新增，启发式，不调用 LLM）**

Request `{"content": "..."}` → Response `{"faqs": [{"question": "…？", "answer": "紧随其后的段落（≤ 500 字）"}], "method": "heading_question_heuristic"}`。规则：以 `？/?` 结尾的标题（Markdown `#` 或 HTML `h2-h4`）或以「Q：/问：」开头的行，答案取其后第一个非空段落。⚠️ 实施前 `rg -n "faq" autograph-content-sdk/autograph_content_sdk -i` 检查 SDK 是否已有同类抽取函数，有则复用。

**5.5.4 `GET /api/v1/geo/schema/types`**：保持；`HowTo.required_fields` 改为 `["title", "steps"]`。

### 5.6 数据模型

不落库。生成是无状态、廉价、可重复的；用户复制即走。（如需历史，另立项。）

### 5.7 后端实现要点

- 只改 `backend/routers/geo_schema.py` + 新增小服务函数（可放同文件或 `backend/services/schema_service.py`）：`build_schema(req) -> dict` → `generator.to_jsonld_string` / `to_script_tag` / `validate_schema`。
- Pydantic 模型 `HowToStep{name: str, text: str}`；`GenerateSchemaRequest.type: Literal[...]`。
- 错误统一走 `HTTPException` / F6 后的 AppException 处理器；**不再**返回 HTTP 200 的错误体。

### 5.8 前端实现要点

- `frontend/src/api/modules/geoSchema.ts`：`generate`、`validate`、`extractFaq`、`getTypes`（service）。
- 组件：`components/SchemaGeneratorForm.vue`、`components/SchemaGeneratorDrawer.vue`；页面 `views/GEO/SchemaGenerator.vue`；路由 `geo/schema`；侧栏 GEO 组「Schema 生成器」。
- 页面读 query：`type`、`url`、`title`、`brief_id`（调 `geoBriefs.get` 预填问题）、`handoff`（调 `extractFaq` 预填 Q/A）。
- `GeoCitability.vue` `getActionLinks`：schema 类建议改为 `{ key: 'schema', action: 'openSchemaDrawer', prefill }`，`navigateToAction` 识别 `action` 时打开抽屉而非路由跳转。
- `GEOOptimize.vue`：`route.query.tab === 'schema'` → `router.replace({ path: '/geo/schema', query: omit(route.query,'tab') })`；Schema 建议卡增加「用生成器生成」按钮。
- F3 清单 `schema` / `faq-section` 动作按钮在此 Feature 中开启。
- 前端二次校验：`JSON.parse(jsonld_string)` 成功才启用复制；复制用 `navigator.clipboard.writeText`，失败回退选中文本 + 提示。

### 5.9 权限与配额

登录即可；**不计配额**（纯本地规则，无外部成本）。`extract-faq` 限制 content ≤ 50000 字符。

### 5.10 测试

后端 `backend/tests/api/test_geo_schema_routes.py`：
- [ ] FAQPage 生成：`json.loads(jsonld_string)` 成功；`html_script_tag` 中 JSON 部分可 `json.loads`（B6 回归）；不含 `'@context'` 单引号
- [ ] Article 无作者 → 无 `author` 字段 + warning
- [ ] HowTo 带 steps 成功；缺 steps → 422
- [ ] FAQPage 空 answer → 422
- [ ] 未知 type → 422
- [ ] validate：非法 JSON 字符串 → `valid:false`；缺 `@type` → error
- [ ] extract-faq：Markdown/HTML 各 1 例
前端：
- [ ] 表单无完整 Q/A 时生成按钮禁用
- [ ] 成功后复制按钮可用，复制内容以 `<script type="application/ld+json">` 开头
- [ ] Citability schema 建议点击打开抽屉并预填 type
- [ ] GEOOptimize `?tab=schema` 重定向到 `/geo/schema`

### 5.11 验收标准

- [ ] Citability「生成 Schema」打开生成器并预填类型（S9）
- [ ] 生成物 `JSON.parse` 合法，可复制 `<script type="application/ld+json">`
- [ ] 无 FAQ 内容时阻止生成并提示去问题地图
- [ ] Brief、网站审计、发布前清单三处入口均可预填
- [ ] 不再出现 `"author": "Anonymous"`
- [ ] 错误返回非 200

### 5.12 Out of scope

- 自动写入 WordPress / CMS
- 在线请求 Google Rich Results 探测
- LLM 生成 FAQ 答案
- Schema 历史落库

### 5.13 依赖与顺序

- F2（Brief 预填，可选降级：F2 未合时隐藏 `brief_id` 入口）；F3（清单按钮）。

### 5.14 风险

| 风险 | 缓解 |
|------|------|
| 修复 `html_script_tag` 格式影响已有调用方 | 调研时前端无调用方；外部 API 使用者极少，在 PR 描述中注明破坏性修复 |
| 启发式抽 FAQ 质量差 | 仅作预填，用户可编辑；空结果给空态 |
| 用户以为复制即生效 | 成功态文案「请把代码放入页面 `<head>` 并重新发布」 |

---

## 6. F5 · Citability 复测对比（OPT-001 衍生）

### 6.1 背景与用户价值

用户按建议改完文章后最想知道「改了有没有用、哪一维变了」。当前评分结果不落库、URL 有 1 小时缓存（B8），URL 模式调用本身还可能是坏的（B7），复测无从谈起。

### 6.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 路由 | `backend/routers/geo_score.py`：`APIRouter(prefix="/api/v1/geo-score")`；`POST /analyze`（body `GEOScoreRequest{url, include_sentences}`）、`POST /analyze/text`（`ContentAnalyzeRequest{content, url?, title?, author_name?, date_modified?}`）、`POST /answer-blocks/analyze`、`/answer-blocks/optimize` | 扩展 |
| 五维 | `result.breakdown` 键：`answerBlock` `selfContainment` `structure` `statistics` `authority`（前端 `GEOBreakdown` 接口一致），各含 `score` | Δ 计算基础 |
| 缓存 | `_geo_score_cache` 进程内 dict，key=url，TTL 3600s，命中返回 `cached: true` | 加 `force_refresh` |
| 抓取 | `_fetch_content(url)`（⚠️ 实施前阅读其实现，注释写「简单模拟获取内容（实际应使用爬虫或 Jina Reader）」，需确认是否真实抓取；若为占位，URL 模式应返回明确 422 而非假内容） | 先核 |
| 配额 | `/analyze` 内联 `QuotaEngine().consume_or_raise(..., "geo_score")`（F6 修）；`/analyze/text` 无配额 | F6 统一 |
| B7 | `seoGrowth.ts` `geoScore.analyze(url: string)` → `service.post('/geo-score/analyze', null, { params: { url } })`；`GeoCitability.vue:534` 调用 `geoScore.analyze({ url: inputUrl.value })` | 改为 body |
| 前端 | `GeoCitability.vue`（1096 行）：`result` ref、`suggestions[].checked`；无历史 | 扩展 |

### 6.3 用户流程

1. 用户在 `/geo/citability` 分析 URL 或正文 → 后端评分成功后**自动**写入一条 run（用户无需操作）。
2. 结果区顶部：若同一 `url_normalized`（URL 模式）或同一 `label`（正文模式，用户可给正文起名；默认取标题或前 20 字）存在更早记录 → 显示「与上次（{时间}）对比」卡片：总分 Δ + 五维 Δ + 已消失/新增的建议标题。
3. 「复测」按钮：以 `force_refresh=true` 重新分析同一 URL（绕过缓存，耗 1 次配额）；正文模式为「修改正文后复测」。
4. 「历史」抽屉：该 URL/label 的全部 run 列表（时间、总分、等级）；勾选任意两条 →「对比」。
5. 历史 run 可删除。

### 6.4 UI 设计

- 组件 `views/GEO/components/CitabilityCompareCard.vue`：表格 5 行（维度中文名：答案块 / 自包含 / 结构 / 数据 / 权威），列「上次」「本次」「变化」；变化用 ↑↓ 与 `--color-success/--color-danger` 变量；Δ=0 显示「—」。
- 组件 `views/GEO/components/CitabilityHistoryDrawer.vue`：`el-table` + 多选（最多 2）。
- 状态：无历史 → 不显示对比卡，仅显示「这是该 URL 的第一次评分，修改后可复测对比」；加载历史失败 → 卡片内「历史加载失败（不影响本次结果）」+ 重试。
- 文案约束：只陈述「分数变化」，**禁止**写「AI 引用概率提升 x%」「预计流量」等推断。页脚注「分数来自规则化可引用性评估，与 AI 平台实际引用无直接对应关系」。
- 缓存命中时结果区显示小标签「缓存结果（{分钟}前）」+「强制复测」。

### 6.5 API 设计

在现有 `geo_score.py` router 下新增（前缀 `/api/v1/geo-score`）：

**6.5.1 修改 `POST /analyze`**：body 增 `force_refresh: bool = False`、`label: Optional[str]`；缓存 key 改为 `(user_id, url_normalized)`（避免跨用户共享缓存结果——当前按 URL 全局共享）；成功后写 run，响应 `data` 增 `run_id` 与 `previous_run_id`（同 URL 最近一条更早记录，可空）。

**6.5.2 修改 `POST /analyze/text`**：body 增 `label`；成功后写 run（`input_type=text`，存 `content_hash`，**不存全文**，只存前 200 字 `excerpt`）；响应同上增 `run_id`、`previous_run_id`（按 `label` 或 `content_hash` 匹配）。

**6.5.3 `GET /api/v1/geo-score/history`**

Query：`url?` | `label?` | `content_hash?`（三选一，至少一个；`content_hash` 供 F3 查询）、`limit=20`（≤100）。
Response：
```json
{"success": true, "data": {"items": [
  {"id": 88, "input_type": "url", "url": "https://example.com/post", "label": null, "score": 61.5, "grade": "C",
   "dimensions": {"answerBlock": 55, "selfContainment": 70, "structure": 40, "statistics": 65, "authority": 60},
   "suggestion_titles": ["添加 FAQPage Schema", "…"], "word_count": 1820, "analyzed_at": "2026-09-29T17:10:00"}
], "total": 3}}
```

**6.5.4 `GET /api/v1/geo-score/compare?base_run_id=81&target_run_id=88`**（省略 base 时取 target 的 previous）

```json
{"success": true, "data": {
  "base": {"id": 81, "score": 52.0, "analyzed_at": "2026-09-28T10:00:00"},
  "target": {"id": 88, "score": 61.5, "analyzed_at": "2026-09-29T17:10:00"},
  "delta": {"score": 9.5, "dimensions": {
    "answerBlock": {"base": 40, "target": 55, "delta": 15},
    "selfContainment": {"base": 70, "target": 70, "delta": 0},
    "structure": {"base": 40, "target": 40, "delta": 0},
    "statistics": {"base": 50, "target": 65, "delta": 15},
    "authority": {"base": 60, "target": 60, "delta": 0}}},
  "suggestions": {"resolved": ["增加定义句"], "new": [], "remaining": ["添加 FAQPage Schema"]},
  "comparable": true,
  "notes": []
}}
```
- `comparable=false` 条件：两条 run 的 `scorer_version` 不同 → `notes: ["评分规则版本不同，变化可能来自规则调整"]`（仍返回数值）。
- 错误：`404 RUN_NOT_FOUND`（含非本人）；`422` 两个 run 的 url/label 不一致时 `RUN_NOT_COMPARABLE`。

**6.5.5 `DELETE /api/v1/geo-score/history/{run_id}`** → 204。

### 6.6 数据模型

新表 `geo_citability_runs`（模型 `GEOCitabilityRun`，`db_models.py`）：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer PK | |
| user_id | Integer FK CASCADE, index | |
| input_type | String(10) | url / text |
| url | String(1000) nullable | 原始 |
| url_normalized | String(1000) nullable, index | 小写 host、去 fragment、去 `utm_*`、去尾 `/` |
| label | String(200) nullable, index | |
| content_hash | String(64) index | url 模式为抓取正文 hash |
| excerpt | String(500) nullable | text 模式前 200 字 |
| score | Float | |
| grade | String(2) | |
| breakdown_json | Text | 完整 breakdown |
| answer_block_score / self_containment_score / structure_score / statistics_score / authority_score | Float | 冗余列，便于查询 |
| suggestions_json | Text | 建议（category/priority/title） |
| word_count | Integer | |
| scorer_version | String(50) | 取 SDK 包版本（`autograph-content-sdk/pyproject.toml` version，⚠️ 确认可运行时读取；否则写常量） |
| source | String(30) default "citability_page" | citability_page / post_generate / api |
| analyzed_at / created_at | DateTime | |

索引：`(user_id, url_normalized, analyzed_at)`、`(user_id, label, analyzed_at)`、`(user_id, content_hash)`。  
迁移 `2026_09_30_add_geo_citability_runs.py`，`revision="add_geo_citability_runs_v1"`，`down_revision="add_geo_briefs_v1"`。  
保留策略：每用户每 URL/label 最多 50 条，超出删最旧（写入时顺带清理）。

### 6.7 后端实现要点

- 新服务 `backend/services/citability_history_service.py`：`normalize_url`、`record_run(user_id, input_type, result, ...)`、`list_runs`、`get_previous`、`compare(base, target)`（纯函数，Δ = target − base，保留 1 位小数）。
- 写 run 失败**不影响**评分响应（try/except + `logger.warning`，响应里 `run_id: null`）。
- `_geo_score_cache` key 改为 `(user_id, url_normalized)`；`force_refresh` 跳过读缓存但写缓存。缓存命中**不写** run、**不耗**配额（F6 顺序：先查缓存，再扣配额）。
- 不改 `GEOCitabilityScorer` 权重（OPT-001 Out of scope）。

### 6.8 前端实现要点

- `seoGrowth.ts`：
  - `analyze(payload: { url: string; force_refresh?: boolean; label?: string })` → `service.post('/geo-score/analyze', payload)`（修 B7；同步修 `GeoCitability.vue` 调用处）。
  - 新增 `history(params)`、`compare(params)`、`deleteRun(id)`；`GEOScoreResult` 增 `run_id?`、`previous_run_id?`。
- `GeoCitability.vue`：结果成功后若 `previous_run_id` → 调 `compare` 渲染 `CitabilityCompareCard`；「复测」「历史」按钮；正文模式增加「名称（用于复测对比）」输入。
- 不新增 Pinia store。

### 6.9 权限与配额

- 分析/复测计 `geo_score`（F6，两个 analyze 端点都计；text 模式当前不计——F6 统一后计）。
- history/compare/delete 不计。

### 6.10 测试

后端：
- [ ] `normalize_url` 用例（大小写、utm、fragment、尾斜杠）
- [ ] `compare` 纯函数：Δ 正负零；缺维度时该维 `null` 且不报错
- [ ] analyze 成功写 run 且返回 `run_id`；run 写入异常时评分仍 200
- [ ] 缓存按用户隔离：A 分析后 B 同 URL 不命中 A 的缓存
- [ ] `force_refresh=true` 不命中缓存
- [ ] 他人 run → 404；url 不一致 compare → 422
- [ ] 保留策略：写入第 51 条后最旧一条被删
- [ ] `POST /analyze` 以 JSON body 调用成功（B7 回归；若 `_fetch_content` 需网络则 monkeypatch）
前端：
- [ ] `geoScore.analyze` 发送 JSON body 而非 query
- [ ] 有 `previous_run_id` 时渲染对比卡，五行 Δ 正确
- [ ] 无历史时显示首测文案

### 6.11 验收标准

- [ ] URL 模式可正常出分（B7 修复）
- [ ] 同一 URL 第二次评分后出现「与上次对比」，五维 Δ 与两次结果一致
- [ ] 复测绕过缓存；缓存结果有标注
- [ ] 历史可查看、两两对比、删除
- [ ] 文案无任何推断性指标
- [ ] 正文模式不存全文

### 6.12 Out of scope

- 定时自动复测（已有 `scheduled_audit` 体系，另议）
- 跨用户/竞品 URL 排行
- 趋势大图（首版表格即可）

### 6.13 依赖与顺序

- 独立；F6 合入后统一扣费顺序；F3 可消费 `history?content_hash=`。

### 6.14 风险

| 风险 | 缓解 |
|------|------|
| `_fetch_content` 若为占位实现，URL 模式本质不可用 | 先核；占位则 URL 模式返回 422「暂不支持抓取该 URL，请粘贴正文」并在 UI 引导到正文模式——不得伪造正文 |
| 评分规则升级导致历史不可比 | `scorer_version` + `comparable` 标记 |
| 表增长 | 每 URL 50 条上限 |

---

## 7. F6 · 配额统一闸 `require_quota(feature)`（OPT-008）

### 7.1 背景与用户价值

商业化前提：免费档可体验、超额有清晰引导、付费档不被误拦。当前实现存在多处会**误拦所有人**或**完全拦不住**的问题（B9），且只有一个路由接了闸。

### 7.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 引擎 | `backend/services/quota_engine.py` `QuotaEngine`：月度 key `quota:{org_id}:{feature}:{YYYY-MM}`；Redis Lua 原子扣减；`REDIS_ENABLE=false` 内存回退；生产 Redis 不可达抛 `QuotaBackendUnavailableError(503)`；`consume_or_raise` 超额抛 `backend.core.exceptions.QuotaExceededError`（`code="QUOTA_EXCEEDED"`, 429, details `{quota_type, limit, current}`）；单例 `get_quota_engine()`；`reset_quota_engine_for_tests()` | 复用 |
| 限额表 | `PLAN_LIMITS` 仅 `keyword_analysis` / `ai_generation` / `content_optimize` 三键；缺键 → `_get_quota_limit` 返回 0 → 直接判超额 | **缺 geo_score 等键**，需补 |
| 中间件 | `backend/middleware/quota_middleware.py`：`QuotaFeature`（GEO_SCORE / WEBSITE_AUDIT / KEYWORD_EXPAND / AI_GENERATION / CITATION_CHECK / GEO_CHAT / TECHNICAL_SEO）；`require_quota` 为**装饰器**，从 `kwargs['current_user']` 取 `org_id or user_id`（均不存在→1）、`plan`（不存在→free），每次 `QuotaEngine()` 新实例，向端点注入 `_quota_info` | 重写为依赖 |
| 唯一消费方 | `geo_score.py` `/analyze` 内联（捕获所有非配额异常后放行） | 迁移到依赖 |
| 用户上下文 | `auth_middleware.get_current_user` 返回 `{id, username, email, role, permissions}` | 无 org/plan |
| 组织解析 | `backend/routers/billing.py::_resolve_org_id`：`OrganizationMember.user_id` → `organization_id`，否则 `User.organization_id`，否则 400 `ORG_REQUIRED`；`Organization.plan` 由 Stripe webhook 维护（`services/billing/stripe_service.py`） | 抽出复用 |
| 错误处理 | `main.py` `@app.exception_handler(HTTPException)` 把 429 映射为 `ErrorCode.RATE_LIMIT_EXCEEDED`；⚠️ 实施前确认是否已有 `AppException` 全局处理器（调研看到 ConfigError / ConfigValidationError / ServiceError / DatabaseError / HTTPException / Exception 两个） | 新增/复用 AppException 处理器 |
| 前端 | `utils/error-handler.ts` 有 `AI_QUOTA_EXCEEDED` 文案，无 `QUOTA_EXCEEDED`；`client.ts` 响应错误拦截器对非 401 调 `showFriendlyError` | 加统一超额引导 |
| 其他配额 | `services/seo_quota.py` `QuotaManager`（表 `seo_quota`，plan free/personal/team——注意与 Organization.plan 的 free/pro/agency/enterprise 命名不一致）；`services/geo_quota_service.py`（工作流 token/cost） | 本期不动，文档标注 |

### 7.3 用户流程

1. 免费用户正常使用 → 每次成功调用计数。
2. 达到当月上限 → 接口 429 `QUOTA_EXCEEDED` → 前端弹统一对话框：「本月『可引用性评分』次数已用完（已用 x / 上限 y），{reset_at} 重置。」按钮「查看套餐」（→ `/pricing`）/「知道了」。
3. 用户可在（可选）设置页或页面角标看到剩余次数（`GET /api/v1/quota/usage`）。
4. 付费档对应限额更高或不限（-1）。

### 7.4 UI 设计

- 新组件 `frontend/src/components/QuotaExceededDialog.vue`（或 `ElMessageBox.confirm` 封装在 `utils/quota.ts`，二选一，推荐函数式 `showQuotaExceeded(detail)`，避免全局挂载组件）。
- 功能名映射 `QUOTA_FEATURE_LABELS`：geo_score「可引用性评分」、website_audit「网站审计」、keyword_expand「关键词问题扩展」、ai_generation「AI 生成」、citation_check「引用观察检索」、geo_chat「GEO 智能助手」、technical_seo「技术 SEO 分析」、eeat_analyze「E-E-A-T 检测」。
- 页面级：各页面现有错误态在 `error_code === 'QUOTA_EXCEEDED'` 时显示「配额已用完」而非「分析失败」，避免双重提示（拦截器已弹框 → 页面只显示简短状态）。
- 可选角标：Citability / 网站审计 / 创作中心生成按钮旁「本月剩余 n 次」（`is_unlimited` 时不显示）。

### 7.5 API 设计

**7.5.1 依赖用法（后端约定）**
```python
from backend.middleware.quota_middleware import require_quota, QuotaFeature

@router.post("/analyze")
async def analyze(
    request: GEOScoreRequest,
    current_user: dict = Depends(get_current_user),
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.GEO_SCORE)),
):
    ...
```
- `require_quota(feature, amount=1)` 返回一个 **yield 依赖**：解析主体 → `get_quota_engine().consume_or_raise(...)` → `yield info` → 若端点抛出 5xx 级异常则 `refund`（新增 `QuotaEngine.refund(subject, feature, amount)`，内存/Redis `DECRBY` 且不低于 0）后 re-raise。⚠️ 实施前确认 FastAPI 版本 ≥ 0.106（yield 依赖可捕获端点异常的语义）；若低于则改为「成功后扣减」：依赖只做 `check`，端点末尾显式 `await quota.commit()`。
- 需要「缓存命中不扣费」的端点（`geo_score /analyze`）：用 `require_quota(..., mode="manual")`，依赖只注入句柄，端点在确认未命中缓存后 `await quota.consume()`。

**7.5.2 主体解析 `resolve_quota_subject(current_user) -> QuotaSubject(key, plan, org_id, user_id)`**
- 抽取 `billing._resolve_org_id` 的查询逻辑到 `backend/services/org_context.py::get_user_org(user_id) -> Optional[Organization]`，billing 与配额共用（billing 行为不变：无 org 仍 400）。
- 有 org：`key = f"org:{org.id}"`，`plan = org.plan or "free"`。
- 无 org：`key = f"user:{user_id}"`，`plan = "free"`（**不再**回落到 1）。
- `QuotaEngine._monthly_key` 签名改为接收 subject key（字符串），兼容旧 int 调用。

**7.5.3 统一错误体（429）**
```json
{
  "success": false,
  "status": "error",
  "error_code": "QUOTA_EXCEEDED",
  "message": "本月「可引用性评分」次数已用完",
  "data": {"quota_type": "geo_score", "limit": 10, "current": 10, "reset_at": "2026-10-01", "plan": "free", "upgrade_url": "/pricing"},
  "timestamp": "2026-09-29T18:40:00"
}
```
（`limit`/`current` 为示意。）由新增的 `@app.exception_handler(AppException)`（或扩展现有处理器）输出；`QuotaBackendUnavailableError` → 503 `QUOTA_BACKEND_UNAVAILABLE`。**端点内禁止再手写 429 HTTPException**。

**7.5.4 `GET /api/v1/quota/usage`**（新 `backend/routers/quota.py`，⚠️ 先 `rg -n "usage" backend/routers/usage_and_cost.py backend/routers/billing.py` 确认无等价端点）
```json
{"success": true, "data": {"plan": "free", "subject": "user", "backend": "memory", "features": [
  {"feature": "geo_score", "label": "可引用性评分", "used": 3, "limit": 10, "remaining": 7, "is_unlimited": false, "reset_at": "2026-10-01"}
]}}
```

**7.5.5 挂闸清单**（每条都要有测试；路径 ⚠️ 以 `rg -n "@router\.post" <file>` 实测为准）

| feature | 路由文件 | 端点 |
|---------|----------|------|
| geo_score | `routers/geo_score.py` | `POST /api/v1/geo-score/analyze`（manual 模式）、`POST /api/v1/geo-score/analyze/text` |
| website_audit | `routers/website_audit.py` | 启动审计的 POST（「start」） |
| keyword_expand | `routers/keyword_research.py` | `POST /api/v1/keywords/expand`（以及 `/report` 若调用外部源） |
| ai_generation | `routers/ai_generation.py` | `POST /api/v1/ai-generation/generate`、`/generate-content`、`/generate-title`、`/optimize-content`、`/generate-image*`；`routers/geo.py` `POST /api/v1/geo/optimize/ai` |
| citation_check | `routers/citation_tracker.py` | 触发检索的 POST |
| geo_chat | `routers/seo_chat.py` | `POST /api/v1/chat/message` |
| technical_seo | `routers/technical_seo.py` | 单页/批量分析 POST（批量 `amount = len(urls)`） |
| eeat_analyze | `routers/geo_eeat.py`（F1） | `POST /analyze`、`POST /checklists/{id}/reanalyze` |

不挂：Schema 生成、Brief CRUD、历史查询、健康检查、只读列表。

### 7.6 数据模型

- 不新增表（计数在 Redis/内存）。
- `PLAN_LIMITS` 重构为以 `QuotaFeature` 为键、覆盖 **全部 feature × 全部 plan**（free/pro/agency/enterprise）。数值属于**产品配置，不是观测指标**：
  - 保留现有已定值（free `ai_generation=1`、`keyword_analysis=5` → 更名 `keyword_expand=5`、`content_optimize=10`）。
  - 其余 free 档值由产品确认；工程默认先填保守占位并在代码注释 `# TODO(product): 待确认`；pro/agency/enterprise 未确认前填 `-1`（不限）。
  - 支持环境变量 `QUOTA_LIMITS_JSON` 覆盖（便于不改代码调参；读取失败回退默认并告警）。
- 启动自检：`QuotaFeature` 每个值必须在每个 plan 中有键，否则单测失败（防再次缺键导致全员 429）。

### 7.7 后端实现要点

- 重写 `backend/middleware/quota_middleware.py`：保留 `QuotaFeature`（新增 `EEAT_ANALYZE = "eeat_analyze"`）；`require_quota` 改为依赖工厂；`check_quota` 改用单例与 subject。**删除**注入 `_quota_info` 的装饰器实现（全仓无其他使用方，已核）。
- `QuotaEngine`：新增 `refund`；`_get_quota_limit` 支持 subject 与 env 覆盖；未知 feature 在非生产 `logger.error` 并按 0 处理（与现状一致，但有自检测试兜底）。
- `geo_score.py`：删除内联 try/except（其 `except Exception: quota_info=None` 会吞掉 `QuotaBackendUnavailableError`，生产下等于放行）。
- 新增 AppException 全局处理器（若不存在），`QuotaExceededError` 的 `details` 放入 `data`，并补 `reset_at` / `plan` / `upgrade_url`。
- 保持开发体验：`REDIS_ENABLE=false` 仍走内存；测试用 `reset_quota_engine_for_tests()`。

### 7.8 前端实现要点

- `utils/error-handler.ts`：新增 `QUOTA_EXCEEDED` 条目（标题「本月额度已用完」、actions「查看套餐」「等待下月重置」）。
- `api/client.ts` `onResponseError`：`status===429 && data.error_code==='QUOTA_EXCEEDED'` → `showQuotaExceeded(data.data)`，**跳过**通用 `showFriendlyError`；reject 的 error 上挂 `err.code = 'QUOTA_EXCEEDED'` 供页面判断。
- `utils/quota.ts`：`QUOTA_FEATURE_LABELS`、`showQuotaExceeded`、`isQuotaError(err)`。
- 各页（Citability、WebsiteAudit、AIGenerationTab、Keywords、CitationTracker、GEOChat、TechnicalSEO、EEATChecklist）catch 中 `if (isQuotaError(e))` 显示简短状态，不再 `ElMessage.error` 二次提示。
- `api/modules/quota.ts`：`getUsage()`；可选角标组件 `components/QuotaBadge.vue`。

### 7.9 权限与配额

- `/quota/usage` 仅返回当前主体；Admin 重置配额走既有 admin 体系（本期不新增管理端 UI；`QuotaEngine.reset` 已存在）。

### 7.10 测试

后端 `backend/tests/unit/test_quota_gate.py`（参考现有 `test_quota_engine_gap010.py`）：
- [ ] 自检：每个 `QuotaFeature` × 每个 plan 均有限额键
- [ ] 无 org 用户 → subject `user:{id}`；两个用户计数互不影响（B9 回归）
- [ ] 有 org → subject `org:{id}`、plan 取 `Organization.plan`
- [ ] free 档连续调用到上限后第 N+1 次 → 429 且 `error_code == "QUOTA_EXCEEDED"`，`data.quota_type` 正确
- [ ] 端点抛 500 → 计数回退（refund）
- [ ] geo_score 缓存命中不扣费
- [ ] 生产模式 + Redis 不可达 → 503 `QUOTA_BACKEND_UNAVAILABLE`（不放行）
- [ ] 挂闸清单每个端点一条「超额 → 429」参数化测试（用 `app.dependency_overrides[get_current_user]` + 把限额覆盖为 1）
前端：
- [ ] client 拦截器遇 429 QUOTA_EXCEEDED 调用 `showQuotaExceeded` 且不调用 `showFriendlyError`
- [ ] `isQuotaError` 判定

### 7.11 验收标准

- [ ] 挂闸清单中每个端点都经 `Depends(require_quota(...))`，`rg -n "consume_or_raise" backend/routers` 为空
- [ ] free 档可触发统一超额码；不同用户不共享计数
- [ ] `/geo-score/analyze` 不再因缺键对所有人 429
- [ ] 前端超额出现统一对话框，含功能名、重置日期、「查看套餐」
- [ ] 无 Redis 开发环境仍可用（GAP-010 回归）
- [ ] 限额数值集中在一处，有产品确认 TODO 标注

### 7.12 Out of scope

- Stripe 套餐价格与权益谈判
- 合并 `seo_quota` / `geo_quota_service` 两套旧配额（另立项；本期仅在文档与代码注释中标注）
- 按 token 计费

### 7.13 依赖与顺序

- 依赖 F1（eeat 端点）、F5（geo_score 端点改造）已合，以便一次挂全；若 F5 未合，F6 仍需改 `geo_score` 内联逻辑，并在 F5 中避免冲突（F5 PR 先 rebase F6）。

### 7.14 风险

| 风险 | 缓解 |
|------|------|
| 限额值未确认导致上线误拦 | pro+ 默认不限；free 值环境变量可调；自检测试 |
| 挂闸后现有集成测试大量 429 | 测试 fixture 统一 `QUOTA_LIMITS_JSON` 放宽或 override 依赖 |
| refund 竞态 | Redis `DECRBY` + 下限 0 的 Lua；内存加锁 |
| yield 依赖语义与 FastAPI 版本 | 实施前确认版本，按 7.5.1 降级方案 |

---

## 8. F7 · 统一冒烟回归清单 + 最小 E2E（OPT-010）

### 8.1 背景与用户价值

历史上出现过「文档全 ✅、代码仍是样例分」。需要一个**每个 PR / 每次迭代都能跑**的质量门：人工勾选清单 + 自动化后端冒烟 + 4 条前端主路径 E2E。

### 8.2 现状（代码实证）

| 项 | 路径 | 结论 |
|----|------|------|
| 清单 | 上游 plan §4 OPT-010 S1–S18 表 | 以此为底，追加 F1–F6 |
| 后端测试 | `backend/tests/{unit,api,integration,services,migrations,security}`；`conftest.py` 提供 `app`/`client`（session 级 TestClient）/`db_session` | 复用 |
| 已有防假测试 | `unit/test_content_generate_no_fake.py`、`unit/test_seo_dashboard_empty.py`、`unit/test_team_collaboration_disabled.py`、`unit/test_quota_engine_gap010.py` | 纳入 smoke 集 |
| 前端 | `package.json`：`test`（vitest run）、`typecheck`（vue-tsc）、`test:e2e`（playwright）；`src/views/GEO/__tests__/`、`stores/*.spec.ts` | 复用；⚠️ 实施前确认 `playwright.config.*` 位置与 `testDir` |
| 仓库根 | `tests/`、`TEST_REPORT_2026-09-19.md`、`PROJECT_FLOWCHART_AND_TEST_PLAN.md` | 参考，不改 |

### 8.3 用户流程（工程师/QA）

1. `./start.sh` 起前后端（8455/8488）。
2. `scripts/smoke.sh`：依次 `cd backend && pytest -m smoke -q` → `cd frontend && npm run typecheck && npm run test` →（可选 `E2E=1`）`npm run test:e2e -- --grep @smoke`。
3. 打开 `docs/testing/smoke-checklist.md` 对人工项逐条勾选，复制为 `docs/testing/smoke-runs/YYYY-MM-DD.md` 记录结果（含 commit sha）。
4. PR 描述粘贴 smoke 结果摘要。

### 8.4 UI 设计

无产品 UI。E2E 通过 `data-testid` 定位，新增组件（F1–F6）需在关键元素加 `data-testid`：`eeat-analyze-btn`、`eeat-dimension-card`、`brief-save-btn`、`post-generate-checklist`、`schema-generate-btn`、`schema-output`、`citability-compare-card`、`quota-exceeded-dialog`。

### 8.5 冒烟清单（`docs/testing/smoke-checklist.md` 内容）

| # | 场景 | 期望 | 自动化 |
|---|------|------|--------|
| S1 | 健康 | `GET /api/health` 200；前端可登录 | pytest |
| S2 | Citability 正文 | `/geo/citability` 正文模式五维 + 建议 | pytest + e2e |
| S2b | Citability URL | JSON body 调用不 422（B7） | pytest（mock 抓取） |
| S3 | 双分不混 | `/geo/analyze` 文案与 Citability 区分 | 人工 |
| S4 | 网站审计 | start→report；critical 优先 + fix_categories | 人工（已有单测） |
| S5 | 技术 SEO | 单 URL 有结果或明确失败 | 人工 |
| S6 | GEO site audit | 建议有 evidence 或显式标记通用项 | 人工 |
| S7 | 问题地图 | 可扩展出问题或明确空态；无 TypeError（B2） | vitest + e2e |
| S7b | Brief | 保存/编辑/导出/转生成 | pytest + 人工 |
| S8 | E-E-A-T | dashboard 无样例分；`/geo/eeat` 真检测 | pytest（防假）+ e2e |
| S9 | Schema | `/geo/schema/generate` 输出可 `json.loads`，script 标签合法 | pytest + e2e |
| S10 | 生成后清单 | 生成成功后页面可见清单 | vitest + 人工（需 AI Key） |
| S11 | 引用监测 | 响应含 `methodology`/`source_type`/`claim_level`；无「官方引用」措辞 | pytest（mock 网络） |
| S12 | GEOChat | 真 `/chat/message`；断网报错 | 人工 |
| S13 | 发布平台 | 仅 wechat/weibo/xiaohongshu/toutiao；无知乎发布 | pytest |
| S14 | Billing 未配置 | 稳定错误/引导 | 人工 |
| S15 | Admin | 非管理员 403 | pytest（已有 `test_admin_auth.py`） |
| S16 | 配额 | 挂闸清单全部可 429 `QUOTA_EXCEEDED`；用户隔离 | pytest |
| S17 | 协作 | 503 `FEATURE_NOT_AVAILABLE` | pytest（已有） |
| S18 | Realtime | `delivery_mode == "snapshot_polling"` | pytest |
| S19 | Citability 复测 | 同 URL 二次评分出现 Δ | pytest |
| S20 | 防假总闸 | `rg` 扫描无 72.5/78.3/65.2/80.1、无 `"Anonymous"` 默认作者、geo_dashboard 无字面量提及数 | pytest（读源文件断言）|

### 8.6 API 设计

无新增 API。

### 8.7 数据模型

无。

### 8.8 后端实现要点

- `backend/pytest.ini` 注册 marker `smoke`（⚠️ 确认已有 markers 段，追加而不覆盖）。
- 新目录 `backend/tests/smoke/`：
  - `conftest.py`：`auth_override` fixture（`app.dependency_overrides[get_current_user] = lambda: {"id": <测试用户>, "username": "smoke", "email": "smoke@example.com", "role": "user", "permissions": ["read","write"]}`），测试用户在 fixture 中创建并清理；`QUOTA_LIMITS_JSON` 放宽；`reset_quota_engine_for_tests()`。
  - `test_smoke_core.py`：S1、S2、S2b、S8、S9、S11、S13、S16、S17、S18、S19、S20，全部 `@pytest.mark.smoke`，**禁止真实外网**（`monkeypatch` 抓取/检索函数）。
- 已有防假单测加 `@pytest.mark.smoke` 或在 smoke 目录 import 复用。

### 8.9 前端实现要点

- `frontend/e2e/smoke.spec.ts`（目录以 playwright 配置为准）：测试名带 `@smoke`：
  1. 登录（凭据来自环境变量 `E2E_USERNAME` / `E2E_PASSWORD`，**不写入仓库**；缺失则 `test.skip`）
  2. Citability 正文模式出分
  3. E-E-A-T 清单检测 + 保存
  4. Schema 生成 FAQPage + 输出区可见 `application/ld+json`
  5. 问题地图 Tab 可见且点击「发现问题」无控制台错误（`page.on('pageerror')` 断言为空）
- `scripts/smoke.sh`：`set -euo pipefail`；逐段打印 PASS/FAIL；不读取 `.env` 内容（只依赖进程环境）。

### 8.10 权限与配额

E2E 用专用测试账号；在 free 档下运行时注意配额（smoke 前 `QUOTA_LIMITS_JSON` 放宽或测试账号挂 pro 组织）。

### 8.11 测试

本 Feature 即测试；自测：故意把 `geo_dashboard` 改回 72.5 → S20 失败（本地验证后还原，不提交）。

### 8.12 验收标准

- [ ] `docs/testing/smoke-checklist.md` 存在且覆盖 S1–S20
- [ ] `pytest -m smoke` 在无外网、无 Redis、无 AI Key 条件下全绿
- [ ] `npm run test:e2e -- --grep @smoke` 在本地起服务 + 提供测试凭据时全绿；无凭据时 skip 而非失败
- [ ] `scripts/smoke.sh` 一键跑通并输出汇总
- [ ] 首次运行结果记录于 `docs/testing/smoke-runs/<日期>.md`，未勾项如实列出

### 8.13 Out of scope

- CI 流水线接入（可后续把 `scripts/smoke.sh` 放进 CI）
- 视觉回归 / 性能压测
- 需要真实 AI Key、Stripe、Jina 的端到端

### 8.14 依赖与顺序

最后做；依赖 F1–F6 的 `data-testid` 与端点。

### 8.15 风险

| 风险 | 缓解 |
|------|------|
| E2E 不稳定 | 只 4–5 条主路径；网络请求可 `page.route` mock 外部依赖 |
| smoke 与现有测试重复 | 复用而非复制；smoke 目录只放跨 Feature 的「总闸」断言 |

---

## 9. 实施顺序与里程碑

### 9.1 顺序（一 Feature 一分支一 PR）

| 顺序 | 分支 | 主要改动面 | 迁移 | 预估复杂度* |
|------|------|------------|------|-------------|
| 1 | `feat/f1-eeat-checklist` | 后端 geo_eeat + service + geo_dashboard 去假；前端 EEATChecklist + Dashboard 空态 + handoff util | `add_geo_eeat_checklists_v1` | 中 |
| 2 | `feat/f2-geo-brief` | seo.ts expand 修复；geo_briefs 全栈；AIGenerationTab seed | `add_geo_briefs_v1` | 中 |
| 3 | `feat/f3-post-generate-checklist` | 纯前端：组件改造 + 嵌入 + 预填消费 | 无 | 小 |
| 4 | `feat/f4-schema-generator` | geo_schema 修复 + validate/extract；生成器组件与页 | 无 | 中 |
| 5 | `feat/f5-citability-history` | geo_score 改造 + runs 表 + 对比 UI；修 B7/B8 | `add_geo_citability_runs_v1` | 中 |
| 6 | `feat/f6-quota-gate` | quota 中间件重写 + 挂闸 + 错误处理器 + 前端超额引导 | 无 | 中-大（面广） |
| 7 | `feat/f7-smoke-e2e` | 测试与文档 | 无 | 小 |

\* 复杂度为相对工作量描述，不是工时承诺。

### 9.2 里程碑

- **M1 去假与选题闭环**：F1 + F2 合入 → S7/S8 通过；GEO Dashboard 无样例数字。
- **M2 生成后闭环**：F3 + F4 合入 → S9/S10 通过；Citability Schema CTA 可用。
- **M3 可衡量与可计费**：F5 + F6 合入 → S2b/S16/S19 通过。
- **M4 质量门**：F7 合入 → `scripts/smoke.sh` 全绿，首份 smoke-run 记录。

### 9.3 依赖图

```
F1 ──┬──▶ F3 ──▶ (F4 补按钮)
     │           ▲
F2 ──┼──▶ F4 ────┘
     │
F5 ──┤
     └──▶ F6（挂 F1/F5 新端点）──▶ F7
```

### 9.4 迁移链（按合入顺序）

`add_share_audit_tables_v1` → `add_geo_eeat_checklists_v1` → `add_geo_briefs_v1` → `add_geo_citability_runs_v1`。若顺序变化，按实际合入顺序调整 `down_revision`，保持单 head（`alembic heads` 只输出一行）。

---

## 10. 全局约束

### 10.1 产品与诚信

1. **不发明指标**：UI、文档、PR 中不得出现未观测的 DAU、转化率、「引用率提升 x%」「预计流量」。分数只陈述「规则检测结果」。
2. **不做假引用监测**：引用观察保持 Jina/通用检索启发式；`supports_citation_check` 维持 false；不得出现「ChatGPT/Claude 官方引用」字样。
3. **知乎 = 采集 only**：发布平台仅 wechat / weibo / xiaohongshu / toutiao；任何新下拉/校验不得包含知乎发布。
4. **不恢复 demo 数据**：无真实数据 → 空态 + CTA；不得为「页面好看」填样例。
5. **双分不混**：Citability（`/geo/citability`，`/api/v1/geo-score`）≠ GEO 内容分析（`/geo/analyze`，`/api/v1/geo/analyze`）≠ E-E-A-T（`/geo/eeat`）；文案各自说明。
6. **协作 / Realtime / Open API 状态不变**（503 / snapshot_polling / 实验标）。

### 10.2 工程

1. 不读取、不打印、不提交 `.env`；只参考 `.env.example`；新增配置项（如 `QUOTA_LIMITS_JSON`）同步写入 `.env.example` 注释。
2. 不做与 Feature 无关的重构 / 格式化大改；每个 PR 只含本 Feature 改动。
3. 新前端 HTTP 一律经 `frontend/src/api/client.ts` 的 `service` / `aiService`；不新增裸 `axios` 调用。
4. 新后端路由：router 内完整 prefix `/api/v1/...`；`Depends(get_current_user)`；行级 `user_id` 隔离；非本人资源返回 404。
5. JSON 字段在 SQLite/PG 双兼容：用 `Text` 存 JSON 字符串（沿用仓库习惯），读写集中在 service 层。
6. 颜色用 CSS 变量（仓库已完成颜色变量化 `39a49320`）。
7. 每个 PR：`cd backend && pytest -q`（至少相关目录 + smoke）、`cd frontend && npm run typecheck && npm run test` 通过；新增迁移需 upgrade/downgrade 可执行。
8. 不 push 到 `develop` 直接合并；PR 描述引用 `AG-OPT-00X` + 本文 Feature ID + 验收勾选。

### 10.3 共享前端工具：handoff（F1 引入，F3/F4/F5 复用）

`frontend/src/utils/handoff.ts`：
```ts
export interface HandoffPayload { content: string; title?: string; url?: string; source: string; contentId?: string | number }
export function putHandoff(p: HandoffPayload): string   // sessionStorage `handoff:<uuid>`，≤ 200KB，TTL 30min
export function takeHandoff(key: string): HandoffPayload | null // 读后即删；过期返回 null
```
理由：正文不能放 URL query（长度/隐私），也不值得为跨页一次性传参新建 Pinia store；与 `workflowStore.consumeTopicDraftSeed` 的「一次性消费」语义一致。

---

## 附录 A · 相关文件索引

### A.1 后端（现有）

| 文件 | 相关 Feature | 要点 |
|------|--------------|------|
| `backend/main.py` | 全部 | `include_router` 注册区（约 636-760 行）；异常处理器（约 342-560 行） |
| `backend/middleware/auth_middleware.py` | 全部 | `get_current_user` 返回结构 |
| `backend/middleware/quota_middleware.py` | F6 | `QuotaFeature`、`require_quota`（待重写）、`check_quota` |
| `backend/services/quota_engine.py` | F6 | `QuotaEngine`、`PLAN_LIMITS`、`get_quota_engine`、`reset_quota_engine_for_tests` |
| `backend/core/exceptions.py` | F6 | `AppException`、`QuotaExceededError(QUOTA_EXCEEDED, 429)` |
| `backend/routers/billing.py` | F6 | `_resolve_org_id`（抽取到 org_context） |
| `backend/services/seo_quota.py`、`backend/services/geo_quota_service.py` | F6 | 并存配额，本期不动 |
| `backend/routers/geo_dashboard.py` | F1 | 全部写死，去假 |
| `backend/routers/geo_schema.py` | F4 | 修 B6 |
| `backend/routers/geo_score.py` | F5/F6 | 缓存、内联配额、analyze/text |
| `backend/routers/keyword_research.py` | F2/F6 | `POST /api/v1/keywords/expand` |
| `backend/services/keyword_research_service.py` | F2 | 模板扩展，`categories.question` |
| `backend/routers/seo_keywords.py` | F2 | `/api/v1/seo/keywords/*`，SavedKeyword 用法参考 |
| `backend/routers/geo_promotion_questions.py`、`backend/models/geo_trusted_models.py` | F2（Out of scope 关联） | 问题集 |
| `backend/routers/ai_generation.py` | F2/F6 | `generate-content`，`additional_requirements` |
| `backend/routers/geo.py` | F1/F6 | `/geo/optimize/{local,ai}` enhancement；`/geo/brand/mentions` |
| `backend/routers/website_audit.py`、`backend/services/website_audit_service.py` | F4/F6 | fix_categories deep_link；审计启动 |
| `backend/routers/citation_tracker.py`、`seo_chat.py`、`technical_seo.py` | F6 | 挂闸 |
| `backend/models/db_models.py` | F1/F2/F5 | 新模型放此 |
| `backend/alembic/versions/2026_09_18_add_share_audit_tables.py` | F1 | 当前链尾 |
| `backend/tests/conftest.py`、`backend/tests/unit/test_quota_engine_gap010.py`、`test_seo_dashboard_empty.py`、`test_team_collaboration_disabled.py`、`tests/migrations/test_brand_profile_migration.py` | 全部 | 测试范式 |

### A.2 SDK

| 文件 | Feature | 复用 |
|------|---------|------|
| `autograph-content-sdk/autograph_content_sdk/analyzers/eeat_analyzer.py` | F1 | `EEATAnalyzer.analyze`、`get_eeat_analyzer`、`MIN_SCORE_THRESHOLD` |
| `.../analyzers/schema_generator.py` | F4 | `generate_*_schema`、`to_jsonld_string`、`to_script_tag`、`validate_schema` |
| `.../analyzers/geo_citability.py` | F5 | `GEOCitabilityScorer.score` |

### A.3 前端（现有）

| 文件 | Feature | 要点 |
|------|---------|------|
| `frontend/src/api/client.ts` | 全部/F6 | `service`/`aiService`、拦截器 |
| `frontend/src/utils/error-handler.ts` | F6 | 错误码文案表 |
| `frontend/src/router/index.ts` | F1/F2/F4 | 新路由 |
| `frontend/src/stores/workflow.ts` | F2 | `TopicDraftSeed`、`setTopicDraftSeed`/`consumeTopicDraftSeed` |
| `frontend/src/api/modules/geoDashboard.ts`、`views/GEO/Dashboard/index.vue` | F1 | 去假 |
| `frontend/src/views/GEO/GEOOptimize.vue` | F1/F3/F4 | eeat 卡、query 处理 |
| `frontend/src/api/modules/seo.ts`、`views/SEO/Keywords.vue` | F2 | B2 修复 |
| `frontend/src/api/modules/keywordResearch.ts` | F2 | 旧裸 axios，标 deprecated |
| `frontend/src/views/CreationCenter/components/AIGenerationTab.vue` | F2/F3 | seed、canGenerate、结果区嵌入 |
| `frontend/src/components/PostGenerateChecklist.vue` | F3 | 改造 |
| `frontend/src/views/GEO/GeoCitability.vue`、`api/modules/seoGrowth.ts` | F3/F4/F5 | 预填、Schema CTA、复测 |
| `frontend/src/api/modules/geo.ts` | 参考 | 裸 axios 模块（不扩展） |

### A.4 新增文件汇总

| 文件 | Feature |
|------|---------|
| `backend/routers/geo_eeat.py`、`backend/services/eeat_checklist_service.py`、`alembic/versions/2026_09_30_add_geo_eeat_checklists.py` | F1 |
| `frontend/src/views/GEO/EEATChecklist.vue`、`views/GEO/components/EEATDimensionCard.vue`、`EEATItemList.vue`、`api/modules/geoEeat.ts`、`utils/handoff.ts` | F1 |
| `backend/routers/geo_briefs.py`、`backend/services/geo_brief_service.py`、`alembic/versions/2026_09_30_add_geo_briefs.py` | F2 |
| `frontend/src/views/SEO/Briefs.vue`、`views/SEO/components/BriefEditorDrawer.vue`、`api/modules/geoBriefs.ts` | F2 |
| `frontend/src/composables/usePostGenerateSignals.ts` | F3 |
| `frontend/src/components/SchemaGeneratorForm.vue`、`SchemaGeneratorDrawer.vue`、`views/GEO/SchemaGenerator.vue`、`api/modules/geoSchema.ts` | F4 |
| `backend/services/citability_history_service.py`、`alembic/versions/2026_09_30_add_geo_citability_runs.py`、`frontend/src/views/GEO/components/CitabilityCompareCard.vue`、`CitabilityHistoryDrawer.vue` | F5 |
| `backend/services/org_context.py`、`backend/routers/quota.py`、`frontend/src/utils/quota.ts`、`api/modules/quota.ts`、（可选）`components/QuotaBadge.vue` | F6 |
| `docs/testing/smoke-checklist.md`、`docs/testing/smoke-runs/`、`backend/tests/smoke/*`、`frontend/e2e/smoke.spec.ts`、`scripts/smoke.sh` | F7 |

---

## 附录 B · 修订记录

| 日期 | 说明 |
|------|------|
| 2026-09-29 | 初版：基于 `develop@06d3ad29` 代码实证，设计 F1–F7；新发现 B1–B10 缺陷并归入对应 Feature |

**文档结束。** 实施以本文件 + `docs/design/product-optimization-plan.md` + 代码为准；与代码冲突时以代码为准并回写本文件。
