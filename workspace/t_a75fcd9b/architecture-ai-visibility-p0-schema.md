# 配档 · AI Visibility P0 · 可抄 Schema / DDL / 错误码

> 配合 `architecture-ai-visibility-p0.md` 使用。本文档内容可**直接抄进代码**：
> - §A：4 张新表 DDL（SQLite/PG 兼容）+ SQLAlchemy 模型字段速查
> - §B：V-01～V-10 请求/响应 OpenAPI（JSON Schema 风格）
> - §C：`GEOErrorCode` 新增清单
> - §D：L2 人工核实 verify 端点契约
> - §E：QuotaFeature 改动清单
>
> 语言红线：本档所有字段名/description 已按 §10 约束编写，**不出现** Appearance Rate / Mention Rate / 「已被 AI 引用」等效表述。

---

## §A · 4 张新表（DDL 可抄）

> 类型兼容 SQLite（backend 默认）与 PostgreSQL。时间列均带时区（UTC）。`JSON` 列在 PG 为 JSONB、SQLite 为 TEXT（沿用仓库现有 JSON 列风格）。

### A-1 `geo_ai_trackers`

```sql
CREATE TABLE geo_ai_trackers (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(id),
    campaign_id       INTEGER NOT NULL REFERENCES geo_campaigns(id),
    brand_profile_id  INTEGER NOT NULL REFERENCES geo_brand_profiles(id),
    name              VARCHAR(200) NOT NULL,
    engines           JSON NOT NULL,                    -- {"schema_version":1,"engines":["own_model_api"]}
    location_code     INTEGER,
    language_code     VARCHAR(16),
    schedule_interval VARCHAR(16) NOT NULL DEFAULT 'weekly',
    enabled           BOOLEAN NOT NULL DEFAULT 1,
    next_run_at       DATETIME,
    last_run_id       INTEGER REFERENCES geo_sampling_runs(id),
    last_skip_reason  VARCHAR(64),
    created_at        DATETIME NOT NULL,
    updated_at        DATETIME NOT NULL,
    CONSTRAINT uq_ai_tracker_user_campaign_name UNIQUE (user_id, campaign_id, name),
    CONSTRAINT ck_ai_tracker_schedule_interval CHECK (schedule_interval IN ('daily','weekly','monthly'))
);
CREATE INDEX ix_ai_tracker_pickup ON geo_ai_trackers (user_id, enabled, next_run_at);
```

SQLAlchemy 字段速查（追加到 `geo_trusted_models.py`）：

```python
class GEOAITracker(Base):
    __tablename__ = "geo_ai_trackers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("geo_campaigns.id", ondelete="RESTRICT"), nullable=False)
    brand_profile_id = Column(Integer, ForeignKey("geo_brand_profiles.id", ondelete="RESTRICT"), nullable=False)
    name = Column(String(200), nullable=False)
    engines = Column(JSON, nullable=False)  # {"schema_version": 1, "engines": ["own_model_api"]}
    location_code = Column(Integer, nullable=True)
    language_code = Column(String(16), nullable=True)
    schedule_interval = Column(String(16), nullable=False, default="weekly")
    enabled = Column(Boolean, nullable=False, default=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="SET NULL"), nullable=True)
    last_skip_reason = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    __table_args__ = (
        UniqueConstraint("user_id", "campaign_id", "name", name="uq_ai_tracker_user_campaign_name"),
        Index("ix_ai_tracker_pickup", "user_id", "enabled", "next_run_at"),
        CheckConstraint("schedule_interval IN ('daily','weekly','monthly')", name="ck_ai_tracker_schedule_interval"),
    )
```

### A-2 `geo_ai_tracker_prompts`

```python
class GEOAITrackerPrompt(Base):
    __tablename__ = "geo_ai_tracker_prompts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    tracker_id = Column(Integer, ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False)
    question_id = Column(Integer, ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False)
    topic = Column(String(100), nullable=False, default="General")
    branded = Column(Boolean, nullable=False, default=False)
    paused = Column(Boolean, nullable=False, default=False)
    archived = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    __table_args__ = (
        UniqueConstraint("user_id", "tracker_id", "question_id", name="uq_ai_tracker_prompt"),
        Index("ix_ai_tracker_prompt_active", "user_id", "tracker_id", "paused", "archived"),
    )
```

### A-3 `geo_ai_observations`（物理表；裁决见主文档 ADR-001）

```python
class GEOAIObservation(Base):
    __tablename__ = "geo_ai_observations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    tracker_id = Column(Integer, ForeignKey("geo_ai_trackers.id", ondelete="RESTRICT"), nullable=False)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    prompt_id = Column(Integer, ForeignKey("geo_ai_tracker_prompts.id", ondelete="RESTRICT"), nullable=False)
    question_id = Column(Integer, ForeignKey("geo_questions.id", ondelete="RESTRICT"), nullable=False)
    result_id = Column(Integer, ForeignKey("geo_sampling_results.id", ondelete="SET NULL"), nullable=True)
    engine = Column(String(64), nullable=False, default="own_model_api")
    status = Column(String(24), nullable=False, default="pending")  # pending/completed/failed
    answer_status = Column(String(16), nullable=True)  # answered/no_answer
    brand_mentioned = Column(Boolean, nullable=True)   # 判定快照（completed+answered 时布尔）
    brand_rank = Column(Integer, nullable=True)
    citation_count = Column(Integer, nullable=False, default=0)
    parse_quality = Column(String(16), nullable=False, default="none")  # structured/fallback/unknown/none
    parser_version = Column(String(64), nullable=False, default="ai-visibility-v1")
    collected_at = Column(DateTime(timezone=True), nullable=True)
    error = Column(String(64), nullable=True)
    verification_status = Column(String(24), nullable=False, default="unverified")
    verification_evidence_url = Column(String(1000), nullable=True)
    verification_note = Column(Text, nullable=True)
    verification_platform = Column(String(100), nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    __table_args__ = (
        UniqueConstraint("user_id", "run_id", "prompt_id", "engine", name="uq_ai_observation_run_prompt_engine"),
        Index("ix_ai_observation_run_status", "user_id", "run_id", "status"),
        Index("ix_ai_observation_tracker_time", "user_id", "tracker_id", "collected_at"),
        CheckConstraint("status IN ('pending','completed','failed')", name="ck_ai_observation_status"),
        CheckConstraint("answer_status IS NULL OR answer_status IN ('answered','no_answer')", name="ck_ai_observation_answer_status"),
        CheckConstraint("verification_status IN ('unverified','user_verified','rejected')", name="ck_ai_observation_verification_status"),
        CheckConstraint("parse_quality IN ('structured','fallback','unknown','none')", name="ck_ai_observation_parse_quality"),
        CheckConstraint("brand_rank IS NULL OR brand_rank > 0", name="ck_ai_observation_rank"),
    )
```

### A-4 `geo_ai_sources`

```python
class GEOAISource(Base):
    __tablename__ = "geo_ai_sources"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    observation_id = Column(Integer, ForeignKey("geo_ai_observations.id", ondelete="RESTRICT"), nullable=False)
    run_id = Column(Integer, ForeignKey("geo_sampling_runs.id", ondelete="RESTRICT"), nullable=False)
    url = Column(String(1000), nullable=False)
    domain = Column(String(253), nullable=False)
    title = Column(String(500), nullable=True)
    position = Column(Integer, nullable=True)
    ownership = Column(String(16), nullable=False, default="other")  # own/competitor/other
    detected_by = Column(String(16), nullable=False, default="model_report")  # model_report/text_fallback
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    __table_args__ = (
        UniqueConstraint("user_id", "observation_id", "url", name="uq_ai_source_observation_url"),
        Index("ix_ai_source_observation", "user_id", "observation_id"),
        Index("ix_ai_source_domain", "user_id", "domain"),
        Index("ix_ai_source_ownership", "user_id", "ownership"),
        CheckConstraint("ownership IN ('own','competitor','other')", name="ck_ai_source_ownership"),
    )
```

### A-5 Alembic 迁移骨架

```python
# backend/alembic/versions/2026_11_13_geo_ai_visibility_p0.py
revision = "geo_ai_visibility_p0_v1"
down_revision = "unify_generated_content_v1"   # 当前唯一 head（alebmc heads 实测）
branch_labels = None
depends_on = None

def upgrade() -> None:
    # 顺序：geo_ai_trackers → geo_ai_tracker_prompts → geo_ai_observations → geo_ai_sources
    # 每个 op.create_table 对应 §A-1~A-4 的列/约束/索引（含 alter_tables for indexes on SQLite? 不需要——
    # 新表直接 create_table 里带 Index 即可；SQLite 在线 DDL 的 batch 模式仅针对已有表）。
    pass  # 实现：按 §A-1~A-4 写 op.create_table(...) 各两个参数表（columns 与 constraints）

def downgrade() -> None:
    op.drop_table("geo_ai_sources", if_exists=True)
    op.drop_table("geo_ai_observations", if_exists=True)
    op.drop_table("geo_ai_tracker_prompts", if_exists=True)
    op.drop_table("geo_ai_trackers", if_exists=True)
```

> 注：仅建新表，不涉及既有表 alter；`render_as_batch=True`（env.py L121）对纯建表无影响。downgrade 为 drop（功能未发布，无数据保留语义）。

---

## §B · V-01～V-10 OpenAPI（可抄）

> 通用：所有响应沿用 `BaseResponse(success, message, data, error_code, request_id)`；错误响应 `error(status, message, error_code)`（`geo_promotion_support`）。以下只描述 `data` 载荷。所有端点带 `get_current_user`。

### V-01 `POST /api/v1/geo-promotion/ai-trackers`

请求：

```json
{
  "campaign_id": 12,
  "brand_profile_id": 3,
  "name": "Q3 核心词追踪",
  "question_set_id": 45,
  "engines": ["own_model_api"],
  "schedule_interval": "weekly"
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| campaign_id | int | ✅ | 属当前用户，否则 404 |
| brand_profile_id | int | ❌ | 缺省取 campaign.brand_profile_id；给定属当前用户 |
| name | string(1..200) | ✅ | 同 campaign 重名 → 409 |
| question_set_id | int | ✅ | 属当前用户且属 campaign，否则 404/409 |
| engines | string[] | ❌ | 默认 `["own_model_api"]`；含 P0 不支持值 → 422 |
| schedule_interval | "daily"/"weekly"/"monthly" | ❌ | 默认 weekly |

响应 201（data）：

```json
{
  "tracker": {
    "id": 101, "campaign_id": 12, "brand_profile_id": 3, "name": "Q3 核心词追踪",
    "engines": ["own_model_api"], "location_code": null, "language_code": null,
    "schedule_interval": "weekly", "enabled": true, "next_run_at": "2026-11-20T14:00:00Z",
    "last_run_id": null, "last_skip_reason": null,
    "created_at": "2026-11-13T14:00:00Z", "updated_at": "2026-11-13T14:00:00Z"
  },
  "created": 8
}
```

- `created` = 本次从问题集 active questions 生成的 prompt 数。
- 创建时 `next_run_at = now + 1 interval`（weekly=7d，daily=1d，monthly=30d）。

### V-02 `GET /api/v1/geo-promotion/ai-trackers`

query：`limit`(1..100, 默认20)、`offset`(>=0, 默认0)、`campaign_id?`

响应 200（data）：

```json
{
  "trackers": [{"<GeoAITrackerOut 同 V-01.tracker>"}],
  "total": 3, "limit": 20, "offset": 0
}
```

### V-03 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}`

响应 200（data）：

```json
{
  "configured": true,
  "tracker": {"<V-01.tracker>"},
  "topics": ["General"],
  "prompts": [
    {"id": 11, "question_id": 201, "text": "最佳 CRM 是什么？", "topic": "General",
     "branded": false, "paused": false, "archived": false}
  ],
  "brands": [
    {"name": "Acme", "domain": "acme.com", "own": true,
     "aliases": ["Acme 科技"], "website_url": "https://acme.com"}
  ],
  "engines": ["own_model_api"],
  "recent_runs": [
    {"id": 88, "status": "succeeded", "trigger": "manual", "expected": 8,
     "completed": 8, "failed": 0, "pending": 0, "created_at": "2026-11-13T13:00:00Z"}
  ]
}
```

- `configured` = 有 active prompt 且 engines 非空。
- prompts 的 `text` 来自 `GEOQuestion.question_text`（只读展示）。
- 跨用户/不存在 → 404 `GEO_NOT_FOUND`。

### V-04 `PATCH /api/v1/geo-promotion/ai-trackers/{tracker_id}`

请求：

```json
{
  "enabled": false,
  "engines": ["own_model_api"],
  "schedule_interval": "daily",
  "prompt_patches": [{"question_id": 201, "topic": "CRM", "paused": false, "archived": false}]
}
```

响应 200（data）：`{"tracker": {...}, "updated": 1, "skipped": 0}`

- `updated` = 成功 patch 的 prompt_patches 数；`skipped` = 无效/未变化的条数。
- `engines` 不能置空（→ 409 `GEO_AI_TRACKER_INVALID_STATE`）。

### V-05 `POST /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs`

请求：

```json
{"purpose": "ad_hoc", "max_cost": 1.5}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| purpose | "ad_hoc" | ❌ | P0 仅 ad_hoc（manual 触发）；baseline/retest 由调度 worker 填 |
| max_cost | number | ❌ | **本轮仅记录不强制**（成本上限属 V-11 范畴；字段预留但不产生行为） |

响应 202（data）：

```json
{
  "run": {"id": 95, "status": "queued", "purpose": "ad_hoc",
          "total_count": 8, "created_at": "2026-11-13T14:10:00Z"}
}
```

- 预检：无 active prompts / engines 空 → 409 `GEO_AI_TRACKER_NOT_CONFIGURED`；已有 queued/running run → 409 `GEO_AI_TRACKER_RUN_IN_PROGRESS`；问题集未冻结 → 409 `GEO_SAMPLING_INVALID_STATE`（复用 `GEOSamplingService.create_run` 语义）。
- 配额：`Depends(require_quota(QuotaFeature.AI_VISIBILITY_SAMPLE))`（§E）。
- 副作用：创建 `GEOSamplingRun`（config_snapshot 带 `ai_visibility.tracker_id`）+ 预建 pending `geo_ai_observations`。

### V-06 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs`

query：`limit/offset`

响应 200（data）：

```json
{
  "runs": [
    {"id": 95, "status": "queued", "trigger": "manual",
     "expected": 8, "completed": 0, "failed": 0, "pending": 8,
     "created_at": "2026-11-13T14:10:00Z"}
  ],
  "total": 1, "limit": 20, "offset": 0
}
```

- `trigger` 映射：purpose baseline→"baseline"、retest→"scheduled"、ad_hoc→"manual"。
- `expected/completed/failed/pending` 按该 run 的观测行统计。

### V-07 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/results`

query：`engine?`、`topic?`、`brand_scope?`(默认 `all`，取值 `neutral/branded/all`)

响应 200（data）：

```json
{
  "rows": [
    {
      "id": 501, "run_id": 95, "prompt_id": 11,
      "prompt": "最佳 CRM 是什么？", "topic": "General", "branded": false,
      "engine": "own_model_api", "status": "completed",
      "answer_status": "answered",
      "brands": [
        {"name": "Acme", "domain": "acme.com", "own": true,
         "mentioned": true, "cited": false, "first_mention_offset": 42, "verification": "unverified"}
      ],
      "citation_count": 0, "collected_at": null, "error": null
    }
  ],
  "coverage": {"expected": 8, "completed": 8, "no_answer": 0, "failed": 0, "pending": 0},
  "summaries": [
    {"name": "Acme", "domain": "acme.com", "own": true,
     "answers": 8, "mentions": 6, "citations": 0,
     "position_total": 3, "position_count": 3}
  ]
}
```

- `brands[].mentioned/cited`：布尔；`verification` 字段展示三态。
- `brands[].cited` = `citation_count > 0`（有自有域来源）。
- `first_mention_offset` 来自 §4.6 轻量 span 匹配器（仅展示）。
- `brand_scope=neutral` 过滤 `branded=false`；`branded` 过滤 `branded=true`；`all` 不过滤。
- `summaries` 只汇总**answered** 行（mentioned/cited 以覆盖后值计）。

### V-08 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/answers/{observation_id}`

响应 200（data）：

```json
{
  "observation": {"<V-07.row 单行>"},
  "answer_text": "……完整回答（来自 GEOSamplingResult.answer_text，不复制）……",
  "sources": [
    {"id": 701, "url": "https://example.com/p1", "domain": "example.com",
     "title": "示例页面", "position": 1, "ownership": "other"}
  ],
  "brand_mentions_spans": [{"start": 42, "end": 46}]
}
```

### V-09 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/runs/{run_id}/sources`

query：`group_by?`(默认 `url`，取值 `url/domain`)、`ownership?`(默认 `all`，`own/competitor/other`)

响应 200（data）：

```json
{
  "rows": [
    {"id": 701, "url": "https://example.com/p1", "domain": "example.com",
     "title": "示例页面", "position": 1, "ownership": "other"}
  ],
  "total": 3
}
```

- `group_by=domain` 时按 domain 去重（返回 domain 维度行：取该 domain 首个 url/title，无 position——`position=null`）。

### V-10 `GET /api/v1/geo-promotion/ai-trackers/{tracker_id}/trend`

query：`days?`(7/28/90，默认 7)

响应 200（data）：（字段名按需求 §3.2 `GeoAITrendOut`；`change` 仅 comparable 时非 null）

```json
{
  "days": 7,
  "comparison": "comparable",
  "current": {"start": "2026-11-06T00:00:00Z", "end": "2026-11-13T00:00:00Z",
              "coverage": {"runs": 1, "expected": 8, "answered": 8, "no_answer": 0, "failed": 0}},
  "previous": {"start": "2026-10-30T00:00:00Z", "end": "2026-11-06T00:00:00Z",
               "coverage": {"runs": 1, "expected": 8, "answered": 7, "no_answer": 1, "failed": 0}},
  "mentions": {"current": 62.5, "previous": 50.0, "change": 12.5,
               "matched_cells": 8, "current_cells": 8, "previous_cells": 8},
  "citations": {"current": 0.0, "previous": 0.0, "change": 0.0,
                "matched_cells": 8, "current_cells": 8, "previous_cells": 8},
  "engines": [
    {"engine": "own_model_api",
     "mentions": {"current": 62.5, "previous": 50.0, "change": 12.5, "matched_cells": 8, "current_cells": 8, "previous_cells": 8},
     "citations": {"current": 0.0, "previous": 0.0, "change": 0.0, "matched_cells": 8, "current_cells": 8, "previous_cells": 8}}
  ],
  "runs": [
    {"run_id": 95, "created_at": "2026-11-13T14:10:00Z",
     "mention_rate": 62.5, "citation_rate": 0.0,
     "coverage": {"runs": 1, "expected": 8, "answered": 8, "no_answer": 0, "failed": 0}}
  ]
}
```

- `comparison` 状态机与门禁见主文档 §6.4。
- `runs[].mention_rate/citation_rate` 为**内部数值字段**（schema description 写「该 run 的品牌提及比例/引用来源比例」，不出现 Mention Rate 字面量）。

---

## §C · `GEOErrorCode` 新增（追加到 `backend/schemas/geo_trusted.py` L23 类尾）

```python
    # ── AI Visibility 追踪（2026-11-13 新增）──
    AI_TRACKER_CONFLICT = "GEO_AI_TRACKER_CONFLICT"                    # 409 同 campaign 重名 / prompt 重复绑定
    AI_TRACKER_NOT_CONFIGURED = "GEO_AI_TRACKER_NOT_CONFIGURED"        # 409 无 active prompts / engines 空即发起 run
    AI_TRACKER_RUN_IN_PROGRESS = "GEO_AI_TRACKER_RUN_IN_PROGRESS"      # 409 已有 queued/running run
    AI_TRACKER_INVALID_STATE = "GEO_AI_TRACKER_INVALID_STATE"          # 409 其余状态机冲突
    AI_VISIBILITY_UNSUPPORTED = "GEO_AI_VISIBILITY_UNSUPPORTED"        # 422 engines/location/language 用了 P0 不支持枚举
    AI_OBSERVATION_INVALID = "GEO_AI_OBSERVATION_INVALID"              # 422 L2 标注状态非法 / user_verified 缺证据
```

复用不新增：`GEO_NOT_FOUND`（404 跨用户/不存在）、`GEO_SAMPLING_INVALID_STATE`（问题集未冻结）、`GEO_CREDENTIAL_NOT_CONFIGURED`（模型供应商未配置）、`GEO_IDEMPOTENCY_CONFLICT`（幂等键冲突）。401 由认证层统一，不加码。

---

## §D · L2 人工核实 verify 端点

```
POST /api/v1/geo-promotion/ai-trackers/observations/{observation_id}/verify
```

请求：

```json
{
  "status": "user_verified",
  "evidence_url": "https://chatgpt.com/...",
  "evidence_note": "在 ChatGPT 回答中看到品牌名位列第 3",
  "platform_label": "ChatGPT"
}
```

校验规则：

| 规则 | 结果 |
|---|---|
| `status ∈ {unverified, user_verified, rejected}` | 否则 422 `GEO_AI_OBSERVATION_INVALID` |
| `status=user_verified` 时 `evidence_url` 或 `evidence_note` 至少一个 | 否则 422（对齐 `citation_tracker.py` L981） |
| observation 属于当前用户（join tracker） | 否则 404 `GEO_NOT_FOUND` |

响应 200（data）：

```json
{
  "observation_id": 501,
  "verification_status": "user_verified",
  "verification_platform": "ChatGPT",
  "verification_evidence_url": "https://chatgpt.com/...",
  "verification_note": "在 ChatGPT 回答中看到品牌名位列第 3",
  "verified_at": "2026-11-13T15:00:00Z"
}
```

读取/趋势覆盖规则：`user_verified` → mentioned/cited=true；`rejected` → false；`unverified` → 解析快照值（主文档 §7.1）。

---

## §E · QuotaFeature 改动清单

| 文件 | 改动 |
|---|---|
| `backend/services/quota_engine.py` L111–127 | 枚举加 `AI_VISIBILITY_SAMPLE = "ai_visibility_sample"` |
| `backend/services/quota_engine.py` L135–190 | `_DEFAULT_PLAN_LIMITS` 四档各加 `"ai_visibility_sample": -1`（-1 = 不限；与现状采样无强制闸一致，**不引入新档位数字**） |
| 仓库根 `pricing.json` L327–391 | `quota_features.enum` 加 `"ai_visibility_sample"`；`by_plan` 各档加 `"ai_visibility_sample": null`（null = 定稿未规定 → 沿用 quota_engine 存量默认） |
| `backend/routers/geo_ai_visibility.py` V-05 | `quota: QuotaInfo = Depends(require_quota(QuotaFeature.AI_VISIBILITY_SAMPLE))` |
| `backend/workers/geo_ai_visibility_worker.py` | 触发前 check；不足 → `last_skip_reason="INSUFFICIENT_CREDITS"` + 推进 next_run_at（对齐 OpenSEO Q-02） |

禁止：复用 `eeat_analyze` / `core_eeat_audit`（硬约束）；复用旧 `GEOQuotaService.QUOTA_TYPES["sampling"]`（非 QuotaFeature 体系）。档位数值未定稿前**不得在 pricing.json 写入任何非 null 数值**（不编造）。