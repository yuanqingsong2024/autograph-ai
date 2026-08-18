# GEO/SEO 增强与 GEO 推广任务规划

> 状态：待执行  
> 技术栈：Vue 3 + TypeScript + Vite / FastAPI + SQLAlchemy + Alembic / Python 内容 SDK  
> 目标：提高客户内容被搜索与生成式搜索系统抓取、理解和引用的机会，并提供可审计的 GEO 推广闭环。

配套文档：

- [详细设计方案](architecture/geo-seo-detailed-design.md)
- [开发手册](guides/geo-seo-development-guide.md)

## 1. 结论与边界

### 1.1 当前结论

仓库已有较强的“分析能力”，包括 GEO 评分、E-E-A-T、Schema 建议、网站审计、技术 SEO、内容优化、发布、引用追踪和 AI 搜索模拟；主要缺口是这些能力尚未形成可信的“公开内容 -> 发现提交 -> 引用观察 -> 效果复盘”闭环。

第一阶段不重写现有分析器。优先解决 API 契约、数据可信度和测试基线，再复用现有 SDK 建立可抓取的第一方内容发布层，最后补齐推广任务和效果追踪。

### 1.2 必须公开的产品承诺边界

- 不承诺 AI 推荐、引用、排名或收录。
- Schema、sitemap、robots、IndexNow 都是发现或理解信号，不是推荐开关。
- `OAI-SearchBot` 控制 ChatGPT Search 发现；`GPTBot` 控制训练，两者必须独立配置。
- `Googlebot` 控制 Google 搜索；`Google-Extended` 控制部分训练/grounding 用途，不控制 Google 搜索收录。
- `llms.txt` 仅作为实验功能，默认关闭，不进入核心 GEO 得分。
- 不使用伪造评论、虚假引用、关键词堆砌、隐形文本、cloaking 或其他操纵方法。
- 不将 Jina 通用网页搜索包装成 ChatGPT、豆包、Copilot 等平台的真实引用结果。

### 1.3 非目标

- 不引入 Next.js 或重写 Vue/Vite 前端。
- 不对无公开接口的 AI 平台虚构“提交”或“引用查询”API。
- 不在第一阶段建设完整 CMS；只提供满足 GEO 发布闭环的第一方内容能力。
- 不将管理后台 SPA 本身当作客户内容公开站点。

## 2. 已确认现状

| 领域 | 已有能力 | 关键缺口 |
|---|---|---|
| GEO 内容优化 | `GEOOptimizer` 已编排 E-E-A-T、Schema、主题、权威性、时效性、语义和多媒体分析 | 建议未进入发布产物；前后端字段可能不一致 |
| Schema | SDK 支持 Article、FAQPage、HowTo、Breadcrumb、Organization | 发布层未注入真实 JSON-LD |
| 技术 SEO | 可检查 metadata、OG、Twitter、JSON-LD、canonical、robots meta、hreflang | 产品自身缺少动态 canonical、hreflang、站点 JSON-LD、发现文件 |
| 站点审计 | 支持同域抓取和批量 GEO 分析 | 结果未转成可执行推广任务 |
| 发布 | 支持第三方平台发布 | 无第一方公开内容 URL、渲染模板和 sitemap 接线 |
| 引用追踪 | 有任务、历史和 Jina 搜索 | 所有平台复用通用搜索，平台标签会造成误导 |
| AI 搜索模拟 | 有本地评分和展示 | 含随机数据，不可表示真实平台曝光或推荐 |
| 分析事件 | 有内部事件服务 | PostHog 外发未接通，前端推广漏斗未埋点 |
| 测试/CI | 后端 pytest、SDK GEO 测试已存在 | GEO 增强测试未进入 CI；前端无正式测试脚本 |
| 站点元数据 | `index.html` 有固定 metadata、OG、Twitter | 引用的部分静态资产缺失；SPA 路由只更新标题 |

## 3. 目标产品流程

1. 用户创建 GEO 推广活动并选择目标市场、语言和“观察渠道”。
2. 导入或创建内容资产，执行 GEO/SEO 审计并形成版本化建议。
3. 用户确认优化稿和可见内容；系统生成与可见内容一致的 JSON-LD。
4. 发布到第一方公开 URL，或继续走已有第三方发布渠道。
5. 自动更新 sitemap 的准确 `lastmod`；按策略执行 IndexNow；输出 crawler policy。
6. 记录发现提交回执、爬虫访问、站长平台导入数据和通用搜索观察。
7. 对引用证据执行人工或可复核的自动验证，再计入“已验证引用”。
8. 仪表盘按内容、活动和渠道展示事实指标，不输出“AI 推荐概率保证”。

## 4. 核心领域模型

优先复用现有用户、发布历史、审计历史和引用任务表；若字段无法承载以下契约，再新增 Alembic 迁移。

### 4.1 `GEOCampaign`

- 字段：`id`、`user_id`、`name`、`status`、`locale`、`target_markets`、`settings`、`created_at`、`updated_at`；`user_id` 外键来自认证用户，是所有 GEO Promotion 私有资源和 repository 查询的唯一隔离键。
- 状态：`draft -> active <-> paused -> completed`；`completed` 不可恢复。
- `settings`：自动优化、自动第一方发布、IndexNow 开关、实验功能开关。

### 4.2 `GEOContentAsset` 与 `GEOAssetVersion`

- `GEOContentAsset` 保存逻辑身份：`id`、`campaign_id`、`user_id`、`title`、`status`、`current_version_id`、时间戳。
- `GEOAssetVersion` 保存不可变内容：`asset_id`、`version`、`content_hash`、`source_content`、`optimized_content`、`schema_type`、`structured_data`、`scores`、`approval_status`、审批人与审批时间、模型/提示词版本/成本、创建人与时间。
- 资产状态：`raw -> analyzed -> optimized -> approved -> published -> tracking`；该状态是资产当前业务阶段，版本的 `approval_status` 才是审批和发布的事实源。
- 每次分析或优化创建新版本；审批后版本禁止修改；审批和发布 API 只接受不可变 `asset_version_id`。

### 4.3 `GEOPublication`

- 字段：`id`、`asset_version_id`、`surface_type`、`canonical_url`、`slug`、`locale`、`published_at`、`modified_at`。
- `surface_type`：`first_party` 或现有第三方渠道枚举。
- 第一方内容必须输出 SSR/静态 HTML，关键正文不可只依赖浏览器端请求后渲染。

### 4.4 `DiscoverySubmission`

- 字段：`id`、`user_id`、`publication_id`、`channel`、`idempotency_key`、`request_hash`、`status`、`attempt_count`、`next_attempt_at`、`response_code`、`response_excerpt`、时间戳。
- 渠道仅包含真实可执行方式：`indexnow`、`sitemap`、`manual_google_search_console`、`manual_bing_webmaster`。
- 状态：`queued -> sending -> acknowledged`；失败进入 `failed`，指数退避最多 3 次。
- 唯一约束：`(user_id, idempotency_key)`。

### 4.5 `CitationObservation`

- 字段：`id`、`user_id`、`asset_id`、`source_type`、`reported_platform`、`query`、`citation_url`、`evidence`、`methodology`、`observed_at`、`verification_status`、`verified_by`、`verified_at`、`verification_reason`。
- `source_type`：`generic_web_search`、`manual_platform_check`、`webmaster_import`、`crawler_log`。
- `verification_status`：`observed -> verified | rejected`；“未验证”只是 `observed` 的中文展示标签。
- 只有 `verified` 数据进入“已验证引用”；通用搜索不能自动声明具体 AI 平台。

## 5. API 契约

所有私有写接口沿用现有 JWT/用户隔离机制，统一使用 `/api/v1/geo-promotion`；不得新增可由客户端伪造的 `X-Tenant-ID` 信任边界。旧 `/api/*` 兼容跳转不作为新客户端契约。

| 方法 | 路径 | 用途 |
|---|---|---|
| `POST` | `/api/v1/geo-promotion/campaigns` | 创建活动 |
| `GET/PATCH` | `/api/v1/geo-promotion/campaigns/{id}` | 查询或更新活动 |
| `POST` | `/api/v1/geo-promotion/campaigns/{id}/activate|pause|complete` | 执行合法状态迁移 |
| `POST` | `/api/v1/geo-promotion/campaigns/{id}/assets` | 导入内容资产 |
| `POST` | `/api/v1/geo-promotion/assets/{id}/analyze` | 调用现有 GEO/SEO 分析器 |
| `POST` | `/api/v1/geo-promotion/assets/{id}/optimize` | 创建本地或 AI 优化版本 |
| `POST` | `/api/v1/geo-promotion/asset-versions/{id}/approve` | 锁定不可变待发布版本 |
| `POST` | `/api/v1/geo-promotion/asset-versions/{id}/publish` | 发布指定审批版本 |
| `POST` | `/api/v1/geo-promotion/publications/{id}/discover` | IndexNow 或记录人工提交 |
| `GET` | `/api/v1/geo-promotion/discovery-submissions/{id}` | 查询单次发现提交状态 |
| `GET` | `/api/v1/geo-promotion/publications/{id}/discovery-submissions` | 查询发布内容的全部渠道提交 |
| `GET` | `/api/v1/geo-promotion/campaigns/{id}/observations` | 获取事实型观察数据 |
| `POST` | `/api/v1/geo-promotion/observations/{id}/verify|reject` | 核验引用证据 |
| `POST` | `/api/v1/geo-promotion/imports/webmaster` | 导入站长平台数据 |
| `POST` | `/api/v1/geo-promotion/imports/crawler-logs` | 导入爬虫访问日志 |
| `GET` | `/api/v1/geo-promotion/campaigns/{id}/metrics` | 获取事实型推广漏斗 |
| `GET/PUT` | `/api/v1/geo-promotion/crawler-policy` | 管理爬虫策略 |
| `GET` | `/public/content/{locale}/{slug}` | 第一方公开内容，不要求登录 |
| `GET` | `/sitemap.xml`、`/robots.txt` | 公开发现文件 |

错误语义：校验失败 `422`，未认证 `401`，越权 `403`，不存在 `404`，非法状态迁移或幂等冲突 `409`，限流 `429`，外部服务暂不可用 `503`。错误日志包含请求 ID 和资源 ID，不包含正文、Token 或密钥。

上述私有端点均要求 JWT，并返回 `BaseResponse`。活动详情返回资产、当前版本、审批版本、发布状态和各渠道 submission 摘要，供前端刷新恢复；submission 查询返回 `status/attempt_count/next_attempt_at/response_code/last_error`；导入返回 import ID 与 `deduplicated`；metrics 返回各漏斗计数、来源和统计窗口。

## 6. 执行波次

### Wave 0：可信基线与契约修复（阻塞后续全部波次）

#### W0-1 修复前后端 GEO 契约

- 修改：`frontend/src/api/modules/geo.ts`、`backend/routers/geo.py` 及对应 schema。
- 动作：统一 `platform`、`score`、字典型 `platform_scores` 等字段；使用显式 DTO 映射，避免组件自行猜字段。
- 验收：契约测试覆盖分析、优化、失败响应；现有 GEOOptimize 页面不出现 `undefined` 字段。

#### W0-2 修正误导性数据标签

- 修改：`backend/services/ai_search_simulator_service.py`、`backend/services/citation_tracker_service.py`、对应路由与前端文案。
- 动作：删除随机票数/固定名次；将 Jina 结果标记为“通用网页搜索观察”；具体 AI 平台仅支持人工验证或真实导入证据。
- 验收：API 响应带 `methodology`、`source_type`、`confidence`；没有数据时返回“无可验证数据”，不生成随机值。

#### W0-3 清理路由与测试基线

- 修改：`backend/main.py`、`.github/workflows/ci.yml`、`frontend/package.json`，按项目已有目录放置测试配置。
- 动作：删除重复 router 注册；将 SDK GEO 增强测试纳入 CI；建立 Vitest + Vue Testing Library 的最小前端测试入口；保持历史类型债务不扩大。
- 验收：同一路由仅注册一次；CI 明确运行 GEO 后端/SDK测试和新增前端测试。
- 当前状态：以上均为 W0-3 待实施内容；在 W0-3 完成前，仓库没有可执行的 `npm run test`，不得声称前端测试门禁已生效。

### Wave 1：第一方可抓取内容与发现能力（首个可交付 MVP）

#### W1-1 第一方公开内容模型和迁移

- 修改：复用或扩展现有发布模型；新增必要 Alembic migration、repository 和 service。
- 动作：支持版本化内容、slug、locale、canonical、发布时间、准确修改时间、发布状态；所有查询按现有用户边界过滤。
- 验收：同一用户 slug 唯一；未发布内容不可公开；发布后 URL 稳定；更新正文会更新 `modified_at`。

#### W1-2 服务端 HTML 发布

- 修改：扩展 `backend/routers/publishing.py`，新增公开内容 route 和渲染 service/template。
- 动作：复用 SDK 输出；渲染正文、title、description、canonical、OG/Twitter、作者/组织、发布日期、JSON-LD、hreflang。
- 约束：JSON-LD 必须来自页面可见内容；用户 HTML 必须经过现有或新增白名单清洗。
- 验收：关闭 JavaScript 后仍可读取正文和关键 metadata；非法脚本不能进入页面。

#### W1-3 动态 sitemap 与 robots

- 修改：新增 FastAPI 公开路由/service；静态前端只保留管理后台站点基础 metadata。
- 动作：sitemap 仅列已发布 canonical URL，输出准确 `lastmod` 和语言 alternate；robots 引用 sitemap，并独立管理 Googlebot、Google-Extended、OAI-SearchBot、GPTBot、Bingbot。
- 默认：允许 Googlebot、Bingbot、OAI-SearchBot；训练爬虫遵从管理员明确选择，不替用户默认授权。
- 验收：XML/robots 可公开访问，无认证；取消发布后 URL 从 sitemap 移除。

#### W1-4 IndexNow 提交

- 修改：新增 discovery service、配置项、持久化回执；密钥仅从环境变量/密钥管理读取。
- 动作：发布和更新后异步提交；幂等、限流、3 次指数退避；外部失败不回滚成功发布。
- 验收：相同版本重复提交只产生一条记录；响应与错误可审计；日志不泄露密钥。

### Wave 2：GEO 推广活动闭环

#### W2-1 活动与资产编排

- 修改：新增或扩展 campaign/domain/service/router；复用审计历史与发布历史。
- 动作：实现活动状态机、内容资产版本、目标市场/语言、待办任务和批量操作。
- 验收：非法状态迁移返回 `409`；活动完成后不可新增资产；跨用户访问返回 `403/404`（按现有防枚举约定）。

#### W2-2 优化稿与 Schema 审批

- 修改：在 GEOOptimizer 与 publishing 之间新增 orchestration，不重写分析器。
- 动作：展示原文/优化稿/分数变化/成本/Schema 预览；审批后锁定版本；重新优化生成新版本。
- 验收：发布内容哈希与审批版本一致；Schema 校验警告可见；失败不覆盖上一个可发布版本。

#### W2-3 推广向导前端

- 修改：复用现有 GEO、站点审计、引用追踪页面和 API module，新增活动列表、向导与详情视图。
- 步骤：目标 -> 内容 -> 审计 -> 优化审批 -> 发布 -> 发现提交 -> 观察。
- 验收：每一步可恢复；错误状态有重试和明确原因；不展示“保证推荐”等误导文案。

#### W2-4 任务审计与配额

- 修改：接入现有配额、历史和事件系统。
- 动作：记录创建、优化、审批、发布、提交、验证；AI 优化和外部调用遵循现有配额；批量操作增加限流。
- 验收：每个写动作可定位操作者、资源、时间和结果；敏感正文和凭据不进入分析事件。

### Wave 3：事实型测量与归因

#### W3-1 引用观察模型升级

- 修改：扩展现有 citation tracker 持久化和 UI。
- 动作：保存查询、URL、证据、方法和验证状态；支持人工上传证据和驳回；历史数据迁移为 `source_type=generic_web_search`、`verification_status=observed`。
- 验收：历史平台标签不再显示为已验证平台引用；迁移可回滚。

#### W3-2 站长平台数据导入

- 动作：首期提供 CSV/手工导入模板；只有在官方 API 及用户授权明确后再做 OAuth 自动同步。
- 数据：Google Search Console 的页面/查询/展示，Bing Webmaster/AI Performance 可导出指标；保存来源和统计窗口。
- 验收：导入重复文件幂等；指标按来源展示，不将普通搜索曝光重命名为 AI 引用。

#### W3-3 爬虫访问观察

- 动作：定义接收 CDN/反向代理日志的接口或批量导入格式；按 user-agent 和官方 IP 列表（存在时）标记置信度。
- 验收：展示 OAI-SearchBot、Googlebot、Bingbot 的访问时间和 URL；明确“爬取不等于收录或引用”。

#### W3-4 真实漏斗和 KPI

- 漏斗：已分析 -> 已审批 -> 已发布 -> 已提交 -> 已抓取 -> 已观察 -> 已验证引用；“已提交”只统计 `DiscoverySubmission.status=acknowledged`，`queued/sending/failed` 单独展示。
- KPI：公开 URL 数、sitemap 覆盖、提交成功率、爬虫访问、观察数、验证率、优化前后内部评分。
- 禁止 KPI：“AI 推荐率”“平台排名”或无法由证据支持的归因。

### Wave 4：增强项

#### W4-1 完整国际化 SEO

- 接入真实 i18n 运行时和翻译资源；更新 HTML `lang`；按 locale 生成 URL、canonical 和双向 hreflang。
- 仅在内容有真实翻译版本时输出 alternate，禁止为同一语言正文伪造 alternate。

#### W4-2 品牌与作者知识信号

- 增加组织、作者资料、资质、`sameAs`、引用来源和更新时间字段；由用户确认后进入页面和 Schema。
- 不自动生成不存在的履历、证书、评论或外部背书。

#### W4-3 `llms.txt` 实验

- 功能开关默认关闭；从已发布内容生成精选索引；UI 标注“实验功能，无主流平台采纳保证”。
- 不纳入 GEO 核心得分或推广成功判断。

#### W4-4 管理后台自身 SEO 整理

- 补齐 `frontend/index.html` 引用的 manifest、OG、Twitter、Apple Touch Icon 资产；加入基础 canonical 和 Organization/WebSite JSON-LD。
- 管理后台受认证页面默认 `noindex`，避免把应用私有路由作为营销内容收录。

## 7. 测试优先场景契约

执行时每个行为变更必须遵循 RED -> GREEN -> 真实表面验证。

### S1：发布与发现闭环（Happy Path）

- 自动化测试：`backend/tests/integration/test_geo_promotion.py::test_publish_approved_asset_updates_sitemap_and_queues_indexnow`。
- RED：尚无第一方发布时，断言公开 URL、sitemap 项和 submission 失败。
- PASS：审批资产后发布返回 `201`；公开 URL 返回 `200` 且正文、canonical、JSON-LD 与审批版本一致；sitemap 含 URL 和准确 `lastmod`；产生一条 IndexNow submission。
- 真实表面：
  - `curl -i http://localhost:8888/public/content/zh-CN/<slug>` 必须为 `200` 且包含正文、canonical、JSON-LD。
  - `curl -s http://localhost:8888/sitemap.xml` 经 XML 解析后必须包含该 URL 和 `modified_at`。
  - 查询 submission API 必须返回唯一记录和真实状态。

### S2：危险或畸形内容（Edge）

- 自动化测试：`backend/tests/integration/test_geo_promotion.py::test_publish_rejects_unapproved_or_unsafe_content`。
- RED：未经审批或含脚本正文可被发布。
- PASS：未经审批返回 `409`；危险 HTML 被拒绝或白名单清洗；外部 URL、Schema 和 canonical 校验失败返回 `422`；不产生 publication/submission。
- 真实表面：使用 `curl` 提交 `<script>alert(1)</script>` 和非法 canonical；响应满足状态码，随后公开 URL `404`，数据库记录数不变。

### S3：现有 GEO 分析回归（Adjacent Regression）

- 自动化测试：`autograph-content-sdk/tests/test_geo_optimizer.py::TestGEOOptimizerBasic::test_optimize_returns_all_required_fields`，并新增 `backend/tests/api/test_geo_contract.py::test_geo_contract_matches_frontend_dto`。
- PASS：现有分析字段及增强分析仍可用；新 DTO 映射后前端得到 `score` 和字典型 `platform_scores`；已有 GEOOptimize 主流程可完成。
- 真实表面：登录后调用现有 GEO analyze/optimize API，返回 `200`；浏览器打开 GEOOptimize，提交样例内容后结果区无空字段、无控制台错误。

### S4：发现提交幂等与外部失败（Edge）

- 自动化测试：`backend/tests/services/test_discovery_submission.py::test_indexnow_submission_is_idempotent_and_retryable`。
- PASS：相同用户、publication 和 idempotency key 只产生一条记录；`429/5xx` 最多重试 3 次；最终失败不影响已发布页面。
- 真实表面：连续两次同 key 的 `curl POST /api/v1/geo-promotion/publications/{id}/discover` 返回相同 submission ID；模拟外部失败后页面仍为 `200`。

### S5：引用证据不被夸大（Adjacent Regression）

- 自动化测试：`backend/tests/services/test_citation_tracker.py::test_generic_search_never_claims_platform_verified_citation`。
- PASS：Jina/通用搜索结果只能是 `source_type=generic_web_search`、`verification_status=observed`；人工证据验证后才变为 `verified`；随机模拟值彻底消失。
- 真实表面：运行一次扫描并查询 API/UI，必须显示“通用网页观察、未验证”，不能显示“ChatGPT 已引用”。

### S6：用户隔离与密钥安全（Security）

- 自动化测试：`backend/tests/api/test_geo_campaign_auth.py::test_user_cannot_access_another_users_campaign_or_submission`。
- PASS：跨用户读取/写入被拒绝；IndexNow/PostHog/发布 Token 不出现在 API、日志和事件属性中。
- 真实表面：两个测试账号分别创建与读取活动，账号 B 对账号 A 的资源获得项目既有防枚举状态；扫描日志不存在密钥明文。

## 8. 安全与可靠性要求

- 认证：沿用现有 JWT dependency，服务层查询必须带现有用户隔离键。
- 授权：资源发布由资源所有者执行；crawler policy 和全局平台凭据只有现有管理员角色可修改，普通用户只读。
- 输入：正文大小、URL、locale、slug、Schema 类型使用 Pydantic 边界校验；HTML 白名单清洗。
- SSRF：站点审计和 URL 导入必须阻止内网、环回、metadata service、非 HTTP(S) 和重定向逃逸。
- 密钥：仅通过环境变量或现有加密配置存储，返回值全部掩码。
- 限流：审计、AI 优化、IndexNow、批量发布、外部导入分别配置；返回 `Retry-After`。
- 幂等：发布与发现提交使用 `Idempotency-Key`；请求体哈希不同但 key 相同返回 `409`。
- 审计：记录操作者、资源、动作、结果、请求 ID 和耗时；不记录完整正文、Cookie、Token。
- 外部错误：保留外部状态码和脱敏摘要；不得把失败改写为成功。

## 9. 可观测性与指标

### 9.1 事件

- `geo:campaign_created`
- `geo:asset_analyzed`
- `geo:asset_optimized`
- `geo:asset_approved`
- `geo:publication_created`
- `geo:discovery_submitted`
- `geo:crawler_observed`
- `geo:citation_observed`
- `geo:citation_verified`

属性只含 ID、计数、状态、渠道、耗时和分数摘要；不含正文和凭据。

### 9.2 运行指标

- API 错误率与 p95；AI 优化耗时/成本；发布成功率。
- IndexNow 发送、确认、重试、失败数。
- sitemap URL 数与最近生成时间。
- crawler user-agent 访问数和验证置信度。
- 引用观察数、人工验证数、驳回数。

### 9.3 产品指标

- 活动创建到发布转化率。
- 内容从导入到审批/发布的中位耗时。
- 已发布内容的抓取覆盖率。
- 通用观察到已验证引用的转化率。
- Search Console/Bing 导入数据按原始维度展示。

## 10. 迁移、发布与回滚

1. 先部署 Wave 0，仅修契约、标签和 CI，不改变公开行为。
2. 数据库迁移先加表/加 nullable 字段，不删除旧字段；旧引用记录回填为 `source_type=generic_web_search`、`verification_status=observed`。
3. 第一方发布、IndexNow、活动工作流、日志导入、`llms.txt` 分别使用独立 feature flag。
4. Canary 仅开放给内部账号；验证 S1-S6 后逐步开放。
5. 回滚时关闭功能开关，停止新任务；保留已发布 URL 与 sitemap，避免产生大规模 404。
6. 外部提交 worker 可独立停用；失败任务保留以便恢复。
7. 数据迁移提供 downgrade；禁止回滚时删除用户内容和审计证据。

## 11. 任务依赖图

```text
Wave 0: W0-1 契约修复 ─┐
        W0-2 可信标签 ─┼─> W0-3 测试/CI
                       │
Wave 1: W1-1 模型/迁移 -> W1-2 第一方发布 -> W1-3 sitemap/robots
                                      └────> W1-4 IndexNow
                       │
Wave 2: W2-1 活动编排 -> W2-2 审批/Schema -> W2-3 推广向导
                                      └────> W2-4 审计/配额
                       │
Wave 3: W3-1 引用模型 -> W3-2 站长数据导入
                    ├-> W3-3 爬虫观察
                    └-> W3-4 KPI
                       │
Wave 4: 国际化、品牌实体、llms.txt 实验、后台自身 SEO
```

Wave 0 内 W0-1/W0-2 可并行，随后 W0-3。Wave 1 中 W1-3 与 W1-4 在 W1-2 后可并行。Wave 3 的三种证据源可在 W3-1 后并行。

## 12. 完成标准

本节是未来功能实施的完成标准，不是本次文档交付已经满足的状态；实现代理必须在对应 Wave 落地后逐项提供证据。

- S1-S6 均有先失败后通过的自动化证据，并完成对应真实表面验证。
- 所有变更文件 diagnostics 无新增错误；后端、SDK、前端新增测试和构建通过。
- 公开内容在无 JavaScript 时可读，metadata、canonical、JSON-LD 与可见内容一致。
- robots 对搜索与训练爬虫分离配置，默认值及产品文案准确。
- sitemap 只含已发布 canonical，`lastmod` 来自真实内容变更时间。
- IndexNow 幂等、限流、重试和审计可验证。
- 所有观察指标注明来源和验证状态；不存在随机排名或伪平台引用。
- 私有管理路由不因 GEO 发布功能意外公开或被索引。
- 功能开关、迁移 downgrade、worker 停用和已发布 URL 保留策略均通过演练。

### 12.1 Wave 2 逐项 QA

| 任务 | 自动化证据 | 真实表面操作 | 二元通过条件 |
|---|---|---|---|
| W2-1 活动与资产编排 | `backend/tests/services/test_geo_campaign_service.py::test_campaign_state_machine_and_asset_locking` | 依次调用 `POST /api/v1/geo-promotion/campaigns`、`POST /{id}/activate`、`POST /{id}/pause`、`POST /{id}/complete`，再尝试新增资产 | 合法迁移均为 `2xx`；完成后新增资产为 `409`；数据库状态与响应一致 |
| W2-2 优化稿与 Schema 审批 | `backend/tests/integration/test_geo_asset_approval.py::test_approved_version_is_immutable_and_published_exactly` | 对同一资产优化两次，审批版本 1 后发布；用 `curl` 获取公开页并计算正文哈希 | 公开正文哈希等于审批版本 1；版本 2 未被发布；JSON-LD 与版本 1 可见内容一致 |
| W2-3 推广向导 | `frontend/src/views/GEO/__tests__/GEOCampaignWizard.spec.ts::completes_and_resumes_campaign_flow` | Playwright：登录 -> 新建活动 -> 导入内容 -> 审批 -> 发布 -> 刷新页面 -> 继续发现步骤 | 刷新前后步骤和资源 ID 保持一致；成功页显示公开 URL；控制台无 error；桌面与移动视口无重叠 |
| W2-4 审计与配额 | `backend/tests/integration/test_geo_campaign_audit_quota.py::test_each_write_is_audited_and_ai_quota_is_atomic` | 连续执行一次本地分析和两次 AI 优化，其中第二次超过测试配额；查询审计 API | 本地分析不扣 AI 配额；首次 AI 优化仅扣一次；超限请求为 `429`；每个写操作有一条脱敏审计记录 |

### 12.2 Wave 3 逐项 QA

#### W3-1/W3-2 引用与站长数据导入

- 自动化测试：
  - `backend/tests/services/test_citation_observation.py::test_legacy_records_migrate_to_generic_observed`
  - `backend/tests/integration/test_webmaster_import.py::test_csv_import_is_idempotent_and_preserves_source_dimensions`
- 固定样例：`backend/tests/fixtures/webmaster/google_search_console.csv` 包含 `date,page,query,country,device,clicks,impressions` 两行；同一文件导入两次。
- 真实表面：`curl -F file=@backend/tests/fixtures/webmaster/google_search_console.csv -F source=google_search_console http://localhost:8888/api/v1/geo-promotion/imports/webmaster`，随后查询活动观察 API。
- PASS：第二次返回与第一次相同的 import ID 或 `deduplicated=true`；行数不增加；页面只显示“Google Search Console 展示/点击”，不能显示“Google AI 已引用”。

#### W3-3 爬虫日志导入

- 自动化测试：`backend/tests/integration/test_crawler_log_import.py::test_crawler_log_classification_and_deduplication`。
- 固定样例：`backend/tests/fixtures/crawler/access.log` 至少包含一条 OAI-SearchBot、一条 GPTBot、一条普通浏览器和一条重复请求，字段为时间、URL、user-agent、状态码、请求 ID；IP 使用文档保留地址。
- 真实表面：`curl -F file=@backend/tests/fixtures/crawler/access.log http://localhost:8888/api/v1/geo-promotion/imports/crawler-logs`，再访问爬虫活动页。
- PASS：OAI-SearchBot 与 GPTBot 分组独立；重复请求只计一次；未验证 IP 显示“user-agent 声明，未验证”；页面明确显示“抓取不等于引用”。

#### W3-4 KPI 漏斗

- 自动化测试：`backend/tests/services/test_geo_metrics.py::test_funnel_counts_only_evidenced_transitions` 与 `frontend/src/views/GEO/__tests__/GEOMetrics.spec.ts::labels_sources_and_verification_status`。
- 固定数据：1 个活动、3 个资产，其中 2 个发布、1 个提交、1 个爬虫观察、2 个引用观察但仅 1 个已验证。
- 真实表面：浏览器进入活动指标页，切换“全部观察/已验证”筛选并查看来源提示。
- PASS：漏斗严格为 `3/2/1/1/2/1` 对应资产/发布/提交/抓取/观察/验证；筛选后引用数为 1；每个指标展示来源和统计窗口。

### 12.3 Wave 4 逐项 QA

| 任务 | 自动化证据 | 真实表面操作 | 二元通过条件 |
|---|---|---|---|
| W4-1 国际化 SEO | `backend/tests/integration/test_public_content_i18n.py::test_hreflang_is_bidirectional_and_only_for_real_translations` | 发布中英文版本；`curl` 两个 URL 并解析 `html[lang]`、canonical、alternate | 两页 `lang` 正确；canonical 自指；中英 alternate 双向；删除翻译后双方不再输出失效 alternate |
| W4-2 品牌与作者信号 | `autograph-content-sdk/tests/test_schema_generator.py::test_author_and_organization_match_visible_content` | 发布带作者与来源的文章，浏览器检查作者区和 JSON-LD | 页面可见作者、组织、来源与 JSON-LD 逐字段一致；空资质不生成；用户未确认的信息不进入产物 |
| W4-3 `llms.txt` 实验 | `backend/tests/integration/test_llms_txt.py::test_llms_txt_is_feature_flagged_and_contains_only_published_content` | 开关关闭/开启时分别 `curl -i /llms.txt` | 关闭时 `404`；开启时 `200 text/plain`；仅列已发布 canonical；UI 显示“实验功能，无采纳保证” |
| W4-4 后台自身 SEO | `frontend/src/__tests__/indexMetadata.spec.ts::has_real_assets_and_private_routes_are_noindex` | `curl -I` 请求 manifest、OG、Twitter、Apple 图标；浏览器打开公开登录页和认证后台页检查 head | 所有资产 `200` 且 MIME 正确；基础 canonical/Organization/WebSite JSON-LD 存在；认证后台响应或 head 含 `noindex`；无 404 资源请求 |

### 12.4 UI 视觉与清理证据

- 所有新增/修改 UI 完成后加载 `visual-qa`，在 1440x900、1024x768、390x844 三个视口执行 Playwright 截图。
- 验证活动向导、指标页、引用证据页的文本不截断、控件不重排、中文无裁切、键盘焦点可见。
- 运行 Lighthouse accessibility snapshot；新增表单控件必须有 label/aria，图表必须有文本摘要。
- QA 创建的测试用户、活动、公开内容、导入记录、临时日志和本地服务必须逐项清理；清理后对应查询返回空或 `404`，启动端口无残留进程。

## 13. 需求追踪矩阵

| 用户目标 | 任务 | 验收证据 |
|---|---|---|
| 详细设计全部 GEO/SEO 建议 | Wave 0-4、领域模型、API、安全、迁移 | 本文档 + 每项完成标准 |
| 增加 AI 推荐机会 | W1-2/W1-3/W1-4、W2-2、W4-2 | S1/S3；可抓取正文、Schema、sitemap、IndexNow |
| GEO 推广功能 | W2-1/W2-2/W2-3/W2-4 | 活动全流程浏览器 QA + 审计记录 |
| 真实引用追踪 | W0-2、W3-1/W3-2/W3-3 | S5；证据来源和验证状态 |
| 技术 SEO 完善 | W1-3、W4-1/W4-4 | robots/sitemap/XML/metadata 浏览器与 curl 验证 |
| E-E-A-T 与可信内容 | W2-2、W4-2 | 可见作者/组织/来源与 JSON-LD 一致性测试 |
| 多语言 GEO/SEO | W4-1 | 双向 hreflang、lang、canonical 测试 |
| 效果测量 | W3-2/W3-3/W3-4 | 导入、爬虫日志、漏斗仪表盘，均标注来源 |
| 实验性 AI 发现入口 | W4-3 | 默认关闭、显式警告、不计入核心评分 |

## 14. 执行约束

- 每个任务开始前重新用 Codegraph 定位当前符号、调用链和测试；索引未覆盖配置/迁移时再读取原文件。
- 生产逻辑必须测试先行；同一场景的 RED 与 GREEN 不并行。
- UI 任务使用 `visual-engineering` + frontend 相关技能，并在真实浏览器完成响应式与控制台 QA。
- 外部协议实现以执行时官方文档为准；OpenAI crawler、IndexNow、Google/Bing 规则可能变化。
- 不自动提交 Git；只有用户明确要求时才按仓库历史拆分原子提交。
