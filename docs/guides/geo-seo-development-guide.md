# GEO/SEO 增强与 GEO 推广开发手册

> 详细设计：[GEO/SEO 增强与 GEO 推广详细设计](../architecture/geo-seo-detailed-design.md)  
> 任务规划：[GEO/SEO 增强与 GEO 推广任务规划](../GEO_SEO_PROMOTION_PLAN.md)

## 1. 开发原则

- 严格按 Wave 0 -> Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 执行。
- 每个行为变更先写失败测试，再做最小实现，再验证真实 API/UI。
- 不重写现有 GEOOptimizer；通过适配器编排。
- 不伪造平台数据；无证据时返回“无可验证数据”。
- 新后端模块使用主 ORM Base、`/api/v1`、`BaseResponse`、`current_user["id"]`。
- 新前端模块只使用统一 API 客户端，不新增直接 axios 调用。

## 2. 环境准备

### 2.1 后端

```bash
cd /Volumes/software/new-code/autograph.ai/backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic current
pytest --collect-only -q
```

### 2.2 SDK

```bash
cd /Volumes/software/new-code/autograph.ai/autograph-content-sdk
pytest --collect-only -q
```

### 2.3 前端

```bash
cd /Volumes/software/new-code/autograph.ai/frontend
npm ci
npm run build
```

前端全仓 `vue-tsc` 存在历史错误。开发时保存基线输出，只接受“新文件和改动文件无新增错误”；生产构建仍必须成功。

当前仓库尚未配置 Vitest 和 `npm run test`。该命令只在完成 W0-3 的依赖、配置、setup、脚本、lockfile 与 CI 修改后才可执行。

## 3. 目标目录

```text
backend/
├── models/db_models.py
├── models/geo_promotion_schemas.py
├── repositories/geo_campaign_repository.py
├── repositories/geo_publication_repository.py
├── repositories/geo_observation_repository.py
├── services/geo_promotion/
│   ├── campaign_service.py
│   ├── optimization_service.py
│   ├── publication_service.py
│   ├── discovery_service.py
│   ├── observation_service.py
│   └── metrics_service.py
├── routers/geo_promotion.py
├── routers/public_content.py
├── templates/public_content/
└── tests/
    ├── api/
    ├── services/
    └── integration/

frontend/src/
├── api/modules/geoPromotion.ts
├── stores/geoPromotion.ts
└── views/GEO/
    ├── PromotionWorkflow.vue
    ├── __tests__/
    └── components/promotion/
```

实际实现前用 Codegraph 再确认当前符号和调用链；若已有同职责文件，优先扩展，不创建重复模块。

## 4. Wave 0：可信基线

### 4.1 GEO API 契约

1. 在后端 Pydantic schema 固定分析与优化响应。
2. 在 `frontend/src/api/modules/geo.ts` 删除重复 DTO，使用同一字段定义。
3. 将直接 axios 调用迁移到主 API client。
4. 修复主 API client 的拦截器挂载：成功解析 `BaseResponse`；错误统一解析 `success/message/data/error_code/request_id`，保留 HTTP status；401 触发现有退出流程。

RED：`backend/tests/api/test_geo_contract.py::test_geo_contract_matches_frontend_dto`。  
GREEN：返回 `score`、字典型 `platform_scores`、`enhancement`，前端无字段猜测。

### 4.2 数据可信度

1. 删除 AI 搜索模拟中的随机票数和固定名次。
2. Jina 检查结果统一输出 `source_type=generic_web_search`、`verification_status=observed`。
3. API 增加 `methodology`，UI 同步改文案。

RED：`backend/tests/services/test_citation_tracker.py::test_generic_search_never_claims_platform_verified_citation`。  
真实验证：运行一次扫描，UI 只能显示“通用网页搜索观察、未验证”。

### 4.3 CI 与路由

- 删除 `backend/main.py` 重复 router 注册。
- CI 纳入 SDK GEO 测试。
- 在 `frontend/package.json` 增加开发依赖 `vitest`、`@vue/test-utils`、`@testing-library/vue`、`jsdom`，新增 `vitest.config.ts` 和 `src/test/setup.ts`。
- 增加脚本 `"test": "vitest run"`、`"test:watch": "vitest"`；文档中列出的前端测试文件均为本次需要先创建并跑 RED 的新测试。
- 修改 `.github/workflows/ci.yml` 的 frontend job，在 `npm ci` 后执行 `npm run test`，测试失败阻断 CI；保留现有 build 门禁和历史 `vue-tsc` 基线策略。
- 不修改历史 `lint --fix` 作为只读门禁。

完成条件：同一路由只挂载一次；后端/SDK 新测试和前端测试命令均执行。

## 5. Wave 1：第一方发布与发现

### 5.1 TDD 顺序

先创建：

```text
backend/tests/integration/test_geo_promotion.py
  test_publish_approved_asset_updates_sitemap_and_queues_indexnow
  test_publish_rejects_unapproved_or_unsafe_content
backend/tests/services/test_discovery_submission.py
  test_indexnow_submission_is_idempotent_and_retryable
```

先运行并确认失败原因是能力缺失，不是导入或语法错误。

### 5.2 模型与迁移

1. 在主 `db_models.py` 增加 Campaign、Asset、AssetVersion、Publication、DiscoverySubmission、Observation、AuditLog。
2. 新建迁移，`down_revision` 指向执行时实际 head。
3. 人工检查 PostgreSQL/SQLite 类型兼容、索引、唯一约束和 downgrade。

```bash
cd backend
alembic heads
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

PASS：升级、降级、再升级均成功，表和唯一约束符合详细设计。

### 5.3 服务端 HTML

1. 只接受审批版本 ID。
2. 生成 canonical、可见正文、作者、日期、JSON-LD 和 hreflang。
3. 清洗 HTML 后再渲染；Schema 只取渲染模型中的可见字段。
4. 保存 rendered HTML hash 和 publication 状态。

手工验证：

```bash
curl -i http://localhost:8888/public/content/zh-CN/<slug>
curl -s http://localhost:8888/public/content/zh-CN/<slug> > /tmp/geo-page.html
```

PASS：`200`；禁用 JS 仍有正文；canonical、JSON-LD、可见作者一致；不存在 script 和事件属性。

### 5.4 sitemap、robots、IndexNow

```bash
curl -i http://localhost:8888/sitemap.xml
curl -i http://localhost:8888/robots.txt
```

PASS：公开且无需认证；sitemap 只有已发布 canonical；`lastmod` 等于真实 `modified_at`；robots 独立列出搜索和训练爬虫并引用 sitemap。

爬虫策略实现 `GET/PUT /api/v1/geo-promotion/crawler-policy`：普通登录用户只读，现有管理员角色可写；DTO 覆盖 Googlebot、Google-Extended、OAI-SearchBot、GPTBot、Bingbot。修改后再次请求 `robots.txt` 必须反映持久化配置，审计日志记录操作者但不记录认证信息。

IndexNow 开发使用 mock server，不向生产服务发送测试数据。连续两次同 key 请求必须返回同 submission ID；模拟 `429/5xx` 后最多重试 3 次，公开页面始终可访问。

Publication 不持久化 `discovery_status`。前端通过 `GET /api/v1/geo-promotion/publications/{id}/discovery-submissions` 展示各渠道状态；“已提交”漏斗只统计至少一条 `acknowledged` 的 publication。

## 6. Wave 2：推广活动闭环

### 6.1 后端

- 实现 CampaignService 状态机；所有 repository 方法要求 `user_id`。
- OptimizationService 只适配现有 GEOOptimizer，保存不可变版本和调用成本。
- 审批锁定版本；PublicationService 只发布已审批版本。
- 每个写操作写业务审计，同时发送脱敏分析事件。

关键测试：

```bash
pytest backend/tests/services/test_geo_campaign_service.py::test_campaign_state_machine_and_asset_locking -v
pytest backend/tests/integration/test_geo_asset_approval.py::test_approved_version_is_immutable_and_published_exactly -v
pytest backend/tests/integration/test_geo_campaign_audit_quota.py::test_each_write_is_audited_and_ai_quota_is_atomic -v
```

### 6.2 前端

1. 新建 `geoPromotion.ts` API 模块和 `geoPromotion.ts` Store。
2. 注册 `/geo/promotion` 并更新 Sidebar 菜单、激活逻辑。
3. 向导按六步拆分组件；步骤状态从服务端详情恢复。
4. 表单使用 `FormRules`；服务端错误保留请求 ID。

浏览器 QA：登录 -> 创建活动 -> 导入 -> 分析 -> 优化 -> 审批 -> 发布 -> 提交 -> 刷新 -> 恢复步骤。桌面 1440x900、平板 1024x768、手机 390x844 均验证；控制台不得有 error。

## 7. Wave 3：观察与指标

### 7.1 历史引用迁移

- 将旧记录回填为 `generic_web_search/observed`。
- 原平台名称进入 legacy metadata，不进入已验证统计。
- 迁移前后分别记录总数、observed 数和 verified 数。

### 7.2 数据导入

CSV 使用流式解析并计算文件 SHA-256 作为幂等键。固定 fixture 和验收字段见总规划第 12.2 节。

```bash
curl -F file=@backend/tests/fixtures/webmaster/google_search_console.csv \
  -F source=google_search_console \
  http://localhost:8888/api/v1/geo-promotion/imports/webmaster

curl -F file=@backend/tests/fixtures/crawler/access.log \
  http://localhost:8888/api/v1/geo-promotion/imports/crawler-logs
```

PASS：重复导入不增加记录；OAI-SearchBot 与 GPTBot 分组独立；未验证 IP 明确标注；普通搜索数据不显示为 AI 引用。

### 7.3 指标

指标必须由状态查询聚合，不依赖前端相加。“提交”只统计 `acknowledged`；测试固定数据应得到 `3/2/1/1/2/1`（资产/发布/已确认提交/抓取/观察/验证）。

## 8. Wave 4：增强项

- 国际化：只有真实翻译才生成双向 hreflang。
- 作者/组织：只渲染用户确认的信息，Schema 与可见内容逐字段一致。
- `llms.txt`：后端和前端开关都开启才显示入口，但后端是最终权限源；关闭返回 `404`。
- 管理后台：补齐真实静态资产；认证页面 `noindex`；不把管理 SPA 作为公开内容站点。

对应测试和二元条件见总规划第 12.3 节。

## 9. 安全实现检查表

- [ ] 每个私有 repository 查询包含 `user_id`。
- [ ] 不读取或信任 `X-Tenant-ID`。
- [ ] canonical 来自服务端 `PUBLIC_BASE_URL`。
- [ ] URL 导入拒绝内网、环回、metadata IP 和重定向逃逸。
- [ ] HTML 已白名单清洗。
- [ ] 日志/事件/响应不含正文、Cookie、Token、密钥。
- [ ] 幂等 key 和 request hash 同时验证。
- [ ] slowapi 端点含 `Request` 参数并测试 `429`、`Retry-After`。
- [ ] 外部失败保存真实状态，不改写为成功。

## 10. 配置

后端示例变量：

```dotenv
GEO_PROMOTION_ENABLED=false
PUBLIC_BASE_URL=https://example.com
INDEXNOW_ENABLED=false
INDEXNOW_API_KEY=***
GEO_LLMS_TXT_ENABLED=false
GEO_OPTIMIZE_RATE_LIMIT=10/minute
GEO_IMPORT_RATE_LIMIT=5/minute
```

前端：

```dotenv
VITE_FEATURE_GEO_PROMOTION=false
```

密钥不得写入前端变量、文档真实值、测试快照或日志。

## 11. 统一验证

### 11.1 后端与 SDK

```bash
cd /Volumes/software/new-code/autograph.ai
python -m pytest backend/tests/ -v
python -m pytest autograph-content-sdk/tests/test_geo_optimizer.py autograph-content-sdk/tests/test_geo_enhancement.py -v
```

### 11.2 前端

先确认 W0-3 已完成：`frontend/package.json` 存在 `test` 脚本、Vitest 配置和测试 setup，CI frontend job 已执行 `npm run test`。未满足时先实施 W0-3，不能直接运行或宣称该门禁通过。

```bash
cd /Volumes/software/new-code/autograph.ai/frontend
npm run test
npx vue-tsc --noEmit
npm run build
```

`vue-tsc` 历史错误必须与基线比较；改动文件不得新增错误。构建必须退出码 0。

### 11.3 API 与浏览器

```bash
cd /Volumes/software/new-code/autograph.ai/backend
uvicorn main:app --reload --port 8888
```

```bash
cd /Volumes/software/new-code/autograph.ai/frontend
npm run dev
```

使用 curl 验证公开页面、sitemap、robots、幂等提交；使用 Playwright 验证活动完整流程、刷新恢复、错误状态、响应式、无障碍和控制台。

## 12. QA 清理

- 删除测试活动、资产、发布、提交、导入和观察记录。
- 停止前后端开发进程，确认 5173/8888 无残留监听。
- 删除临时 HTML、CSV、日志和截图目录，保留正式测试 fixture 与 QA 证据目录。
- 清理后测试公开 URL 返回 `404`，测试账号查询无残留资源。

## 13. 完成交付

完成一个 Wave 时必须同时提供：

1. RED 与 GREEN 测试输出。
2. 真实 curl/浏览器证据。
3. 迁移和回滚结果。
4. 改动文件 diagnostics。
5. 全量相关测试与构建结果。
6. QA 资源清理回执。

未满足以上任一项，不得将该 Wave 标记为完成。
