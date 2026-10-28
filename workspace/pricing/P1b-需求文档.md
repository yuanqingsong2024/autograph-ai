# P1b 需求文档 — 额度拦截完整落地

> 状态：定稿（PM 诗韵，2026-10-27，P1a 收口后）
> 输入：决策 16/20/21/22/23/24/25/26 + 架构文档 §6/§7 + P1a-实现契约.md
> 下游：@backend / @frontend / @qa 只看本文即可动手

---

## 0. 范围总览

P1b 完成 P1 剩余额度拦截（频次型 + 关键词存量）+ 批量发布 B 根治 + 定价页文案定稿。**不包含**：P0.5 鉴权加固（78 路由，独立阶段）、Open API（P2）、api_access 对外文案（P2 前置）。

| # | 事项 | 优先级 | 关键输入 |
|---|---|---|---|
| 1 | 频次型额度真实生效（AI 生成 / 网站审计） | P0 | 决策 20/24；pricing.json 限额 |
| 2 | quota_usage 表 + 迁移 | P0 | 决策 24 + 指挥官两条约束 |
| 3 | 关键词归属链（saved_keywords） | P0 | 决策 21/25；复用 org_context.get_user_org_by_db |
| 4 | 批量发布 B 根治 | P1 | 决策 11/13/22；batch_publish.py:169 已就位 |
| 5 | Pricing.vue 额度权益文案定稿 | P1 | 决策 26；与 error-handler 升级引导一致 |
| 6 | 裸 HTTPException 补 data（全站错误体统一） | P2 | 架构 §6.7；main.py:476 |

---

## 1. 频次型额度真实生效（AI 生成 / 网站审计）

### 1.1 限额（Daniel 定稿，pricing.json 实读）

| plan | max_ai_generation_per_month | max_website_audit_per_month |
|---|---|---|
| free | 30 | 1 |
| pro | 1000 | -1 |
| agency | 5000 | -1 |
| enterprise | -1 | -1 |

> 注意：pricing.json `limits` 键名 = `max_ai_generation_per_month`（非 ai_generation）；`quota_features.by_plan` 用 `ai_generation` 枚举名。**key 映射层必须走架构 §3 的映射表，禁止硬编码。**
>
> ✅ **运行时限额源确认（指挥官实跑 445a43ca）**：`quota_engine.py:158-188 _load_pricing_derived_limits()` 从 pricing.json `quota_features.by_plan` 派生，`:219 PLAN_LIMITS = _load_plan_limits()` → **运行时 free ai_generation=30 ✅ website_audit=1 ✅（与上表一致，无双源冲突）**。`_DEFAULT_PLAN_LIMITS` 仅回落兜底值，非权威，勿据此改代码或定价。启动自检 `validate_plan_limits()`/`run_quota_self_check()`（quota_engine.py:530-585）已含 pricing.json 键对齐 fail-fast ✅ 无需新增。

### 1.2 拦截点（唯一，接线已存在——指挥官实跑确认）

| 维度 | 唯一拦截点 | 现状 |
|---|---|---|
| AI 生成 | `backend/routers/ai_generation.py:62` `Depends(require_quota(QuotaFeature.AI_GENERATION))` | ✅ **已接**（指挥官实跑确认值正确：free 30/audit 1 等来自 pricing.json 派生） |
| 网站审计 | `backend/routers/geo_audit.py:84` + `website_audit.py:154`（均 `require_quota`） | ✅ **已接**（指挥官实跑确认，修正此前「未接」误判） |
| 关键词存量 | `seo_keywords.py:68`（P1b 新增拦截点） | ❌ 待接（P1b） |

> ⚠️ **接线不是 P1b 事项 1 的内容**（已存在且值正确）。P1b 事项 1 = **错误契约三缺口修复**（见 §1.6）+ quota_usage 持久化权威源（§2）。

### 1.3 错误契约（复用契约 8 档，不新造码）

| 路径 | 错误码 | 状态码 | 文案模板 |
|---|---|---|---|
| 频次额度用尽 | `PLAN_QUOTA_EXCEEDED` | 429 | `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。` |
| free 审计 0/不包含 | `PLAN_LIMIT_EXCEEDED`（free=1 有额度，不会 0） | 403 | — |
| 冻结态（降级后超限） | `PLAN_FREEZED` | 403 | `您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。升级即可恢复。` |
| 无组织归属 | `PLAN_NO_ORG` | 403 | `当前账号未归属任何组织，无法按组织额度{动作}；请联系管理员加入组织后重试。` |
| 身份缺失 | `PLAN_IDENTITY_MISSING` | 401 | `当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。` |

### 1.4 边界（三种拒绝路径归档）

| 场景 | 归哪档 | 说明 |
|---|---|---|
| free 用户 AI 生成第 31 次 | `PLAN_QUOTA_EXCEEDED` 429 | 频次超限 |
| free 用户当月第 2 次审计 | `PLAN_QUOTA_EXCEEDED` 429 | 频次超限（决策 16：审计纳入 P1b，free 1 次/月非空承诺） |
| 降级后 AI/审计存量超限 | `PLAN_FREEZED` 403 | 冻结态：拒新增、放行查看（决策 17） |
| 已登录但无组织 | `PLAN_NO_ORG` 403 | 归属缺失 |
| 未登录/无身份 | `PLAN_IDENTITY_MISSING` 401 | 认证缺失 |

### 1.5 验收标准（统一编号序列）

- [ ] AC-1：free 用户当月第 31 次 AI 生成请求 → 429 `PLAN_QUOTA_EXCEEDED`，中文文案含「免费版本月 30 次 AI 生成额度已用完」，detail 含 plan_id=free、usage=30、limit=30
- [ ] AC-2：free 用户当月第 2 次网站审计 → 429 `PLAN_QUOTA_EXCEEDED`（free=1 审计/月）
- [ ] AC-3：pro 用户第 1001 次 AI 生成 → 429；agency 第 5001 次 → 429
- [ ] AC-4：enterprise（-1）无限额拦截，正常放行
- [ ] AC-5：跨月重置：当月用尽后，下月 1 日第 1 次请求放行（自然月窗口）
- [ ] AC-6：Redis 不可用/关闭（memory 模式）时，DB 权威源仍正确计数拦截（指挥官约束①）
- [ ] AC-7：Redis 重启丢数后，从 quota_usage COUNT 幂等重建（决策 20/24；QA 测重建场景）
- [ ] AC-28：频次型超限响应 message 全中文（含「AI 生成/网站审计」资源名），无英文 feature 名（硬红线；决策 27 缺口 1）
- [ ] **AC-29（验收点 = 响应体层，2026-10-28 指挥官澄清）**：响应体 `data.plan`（免费版/专业版中文名）/ `data.plan_id`（free/pro/agency/enterprise）非空，前端 planNames.ts 映射正常（决策 27 缺口 2）——**验收对象 = 全局 handler 的 JSON 输出**（`main.py:630+` quota_exceeded_handler：`plan = details.get("plan")` 取机器码 → `PLAN_NAMES_CN.get(plan)` 转中文名），**不是异常对象 `details.plan`**（details.plan 保持机器码，若已是中文名则 handler 的 PLAN_NAMES_CN 映射会失真）；@qa 断言须测 handler 层 JSONResponse，**不得把 details.plan 断言为中文名**（§24 订正版 a5a15b0b）
- [ ] AC-30：`get_user_org` 补 `ORDER BY joined_at ASC` 后，实跑验证多组织用户两条路径选到同一 org（用户态矩阵：users 有值 / 只有 member / 都无 / 多组织 → 与 P1a 资源总量型同主体）；`require_quota` 依赖签名与 17 个频次路由**零变更**（决策 27 缺口 3）
- [ ] AC-31：AC-1~7 回归（错误码/文案/值不变的前提）
- [ ] **AC-38：频次型文案模板唯一来源（指挥官 2026-10-28 第 9 道门禁补强）**——模板放 service 层唯一处（`_build_frequency_message`），`exceptions.py` 与 `resource_quota.py` 共用（惰性 import 避免循环依赖）；**不传 message 的 fallback 路径也必须输出中文套餐名**——直接消灭双份实现的可能性（比「两份模板行为一致」更硬）
- [ ] **AC-45（v1 ⛔ 已作废，勿用）：契约异常类必须继承 core.exceptions 已注册基类（「继承链约束」）**——2026-10-28 根因改写 v2 后作废：让 PlanLimitExceededError 等继承 QuotaExceededError 会命中 quota_exceeded_handler → 429 频次型文案 → 违反 §7 归属表（方案 Z 已否决，实跑打红 9 条）
- [ ] **AC-45（v2 ✅ 生效）：契约异常类「运行时响应体形态 + 状态码对」双判据（2026-10-28 根因改写 v2，§46；判据①已于 §72/§97 再次订正为行为判定）**：
  ① **行为判定（订正版）**：契约异常经生产 app 实跑（TestClient backend.main:app, raise_server_exceptions=False）→ 响应体形态符合契约——**判据是「跑出来是什么」，不是「注册表里有什么」**（原「自身或父类 ∈ handler 注册集合」判据已作废：QuotaExceededError 是 AppException 子类且合法注册在生产注册表；决定成败的是 handler 内部产出形态 RFC7807 vs 扁平）
  ② **状态码对**：接住后对 PLAN_LIMIT_EXCEEDED/PLAN_FREEZED/PLAN_NO_ORG 返回 **403**、PLAN_IDENTITY_MISSING 返回 **401**、PLAN_QUOTA_EXCEEDED/QUOTA_EXCEEDED 返回 **429**（不得复用频次型 handler 表达资源型，防 §7 归属漂移）
  - 验证必须用**生产 app**：`TestClient(backend.main.app, raise_server_exceptions=False)`（自建 FastAPI + 自己注册 handler = 假绿，AC-29 handler 用例同律）；**背景**：实测生产 app 一直正确（403/429/403/403/401），「500」为测试自建 app 夹具缺陷（§62 记）
- [ ] **AC-46（指挥官建议加，治本「自建 app 假绿」）：契约 handler 必须可复用（注册逻辑可被测试 import），测试与生产同源**——AC-29/AC-45 验证必须用生产 app（`TestClient(backend.main.app, raise_server_exceptions=False)`），禁止「自建 FastAPI + 自己注册 handler」（@backend AC-25 曾踩：报「实现 OK 测试夹具问题」实为生产 500）；handler 注册逻辑放可 import 模块（非 main.py 启动副作用），测试直接复用生产注册
- [ ] **AC-39：归属链不可解 = WARNING + 结构化字段（决策 25 门禁化）**——`get_user_org` / `get_user_org_by_db` / `get_user_org_by_session` 三处函数级回落链末尾 `return None` 之前必须有 `logger.warning(..., extra={"user_id": ..., "reason": "ambiguous_org"})`；**`except` 块内的 `return None` 不在范围内**（no such table=合法容错，其他异常=真失败 ERROR 语义）；**不做告警中心**

### 1.6 ⭐ 真缺口实施细节：频次型错误契约三缺口修复（决策 27，验收标准见 §1.5 AC-28~AC-31）

**背景（指挥官实跑确认）**：频次型接线已存在且值正确（§1.2），但**错误响应体有 3 个缺口**：

| # | 缺口 | 现状 | 修法 |
|---|---|---|---|
| 1 | **message 含英文 feature 名（硬红线）** | `exceptions.py:166` → `f"{quota_type}配额已用尽"` → 用户看到「ai_generation配额已用尽」→ 违反架构 §6.7「message 不得含英文 feature 名」+ 契约第 3 档文案 | `QuotaExceededError` 接收**中文资源名**（复用 `resource_quota_service.FEATURE_NAMES_CN` 唯一来源：ai_generation→AI 生成、website_audit→网站审计）+ 套餐名（PLAN_NAMES_CN），生成 `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。`；`data.quota_type` **保持英文** machine code |
| 2 | **data.plan/plan_id 空字符串** | 响应体 data={'plan':'','plan_id':'',...} → 前端 planNames.ts 靠 plan_id 映射，空串展示不出「免费版/专业版」 | `quota_middleware:182-196` 构造 QuotaExceededError 时把 `subject.plan`（resolve_quota_subject 已返回）传入 → data.plan（中文名）/data.plan_id 非空 |
| 3 | **归属解析多组织选择不一致** | `quota_middleware.resolve_quota_subject` 走 `org_context.get_user_org`（:41 `.first()` **无 ORDER BY**，多组织顺序不定）；P1a `get_user_org_by_db` 用 `ORDER BY joined_at ASC LIMIT 1` → 同一多组织用户两条路径可能选到不同 org → 额度分裂 | **统一多组织选择口径（决策 27 修订）**：`get_user_org` 的 OrganizationMember 查询补 `ORDER BY joined_at ASC`（与 get_user_org_by_db 及迁移回填同源）；**不改 require_quota 签名、不换 db 接口**（避免 17 个频次路由破坏性变更 + 丢失真实 plan——get_user_org_by_db 返回 dict 硬编码 plan="free"）；可选：get_user_org_by_db 补返回真实 plan |

## 2. quota_usage 表 + 迁移

### 2.1 表结构（决策 24）

```sql
CREATE TABLE quota_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_type VARCHAR(10) NOT NULL,   -- 'org' | 'user'
    subject_id INTEGER NOT NULL,
    feature VARCHAR(50) NOT NULL,        -- 'ai_generation' | 'website_audit'
    month VARCHAR(7) NOT NULL,           -- 'YYYY-MM'
    usage_count INTEGER NOT NULL DEFAULT 0,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(subject_type, subject_id, feature, month)
);
CREATE INDEX idx_quota_usage_lookup ON quota_usage(subject_type, subject_id, feature, month);
```

### 2.2 写入约束（指挥官 9970823b/839bddc6 实跑核定，必须满足）

- **① 双写挂统一消耗逻辑（与 backend 选择无关）**：`quota_engine.py:228-236` `REDIS_ENABLE` **默认 false** → 默认走 **memory 后端**（进程内字典，重启即丢）。若 DB 双写只挂 redis 分支 → memory 模式下 quota_usage 永远为空 → 权威源恒 0 → 额度永不超（静默失效，最危险）。**双写必须挂在统一消耗逻辑 `quota_engine.py:390 consume_or_raise`**
- **② 原子自增（禁读-改-写）**：`usage_count` 用 `SET usage_count = usage_count + :delta` 原子自增；**唯一键 `(subject_type,subject_id,feature,month)` 冲突时自增**（不是 INSERT 冲突忽略——那样第二次消耗会漏计）；不存在则 INSERT 初始 delta
- **③ 权威源 DB 写成功即视为消耗成功**（架构 §6.10 B 形态裁定，efbd20aa）：**DB 写成功即消耗成功**；Redis（缓存层）扣减失败记 ERROR 且允许缓存丢失（可由 DB 幂等重建，key 生成函数复用决策 24 约定）；**DB 写失败视为消耗未成功**（不得返回成功，调用方重试/降级）——替代原「消耗点全成功或全回滚」（跨存储 Redis+DB 无法真事务化，B 形态失败方向=少扣缓存、可由 DB 重建，不误拦付费用户）
- **④ Redis 重建复用现有 key 生成函数**（quota_engine.py:256 `_monthly_key`，subject 支持 org:{id}/user:{id}），不要另写

### 2.3 迁移

- Alembic 迁移 `p1b_quota_usage_v1`，单 head（接在 `p1a_publish_batch_id_v1` 之后）
- 无存量负担（audit 无存量、saved_keywords 0 行、AI 生成此前走 Redis 无历史 DB 计数——**不做历史回填**，P1b 上线日重置计数基准）

### 2.4 验收标准

- [ ] AC-8：迁移可正向 + 降级（upgrade + downgrade）
- [ ] AC-9：消耗点原子自增并发安全（QA 并发场景：同组织同 feature 同时扣减，计数精确；唯一键冲突自增不漏计）
- [ ] AC-10：memory 模式（QUOTA_REDIS_ENABLED=0，默认）下 AI 生成仍正确写 quota_usage 并拦截（约束①，静默失效防线）
- [ ] AC-11：Redis 丢数 → 从 quota_usage COUNT 幂等重建（复用 _monthly_key 生成函数，决策 20/24）
- [ ] **AC-36：UPSERT 双库兼容（PG + SQLite）**——生产=PostgreSQL、测试=SQLite 双轨；`ON CONFLICT(...) DO UPDATE SET usage_count = quota_usage.usage_count + excluded.usage_count` **在两种后端都成立**（SQLite 3.24+ 支持，指挥官实跑 SQLite 3.51.2 ✅；`db_manager.execute_update` 的 `?`→`:param_N` PG 占位符转换 ✅ 已核验）——AC-9/10/11 必在双库各跑一遍
- [ ] **AC-37：生产 PG 迁移状态 = 待核项（只读核验，不猜结论）**——禁止对生产 PG 执行任何写操作（Daniel 红线：不擅自上线、不擅自切 live）；核验方式：只读查询 `quota_usage` / `saved_keywords` 表是否存在、alembic 版本号；是「待核」不是「已落地」

## 3. 关键词归属链（saved_keywords）

### 3.1 归属链（决策 21/25，最终口径）

```
organization_members 首选（UniqueConstraint(org,user)）
→ users.organization_id 回落
→ 不可解（多组织无唯一 org / 无 member 且 users.organization_id 空）→ 留 NULL + logger.warning
```

- **必须复用 `org_context.get_user_org_by_db` 的同源 SQL 逻辑**（决策 23 唯一权威入口口径：OrganizationMember 优先 → users 回落 → ORDER BY joined_at ASC；P1b 禁止写第三套 org 解析）
- ⚠️ **Session 兼容陷阱（指挥官实跑 82dae77b）**：`get_user_org_by_db` 依赖 `db.execute_query(sql, params)`（db_manager 风格），而 `seo_keywords.py` 的 db 是 Session（`.query`）→ 直接调用恒 None（`except → None` 静默吞异常，无 traceback）→ 组织级额度彻底失效。**P1b 关键词解析必须用 Session 兼容实现**（同源 SQL 直接执行，或 db_manager 变体），并**断言返回非 None**（有组织用户）
- 不可解时 WARNING 形式 = `logger.warning` 带结构化字段（user_id / keyword_id / reason=ambiguous_org），可选响应头 `X-Quota-Warning: ambiguous-org`（实现时评估）
- **不做**管理端告警表/告警中心

### 3.2 表与拦截点

- `saved_keywords` 补 `organization_id` 列 + 索引（迁移 `p1b_saved_keywords_org_v1`）
- 写入点唯一：`seo_keywords.py:23-29 _add_tracked_keyword`（补 `organization_id`，从 **Session 兼容组织解析** 取——同源 SQL ORDER BY joined_at ASC，非直接调 get_user_org_by_db）
- 拦截：`seo_keywords.py:68`（POST /seo/keywords/track）接 `max_keywords` 额度校验（free=5 / pro=50 / agency=200 / enterprise=-1）
- **feature 映射（决策 28）**：`LIMIT_KEY_TO_FEATURE` 补 `max_keywords → keyword`（P1b 资源总量型必需，否则按 0 禁用误拒；RESOURCE_FEATURES 加 keyword）；`saved_keywords` 存量计数 feature 名 = **`keyword`**（用户可见 {资源}=关键词）——原 quota_engine 旧键 `keyword_expand`（含义=关键词扩展，非存量关键词）弃用/改名，不混用；`ai_generation`/`website_audit` 频次型走 quota_engine 路径，resource_quota 补映射列 P2（不阻塞 P1b）
- ⚠️ **实现约束（指挥官实跑 resource_quota.py）**：仅补 `RESOURCE_FEATURES`（:263）**不足**——`check_resource_quota`（:496-537/517-537）的分发是 if/elif 硬编码（website/seat/publish + else `raise ValueError` → **500 硬崩**）。必须：① `RESOURCE_FEATURES` 补 `keyword`；② `check_resource_quota` 新增 `elif feature == "keyword"` 分支；③ 新增 `count_saved_keywords(db, org_id)`（`COUNT(*) FROM saved_keywords WHERE organization_id = ?`）；④ `check_and_raise`（:541-）`keyword` 落 **403 `PLAN_LIMIT_EXCEEDED`**（与 website/seat 同分支，非 429）
- ⚠️ **限额源**：`limits.max_keywords = 5/50/200/-1`（pro=50、agency=200）为关键词存量**唯一权威源**；`quota_features.by_plan.keyword_expand = None/-1/-1/-1`（free=None、pro+ 不限）是「关键词扩展」功能、**不是**存量关键词限额——**禁止用 keyword_expand 做 P1b 关键词存量拦截**（实跑 2026-10-28）
- **存量（2026-10-28 实跑修正）**：**真实运行库**（autograph.ai 主仓 `database/autograph_ai.db`）`saved_keywords` = **15 行**、`project_id` 非空 0 行（全 NULL）；autograph-pricing 仓库内副本库为 0 行（误导此前「0 行」记录）。→ **无回填来源**：15 行均为历史数据、无 organization_id/project_id 归属 → **回填不可解 → 按决策 16 留 NULL + WARNING**（不得按 user 计）；仅新建写入点才带 org。**无需写回填脚本**（不是因 0 行，而是因无解）
- 死代码 `repository.save_keywords`（带 project_id）**留桩不处理**

### 3.3 错误契约

| 路径 | 错误码 | 状态码 | 文案 |
|---|---|---|---|
| 关键词存量超限 | `PLAN_LIMIT_EXCEEDED` | 403 | `您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。`（资源=关键词） |
| 无组织归属 | `PLAN_NO_ORG` | 403 | 契约第 7 档 |
| 身份缺失 | `PLAN_IDENTITY_MISSING` | 401 | 契约第 8 档 |

### 3.4 边界

| 场景 | 归档 |
|---|---|
| free 第 6 个关键词新增 | `PLAN_LIMIT_EXCEEDED` 403 |
| 降级后存量超限 | `PLAN_FREEZED` 403（拒新增、存量可查看/编辑/删除，决策 17「可缩不可扩」） |
| 关键词删除 | **立即释放**（物理删，无 soft-delete；DB COUNT 实时，与网站/席位同语义，决策 16） |

### 3.5 验收标准

- [ ] AC-12：free 第 6 个关键词新增 → 403 `PLAN_LIMIT_EXCEEDED`，文案「免费版最多支持 5 个关键词，当前已有 5 个」
- [ ] AC-13：删除关键词后，额度立即释放（同用户可再新增至上限）
- [ ] AC-14：关键词归属正确写入 `organization_id` —— 走**与 `org_context.get_user_org_by_db` 同源 SQL 逻辑的 Session 兼容解析**（同一段 SQL、`ORDER BY joined_at ASC`），**并断言返回非 None**（有组织用户不得为 None → 防静默失败）；套餐判定**不得**用 `get_user_org_by_db` 返回的 `plan`（硬编码 `"free"`），必须走 `resource_quota.get_org_plan(db, org_id)` 查 `organizations` 表的真实 plan
- [ ] **AC-14b（新，2026-10-28 指挥官裁定更新 + 措辞微调）：组织归属解析失败 → WARNING/ERROR 分级 + 结构化字段，禁止静默降级**——
  - **语义拆分（两个 reason 取值）**：`reason=ambiguous_org`（**多组织歧义**，归属链正常走到多组织末尾 → WARNING + `logger.warning(extra={"user_id":..., "reason":"ambiguous_org"})`）；`reason=org_resolve_error`（**解析失败**，异常路径 → ERROR/raise 可定位）
  - **ERROR 日志 ≠ 打扰终端用户（分开表述）**：日志允许 ERROR 级（运维可定位）；决策 25 禁的是**给终端用户弹错误**（响应不可变 500/静默），不是禁 ERROR 日志
  - **禁止 except→None 静默降级**；**容错白名单**：仅 `no such table`（测试最小库/未迁移）→ 显式 `return None`（无组织语义）；**其余真失败 → raise**（可定位，禁止静默）
  - 注：@backend 已落地 4 处 WARNING（get_user_org:74 / Session:122 / db_manager:154 / Session 兼容:201），except 分支 ERROR/raise 不静默 ✅
- [ ] AC-15：多组织用户（不可解）→ 记录 organization_id=NULL + logger.warning(reason=ambiguous_org)，不拒、不按 user 计
- [ ] AC-16：前端 Keywords.vue 超限提示由全局错误契约承载（P1b 前端零改动，已验证双拦截器 client.ts:78 / request.ts:111）

## 4. 批量发布 B 根治

### 4.1 目标（决策 11/13/22 + PM B 定义）

- 前端批量发布**传 content_id** → 按内容去重（决策 13：一篇内容发多平台 = 1 次）
- 前端**不传 content_id** → 后端**新建一篇 generated_content 再关联**（不允许 NULL 长期化）
- 接口基础已就位：`batch_publish.py:169` 已把 `request.content_id` 传进 INSERT（P1a 完成）

### 4.2 拦截点

- `backend/routers/batch_publish.py` batch_publish 路由（P1a 已接发布预检，P1b 补 content_id 关联逻辑）
- `batch_publish.py:169` INSERT 已透传 content_id ✅（P1a 落地）

### 4.3 错误契约

- 单批超限：`BATCH_TOO_LARGE`（套餐无关硬上限 50 篇/批）→ 契约第 6 档文案 `单批发布最多 {N} 篇，当前批次 {M} 篇。请分批发布。`
- 月度超限：`PLAN_QUOTA_EXCEEDED` 429（契约第 2 档）

### 4.4 验收标准

- [ ] AC-17：前端传 content_id 批量发布 → 同内容发 3 平台记 1 次额度（决策 13）
- [ ] AC-18：前端不传 content_id → 后端新建 generated_content 再关联，记 1 次额度（B 根治，非 NULL）
- [ ] AC-19：无 content_id 且无新建能力（异常路径）→ 走 batch_id 兜底（P1a 已实现，回归确认）
- [ ] AC-20：单批 >50 篇 → `BATCH_TOO_LARGE`；月度超限 → 429

## 5. Pricing.vue 额度权益文案定稿

### 5.1 范围（决策 26）

- `frontend/src/views/Billing/Pricing.vue` 对外权益文案（额度数字 + 升级引导）
- **时机**：P1b 一起做（P1b 拦截真实生效后对外，避免「说了但没实现」）
- **与 error-handler.ts 升级引导一致**（升级按钮文案/跳转统一）
- api_access「完整 API」表述：**P2 前置**，不在 P1b（决策 10 运营约束）

### 5.2 验收标准

- [ ] AC-21：Pricing.vue 四档权益表与 pricing.json 限额一致（AI 30/1000/5000、审计 1/-1/-1、关键词 5/50/200、网站 1/5/20、席位 0/0/10）
- [ ] AC-22：升级引导（按钮/文案）与 error-handler.ts 一致
- [ ] AC-23：免费版「不包含」4 项灰字渲染（G5/excluded_features 透出，P0 已建，回归确认）
- [ ] AC-24：页面无「完整 API」已交付表述（P2 前）

## 6. 内容优化配额错误体修正（范围=1 处，非全站）

### 6.1 真实范围（指挥官实跑核定 9970823b）

**全仓裸 HTTPException(403/429) 共 22 处（排除测试）**，分类：
- **额度语义仅 1 处**：`content_optimization.py:90`「SEO 优化配额不足，请升级套餐或等待重置」→ **需要补 data.upgrade_url** → **P1b 唯一必改项**
- **权限/冲突语义 21 处**（auth.py:353 / admin.py:60,66 / templates.py:91,95 / geo_score.py:670,703 / gsc_auth.py:154 / file_storage.py:29 / organization_deps.py:91,134 / organizations.py:147,198,229 / share_link.py:266 / auth_middleware.py:81 / usage_and_cost.py:500 等）→ **不需要 upgrade_url（权限类加升级引导是语义错误：「需要管理员权限，请升级套餐」荒谬）→ 不改**
- **不动 main.py:476 全局处理器**（影响所有未捕获路径，回归风险高）→ 范围收窄到 1 处路由

### 6.2 前置拍板（甲/乙，PM 裁定：**选乙**）

**背景**：content_optimization.py:89 额度检查走 `quota_manager.check_and_consume_optimize(user_id)`（seo_quota.py:171）= **用户级**、另一套 quota manager（seo_quota 表 daily+monthly 双窗口），**不是** P1a 组织级 resource_quota。

- **甲**：接入 P1a 组织级 resource_quota → 口径统一（用户级→组织级），但属**额度口径变更**，需 @qa 改断言 + 改 seo_quota 表结构/迁移，**P1b 范围蔓延**
- **乙（PM 裁定）**：保留用户级 quota manager 计数，**只把错误抛出方式换成契约内 `PlanLimitExceededError`**（403 `PLAN_LIMIT_EXCEEDED`，自动获得 `data.{quota_type,limit,current,plan,plan_id,upgrade_url}`）→ 口径不变、风险低
  - 用户级/组织级口径不一致记为 **P1b 遗留项**（该功能是 SEO 优化次数，非 P1a 四维主路径；后续统一时并入相应阶段）
  - 错误码与文案**必须走契约**：`PLAN_LIMIT_EXCEEDED` 403 + 资源总量型文案模板，含两条禁止措辞（「{套餐名}后不得再跟套餐」「资源名不带数量/篇数/次数/席位后缀」）

### 6.3 验收标准

- [ ] AC-25：content_optimization.py:90 配额不足 → 403 `PLAN_LIMIT_EXCEEDED`，响应体含 data.{quota_type,limit,current,plan,plan_id,upgrade_url}，文案走资源总量型模板（资源=SEO 优化次数）
- [ ] AC-26：其余 21 处权限/冲突裸 HTTPException **不改**（回归确认无行为变化）
- [ ] AC-27：main.py:476 全局处理器不动（P0 基线全量回归 0 failed）

## 7. 拒绝路径归属（三档不得混，P1a 教训固化）

| 场景 | 档位 | error_code | HTTP | 文案模板 |
|---|---|---|---|---|
| 频次用尽（AI 生成 / 网站审计） | 频次型 | `PLAN_QUOTA_EXCEEDED` | 429 | 契约第 2 档 |
| 资源总量超（网站/席位/关键词） | 资源总量型 | `PLAN_LIMIT_EXCEEDED` | 403 | 契约第 1 档 |
| 无组织归属 | 第 7 档 | `PLAN_NO_ORG` | 403 | 契约第 7 档 |
| 缺身份 | 第 8 档 | `PLAN_IDENTITY_MISSING` | 401 | 契约第 8 档 |
| 降级后存量超上限 | 冻结态 | `PLAN_FREEZED` | 403 | 契约第 3 档 |
| 批量单批超限 | 套餐无关硬上限 | `BATCH_TOO_LARGE` | 400/403 | 契约第 6 档 |

> ⚠️ **不得复用 429 频次码表达 403 资源问题**（P1a 已踩：PlanIdentityMissingError 曾错落 429 通道，门禁 [6] 段专门加了「不得落 429」校验）

**§24 三层契约（2026-10-28 指挥官实跑铁证 A/B/C 后固化，唯一改动点 = check_and_raise 传 plan_id 机器码）**：

| 层 | 字段 | 值 | 现状 |
|---|---|---|---|
| 异常层 | `exc.details.plan` | **机器码**（free/pro/agency/enterprise）| 🔴 实跑 B/C 路径传中文名（PlanQuotaExceededError='专业版'、PlanLimitExceededError='免费版'）——**唯一需改**：check_and_raise 传 `plan=plan_id` 而非 `plan=cn_plan` |
| 响应体 | `data.plan` | **中文名**（handler main.py:645-655 已转，不改）| ✅ 已有 |
| 响应体 | `data.plan_id` | 机器码 | ✅ 已有 |
| 消息 | `message` | **中文名**（不变）| ✅ 已有 |

> 实跑证据：A 基类 QuotaExceededError details.plan='pro'（机器码 ✅，@qa is_real_tier 断言它）；B PlanQuotaExceededError='专业版' 🔴；C PlanLimitExceededError='免费版' 🔴——**A/B/C 同属异常层 exc.details**，此分层修复**不会打红任何现有断言**（is_real_tier 只断言 A 路径）。

## 8. 明确排除项（防范围蔓延）

- ❌ P0.5 鉴权加固（78 零鉴权路由，决策 19）——独立阶段，**不并入 P1b**
- ❌ Open API / api_access 对外文案（决策 10）——P2 前置
- ❌ 管理端告警表/告警中心（决策 25）——P1b 范围外
- ❌ saved_keywords 历史回填（存量 0，无需）
- ❌ 死代码 repository.save_keywords 删除（留桩）
- ❌ 新造错误码（复用契约 8 档；确需新码先提指挥官定档）
- ❌ 速率限制/QPS 限流（决策 8 修订：单独需求，需另出需求说明）
- ❌ 全站裸 HTTPException 统一改造（范围收窄到 content_optimization.py:90 一处，其余 21 处不动）
- ❌ content_optimization 用户级→组织级口径变更（甲方案，P1b 范围外，记遗留项）
- ❌ **冻结态实现（契约第 6 档，决策 31：归 P2）**——Daniel 口径无此对外承诺，当前 4 个 xfailed 用例保留作 P2 触发标记；契约第 6 档文案模板保留（P2 按决策 17 口径实现）
- ❌ **全站 `except Exception → HTTPException(500)` 404 处（决策 33：记 P2 遗留）**——P1b 只修 content_optimization.py:142 一处（已加 except AppException: raise）；其余 404 处系系统级技术债，P2 统一治理（符合「22 处裸 HTTPException 只改 1 处」既定范围；收银台子集优先，见决策 35）

## 9. 交付要求（给 @backend / @frontend / @qa）

1. **拦截点唯一 + 落点唯一**（架构 §7 格式）
2. **错误码 + 文案复用契约 8 档**，不得新造码
3. **边界三路径归档清晰**（免费 0 配额 / 冻结态 / 无组织，见 §7 表）
4. **明确排除项**（§8）——防止范围蔓延
5. 迁移单 head、可升降级
6. 提交规范：只 add 归属文件、禁 git add -A、不 push（五角色 worktree）
7. P1b 门禁建议：P1a 门禁 7 道 + 新增「quota_usage 写入约束」「归属唯一入口」检查
8. **✅ 已闭合：P1b 门禁 `scripts/p1b_quota_contract_check.py` 已建成并接入 stage_gate（指挥官补建 a3ac1886，第 9 道，现共 9 道）**——本节原为「建议新增」，现已由指挥官建成：检测 4 项（频次型模板唯一来源 / 机器码不泄漏 / raise 点显式传中文 / 归属链不可解 WARNING），双向自测通过（存在合规解），当前红 3 项 = @backend 真实现缺口（双份模板 / 模板泄漏机器码 / 归属链 3 处静默 return None）。**无需再重复要求建门禁**；门禁 5 段要求见 `P1b-权威口径速查表.md` §5.3 + 门禁踩坑记录 §36.4（源码扫描型断言也易踩同类坑）
9. **契约 handler 必须以可复用函数形式提供（AC-46 落地细则，指挥官 2026-10-28 建议）**：如 `register_contract_handlers(app)` —— ① 生产 `backend/main.py` 调用 ② @qa 测试也调用同一函数（测试与生产同源，一行接上，解决自建 app 假绿）——**禁止只写 `main.py` 内联 handler**（否则 @qa 自建 app 测试永远接不上，本次 500 根因会重演）

## 10. ⭐ 两件事的明确区分（指挥官 2026-10-28 终版核销，防漏做）

| 事 | 范围 | 状态 |
|---|---|---|
| 「P1b **前端零改动**」 | 错误契约 / 拦截 / 归属提示（4 个 axios 实例全部接了 showFriendlyError：client.ts:67/:78 覆盖 service+aiService、utils/request.ts:94/:111、utils/api/request.ts:87/:104；关键词 track 403 → error-handler.ts:252 自动弹「升级套餐以增加资源额度」，端到端已闭合验证） | ✅ **成立**（决策 22） |
| 「P1b **定价页文案**」 | Daniel 口径商业文案（free ¥0 / 套餐中文名 / 只留信用卡）| ✅ **已完结核销（指挥官 2026-10-28 实跑）：57413e9f 链（API 派生 / 删微信支付宝与假开通 / 单卡 / contact_email 后端化）+ 支付仅信用卡（grep 微信支付\|支付宝 零命中）——@frontend 无需派单**。此项不属于决策 22「前端零改动」范围，但已由历史提交完成 |

> ⚠️ 实现与验收时**必须区分**：错误契约相关 = 零改动（前端已有）；Pricing.vue 商业文案 = 实质交付（**已完成核销，57413e9f 链；PM 早期"⑥=定价页请派单"为笔误，已收回**）

## 11. ⭐ P1b 最高优先级：B 形态三条硬语义（决策 29 + 架构 §6.10）

> **P1b 最后一块硬骨头**：`quota_engine.py:_persist_usage` 现仍 A 形态（DB 写失败只 logger.error 仍返回消费成功）+ 无 Redis→DB 幂等重建路径 → 未落地 B 形态 = 权威源 DB 未真正生效。
> ⚠️ **指挥官 2026-10-28 变异实测证伪**（隔离副本模拟 DB 写失败）：`消费仍返回成功 = {'limit':30, 'used':1, 'remaining':29, 'backend':'memory'}`——代码自证 `quota_engine.py:423-424` except 注释「双写失败不影响主消费判定（配额已扣）」= **明确 A 形态**；`grep rebuild|restore|_load_from_db|reconstruct|recover quota_engine.py` → **0 命中**（重建/恢复路径零实现）。

**三个硬前提**：
1. **生产库迁移流程确认（缺陷一，P0）**：`_persist_usage` 依赖 `quota_usage` 表——但**实际运行库 `backend/autograph_ai.db` 无此表**（未跑 alembic）→ 每次消费抛 `no such table` 只留 ERROR → 权威源恒空。**生产部署必须跑 `alembic upgrade head`**（两个 P1b 迁移：`p1b_quota_usage_v1` + `p1b_saved_keywords_org_v1`）；验收 = 部署后 `\dt quota_usage` 存在
2. **memory 路径硬前提（缺陷二）**：`QUOTA_REDIS_ENABLED` 默认 false → 走 memory fallback → **B 形态必须在内存路径上也正确**（否则线上默认配置 = 重启即丢 = 用户白用）
3. **B 形态第 3 条**（DB 写失败不得返回成功）当前证伪（A 形态残留）→ 批次 2 必改

**三条硬语义（单列为最高优先级，防口号化）**：
1. **重建路径幂等**：Redis 清空后从 `quota_usage` 重建，重建值 == DB 当月累计（否则额度虚高）
2. **丢数恢复**：模拟 Redis 丢数（清空/重启）后，消耗判定不得放行超过 DB 权威累计的量
3. **DB 写失败不得返回成功**：`quota_usage` 写失败时不得返回消费成功（§6.10 语义①）——现状 `_persist_usage` except 仍只 logger.error（A 形态），**批次 2 必改**

**验收**：
- [ ] AC-32：Redis 清空后重建值 == quota_usage 当月累计（幂等）
- [ ] AC-33：模拟 Redis 丢数后，消耗判定不放行超过 DB 权威累计的量
- [ ] AC-34：quota_usage 写失败 → 消费请求返回失败（不返回成功），前端收到可重试/降级信号
- [ ] AC-35：生产部署流程跑 `alembic upgrade head` 后 `quota_usage` 表存在（缺陷一）

## 12. 剩余未落地项清单（P1b 收尾，按优先级排序）

**P0（阻塞交付）**：
| # | 项 | 归属 | 状态 | 验收 |
|---|---|---|---|---|
| 1 | **生产库迁移流程确认**（缺陷一：实际运行库无 quota_usage 表）| @backend/部署 | ⚠️ | AC-35：alembic upgrade head 后表存在 |
| 2 | **B 形态三语义落地**（重建幂等 / 丢数恢复 / DB 写失败不得返回成功）——memory 路径也要正确（缺陷二硬前提）| @backend | ⚠️ A 形态残留 | AC-32~34 |
| 3 | 归属链 WARNING 口径落地（决策 25：logger.warning + 结构化字段，非静默 None）| @backend | ⏳ | AC-14/14b + WARNING 字段校验 |
| 4 | xfailed：删除后额度释放（实时 COUNT）| @backend | ⏳ | AC-13 |
| 5 | xfailed：`get_user_org` 补 `ORDER BY joined_at ASC` | @backend | ⏳ 进行中 | AC-30 |
| 6 | 无效断言修复（@qa 唯一红，变异自测已证假护栏）| @qa | ⏳ | 变异自测 REAL_EXIT=1 才同步还原 |

**P1（非阻塞但需完成）**：
| # | 项 | 归属 | 状态 | 验收 |
|---|---|---|---|---|
| 7 | 定价页文案（Pricing.vue，Daniel 口径）——**不属于**「前端零改动」（§10 区分）| @frontend | ✅ **已完结核销（57413e9f 链 + 仅信用卡实跑）**，无需派单 | AC-21~24 已由历史提交覆盖 |

**P2（已排除/延后）**：
| # | 项 | 归属 | 状态 | 验收 |
|---|---|---|---|---|
| 8 | 冻结态验收（决策 31）| — | ✅ 已排除 | 4 xfailed 保留作 P2 触发标记 |

## 13. ⭐ 数据库双轨 + 两表职责边界（指挥官 2026-10-28 实跑，纳入需求单）

### 13.1 数据库环境双轨（不是单一 sqlite）

| 轨 | 配置 | 说明 |
|---|---|---|
| 本地 | `autograph.ai/.env` `DATABASE_TYPE=sqlite` | 默认 sqlite 路径 = backend/database/autograph_ai.db（database_config.py:27） |
| 生产 | `autograph.ai/backend/.env` `DATABASE_URL=postgresql://***@host:5432/autograph` | **生产实际走 PostgreSQL（远端 host）** |

→ ⚠️ **任何 sqlite 上的观测都不能代表生产**（指挥官已撤回「生产库无 quota_usage 表」的误判——原探错库路径，速查表 §35 自我纠正）；UPSERT 语法与迁移状态必须在 PG 侧核验（AC-36/37）

### 13.2 两表职责边界（防未来混淆）

| 表 | 语义 | 层级 | feature 维度 |
|---|---|---|---|
| `seo_quota`（db_models.py:714-729）| **SEO 优化**按次配额（daily + monthly 双窗口）| **用户级**（user_id unique）| seo 优化（content_optimize）|
| `quota_usage`（决策 24/29）| **频次型额度**持久化权威源 | **主体级**（subject_type=org/user + subject_id）| ai_generation / website_audit / keyword |

→ **两者 feature 维度不同，不是同一维度的双源，不构成冲突**；「内容优化 1 处改契约异常」选乙保留 seo_quota 计数有实体支撑（用户级 unique 表存在 ✅）

### 13.3 用户级/组织级遗留项判据

- `seo_quota` 用户级 unique（user_id unique index）→ 同一组织多个成员各有一份 → **与 quota_usage 组织级频次额度不冲突**（不同 feature 维度）
- **若将来把 seo 优化也纳入组织级**：需**另立改造**，不在 P1b（记 P2 评估）

## 14. ⭐ memory 模式「重启丢额度」决策（决策 32，2026-10-28 PM 拍板）

**背景（指挥官实跑复现）**：`REDIS_ENABLE` 默认 false（quota_engine.py:229-231）= **线上默认配置** → 走 memory 分支：判定依据 = 进程内内存计数（`_memory_check_and_decrement` + write-through 写 DB，:411 注释明写「memory 后端保持内存判定 + write-through 持久化到 DB（防权威源恒空）」）。**DB 只被写、不被 read**（`_get_db_usage` 只在 redis 分支与 get_usage 调）→ 判定与权威源脱钩。实跑：进程 A 消费 3 次（used=3，DB=3）→ 进程 B（重启）内存归零 DB=3 → 消费 1 次 → used=1（应由 DB 权威算出 4）→ **每次重启白拿一份满额免费额度**（free 30 次/月形同无限）。

**候选评估**：
- 甲（memory 也用 DB 权威判定）：语义最正确，但撞跨文件测试污染（旧测试低值 user id 1/2/9 共享测试库）→ 需配套测试隔离（@qa 改基建，周期长）
- **乙（保持内存判定 + 启动时从 DB 重建内存计数）**：`rebuild_redis_from_db`（:308）泛化为 `rebuild_cache_from_db`（memory/redis 通用）+ 启动钩子；改动小、不撞测试污染、不依赖 Daniel 改生产配置
- 丙（生产强制 REDIS_ENABLE=true）：需改生产配置（Daniel 侧操作，PM/工程无权）

**结论：选乙** ✅：
- 理由 1：直接解决**线上默认配置**的丢额度问题（不改生产配置、不需要 Daniel 动手）
- 理由 2：改动量最小（泛化 rebuild + 启动钩子），不破坏 P0 基线
- 理由 3：DB 权威语义目标达成——**启动时以 DB 为准校正，之后内存为准**（单进程内内存唯一一致源 = @backend 设计意图）
- 残留风险：进程运行期间 DB 被外部改动（多实例）内存不跟随 → memory 本为单进程语义，不构成问题

**乙的硬约束（必答触发时机 + 幂等）**：
1. **触发时机 = 进程启动必做**（核心，解决重启丢额度）；**定时/故障后可选**（memory 单进程语义下运行期不丢，仅多进程/异常场景需要——@backend 视成本决定，至少启动钩子必须有）
2. **启动重建必须幂等**：重建两次结果相同，不得把内存累加成 2N（与 AC-32 同语义）
3. 泛化：`rebuild_redis_from_db` → `rebuild_cache_from_db`（memory/redis 通用，复用 `_monthly_key` 与 DB 聚合逻辑）

**验收**：
- [ ] AC-40：memory 默认模式（REDIS_ENABLE=false）下，进程重启后消费判定 >= 重启前额度（从 quota_usage 重建），**不得白拿满额**
- [ ] **AC-44（契约级，指挥官 2026-10-28 补防「表面实现」）**：AC-40 必须在**真实事件循环（FastAPI lifespan）内验证**——验收脚本模拟 FastAPI lifespan（`async def` 内 `await rebuild_cache_from_db`），**禁止在同步上下文调用**（`asyncio.run()` 在运行中事件循环内必抛 RuntimeError → 重建被跳过 → 假绿）；@backend 修法 A：钩子移 `main.py:188` lifespan（本来在事件循环内直接 await），`get_quota_engine()` 删 `asyncio.run()`
- [ ] AC-41：启动重建幂等：重建两次内存计数相同（非 2N）
- [ ] AC-42：（可选）定时/故障后重建若实现：行为与启动重建一致（幂等 + 不丢不重）
- [ ] **AC-43：测试隔离（前置项，指挥官 2026-10-28 补）**——`quota_usage` 表在**测试**环境下必须按测试隔离（清表或独立库/事务回滚），使共用 subject 的老测试不受前序用例残留影响；**触发条件**：引入「启动时从 DB 重建计数」（方向乙）即必须；**背景**：`reset_quota_engine_for_tests()`（quota_engine.py:730-733）只重置单例不清表，conftest.py:134-140 autouse fixture 未清理 DB 侧 → 老测试共用低值 subject（user:1/2、int 1/9）会读脏；**验收**：全量 `pytest backend/tests/ -q` **0 failed**，且 `test_users_do_not_share_count`（test_quota_gate.py）在**与 gap010/smoke_core 同跑**时仍为绿（顺序无关）
