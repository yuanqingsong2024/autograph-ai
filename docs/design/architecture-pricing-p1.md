# 架构设计文档 — P1 额度拦截

- 仓库：`/Volumes/software/new-code/autograph-pricing`（worktree，分支 `feat/saas-pricing-p0`；P1 同 worktree）
- 文档归属：@architect（本文件）
- 依据：`workspace/pricing/P1-派单依据.md`、`P1-技术底数.md`、`P1a-实现契约.md`、`P1-测试策略预研.md`、`PM-决策记录.md`（21 条决策）
- 状态：**P1 唯一权威口径**（P0 见 `architecture-pricing-p0.md`；`workspace/pricing/` 过程记录不具权威）
- 校验脚本：`scripts/p1a_contract_check.py`（机械提取 @backend 实现与 @qa 断言的契约逐项比对，只读；退出码 0=符合 / 1=阻断）

---

## 1. P1 目标与范围

### 1.1 为什么需要 P1

P0 完成定价口径统一（事实源 + 派生链 + 展示），但额度当前**只透出、不拦截**：

- `max_websites` / `max_seats` / `max_publish_per_month` 在 backend 仅 5 处 grep 命中，**全部是 `pricing_service.py:51/54/55` 的透出**；
- `QuotaFeature` 枚举 9 项（`geo_score` / `website_audit` / `keyword_expand` / `ai_generation` / `citation_check` / `geo_chat` / `technical_seo` / `eeat_analyze` / `agent_chat`）中**没有 publish / website / seat**。

超出套餐的行为不受限。

### 1.2 P1 分两期（已定）

| 期 | 维度 | 机制 | 拆分理由 |
|---|---|---|---|
| **P1a** | 资源总量型 2 维 + 发布月度：**网站 / 席位 / 发布** | 新增资源总量型子系统（DB COUNT + DB 层保护） | agency「20 个网站」是核心卖点且当前零管控，敞口最大 |
| **P1b** | 频次型 + 存量：**AI 生成 / 审计 / 关键词** | 复用现有 `quota_engine` 频次型机制 + 关键词存量归属链 | 机制现成，仅需补映射层 |

> **边界更正（2026-10-27 指挥官与 PM 对齐后）**：关键词维度**移出 P1a、归 P1b**。理由（实跑硬事实）：
> 1. `saved_keywords`（`seo_keywords.py:23-29` 写入 `SavedKeyword`）**无 `organization_id`**（`db_models.py:339` 字段仅 `id/user_id/project_id/keyword/search_volume/difficulty/tags`）——按组织计数需加列+迁移+回填，而回填**不可解**（`user_id → 组织` 非唯一：一个用户可能属多组织、成员可跨组织）；
> 2. 发布维度能按组织算是因为 `publish_records.organization_id` 写入时就有；`saved_keywords` 是历史存量——这是**数据问题，不是工程量问题**；
> 3. 按用户计数会开「加人即放大额度」的口子，与 PM 决策 14 拒绝发布维度的**同一条理由**；两维用不同主体会自相矛盾；
> 4. 语义上关键词是用户级工具（「我的关键词」），与品牌/网站（组织级资产）性质不同。
>
> **关键词 P1b 必须与发布维度同批做**——两者都要解决 `organization_id` 归属链，`publish_records.organization_id` 迁移是该链第一环，关键词迁移应复用。

### 1.3 架构级结论（最核心判断）

> **P1a = 新增一个正交的「资源总量型」子系统，不改 `quota_engine` 的频次型机制；两套机制物理隔离，不合并。**

- 频次型：自然月窗口内次数消耗（Redis Lua 原子计数）——现有 `quota_engine`；
- 资源总量型：当前占有量（**DB COUNT + DB 层并发保护**）——P1 新建 `resource_quota.py`；
- 两者判定方式、数据源、并发手段、0/-1 语义完全不同，混用会引入难以排查的耦合。

### 1.4 三套并行配额系统（必须物理隔离）

| 系统 | 文件 | 机制 | 用途 | P1 归属 |
|---|---|---|---|---|
| 频次型 | `backend/services/quota_engine.py` | Redis Lua 跨进程原子 + 自然月窗口（`_monthly_key`） | AI 生成 / 审计等 | **P1b** |
| 按日型 | `backend/services/seo_quota.py` | 独立表 + 按日重置（`daily_optimize_limit` 1/10/100/100） | 历史遗留 SEO 配额 | 不动（非 P1 目标） |
| 资源总量型 | `backend/services/resource_quota.py`（**新建**） | DB COUNT + DB 层保护 | 网站 / 席位 / 发布（月度去重） | **P1a** |
| 存量型（关键词） | `seo_keywords` / `saved_keywords` | 存量归属链（随发布迁移同批） | 关键词追踪数 | **P1b**（与发布同批，复用 `publish_records.organization_id` 迁移链） |

**红线**：不改 `quota_engine.py` 的频次型机制；`seo_quota.py` 非 P1 目标、不并入新系统。

---

## 2. 两套机制对照表

| 维度 | 频次型（现有 quota_engine） | 资源总量型（P1 新增 resource_quota） |
|---|---|---|
| 代表维度 | AI 生成 / 审计 / GEO 等 feature（频次） | 网站 / 席位 / 发布（月度去重）；关键词存量经归属链复用 |
| 判定对象 | 某 feature 窗口内累计次数 | 当前占有量（count） |
| 数据源 | Redis 计数器（或内存兜底） | **DB COUNT** |
| 窗口 | 自然月（`_monthly_key` = `date.today().strftime('%Y-%m')`，服务器本地日期） | 无窗口（实时占有量）；发布维度按自然月去重 |
| 并发手段 | Redis `r.eval(lua)` 原子；内存 `asyncio.Lock`（仅单进程） | **必须 DB 层保护**（裸 COUNT 竞态不可接受） |
| 超限表现 | 429 + `quota_exceeded_handler` | 同 429 + 扩展错误字段（§6） |
| 0 语义 | `0` = 禁用 | `0` = 不提供该能力（特判，§4.4） |
| -1 语义 | 不限 | 不限 |

**关键差异**：频次型消耗「次数」（创建第 6 个网站是「被拒绝」，不是「扣一次」）；资源总量型是占有量判定，两者不得共用计数器。

---

## 3. key 映射层（feature 枚举 ↔ pricing.json key）

### 3.1 为什么必须有一层映射（陷阱①）

- 限额表 key = **feature 名**：`ai_generation`（`QuotaFeature` / `quota_engine.PLAN_LIMITS`）；
- 事实源 key = **资源维度名**：`max_ai_generation_per_month`（`pricing.json` limits）。

直接 `limits.get(feature, 0)` → 查不到即返回 `0 = 禁用`（**静默失效，不是报错**）。

### 3.2 完整映射表（逐行核对用）

| `QuotaFeature` 枚举 / 限额表 key | `pricing.json` limits key | 语义 | P1 期 | 缺失时行为 |
|---|---|---|---|---|
| `ai_generation` | `max_ai_generation_per_month` | AI 生成次数（自然月） | P1b（频次型） | 抛错 |
| `website_audit` | `max_website_audit_per_month` | 审计次数（自然月） | P1b（频次型） | 抛错 |
| `keyword_expand` | `max_keywords` | 关键词追踪数（存量） | P1b（与发布同批，归属链复用） | 抛错 |
| （无枚举） | `max_websites` | 网站数（存量） | P1a（资源总量型） | 抛错 |
| （无枚举） | `max_publish_per_month` | 发布去重内容数（自然月） | P1a（资源总量型） | 抛错 |
| （无枚举） | `max_seats` | 席位（存量，排除 OWNER） | P1a（资源总量型） | 抛错 |
| `geo_score` / `citation_check` / `geo_chat` / `technical_seo` / `eeat_analyze` / `agent_chat` | `quota_features.by_plan` 对应键（null=沿用存量） | 其他频次功能 | 沿用现有 | 沿用存量（null） |

**六个 `max_*` 维度归属（P1 版）**：`max_websites` / `max_seats` / `max_publish_per_month` → **P1a**（资源总量型：网站、席位、发布月度去重）；`max_ai_generation_per_month` / `max_website_audit_per_month` / `max_keywords` → **P1b**（AI 生成 / 审计频次型 + 关键词存量）。`max_website_audit_per_month` 在 P0 仅透出不拦截，P1b 纳入频次管控。

### 3.3 未知 key 处理（硬规则）

> **未知 key 必须抛错（fail-fast），不得静默返回 0。**

```python
def get_limit(resource_dim: str) -> int:
    try:
        return pricing_json_limits[resource_dim]
    except KeyError:
        raise PricingConfigError(f"未知资源维度: {resource_dim}")
```

### 3.4 验证方法（防止「映射错 = 静默禁用」）

1. **机械校验脚本**：`scripts/p1a_contract_check.py`（只读）从 @backend 实现与 @qa 断言双侧提取契约逐项比对，退出码 0=符合 / 1=阻断（双向反向验证过，可直接作为 CI 前哨）；
2. **启动自检扩展**：`run_quota_self_check()` / `validate_plan_limits()` 增加「每个 P1 维度 key 都能在 `pricing.json` limits 中找到」的断言，找不到即**启动失败**（fail-fast）；
3. **QA 断言**：每个维度 checker 单测必须包含「缺失 key 应抛错」负例——若实现改用 `limits.get(key, 0)` 静默返回 0，该负例会红。

---

## 4. 三维判定式与边界

> 以 `PM-决策记录.md` 与 `P1a-实现契约.md` 为准（已拍板）。

### 4.1 席位（PM 决策 15，已终局）

```
超限 = (成员行数 - OWNER 数) > max_seats
等价 = 成员行数 > max_seats + OWNER 数
```

- **排除 OWNER**（值 `"owner"` 小写，`Role.OWNER.value`）而非「发起邀请者」——语义稳定；
- **role 值陷阱**：`class Role(str, Enum): OWNER = "owner"`（`backend/core/organization_deps.py:30-33`），库存小写；写 `role == "OWNER"` → OWNER 数恒 0 → 额度静默算错（不报错，最难发现的一类 bug）；
- `max_seats=0`（free/pro，仅本人）：1 OWNER → `(1-1)=0>0` False 允许；2 行 → `1>0` True 拒绝；
- `max_seats=10`（agency）：11 行 → `10>10` False 允许；12 行 → `11>10` True 拒绝；
- `max_seats=-1`（enterprise）：不限。

**计数注意**：`organization_members` **无 status 字段**（仅 `UniqueConstraint('organization_id','user_id')`），且 `organizations.py:164` **邀请时即建行**（无「待接受」态）→ 计数 = **已邀请成员行数**。

### 4.2 网站（PM 决策 6 + 14c）

```
超限 = COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active' > max_websites
```

- **计数主表 = `brand_profiles`**（PM 决策 A）：有 `organization_id` + `status` active/archived + 版本管理；
- **不查 `brands` 表**（`db_models.py:428` `Brand` 无 `organization_id`；前端创建走 `/brand-profiles`；算入会造成「brand_profiles 建 1 个 + brands 旧数据 N 个」的口径混乱）；
- **存量 `brands` 数据 → 冻结展示 or 迁移，P1 前由 @backend 评估后报指挥官——文档标「待评估」，不预设**；
- **归档（archived）释放额度**（PM 决策 14c）：不计数；
- `max_websites=1`（free）：2 个 active → 拒绝；`-1`（enterprise）：不限。

### 4.3 发布（PM 决策 9/13/14/14b）

```
超限 = COUNT(DISTINCT content_id) FROM publish_records
         WHERE organization_id=:org AND 月度窗口(created_at) > max_publish_per_month
```

- 计数主体 = 组织（方案 A，PM 决策 14）；
- **规范 feature 名 = `publish`**（2026-10-27 指挥官确认）：对应 `pricing.json` 的 `max_publish_per_month`，语义为**月度**去重内容数。**禁止使用 `publish_daily` 等别名**——「daily」与月度窗口语义冲突（PM 决策 9），会误导后人以为存在每日发布额度；已纳入 `scripts/p1a_contract_check.py` 契约检查；
- **禁止传 `org_id=None` 或退化为按 user 计数**：发布额度计数主体必须为 `organization_id`（PM 决策 14 方案 A）。`org_id=None` 不会报错，但会使组织内多用户共享额度静默失效（2026-10-27 实跑发现实现曾传 `org_id=None`，已派单 @backend 修正）——组织内多用户共享额度是 Daniel 组织级承诺的根基；
- **content_id 去重**（同一内容发布到多平台算 1 次，决策 9/13）；
- 窗口 = 自然月（时区见 §10）；
- `max_publish_per_month=0`（free）：不提供（特判，见 §4.4）；
- `=100`（pro）：第 101 个去重内容拒绝；
- `-1`（agency/enterprise）：不限，但 P1 配套发布速率/批量限制护栏（PM 决策 8）。

### 4.4 0 / -1 特判（统一规则）

```
if limit == -1: return UNLIMITED   # 不限，永不拒绝
if limit == 0:   return DISABLED    # 该维度不提供（free 发布、free/pro 席位扩展）
```

- `0` 与 `-1` 语义不同，**不得互换**：`0` 是该能力不提供，`-1` 是不限；
- 用户可见提示必须区分「已达上限」与「该套餐不提供此能力」。

### 4.5 关键词（P1b，与发布同批）

```
超限 = COUNT(saved_keywords WHERE organization_id=:org) > max_keywords
```

- 计数主体 = 组织（P1 目标），但 **`saved_keywords` 目前无 `organization_id`**（`db_models.py:339`），历史存量回填**不可解**（`user_id → 组织` 非唯一）；
- 处置：随发布维度同批解决归属链（复用 `publish_records.organization_id` 迁移），**回填口径以 @backend 实跑结论为准**——文档不预设「按 user 还是按 org」最终口径；
- `max_keywords=5`（free）：第 6 个 → 拒绝；`-1`（enterprise）：不限；
- 语义为「用户级工具」，但额度主体按组织计（与发布维度同理由，防「加人即放大」）。

---

## 5. 数据源与迁移

| 维度 | 计数源表 | 关键字段 | 现状/缺口 |
|---|---|---|---|
| 网站 | `brand_profiles` | `organization_id` + `status`(active/archived) + 版本管理 | ✅ 字段齐全；计数 = active 行数；归档释放 |
| 席位 | `organization_members` | `organization_id` / `user_id` / `role` + `UniqueConstraint(org,user)` | ⚠️ 无 status → 仅成员行数；邀请即建行 → 已邀请口径 |
| 发布 | `publish_records` | `user_id` + `content_id`（FK `generated_content.id`）、**无 `organization_id`** | ❌ 需加字段 + 迁移 + 回填（决策 14 方案 A） |

### 5.1 发布维度迁移（P1a 一并做）

1. `publish_records` 加 `organization_id`（FK organizations.id，nullable 起步）；
2. Alembic 迁移 **在途（@backend 进行中**，2026-10-27 实跑发现两处待修：`PRAGMA table_info` 是 SQLite 专有语法，生产 Postgres 会 `ProgrammingError`，须改用仓库既有约定 `sa.inspect(conn)`（范例 `bd5a042d4d5c_geo_trusted_closed_loop.py:136/160`）；缺索引创建与降级时的索引删除）；
3. **`organization_id` 列建索引（2026-10-27 指挥官确认，架构同意）**：按组织计数是高**频查询**（每次发布都查 `COUNT(DISTINCT content_id) WHERE organization_id=:org`），无索引会全表扫；索引随迁移创建、随 downgrade 删除；
4. **存量回填口径（2026-10-27 指挥官实跑补充判定，修复项 A 派 @backend）**：
   - **回填主体 = `organization_members` 优先（与运行时同源）**——运行时组织解析走 `org_context.py:38-45` 优先 `organization_members`（UniqueConstraint(org,user) 允许多组织）；
   - 一个用户属多组织时，按 `joined_at` 最小取并 **WARNING 记录歧义**；
   - **`users.organization_id` 是弱引用，不作为回填首选**：`organizations.py:212` 移除成员置 None、`:88/:183` 加入/切换组织覆盖旧值——与运行时口径（organization_members）不一致，会造成「换过组织的用户历史发布被算到新组织头上 / 已离开用户回填 NULL 白嫖 / 多组织用户两套归属」三类错账；
   - **回填源优先级（三档）**：① `organization_members`（首选，与运行时同源）→ ② `users.organization_id`（兜底，弱引用）→ ③ 均解析不出时置 NULL + WARNING，**不得按 user 计**（PM 决策 14 要求组织主体）；
5. `backend/migrations/011_add_publish_org_id.py` 属旧错目录（不参与 `alembic upgrade head`），由 @backend 删除，避免后人误以为迁移写在该处；
6. 回填完成后审计通过，视存量质量与决策考虑收紧 nullable。
7. **写入侧口径（2026-10-27 指挥官第 6 道门禁 `p1a_quota_subject_check.py` 实跑补强）**：**所有写入 `publish_records` 的点必须传真实 `organization_id`，不得为 `None`，不得依赖事后回填**——门禁首跑抓到 6 处 `org_id=None`（`routers/batch_operations.py:244`、`routers/brand.py:94`、`routers/publishing.py:120`/`:259`、`services/batch_publish_service.py:126`、`services/workflow_engine.py:402`），后果是 `resource_quota.py:406-407` 的 `if org_id is None: org_id = get_user_org_id(db, user_id)` 静默降级为按 user 计数，P1a 组织主体口径（PM 决策 14）在代码层从未真正生效；写入点清单：`routers/publishing.py:162`（单篇）/`:283`（批量）、`services/workflow_engine.py:472`（工作流）、`routers/batch_publish.py`（`content_id=NULL` 硬写那条）、`routers/batch_operations.py`（批量发布）；

> 注：回填是一次性、不可重跑的决策——它把「当前状态」写成了「历史事实」。选择与运行时同源的 `organization_members` 是保证「回填口径 = 运行时口径」的关键。

### 5.2 席位维度（无需 schema 改变，仅口径）

- 计数 = 行数 - OWNER 数（§4.1）；role 小写比较；
- 无 status → 无需迁移，仅判定式处理。

### 5.3 存量 `Organization.plan` 分布未知

- 本地 SQLite `organizations` 表 0 行，真实分布须查生产 Postgres（**只读查询不由本阶段角色代劳**）；
- 处置：上线前由数据侧提供分布快照；实现侧以 `_normalize_plan`（未知 → free + WARNING，PM 决策 8b）兜底，不阻塞 P1a。

### 5.4 存量 `brands` 数据处置（已定稿 2026-10-27，选 B：保持现状）

- `brands` 表（`db_models.py:429-442` `Brand`：`id / user_id / name / domain / logo_url / description / social_links / is_active`）**无 `organization_id`**；
- `brands` **不是可弃的历史表**：前端 10+ 处使用（`frontend/src/api/modules/geo_trusted.ts:409-556`）——`/geo-promotion/brands` 增删改查 + **GEO 知识库 / 问答集 / 引用识别**都挂在 brand 上（品牌简介用于 GEO 引用识别）→ **冻结展示（隐藏入口保留数据）会破坏 GEO 知识库链路，不可行**；
- **裁定（架构评估，候选 B）**：`brands` **保持现状（仅 `user_id`）**，不计入额度判定；
  - 理由 1：额度口径只用 `brand_profiles status='active'`（§4.2），**不查 `brands`** → `brands` 缺 `organization_id` **不影响任何拦截逻辑**；
  - 理由 2：加 `organization_id` 也**不改变额度口径**（`max_websites` 仍只按 brand_profiles 计，§4.2 不变）→ 无 P1a 必须做的理由；
  - 理由 3：`brands` 正在被 GEO 链路高频使用，加列 + 回填（`user_id → users.organization_id → organization_members`）是一次有风险 schema 变更；且 `user_id → 组织` 非唯一（与 `saved_keywords` 回填同坑，决策 16）——**不为「将来可能」提前改造**（YAGNI）；
  - 代价记录：将来若要把 `brands` 纳入额度口径，仍需补归属链——与关键词同批复用 `publish_records.organization_id` 迁移链即可，届时另立方案；
- **归档语义沿用 B4**：`brand_profiles.status='archived'` 不占额度；`brands.is_active` 与额度无关（只影响 GEO 展示）。

---

## 6. 错误契约（扩展现有机制，不新造）

### 6.1 现有机制（已确认）

| 层 | 位置 | 内容 |
|---|---|---|
| 异常基座 | `backend/core/exceptions.py:18` `AppException.to_dict()` | `{code, message, details}` |
| 异常类 | `exceptions.py:162` `QuotaExceededError` | 专用配额异常 |
| handler | `backend/main.py:623` `quota_exceeded_handler` | 429 + `error_code`/`message`/`data{quota_type, limit, current, reset_at, plan, upgrade_url}` |
| 前端消费 | `frontend/src/api/modules/data-collection-error-handler.ts:420` | `error.code \|\| error.errorCode` |
| 启动自检 | `quota_engine.py:508 run_quota_self_check()` → `validate_plan_limits()` | 扩展，不重写 |

> **403 handler 新增（PM 决策 B1）**：现有 `quota_exceeded_handler` 是 **429（频次型语义）**，资源总量型（网站/席位/关键词存量）需要**独立的 403 handler**，**不复用 429 handler**——429 语义是「稍后重试」，但「套餐只支持 1 个网站」重试无效，必须 403 + 升级引导。新增 403 handler **复用 `AppException.to_dict()` 结构，不新造错误机制**。

### 6.2 P1 扩展字段

| 字段 | 现状 | P1 要求 |
|---|---|---|
| `data.plan` | 英文 plan id 或空 | 填**中文套餐名**（`专业版`） |
| `data.plan_id` | 无 | **新增**：英文 id（供 `utils/planNames.ts` 的 `normalizePlanId` 消费） |
| `message` | 可能含英文 feature 名 | **不得含英文 feature 名**（`website`/`websites`/`publish`/`seat`/`ai_generation` 等单复数一律不得出现，QA 已断言） |
| `upgrade_url` | 无 | 付费档拒绝时：`/pricing?upgrade={plan_id}`（升级引导） |
| `contact_sales` | 无 | enterprise 拒绝时：`true`（配合后端 `contact_email` 透出；未配置为 `None`） |

### 6.3 error_code 枚举（PM 决策 B1/B2 定案）

| 枚举 | 含义 |
|---|---|
| `QUOTA_EXCEEDED` | 现有（频次型配额超限）——**429** |
| `PLAN_QUOTA_EXCEEDED` | **频次配额超限（AI 生成 / 发布 / 审计月度）→ 429**（PM 决策 B2，与现有 handler 及决策 14d 一致） |
| `PLAN_LIMIT_EXCEEDED` | **资源总量超限（网站 / 席位 / 关键词存量）→ 403**（PM 决策 B1） |
| `PLAN_FREEZED` | 冻结态（降级后超限部分冻结，可查看/编辑不可新增）——PM 新增 |

> **拼写防错锚点（2026-10-27 指挥官实跑确认）**：权威拼写 = **`PLAN_FREEZED`（带 D）**——架构文档 / PM 需求（`requirement-agent-p1-quota.md:158`）/ 门禁（`scripts/check_arch_contract.py:61`）三处一致；实现曾写 `PLAN_FROZEN`（`resource_quota.py:169`，无 D，@backend 已派修正）、契约曾写 `PLAN_FROZEN`（`P1a-实现契约.md:134`）。**实现必须与此拼写完全一致**（`PLAN_FREEZED`，非 `PLAN_FROZEN`）。

### 6.4 reason / message 语义分层（PM 定稿）

- `reason` = **英文机器码**：`LIMIT_REACHED` / `BATCH_TOO_LARGE` / `PLAN_LIMIT_EXCEEDED` / `PLAN_QUOTA_EXCEEDED` / `PLAN_FREEZED`；
- `message` = **中文人话**，`reason` 与 `message` 语义分层，`message` **不得含英文 feature 名**；
- 套餐名用**中文名**（免费版 / 专业版 / 代理版 / 企业版），`detail` 同时带 `plan_id`（机器可读，前端展示用中文名）。

### 6.5 错误文案三档模板（PM 定稿，照抄）

1. **资源总量型（403 `PLAN_LIMIT_EXCEEDED`）**：
   `您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。`
2. **频次型（429 `PLAN_QUOTA_EXCEEDED`）**：
   `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。`
3. **冻结态（降级后，PM 新增）**：
   `您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。升级即可恢复。`

### 6.6 补充文案档（2026-10-27 终审裁定，@backend 按此实现）

PM 三档模板未覆盖的特殊语义单独成文案（「不包含」/「不设上限」与「最多支持 N 个」语义完全不同，统一套模板会误导）：

4. **功能未包含（`limit == 0`）**：
   `您的{套餐名}不包含{资源}，升级到更高套餐即可使用。`
5. **不设上限（`limit == -1`）**：
   `您的{套餐名}对{资源}不设上限。`
6. **单批超限（`BATCH_TOO_LARGE`，套餐无关硬上限）**：
   `单批发布最多 {N} 篇，当前批次 {M} 篇。请分批发布。`

**升级引导尾部用句（裁定）**：

- 资源总量型/功能未包含：尾部统一 `升级套餐可解锁更多。`（或按档位改用 `升级到更高套餐即可使用。`）——两种措辞均可用，但**同一档内保持一致**，不逐请求变化；
- 不设上限档：不追加升级引导（无需升级）；
- 冻结态：`升级即可恢复。`

配套约束（终审定稿）：

- **`FEATURE_NAMES_CN` 定稿**（`resource_quota_service.py` 唯一来源，删除 `resource_quota.py` 内联重复映射）：
  `website → 网站`、`publish → 发布`、`seat → 席位`、`ai_generation → AI 生成`、`website_audit → 网站审计`、`keyword_expand → 关键词扩展`
  —— 模板本身已有 `{N}个` / `{N}次` 提供量词，资源名不再带「数量/篇数/次数/席位」后缀，避免「1 个网站数量」式别扭；复数键（websites/publishes/seats）统一归单数映射；
- **`data.quota_type` 保留英文 machine code（确认）**：机器可读字段用英文 feature 名（`website` / `publish` / `seat`），用户可见文案用中文 `message`——前端 `planNames.ts` 靠 `plan_id` 做展示映射，不依赖 quota_type；
- 付费档拒绝响应带 `upgrade_url`；enterprise 拒绝带 `contact_sales`（见 §6.2）；
- 前端带可点击「升级套餐」按钮。**P1 只做字段 + 按钮，不强制改流程**（PM 决策 B3）；
- **归档释放额度**：`status='archived'` 不占额度（与决策 14c 一致）；⚠️ **「降级冻结」≠「把存量变 archived」**——降级冻结的是**新增操作**，存量保持可查看/编辑（PM 决策 B4）；
- P1 只做单主体（`organization_id`）计数，防滥用列 P2（PM 决策 B5）。

### 6.7 响应体统一形态（403/429 一致，2026-10-27 终审裁定）

> **已实现（2026-10-27 指挥官实跑确认，本文档追认既有实现）**：403 与 429 **同形** = RFC7807 结构 + **顶层提升 `message` / `data` 对齐 429 形态**。

- **实现方式**：403 仍走 RFC7807（`main.py:533 rfc7807_exception_handler` 是**兜底路径，不可拆掉**——拆掉会牵连所有未捕获异常），但 `api_response.py:525` `AppException` 分支的 `to_dict()` **已把 `extra` 里的 `data` / `message` 提升到顶层**，保留 `title` / `detail` / `details` 兼容；
- **实证响应体**（`RFC7807ProblemDetails.from_error(...).to_dict()`）顶层 keys：`correlation_id / data / detail / details / error_code / instance / message / status / title / type`——`error_code` / `message` / `data` 齐备，403 与 429 同形；
- **前端读取**：`error-handler.ts:428` 读 `data?.error_code`、`:491` 读 `data?.upgrade_url` → 升级引导链路在 403 上可用；
- `message` 不得含英文 feature 名（QA 红灯 `test_limit_error_message_has_chinese_plan_and_no_english` 覆盖）；
- 保持复用 `AppException.to_dict()` 结构，不新造错误机制。

### 6.8 裸 `HTTPException` 错误体（P1b 事项，不压 P1a）

- **现状**：`main.py:476 http_exception_handler`（裸 `HTTPException`）返回 `{status, error_code, message, timestamp}`——**无 `data`** → 前端读不到 `upgrade_url` / `plan_id`，升级引导断；
- **影响面（2026-10-27 指挥官实跑收窄）**：全仓裸 `HTTPException(403/429)` 共 **22 处，其中仅 1 处是额度语义**（`content_optimization.py:90`），其余 21 处为权限/冲突语义（**不该带升级引导**）→ 范围收窄到 1 处；P1a 契约内 8 档全部走 `AppException` 子类（`PlanLimitExceededError` / `PlanFrozenError` / `PlanNoOrgError` / `PlanIdentityMissingError`）→ **契约路径不受影响**；
- **防护已就位**：@backend 已把 `batch_operations.py` 4 处裸 `HTTPException(403)` 改为 `PlanNoOrgError`（`ea584147`）；门禁第 7 道已加 `[5]` 段专门拦截「路由层裸 HTTPException 表达无组织归属」（`1fd743b1`）→ 绕过被堵死；
- **处置（2026-10-27 定稿）**：**仅 `content_optimization.py:90` 一处补 `data`**（走契约错误 `PlanLimitExceededError`，带 upgrade_url/plan_id），**其余 21 处权限/冲突语义不改**（给权限错误加升级引导是语义错误）；**不动 `main.py:476` 全局处理器**（与指挥官落盘 `9970823b` 一致）。P1b「全站错误体统一」条目保留但不含该 22 处改造——只约束未来新增路由统一走 `AppException`。

### 6.9 限额权威源与映射完整性（架构级约束，2026-10-27/28 指挥官实跑补强 + 自我更正 `445a43ca`）

> ⚠️ **修订历史**：本节初版（2026-10-27）曾按「限额双源冲突」写了两条不变量——指挥官实跑后自我更正（`445a43ca`）：**双源冲突不成立**（`quota_engine` 运行时已从 pricing.json 派生，值正确）；**7 feature 无对应不成立**（`quota_features.by_plan` 9 维全齐）。以下为**以实跑为准的定稿**，切勿按初版实现。

1. **限额权威源（已统一，无需改造）**：`quota_engine.py:158-188` `_load_pricing_derived_limits()` 从 `pricing.json` 的 `quota_features.by_plan` 派生限额；`:219` `PLAN_LIMITS = _load_plan_limits()`（derived 优先，`:199` 覆盖）。实跑（`get_quota_engine().PLAN_LIMITS`，`REDIS_ENABLE=false`）：free `ai_generation=30` / `website_audit=1`、pro `ai_generation=1000`、agency `ai_generation=5000`、enterprise `-1` —— **与 pricing.json 完全一致**。`_DEFAULT_PLAN_LIMITS`（`:104` 中 `ai_generation: 1`）仅对 pricing.json 中 `null`（定稿未规定）项生效，是**回落兜底值**，非运行时值——**「差 30 倍 / 反了」对比表作废，禁止据此改任何代码或定价**；

> **双路径拦截对照表（2026-10-27 指挥官实跑确认，防后续维护者误判）**：
> | 路径 | 入口 | 限额来源 | 覆盖维度 | 归属主体 |
> |---|---|---|---|---|
> | **资源总量型（P1a）** | `resource_quota` → `batch_publish` / `batch_operations` | `billing.pricing_service.get_plan_limits()`（pricing.json `limits`） | website / publish / seat | **组织级**（决策 23 `org_context.get_user_org_by_db`） |
> | **频次型（P1b）** | `quota_middleware.require_quota` → `quota_engine.consume_or_raise` | `quota_engine.PLAN_LIMITS`（**pricing.json `quota_features.by_plan` 派生**） | ai_generation / website_audit / keyword_expand / geo_score / citation_check / geo_chat / technical_seo / eeat_analyze / agent_chat | `resolve_quota_subject(user_id, current_user)`（**用户/组织混合**，与决策 23 是否同源待 @pm 裁定） |
>
> → 两条路径**限额同源（pricing.json，已满足）但归属主体可能不同源**——P1b 唯一真缺口之一：**归属主体必须统一到 `org_context.get_user_org_by_db`（待 @pm 裁定）**。

2. **feature ↔ limits 键映射（唯一成立缺口，`resource_quota` 侧）**：`resource_quota.py:249-253` `LIMIT_KEY_TO_FEATURE` 仅 3 键（`max_websites`/`max_publish_per_month`/`max_seats`）→ `ai_generation` / `website_audit` / `keyword*` 查不到 → `get_limit_for_feature`（`:277-281`）走「未知 feature → 按 0 禁用」——**但影响面须区分两条路径**：
   - `quota_engine` 路径（`require_quota` 依赖，`ai_generation.py:62` / `geo_audit.py:84` / `website_audit.py:154` / `keyword_research.py:74` / `geo.py:1000`）→ 限额来自 `quota_engine.PLAN_LIMITS`（pricing.json 派生）→ **正常**，额度真实生效；
   - `resource_quota` 路径（P1a 网站/发布/席位）→ 3 键齐全 → **正常**；
   - → **该缺口只影响 `resource_quota` 路径**（P1a 资源总量型）：P1b 仅当要让资源总量型也支持 `ai_generation`/`website_audit`/`keyword` 三维时才需补 `LIMIT_KEY_TO_FEATURE`；**频次型走 `quota_engine` 路径不受此缺口影响**（9 维齐全、值正确、拦截已接通）——是否补入 `resource_quota` 映射属**产品范围选择（@pm 裁定），不是缺陷**（但 `FEATURE_TO_LIMIT_KEY` 与 `FEATURE_NAMES_CN` 中文资源名仍需统一 `keyword` vs `keyword_expand`）；
3. **启动自检（已存在，无需新增）**：`quota_engine.py:530-585` `validate_plan_limits()`（频次型 feature × plan 键齐全性 + pricing.json 键对齐 fail-fast）+ `run_quota_self_check()`（启动自检，失败打 `[F6 自检失败]`）——早期「建议加启动自检不变量」作废；
4. **P1b 频次型真正缺的三项**（非「接线」——PM 需求 §1.2「网站审计未接」实跑为误判；P1b 拆单唯一事实来源 = `workspace/pricing/P1b-权威口径速查表.md`，指挥官维护 `6b5a2eb5`）：
   - **✅ 频次型拦截接线已接通清单（2026-10-27 指挥官实跑全量 grep，避免后续重复排查）**：`ai_generation` → `ai_generation.py:62` / `geo.py:1000` / `keyword_research.py:324`；`website_audit` → `geo_audit.py:84`（`amount=1` + `:157 refund()`）/ `website_audit.py:154`；`keyword_expand` → `keyword_research.py:74`；`geo_score` → `geo_score.py:175`（manual）/`:316`；`citation_check` → `citation_tracker.py:132`/`:636`；`technical_seo` → `technical_seo.py:115`/`:164`/`:289`；`eeat_analyze` → `geo_eeat.py:86`/`:240`；`geo_chat` → `seo_chat.py:55`；`agent_chat` → `agent.py:304`——**9 feature 全部接通 `require_quota`，P1b 不需要再做接线**；
   - **持久化权威源**：现只写 Redis/memory，**无 `quota_usage` 表** → 重启丢数、Redis 挂额度归零、无法对账（PM 决策 24 双写约束独立成立：Redis 可关闭 → 挂 `consume_or_raise` / 原子自增 / 唯一键冲突自增 / 重建复用现有 key）；
   - **组织级归属（按 `651ca754` 收窄为精确差异，非「第三套解析」）**：`resolve_quota_subject` **本身就在 `org_context.py`（:138-164）且已调 `get_user_org`**（决策 23 的入口之一）→ **不是两套解析，本就同源**（OrganizationMember 优先 → users.organization_id 回落）。✅ **P1a 无缺陷**（`get_user_org_by_db` 返回 dict 的 plan 硬编码 `"free"` 但 P1a 不依赖它——`get_user_org_id` 只取 `org["id"]`，plan 由独立函数 `get_org_plan` 直查 organizations 表取真值 → 职责分离正确）。🔴 **唯一真实差异**：多组织选择顺序——频次型 `get_user_org` 用 `.filter(...).first()` **无 ORDER BY**，P1a `get_user_org_by_db` 用 **`ORDER BY joined_at ASC`** → 多组织用户两条路径可能落到**不同 org → 额度分裂**（主库 organization_members 0 行/`users.organization_id` 2 行 → 当前不触发，多组织场景触发）。**修法（`cd636b9a` 决策 27 修订，@pm 已拍板方向）**：⭐ **「统一改走 `get_user_org_by_db`」方案已被否决**——`quota_middleware` 无 db 句柄（:39/:46 依赖仅 `current_user`）、`get_user_org_by_db` 是 db_manager `execute_query` 接口（非 Session），换过去 = **17 个频次路由破坏性变更 + 丢真实 plan**；**正解 = 方案一**：`get_user_org` 的 OrganizationMember 查询补 `ORDER BY joined_at ASC`（与 P1a/回填完全同源，改动面 1 处查询 + 1 处 import 排序、零签名变更、零路由影响、保留真实 plan）；方案二可选（`get_user_org_by_db` 补返回真实 plan 消除隐患）；**无论哪方案不得引入第三套组织解析**，改完必须实跑验证「多组织用户两条路径选到同一 org」（AC-30）；
   - **错误契约映射（已实跑确认，`4033fefd`）**：链路 `require_quota`（quota_middleware.py:112）→ `resolve_quota_subject` → `consume_or_raise`（quota_engine.py:390）→ 超额抛 `QuotaExceededError`（exceptions.py:162-170）→ RFC7807。**已合规**：`QUOTA_EXCEEDED` 429 ✅（契约第 3 档）、`data.quota_type` 英文 ✅、`data.upgrade_url='/pricing'` ✅（前端 error-handler.ts:491 读得到）、顶层含 error_code/message/data/status ✅。**两个具体缺口**：
     - **缺口 1：message 含英文 feature 名**——exceptions.py:166 `f"{quota_type}配额已用尽"` → 用户看到 `ai_generation配额已用尽`，违反 §6.7「message 不得含英文 feature 名」。修法：`QuotaExceededError` 接收**中文资源名**（复用 `FEATURE_NAMES_CN` 唯一来源：`ai_generation`→`AI 生成`、`website_audit`→`网站审计`）+ 套餐名（`PLAN_NAMES_CN`），`data.quota_type` **保持英文**；
     - **缺口 2：`data.plan` / `data.plan_id` 空串**——前端 `planNames.ts` 靠 `plan_id` 映射套餐名 → 空串展示不出被哪档限制。修法：`quota_middleware` 构造 `QuotaExceededError` 时把 `subject.plan`（`resolve_quota_subject` 已返回）传入 → 填入 `data.plan` / `data.plan_id`。

### 6.10 双写一致性与权威源（P1b，2026-10-28 架构裁定）

> **背景（指挥官实跑隔离库，`43d6c114` 速查表 17）**：@backend 批次 1 已落地 `_persist_usage()`（`quota_engine.py:389-425`，挂 `consume_or_raise` 成功路径，memory/redis 均写）：① memory 消耗 1 次 → `quota_usage` 表写入 ✅；② 再消耗 2 次 → `usage_count=3` 原子自增正确 ✅；③ **DB 写失败 → `consume_or_raise` 仍返回成功、DB 计数不动** ⚠️ —— PM 需求 §2.2 ③「消耗点全成功或全回滚」**未落地**。

#### 6.10.1 形态裁定：**选 B（DB 权威源优先）**

| 形态 | 顺序 | DB/Redis 失败后果 | 风险方向 | 裁定 |
|---|---|---|---|---|
| A（当前） | 先扣 Redis/memory → 后写 DB | DB 少计（实际消耗 4、DB 记 3） | 用户可多用一点、权威源长期漂移，需对账/补偿（当前没有） | ❌ 
| **B** | **先写 DB（权威落账）→ 后刷 Redis** | **DB 写成功即消耗成功**；Redis 失败仅缓存丢（可由 DB 重建） | **不会多计、不误拦付费用户** | ✅ **采纳** |
| C | 跨存储真事务（全成功或全回滚） | 最强一致 | 要求 Redis 与 DB **跨存储事务**（SQLite/PG 下 Redis 难参与本地事务） | ❌ 不现实 |

**裁定理由（架构级）**：
1. **与决策 24 自洽**：「Redis 重建必须复用现有 key 生成函数」→ 语义上 **DB 是权威源，Redis 只是缓存/加速层**——B 让权威源先落账，Redis 失败不破坏一致性；
2. **失败方向正确**：B 的失败方向 = 「少扣缓存」（Redis 丢，可由 DB 重建），而非「多记权威」（A 的 DB 少计 / 反向 C 的 Redis 失败误拦）——**不会误拦付费用户**；
3. **无需跨存储事务**：避免 C 的不可行性——「DB 写成功即消耗成功」把事务边界收缩到单一存储（DB），Redis 异步刷。

#### 6.10.2 B 形态的完整语义（@backend 批次 2 目标形态）

- **执行顺序**：额度判定（**以 DB `quota_usage` 当月累计为准**，Redis 仅读加速、失败回退 DB）→ 未超限 → **先写 DB（原子自增 `ON CONFLICT DO UPDATE`，已实现）** → 成功后刷/扣 Redis → **Redis 失败仅 `logger.error`（缓存丢失可由 DB 幂等重建，不影响消耗成功语义）**；
- **DB 写失败 ≠ 消耗成功**：DB 写失败 = 消耗**未落账** → `consume_or_raise` 不得返回成功（应抛错/返回失败，调用方按未消耗处理：重试或降级）——**禁止静默成功**（否则权威源与实际消耗永久分裂，退化为 A）；
- **额度判定依据 = DB 权威值**：超限判定基于 `quota_usage` 当月累计 vs plan limit（而非 Redis 余额）——这是「B 不误拦」的**结构性保证**，不依赖「重建」的偶然性；
- **当前实现的差距**：`_persist_usage` 现捕获所有异常仅 `logger.error`（A 形态）→ 批次 2 需改为「DB 失败上抛/失败返回」，并调整 `check_and_decrement`/`consume_or_raise` 顺序为 DB 先行。

#### 6.10.3 PM 需求 §2.2 ③ 新表述（转 @pm 修订）

> **原**：「消耗点全成功或全回滚」
> **建议改为**：「**权威源 DB 写成功即视为消耗成功**；Redis（缓存层）扣减失败记 ERROR 且允许缓存丢失（可由 DB 幂等重建，key 生成函数复用决策 24 约定）；**DB 写失败视为消耗未成功**（不得返回成功，调用方重试/降级）」

#### 6.10.4 对账/重建路径：**P1b 落地**（不留 P3）

- 理由：B 形态正确性的前提 = 「Redis 可从 DB 重建」——**重建逻辑不落地则 B 不完整**（Redis 崩溃后缓存全空 → 每次判定回退 DB → 正确但慢，且「Redis 可重建」承诺悬空）；
- 范围（决策 24 已限定）：重建 = 从 `quota_usage` 聚合月度累计、复用现有 key 生成函数回填 Redis；**不新建对账表**（PM §3.1「不做管理端告警表/告警中心」）。

#### 6.10.5 失败可观测性

- 保持 `logger.error` 级（`quota_engine.py:424` 现有）✅；
- **增加可观测指标/告警钩子**（如 Prometheus counter `quota_persist_failures{feature,subject_type}`）——**不新建告警表**（PM §3.1 已定）。

> 边界：本裁定只改架构文档 §6.10；`pricing.json`（Daniel 口径）、`backend/**`（@backend）、`workspace/pricing/`（指挥官/PM）均不动。

---

## 7. 拦截点清单（每维度唯一拦截点 + 唯一持久化落点）

> **QA A 层断言基础**：「用量来源表必须是该动作唯一的持久化落点」。**拦截必须发生在实际动作之前**。此表是 @backend 接线与 @qa 断言读线的同一依据。

### 7.1 发布维度（4 入口 / 3 写库 / 1 绕过口）

| 入口 | 位置 | 写 `publish_records`？ | P1 处理 |
|---|---|---|---|
| 单篇发布 | `routers/publishing.py:162`（INSERT） | ✅ | 拦截 + 原样写库 |
| 批量发布 | `routers/publishing.py:283`（INSERT） | ✅ | 拦截 + 原样写库 |
| 工作流发布 | `services/workflow_engine.py:472`（INSERT） | ✅ | 拦截 + 原样写库 |
| **批量接口绕过口** | `routers/batch_publish.py:60` → `services/batch_publish_service._publish_to_platform` | ❌ **全文无 INSERT → 绕过额度** | **决策 11 方案 1 根治**：统一走 `publishing.py` 写库 + 补 `content_id` 关联 |

- **唯一拦截点**：发布统一写库服务层（P1 目标集中处），不逐入口各自判（防遗漏第三个绕过口）；
- **唯一持久化落点**：`publish_records`（含新 `organization_id`）；任何发布动作最终必须写此表，绕过口根治后无第二落点；
- **绕过口封堵**：batch_publish 不再直连 `_publish_to_platform` 独立写平台，改为调用统一发布服务（写 `publish_records` 后再发平台），使「发布动作 → publish_records 行」成为唯一路径。

### 7.2 网站维度

| 项 | 位置 |
|---|---|
| 唯一拦截点 | `brand_profiles.py:61 POST /brand-profiles`（及辅助入口 `brand.py:76`，同组织口径）——**动作前拦截** |
| 唯一持久化落点 | `brand_profiles`（`status='active'` 计） |
| 归档 | 归档动作释放额度（决策 14c），归档入口属持久化落点管理 |

### 7.3 席位维度

| 项 | 位置 |
|---|---|
| 唯一拦截点 | 组织成员邀请/加入入口（`organizations.py:164` 邀请即建行）——邀请前判定 |
| 唯一持久化落点 | `organization_members` |
| 判定 | `(行数 - OWNER数) > max_seats`；OWNER 小写 value |

### 7.4 关键词维度（P1b，与发布同批）

| 项 | 位置 |
|---|---|
| 唯一拦截点 | `seo_keywords.py:23-29` `_add_tracked_keyword`（写入 `SavedKeyword`）——动作前判定 |
| 唯一持久化落点 | `saved_keywords`（`organization_id` 加列随发布迁移同批） |
| 归属链 | 复用 `publish_records.organization_id` 迁移链；回填口径以 @backend 实跑为准（不预设） |
| 判定 | `COUNT(saved_keywords WHERE organization_id=:org) > max_keywords` |

> 另三张关键词表无组织维度、**不作计数源**：`GSCKeywordSnapshot`(:808 按 `property_url`)、`KeywordQuickWin`(:1365 按 `user_id`)、`TrackedKeyword`(`rank_tracking_models.py:64` 按 `config_id` → `rank_tracking_configs`(:19 仅 `user_id`))。

### 7.5 冻结态判定机制（`PLAN_FREEZED`，2026-10-27 指挥官实跑补强——实现零 raise 完全不可达，需补判定逻辑）

> 实跑事实：全仓 `raise PlanFrozenError(...)` 零命中（仅 `resource_quota.py:163` 类定义 + `resource_quota_service.py:26` import）；`check_and_raise` 只有 publish→429 / 其余→403 两个分支 → **文档有冻结态、实现无**。本节省补「机制骨架」，产品口径标注待 @pm 裁决。

1. **判定函数位置（建议）**：统一放 `resource_quota_service.py`（如 `check_frozen_state(db, org_id, feature)`）；`check_and_raise` 内**先判冻结态 → 再判额度**；
2. **判定输入**：组织当前 `plan` → 该 plan 的 `limits`（网站数 / 席位数）；组织**实际存量**（网站 = 该 org `brand_profiles` 中 `status='active'` 数；席位 = `organization_members` 行数 − OWNER 数，决策 15）；
3. **判定条件**：`存量 > 上限` → 冻结态；
4. **冻结态行为**：**新增被拒**（403 `PLAN_FREEZED`）；**查看/编辑/删除存量放行**（⚠️ 删除必须放行——否则用户永远解不开超限）；
5. **与「未知 plan 按 free 降级 + WARNING」（决策 8b）严格区分**：那是**脏数据兜底**，不是冻结态——未知 plan 只降级计数口径，不触发冻结文案；
6. **写入侧口径**（承接 §5.1 第 7 条）：每个写入 `publish_records` 的点必须传**真实 org_id**，不得依赖事后回填；
7. **待 @pm 裁决的 3 个候选**（机制骨架保留，产品口径由 @pm 定）：
   - **触发时机**：A 读取时实时判定（无状态、无需迁移）/ B 降级时标记（需字段 + 迁移）/ C 两者——**A 与「未知 plan 降级兜底」天然区分**（实时判定不落状态），倾向 A，待裁决；
   - **冻结哪些部分**：A 冻结新增不冻结存量 / B 冻结超出的那部分（需定排序规则）；
   - **降级来源**：A 仅 Stripe webhook / B 任何导致上限降低的变更。

---

## 8. 并发与事务边界

### 8.1 结构性事实

| 环境 | 机制 | 原子性 |
|---|---|---|
| 生产 Redis（频次型） | `r.eval(lua)` | ✅ 跨进程 |
| 内存 fallback（频次型） | `asyncio.Lock` | ❌ 仅单进程 |
| **SQLite 测试库** | 不支持 `FOR UPDATE` | ❌ 行锁不可用 |

### 8.2 资源总量型 DB 层保护方案（定案）

> **不接受裸 COUNT 竞态。** count=limit-1 的 DB 状态下两个并发请求同时 count 会双放行。DB 层保护做法（按部署形态选）：

1. **事务 + 条件写入（SQLite 可用）**：把「判定 + 写入」放进同一事务；写入语句带条件（`INSERT ... WHERE NOT EXISTS(超限)` 或先占位后校验），任一步失败整体回滚，不产生半写入；
2. **行锁（Postgres 生产）**：`SELECT ... FOR UPDATE` 锁组织行后再 count——生产可用；SQLite 不可用；
3. **应用层串行化兜底**：按 `organization_id` 一把进程级锁（`asyncio.Lock`）——仅兜底，不替代 DB 层；
4. **并发不变量**：同一时刻只有一次「判定 + 落点写入」成功；成功路径不加额外锁，超限路径返回 429 非阻塞。

**锁粒度**：按 organization_id 维度（每 org 一把，避免全局串行化拖慢全站）。

**失败回滚**：判定与写入同一事务；任一步失败整体回滚（如 publish_records 已 INSERT 但未通过校验 → 回滚，不残留）。

**QA 确定性测法（已采纳）**：造 count=limit-1 的 DB 状态 → 连调两次 checker → 断言第二次 False（非并发也能确定性验证边界）。

---

## 9. 迁移与存量数据边界

- **发布回填**：见 §5.1（**`organization_members` 优先，与运行时同源**；多组织按 `joined_at` 最小取 + WARNING 歧义；`users.organization_id` 弱引用不作为首选；仍 NULL → 置 NULL + WARNING，不臆造；**不得按 user 计**）；
- **发布回填口径已定稿（2026-10-27 指挥官实跑确认，修复项 A）**：回填主体 = `organization_members`，不再「待 @backend 回报后定稿」；
- **存量 plan 分布**：本地 SQLite 0 行，真实分布属生产 Postgres——**只读查询不由本阶段角色代劳**，需数据侧提供快照；实现侧以 `_normalize_plan`（未知 → free + WARNING）兜底；
- **迁移窗口**：P1a 上线前完成 `publish_records.organization_id` 迁移 + 回填 + 审计；回填完成前发布维度按「关联不上不计入组织额度 + WARNING」处理；
- **不变量**：任何迁移不得改变既有业务行为（老数据仍可读），只补计数口径。

---

## 10. 时区（PM 待定项：候选方案 + 各自影响，交裁决）

**现状**：`quota_engine._monthly_key` 用服务器本地日期 `date.today().strftime('%Y-%m')`，非 UTC；后端已建 `_month_start_utc()`——**两套时区口径并存本身是风险点**。

| 候选 | 方案 | 影响 |
|---|---|---|
| **A（现状）** | 沿用服务器本地日期 | 单实例单时区无感知；跨时区/多实例部署时月度窗口漂移（不同实例可能不同月）；与 `_month_start_utc()` 语义分裂 |
| **B（可配置，架构推荐）** | 月度窗口基准时区做成**配置项**（env，默认沿用服务器本地以兼容现状，生产推荐显式设为 UTC 或 Asia/Shanghai） | 消除两套口径；一次性配置后行为稳定；发布维度与频次型**共用同一配置**（避免同月两套边界） |
| **C（直接切 UTC）** | 无条件切 UTC | 行为一次性变化（历史窗口可能叠加/跳变）；若生产未同时配置则与现状不一致 |

**裁决点**：PM 未拍板。架构建议 **B（可配置）**；在裁决前，发布维度月度去重与频次型沿用同一时区来源（都与 `quota_engine` 对齐），避免 P1a 内部再分裂。此决策不阻塞 P1a 实现（发布维度实现先按配置读取，默认值即现状行为，裁决后改配置即可）。

---

## 11. Stripe webhook（商业漏洞，P1 必修）

### 11.1 两处漏洞（都要改）

| 分支 | 位置 | 现状 | 修复 |
|---|---|---|---|
| `_handle_subscription_created` | `stripe_service.py:173-197`（`org.plan = subscription.get("metadata",{}).get("plan", "pro")`） | 缺 plan 默认 **pro** → 免费用户被升 pro | 默认 **free** + WARNING |
| `_handle_subscription_updated` | `stripe_service.py:199-...`（`if new_plan: org.plan = new_plan`） | 未知值直接写入（如 `"vip"`） | 未知 plan → **free** + WARNING（PM 决策 8b） |

### 11.2 不要动的

- `create_subscription`（`:95`）——正常路径总带 `metadata={"org_id":..., "plan": plan}`，安全。

### 11.3 类名陷阱

文件 `stripe_service.py`，类名是 **`BillingService`**（`:26`），工厂 `get_billing_service()`（`:231`）。**没有 `StripeService` 类**——引用必须用 `BillingService`（QA 曾因此误写 4 个假红灯）。

---

## 12. 归属边界（多角色同仓铁律）

| 路径 | 归属 |
|---|---|
| `docs/design/architecture-pricing-p1.md`（本文件） | ✅ @architect |
| `pricing.json` / `PRICING.md` / `architecture-pricing-p0.md` | @architect —— **本单不动** |
| `backend/services/resource_quota.py` + `backend/**` | @backend |
| `backend/tests/**` | @qa |
| `frontend/**` | @frontend |
| `docs/使用说明.md` / `DEVELOPMENT_PLAN.md` | PM（P0 已 9 列收口，P1 不动） |
| `workspace/pricing/` | 工作记录（P1 权威以本文档 + `P1a-实现契约.md` + `PM-决策记录.md` 为准） |

**铁律**：不 commit、不 push（指挥官统一提交并统一申请 push 授权）；显式 `git add` 指定文件，禁 `git add -A`。

---

## 13. 附录：`P1a-实现契约.md` 12 节对照

| `P1a-实现契约.md` 节 | 本文档对应 |
|---|---|
| 一、checker 签名 | §4（判定式） |
| 二、三维判定式 | §4 |
| 三、role 小写 | §4.1 |
| 四、错误契约 | §6 |
| 五、未知 plan | §9 / §11.1 |
| 六、Stripe webhook | §11 |
| 七、批量发布绕过 | §7.1 |
| 八、publish_records.organization_id | §5.1 |
| 九、并发 | §8 |
| 十、时区 | §10 |
| 十一、归属边界 | §12 |
| 十二、QA 测试文件 | §3.4 验证 / §8.2 测法 |

---

## 14. 派生规则（P1 版）

沿用 P0 §14.1 精神，P1 专属补强：

1. `pricing.json` 仍是**唯一机器可读事实源**；`PRICING.md` / API / 前端 / 文档均为派生；
2. 派生处不得出现价格、权益、额度**字面量**（后端禁止硬编码金额/额度，前端禁止硬编码 plans，文档禁止手写价格表）；
3. 派生定价表必须覆盖 `pricing.json` `limits` 的**全部 6 个 `max_*` 维度**（列完整性，少一列即派生缺陷）；
4. **上游权威**：`pricing.json` 与其上游（Daniel 商业口径原文）冲突时，**以 Daniel 原文为准并回报 Daniel 重新确认**（P0 曾发生多方同向漂移，此规则是追溯链兜底）；
5. P1 新增：**映射层本身也是派生**——feature 枚举 ↔ limits key 的映射表必须与 `pricing.json` 键集一致，未知 key 抛错（§3.3），任意新增维度必须同步映射表与自检；
6. 额度「只透出不拦截」的 P0 现状，随 P1a 逐维度变为「管控」——每个维度切换后须回归验证（透出仍正确、拦截生效、无绕过口）。

---

## 15. 交付物索引（P1 阶段）

### 15.1 本阶段架构侧产出

| 编号 | 文件/提交 | 落地内容 |
|---|---|---|
| P1-D1 | `docs/design/architecture-pricing-p1.md`（本文件，工作区待提交） | P1 唯一权威：范围 / 两套机制 / 映射层 / 三维判定式 / 错误契约 / 拦截点 / 并发 / 迁移 / 时区 / Stripe / 边界 / 派生规则 |
| P1-D2 | `workspace/pricing/` 各过程记录（指挥官 / PM / @qa 产出） | 过程记录，不具权威 |

> **门禁已落地登记（2026-10-27）**：第 7 道门禁「错误码逐档一致性」= `scripts/p1a_message_contract_check.py`（commit `632e0d7d`，登记于 `0ecc44cd`，已接入 `p1a_stage_gate.py`）——运行时探针（造 6 档场景 → 比对 `message` 与契约模板 + 校验 `error_code` 拼写），弥补 `check_arch_contract.py` 只查文档不查实现的盲区（正是该盲区让「实现 `PLAN_FROZEN` 拼错」与「冻结态零实现」未被抓到）。当前 7 道门禁全绿（契约符合度 16/16 · 定价审计 6 项 · 架构口径 6/6 · 测试卫生 · 预检主体一致性 · 文案/错误码逐档一致性 · P0 基线全量）。

> P1a 实现与测试由 @backend / @qa 提交，落地后在本文档追加索引（编号 / 提交哈希 / 落地内容一一对应）。

### 15.2 P1a 前置检查清单（对齐 PM 决策记录）

- [ ] 映射层全量覆盖：9 个 QuotaFeature + 资源总量维度 ↔ 事实源键；未知 key fail-fast 自检（§3）；
- [ ] 发布 4 入口统一写 `publish_records`（绕过口已根治，决策 11 方案 1）；关键词 `saved_keywords` 归属链同批（§7.4）；
- [ ] `publish_records.organization_id` 迁移 + 回填（口径以 @backend 实跑为准，NULL+WARNING）+ 审计；
- [ ] 网站判定用 `brand_profiles status='active'`（不查 `brands`）；存量 `brands` 处置已定稿 = 保持现状（§5.4，选 B：不冻结展示、不考虑额度、不加 organization_id）；
- [ ] Stripe 两分支未知 plan → free + WARNING（`create_subscription` 不动）；
- [ ] 网站创建/归档、成员邀请/剔除、发布、关键词四拦截点接线；role 小写比较；
- [ ] 错误契约：403 `PLAN_LIMIT_EXCEEDED`（资源总量）/ 429 `PLAN_QUOTA_EXCEEDED`（频次）/ `PLAN_FREEZED`（冻结）；`data.plan` 中文名 / `data.plan_id` / upgrade_url / contact_sales；message 无英文 feature 名（§6）；
- [ ] 冻结态判定机制接线：`check_frozen_state`（先判冻结态 → 再判额度）；存量 > 上限 → 403 `PLAN_FREEZED`；查看/编辑/删除存量放行（§7.5）；拼写 `PLAN_FREEZED` 非 `PLAN_FROZEN`（§6.3 防错锚点）；
- [ ] 无组织归属档：`PLAN_NO_ORG`（403，契约 §4.1 第 7 档，2026-10-27 补）——发布额度强制按组织计数时 org_id 解析不出 → 显式拒绝，不得复用频次型/资源总量型错误码（契约 `00bfdd17`）；
- [ ] 禁止措辞：message 中「{套餐名}」后不得再跟「套餐」；资源名不带「数量/篇数/次数/席位」后缀（契约 §4.1 终审定稿 `26106290`）；
- [ ] DB 层并发保护 + 确定性并发测试（count=limit-1 连调两次第二次拒绝）；
- [ ] 时区配置项按 PM 裁决落地（§10）；未裁决前与现有频次型同源对齐；
- [ ] 机械校验 `scripts/p1a_contract_check.py` 退出码 0。

---

## 16. 与既有文档的关系

| 文档 | 作用 |
|---|---|
| `architecture-pricing-p0.md` | P0 口径（定价事实源 / 派生链 / 展示 / §14 派生规则 / §15 交付索引），P1 的上游；本次未改 |
| `workspace/pricing/P1-派单依据.md` / `P1-技术底数.md` / `P1-测试策略预研.md` | 指挥官 / @qa 过程记录，**非权威**，以本文档为准 |
| `workspace/pricing/P1a-实现契约.md` | 已拍板实现契约（checker 签名、判定式、归属边界），本文档对齐引用 |
| `workspace/pricing/PM-决策记录.md` | 21 条产品决策权威来源，本文档逐条对齐 |
| `scripts/p1a_contract_check.py` | 契约机械校验（双向反向验证过），作为 §3.4 验证方法落地形态 |

---

## 17. P2 架构侧方案（G/H/I，2026-10-28 裁定）

> **口径事实源**：`workspace/pricing/P2-需求文档.md`（PM 定稿 AC-P2-01~31）+ `P1b-权威口径速查表.md`（§0~§93，冲突时以速查表为准）。
> **本节省为架构侧方案/口径裁定**：`backend/services/**`/`backend/models/**`/`backend/alembic/**` 属 @backend，落地代码由其执行；@architect 不直接改。

### 17.1 任务 G：双 PLAN_NAMES_CN 副本收敛（AC-P2-19 / AC-P2-20）

#### 17.1.1 现状实跑（2026-10-28）

- **唯一定义已成立**：`backend/services/resource_quota_service.py:46` 是 `PLAN_NAMES_CN` 全仓唯一字典定义（free→免费版 / pro→专业版 / agency→代理版 / enterprise→企业版）；
- **委托引用已成立**：`backend/services/resource_quota.py:52-55` 的 `_cn_plan_name()` 函数内 `from backend.services.resource_quota_service import PLAN_NAMES_CN`（**函数内延迟 import**，避免模块顶层循环依赖），返回 `PLAN_NAMES_CN.get(plan_id, plan_id)`；
- 引用方（7 文件）：`exceptions.py` / `main.py` / `api_response.py` / `content_optimization.py` / `resource_quota_service.py` / `resource_quota.py` / `test_p1b_quota_contract.py`——**均无第二份字典定义**。

#### 17.1.2 裁定

- **AC-P2-19 已满足（无需代码改动，仅需测试锁）**：唯一来源 = `resource_quota_service.PLAN_NAMES_CN`；委托引用方式 = `_cn_plan_name()` 函数内延迟 import（保持，符合循环依赖规避）；
- **AC-P2-20（漂移测试）待加**（归属 @qa 加测试，@architect 出规格）：
  - 测试 1（同源断言）：`resource_quota._cn_plan_name("free") == resource_quota_service.PLAN_NAMES_CN["free"]`，且遍历 4 档（free/pro/agency/enterprise）都相等——**代码级阻断**（非源码文本包含式判据）；
  - 测试 2（行为断言）：`resource_quota` 抛 `PlanLimitExceededError(plan_id="free")` → 响应体 `data.plan == "免费版"`（运行时行为，走生产 app TestClient，`raise_server_exceptions=False`）；
  - **不要求**新增「改一处→两路径同步」的变异测试（成本 > 收益），用测试 1 的同源断言即可防回归。

### 17.2 任务 H：生产库迁移状态核验的架构/口径裁定（配合 @backend 任务 C）

#### 17.2.1 实跑证据（2026-10-28，本地源码树）

- **alembic 链单一 head**：`p1b_saved_keywords_org_v1`（39 个版本，无分叉）；
- **P1b 两迁移预期序列**（供只读比对）：
  ```
  ... → p1a_publish_org_id_v1 → p1a_org_ownership_v1 → p1a_publish_batch_id_v1
       → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1 (HEAD)
  ```
  - `p1b_quota_usage_v1`（`2026_10_28_p1b_quota_usage.py`）= 建 `quota_usage` 表（决策 24 权威源）；
  - `p1b_saved_keywords_org_v1`（`2026_10_28_p1b_saved_keywords_org.py`）= `saved_keywords.organization_id` 列 + 索引 + 回填；
- **生产 PG 需核对**：`alembic_version` 表当前版本是否 = `p1b_saved_keywords_org_v1`（已上线）或至少 ≥ `p1b_quota_usage_v1`（部分上线）；
- **@backend 只读探测顺序**：先读 `backend/core/database_config.py` 确认真实 `DATABASE_URL` 路径（⛔ 禁凭目录名猜）→ 只读 `SELECT version_num FROM alembic_version` → 比对上述序列。⛔ 严禁对生产 PG 做任何写操作。

#### 17.2.2 「待 Daniel 授权」上线计划裁定

- **若生产版本 < `p1b_quota_usage_v1`（未迁移）**：
  1. **方案形态**：准备一次性上线包（`alembic upgrade head` 针对生产 PG），但 **⛔ 不执行**——由 Daniel 亲手在授权窗口执行（Daniel 红线：不擅自上线/切 live）；
  2. **前置验收（Daniel 执行前）**：本地/隔离库全量回归绿（已 1181 passed）+ 门禁全绿 + `alembic upgrade head --sql` 生成 SQL 审阅（只读、不连生产）；
  3. **上线后验收（@backend 只读）**：`alembic_version` = `p1b_saved_keywords_org_v1`，`quota_usage` 表存在、`saved_keywords.organization_id` 列存在；
  4. **回滚路径**：`alembic downgrade p1a_publish_batch_id_v1`（回到 P1a 链尾）——仅在 Daniel 决策下执行，不默认准备。

### 17.3 任务 I：双导入路径根治分批评估（AC-P2-16~18）

#### 17.3.1 现状（实跑）

- `from backend.core.*` = 204 处；`from core.*` = 73 处 / 37 文件；`backend/core/` 4 文件自循环（settings/organization_deps/database_config/compat_db）；
- 真根因：同一份 `backend/core/exceptions.py` 被加载成两个模块对象 → `api_response.py:541 isinstance` 只认 `backend.core` 版 → `core.*` 路径抛异常 → **500 + data/details 全丢**（§74 实锤）；
- 根治方向 = 仓级统一前缀 `from core.*` → `from backend.core.*`（73 处/37 文件）。

#### 17.3.2 分批方案（评估 + 影响面 + 回归风险）

| 批 | 内容 | 影响面 | 回归风险 | 依赖 |
|---|---|---|---|---|
| 批 1（零风险） | `main.py:135` `db_manager` 收敛 + `main.py:623` core 版 `QuotaExceededError` 收敛 | main.py 2 行 | 低（改动最小，先消除单例分裂第一现场） | 无 |
| 批 2 | `backend/core/` 包内部 4 文件自循环收敛到 `backend.core` | core 包 4 文件 | 中（包内部相互引用，需从最底层 settings 开始） | 批 1 完成 |
| 批 3 | services/ 8 文件（含 `workflow_engine` ×2 / `website_audit_service` 等）收敛 | services 8 文件 | 中（服务层被多处引用，需每批改完跑全量） | 批 2 完成 |
| 批 4 | routers/ 14 文件收敛 | routers 14 文件 | 中高（路由层改动面大，需逐路由回归） | @backend 高危 DELETE 守卫先落地（防误删/越权放大） |
| 批 5（收尾） | 全仓复扫 `rg -c "from core\."` = 0 + `pytest` 全量 | 全仓 | 低（机械验证） | 批 1-4 完成 |

#### 17.3.3 关键约束

- **⛔ 禁止用「去掉 sys.path 里的 backend/」解决**（73 处 `from core.*` 直接 ImportError 全炸）——必须逐文件改前缀；
- **⛔ 过程中禁止新增第三方导入路径**（不引入 `services.xxx` 等新形态，统一 `backend.*`）；
- **每批验收**：该批文件 `rg -c "from core\."` = 0 + 改完跑全量 pytest（防 mock 污染）；
- **与 P0.5 批次 1 第 6 项关系**：本任务 I = P0.5 批次 1 第 6 项的详细分批落地评估，归属 @backend 执行、@qa 加门禁（与第⑩道同批接入 `p1a_stage_gate.py`）。

### 17.4 生产级缺陷裁定：历史库缺列断链（2026-10-28，§98 实锤）

> **实跑证据（本地 SQLite + 主仓/worktree 对比）**：`saved_keywords` 表缺 `organization_id` 列（`PRAGMA table_info` 13 列无此列）；模型层 `db_models.py:348` 有该列；本地 `alembic_version = p1a_publish_batch_id_v1`（停在 P1a 链尾、未跑 p1b 两迁移）→ **4 个使用点全部报错**（seo_keywords.py:35 写入 / :56 列表 / :79 删除 / resource_quota.py:444 关键词配额计数）。**全量 1181 passed 未抓到** = 测试库每次 `create_all` 全新 → 测不出历史库缺列。

#### 17.4.1 ① 历史库自愈（修法 B）：落**丙：独立 `backend/core/schema_bootstrap.py`**

- **裁定**：采纳指挥官倾向**丙**——独立模块 `schema_bootstrap.py`，由 `main.py` lifespan 启动时调用；职责单一（`sa.inspect` 判列存在 → 缺列 `ALTER TABLE ADD COLUMN`），可单独测试，不污染 lifespan 逻辑；
- **判定口径**：用 `sa.inspect(conn)` 判列存在（**禁 PRAGMA**，PG/SQLite 双兼容——与 `2026_10_28_p1b_saved_keywords_org.py` 写法一致）；自愈动作 = `ALTER TABLE saved_keywords ADD COLUMN organization_id INTEGER`（nullable，与迁移一致）；
- **修法 A + B 并存**：A = `alembic upgrade head`（保证 alembic_version 正确）；B = schema_bootstrap 自愈（保证**任何未跑迁移的库都能自愈**）——**不假设生产库跑过迁移**（.env host 占位符、无凭据未核验）；
- **可验证判据**（指挥官 §69.1/§67.3 教训）：① 造一个无 organization_id 列的库（模拟历史库）→ 启动 app → `PRAGMA table_info` 有该列；② 正常库启动 → 无多余 DDL；③ 单测：`schema_bootstrap` 幂等（重复调用不重复加列）。

#### 17.4.1-b schema_bootstrap 接口契约（2026-10-28 指挥官问询裁定，供第 ⑫ 道门禁）

- **① 函数名 + 签名**：`ensure_schema(conn) -> list[str]`——入参为 SQLAlchemy 可执行连接（与 `sa.inspect(conn)` 兼容；`db_manager` / Session / Engine 均可传，函数内部统一 `conn.execute(text(...))`）；**返回本次实际执行的 DDL 语句列表**（空列表 = 库已是最新、零自愈）——返回值供测试断言与门禁观测「本次是否发生了自愈」；⛔ 不抛异常表示成功，异常上抛由 lifespan 记录。
- **② lifespan 调用位置**：在 `db_manager.test_connection()` **之后**、`engine.rebuild_cache_from_db()` **之前**（`main.py:199` 与 `:227` 之间）——理由：`rebuild_cache_from_db()` 读 `quota_usage` 表（`quota_engine.py:359`），历史库若缺该表/缺列会在重建时失败；schema_bootstrap 必须先确保表/列存在。**同时要先于** `create_all` 分支（`:237` 开发/测试环境 `init_database()` 之前）——create_all 会按当前模型建表（含 organization_id），若在其后自愈就永远发现不了历史库缺列。
- **③ 与 `alembic upgrade head` 的关系**：**互补不冲突**——A（upgrade head）负责 `alembic_version` 正确 + 完整 schema；B（schema_bootstrap）负责**已跑过 A 之前的历史库**的最短自愈路径（只补缺列，不做完整迁移）。两者顺序：
  - 生产：`validate_production_migrations()`（`main.py:241` 已存在，确保单 head）→ Daniel 授权窗口执行 `upgrade head` → 正常启动；若生产库因故未跑迁移 → schema_bootstrap 补缺列使应用可用（**但这不替代 upgrade head**——`alembic_version` 仍停在旧版本，后续需 Daniel 授权补跑）；
  - 开发/测试：create_all 建全量新库 → schema_bootstrap 运行时判列全存在 → 零 DDL（幂等）；历史库（create_all 之前的旧库）→ schema_bootstrap 补缺列。
- **④ 幂等性**：**每次启动都检查**（不做「只跑一次」的版本标记）——理由：① `sa.inspect` 判列存在成本极低（启动一次）；② 「版本标记只跑一次」需要额外状态表/字段，本身又是新的迁移面；③ 每次检查天然幂等（无列 → 加列；有列 → 跳过），满足 §17.4.1 判据③。**自愈动作本身幂等**：`ALTER TABLE ... ADD COLUMN` 只在列不存在时执行（inspect 先行），重复启动不重复加列。
- **⑤ 与双导入顺序（§17.4.4）**：schema_bootstrap 模块从第一行用 `from backend.core.schema_bootstrap import ensure_schema`（单一 `backend.core.*` 形态，其内部依赖也全 `backend.core.*`）——不让它成为双导入第 38 个文件；第 ⑫ 道门禁（历史库缺列自愈守卫）判据 = 造无列库 → `ensure_schema` 返回含 `ALTER TABLE` 的列表 → 再调用返回空列表（幂等）；⛔ 失败路径自测用临时目录副本，禁改工作区。
- **⑥ 「丙」验收判据（2026-10-28 指挥官问询补，历史库场景三断言）**：
  1. **自愈生效**：造无 `organization_id` 列的 `saved_keywords` 库（历史库场景，⛔ 测试库 create_all 全新测不出）→ 启动 app / 调 `ensure_schema` → `PRAGMA table_info(saved_keywords)` **有该列**；
  2. **alembic_version 不变**：自愈后 `alembic_version` 仍 = 原值（如 `p1a_publish_batch_id_v1`）——schema_bootstrap 只补列，⛔ 不改版本（与 §17.4.1-b ③「不替代 upgrade head」一致）；
  3. **幂等**：二次调用 `ensure_schema` → 返回空列表（无多余 DDL，不重复加列）→ 不报错；
  - **验收命令形态**：造历史库 → `pytest backend/tests/...历史库用例` → 三断言全绿；⛔ 1182 全量 passed 不算数（测试库全新，永远有列）。
- **⑥-b ⭐ 空库启动断言（2026-10-28 指挥官追加，证伪生命周期顺序的真判据）**：
  - **场景**：造**空库**（无任何表）→ 跑 app 启动 → 断言 `saved_keywords` 表存在 **且** 有 `organization_id` 列；
  - **为什么能证伪顺序**：空库上 `create_all` 会**按当前模型**建出**带新列**的表 → 若自愈错误地放在 `create_all` **之后**，这条断言会显示「列存在（但那是 create_all 加的，不是自愈加的）」→ **假绿**；
  - **区分手段**：看 `ensure_schema` 的**返回值**——空库场景下自愈发生在 create_all 之前 → `ensure_schema` 应返回**含 ALTER 的列表**（证明列是自愈补的）；若返回空列表但列存在（且是空库）→ 说明自愈未跑或顺序错 → 判失败；
  - **已加入 @qa 用例要求**（指挥官转达）。
- **⑦ 丙落地方案四条裁定（2026-10-28 指挥官问询，@backend 开工依据）**：
  1. **DDL 语句形态**：`ALTER TABLE ... ADD COLUMN`（SQLAlchemy 方言中立 `text()`，⛔ 禁 SQLite 专属语法）；
  2. **返回值语义**：`list[str]` 只放**实际执行的 DDL 描述**（如 `["ALTER TABLE saved_keywords ADD COLUMN organization_id INTEGER"]`）——空列表 = 无需变更，幂等判据 = 二次调用返回空列表，返回值可被门禁静态校验；
  3. **列存在但类型/长度不符**：⛔ 只管「列是否存在」，不管类型（不做类型迁移——那是 alembic 的活）；**职责单一**，避免两套迁移面；
  4. **alembic_version**：⛔ **绝对不动**（§17.4.1-b③「不替代 upgrade head」硬要求）。

#### 17.4.2 ② 迁移文件合并进主仓的路径（双 head 风险裁定）

- **实跑结论：不会产生多 head**——worktree 链 `geo_mentions_sentiment_v1（主仓 head）→ p1a_publish_org_id_v1 → p1a_org_ownership_v1 → p1a_publish_batch_id_v1 → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1`，**down_revision 完美衔接主仓 head**，合并后 `alembic heads` 仍 = 单一 `p1b_saved_keywords_org_v1`；
- **合并方式裁定**：直接拷 5 个 p1a/p1b 迁移文件（`2026_10_27_p1a_org_ownership.py` / `2026_10_27_p1a_publish_batch_id.py` / `2026_10_27_p1a_publish_org_id.py` / `2026_10_28_p1b_quota_usage.py` / `2026_10_28_p1b_saved_keywords_org.py`）到主仓 `backend/alembic/versions/`——**不 squash**（保留决策链可追溯；文件已是独立版本、内容即终版）；走**PR**（主仓有 openseo-mcp 分支 merge 冲突，须独立 PR 合并）；
- **合并后必检**：`alembic heads` 单一 head + 全量 pytest 绿；
- **门禁建议（第 ⑪ 道）**：`alembic heads` 数量 > 1 → 阻断（`p1a_stage_gate.py` 加一道检查）——防止未来再次分叉。**判据 = alembic 亲跑输出解析，⛔ 禁源码文本包含式判据**（元组 `down_revision` / `None` 形式会误判——§99.4 纪律）：

  ```python
  # 第 ⑪ 道：迁移链单 head 检查（与 @qa 第 ⑩ 道同规格：实跑输出判据 + 双向变异自测）
  import subprocess, sys
  out = subprocess.run(
      [sys.executable, "-m", "alembic", "heads"],
      cwd=BACKEND_DIR, capture_output=True, text=True)   # ⚠️ cwd 必须是 backend/（script_location 才能解析）
  if out.returncode != 0:
      print(f"❌ alembic heads 执行失败: {out.stderr[:500]}"); sys.exit(1)
  revs = [l.split(" (")[0].strip() for l in out.stdout.splitlines() if l.strip()]
  if len(revs) != 1:
      print(f"❌ 迁移链分叉：{len(revs)} 个 head -> {revs}"); sys.exit(1)
  print(f"✅ 迁移链单 head：{revs[0]}"); sys.exit(0)
  ```

- **判据有效性双向自测（与第 ⑩ 道同规格）**：
  - 变异 A（真的分叉）：临时目录副本里复制一个 p1b 迁移并改 `down_revision = None` → 门禁必须**转红**；
  - 变异 B（还原）→ 删除该副本 → 门禁必须**回绿** + `REAL_EXIT=0`；
  - ⛔ **失败路径自测绝不能改工作区文件**——复制到临时目录做副本再变异（技能 `gate-script-self-test-safety`）。

#### 17.4.3 ③ 守卫基线纳入「是否已跑 P1b 迁移」

- **裁定**：`reset_quota_engine_for_tests` 的 DELETE 守卫判定基线加一条——**目标库 `alembic_version` 不含 `p1b_*` → 视为历史库 → 不允许 DELETE**（历史库的 `quota_usage` 可能是唯一数据）：
  ```
  if 'p1b_' not in (alembic_version or ''): raise RuntimeError('历史库未跑 P1b 迁移，禁止 DELETE')
  ```
- **与历史库自愈同套判定**：守卫与 schema_bootstrap 都用「alembic_version / sa.inspect 判列存在」做前置，不重复造轮子；
- **可验证判据**：造 `alembic_version = p1a_publish_batch_id_v1` 的库 → 守卫拒绝 DELETE（exit≠0）；正常库 → 允许。

#### 17.4.3-b 守卫四硬要求 + 统一判据（2026-10-28 指挥官合并需求，@backend/@architect 同一套，禁写两套）

> 指挥官已把 `reset_quota_engine_for_tests` 无环境守卫与 schema_bootstrap 合并为一个待办（避免 @backend 写两套）。**本段为架构侧统一判据，@backend 实现、@qa 门禁引用**。实跑依据：`backend/tests/conftest.py:74-95`（`AG_TEST_DATABASE_URL` 设则走 PG；否则 SQLite 于 `ag-pytest-` 前缀临时目录）。

1. **SQLite 目标库路径**：须在 **`ag-pytest-` 前缀临时目录内**（`os.path.realpath` 比对防穿越）——比「路径含 test」更准；
2. **`alembic_version` 不含 `p1b_*` → 视为历史库 → 禁 DELETE**（`quota_usage` 可能是唯一数据）；
3. **目标是 PostgreSQL 时 `raise` 而非静默跳过**——静默跳过会让「配额隔离失效」表现为断言莫名失败、几乎无法排查；
4. **显式测试标识口子（与 @backend 对齐的唯一判据）**：`AG_TEST_DATABASE_URL` 明确指向 **QA 自建测试库**时允许 DELETE——判据 = 环境变量存在 + **库名含显式 `test` 标识**（`dbname` 小写含 `"test"`；⛔ 不含 `test` 的 URL 一律 raise，即使设了变量——防误指向生产/共享库）。

#### 17.4.3-c ⭐ 守卫抽纯函数 + 单测（2026-10-28 指挥官结构性改进裁定，硬要求）

> **背景**：@backend 双向变异自测把变异落在生产代码（`quota_engine.py` 写 `if False:  # MUTATION`）→ 08:47 全量 1192 errors。动机对（失败路径必须证明）、落点错（守卫=生产代码，变异版留工作区即污染并发实跑/CI）。
> **裁定**：守卫逻辑**必须抽纯函数**，失败路径自测变成**纯函数级单测**（零生产代码改动、可进 CI 永久守护、@qa 可独立审）。

- **纯函数签名（硬要求）**：
  ```python
  def check_reset_safety(
      sqlite_path: str | None,        # SQLite 目标库绝对路径（无则 None）
      db_type: str,                   # "sqlite" / "postgresql"
      alembic_version: str | None,    # 目标库 alembic_version（无版本表则 None/""）
      test_pg_url: str | None,        # AG_TEST_DATABASE_URL 显式配置（无则 None）
  ) -> None:
      """守卫判据（架构 §17.4.3-b/c）。判据不满足抛 RuntimeError；满足无返回值。"""
  ```
  - 生产代码只有一行调用：`check_reset_safety(...)`（抛异常即拒绝，`reset_quota_engine_for_tests` 调它后再 DELETE）；
  - **⛔ 纯函数内不允许 IO/文件系统/env 读取**——所有判据入参由调用方（守卫入口）填好，保证单测可纯内存构造；
  - **单测（backend/tests/，可进 CI 永久守护）**：
    ```python
    @pytest.mark.parametrize("sqlite_path,db_type,ver,test_pg_url", [
        ("/tmp/ag-pytest-x/test.db", "sqlite", "p1b_xxx", None),   # ✅ 放行
        ("/tmp/other/test.db",       "sqlite", "p1b_xxx", None),   # raise 守卫①
        ("/tmp/ag-pytest-x/test.db", "sqlite", "p1a_xxx", None),   # raise 守卫②
        ("/tmp/ag-pytest-x/test.db", "sqlite", "",       None),    # raise 守卫②
        (None, "postgresql", "", None),                            # raise 守卫③
    ])
    def test_guard(...): ...
    ```
- **守卫③ URL 收紧判据（2026-10-28 追加）**：`AG_TEST_DATABASE_URL` 仅「URL 相等」不够（设成生产库 URL 就放行）→ **必须 URL 相等 且 URL 自身含显式测试标识**（库名/host 含 `test`/`qa`/`tmp` 之一，判据与 §17.4.3-b 第 4 条同源：`dbname` 小写含 `test` 或 host 含 `test`/`qa`/`tmp`；⛔ 两者都不含 → raise）。
- **验收**：① 单测 5 用例全绿（parametrize 覆盖放行/①②③各 raise）② 变异自测零生产代码改动（纯单测天然满足 gate-script-self-test-safety）③ CI 集成后成为守卫「有效」的永久守护（非一次性取证）。

> **演进说明（2026-10-28）**：下方 `_guard_delete_target` 为 §17.4.3-b 初版骨架，已被 §17.4.3-c 纯函数 `check_reset_safety` **取代为新硬要求**（@backend 已实现守卫，按纯函数签名演进即可；旧骨架保留作判据可读参考，⛔ 不按旧骨架实现新调用）。

```python
def _guard_delete_target() -> None:
    """reset_quota_engine_for_tests DELETE 前置守卫（架构 §17.4.3-b，@backend/@qa 同一套判据）"""
    import os
    # ① 目标库 alembic_version 前置（历史库禁删）
    from backend.core.database_config import db_manager
    row = db_manager.execute_query("SELECT version_num FROM alembic_version")  # 只读
    ver = (row[0][0] if row else "") or ""
    if "p1b_" not in ver:
        raise RuntimeError("历史库未跑 P1b 迁移，禁止 DELETE quota_usage")
    # ② SQLite：路径必须在 ag-pytest- 前缀临时目录内（realpath 防穿越）
    sqlite_path = os.environ.get("SQLITE_DATABASE_FILE", "")
    if sqlite_path and "ag-pytest-" not in os.path.realpath(sqlite_path):
        raise RuntimeError(f"SQLite 目标库不在 ag-pytest- 临时目录: {sqlite_path}")
    # ③ PG：显式测试标识才放行，否则 raise（不静默跳过）
    pg_url = os.environ.get("AG_TEST_DATABASE_URL", "").strip()
    db_type = os.environ.get("DATABASE_TYPE", "").lower()
    if db_type == "postgresql" or pg_url:
        dbname = (pg_url.split("/")[-1] or "").split("?")[0].lower()
        if not (pg_url and "test" in dbname):
            raise RuntimeError(f"PG 目标库无显式测试标识，禁止 DELETE: {pg_url or '(DATABASE_TYPE=postgresql)'}")
    # 通过 → 允许 DELETE
```

#### 17.4.4 任务 I 顺序耦合裁定：schema 自愈（§17.4.1）先于导入收敛（§17.3）

- **裁定**：**先做 schema_bootstrap 自愈，再做双导入收敛**（两者都动 `main.py`，同批或明确先后）：
  - schema_bootstrap（批 0）先行——它解决**当前已生效的缺列故障**（关键词功能完全不可用），优先级最高；
  - 双导入批 1（main.py:135/:623 收敛）紧随——此时 schema_bootstrap 代码已用 `backend.core.*` 形态（避免「自愈代码 import 路径不一致」的诡异错误）；
  - **中间态约束**：schema_bootstrap 模块本身从第一行就用 `from backend.core.schema_bootstrap import ...`（单一导入形态），其内部依赖也全用 `backend.core.*`——不让它成为「双导入」的第 38 个文件。

#### 17.4.5 §14 方法论补一条（历史库场景）

- **迁移类缺陷必须用「历史库」场景验证**，不能只靠全量测试兜底（测试库每次 create_all 全新 → 永远有列 → 测不出历史库缺列）；
- **验证形态**：造一个「停在旧 alembic_version 的库」（如 downgrade 到 p1a_publish_batch_id_v1 或建库后删列）→ 跑启动自愈 → 断言功能可用——进 QA 用例。

### 17.5 第⑬道门禁规格：函数内同名 import 遮蔽（AST 级，@orchestrator 实现）

> **来源**：`main.py` lifespan 曾出现「模块级 `db_manager` + 函数内同名 `from ... import db_manager`」→ 函数整体把该名视为局部变量 → 函数前段引用触发 `UnboundLocalError`。本门禁识别的是 Python 作用域行为，不是源码字符串模式，必须用 AST。

#### 17.5.1 扫描范围与绑定模型

- **扫描范围**：对传入的源码根目录递归扫描 `*.py`，每个文件独立 `ast.parse`；门禁变异必须扫描临时副本根目录，⛔ 不绑定仓库绝对路径；
- **模块级绑定集合 `M`**：模块顶层的 `ImportFrom`/`Import` 绑定名、顶层 `Assign`/`AnnAssign`/`FunctionDef`/`AsyncFunctionDef`/`ClassDef` 名；`from x import y as z` 绑定 `z`，无 alias 绑定 `y`；
- **函数局部绑定集合 `L(f)`**：函数体及其直接嵌套语句中的 `ImportFrom`/`Import`、赋值目标、函数/类定义、`for`/`with`/`except`/`namedexpr` 绑定目标；**不把子函数/子类内部绑定泄漏到外层函数**；参数名属于局部绑定但不作为本规则违规（参数遮蔽需另立规则）；
- **使用集合 `U(f)`**：函数作用域内 `ast.Load` 的名字，排除嵌套函数/类作用域；
- **违规判据**：对每个函数 `f`，计算 `S = M ∩ L(f)`；仅当 `S ∩ U(f)` 非空时报告违规。报告文件、函数限定名、名称、模块级绑定位置、函数内绑定位置和首次 Load 行号。

#### 17.5.2 三种情形的固定期望

| 情形 | 示例 | 期望 |
|---|---|---|
| 真违规 | 模块级 `from backend.core.database_config import db_manager`；函数内再次 import `db_manager`；函数前段使用 `db_manager.test_connection()` | **阻断（exit=1）**：局部绑定遮蔽模块绑定，可能触发 `UnboundLocalError` |
| 合法同形态 A | 模块级有 `db_manager`；函数内没有同名 import/绑定；函数使用模块级 `db_manager` | **通过（exit=0）** |
| 合法同形态 B | 模块级有同名 import；函数内同名 import 存在但函数体不使用该名 | **通过（exit=0）**：虽不优雅，但不触发本规则的未赋值风险 |

> 本门禁**不**把「所有函数内同名 import」一律判红；必须满足「模块级同名 + 函数局部同名绑定 + 函数作用域实际 Load 使用」三条件，避免误报。

#### 17.5.3 双向自测与零污染

- **正向变异**：临时目录复制待扫源码文件，注入「模块级 import + 函数内同名 import + 函数内使用」三件套 → 第⑬道必须 `exit=1`，报告具体文件/函数/名称；
- **反向变异**：临时目录副本注入「模块级同名 import + 函数内同名 import，但不使用该名」→ 第⑬道必须 `exit=0`；
- **还原验证**：删除临时副本/恢复副本后再次扫描 → `exit=0`，工作区文件 hash 不变；
- ⛔ **禁止直接修改工作区做变异**；⛔ 不能只改判据让它报红；变异载体必须是扫描器实际递归到的临时源码文件。

### 17.6 双导入路径门禁分层裁定（P0.5 第⑥项配套）

- **第 1 层：AST 遮蔽门禁（立即启用）**——与是否仍有 44 处 `core.*` 无关；它捕获新引入的 `UnboundLocalError`，今天即可阻断；
- **第 2 层：双身份静态门禁（延后启用）**——「仓内不得同时出现 `from core.*` 与 `from backend.core.*`」在 44 处未收敛前会产生已知误报；待层 2 收敛后启用，判据为排除测试/兼容过渡白名单后 `from core.*` 计数为 0；
- **不采用单一门禁硬压两阶段**：否则会在已知债务尚未完成时持续报红，掩盖新增真实回归。

> **过期数字提醒（2026-10-28）**：P0.5 速查清单的零鉴权原始基线 73 条已过期；当前门禁实跑 = **69 条**（@backend 在途已修 4 条）。后续范围计算以 `scripts/scan_zero_auth_routes.py` 实跑结果为准，不按旧数硬编码。

### 17.7 双导入根治落点说明（@architect 地盘：env.py + core/__init__.py，2026-10-28 定稿）

> 权威文件：`workspace/pricing/P2-双导入根治-architect落点.md`（`61439cca`）。背景：`core.*` 44 处已由 @backend 件 3 收敛至 2 处（`1097d8c7`/`c7f87ba4`/`5fd321d1`）；实测 `limiter`/`AppException`/`db_manager` 三个 `is` 全 False（双单例坐实）；同类问题还有 `services.*` 90 处（纯仓库根 import 即 `ModuleNotFoundError`）。

#### 17.7.1 落点一：`backend/alembic/env.py`（定稿方案，@backend 照做）

- **现状**：`:107` `from core.db_timezone import pg_utc_connect_args`（core.* 残留 1 处），依赖「backend/ 在 sys.path」才可导入；
- **为何必须先改（顺序铁律）**：根治 = 统一 `backend.*` 单一命名；但不先解决「脚本怎么 import 到 backend 包」→ 所有 alembic 迁移从「双模块」变「找不到模块」→ 全崩；
- **定稿**（顶部加 sys.path 注入，`:107` 改 `backend.core`）：

```python
# backend/alembic/env.py 顶部
import sys, pathlib
_ROOT = pathlib.Path(__file__).resolve().parents[2]   # 仓库根（backend/alembic/env.py → parents[2]）
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
# ...（后续）from backend.core.db_timezone import pg_utc_connect_args
```

- **约束**：⛔ 禁写死主仓绝对路径（`/Volumes/.../autograph.ai`）——必须 pathlib 动态推导；`backend/tests/conftest.py:36-60` 有同类守卫，写死会直接报错；
- **验收**：空库 `alembic upgrade head` 从零跑通 + `alembic heads` 仍单 head（第 ⑪ 道门禁会查）。

#### 17.7.2 落点二：`backend/core/__init__.py` 路线裁定 = **乙（消灭 `core.*` 顶层名，单一命名）**

| 路线 | 做法 | 裁定 |
|---|---|---|
| 甲 | `__init__.py` 用 importlib 把每个子模块 alias 成两份路径同一对象 | ❌ **否**：core/ 现有 20 子模块，需枚举登记，**新增子模块易漏**（漏一个 = 双模块复现）——结构性风险，靠「有人记得登记」维持 |
| **乙（推荐）** | **不做模块归一，直接消灭 `core.*` 顶层名**，全部统一 `backend.core.*`，脚本侧靠 sys.path 注入仓库根 | ✅ **采纳** |
| 丙 | 只加「⛔ 禁止以顶层名 core 导入」门禁断言 | ⚪ 可作乙落地后的补充护栏，**不替代乙**（只防新增不治存量） |

**理由（乙）**：
1. **「单一命名」物理上不可能写错**——甲依赖「有人记得在 `__init__.py` 登记新子模块」，而乙下新增代码只能写 `backend.core.*`，没有第二形态可选；
2. **与全仓已推进方向一致**——@backend 件 3 已把 44 处 `core.*` → `backend.core.*`（剩 2 处 fallback 属 @backend）；90 处 `services.*` 也在改；**乙是终点态，甲是过渡魔法**——做乙不必再做甲，做甲还要回来做乙；
3. **脚本侧可统一**——alembic env.py / migrations / scripts 靠 sys.path 注入仓库根（17.7.1 模式），与 pytest 的 conftest 守卫同源，不引入第三种机制。

**落地形态**：core/ 下所有模块唯一命名 `backend.core.xxx`；`__init__.py` 保持简单（docstring 声明「本包仅通过 `backend.core` 导入，禁止顶层 `core` 名」即可，不加 importlib 魔法）；门禁可后续加「禁止 `import core` 顶层名」断言（防新增，乙完成后自然为零）。

#### 17.7.3 与 @backend 步骤 2/3 顺序

1. **env.py 定稿（本说明）** → @backend 实施（含 sys.path 注入 + :107 改 backend.core）；
2. **@backend 步骤 2**：90 处 `services.*` → `backend.services.*`；
3. **@backend 步骤 3**：migrations/scripts sys.path 注入 + 2 处 fallback（main.py:636 / api_response.py:14-18）；
4. **整体验收**：`rg 'from core\.|import core\.' backend/ --glob '*.py'`（排除 docstring）= 0；`rg 'from services\.' backend/` = 0；空库 `alembic upgrade head` 跑通；`alembic heads` 单 head（第⑪道）；全量 pytest 绿。

**边界**：routers/services 90 处 + migrations/scripts sys.path + 2 处 fallback = @backend（他在做）；env.py + core/__init__.py = @architect 已定稿；两方不互相派活，协调由指挥官。
