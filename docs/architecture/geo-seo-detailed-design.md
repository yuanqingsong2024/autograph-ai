# GEO/SEO 增强与 GEO 推广详细设计

> 状态：设计完成，待开发  
> 关联规划：[GEO/SEO 增强与 GEO 推广任务规划](../GEO_SEO_PROMOTION_PLAN.md)  
> 开发手册：[GEO/SEO 增强与 GEO 推广开发手册](../guides/geo-seo-development-guide.md)

## 1. 设计目标

本设计在现有 GEO 分析、技术 SEO、内容发布、引用追踪和事件系统之上增加可信的推广闭环：

```text
内容资产 -> 分析 -> 优化版本 -> 审批 -> 第一方/第三方发布
        -> sitemap/IndexNow -> 抓取与搜索观察 -> 引用核验 -> 效果复盘
```

系统提高内容被抓取、理解和引用的机会，但不承诺收录、排名、AI 推荐或引用。所有效果数据必须注明来源、方法和验证状态。

## 2. 现有架构约束

### 2.1 后端约束

- 新 ORM 模型统一继承 `backend/models/db_models.py` 的主 `Base`。
- 新私有 API 使用 `/api/v1` 前缀；旧 `/api` 兼容跳转不作为新客户端契约。
- 认证统一使用 `Depends(get_current_user)`，用户 ID 读取 `current_user["id"]`。
- 私有查询必须在 repository 层绑定 `user_id`，不信任客户端租户头。
- 新 API 统一返回现有 `BaseResponse(success, message, data)`；HTTP 状态码表达错误类别。
- 分层固定为 `router -> service -> repository -> db_models`。现有路由直连 ORM/DB 的模式不扩散到新模块。
- `BackgroundTasks` 只用于非关键短任务。IndexNow 重试等可靠任务必须先持久化状态，再由调度器领取。
- 分析事件复用 `EventTrackerService`；业务审计使用独立持久表，不能把分析事件当不可变审计账本。

### 2.2 前端约束

- 新入口为受保护路由 `/geo/promotion`，同时更新硬编码侧栏。
- 新业务模块使用 `frontend/src/api/modules/geoPromotion.ts`，由 `src/api/index.ts` 聚合。
- 新 API 禁止直接使用全局 `axios`；统一经过主 API 客户端。
- 跨步骤、可恢复状态使用 `useGeoPromotionStore`；分页、弹窗、筛选保留页面局部状态。
- DTO 使用后端 snake_case，前端不做隐式字段猜测。
- 表单使用 Element Plus `FormInstance`、`FormRules`、`prop` 和 `validate`。
- 新模块不得新增 `any`、`@ts-ignore` 或重复 DTO。

## 3. 总体架构

```mermaid
flowchart LR
    UI[Vue GEO 推广向导] --> API[FastAPI /api/v1/geo-promotion]
    API --> CS[CampaignService]
    CS --> GR[CampaignRepository]
    CS --> GO[GEOOptimizer 适配器]
    CS --> PS[PublicationService]
    PS --> FP[第一方 HTML 渲染]
    PS --> TP[现有 PublisherFactory]
    PS --> DS[DiscoveryService]
    DS --> SM[(DiscoverySubmission)]
    DS --> IN[IndexNow]
    CS --> OS[ObservationService]
    OS --> CT[现有 CitationRepository]
    OS --> WI[站长数据/日志导入]
    GR --> DB[(主数据库)]
    FP --> PUB[公开内容 URL]
    PUB --> MAP[sitemap.xml / robots.txt]
```

### 3.1 模块边界

| 模块 | 责任 | 不负责 |
|---|---|---|
| Campaign | 活动状态、资产编排、步骤恢复 | 内容评分算法 |
| Optimization | 适配现有 `GEOOptimizer`，生成版本 | 发布和引用判断 |
| Publication | 审批版本发布、公开 HTML、第三方适配 | AI 平台收录保证 |
| Discovery | sitemap、robots、IndexNow、回执重试 | 虚构平台提交接口 |
| Observation | 通用搜索、站长导入、爬虫日志、证据核验 | 自动宣称 AI 推荐 |
| Metrics | 基于事实状态聚合漏斗 | 预测平台排名 |

## 4. 数据设计

所有主键延续仓库整数 ID 约定；时间统一存 UTC。JSON 字段只保存结构化快照，不用于需要索引的状态字段。

### 4.1 `geo_campaigns`

| 字段 | 类型 | 约束/含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id` | Integer | 外键，所有查询隔离键 |
| `name` | String(200) | 用户内非空 |
| `status` | String(20) | `draft/active/paused/completed` |
| `locale` | String(16) | BCP 47，如 `zh-CN` |
| `target_markets` | JSON | 国家/地区代码数组 |
| `settings` | JSON | 自动优化、发布、IndexNow、实验开关 |
| `created_at/updated_at` | DateTime | UTC |

索引：`(user_id, status)`、`(user_id, updated_at)`。

### 4.2 `geo_content_assets` 与 `geo_asset_versions`

资产保存逻辑身份，版本保存不可变内容。

`geo_content_assets`：`id`、`campaign_id`、`user_id`、`title`、`status`、`current_version_id`、时间戳。

`geo_asset_versions`：

| 字段 | 含义 |
|---|---|
| `asset_id/version` | 联合唯一版本号 |
| `source_content/optimized_content` | 原始与优化内容 |
| `content_hash` | 规范化内容 SHA-256 |
| `analysis_snapshot` | 分数、建议、分析器版本 |
| `structured_data` | 待发布 JSON-LD 快照 |
| `prompt_version/model/tokens_used/cost` | AI 优化证据；本地优化为空 |
| `approval_status/approved_by/approved_at` | 审批信息 |
| `created_by/created_at` | 版本来源 |

审批后版本不可修改；再次优化创建新版本。

### 4.3 `geo_publications`

- 关联审批版本：`asset_version_id`。
- `surface_type`：`first_party` 或现有第三方平台标识。
- 第一方字段：`slug`、`locale`、`canonical_url`、`rendered_html_hash`。
- 状态：`draft/publishing/published/failed/unpublished`。
- 时间：`published_at`、`modified_at`；sitemap 的 `lastmod` 只取真实 `modified_at`。
- 唯一约束：第一方 `(user_id, locale, slug)`。

Publication 不保存 `discovery_status`。发现状态唯一来自关联 `DiscoverySubmission`：UI 按渠道展示原状态；活动漏斗仅在至少一条 submission 为 `acknowledged` 时计为“已提交”。多渠道部分成功不合并成新的 publication 状态，失败和进行中数量分别聚合。

第三方发布继续调用 `PublisherFactory`，但将结果关联到本模型；现有 `PublishRecord` 保留为渠道执行记录。

### 4.4 `geo_discovery_submissions`

| 字段 | 含义 |
|---|---|
| `publication_id` | 已发布内容 |
| `channel` | `indexnow/sitemap/manual_google_search_console/manual_bing_webmaster` |
| `idempotency_key/request_hash` | 幂等与冲突检测 |
| `status` | `queued/sending/acknowledged/failed` |
| `attempt_count/next_attempt_at` | 持久重试 |
| `response_code/response_excerpt` | 脱敏回执 |
| `last_error` | 脱敏错误 |

表中同时包含 `user_id` 外键并建立 `(user_id, status)` 索引。repository 通过 `user_id` 直接隔离，不依赖 publication 的间接归属。

唯一约束：`(user_id, idempotency_key)`。同 key、同 request hash 返回原记录；同 key、不同 hash 返回 `409`。

### 4.5 `geo_citation_observations`

- 持久字段：`id`、`user_id`、`asset_id`、`source_type`、`reported_platform`、`query`、`citation_url`、`evidence`、`methodology`、`observed_at`、`verification_status`、`verified_by`、`verified_at`、`verification_reason`。
- `source_type`：`generic_web_search/manual_platform_check/webmaster_import/crawler_log`。
- `reported_platform` 只有用户人工选择或导入源明确提供时填写。
- `verification_status`：`observed/verified/rejected`。
- `evidence` 保存脱敏摘要、导入批次 ID 或证据对象引用，不保存 Token/Cookie。
- `methodology` 是稳定 JSON 对象，至少包含 `method`、`source`、`collected_at` 和可选 `confidence`；由采集服务生成，客户端不能提交任意方法声明。
- 通用搜索创建的记录固定为 `generic_web_search + observed`，不能自动升级为具体平台已验证引用。

### 4.6 `geo_audit_logs`

保存业务审计：`actor_user_id`、`action`、`resource_type`、`resource_id`、`request_id`、`result`、`metadata`、`created_at`。`metadata` 仅允许 ID、状态、计数、耗时、分数摘要。

## 5. 状态机

### 5.1 活动

```text
draft -> active <-> paused -> completed
```

- `draft` 可编辑目标与资产。
- `active` 可分析、优化、审批、发布和观察。
- `paused` 停止新自动任务，不影响公开内容。
- `completed` 只读，不可恢复或新增资产。

### 5.2 资产

```text
raw -> analyzed -> optimized -> approved -> published -> tracking
```

- 任意新优化创建新版本，不回退旧版本状态。
- 只有 `approved` 版本可发布。
- 发布失败保持 `approved`，允许重试。

### 5.3 发现提交

```text
queued -> sending -> acknowledged
                  \-> failed -> queued（最多 3 次）
```

领取任务时使用数据库条件更新或行锁，避免多实例重复发送。`429/5xx/网络超时` 可重试；其他 `4xx` 直接失败。

### 5.4 引用观察

```text
observed -> verified
         \-> rejected
```

核验动作记录操作者、时间和理由。驳回不删除原证据。

## 6. API 设计

### 6.1 路由划分

私有 API 统一挂载 `/api/v1/geo-promotion`：

| 方法 | 路径 | 成功状态 |
|---|---|---|
| `POST` | `/campaigns` | `201` |
| `GET` | `/campaigns` | `200` |
| `GET/PATCH` | `/campaigns/{id}` | `200` |
| `POST` | `/campaigns/{id}/{activate|pause|complete}` | `200` |
| `POST` | `/campaigns/{id}/assets` | `201` |
| `POST` | `/assets/{id}/analyze` | `200` |
| `POST` | `/assets/{id}/optimize` | `200` |
| `POST` | `/asset-versions/{id}/approve` | `200` |
| `POST` | `/asset-versions/{id}/publish` | `201/202` |
| `POST` | `/publications/{id}/discover` | `202` |
| `GET` | `/discovery-submissions/{id}` | `200` |
| `GET` | `/publications/{id}/discovery-submissions` | `200` |
| `GET` | `/campaigns/{id}/observations` | `200` |
| `POST` | `/observations/{id}/{verify|reject}` | `200` |
| `POST` | `/imports/webmaster` | `202` |
| `POST` | `/imports/crawler-logs` | `202` |
| `GET` | `/campaigns/{id}/metrics` | `200` |
| `GET/PUT` | `/crawler-policy` | `200` |

公开路由：`GET /public/content/{locale}/{slug}`、`GET /sitemap.xml`、`GET /robots.txt`，不要求认证。

所有私有端点要求 JWT 并以 `current_user["id"]` 限定 repository 查询。活动详情的 `data` 包含资产、当前版本、审批版本、publication 和各渠道 submission 摘要，供向导刷新恢复；submission 查询返回 `status/attempt_count/next_attempt_at/response_code/last_error`；导入响应返回 `import_id/deduplicated/accepted_rows/rejected_rows`；metrics 返回漏斗计数、来源和统计窗口。

### 6.2 响应封装

```json
{
  "success": true,
  "message": "活动创建成功",
  "data": { "id": 1, "status": "draft" }
}
```

成功响应统一使用 `BaseResponse(success=true, message, data)`。错误统一使用 HTTP 状态码加稳定 DTO：

```json
{
  "success": false,
  "message": "当前状态不允许发布",
  "data": null,
  "error_code": "GEO_INVALID_STATE",
  "request_id": "req_***"
}
```

全局异常处理器负责把 Pydantic、认证、业务异常和外部服务异常转换为该 DTO。前端主客户端对 `2xx + success=true` 返回业务数据；对 `success=false` 或非 `2xx` 抛出包含 `message/error_code/request_id/status` 的统一错误。错误文案使用中文，不包含敏感数据。

### 6.3 核心 DTO

`CampaignCreate`：`name`、`locale`、`target_markets`、`settings`。  
`AssetCreate`：`title`、`content`、`source_url?`、`schema_type?`。  
`OptimizeRequest`：`mode=local|ai`、`target_platform?`、`enable_enhancement`。  
`PublishRequest`：`surface_type`、`slug?`、`locale`、第三方平台配置引用。  
`DiscoveryRequest`：`channel`，并要求 `Idempotency-Key` Header。  
`ObservationResponse` 必须包含 `source_type`、`verification_status`、`methodology`。

`CrawlerPolicyResponse` 按 `googlebot`、`google_extended`、`oai_searchbot`、`gptbot`、`bingbot` 返回 `allow/disallow`、更新时间和操作者。只有现有管理员角色可修改，普通用户只读。策略持久化到系统配置表或新增单行配置表；`robots.txt` 生成服务只读取服务端配置，前端不能直接控制响应内容。

## 7. 第一方发布设计

### 7.1 渲染

后端使用模板生成完整 HTML，至少包括：

- `html[lang]`、title、description、canonical。
- OG/Twitter metadata。
- 可见标题、正文、作者/组织、发布日期、更新时间、来源。
- 与可见内容一致的 JSON-LD。
- 仅对真实翻译版本输出双向 hreflang。

正文发布前执行 HTML 白名单清洗；禁用 script、事件属性、危险 URL 协议和 iframe 默认注入。

### 7.2 URL 与 canonical

- 路径：`/public/content/{locale}/{slug}`。
- canonical 由服务端基于可信 `PUBLIC_BASE_URL` 生成，客户端不可提交任意 canonical。
- 已发布 slug 默认稳定；变更时保留旧 URL 重定向记录，避免直接 404。

### 7.3 sitemap 与 robots

- sitemap 只包含 `published` 第一方内容。
- `lastmod` 使用 publication 的真实 `modified_at`。
- robots 引用 sitemap；OAI-SearchBot、GPTBot、Googlebot、Google-Extended、Bingbot 独立规则。
- 搜索爬虫默认允许；训练爬虫策略由管理员明确配置。

## 8. 发现与可靠任务设计

IndexNow 请求前必须落库 `queued`。调度器周期领取到期任务，置为 `sending` 后调用外部服务，再保存回执。

退避：首次失败后 1 分钟、第二次 5 分钟、第三次 30 分钟；可配置但上限固定为 3 次。发布事务与外部请求分离，IndexNow 失败不能回滚已发布页面。

功能开关：后端 `GEO_PROMOTION_ENABLED` 是权限事实源；前端 `VITE_FEATURE_GEO_PROMOTION` 只控制入口展示，不能绕过后端校验。

## 9. 前端设计

### 9.1 文件结构

```text
frontend/src/
├── api/modules/geoPromotion.ts
├── stores/geoPromotion.ts
└── views/GEO/
    ├── PromotionWorkflow.vue
    └── components/promotion/
        ├── CampaignBasicsStep.vue
        ├── ContentAssetStep.vue
        ├── OptimizationApprovalStep.vue
        ├── PublicationStep.vue
        ├── DiscoveryStep.vue
        └── ObservationStep.vue
```

### 9.2 状态

Store 只保存服务端事实：活动、当前资产、版本、步骤完成状态、任务状态。弹窗、分页和表单草稿保留在组件。刷新后通过 campaign detail 恢复流程，不依赖 localStorage 保存业务状态。

### 9.3 请求层决策

实现 Wave 0 时先修复并挂载主 API 客户端的认证/401/错误拦截器。`geoPromotion.ts` 只使用该客户端；既有 GEO 模块的直接 axios 迁移属于 Wave 0 契约修复范围，不在新组件中兼容多套包络。

### 9.4 页面文案

- “推荐概率”改为“内部优化评分”。
- “平台已引用”仅用于 `verified` 证据。
- Jina 结果显示“通用网页搜索观察”。
- 爬虫日志显示“抓取不等于收录或引用”。
- `llms.txt` 显示“实验功能，无主流平台采纳保证”。

## 10. 安全设计

- 所有私有资源查询同时约束资源 ID 与 `user_id`。
- URL 审计/导入防 SSRF：仅 HTTP(S)，拒绝环回、内网、链路本地、云 metadata 地址，并校验每次重定向。
- 上传限制扩展名、MIME、大小和行数；CSV/日志流式解析。
- HTML 清洗后再生成可见内容与 Schema。
- 外部密钥通过环境变量或现有加密配置读取，API 只返回“已配置/未配置”。
- 端点级 slowapi 策略：优化 10/分钟、批量导入 5/分钟、发现提交 20/分钟；实际值配置化。
- 审计和事件禁止正文、Cookie、Authorization、API Key、完整 IP 等敏感字段。

## 11. 可观测性与可信指标

事件命名沿用冒号风格：`geo:campaign_created`、`geo:asset_optimized`、`geo:publication_created`、`geo:discovery_submitted`、`geo:citation_verified`。

指标只计算可证明状态；“已提交”只统计 `DiscoverySubmission.status=acknowledged`，排队、发送中和失败分别展示：

```text
资产总数 -> 已审批 -> 已发布 -> 已提交 -> 已抓取 -> 已观察 -> 已验证引用
```

Search Console/Bing 导入值按原字段和统计窗口展示。OAI-SearchBot 访问只证明请求发生，不能推导 ChatGPT 已收录或引用。

## 12. 迁移与兼容

- 新迁移继承当前 Alembic head，文件采用 `YYYY_MM_DD_<name>.py`，`upgrade/downgrade` 对称。
- 新表使用主 `Base`，不得新增 service-local Base。
- 旧引用历史迁移为 `generic_web_search/observed`，保留原平台字符串作为 legacy metadata，不计入已验证引用。
- 先加表/加 nullable 字段，再回填，再启用新读路径；不在同一版本删除旧字段。
- 回滚关闭入口和 worker，但保留已发布 URL；数据库 downgrade 不删除无法恢复的用户正文和审计证据，生产回退使用前向修复迁移。

## 13. 关键设计决策

| 决策 | 选择 | 原因 |
|---|---|---|
| 领域模型 | 新 GEO Promotion 聚合，复用用户/发布适配器/引用 repository | 现有表不足以承载版本、审批和发现状态 |
| 第一方渲染 | FastAPI 服务端 HTML | 管理后台为认证 SPA，不适合作公开内容面 |
| 可靠任务 | 持久状态机 + 调度器 | `BackgroundTasks` 无持久重试保证 |
| 引用事实 | observation + verification | 无通用平台引用 API，必须保留证据边界 |
| 响应包络 | `BaseResponse` | 与现有 GEO/引用域一致 |
| 前端 API | 主 API client | 避免 Token、401、loading 行为分裂 |
| 功能开关 | 后端强制 + 前端展示 | 防止前端开关成为安全边界 |

## 14. 验收映射

详细场景、测试 ID、真实操作和二元通过条件见[总规划第 7、12 节](../GEO_SEO_PROMOTION_PLAN.md)。开发必须至少证明：发布发现闭环、危险输入、现有 GEO 回归、提交幂等、引用不夸大、用户隔离六类场景。
