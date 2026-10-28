# 设计：generated_content / generated_contents 内容表统一（BUG-040）

- 日期：2026-10-17
- 状态：已实施（fix/content-table-unify，BUG-040）
- 相关：QA R5 BUG-026（补建 generated_contents）、BUG-033（document_versions 外键改指 generated_contents）

## 1. 背景

仓库中存在两张"生成内容"表，名称只差一个 `s`，由不同模块各自读写，数据互不相通：

| 表 | ORM 模型 | 来源 |
|---|---|---|
| `generated_content` | `GeneratedContent`（`models/db_models.py:120`） | `initial_schema` 起就存在，内容管理 / 发布 / Agent 草稿使用 |
| `generated_contents` | `GeneratedContentRecord`（`models/db_models.py:147`） | 代码早已在用，但直到 QA R5 BUG-026 才由迁移 `2026_10_17_generated_contents_table.py` 补建；AI 生成 / 统计 / 推荐 / 版本使用 |

结果：用户在"AI 生成"里产出的内容，在"内容管理"列表、标签、发布里看不到；仪表盘不同卡片的数字来自不同表。

## 2. 现状引用清单（不含 tests/、alembic/、legacy scripts/ 与 migrations/）

### 2.1 `generated_content`（单数）

| 位置 | 用途 |
|---|---|
| `routers/content.py` 详情 / 删除 / 生成写入 / `GET /list`（筛选版）/ `PUT /contents/{id}/tags` 归属校验 | 内容管理 CRUD、标签 |
| `routers/publishing.py:83,222,344,504` | 发布时读正文；发布记录列表 LEFT JOIN |
| `routers/ai_generation.py:486,505`（`/stats`、今日数） | **读单数表，但同一 router 的生成写的是复数表 → 统计永远偏差** |
| `routers/user_profile.py:387` | 用户"已创建内容数" |
| `routers/geo_dashboard.py:54,142-157` | GEO 仪表盘总数、按 content_id 拉正文重跑分析 |
| `services/agent/tools/write/save_draft.py:93` | Agent 保存草稿 |
| `models/db_models.py` `PublishRecord.content_id` FK → `generated_content.id`；`User.generated_content` 关系 | 外键 / 关系 |
| `content_tag_relations.content_id`（无 FK，语义指单数表） | 标签关联 |
| `routers/geo_eeat.py:60-61` | 字段描述（source=generated_content） |

### 2.2 `generated_contents`（复数）

| 位置 | 用途 |
|---|---|
| `routers/ai_generation.py:178,395,402,446,551,557,585,609,628` | AI 生成写入、列表、详情、删除、草稿版本 |
| `repositories/content_repository.py`（8 处）、`repositories/simple_content_repository.py`（6 处） | 仓储层 CRUD |
| `routers/statistics.py`（10 处，含 `JOIN generated_contents gc ON pr.content_id = gc.id`） | 用户统计；**用复数表 id JOIN publish_records，而 publish_records 存的是单数表 id → 关联错位** |
| `services/recommendation_service.py`（6 处） | 推荐、质量平均（JOIN content_statistics） |
| `services/version_service.py:290` | 版本恢复回写 |
| `routers/config_modules/system.py:70` | 系统信息内容总数 |
| `document_versions.content_id` FK、`content_versions` / `version_comparisons` / `content_statistics` 的 content_id（语义） | 版本 / 统计 |

前端无需区分：前端只调 `/api/v1/content/*`（单数表）与 `/api/v1/ai-generation/*`（复数表）两组接口。

## 3. 结构差异

| 列 | generated_content | generated_contents | 说明 |
|---|---|---|---|
| id, user_id, title, content, summary, tags, platform, content_type, style, status, source_data_ids, word_count, created_at, updated_at | ✔ | ✔ | 共有 |
| user_id / title / content 约束 | NOT NULL，user_id FK users | 均可空，无 FK | 复数表更宽松 |
| target_platform, keywords, extracted_keywords, generation_params | — | ✔ | 复数独有 |
| char_count, sentence_count, paragraph_count | — | ✔ | 复数独有 |
| quality_score, quality_details, seo_score, seo_details | — | ✔ | 复数独有 |
| is_deleted（软删） | — | ✔ | 复数独有 |
| status 取值 | draft / published / pending | 还有 completed | 需映射 |

结论：**复数表是单数表的超集**（除 NOT NULL/FK 约束外）。

## 4. 方案

### A. 合并为一张表（推荐目标：保留 `generated_contents`）
把单数表数据复制进复数表，所有代码改用复数表，单数表最终删除（或改名备份）。
- 优点：彻底消除数据割裂；复数表列更全；版本/统计/推荐外键已指向复数表。
- 缺点：需要 id 重映射（两表 id 序列独立会冲突），涉及 publish_records、content_tag_relations、geo 等引用改写；改动面 ~10 个文件。

### B. 视图 / 兼容层
保留一张物理表，另一张改为 VIEW（`CREATE VIEW generated_content AS SELECT ... FROM generated_contents`），或在仓储层统一入口。
- 优点：代码短期不必全改。
- 缺点：SQLite 视图不可写（需 INSTEAD OF 触发器），PG 简单视图可写但 NOT NULL/默认值语义不同；ORM 模型 `GeneratedContent` 与 FK `publish_records.content_id → generated_content.id` 无法指向视图；隐藏问题而非解决。只适合作为方案 A 的过渡期。

### C. 保持两表
仅修正明显错位（`ai_generation /stats` 改读复数表、`statistics` JOIN 改用单数表）。
- 优点：改动最小。
- 缺点：用户可见的"两个世界"依旧存在；新功能继续分裂；外键语义继续混乱。

## 5. 推荐计划（方案 A，分 4 步、可逐步发布）

**步骤 0（前置，可立即做，独立小 PR）**：修正两个已知错位——`ai_generation` `/stats` 改读 `generated_contents`（同时把 `date('now')` 换成可移植写法）、`statistics.py` 与 publish_records 的 JOIN 改为与 `PublishRecord` 外键一致。

**步骤 1：迁移 `unify_generated_content_v1`（增量、可重复执行）**
1. 在 `generated_contents` 增加 `legacy_content_id INTEGER NULL UNIQUE`（来源追踪 + 幂等键）。
2. 复制数据：
   ```sql
   INSERT INTO generated_contents (user_id, title, content, summary, tags, platform, content_type, style,
          status, source_data_ids, word_count, created_at, updated_at, is_deleted, legacy_content_id)
   SELECT user_id, title, content, summary, tags, platform, content_type, style,
          status, source_data_ids, word_count, created_at, updated_at, 0, id
   FROM generated_content gc
   WHERE NOT EXISTS (SELECT 1 FROM generated_contents x WHERE x.legacy_content_id = gc.id);
   ```
3. 重映射引用（通过 `legacy_content_id` 关联）：
   - `publish_records.content_id`、`content_tag_relations.content_id`、geo 相关表中指向单数表的 content_id：
     `UPDATE t SET content_id = (SELECT id FROM generated_contents WHERE legacy_content_id = t.content_id) WHERE ...`
   - 为避免重复执行时二次映射，增加 `publish_records.content_ref_migrated` 标记列，或把映射结果先写入临时映射表 `content_id_map(old_id, new_id)` 并仅对未映射行执行。
4. 外键：`publish_records.content_id` FK 改指 `generated_contents.id`（PG：drop/add `NOT VALID` 后 `VALIDATE CONSTRAINT`；SQLite：batch 重建，参照 `2026_10_17_document_versions_fk.py`）。
5. 单数表**不删除**，改名 `generated_content_legacy_20261017`（只读备份）。

**步骤 2：代码切换**（一个 PR）
- `routers/content.py`、`publishing.py`、`user_profile.py`、`geo_dashboard.py`、`ai_generation.py /stats`、`save_draft.py` 全部改读写 `generated_contents`；列表过滤 `is_deleted = 0`。
- 模型：删除 `GeneratedContent`（或指向新表名），`User.generated_content` 关系与 `PublishRecord` FK 改为 `GeneratedContentRecord`。
- status 统一：`completed` 视为 `draft`（或前端增加 completed 文案）。
- 扩展 `tests/schema/` 扫描：禁止出现 `\bgenerated_content\b` 的原始 SQL（回归守卫）。

**步骤 3：观察期（1–2 个迭代）后清理**
删除 `generated_content_legacy_*`、`legacy_content_id` 保留或删除视需要。

## 6. 风险

| 风险 | 缓解 |
|---|---|
| id 冲突 / 前端缓存的旧 id 失效（书签、外链、发布记录） | 通过 `legacy_content_id` 保留旧 id；可在 `/content/{id}` 增加"旧 id → 新 id"回退查找一个版本 |
| 重映射重复执行导致错误关联 | 映射表 + 幂等条件；迁移在事务内执行（PG），SQLite 单连接 |
| 复数表约束更宽松，合并后 NULL 数据流入 | 复制时数据来自 NOT NULL 表，不引入新 NULL；后续可在复数表加 NOT NULL（单独迁移） |
| 统计数字变化（两表合并后计数上升） | 发布说明中提示；切换前后对比报表 |
| 外部脚本 / BI 直接查单数表 | 观察期内保留改名备份表；可临时提供只读视图 `generated_content` |
| 大表复制耗时 | 当前数据量小（单租户级）；必要时分批 `WHERE id BETWEEN` |

## 7. 回滚

- 步骤 1 迁移 downgrade：将改名备份表改回 `generated_content`；按映射表把 `publish_records` / `content_tag_relations` 的 content_id 改回旧 id；删除 `legacy_content_id` 来源的复制行（`DELETE FROM generated_contents WHERE legacy_content_id IS NOT NULL AND <创建于迁移之后无更新>`）；FK 恢复。
- 步骤 2 代码可单独 revert（步骤 1 后两表数据都在：备份表 + 复数表）。
- 迁移前强制备份：PG `pg_dump -t generated_content -t generated_contents -t publish_records -t content_tag_relations`；SQLite 复制库文件。

## 8. 工作量估计

| 项 | 估时 |
|---|---|
| 步骤 0 错位修正 + 测试 | 0.5 人日 |
| 步骤 1 迁移（两种方言）+ 往返测试 + 旧库副本演练 | 1.5 人日 |
| 步骤 2 代码切换（~10 文件）+ 端点测试 + 扫描守卫 | 1.5–2 人日 |
| 前端核对（状态文案、列表来源） | 0.5 人日 |
| 观察期与清理迁移 | 0.5 人日 |
| **合计** | **约 4.5–5 人日** |
