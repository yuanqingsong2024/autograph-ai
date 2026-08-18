# 可信 GEO 闭环详细设计

> 后续开发任务：[可信 GEO 闭环开发任务](../roadmap/geo-trusted-closed-loop-development-tasks.md)
>
> 状态：设计完成，待开发  
> 文档性质：后续数据模型、服务、API、前端和测试实现的唯一功能契约  
> 本期边界：企业品牌知识库、真实模型可见度诊断、GEO 内容生产、审核与资产管理、发布后监测

## 1. 目标与非目标

### 1.1 目标

本设计在现有 GEO 推广聚合、内容版本、发布记录、观察证据和用户认证基础上，形成可追溯的五项功能闭环：

1. **企业品牌知识库**：维护带来源、审核、有效期和不可变修订的品牌事实。
2. **真实模型可见度诊断**：用冻结问题集采集真实回答，区分 API 模型样本、人工导入、受控浏览器样本和遗留网页观察。
3. **GEO 内容生产**：生成绑定知识快照与问题的问题导向内容，并执行事实质量门。
4. **审核与资产管理**：复用不可变资产版本，确保只有已批准版本可进入发布流程。
5. **发布后监测**：保存真实发布执行结果，使用同一冻结问题集复测并输出可解释指标。

闭环路径固定为：`品牌事实 -> 已审核知识快照 -> 冻结问题集基线采样 -> 内容生成与质量门 -> 资产审核 -> 发布执行 -> 同问题集复测 -> 分层指标与证据`。

### 1.2 非目标

本期不设计或交付以下能力：

- 自动建站或第一方公开内容页。
- AI 视频成片；`video_script` 仅输出脚本、分镜和素材建议。
- 爆文复刻、151 家媒体供应链、计费、市场功能或复杂组织级 RBAC。
- 消费者端模型产品的未授权抓取、反检测、隐形浏览器补丁、验证码或风控规避。
- 把通用网页搜索结果描述为具体模型回答，或把模型 API 结果描述为消费者端 App 实测。

系统仅记录可核验事实和样本，**不承诺 AI 推荐、排名、引用或收录**；内部优化评分也不得改写为外部效果保证。

## 2. 术语、来源与可信度等级

### 2.1 核心术语

| 术语 | 定义 |
|---|---|
| Campaign | `GEOCampaign`，五项功能共享的聚合根、权限边界和恢复入口。 |
| Brand Profile | `GEOBrandProfile`，活动唯一绑定的品牌身份、市场和别名集合。 |
| Knowledge Revision | 一条知识事实的不可变修订；审核针对修订，不直接修改条目。 |
| Knowledge Snapshot | 生成时冻结的一组已批准且未过期修订及其哈希。 |
| Question Set | 用于基线或复测的冻结问题集合；跨期比较必须使用同一集合版本。 |
| Sampling Run | 一次有统计窗口、来源类型、配置快照和结果集合的持久采样执行。 |
| Valid Result | 状态为 `succeeded`、回答可解析且通过最小证据完整性检查的采样结果。 |
| Evidence | 原始回答、截图、导入文件或供应商回执的受控附件及其完整性哈希。 |

### 2.2 `source_type` 与证据语义

| `source_type` | 显示标签 | 允许证据 | 可信度语义 | 禁止的语义升级 |
|---|---|---|---|---|
| `model_api` | API 模型样本 | 供应商响应、模型 ID、回答原文、请求时间 | 证明指定供应商和模型 API 在该次请求中的输出 | 不得标为消费者端 App 实测或平台收录 |
| `manual_import` | 人工导入样本 | 导入批次、操作者、原始附件、行号 | 证明用户提交了该份材料并可追溯到附件 | 不得自动认定来源平台或回答真实性 |
| `browser_automation` | 受控浏览器样本 | 平台、授权账号引用、截图、回答原文 | 证明受控会话在该次常规交互中的可见结果 | 不得标为官方 API，也不得高于 API/人工证据 |
| `generic_web_search` | 通用网页搜索观察 | 搜索结果 URL、摘要、采集时间 | 仅证明公开网页搜索观察 | 不得计作具体模型采样、推荐、引用或收录 |

四类来源彼此独立，任何导入、审核、聚合或人工操作都不能提升其可信等级。前端、导出和指标 API 必须保留 `source_type`、显示标签和方法说明。

## 3. 现状复用与差距

### 3.1 必须复用的现有边界

- 聚合根延用 `GEOCampaign`，不建立平行活动系统；一个 Campaign 必须且只能关联一个 `GEOBrandProfile`。
- 私有 API 统一挂载 `/api/v1/geo-promotion`，使用 `Depends(get_current_user)` 和 `current_user["id"]`。
- 后端分层固定为 `router -> service -> repository -> db_models`；repository 的每个私有查询同时绑定资源 ID 与 `user_id`。
- 成功响应延用 `BaseResponse(success, message, data)`，错误使用 HTTP 状态码、稳定 `error_code` 和 `request_id`。
- 生成结果输出到既有 `geo_content_assets`、`geo_asset_versions` 不可变版本体系；审批后版本不原地修改。
- 发布继续通过现有发布适配器能力执行，但以新的发布执行状态纠正“未配置也成功”的语义。
- 遗留 `CitationTrack/CitationHistory` 仅作为迁移输入，统一回填为 `generic_web_search + observed`，不能作为具体模型引用证据。
- 业务审计进入独立审计表；分析事件不能替代不可变业务审计。
- 可靠采样、发布和复测必须先持久化任务，再由 worker/调度器领取；不得用 `BackgroundTasks` 承载不可恢复长任务。

### 3.2 现状风险与契约修正

| 现状风险 | 本设计修正 |
|---|---|
| Jina 通用搜索结果可被贴上 ChatGPT、Claude 等平台标签 | 固定为 `generic_web_search`，禁止写入具体 `provider/model` 采样语义 |
| 未配置发布器或缺少 Adapter 时可能被记录为成功 | 固定为 `recorded_only` 或 `failed`，仅 `published` 计成功 |
| 人工品牌提及缺少批次、附件和方法学 | 统一进入 `manual_import` Sampling Run，并保留操作者、批次和证据 |
| 分析接口返回内部估算分数但缺少真实回答证据 | 内部内容分析与真实采样指标分离，诊断指标只基于持久结果 |
| 长任务使用进程内执行会在重启后丢失 | 采用持久 run/job、租约领取、条件更新和可重试状态 |

## 4. 总体架构

```mermaid
flowchart LR
    UI[Vue /geo/promotion] --> R[FastAPI /api/v1/geo-promotion]
    R --> S[Domain Services]
    S --> REP[Repositories]
    REP --> DB[(PostgreSQL / SQLite)]

    S --> KB[Knowledge Service]
    S --> QS[Question & Sampling Service]
    S --> GS[Generation & Quality Service]
    S --> AS[Asset Review Service]
    S --> MS[Publication & Monitoring Service]

    QS --> REG[Sampling Adapter Registry]
    REG --> MA[model_api]
    REG --> MI[manual_import]
    REG --> BA[browser_automation]
    REG --> GW[generic_web_search]

    GS --> AV[Existing GEO Asset / Version]
    MS --> PUB[Existing Publisher Adapters]
    QS --> EV[Evidence Storage]
```

### 4.1 模块责任

| 模块 | 负责 | 不负责 |
|---|---|---|
| Campaign/Brand | 聚合恢复、品牌身份、用户隔离 | 事实审核和采样执行 |
| Knowledge | 条目、来源、不可变修订、审核、快照 | 内容生成和发布 |
| Diagnosis | 问题集、采样、证据、结果标准化 | 推断消费者端全量表现 |
| Generation | 基于快照和问题生成四种内容、质量门 | 修改知识事实或直接发布 |
| Asset Review | 版本不可变、审核意见、状态迁移 | 渠道执行 |
| Publication/Monitoring | 真实发布状态、调度、复测、指标 | 伪造渠道回执或预测排名 |

### 4.2 一致性与事务边界

- 创建知识修订、提交审核、批准修订、创建快照分别为单数据库事务。
- 创建 Sampling Run 时同时冻结 question set 版本、统计窗口、adapter 配置哈希；结果异步逐条落库。
- 创建 Generation Job 时同时持久化 `knowledge_snapshot_id + question_ids + request_hash`，成功后在同一事务创建资产版本并回写版本 ID。
- 资产审批使用条件更新；发布执行创建与幂等键写入同一事务，外部调用不持有数据库事务。
- 指标从不可变结果和真实发布执行聚合，不保存可被业务写接口直接修改的随机计数。

## 5. 五组件功能规格

### 5.1 企业品牌知识库

#### 5.1.1 品牌与知识组织

- `GEOCampaign` 与 `GEOBrandProfile` 为一对一关系；品牌 Profile 不能跨用户共享。
- 每个品牌 Profile 默认创建一个 `GEOKnowledgeBase`；后续可按 locale 创建多个知识库，但同一活动同一 locale 只能有一个 active 知识库。
- `GEOKnowledgeEntry.entry_type` 固定覆盖：`brand_fact/product/service/case/qualification/prohibited_claim/competitor`。
- Entry 是可编辑的逻辑容器；事实内容只存在于不可变 `GEOKnowledgeRevision`。
- Revision 审核状态固定为 `draft/pending_review/approved/rejected/expired`。审批记录操作者、时间与理由；驳回和过期不删除原内容。
- `GEOKnowledgeSource` 记录来源标题、URL/附件、发布者、检索时间和内容哈希。一个 Revision 可关联多来源，一个 Source 可支撑多 Revision。

#### 5.1.2 快照规则

- 只有状态为 `approved` 且 `expires_at` 为空或晚于快照创建时刻的 Revision 可进入 `GEOKnowledgeSnapshot`。
- 同一 Entry 最多选择一个有效 Revision；`prohibited_claim` 也必须进入快照并参与质量门。
- Snapshot 创建后不可修改或替换修订；任何知识变化都创建新 Snapshot。
- Snapshot 保存规范化成员清单和 `snapshot_hash=SHA-256(canonical_json(member_revision_id, content_hash, source_hashes))`。
- 每个生成内容版本同时保存 `knowledge_snapshot_id` 和 `knowledge_snapshot_hash`，以便复现。

### 5.2 真实模型可见度诊断

#### 5.2.1 问题集

- `GEOQuestionSet` 是版本化容器；状态 `draft/frozen/archived`。
- 仅 draft 可新增、排序或停用问题；首次 Sampling Run 前必须冻结，冻结后不可编辑。
- `GEOQuestion` 保存问题文本、locale、意图、目标品牌/竞品槽位和规范化哈希。
- 基线和复测必须引用同一个 frozen `question_set_id + version`；显示层可筛选来源，但不能更换问题后仍宣称跨期对比。

#### 5.2.2 持久采样

- `GEOSamplingRun` 保存 `source_type`、平台/供应商/模型标签、统计窗口、问题集版本、配置哈希、状态、计数和错误摘要。
- 每个问题产生一条或多条 `GEOSamplingResult`；结果保存回答原文引用、品牌提及、排名、引用、事实核验和解析器版本。
- `GEOEvidenceAttachment` 保存附件元数据与对象存储引用；截图、原始回答、供应商原始回执或人工导入原文件都必须按用户隔离。
- 失败、取消、`needs_user_action` 和无证据结果持久化但不进入有效结果分母。
- API、人工、浏览器、网页搜索结果按相同标准化结构入库，但保留来源，禁止跨来源语义替换。

### 5.3 GEO 内容生产

#### 5.3.1 生成输入与输出

- 生成任务必须绑定 `campaign_id`、`knowledge_snapshot_id`、非空 `question_ids`、`generation_type`、locale 和用户输入参数。
- `question_ids` 必须属于同一 frozen Question Set，并与目标 Campaign 的品牌一致。
- 生成类型仅为 `article/faq/product_comparison/video_script`。
- `video_script` 只输出脚本、分镜和素材建议，不产出视频文件，也不触发媒体渲染任务。
- 生成输出进入既有 GEO asset/version 体系；Job 自身只保存请求、状态、质量报告和 `asset_version_id`，不成为第二套内容库。

#### 5.3.2 四类质量门

| 质量门 | 通过条件 | 失败行为 |
|---|---|---|
| 事实一致性 | 所有可核验事实与 Snapshot Revision 一致 | 标记具体段落与冲突 revision，状态 `quality_failed` |
| 来源覆盖 | 每个外部事实至少关联一个 Snapshot Source | 无来源事实标记 `unsupported_fact` 并阻止提交审核 |
| 品牌禁用表述 | 不命中 `prohibited_claim` 规则或批准例外 | 返回命中项，禁止进入 `pending_review` |
| GEO 结构 | 标题、问答、实体定义、比较维度满足对应类型 schema | 返回结构问题，允许创建草稿但禁止提交审核 |

质量门报告保存规则版本、检测时间、命中 revision/source ID 和结果，不保存密钥或完整提示词。人工修改生成内容会创建新的资产版本并重新运行全部质量门。

### 5.4 审核与资产管理

- 资产主状态固定为 `draft/pending_review/approved/published/monitoring`。
- 资产版本不可变；任何正文、标题、来源映射或结构化数据编辑都创建新版本。
- `draft -> pending_review` 前必须通过四类质量门；无来源事实必须修复。
- `pending_review -> approved` 记录 `approved_by/approved_at/review_reason`，并冻结该版本。
- 驳回固定从 `pending_review -> draft`，记录理由并基于被驳回版本创建新的可编辑版本；原版本及审计保留。
- 只有 `approved` 版本可以创建发布执行。若发布失败，资产仍为 `approved`；真实成功后为 `published`，创建监测计划后为 `monitoring`。
- 资产详情展示当前草稿版本、最后批准版本、来源覆盖、Snapshot hash、问题引用、发布执行与监测摘要。

### 5.5 发布后监测

- 发布执行状态至少为 `queued/publishing/published/failed/awaiting_manual_confirmation/recorded_only`。
- 自动渠道只有获得可核验平台 post ID、URL 或供应商成功回执后才能进入 `published`。
- 人工渠道先进入 `awaiting_manual_confirmation`；用户提交 URL/截图并经校验后进入 `published`，仅保存操作记录则为 `recorded_only`。
- 未配置、未启用、缺少 Adapter 或仅写入本地记录时不得进入 `published`。
- **只有 `published` 计入真实发布成功率**；其他状态分别计数，不混入成功分子。
- Monitoring Schedule 绑定已发布版本、基线 Sampling Run、同一个 frozen Question Set、来源集合、时区与 UTC 下次执行时间。
- 复测生成新的持久 Sampling Run；统计窗口不重叠，且比较双方使用同一问题集版本和一致的有效结果规则。

## 6. 数据模型与字段级数据字典

### 6.1 全局数据约定

- 所有实体使用整数 `id` 主键；所有私有业务表直接保存 `user_id -> users.id`，repository 不依赖间接关系做用户隔离。
- 所有时间使用 timezone-aware UTC 持久化，API 以 RFC 3339 `Z` 输出；业务 locale/时区仅作展示或调度输入。
- 所有可变表含 `created_at/updated_at`；不可变 Revision、Snapshot、Result、Evidence、Asset Version 和 Audit 仅含 `created_at`，修改通过新记录表达。
- JSON 只保存无需独立查询的结构化快照、适配器能力或质量报告；状态、类型、外键、统计字段、时间和需要筛选的值必须使用独立列。
- JSON 写入前由版本化 Pydantic schema 校验，顶层包含 `schema_version`；禁止在 JSON 中保存 Cookie、Token、密码、原始凭据或可替代索引字段。
- 内容哈希统一使用 SHA-256 十六进制小写；规范化 JSON 使用 UTF-8、稳定 key 排序和固定数组顺序。

### 6.2 聚合与品牌表

#### `geo_campaigns` / `GEOCampaign`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键，自增 |
| `user_id` | Integer | 非空 FK `users.id`，用户隔离键 |
| `brand_profile_id` | Integer | 非空 FK `geo_brand_profiles.id`，唯一，形成一对一 |
| `name` | String(200) | 非空；用户内唯一 |
| `status` | String(20) | 非空，`draft/active/paused/completed` |
| `locale` | String(16) | 非空，BCP 47 |
| `target_markets` | JSON | `schema_version + region_codes[]`；仅保存展示配置 |
| `settings` | JSON | `schema_version + feature_flags`；不保存状态或凭据 |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC |

约束与索引：`UNIQUE(user_id, name)`、`UNIQUE(user_id, brand_profile_id)`；索引 `(user_id, status)`、`(user_id, updated_at)`。删除策略为 restrict，存在知识、资产或采样时不物理删除。

#### `geo_brand_profiles` / `GEOBrandProfile`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id` | Integer | 非空 FK `users.id`，用户隔离键 |
| `canonical_name` | String(200) | 非空 |
| `website_url` | String(1000) | 可空，标准化 HTTP(S) URL |
| `locale` | String(16) | 非空 |
| `aliases` | JSON | `schema_version + aliases[]`，规范化去重；别名不单独查询 |
| `industry/description` | String/Text | 可空，品牌展示信息 |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC |

约束与索引：`UNIQUE(user_id, canonical_name, locale)`；索引 `(user_id, updated_at)`。品牌 Profile 不硬删除；归档由关联 Campaign 状态表达。

### 6.3 五个知识域实体

#### `geo_knowledge_bases` / `GEOKnowledgeBase`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/campaign_id/brand_profile_id` | Integer | 非空 FK，分别指向 `users/geo_campaigns/geo_brand_profiles` |
| `name/locale` | String | 非空 |
| `status` | String(20) | `active/archived`，独立列 |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC |

约束与索引：`UNIQUE(user_id, campaign_id, locale, status)` 仅允许一个 active 组合（PostgreSQL 使用部分唯一索引，SQLite 由服务条件更新保障）；索引 `(user_id, brand_profile_id)`、`(user_id, updated_at)`。无 JSON。

#### `geo_knowledge_entries` / `GEOKnowledgeEntry`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/knowledge_base_id` | Integer | 非空 FK `users/geo_knowledge_bases` |
| `entry_key` | String(160) | 非空，知识库内稳定业务键 |
| `entry_type` | String(32) | 非空，七类固定枚举 |
| `title` | String(300) | 非空 |
| `is_active` | Boolean | 非空，默认 true |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC |

约束与索引：`UNIQUE(user_id, knowledge_base_id, entry_key)`；检查约束限定 `entry_type` 为 `brand_fact/product/service/case/qualification/prohibited_claim/competitor`；索引 `(user_id, knowledge_base_id, entry_type, is_active)`。无 JSON。

#### `geo_knowledge_revisions` / `GEOKnowledgeRevision`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/entry_id` | Integer | 非空 FK `users/geo_knowledge_entries` |
| `revision_no` | Integer | 非空，单 Entry 递增 |
| `content` | Text | 非空，不可变事实正文 |
| `content_hash` | String(64) | 非空，规范化正文 SHA-256 |
| `review_status` | String(24) | `draft/pending_review/approved/rejected/expired` |
| `valid_from/expires_at` | DateTime(tz) | 可空，UTC；结束必须晚于开始 |
| `submitted_by/reviewed_by` | Integer | 可空 FK `users.id` |
| `submitted_at/reviewed_at` | DateTime(tz) | 可空，UTC |
| `review_reason` | Text | 驳回、过期必须非空 |
| `created_by` | Integer | 非空 FK `users.id` |
| `created_at` | DateTime(tz) | 非空，UTC；无 `updated_at` |

约束与索引：`UNIQUE(user_id, entry_id, revision_no)`、`UNIQUE(user_id, entry_id, content_hash)`；索引 `(user_id, review_status, expires_at)`、`(user_id, entry_id, created_at)`。无 JSON；批准后禁止 UPDATE，状态变化通过受限审核列条件更新和审计实现。

#### `geo_knowledge_sources` / `GEOKnowledgeSource`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/knowledge_base_id` | Integer | 非空 FK |
| `source_type` | String(24) | `url/file/manual_record` |
| `title/publisher` | String | 标题非空，发布者可空 |
| `source_url` | String(1000) | URL 来源必填，限定 HTTP(S) |
| `attachment_id` | Integer | 文件来源必填，FK `geo_evidence_attachments.id` |
| `content_hash` | String(64) | 非空，来源内容哈希 |
| `published_at/retrieved_at` | DateTime(tz) | 可空/非空，UTC |
| `metadata_json` | JSON | `schema_version + mime/language`，禁止凭据和可查询状态 |
| `created_at` | DateTime(tz) | 非空，UTC |

约束与索引：URL/附件按 `source_type` 二选一检查；`UNIQUE(user_id, knowledge_base_id, content_hash)`；索引 `(user_id, knowledge_base_id, source_type)`。Source 不随 Entry 删除。

#### `geo_knowledge_snapshots` / `GEOKnowledgeSnapshot`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/campaign_id/knowledge_base_id` | Integer | 非空 FK |
| `snapshot_hash` | String(64) | 非空，成员及来源的规范化哈希 |
| `member_count` | Integer | 非空，必须大于 0 |
| `member_manifest` | JSON | `schema_version + [{entry_id,revision_id,content_hash,source_ids,source_hashes}]`，不可变快照 |
| `created_by` | Integer | 非空 FK `users.id` |
| `created_at` | DateTime(tz) | 非空，UTC；无 `updated_at` |

约束与索引：`UNIQUE(user_id, campaign_id, snapshot_hash)`；索引 `(user_id, campaign_id, created_at)`。创建后禁止 UPDATE/DELETE。

#### `geo_knowledge_revision_sources`（关联表）

字段：复合主键 `revision_id + source_id`，并含非空 `user_id`、`created_at` UTC；FK 指向 Revision、Source、User，全部 restrict。唯一约束即复合主键；索引 `(user_id, source_id)`。无 JSON。它是五个知识实体间的关联表，不引入第六个知识业务实体。

### 6.4 五个采样域实体

#### `geo_question_sets` / `GEOQuestionSet`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/campaign_id/brand_profile_id` | Integer | 非空 FK |
| `name/locale` | String | 非空 |
| `version` | Integer | 非空，Campaign 内递增 |
| `status` | String(16) | `draft/frozen/archived` |
| `set_hash` | String(64) | frozen 时非空，包含有序问题哈希 |
| `frozen_by/frozen_at` | Integer/DateTime(tz) | frozen 时非空，UTC |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC；冻结后不再更新 |

约束与索引：`UNIQUE(user_id, campaign_id, version)`、`UNIQUE(user_id, campaign_id, set_hash)`；索引 `(user_id, campaign_id, status)`。无 JSON。

#### `geo_questions` / `GEOQuestion`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/question_set_id` | Integer | 非空 FK |
| `position` | Integer | 非空，正整数 |
| `question_text` | Text | 非空 |
| `question_hash` | String(64) | 非空，locale + 规范化正文哈希 |
| `locale/intent` | String | 非空；intent 为受控词表 |
| `target_entity` | String(200) | 可空，品牌或竞品槽位 |
| `is_active` | Boolean | 非空，仅 draft 集合可改 |
| `created_at/updated_at` | DateTime(tz) | 非空，UTC |

约束与索引：`UNIQUE(user_id, question_set_id, position)`、`UNIQUE(user_id, question_set_id, question_hash)`；索引 `(user_id, question_set_id, is_active)`。无 JSON。

#### `geo_sampling_runs` / `GEOSamplingRun`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/campaign_id/question_set_id` | Integer | 非空 FK |
| `question_set_version/set_hash` | Integer/String(64) | 非空，冻结比较基准 |
| `source_type` | String(32) | 四类固定来源 |
| `provider/platform/model` | String | `model_api` 必填 provider/model；browser 必填 platform |
| `sample_label` | String(64) | API 固定“API 模型样本”，其他按来源固定标签 |
| `purpose` | String(16) | `baseline/retest/ad_hoc` |
| `status` | String(32) | `queued/running/succeeded/partial_failed/failed/cancelled/needs_user_action` |
| `window_start/window_end` | DateTime(tz) | 非空 UTC，结束晚于开始 |
| `config_hash/request_hash` | String(64) | 非空，用于配置冻结和幂等 |
| `config_snapshot` | JSON | `schema_version + 非敏感 adapter 参数`；不得含凭据 |
| `import_batch_id/operator_user_id/import_attachment_id` | String/Integer/Integer | manual_import 必填；操作者和附件为 FK |
| `total/succeeded/failed_count` | Integer | 非空，默认 0，由结果事务聚合 |
| `error_code/error_summary` | String/Text | 可空且脱敏 |
| `lease_owner/lease_expires_at/attempt_count` | String/DateTime/Integer | worker 租约和恢复字段 |
| `started_at/completed_at/created_at/updated_at` | DateTime(tz) | UTC |

约束与索引：`UNIQUE(user_id, request_hash)`；`UNIQUE(user_id, import_batch_id)` 仅对人工导入非空值生效；检查四类 `source_type` 和条件必填字段；索引 `(user_id, status, created_at)`、`(user_id, campaign_id, purpose, window_end)`、`(status, lease_expires_at)`。

#### `geo_sampling_results` / `GEOSamplingResult`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/run_id/question_id` | Integer | 非空 FK |
| `source_type/provider/platform/model` | String | 从 Run 冻结复制，禁止客户端改写 |
| `status` | String(24) | `succeeded/failed/cancelled/needs_user_action/unparseable` |
| `answer_text` | Text | 成功结果非空；大原文可仅保存加密对象引用 |
| `answer_hash` | String(64) | 成功结果非空 |
| `brand_mentioned` | Boolean | 可空；解析成功后非空 |
| `brand_rank` | Integer | 可空且大于 0；未提及必须为空 |
| `has_parseable_citation` | Boolean | 可空；引用解析成功后非空 |
| `verified_fact_correct/verified_fact_total` | Integer | 非负，正确数不得大于总数 |
| `parser_version` | String(64) | 非空 |
| `raw_metadata` | JSON | `schema_version + finish_reason/usage/citation_spans`；不保存凭据 |
| `error_code/error_summary` | String/Text | 失败时非空，脱敏 |
| `sampled_at/created_at` | DateTime(tz) | 非空，UTC；不可变 |

约束与索引：`UNIQUE(user_id, run_id, question_id)`；若 adapter 支持同题多次采样，则在 Run 创建前拆为独立 replicate question，不放宽唯一约束；索引 `(user_id, run_id, status)`、`(user_id, question_id, sampled_at)`、`(user_id, source_type, platform, model)`。结果禁止 UPDATE/DELETE。

#### `geo_evidence_attachments` / `GEOEvidenceAttachment`

| 字段 | 类型 | 约束与含义 |
|---|---|---|
| `id` | Integer | 主键 |
| `user_id/run_id/result_id` | Integer | 非空/可空 FK；至少关联 Run，Result 可后补 |
| `evidence_type` | String(32) | `raw_response/screenshot/import_file/provider_receipt/source_file` |
| `storage_key` | String(500) | 非空，仅服务端对象存储键 |
| `content_hash/size_bytes/mime_type` | String/Integer/String | 非空，完整性与下载控制 |
| `encryption_key_ref` | String(200) | 可空，仅密钥引用，不是密钥本身 |
| `retention_until` | DateTime(tz) | 非空，UTC |
| `metadata_json` | JSON | `schema_version + width/height/row_count/redaction`，禁止凭据 |
| `created_by/created_at` | Integer/DateTime(tz) | 非空 FK、UTC；不可变 |

约束与索引：`UNIQUE(user_id, storage_key)`、`UNIQUE(user_id, content_hash, evidence_type, run_id)`；索引 `(user_id, run_id)`、`(user_id, result_id)`、`(retention_until)`。下载必须经带 user_id 的授权端点生成短期签名 URL。

### 6.5 生成、资产、发布与监测表

#### `geo_generation_jobs`

字段：`id` 主键；非空 FK `user_id/campaign_id/knowledge_snapshot_id/question_set_id`；`question_ids` JSON（仅保存已校验有序 ID 数组，不用于筛选）；`generation_type` 独立枚举；`input_params` JSON（`schema_version` 和非敏感生成参数）；`request_hash`、`status`、`quality_report` JSON、`asset_id/asset_version_id` FK、`error_code/error_summary`、租约字段、UTC `created_at/updated_at/started_at/completed_at`。约束：`UNIQUE(user_id, request_hash)`；索引 `(user_id, campaign_id, status)`、`(status, lease_expires_at)`。`quality_report` 只保存四类门禁结果和关联 ID，不保存提示词或密钥。

#### `geo_content_assets`（复用并收敛状态）

字段：`id` 主键；非空 FK `user_id/campaign_id`；`title`、主状态 `status`、`current_version_id` FK、UTC `created_at/updated_at`。约束：`UNIQUE(user_id, campaign_id, title)`；索引 `(user_id, campaign_id, status)`、`(user_id, updated_at)`。无 JSON。状态固定 `draft/pending_review/approved/published/monitoring`。

#### `geo_asset_versions`（复用并扩展溯源）

字段：`id` 主键；非空 FK `user_id/asset_id/knowledge_snapshot_id/generation_job_id`；`version`、`title/content`、`content_hash`、`knowledge_snapshot_hash`、`question_ids` JSON、`quality_report` JSON、`approval_status`、`approved_by/approved_at/review_reason`、UTC `created_at`。约束：`UNIQUE(user_id, asset_id, version)`、`UNIQUE(user_id, asset_id, content_hash)`；索引 `(user_id, asset_id, approval_status)`。JSON 边界同 Generation Job；版本批准后禁止 UPDATE/DELETE。

#### `geo_publication_executions`

字段：`id` 主键；非空 FK `user_id/campaign_id/asset_version_id`；`channel`、`status`、`idempotency_key/request_hash`、`platform_post_id/publish_url`、`provider_receipt_hash`、`attempt_count/next_attempt_at`、租约字段、`error_code/error_summary`、UTC `published_at/created_at/updated_at`。约束：`UNIQUE(user_id, idempotency_key)`；可核验渠道标识存在时 `UNIQUE(user_id, channel, platform_post_id)`；索引 `(user_id, status, next_attempt_at)`、`(user_id, asset_version_id)`。响应摘要可保存于受限 JSON `receipt_metadata`，禁止 Token/Cookie。

#### `geo_monitoring_schedules`

字段：`id` 主键；非空 FK `user_id/campaign_id/asset_version_id/baseline_run_id/question_set_id`；`source_types` JSON（四类枚举的有序数组）、`interval_rule`、`timezone`、`next_run_at` UTC、`last_run_id` FK、`status=active/paused/completed`、UTC `created_at/updated_at`。约束：`UNIQUE(user_id, asset_version_id, baseline_run_id)`；索引 `(status, next_run_at)`、`(user_id, campaign_id, status)`。JSON 仅用于来源集合，不保存计划状态。

#### `geo_audit_logs`

字段：`id` 主键；非空 `user_id`、`actor_user_id` FK；`action/resource_type/resource_id/request_id/result`、`metadata` JSON、UTC `created_at`。约束：`UNIQUE(user_id, request_id, action, resource_type, resource_id)`；索引 `(user_id, resource_type, resource_id, created_at)`、`(user_id, actor_user_id, created_at)`。`metadata` 仅允许 ID、旧/新状态、计数、耗时和脱敏错误码；禁止正文、附件内容和凭据。

## 7. 状态机与非法迁移

### 7.1 知识修订状态机

```text
draft -> pending_review -> approved -> expired
                      \-> rejected
rejected -> （创建新 revision: draft）
```

- `draft -> pending_review`：至少一个 Source，内容哈希稳定。
- `pending_review -> approved/rejected`：审核者、时间和理由写审计；审批采用版本号条件更新。
- `approved -> expired`：到期调度或授权用户显式过期；不会修改已有 Snapshot。
- `rejected/expired` 为该 Revision 终态；修正创建新 Revision。
- 非法迁移返回 `409 GEO_KNOWLEDGE_INVALID_STATE`。

### 7.2 问题集状态机

```text
draft -> frozen -> archived
```

frozen 和 archived 都不可编辑；frozen 可用于新 Run，archived 仅允许历史复测补录。非法迁移返回 `409 GEO_QUESTION_SET_IMMUTABLE`。

### 7.3 采样运行状态机

```text
queued -> running -> succeeded
                  \-> partial_failed
                  \-> failed
                  \-> needs_user_action
queued/running -> cancelled
needs_user_action -> queued（用户完成授权或验证后创建新尝试）
```

`succeeded/partial_failed/failed/cancelled` 为终态；`needs_user_action` 不自动重试。恢复不是改写结果，而是保留原状态并为同一 Run 增加 attempt，或在配置变化时创建新 Run。非法迁移返回 `409 GEO_SAMPLING_INVALID_STATE`。

### 7.4 资产与版本状态机

```text
draft -> pending_review -> approved -> published -> monitoring
                    \-> draft（记录驳回理由并创建新版本）
```

只有当前不可变版本质量门全通过才可提交；只有 approved 版本可发布。发布失败不改变 approved。非法迁移返回 `409 GEO_ASSET_INVALID_STATE`，修改批准版本返回 `409 GEO_VERSION_IMMUTABLE`。

### 7.5 发布执行状态机

```text
queued -> publishing -> published
                    \-> failed -> queued（符合重试策略）
                    \-> awaiting_manual_confirmation -> published
                                                    \-> recorded_only
```

`published/recorded_only` 为终态；`failed` 仅在错误可重试且未超过次数时回到 queued。缺少可核验发布回执不得进入 published。非法迁移返回 `409 GEO_PUBLICATION_INVALID_STATE`。

## 8. 双通道采样与 Adapter 契约

“双通道”指机器执行通道与人工证据通道：机器通道包含 `model_api` 和受控 `browser_automation`，人工通道为 `manual_import`；`generic_web_search` 仅是遗留网页观察，不属于真实模型采样通道。

### 8.1 统一接口

```python
class GEOSamplingAdapter(Protocol):
    async def validate_config(self, config_ref: str, user_id: int) -> ValidationResult: ...
    def capabilities(self) -> SamplingCapabilities: ...
    async def sample(self, request: SamplingRequest) -> AsyncIterator[SamplingEnvelope]: ...
    async def health(self, config_ref: str, user_id: int) -> HealthResult: ...
```

| 方法 | 输入 | 输出与副作用 | 错误要求 |
|---|---|---|---|
| `validate_config` | 服务端凭据引用、用户 ID | 仅返回 valid、可用模型/平台、限制；不返回凭据 | 稳定配置错误码，不记录密钥 |
| `capabilities` | 无用户数据 | 支持来源、批量大小、证据类型、是否需账号 | 不访问外部服务 |
| `sample` | 已持久 Run、单个 Question、配置哈希 | 流式返回标准化结果与证据引用；每个结果立即落库 | 外部失败显式映射为 result 状态 |
| `health` | 服务端凭据引用、用户 ID | 返回 configured/enabled/last_verified 和脱敏诊断 | 不产生业务采样，不泄露配置 |

Adapter 不直接接收普通业务 DTO 中的明文凭据，不自行创建跨用户资源，不决定可信等级，也不直接聚合指标。

### 8.2 `model_api`

- Run 必须保存 `provider`、精确 `model`、供应商可用时的模型版本和固定标签“API 模型样本”。
- 请求参数快照移除 API Key；原始供应商响应保存为 Evidence，Result 保存标准化字段。
- 限流、超时、配额、内容拒绝分别映射稳定错误码；不把 API 回答展示为消费者端 App 页面结果。

### 8.3 `manual_import`

- 每次导入先创建唯一 `import_batch_id`，保存 `operator_user_id`、原始附件、文件哈希、解析 schema 版本和逐行结果。
- 同用户、同文件哈希、同问题集、同来源声明重复提交返回原 Run；内容不同但复用同幂等键返回 409。
- 每行必须关联 Question，保留声明的平台/模型但显示“人工导入样本”；无法证明来源时字段为空，不做猜测。

### 8.4 `browser_automation`

- 全局 feature flag 和平台级管理员开关均默认关闭；用户还需逐平台授权并启用。
- 仅允许配置中声明的平台域名 allowlist；主域、登录域、重定向域逐跳校验，拒绝任意 URL 输入。
- 登录态只复用现有加密配置或受控凭据存储，使用 KMS/应用主密钥 envelope encryption；数据库只保存 ciphertext、key version 和 metadata。
- 每账号并发固定为 1，按账号加分布式锁；采用平台允许范围内的常规速率、指数退避和抖动，不进行并行突发。
- 只使用常规浏览器自动化和用户授权会话；禁止反检测、指纹伪装、隐形补丁，以及任何 CAPTCHA、二次验证或风控规避。
- 遇到 CAPTCHA、二次验证、登录过期或风险提示时，Run/Result 进入 `needs_user_action`，保存脱敏原因并停止；不得自动重试。
- 导航、选择器、超时、平台页面变化等失败均显式落库为稳定错误码；不得用空回答伪装成功。
- 截图和原始回答进入用户隔离 Evidence；日志和审计仅记录附件 ID、哈希、状态与耗时。
- 生产可运行于独立受限 worker；CI 和开发验收不得使用真实账号，只使用平台允许的测试环境或本地契约桩。

API 查询浏览器配置时只返回 `configured/enabled/last_verified`；任何 Cookie、Token、密码、session storage、local storage 或原始凭据都不得通过响应、日志或审计输出。

### 8.5 `generic_web_search`

遗留通用搜索只创建 `source_type=generic_web_search` 的 Run/Result 或观察迁移记录，平台字段表示搜索服务而非具体 AI 模型。它可以支持网页引用线索，但不进入模型可见度指标默认分层，也不能升级为具体模型证据。

## 9. API 契约

### 9.1 通用规则

- 基础前缀：`/api/v1/geo-promotion`；下表路径均相对此前缀。
- 鉴权：所有端点要求 JWT；repository 同时约束 `id + user_id`。不存在和不属于当前用户统一返回 404，避免资源枚举。
- 写端点使用 `Idempotency-Key` Header；同用户、同 key、同规范化请求哈希返回首次响应，同 key 不同哈希返回 `409 GEO_IDEMPOTENCY_CONFLICT`。
- 条件更新使用 `If-Match: <version|hash>`；版本不符返回 `412 GEO_PRECONDITION_FAILED`。
- 列表响应为 `{items,total,limit,offset}`；时间为 UTC RFC 3339；响应不包含浏览器或模型凭据。
- `202` 表示已持久化并等待 worker，不表示外部执行成功。长任务通过 GET 状态端点恢复。

### 9.2 统一响应与错误

```json
{
  "success": true,
  "message": "已创建采样任务",
  "data": {"id": 42, "status": "queued"}
}
```

```json
{
  "success": false,
  "message": "当前状态不允许执行该操作",
  "data": null,
  "error_code": "GEO_SAMPLING_INVALID_STATE",
  "request_id": "req_***"
}
```

通用状态：`400` DTO/业务校验，`401` 未认证，`403` 当前用户无管理动作权限，`404` 资源不可见，`409` 状态/唯一/幂等冲突，`412` 条件更新失败，`422` 文件行级校验，`429` 限流，`502/503` 外部适配器不可用。稳定错误码还包括 `GEO_NOT_FOUND`、`GEO_INVALID_SOURCE_TYPE`、`GEO_CREDENTIAL_NOT_CONFIGURED`、`GEO_BROWSER_DISABLED`、`GEO_BROWSER_DOMAIN_DENIED`、`GEO_NEEDS_USER_ACTION`、`GEO_EVIDENCE_REQUIRED`、`GEO_QUALITY_GATE_FAILED`、`GEO_UNSUPPORTED_FACT`。

### 9.3 完整端点表

表中“JWT+隔离”均指 JWT 必需、repository 绑定 `current_user["id"]`；“Key+Hash”均指 `Idempotency-Key + request_hash` 规则。

| 方法与路径 | 请求 DTO / 参数 | 成功响应与状态码 | 幂等/并发 | 鉴权 | 主要错误码 |
|---|---|---|---|---|---|
| `POST /brands` | `BrandCreate(campaign_name,canonical_name,website_url?,locale,aliases[])` | `BrandDetail(campaign,brand)`，201 | Key+Hash；品牌唯一约束 | JWT+隔离 | `GEO_BRAND_CONFLICT` |
| `GET /brands` | `status?,limit,offset` | `BrandList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `GET /brands/{brand_id}` | 路径 ID | `BrandDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `PATCH /brands/{brand_id}` | `BrandPatch` + `If-Match` | `BrandDetail`，200 | 条件更新 | JWT+隔离 | `GEO_PRECONDITION_FAILED` |
| `POST /brands/{brand_id}/knowledge-bases` | `KnowledgeBaseCreate(name,locale)` | `KnowledgeBaseResponse`，201 | Key+Hash；active 唯一 | JWT+隔离 | `GEO_KNOWLEDGE_BASE_CONFLICT` |
| `GET /brands/{brand_id}/knowledge-bases` | `status?,locale?` | `KnowledgeBaseList`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /knowledge-bases/{base_id}/entries` | `KnowledgeEntryCreate(entry_key,entry_type,title)` | `KnowledgeEntryResponse`，201 | Key+Hash | JWT+隔离 | `GEO_INVALID_ENTRY_TYPE` |
| `GET /knowledge-bases/{base_id}/entries` | `entry_type?,review_status?,limit,offset` | `KnowledgeEntryList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `GET /knowledge/entries/{entry_id}` | `include_revisions?` | `KnowledgeEntryDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `PATCH /knowledge/entries/{entry_id}` | `KnowledgeEntryPatch(title,is_active)` + `If-Match` | `KnowledgeEntryResponse`，200 | 条件更新；不改 Revision | JWT+隔离 | `GEO_PRECONDITION_FAILED` |
| `POST /knowledge/entries/{entry_id}/revisions` | `RevisionCreate(content,valid_from?,expires_at?,source_ids[])` | `RevisionResponse`，201 | Key+Hash；内容哈希去重 | JWT+隔离 | `GEO_EVIDENCE_REQUIRED` |
| `GET /knowledge/revisions/{revision_id}` | 路径 ID | `RevisionDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /knowledge/revisions/{revision_id}/submit` | `ReviewSubmit()` + `If-Match` | `RevisionResponse`，200 | 条件迁移 | JWT+隔离 | `GEO_KNOWLEDGE_INVALID_STATE` |
| `POST /knowledge/revisions/{revision_id}/review` | `RevisionReview(decision=approve\|reject,reason)` + `If-Match` | `RevisionResponse`，200 | 条件迁移；重复同决定回原响应 | JWT+隔离/审核权限 | `GEO_KNOWLEDGE_INVALID_STATE` |
| `POST /knowledge/revisions/{revision_id}/expire` | `RevisionExpire(reason)` + `If-Match` | `RevisionResponse`，200 | 条件迁移 | JWT+隔离/审核权限 | `GEO_KNOWLEDGE_INVALID_STATE` |
| `POST /knowledge-bases/{base_id}/sources` | `multipart SourceCreate + file?` | `KnowledgeSourceResponse`，201 | Key+Hash；来源哈希去重 | JWT+隔离 | `GEO_INVALID_SOURCE` |
| `GET /knowledge-bases/{base_id}/sources` | `source_type?,limit,offset` | `KnowledgeSourceList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `POST /knowledge-bases/{base_id}/snapshots` | `SnapshotCreate(revision_ids[])` | `SnapshotResponse`，201 | Key+Hash；成员哈希唯一 | JWT+隔离 | `GEO_SNAPSHOT_INELIGIBLE_REVISION` |
| `GET /knowledge/snapshots/{snapshot_id}` | 路径 ID | `SnapshotDetail`，200 | 不可变只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /brands/{brand_id}/question-sets` | `QuestionSetCreate(name,locale)` | `QuestionSetResponse`，201 | Key+Hash | JWT+隔离 | `GEO_QUESTION_SET_CONFLICT` |
| `GET /brands/{brand_id}/question-sets` | `status?,limit,offset` | `QuestionSetList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `GET /question-sets/{set_id}` | `include_questions=true` | `QuestionSetDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /question-sets/{set_id}/questions` | `QuestionCreate(text,locale,intent,target_entity?,position)` | `QuestionResponse`，201 | Key+Hash；仅 draft | JWT+隔离 | `GEO_QUESTION_SET_IMMUTABLE` |
| `PATCH /questions/{question_id}` | `QuestionPatch` + `If-Match` | `QuestionResponse`，200 | 条件更新；仅 draft | JWT+隔离 | `GEO_QUESTION_SET_IMMUTABLE` |
| `POST /question-sets/{set_id}/freeze` | `QuestionSetFreeze()` + `If-Match` | `QuestionSetResponse`，200 | 条件迁移；set_hash 去重 | JWT+隔离 | `GEO_EMPTY_QUESTION_SET` |
| `POST /sampling/runs` | `SamplingRunCreate(campaign_id,question_set_id,source_type,adapter_config_ref,purpose,window)` | `SamplingRunResponse`，202 | Key+Hash；先持久化 | JWT+隔离 | `GEO_INVALID_SOURCE_TYPE`、`GEO_CREDENTIAL_NOT_CONFIGURED` |
| `GET /sampling/runs/{run_id}` | 路径 ID | `SamplingRunDetail`，200 | 只读恢复 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /sampling/runs/{run_id}/cancel` | `RunCancel(reason)` + `If-Match` | `SamplingRunResponse`，200 | 条件迁移 | JWT+隔离 | `GEO_SAMPLING_INVALID_STATE` |
| `GET /sampling/runs/{run_id}/results` | `status?,question_id?,limit,offset` | `SamplingResultList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `GET /sampling/results/{result_id}` | `include_evidence?` | `SamplingResultDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `GET /sampling/evidence/{evidence_id}/download` | 路径 ID | 短期签名 URL，200 | 只读；短 TTL | JWT+附件隔离 | `GEO_NOT_FOUND` |
| `POST /sampling/manual-imports` | `multipart ManualImport(question_set_id,declared_platform?,file)` | `ManualImportResponse(run_id,import_batch_id,accepted,rejected)`，202 | Key+文件哈希+批次唯一 | JWT+隔离 | `GEO_IMPORT_SCHEMA_INVALID`、`GEO_IMPORT_ROW_INVALID` |
| `GET /sampling/manual-imports/{run_id}` | 路径 ID | `ManualImportDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `GET /sampling/browser-adapters` | 无 | `BrowserAdapterStatusList(configured,enabled,last_verified)`，200 | 只读 | JWT+隔离 | `GEO_BROWSER_DISABLED` |
| `PUT /sampling/browser-adapters/{platform}/config-status` | `BrowserAdapterEnable(enabled,credential_ref?)` | 仅 `configured/enabled/last_verified`，200 | Key+Hash；不得回传凭据 | JWT+隔离/平台开关 | `GEO_BROWSER_DISABLED`、`GEO_BROWSER_DOMAIN_DENIED` |
| `POST /sampling/browser-adapters/{platform}/verify` | `BrowserAdapterVerify()` | 状态 DTO，202 | Key+Hash；持久验证任务 | JWT+隔离 | `GEO_NEEDS_USER_ACTION` |
| `GET /sampling/adapters/{source_type}/health` | `config_ref?` | `AdapterHealth(configured,enabled,last_verified,health)`，200 | 短时缓存，只读 | JWT+隔离 | `GEO_ADAPTER_UNAVAILABLE` |
| `POST /generation/jobs` | `GenerationJobCreate(campaign_id,knowledge_snapshot_id,question_ids,generation_type,input_params)` | `GenerationJobResponse`，202 | Key+Hash；快照/问题冻结 | JWT+隔离 | `GEO_SNAPSHOT_INELIGIBLE_REVISION`、`GEO_INVALID_GENERATION_TYPE` |
| `GET /generation/jobs/{job_id}` | 路径 ID | `GenerationJobDetail(quality_report,asset_version_id?)`，200 | 只读恢复 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /assets/{asset_id}/review-submissions` | `AssetReviewSubmit(version_id)` + `If-Match` | `AssetDetail`，200 | 条件迁移；质量门复验 | JWT+隔离 | `GEO_QUALITY_GATE_FAILED`、`GEO_UNSUPPORTED_FACT` |
| `POST /asset-versions/{version_id}/reviews` | `AssetReview(decision,reason)` + `If-Match` | `AssetVersionDetail`，200 | 条件迁移；批准版本冻结 | JWT+隔离/审核权限 | `GEO_ASSET_INVALID_STATE` |
| `GET /assets/{asset_id}` | `include=versions,publications,monitoring` | `AssetDetail`，200 | 只读 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /publication-executions` | `PublicationCreate(asset_version_id,channel,config_ref?)` | `PublicationExecutionResponse`，202 | Key+Hash；仅 approved 版本 | JWT+隔离 | `GEO_ASSET_INVALID_STATE`、`GEO_CREDENTIAL_NOT_CONFIGURED` |
| `GET /publication-executions/{execution_id}` | 路径 ID | `PublicationExecutionDetail`，200 | 只读恢复 | JWT+隔离 | `GEO_NOT_FOUND` |
| `POST /publication-executions/{execution_id}/confirm` | `ManualPublicationConfirm(url?,evidence_id)` + `If-Match` | `PublicationExecutionDetail`，200 | 条件迁移；证据必需 | JWT+隔离 | `GEO_EVIDENCE_REQUIRED` |
| `POST /monitoring/schedules` | `MonitoringScheduleCreate(asset_version_id,baseline_run_id,source_types,interval_rule,timezone)` | `MonitoringScheduleResponse`，201 | Key+Hash；唯一组合 | JWT+隔离 | `GEO_COMPARISON_INCOMPATIBLE` |
| `GET /monitoring/schedules` | `campaign_id,status?,limit,offset` | `MonitoringScheduleList`，200 | 只读 | JWT+隔离 | `GEO_INVALID_FILTER` |
| `PATCH /monitoring/schedules/{schedule_id}` | `SchedulePatch(status,interval_rule?)` + `If-Match` | `MonitoringScheduleResponse`，200 | 条件更新 | JWT+隔离 | `GEO_PRECONDITION_FAILED` |
| `POST /monitoring/schedules/{schedule_id}/run` | `MonitoringRunCreate(window_start,window_end)` | `SamplingRunResponse(purpose=retest)`，202 | Key+Hash；同问题集检查 | JWT+隔离 | `GEO_COMPARISON_INCOMPATIBLE` |
| `GET /campaigns/{campaign_id}/metrics` | `baseline_run_id,retest_run_id?,source_type?,provider?,platform?,model?` | `GEOMetricsResponse`，200 | 只读；参数哈希缓存 | JWT+隔离 | `GEO_COMPARISON_INCOMPATIBLE` |
| `POST /campaigns/{campaign_id}/reports` | `ReportCreate(run_ids,filters,format=csv\|json)` | `ReportJobResponse`，202 | Key+Hash；持久报告任务 | JWT+隔离 | `GEO_INVALID_REPORT_SCOPE` |
| `GET /reports/{report_id}` | 路径 ID | `ReportDetail(status,download_url?)`，200 | 只读；下载短 TTL | JWT+隔离 | `GEO_NOT_FOUND` |

浏览器凭据的创建和轮换复用现有受控凭据服务，不增加接收明文凭据并回显的普通业务端点。

## 10. 并发、幂等与任务恢复

| 场景 | 幂等键/唯一键 | 并发控制 | 恢复策略 |
|---|---|---|---|
| Snapshot 创建 | 成员 `snapshot_hash` | 事务内验证 Revision 状态与到期时间 | 唯一冲突返回已有 Snapshot |
| 人工导入 | `Idempotency-Key + file_hash + question_set_id` | 导入批次唯一约束 | 重放返回原 accepted/rejected 统计 |
| Sampling Run | `request_hash` | `queued -> running` 条件更新，worker 租约 | 租约过期重领；已有 Result 不重复写 |
| 浏览器账号 | Run request hash | 每 `user_id + platform + credential_ref` 分布式锁，并发 1 | `needs_user_action` 停止，授权后显式恢复 |
| 生成任务 | Snapshot hash + 有序 question IDs + 参数 hash | Job 租约；资产版本唯一约束 | 已生成版本直接复用，不重复扣费 |
| 审批 | resource version/If-Match | 状态条件更新 | 重复同决定返回原结果，冲突 409/412 |
| 发布 | `Idempotency-Key + request_hash` | 执行租约；渠道 post ID 唯一 | 可重试错误退避，未知结果进入人工确认而非成功 |
| 复测 | schedule + window + source hash | 唯一 request hash；窗口检查 | 返回已有 Run；禁止并行重叠窗口 |

worker 每次领取写入 `lease_owner/lease_expires_at/attempt_count`；外部调用前后均持久化状态。进程重启只会导致租约过期重领，不会丢失 Run、Result、Evidence、Job 或 Publication Execution。

## 11. 前端信息架构

### 11.1 入口与导航

前端只有一个受保护入口 `/geo/promotion`。同一工作台按 Campaign 恢复，提供五个视图：

| 视图 | 核心内容 | 主要操作 |
|---|---|---|
| 品牌知识 | 品牌 Profile、七类 Entry、Revision 审核、Source、Snapshot | 新修订、提交审核、批准/驳回、创建快照 |
| 可见度诊断 | frozen 问题集、来源配置、Run、结果和证据 | 冻结问题集、API 采样、人工导入、受控浏览器采样 |
| 内容生产 | 四种生成类型、Snapshot/问题选择、质量门 | 创建 Job、查看失败项、生成资产版本 |
| 内容资产 | 版本历史、审核、来源覆盖、发布执行 | 提交/处理审核、发布、人工发布确认 |
| 效果监测 | 基线/复测、五指标、来源筛选、报告 | 创建计划、触发复测、导出报告 |

### 11.2 Store 与恢复

- `useGeoPromotionStore` 只缓存服务端事实：当前 Campaign/Brand、Snapshot、Question Set、Run/Job 状态、资产和监测摘要。
- 刷新后使用 `campaign_id` 重新拉取详情与各视图摘要，不依赖 localStorage 伪造业务状态。
- 分页、弹窗、临时筛选和未提交表单保留组件局部状态。
- API DTO 保持 snake_case，统一使用主 API 客户端和认证/错误拦截器；不新增直接 axios 调用。
- 轮询只用于读取持久任务状态，离开页面不会取消服务端任务；支持指数退避和手动刷新。

### 11.3 空态与证据展示

- 没有 Run 显示“未测量”，指标值为 `null`，不显示 0% 暗示已测。
- Run 失败显示“采样失败”、错误码和重试入口；不生成随机值或沿用旧值。
- Result 无附件或不可解析时显示“无证据”，不进入指标分母。
- 每条结果展示来源标签、provider/model/platform、采样时间、问题、证据入口和方法说明。
- `generic_web_search` 固定显示“通用网页搜索观察”；浏览器固定显示“受控浏览器样本”；API 固定显示“API 模型样本”。

## 12. 安全与合规

### 12.1 用户隔离与授权

- 所有私有表直接含 `user_id`；repository 方法签名必须要求 user_id，禁止先按 ID 查询再在 service 判断归属。
- Campaign、Brand、知识、问题、Run、Result、Evidence、Asset、Publication 和 Report 的跨用户访问统一 404。
- 本期沿用现有用户/管理员角色：普通用户管理自己的资源，知识批准、平台级浏览器开关使用现有管理员能力；不扩展复杂组织权限。
- 附件下载由 API 授权后签发短期 URL；对象存储 bucket 不公开，storage key 不作为 URL 返回。

### 12.2 凭据与日志

- 模型 API Key、浏览器登录态和发布凭据只存于现有加密配置或受控凭据存储，使用主密钥/KMS envelope encryption 和可轮换 key version。
- 业务表仅保存 `credential_ref` 或配置哈希。API 只返回 `configured/enabled/last_verified`。
- 日志、异常、审计、事件和报告禁止包含 Cookie、Token、Authorization、密码、session/local storage、原始凭据和完整回答正文。
- 日志可记录 `request_id/user_id/resource_id/source_type/status/error_code/duration_ms/evidence_id`；用户 ID 在跨系统日志中可使用不可逆散列。
- 截图和回答附件继承用户隔离、静态加密、传输加密、内容哈希、保留期限和删除审计。

### 12.3 外部访问与浏览器约束

- URL 输入仅允许 HTTP(S)，拒绝环回、内网、链路本地和云 metadata 地址；每次重定向重新校验。
- Browser Adapter 仅能访问平台 allowlist，不能接受用户任意目标 URL，且每账号串行、常规限速。
- 每个平台上线前完成 ToS/合规清单、数据保留评估和管理员显式启用；平台规则变化时可独立关闭。
- CAPTCHA、二次验证或风控触发 `needs_user_action` 并立即停止；不实现规避能力。

### 12.4 限流与审计

- 建议初始限流：Sampling Run 创建 10/分钟/用户，人工导入 5/分钟/用户，浏览器 Run 2/分钟/账号，生成 10/分钟/用户，报告 5/分钟/用户；实际值配置化。
- 高成本写端点要求 Idempotency-Key；异常突发按 user_id、credential_ref 和来源分别熔断。
- 审计覆盖知识提交/审批/过期、Snapshot 创建、问题集冻结、采样创建/取消、浏览器开关、资产审核、发布确认、监测计划和报告导出。

## 13. 指标与报告

### 13.1 有效结果与未测量

`有效采样结果` 定义为 Result `status=succeeded`、问题属于目标 frozen Question Set、回答可解析、Evidence 完整且未被取消。`failed/cancelled/needs_user_action/unparseable` 全部排除；未核验事实只排除 fact_accuracy 的事实分母，不影响其他已解析字段。

若有效分母为 0，指标 API 返回 `value=null, measured=false, numerator=0, denominator=0`；前端显示“未测量”，禁止以 0% 替代。所有响应同时返回统计窗口、question set hash、过滤条件和排除计数。

### 13.2 五个指标公式

1. `mention_rate = 提及品牌的有效结果数 / 有效采样结果数`。`brand_mentioned=true` 进入分子。
2. `first_recommend_rate = 品牌排名为 1 的有效结果数 / 有效采样结果数`。只有回答存在可解析有序推荐列表时 rank 可赋值；未提及或无序回答不进分子但仍是有效分母。
3. `average_rank = 已提及且品牌排名可解析的有效结果排名和 / 已提及且排名可解析的有效结果数`。仅在已提及结果上求平均；无可解析排名时未测量。
4. `citation_rate = 含可解析引用的有效结果数 / 有效采样结果数`。引用必须来自回答中的可解析 URL/结构化 citation，不把网页搜索命中自动当作模型引用。
5. `fact_accuracy = 核验正确事实数 / 已核验事实总数`。`verified_fact_total=0` 的结果不进入该指标分母；未核验、失败和取消均排除。

### 13.3 分层与跨期比较

- API 必须支持按 `source_type`、provider、platform、model 以及统计窗口分层；默认不混合不同来源给出单一“真实模型”结论。
- 人工、API、浏览器可在同一报告并列展示，但分别给出分子、分母和排除数；`generic_web_search` 默认独立分组。
- 跨期比较必须具有相同 `question_set_id + version + set_hash`、相同来源过滤维度和不重叠统计窗口；否则返回 `409 GEO_COMPARISON_INCOMPATIBLE`。
- 变化量为 `retest.value - baseline.value`；任一周期未测量则 delta 为 null，不做补零或外推。
- 发布成功率另行定义为 `status=published 的执行数 / 进入终态的发布执行数`；`recorded_only` 进入分母但不进分子，`queued/publishing/awaiting_manual_confirmation` 未终态不进分母。

## 14. 迁移、兼容与回滚

### 14.1 迁移顺序

1. 增加 feature flags，全部默认关闭：knowledge、sampling API、browser per-platform、generation、monitoring。
2. 用同一 Alembic revision 创建新表、约束和索引；PostgreSQL 与 SQLite 分别执行 `upgrade` 验证。
3. 为已有 `GEOCampaign` 增加可空 brand_profile 关联，按用户和活动创建 Brand Profile，校验后改为非空唯一。
4. 将已有 GEO asset/version 关联字段以可空方式加入，只有新闭环生成的版本要求 Snapshot 和 question IDs 非空。
5. 遗留 `CitationTrack/CitationHistory` 以只读批次回填为 `generic_web_search/observed`，保存原记录 ID、迁移批次和方法说明；不得推断具体模型来源。
6. 新发布执行只接管新端点；旧 PublishRecord 保留只读映射。未配置、Adapter 缺失和无回执旧记录不得回填为 `published`。
7. 运行按用户计数、哈希、孤儿 FK、状态枚举和跨用户关联校验，通过后逐项启用 feature flag。

### 14.2 回滚原则

- 应用回滚优先关闭 feature flag、停止 worker 领取新任务，并保留全部事实、原始回答、Evidence、批准版本和审计。
- 数据库 downgrade 仅对尚未写入业务数据的可恢复 schema 对称执行；一旦存在业务数据，生产环境使用前向修复迁移，不删除表或列。
- 回滚期间 Run/Job/Publication 的 `queued/running/publishing` 统一停止领取并保留状态；恢复版本重新领取过期租约。
- 已创建 Snapshot、批准版本和 published 记录保持不可变；不得为了兼容旧客户端改写为旧成功状态。
- 回填批次保存 checkpoint 和源 ID，支持幂等重跑；回滚只撤销映射引用，不删除用户事实。

### 14.3 兼容策略

- 旧 GEO 分析/优化端点继续工作，但其内部评分不进入本设计真实采样指标。
- 旧品牌提及仅作为人工迁移候选；缺少附件、问题和批次时显示“遗留观察”，不得直接成为有效 Result。
- 旧 Citation 数据固定显示通用网页观察；旧发布记录的 success 只有经可核验渠道 ID/URL 回填审核后才可映射 published。

## 15. 测试与验收契约

本文档本身为设计交付，不表示生产能力已存在。后续实现必须执行 RED -> GREEN -> 真实表面 QA，并保留可复现证据。

### 15.1 自动化测试层级

| 层级 | 覆盖 | 命令基线 |
|---|---|---|
| 后端单元/集成 | repository 用户隔离、状态机、Adapter、指标、迁移 | `python -m pytest backend/tests/ -v` |
| SDK 回归 | 既有 GEO 分析与优化不退化 | `python -m pytest autograph-content-sdk/tests/ -v` |
| 前端单元 | Store 恢复、五视图、空态、来源标签、错误态 | `npm run test -- --run` |
| 前端构建 | DTO、路由、组件类型与构建 | `npm run build` |
| 浏览器流程 | 五视图主路径、刷新恢复、附件授权、响应式布局 | Playwright |
| 变更文件诊断 | Python/TypeScript 新文件 | `lsp_diagnostics` 逐文件零 error |

### 15.2 必须通过的验收场景

| 测试 ID | 场景 | 自动断言 | 真实表面 QA |
|---|---|---|---|
| `GEO-KB-001` | Snapshot 排除待审和过期 Revision | 成员只有 approved 且有效 Revision，哈希稳定 | 品牌知识视图不可勾选不合格修订 |
| `GEO-SEC-001` | 跨用户访问品牌与附件 | API 返回 404，签名 URL 不生成 | 两账号会话分别访问同 ID |
| `GEO-SRC-001` | API 标签不混淆消费者 App | source/label/provider/model 保持一致 | 诊断详情显示“API 模型样本” |
| `GEO-IMP-001` | 重复人工导入幂等 | 同哈希返回原 Run，不重复 Result | 重复上传显示原批次统计 |
| `GEO-BRW-001` | 浏览器凭据不出 API/日志 | DTO 与捕获日志均无敏感字段 | 配置页只显示三个状态字段 |
| `GEO-BRW-002` | CAPTCHA/风控转用户操作 | Run/Result 为 `needs_user_action` 且无重试 | 页面显示需用户操作，不显示成功 |
| `GEO-DIA-001` | 同题集三类采样分层 | API/人工/浏览器分别聚合，集合 hash 相同 | 来源筛选切换分子分母 |
| `GEO-GEN-001` | 无来源事实阻止审核 | 质量门返回 `GEO_UNSUPPORTED_FACT` | 内容生产视图定位失败段落 |
| `GEO-AST-001` | 批准版本不可变 | 更新返回 `GEO_VERSION_IMMUTABLE` | 编辑动作创建新版本 |
| `GEO-PUB-001` | 未配置渠道不返回成功 | 状态非 published，成功率不增加 | 资产页显示未配置/仅记录 |
| `GEO-MON-001` | 发布后同问题集复测 | set ID/version/hash 一致 | 效果监测并列显示基线与复测 |
| `GEO-MET-001` | 指标排除失败结果 | 五公式分母、null 和排除数正确 | 零有效结果显示“未测量” |
| `GEO-UI-001` | Dashboard 空数据无随机数 | Store 不生成默认指标 | 刷新和切换 Campaign 后仍为空态 |
| `GEO-REG-001` | 相邻 GEO/发布接口回归 | 既有测试全通过 | 旧分析和发布页面可打开 |

### 15.3 迁移与故障验收

- PostgreSQL 和 SQLite 均执行空库 upgrade、含旧数据 upgrade 和允许条件下的 downgrade。
- 模拟 worker 在 Run 中断、租约过期、重复领取，断言 Result 不重复且任务可恢复。
- 模拟供应商超时、429、5xx、内容拒绝、浏览器页面变化和对象存储失败，断言稳定错误状态和脱敏日志。
- 对每个私有 repository 执行 owner/non-owner 测试；对每个附件执行未授权、过期 URL 和 MIME 检查。
- 使用固定 fixture 验证五个公式，并覆盖分母为 0、部分核验、无排名、跨来源和不兼容问题集。

## 16. 风险与开放限制

| 风险/限制 | 已确定处理 |
|---|---|
| 模型输出随时间、区域、账号和供应商变化 | 每个 Result 保存时间、来源、模型、问题和证据；结论仅适用于该统计窗口 |
| API 模型与消费者端体验不同 | 标签强制分离，不允许语义升级 |
| 浏览器页面和平台规则变化 | 默认关闭、逐平台开关、allowlist、常规限速、显式失败和快速停用 |
| 人工导入可信度有限 | 保留操作者、批次、附件和行号，不推断真实性 |
| 事实核验可能不完整 | fact_accuracy 只以已核验事实为分母，未核验明确展示 |
| 发布渠道可能无同步回执 | 进入 awaiting_manual_confirmation/recorded_only，不计真实成功 |
| SQLite 与 PostgreSQL 部分索引能力不同 | 数据库约束配合 service 条件更新，并以双数据库集成测试锁定 |
| Evidence 可能包含敏感内容 | 用户隔离、加密、脱敏、保留期限和下载审计 |

本期没有待定产品决策：浏览器 Adapter 是否启用由管理员和用户授权共同决定；无法满足平台规则或证据要求时保持关闭或失败状态。任何未来来源、生成类型、状态或指标变更必须先更新本文档、迁移和测试契约。

## 17. 需求追踪与限制

### 17.1 五项功能追踪

| 需求 ID | 用户功能 | 设计章节 | 核心实体/状态 | API 表面 | 验收测试 |
|---|---|---|---|---|---|
| `GEO-F01` | 企业品牌知识库 | 5.1、6.2-6.3、7.1 | `GEOBrandProfile`、五个知识实体、approved Snapshot | brands、entries/revisions/sources/snapshots | `GEO-KB-001`、`GEO-SEC-001` |
| `GEO-F02` | 真实模型可见度诊断 | 5.2、6.4、7.2-7.3、8 | 五个采样实体、四种 source_type | question sets、sampling、manual imports、browser adapters | `GEO-SRC-001`、`GEO-DIA-001`、`GEO-BRW-002` |
| `GEO-F03` | GEO 内容生产 | 5.3、6.5、12 | Snapshot + question IDs、四种 generation_type | generation jobs | `GEO-GEN-001`、`GEO-AST-001` |
| `GEO-F04` | 审核与资产管理 | 5.4、7.4 | 五个资产主状态、不可变版本 | asset review、asset detail | `GEO-AST-001`、`GEO-SEC-001` |
| `GEO-F05` | 发布后监测 | 5.5、7.5、13 | 六个发布执行状态、同问题集复测、五指标 | publication、monitoring、metrics/reports | `GEO-PUB-001`、`GEO-MON-001`、`GEO-MET-001` |

### 17.2 契约不变量

1. 聚合关系恒为一个 `GEOCampaign` 关联一个 `GEOBrandProfile`，所有下游资源直接带 `user_id`。
2. Snapshot 只包含 approved 且未过期 Revision，创建后不可变；生成版本保存 Snapshot ID 和 hash。
3. Generation Job 必须绑定 `knowledge_snapshot_id + question_ids`，输出到既有 GEO asset/version 体系。
4. 复测必须冻结同一 Question Set 和可比较统计窗口；不兼容时拒绝计算差值。
5. 四种来源不互相提升可信等级，`generic_web_search` 永远只是网页观察。
6. Browser Adapter 默认关闭、逐平台启用、每账号并发 1；敏感凭据不进入业务 DTO、日志、审计或 Evidence metadata。
7. 只有 approved 资产版本可发布，只有发布执行 `published` 计入真实发布成功。
8. 指标必须返回分子、分母、排除数和未测量状态；不得生成随机数据或把失败补零。

### 17.3 范围限制

该契约仅覆盖本期五项功能，不包含自动建站、第一方公开页、视频成片、爆文复刻、151 家媒体、复杂 RBAC 或其他市场能力。真实采样代表特定来源、问题和时间窗口的可复核观察，不代表平台全量行为；发布、采样和优化均不构成推荐、排名、引用或收录承诺。
