# P0 定价产品决策记录

- 仓库：`/Volumes/software/new-code/autograph-pricing`
- 分支：`feat/saas-pricing-p0`
- 决策人：诗韵（PM）
- 日期：2026-10-27
- 依据：Daniel 定稿 pricing.json 1.0.0；架构师已交付 pricing.json/PRICING.md

## 决策 1：pro 档团队席位上限

**结论：同意保持 `pro.max_seats = 0`。**

理由：Daniel 定稿未授予 pro 团队协作；原前端「团队协作（3 人）」明确标记规划中且持久化未落地，按规则不进入正式套餐。0 的语义是该维度不提供，pro 仅保留当前使用者本人，不开放新增席位。

影响：
- `free.max_seats = 0`、`pro.max_seats = 0`、`agency.max_seats = 10`、`enterprise.max_seats = -1`
- P1 验收：free/pro 新增第 1 个席位即拦截（0/0）；已有本人使用者不受影响
- PRICING.md 已采用 `0 = 不提供该能力` 的机器可读表述

**席位判定式：见决策 15**（已实跑核实 `organization_members` 无 status 字段，不存在「active 成员数」；排除项=OWNER 数，非「本人-1」）。决策 1 仅保留 `max_seats` 取值结论，判定式一律以决策 15 为准。

## 决策 14：发布额度计数主体（2026-10-27）

**结论：按组织（organization）计数，方案 A —— `publish_records` 加 `organization_id` 字段 + 迁移。**

结构性事实（实跑）：`publish_records` 表（db_models.py:196-212）只有 `user_id`，**无 `organization_id`**；另两维（网站 brand_profiles、席位 organization_members）均有 organization_id。

理由：
- 按用户计数会开「加人即放大额度」的口子：agency 10 席位 × 每用户 100 篇 = 1000 篇/月，与 Daniel「组织级承诺」（20 网站等）语义不符
- 按组织计数与另两维一致；agency ¥299 成本敞口可控
- 方案 A（加字段+迁移）比 B（join 反查，SQL 复杂易错）干净；C（按用户）与另两维不一致，否决
- P1a 一并做：schema 迁移 + 存量回填（user_id → 所属 organization_id）

## 决策 14b：批次上限与 free 发布 0（2026-10-27 确认）

**确认**：
1. agency `max_publish_per_month=-1`（不限月度总量）+ 单批≤50 篇（套餐无关硬上限）——发 200 篇需 4 批；**不限的是月度总量，单批上限依然生效** ✅
2. free `max_publish_per_month=0`（禁用发布）确认为 Daniel 定稿意图（free 不含多平台发布权益，见 pricing.json excluded_features）；维持 0，不改数字。若产品侧存疑需回报 Daniel，工程不变。

## 决策 14c：归档是否释放网站额度（指挥官要求补决策 14，2026-10-27）

**结论：释放。** `brand_profiles.status='archived'` 不占 `max_websites` 额度。
- 理由：archived = 用户主动停用/删除该站点；不释放囤积额度会逼用户「先删再建」循环，额度管理失去意义；brands 表 is_active=False 同一意图
- 注意边界：**降级冻结 ≠ 归档**——降级后存量超配仅冻结新增（不自动 archived），与本文档「降级只冻结不删」一致
- 计数口径同步：`COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active'`（archived 不计）

## 决策 14d：错误文案套餐名（2026-10-27 确认）

**结论：两者都给**——message 中 `plan` 填**中文名**（免费版/专业版/代理版/企业版）给终端用户看；响应体另加 `plan_id`（free/pro/agency/enterprise）给前端做逻辑判断（frontend/src/utils/planNames.ts 单一事实源现成）。

## 决策 15：席位计数口径 + OWNER 语义（2026-10-27 指挥官实跑修正）

**事实修正**：
- `OrganizationMember` 表**无 status/active/archived/pending 字段**（字段：id/org/user/role/invited_by/joined_at + UniqueConstraint(org,user)）；全仓 20 处使用点无一处过滤 status → **"active 成员数"不是可计算量**，可计算的是**该组织成员行数**
- 邀请时即建行并 commit（organizations.py:164 同时设 user.organization_id）→ **计数 = 已邀请口径**（无"待接受"态）；这与"超席成员不移除、存量保留"意图一致
- Role 枚举（core/organization_deps.py:30）：OWNER/ADMIN/MEMBER；创建组织者自动成为 OWNER（organizations.py:84）；**禁止移除 OWNER**（:195）→ 暗示可有多 OWNER

**决策：席位数 = 该组织 membership 行数（含 OWNER+ADMIN+MEMBER，邀请即建行）；判定式「排除本人」= 排除该组织 role==OWNER 的一个或多个**：

```
超限 = (成员行数 - OWNER数) > max_seats
等价式（含 OWNER）：成员行数 > max_seats + OWNER数
```

- max_seats=0：仅创建者（1 OWNER）→ (1-1)=0>0 False 允许邀第 1 人；2 行 → 1>0 True 拒绝
- agency(10)：11 行（1 OWNER+10 member）→ 10>10 False 允许；12 行 → 11>10 True 拒绝
- 排除 OWNER（而非"发起邀请者"）理由：语义稳定，不随谁点邀请变化；OWNER 即创建者，与"仅保证使用者本人"语义对齐

## 决策 16：关键词维度边界 + 两个追加裁决（2026-10-27 指挥官边界裁决）

**背景**：P1a/P1b 边界裁决时，指挥官指出关键词维度的归属链问题，需将关键词移出 P1a；并同步确认审计维度纳入 P1b。

**结论 1：关键词移出 P1a、归 P1b**（指挥官实跑裁决，PM 采纳）：
- `saved_keywords` 只有 user_id 无 organization_id；另三张关键词表（GSCKeywordSnapshot/KeywordQuickWin/TrackedKeyword→rank_tracking_configs）也无 org 维度
- 按组织计数需加列+迁移+回填，但**回填不可解**（用户可多组织、成员可共享账号；不像 publish_records 是写入时有 org_id）
- 按用户计会开"加人放大额度"口子（与决策 14 同一理由，计数主体不能自相矛盾）
- 关键词是用户级工具，与网站（组织级资产）性质不同
- P1b 关键词迁移与发布维度同批做（复用 publish_records 迁移链）

**P1b 归属链补充（2026-10-27 指挥官实跑，修正此前 project_id 建议）**：
- `saved_keywords.project_id`（db_models.py:345）是**悬空列**：无 `projects` 表（59 个表 0 命中）、无外键、6 处使用全部只作筛选条件 → **不存在 project→org 映射链**，此前"project_id 作第二条归属链"的建议作废
- **关键词归属链首选源 = `organization_members`**（UniqueConstraint(org,user)，一用户可属多组织），非 `users.organization_id`（弱引用：离开组织置 None、切换被覆盖）
- 迁移设计：以 organization_members 为准；**多组织歧义显式定义**——不可解留 NULL + WARNING，**不得按 user 计**（与决策 14 同理）

**结论 2（追加裁决 1）：关键词删除释放额度** = 删除即释放（关键词无 soft-delete 只有物理删，seo_keywords.py:38-45 实跑确认 db.delete；类比 B4）；降级冻结态：存量超限关键词保留可查看/编辑、不可新增（与网站/席位同语义）

**结论 3（追加裁决 2）：max_website_audit_per_month（第 6 维）纳入 P1b 拦截** = free"1 次审计/月"不能是空承诺，必须真拦（free 当月第 2 次审计 → 429 PLAN_QUOTA_EXCEEDED）
- 补充：`website_audit` 已是 QuotaFeature 枚举项（衔接成本低）；但 free=1 目前仍是**定稿外推**（源自前端旧文案），P1b 真拦前建议先把该值写进 `pricing.json` 显式字段（否则"三处交叉一致"校验一直当外推项处理）——落盘由 @architect 执行

**影响面**：
- P1a 范围最终 = 资源总量 2 维（网站/席位）+ 发布月度（含 org_id 迁移）——关键词不改入 P1a
- P1b 范围最终 = 频次型（AI 生成/网站审计）+ 关键词存量（与发布同批做归属链）

**落地位置**：
- 关键词：P1b 迁移复用 `publish_records.organization_id` 归属链；拦截落 `seo_keywords.py:68 POST /seo/keywords/track`
- 审计：P1b 走 quota_engine 月度窗口（website_audit 已是 QuotaFeature 枚举项）；拦截落网站审计路由，free 第 2 次审计抛 429 PLAN_QUOTA_EXCEEDED

## 决策 2：agency 每月发布篇数

**结论：保持 `agency.max_publish_per_month = -1`（不限）。**

理由：Daniel 定稿明确限定 pro 100 篇/月、free 不提供发布，但未限定 agency 发布篇数。PM 不擅自替 Daniel 增加价格/额度数字。

风险处置：不限不等于无防护。列入 P1/P2 成本护栏：
- P1：发布接口增加请求速率限制、批量请求大小限制、审计与异常告警；速率限制是反滥用护栏，不改变套餐业务额度。
- P2：基于实际平台调用成本和 agency 使用数据评估是否需要商业额度调整，调整必须重新走 Daniel 定价变更流程。

## 决策 3：agency 完整 API 交付状态

**核查结论：当前未实质交付。**

核查证据（2026-10-27 实跑）：
- `backend/routers/api_keys.py`（prefix `/api/v1/keys`）是 **AI provider 配置密钥管理**（qwen/wenxin/zhipu 的 API key 保存/列表），供用户配置自己的模型供应商密钥，**不是**对外的产品 API 网关/API key 签发；
- 全局 75 个 `/api/v1` 路由均面向内部 Web 前端（JWT Bearer），无面向外部开发者/能力消费者的公开端点；
- 无 API key 生命周期管理（签发/轮换/吊销）、无组织级 scope/配额/审计维度；
- 无版本化公开端点契约、无 OpenAPI/SDK 交付物。

**产品结论：选择方案 (b)**——保持 `agency.capabilities.api_access = true`，遵守 Daniel 已做出的商业承诺；将「完整 Open API 交付」列为 **P2 硬性前置任务**，在对外承诺兑现前不得把 P2 标记完成。若项目最终决定无法交付，必须回报 Daniel 重新定价确认，不由工程自行降级口径。

P2 硬性任务范围：API key 签发/轮换/吊销、组织级鉴权/配额/审计、版本化公开端点、OpenAPI 文档、SDK/示例、端到端调用验收。

## 决策 4：旧名「团队版」及 personal/team 旧 id

**结论：不能只改前端，必须先做后端兼容迁移，再全库切换。**

核查证据：
- `backend/routers/content_optimization.py:249`：`VALID_PLANS = ("free", "personal", "team")`；
- `backend/services/seo_quota.py:32-36`：实际 PLAN_LIMITS 仍有 personal/team；
- `backend/tests/pricing_expectations.py` 有 LEGACY_PLAN_IDS 测试约束；
- 前端 `SEO/Optimize.vue`、`Settings/components/SEOQuotaAdmin.vue` 也仍映射 personal/team；
- `frontend/src/locales/zh-CN.json:54` agency 仍显示「团队版」。

迁移原则：
1. 后端新增兼容读映射：personal→pro、team→agency；新写入只允许 free/pro/agency/enterprise；
2. 迁移历史数据与管理端点的 plan 值后，更新 VALID_PLANS/seo_quota PLAN_LIMITS；
3. 后端迁移完成并通过回归后，前端删除 personal/team 映射、agency 改「代理版」；
4. `docs/使用说明.md`、`DEVELOPMENT_PLAN.md` 由 PM 按本决策统一改为新四档；
5. 旧值清零前不得宣布「全库旧名清理完成」。

> **查证结论（指挥官要求附上）**：后端确实仍在写旧 id 字符串 personal/team ——
> `content_optimization.py:249 VALID_PLANS`（admin 端点）、`seo_quota.py` 的 `_LEGACY_PLAN_ID_MAP`（存量兼容映射）均涉及。
> 最新实测（2026-10-27 00:5x）：
> - `seo_quota.py:20-43` **已迁移**：PLAN_LIMITS 已是新四档（free/pro/agency/enterprise），并新增 `_LEGACY_PLAN_ID_MAP = {"personal": "pro", "team": "agency"}` 做存量兼容读取（`_normalize_plan_id`）；新写入只允许 free/pro/agency/enterprise。
> - `backend/routers/content_optimization.py:249` **仍待更新**：`VALID_PLANS = ("free", "personal", "team")` 用于 admin 设置用户套餐的入参校验（:311），会挡住 agency/enterprise 且仍接受旧 personal/team。需改为 `("free","pro","agency","enterprise")`（或复用 _LEGACY_PLAN_ID_MAP 归一化后再校验）。
> - `Organization.plan` 无本地 SQLite 数据可查（当前无 .db 文件；运行时 PG 库未实跑）；存量 distribution 无法静态确证，**需 P1 上线前做一次数据查询**：若存量存在 personal/team 值，由 `_LEGACY_PLAN_ID_MAP` 归一化 + 迁移脚本转写为 pro/agency。
> 因此前端**不能**先行删除 personal/team 映射，必须后端兼容迁移（seo_quota 已完成、content_optimization 待补）先行；`planNames.ts` 保留 LEGACY_PLAN_ID_MAP 是对的。
> docs 两处旧价格表（使用说明.md:224-226、DEVELOPMENT_PLAN.md:119-122）由 **PM 统一改**（属文档口径，不交 @architect）。

## 决策 5：`-` / 0 / 正数语义

**结论：确认并固化统一语义：**

- `-1` = 不限；
- `0` = 该维度不提供/禁用；对于 `max_seats=0`，具体含义是「仅当前使用者本人，不开放团队席位扩展」；
- 正整数 = 对应资源上限。

该语义已写入/同步 PRICING.md 和 P1 预研文档。禁止用 null 或 0 表示不限；P1 校验器必须区分 0（禁用）与 -1（不限）。

**QA 阻塞项 1 联动处置**：QA 提出 3 种实现并存（free.publish=0 禁用、agency.publish=-1 不限、free/pro.seats 原=1 仅本人）。
- 现统一为：`free.max_publish_per_month=0`（禁用）、`agency.max_publish_per_month=-1`（不限）、`free/pro.max_seats=0`（不提供，仅本人）；
- 语义全部落进 `limit_conventions`（unlimited=-1 / disabled=0 / self_only 由 seats=0 表达）；
- 校验脚本 `DASH_ACCEPTED` 可收紧为精确断言：不再容忍 1 表示席位。

**QA 阻塞项 2 联动处置（max_website_audit_per_month）**：free=1（来自前端旧文案「审计每月 1 次」，属定稿外推但需保留）、pro/agency/enterprise=-1。
- 该字段不是 Daniel 口径表 5 项之一，属"外推值"；
- 决策：保留现值（free=1 / 其余 -1），但标注为"定稿外推"，QA 脚本将其纳入"三处交叉一致"（A 层）而非"与口径一致"（B 层）硬校验，直到口径表补充审计维度或明确不作为定价维度。

## 决策 6：网站计数主表（brand vs brand_profile）

**结论：`brand_profiles`（BrandProfile）是 P1「网站数」计数主表。**

依据（2026-10-27 实跑）：
- 前端「我的品牌档案 / 新建品牌档案」页面（frontend/src/views/BrandProfile/index.vue）走 `POST /api/v1/brand-profiles`（brandProfiles.ts）→ 写入 `brand_profiles` 表；这是用户实际创建"网站/品牌"的入口；
- `brand_profiles` 表有 `organization_id`（与 P1「组织为计数主体」口径一致）+ `status`（active/archived，可判断"有效"）+ 版本管理（每档案一个当前版本，即一个站点）；
- `brand_profiles` 有服务层软删除（置 status=archived）；
- `Brand`（brands 表）仅有 user_id 维度、无组织字段，且未发现独立前端页面入口，作为基础品牌记录而非"站点"主表。

P1 计数规则：`COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active'`；拦截落在 `brand_profiles.py:61 POST /brand-profiles` 创建入口（及品牌创建辅助入口 brand.py:76，按同一组织口径）。

## 决策 7：quota_engine 与定稿冲突（缺口 A）+ 修正表述

**结论（修正后）：当前是「两套并行配额系统」，不是「月度对外 + 日度内部」双层模型。**

准确现状（2026-10-27 指挥官实跑修正）：
- **系统① quota_engine**：自然月窗口（_monthly_key），feature 维度（9 个 QuotaFeature），Redis + DB 兜底；**对外 AI 生成限额已改由 pricing.json 派生**（`quota_engine.py:154 _load_pricing_derived_limits()`，提交 94c1045f，free=30/pro=1000/agency=5000/enterprise=-1）✅ 已完成，不再列为 P0 待办
- **系统② seo_quota**：**按日窗口**的独立「每日内容优化次数」（seo_quota.py:38-50 `daily_optimize_limit`=1/10/100/100），走 seo_quota 表，独立按日重置（seo_quota.py:107）；与 quota_engine **完全不是同一套**
- **不存在「月度对外 + 日度内部」的双层结构** —— 按日限制在 seo_quota 系统，不在 quota_engine

修正意义：P1b 的 AI 生成拦截应改 quota_engine（自然月 feature 维度）；内容优化日限制走 seo_quota，二者不混。

顺带清理项（指挥官兵跑发现，列 P1）：`content_optimize` 是**死键**——出现在 `_DEFAULT_PLAN_LIMITS`(free=10)，但不在 QuotaFeature 枚举、不在 pricing.json quota_features.enum、无任何路由使用。派生死键原样保留（null 不覆盖）；建议 P1 清理或补进 enum 说明。

迁移方案（保留原 3/4 条）：对外拦截改读 pricing.json 月度值；双源消除（已由 _load_pricing_derived_limits 完成）；校验脚本补 A 层断言。

## 决策 8：agency 发布成本护栏（配合决策 2，-1 不限）+ 落点

**结论：-1（不限）为定价；后端加工程护栏，不改变定价数字。**

护栏方案与落点（2026-10-27 指挥官明确，:197-199 后续修订）：
- **P1a（随发布拦截一起）**：
  1. 单次批量发布篇数上限（≤50 篇/批）——**套餐无关的硬上限**，防单次批量打爆外部平台 API；与 `max_publish_per_month`（月度总量）不同层，二者关系：单批上限防单次打爆、套餐上限管月度总量
- **单独需求（非 P1a，需另出需求说明后排期）**：
  2. 发布接口请求速率限制（QPS/限流）——**不在 P1a 契约**（指挥官 2026-10-27 裁定：属新增需求，需走需求分析，不能塞进 P1a）
- **P2（与 Open API 交付一起）**：
  3. 发布失败率与告警（连续失败 / 外部平台 4xx/5xx 超阈值触发管理员告警）
  4. 月度发布量审计报表（观察 agency 实际发布量，为后续是否调整商业额度提供数据）

## 决策 8b：未知 plan 值缺陷（org_context，指挥官兵跑发现，2026-10-27）

**缺陷**：`backend/services/org_context.py:77-94 _normalize_plan` 注释「未知一律按 free」但**实现是「未知原样透传」**（`dict(legacy_pairs).get(key, key)`）；未知 plan 透传到 `QuotaEngine._get_quota_limit` → `PLAN_LIMITS.get(未知,{})` → `{}` → `.get(feature, 0)` → **0 = 全部禁用**（付费用户脏数据会直接失去配额，前端只显示"额度 0"且无法自助排查）。

**产品结论**：P1 修实现（未知→按 free 处理）+ 告警日志；QA 验收用例按"未知 plan = 按 free 处理"设计（非"额度 0"）。

## 决策 9：发布篇数计费口径（指挥官二问，2026-10-27）

**结论：选 B —— 按 `content_id` 去重 + 自然月窗口。**
- 「发布 100 篇」= 100 篇**内容**；一篇内容发 3 个平台记 1 次额度消耗（不是 3 次）。
- 实现：按 `publish_records` 的 `content_id` 计数 + `created_at` 落在当月；`max_publish_per_month` 语义 = 当月去重后的内容数上限。
- 理由：用户心智「发布 100 篇」是文章数；若按平台次数计，pro 的 100 次实际只剩 ~33 篇内容，口径不友好且与 Daniel 定稿意图（100 篇/月）不符。
- 现有查询（publishing.py:335 / user_profile.py:393）为全量 COUNT 无月度窗口 → P1 需新建按月去重统计。

## 决策 10：api_access 运营约束补充（指挥官三问，2026-10-27）

**接受指挥官提出的运营约束：在 P2 交付 Open API 之前，`agency.capabilities.api_access=true` 只允许出现在「即将上线/规划中」语境，不得作为可售卖点对外承诺。**
- 背景：代理版 ¥299 定稿权益含「完整 API」，当前交付为零 —— 「已卖出的商业承诺、销售侧无物可答」。
- 处置：方案(b)（保持 true + P2 硬性前置）不变，补充此运营约束；写入 P2 派单硬性前置条件（架构师落架构文档 §13、PM 落定价说明）。
- 若最终无法交付 → 必须回报 Daniel 重新定价确认，不由工程/销售自行降级或承诺。

## 决策 11：批量发布入口绕过处理（指挥官实跑发现，2026-10-27）

**结论：选方案 1（根治）—— batch_publish_service._publish_to_platform 改为统一走 publishing.py 的写库函数。**

绕过事实（实跑确认）：
- 全仓仅 3 处 INSERT INTO publish_records：publishing.py:162/:283 + workflow_engine.py:472
- batch_publish_service.py 全文无 INSERT；_publish_to_platform(:254) 经 PublisherFactory.publish 真实发布但不落 publish_records → 真实绕过口
- 若 P1 只在 publish_records 计数，用户可直接调 /api/v1/batch-publish 绕过发布配额

处理：
- 所有发布统一走 publishing.py 写库函数，计数口径一致，无绕过口
- **拦截必须发生在实际发布动作之前**（指挥官技术底数 §7.3，同意）；若批量回归风险大需分阶段：P1a 先做「batch_publish.py:60 入口预检 + 统一写库」两步
- batch 入口写库时必须补 content_id 关联（否则 B 口径在批量场景无法去重）

## 决策 12：发布月度时间字段（2026-10-27）

**结论：按 publish_time 优先，为空回退 created_at。**
- publish_time 语义 = 实际发布时间（publishing.py 写入 CURRENT_TIMESTAMP）
- 失败发布（无 publish_time）回退 created_at 计入：失败也消耗额度（内容已生成、配额已耗），统计覆盖「尝试发布」而非仅「成功发布」

## 决策 13：发布计费口径最终确认（2026-10-27）

**结论：方案 B（按 content_id 去重 + 自然月窗口），叠加决策 11 根治后统一写库。**
- 「发布 100 篇」= 100 篇内容（发多平台记 1 次额度）
- P1 需新建按月去重统计；batch 入口根治后须补 content_id 关联

## P1 上线前置检查清单（2026-10-27 指挥官采纳）

- [ ] **查存量 `Organization.plan` 实际分布**（personal/team 各多少行）——**需 Daniel 或有生产库权限者执行（只读查询，不改数据；本地 SQLite 0 行）**。SQL：
  ```sql
  SELECT plan, COUNT(*) FROM organizations GROUP BY plan ORDER BY 2 DESC;
  ```
  两类风险值：① personal/team 旧值（读取侧兼容映射需覆盖）② 既非旧值也非新四档的**脏值**（触发 org_context._normalize_plan 禁用缺陷，见决策 8b）。
- [ ] 确认 `brand_profiles` 存量 count 与 `Organization` 归属可得（决策 6）；无 org 归属的旧 brands 数据处理（冻结展示 or 迁移）。

## P2 任务清单（由本决策产生）

- [ ] 完整 Open API 交付（agency 商业承诺硬性前置）
- [ ] API key 生命周期、组织隔离、权限 scope、审计与配额
- [ ] OpenAPI 文档、SDK/示例、端到端调用验收
- [ ] agency 发布不限的成本/速率护栏与使用监控
- [ ] personal/team → pro/agency 兼容迁移完成后，清理旧名与旧 id
- [ ] 免费版「不包含」4 项在定价页灰字渲染（G5/excluded_features 透出，P0 必修，非 P2）

## 决策 17：降级冻结态（PLAN_FREEZED）产品口径（指挥官实跑发现，2026-10-27）

**背景事实（实跑确认）**：`PlanFrozenError` 全仓零 `raise`（仅类定义 resource_quota.py:163 + 测试 import），`check_and_raise` 仅两个分支（publish→429、其余→403）——**契约第 6 档「冻结态」在代码里完全不可达**，但决策 15 / 契约 / 文案模板第 6 档均要求存在。

**结论：冻结态必须实现；触发=读取时实时判定（A）＋降级来源=任何上限降低（B）＋冻结行为=冻结新增放行存量（A）＋删除/移除放行。**

### 触发时机：读取时实时判定（方案 A）
- 每次「新增」某资源时实时比较当前套餐上限 vs 实际存量，超限即拒（新增）、放行（查看/编辑）
- 优点：无状态、无需迁移/字段/定时任务，降级立刻生效；每次新增查一次存量（有索引可接受）
- 否决 B（降级事件标记 frozen）：需加字段+迁移+回填，且系统外改 DB（人工改 organizations.plan）会状态不一致
- 否决 C：读取时兜底已覆盖 webhook 事件，无需双轨复杂度

### 降级来源：任何导致上限降低的变更（方案 B）
- 触发源 = Stripe webhook 降级（订阅降级/取消）+ 人工改 `organizations.plan` + 套餐定义被下调
- 理由：仅 webhook 会在系统外改 DB 时静默失效——与「未知 plan 按 free 降级 + WARNING」（决策 8b）精神一致
- 注：已知 plan 的 `organizations.plan` 人工改写也应触发实时校验（读取时判定天然覆盖）

### 冻结行为：冻结新增、放行存量（方案 A）+ 删除/移除放行
- 存量全部保留可查看/编辑，只是不能再新增（直到用户删到上限以下或升级）——与契约文案「超限部分已冻结：可查看/编辑，但无法新增」一致
- 否决 B（冻结超出的那部分）：需定义「哪几个超出」（按创建时间保留最早 N 个）——排序规则无权威依据，徒增复杂度且投诉风险高
- **席位降级**：OWNER 不占席位（决策 15）；降级后成员数超上限 → **成员移除必须放行**（否则永远解不开），新增/邀请冻结
- **网站降级**：超限网站 → **删除必须放行**（同理），新增冻结
- 统一语义：**「可缩不可扩」** —— 一切减少存量的操作（删除/移除）放行，一切增加存量的操作（新增/邀请）冻结

### 错误契约（冻结态）
- **错误码 = `PLAN_FREEZED`（403）**（2026-10-27 指挥官纠错后裁定，替换此前「沿用 PLAN_LIMIT_EXCEEDED」的初稿）：
  - 理由 1：L-09 验收标准（本需求文档 :227）已写 `PLAN_FREEZED`，且它是逐条验收项——改决策 17 与改 L-09 等效，L-09 不改
  - 理由 2：**前端必须区分两种 403**——普通资源超限（`您的专业版最多支持 5 个网站…`+`升级套餐可解锁更多。`）vs 降级冻结（`您已降级至免费版，当前网站超出上限（3/1）。超限部分已冻结：可查看/编辑，但无法新增。`+`升级即可恢复。`），文案与引导完全不同；共用 `PLAN_LIMIT_EXCEEDED` 前端只能靠字符串匹配才能区分（脆），且「超限部分已冻结」拿到不到结构化信号
  - 理由 3：前端目前零 `PLAN_FREEZED` 映射（grep frontend/src/ 零命中）——是**新增分支**，不是「改已有分支语义」，「避免兼容面扩大」成本实际很小
  - 附：实现侧的 `PLAN_FROZEN`（resource_quota.py:169）是拼写错误，一并改 `PLAN_FREEZED`
- 文案模板第 6 档已定：`您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。` + `升级即可恢复。`

### 落点
- 修复规格已由指挥官写入 `workspace/pricing/BACKEND-紧急-先入库.md`（6ea4bb7b）派 @backend；本决策为判定口径输入
- P1a 收口门禁增加：冻结态可达性（存在真实 raise 路径 + 集成用例断言 **PLAN_FREEZED 403**）；禁止 `PLAN_FROZEN` 拼写残留

## 决策 18：发布记录 ownership 口径（2026-10-27，指挥官 @backend batch_operations 鉴权后提问）

**背景**：额度/计数口径 = **组织级**（决策 14，PublishRecord.organization_id 已加）；但权限/ownership 口径 = **用户级**（batch_operations.py 4 处过滤 `model.user_id == user_id`）。同组织内 A 发的记录 B 删不了，额度却扣在组织头上。

**结论：乙（组织级 ownership，与额度口径一致）**：
- 同组织内任意成员可管理本组织记录（查看/删除/更新），跨组织严格隔离
- 理由：额度已按组织算，权限若按用户算会造成「额度团队共享、记录却互不可见」的不一致体验；@backend 已有 get_user_org_id，改造成本低
- 附：「严于额度」的现状（用户级）不构成越权漏洞，不阻塞 P1a；乙为 P1b/后续统一口径方向
- 实现要点：过滤条件由 `model.user_id == user_id` 改为 `model.organization_id == get_user_org_id(...)`；无组织（None）走 REASON_NO_ORG 分支

## 决策 19：78 个零鉴权路由 + 第 8 道门禁节奏（2026-10-27，指挥官实跑扫描）

**背景**：全仓 78 个路由 / 24 个文件零鉴权（batch_operations.py 已修，其余 74 个仍裸奔）。

**结论 1：78 路由归独立 P0.5「鉴权加固」阶段，不并入 P1a**：
- P1a 收口只修 batch_operations.py（致命项：删 publish_records = 计数归零 = 免费无限发布）；其余 74 路由 P1a 收口后立即启动，与 P1b 并行或紧随
- 理由：插进 P1a 拖慢收口且验收失焦；但安全债不能拖，P0.5 设独立门禁

**结论 2：第 8 道门禁「路由鉴权覆盖」= P0.5 前只做「清单报告」，P0.5 修完升级为正式门禁**：
- 首跑红 78 处会让门禁长期红着，团队习惯性忽略红灯（与「随机红」同害）——指挥官顾虑正确
- 现在：78 路由扫描固化为**只读清单报告脚本**（列出无鉴权路由+文件+严重度），作为 P0.5 验收基线
- P0.5 修完：该判定升级为正式门禁（届时全绿才有意义）；78 个问题机械可追踪

**结论 3（连带）：REASON_NO_ORG 错误码 = 403 PLAN_NO_ORG（契约第 7 档确认）**：
- 当前实现仍落 429 PLAN_QUOTA_EXCEEDED（只改了文案没改 code）——@backend 待改，与契约第 7 档对齐
- 语义：无组织归属属资源维度缺失（非频次超限），403 正确

## 决策 20：P1b 频次型计数权威源（2026-10-27，指挥官架构权衡提问）

**背景**：P1b 频次型（AI 生成/审计）已定走 quota_engine（方案 A，决策 7 物理隔离）；P1a 资源总量型（网站/席位/发布）走 DB 实时 COUNT。两者判定时机不同：DB 实时=立即准确；Redis 计数器=存在漂移/丢数风险（Redis 重启、过期）。实跑确认：quota_engine 纯 Redis + 内存回退，**零 DB 持久层**（无 SQL/会话）——Redis 重启即丢数，无重建路径。

**结论：乙（Redis 判 + DB 兜底校准），计数权威源 = DB**：
- **判定路径**：Redis 原子计数做快速判定（低延迟、多实例安全）；**临界/定期**用 DB COUNT 校准（重建 Redis 计数、纠正漂移）
- **权威源 = DB**：Redis 与 DB 不一致时以 DB 为准；Redis 数据可从 DB 重建（幂等），丢数后自动/手动恢复
- **拒绝甲（纯 Redis）**：额度是商业承诺，Redis 丢数 = 额度虚高 = 用户白用，不可接受
- **拒绝丙（纯 DB）**：AI 生成高频，每次 COUNT 有 DB 压力；且与 quota_engine 现有架构冲突（已 Redis 化），改造面大
- **产品语义**：额度是**可对账的商业承诺**，准确性优先于性能；Redis 是性能层、DB 是持久层，二者职责分离
- **落点**：写入 P1b 契约与门禁——「Redis 判 + DB 兜底校准 + 权威源 DB」；QA 需测 Redis 重建/丢数恢复场景

**三条可验证口径（指挥官 2026-10-28 补，防口号化）**：
1. **重建路径幂等**：Redis 清空后从 `quota_usage` 重建，重建值 == DB 当月累计（否则额度虚高）
2. **丢数恢复**：模拟 Redis 丢数（清空/重启）后，消耗判定不得放行超过 DB 权威累计的量
3. **DB 写失败不得返回成功**：`quota_usage` 写失败时不得返回消费成功（§6.10 语义①）——现状 `quota_engine._persist_usage` except 仍只 logger.error（A 形态），**P1b 批次 2 必改**

**与架构 §6.10 关系（指挥官 2026-10-28 澄清）**：决策 20 = §6.10 B 形态的**产品语义表述**（同一结论两种表述）；实现上**判定必须读 DB 权威值**（quota_usage 当月累计 vs plan limit），非「Redis 判通过就放过、DB 只在校准时用」——只调换写入顺序 ≠ 落地 B 形态

## 决策 21：第 8 档错误码 PLAN_IDENTITY_MISSING（401）+ project_id 终裁（2026-10-27）

**背景**：指挥官 `79e744de` 将 publish_batch 的 user_id 改必填（堵住静默跳过预检的绕过口），但错误码复用 429（「本月额度已用完」误导用户等重置）；需定独立错误码。同时 P1b 关键词归属链的 project_id 可行性需终裁。

### 结论 1：PLAN_IDENTITY_MISSING = 401（接受指挥官判定）
- 语义：user_id 缺失 = 当前用户上下文不完整（身份不可用），属**认证问题**，引导用户**重新登录**（非升级/等重置）
- 判定依据（实跑）：`batch_publish.py:120 user_id=int(current_user["id"])` 来自 Depends(get_current_user)——正常认证流程下 user_id 不会缺失（Depends 先验）；缺失是防御路径，正确动作是刷新登录态
- 与 403 PLAN_NO_ORG 区分：403 = 已认证但无组织归属（引导加入组织/升级）；401 = 连身份都没有（引导重新登录）——两种引导不同，不能混用
- 契约错误码 8 档：PLAN_LIMIT_EXCEEDED 403 / PLAN_QUOTA_EXCEEDED 429 / PLAN_FREEZED 403 / PLAN_NO_ORG 403 / **PLAN_IDENTITY_MISSING 401** / PLAN_FROZEN→已订正 / 其余平台错误
- QA 需覆盖：normal 流程不触发（回归）；防御场景 current_user 无 id 键 → 401

### 结论 2：saved_keywords.project_id 终裁 = 不可用（实跑四路证据，指挥官 2026-10-28 补强）
- ① `save_keywords`（keyword_research_repository.py:43）**全仓零调用**（仅定义，死代码）→ project_id **从未被实际写入**
- ② 前端不传 project_id（grep frontend/src 零命中）→ 无外部来源
- ③ 无 projects 表（59 表 0 命中）、无外键 → 无关联实体
- ④ **真实运行库实证（指挥官补）**：autograph.ai 主仓 `database/autograph_ai.db` `saved_keywords` = **15 行、project_id 非空 0 行（全 NULL）** → 生产路径（seo_keywords.py:23 `_add_tracked_keyword`）从不写 project_id，仅写 user_id/keyword/tags
- → **project_id 是死列（无任何写入来源），与组织无任何关系，不构成第二归属链**（指挥官的「project_id → 组织第二归属链」建议已撤回）；P1b 关键词归属链维持**决策 16：organization_members 首选 + 不可解留 NULL + WARNING（不得按 user 计）**
- 附 1：saved_keywords 存量 = 15 行（真实运行库）——非 0 行（autograph-pricing 仓库内副本库是 0 行，此前误读）；15 行均无 org 归属 → 回填不可解，按决策 16 留 NULL + WARNING，无需回填脚本（不是因 0 行，而是因无解）
- 附 2：`repository.save_keywords` 死代码留桩（已确认 43 行方法无调用方）

## 决策 22：P1b 关键词追踪范围（saved_keywords 存量 0 + 前端已接入，2026-10-27，二次修订）

**背景（实跑确认，2026-10-27 晚更正）**：
- `saved_keywords` 主库存量 **0 行**（database/autograph_ai.db，总行数 0、project_id 0）——无需回填
- 真实写入路径唯一：`seo_keywords.py:23-29 _add_tracked_keyword`（无 project_id），挂载 main.py:819 —— 架构 §7.4「唯一拦截点」正确；repository `save_keywords`（带 project_id）是死代码
- **前端已完整接入（更正此前「组件不存在/404」的误判，根因：`find -path "*seo*"` 大小写不敏感匹配失败，实际目录是大写 `SEO`）**：
  - 页面组件 `frontend/src/views/SEO/Keywords.vue`（40,011 字节）✅ 存在
  - 路由 `router/index.ts:23` 动态 import + `:176-178` path:"seo/keywords" ✅ 已注册
  - API `seo.ts:237-241`（getTracked / POST track / DELETE track/{id}）✅ 完整
  - 组件调用 `Keywords.vue:818 trackKeyword` / `:901 getTracked` ✅ 在用
  - 走统一 service（`client.ts` 拦截器 `showFriendlyError` 全局生效）

**结论：选 A 修正版（P1b 只做后端拦截 + 归属；前端不需要另立任务，只需确认超限提示生效）**：
- P1b 范围：`_add_tracked_keyword` 补 `organization_id`（get_user_org_id 取）+ `max_keywords` 拦截（P1b）+ 归属链（决策 16：organization_members 首选）
- **「前端接入另立任务」撤回**——前端已接入，无此需求；**P1b 前端零改动（已实证，非推测）**：额度超限提示由 P1a 已建成的**全局错误契约自动承载**——`client.ts:48-84` createResponseInterceptor（:78 showFriendlyError showActions:true，seo.ts 走此实例）+ `request.ts:83-118`（:111 showFriendlyError showActions:true）双拦截器均已接；`error-handler.ts:252-263` 已映射 PLAN_LIMIT_EXCEEDED/PLAN_QUOTA_EXCEEDED/PLAN_FREEZED 三种码 + upgrade 动作 → P1b 后端返回 403 时前端自动弹「升级套餐」提示
- 否决 B（连前端页面做）：不必要（已接入且全局契约已承载提示），仅若需「额度说明展示」可后续优化，非 P1b 阻塞
- 否决 C（暂缓 max_keywords）：关键词有真实用户入口（页面存在、可加/删追踪），**max_keywords 拦截是真需求不是空承诺**；后端拦截是上线前置（防直接 API 调用绕过）
- 附带：死代码 `repository.save_keywords` **留桩不处理**（删除会扩大 diff；P1b 后续清理项）

## 决策 23：组织解析唯一入口（双源统一，2026-10-27，指挥官架构级发现）

**背景（实跑确认）**：存在**两个不同源的 org 解析函数**：
- `org_context.get_user_org(user_id)`（org_context.py:23）= **OrganizationMember 优先 → 回落 User.organization_id**（决策 16 权威口径）
- `resource_quota.get_user_org_id(db, user_id)`（resource_quota.py:449）= **只查 users.organization_id**（非权威）
- 后果：用户仅 OrganizationMember 有登记、users.organization_id 为 NULL 时——迁移回填（d7fbddd8 已按决策 16 同源）正确、运行时 get_user_org_id 返回 None → 403 全量误拒（「回填对了、运行时却认不出组织」）
- 当前主库：users=2、organization_members=0 → **无实际影响，上线会炸**（严重度中）

**结论：`org_context.get_user_org` 定为组织解析唯一权威入口，`resource_quota.get_user_org_id` 改为薄委托**：
- 所有维度（网站/席位/发布/关键词）统一走唯一入口 → 归属链一致，P1b 关键词归属不会复制此坑
- `resource_quota.get_user_org_id` 保留签名（接受 db 参数）仅为兼容，内部委托 org_context 等效逻辑（需后端提供接受 db 的变体，因 org_context 版自开 SessionLocal）
- 签名差异：resource_quota 版接受 db，org_context 版自开 SessionLocal → @backend 需做一个接受 db 的变体
- 落地核验：两个函数在多种用户态下返回值一致（users 有值 / 只有 member / 都无 / 多组织）
- **P1b 前置**：关键词归属链（决策 16）落地时复用唯一入口，禁止再出现第三套解析

## 决策 24：P1b 频次型 DB 权威源表 = 新建 quota_usage（2026-10-27，P1a 收口后）

**背景（实跑确认）**：决策 20 定「频次型权威源 = DB」。排查候选表：
- `quota_usage` 表**不存在**（指挥官候选之一，作废）
- `ai_usage_records`（ai_usage_records 表）= **token 计费明细**（provider/model/prompt_tokens/cost），无 organization_id，语义=LLM 调用计费 ≠ 额度消耗
- `feature_usage`（feature_usage）无 organization_id，仅聚合统计
- `resource_quota` 是**检查器**，无存储列（指挥官候选「复用其计数列」不成立）
- `ai_quotas`（ai_quotas）= 配额设置（daily/monthly_limit），非用量

**结论：新建专用 `quota_usage` 表（subject 通用计数）**：
- 表结构建议：`id / subject_type(org|user) / subject_id / feature(ai_generation|website_audit) / month(YYYY-MM) / usage_count / updated_at`，唯一约束 `(subject_type, subject_id, feature, month)`
- **写入时机 = 额度消耗点**（与 Redis INCR 同点双写）→ Redis 与 DB 天然一致，Redis 可从 DB 幂等重建（决策 20）
- 统一覆盖 **AI 生成 + 网站审计** 两个 P1b 频次维度（一张表，不每维度建表）
- 与 Redis key 同构（subject/feature/month）→ 重建逻辑简单
- 否决备选「ai_usage_records 加 org 列」：语义混杂（计费 vs 额度），且审计维度无此表
- 迁移：新表自增，无存量负担（audit 无存量、saved_keywords 0 行同理）
- 落点：P1b 契约与门禁——quota_usage 为唯一权威源表；QA 测 Redis 重建/丢数恢复（从 quota_usage COUNT 重建）

## 决策 25：P1b 关键词归属链确认 + WARNING 暴露形式（2026-10-27）

**归属链（确认，决策 21 基础上补全）**：
- 回落链 = **organization_members 首选 → users.organization_id 回落 → 不可解留 NULL**
- 不可解场景：用户多组织（无唯一 org）或只经 member 登记但 users.organization_id 为空且无 member → 留 NULL + WARNING
- 补充事实（实跑）：saved_keywords 当前 0 行（无回填负担）；写入点唯一 seo_keywords.py:23-29；前端已接入（Keywords.vue 存在，P1b 前端零工作量——双拦截器已接 showFriendlyError）

**WARNING 暴露形式 = logger.warning 为主（决策 8b 同款精神）**：
- 主通道：`logger.warning` 带结构化字段（user_id / keyword_id / reason=ambiguous_org）——与 org_context._normalize_plan「未知 plan 按 free + WARNING」一致
- 可选补充：响应头 `X-Quota-Warning: ambiguous-org`（调用方可感知、不打扰用户），P1b 实现时评估，非必需
- **不做**管理端专用告警表/告警中心（频率极低、0 存量，P1b 范围外；如后续运营需要再单独立项）
- 产品语义：不可解是**数据治理异常**（非用户操作错误），静默失败不可取但也不该打扰终端用户；日志+结构化字段足够运营追溯

## 决策 26：定价页文案时机 = 并入 P1b（2026-10-27）

**结论：Pricing.vue 对外文案并入 P1b 一起做，不在 P1a 阶段做**（同意指挥官倾向）：
- 理由 1：P1a 收口，P1b 才让 AI 生成/审计拦截**真实生效**——现在改「升级解锁更多」会是「说了但没实现」的落差（free 审计 1 次还没真拦、free AI 30 次还没真拦）
- 理由 2：P1b 套餐权益最终定稿后一次性对外，避免反复改文案（P1a 已改一轮接线，文案等权益）
- 例外：`api_access`「完整 API」表述（决策 10/运营约束）= **P2 前置**，随 P2 一并处理，也不在 P1a
- 落点：P1b 需求单含「Pricing.vue 额度权益文案最终定稿 + 与 error-handler 升级引导一致」；@frontend 已完成接线（5 error_code + 第 8 档 401 按钮），P1b 仅文案


---

## 指挥官补充：决策 24 双写约束（2026-10-28 实跑确认，P1b 实现时必须遵守）

> 本节由指挥官实跑 `backend/services/quota_engine.py` 后补入，补充决策 24 的实现约束。**不改决策本身，只补「怎么写才不会错」。**

### ① Redis 可关闭 → 双写不能只挂在 redis 分支
`quota_engine.py:228-236`：
```python
raw = os.getenv("REDIS_ENABLE", os.getenv("REDIS_ENABLED", "false"))
redis_enabled = str(raw).lower() in ("1", "true", "yes", "on")
self.backend = "redis" if self.redis_enabled else "memory"
```
→ **`REDIS_ENABLE` 默认 false → 默认走 `memory` 后端**（进程内 `self._memory` 字典，**重启即丢**）。
→ ⚠️ 若双写只写在 redis 分支 → **memory 模式下 `quota_usage` 永远为空 → 权威源恒 0 → 额度永不超**（静默失效，最危险）。
→ **约束**：DB 写入点必须挂在**与 backend 选择无关的统一消耗逻辑**上 —— `quota_engine.py:390 consume_or_raise` 是统一入口，双写挂这里。

### ② 计数必须原子自增 + 消耗点原子性
「与 Redis INCR 同点双写」→ 若 INCR 成功但 DB 写失败，重试会**重复计数**。
→ **约束**：
- `quota_usage.usage_count` 用 `UPDATE ... SET usage_count = usage_count + :delta WHERE <唯一键>` 的**原子自增**，**禁止读-改-写**；
- 消耗点必须**要么全成功要么全回滚**（同一 DB 事务内完成校验+自增；Redis 写放在事务提交后，或接受 Redis 为可重建缓存、DB 为准）。

### ③ 唯一约束的幂等语义
唯一键 `(subject_type, subject_id, feature, month)` 命中时执行 `+delta` 自增（**不是** INSERT 冲突忽略 —— 冲突忽略会导致第二次消耗不计数 = 漏计）。

### ④ Redis 重建口径
Redis 可从 DB 幂等重建（决策 20）→ 重建逻辑 = `SELECT feature, SUM(usage_count) FROM quota_usage WHERE subject_type=? AND subject_id=? AND month=? GROUP BY feature` → **写回 Redis 的 key 必须与现有 key 生成规则完全一致**（复用 `quota_engine` 现有 key 函数，不要另写）。


---

## 指挥官补充：第 6 项「裸 HTTPException 补 data」真实范围（2026-10-28 实跑核定）

> 架构 §6.7 提的是「全站 403/429 响应体统一」。**实跑核定后，真实范围比预想小得多** —— 架构原文会误导实现，故在此定范围。

### 实跑数据：全仓裸 `HTTPException(403/429)` 共 **22 处**
| 类别 | 数量 | 是否需要 `data.upgrade_url` | 处置 |
|---|---|---|---|
| **额度语义** | **1 处** —— `backend/routers/content_optimization.py:90`「SEO 优化配额不足，请升级套餐或等待重置」 | ✅ **需要**（前端要拿升级引导） | ⭐ **P1b 唯一必改项** |
| 权限/冲突语义 | 21 处（`auth.py:353` 无权查看 / `admin.py:60,66` 需要管理员 / `templates.py:91,95` / `geo_score.py:670,703` / `gsc_auth.py:154` / `file_storage.py:29` / `organization_deps.py:91,134` / `organizations.py:147,198,229` / `share_link.py:266` / `middleware/auth_middleware.py:81` / `usage_and_cost.py:500`） | ❌ **不需要**（权限问题本就不该引导升级） | **不改**（加了反而误导用户去升级套餐） |

### ⭐ 结论：第 6 项 ≠ 「全站错误体统一」
- **不做**：改 `main.py:476 http_exception_handler` 全局处理器 → 风险高（影响所有未捕获路径），且 21 处权限类错误**本就不该带升级引导**，加了是**语义错误**。
- **要做**：只把 `content_optimization.py:90` 这**1 处**额度语义改为契约内的 `PlanLimitExceededError`（403 `PLAN_LIMIT_EXCEEDED`），复用现成错误类 → 自动获得 `data.{quota_type,limit,current,plan,plan_id,upgrade_url}` → 前端 `error-handler.ts:491` 读得到升级引导。
- **风险**：改 `main.py` 全局处理器 = 高；改 1 处路由 = 低。**范围必须收窄到 1 处**。

### ⚠️ 但有个前置问题需 @pm 拍板（影响这 1 处怎么改）
`content_optimization.py:89` 的额度检查走的是 **`quota_manager.check_and_consume_optimize(user_id)`**（**用户级**、另一套 quota manager），**不是** P1a 的 `resource_quota`（组织级）。
→ 这处配额**口径与 P1a 不一致**：它是**用户级**，而 P1a 全线是**组织级**（决策 14 方案 A / 决策 18）。
→ 两种改法：
- **甲**：把这处**接入 P1a 组织级 `resource_quota`** → 口径统一，但属**额度口径变更**（用户级→组织级），需 PM 确认 + @qa 改断言；
- **乙**：保留用户级 quota manager，只把**错误抛出方式**换成 `PlanLimitExceededError`（补 `data` + 契约错误码）→ 口径不变、风险低，但**与 P1a 组织级口径仍不一致**（作为 P1b 遗留项记录）。
→ **需 PM 拍板甲/乙**；无论甲乙，**错误码与文案必须走契约**（`PLAN_LIMIT_EXCEEDED` 403 / 资源总量型文案模板）。


---

## 🔴 指挥官实跑发现：P1b 头号阻塞 —— **限额双源且数值冲突**（2026-10-28）

> 写 P1b 需求单前必读。**若不先统一，P1b 会按错误额度拦截**（用户被限在错误数字上）。

### 两个限额来源
| 来源 | 位置 | 性质 |
|---|---|---|
| **A. `pricing.json`** | 仓库根 | ✅ **Daniel 定稿唯一口径**（P0 已统一过） |
| **B. `quota_engine.py` 硬编码 `PLAN_LIMITS`** | `backend/services/quota_engine.py:105-150` | 🔴 **占位值，全是 `TODO(product): 确认`** |

### 实跑对比（free 档）
| 维度 | pricing.json（权威） | quota_engine 硬编码 | 差异 |
|---|---|---|---|
| `ai_generation` | **30** | **1** | 🔴 **差 30 倍** |
| `website_audit` | **1** | **3** | 🔴 **反了** |
| `keywords` | **5** | 键名 `keyword_expand`: 5 | ⚠️ 键名不一致 |
| `publish` | **0** | **无此键** | 🔴 缺失 |
| `seats` | **0** | **无此键** | 🔴 缺失 |
| `websites` | **1** | **无此键** | 🔴 缺失（但 P1a 用 pricing_service 派生 → OK） |

### 其他档位也冲突
| 档 | 维度 | pricing.json | quota_engine |
|---|---|---|---|
| pro | `ai_generation` | **1000** | 100（🔴 10 倍） |
| agency | `ai_generation` | **5000** | -1 不限（🔴） |

### 关键事实（好消息）
- **P1a 走的是 pricing.json**：`resource_quota.get_limits_for_plan` → `billing.pricing_service.get_pricing_service().get_plan_limits(plan_id)` ✅ **P1a 已是单一权威源**（`pricing_service.LIMIT_KEYS` 6 维完整）
- 🔴 **但 `quota_engine.PLAN_LIMITS` 是另一套**（feature 名 key：`keyword_expand`/`content_optimize`/`geo_score`/`citation_check`/`geo_chat`/`technical_seo`/`eeat_analyze`/`agent_chat`，**10 个**），与 pricing.json 的 6 维**不是同一套命名空间**。

### ⭐ P1b 必须先做的一件事（新增第 0 项）
**统一限额权威源**：`quota_engine` 的频次型检查**必须改读 `pricing_service.get_plan_limits()`**（与 P1a 同源），**删除/弃用硬编码 `PLAN_LIMITS`**。
→ 否则：同一用户从「发布入口」被按 pricing.json 的 30 次拦，从「AI 生成入口」被按硬编码的 1 次拦 → **口径分裂**。
→ ⚠️ **红线**：这是**额度口径变更**，必须 @pm 拍板（哪些 feature 保留、10 个旧 key 如何映射到 6 维）。

### 映射草案（供 @pm 裁定，非结论）
| pricing.json 6 维 | quota_engine 旧 key（10 个） | 处置建议 |
|---|---|---|
| `max_ai_generation_per_month` | `ai_generation` | ✅ 直接对应 |
| `max_website_audit_per_month` | `website_audit` | ✅ 直接对应 |
| `max_keywords` | `keyword_expand` | ✅ 对应（改键名） |
| `max_publish_per_month` | *(无)* | ✅ 新增 |
| `max_websites` | *(无)* | ✅ 新增（P1a 已有） |
| `max_seats` | *(无)* | ✅ 新增（P1a 已有） |
| — | `content_optimize` / `geo_score` / `citation_check` / `geo_chat` / `technical_seo` / `eeat_analyze` / `agent_chat` | ❓ **7 个 feature 无对应维度** → 需 PM 定：① 归入某个维度？② 暂不纳入额度（P2）？③ 新增维度（**改 pricing.json = 改定价，红线**）？ |

### ⚠️ 另有一个 P1b 关键缺口（我实跑确认）
`resource_quota.LIMIT_KEY_TO_FEATURE`（`:251-255`）**只有 3 个键**：
```python
{"max_websites": "website", "max_publish_per_month": "publish", "max_seats": "seat"}
```
→ `FREQUENCY_FEATURES`（`:262`）虽已含 `ai_generation` / `website_audit`，但 **`FEATURE_TO_LIMIT_KEY` 查不到这两个** → `get_limit_for_feature` 会走 `:283` 的「未知 feature → 按 0 禁用」分支 → **AI 生成 / 网站审计会被当成 0 配额直接拒**！
→ **P1b 必须补 3 个映射**：`max_ai_generation_per_month → ai_generation`、`max_website_audit_per_month → website_audit`、`max_keywords → keyword`（键名待 PM 定）。
→ ⚠️ 且 `saved_keywords` 的 feature 名到底是 `keyword` 还是 `keyword_expand`，**需 PM 统一**（影响文案「{资源}」= 关键词）。

### 📌 结论：P1b 需求单必须新增第 0 项「限额权威源统一」
否则第 1 项「频次型额度真实生效」会带着错误数值上线 —— **比不做更糟**（用户按错误额度被拦，且不自知）。


---

## ⛔ 指挥官自我更正（2026-10-28）：上文「P1b 头号阻塞：限额双源冲突」**大部分不成立**

> **我读完源码即下结论，未实跑 → 结论错误。实跑后必须更正。** 下面这份更正是**以实跑事实为准**，PM/架构师请以此为准，**不要按上文第 0 项实现**。

### ① 「限额双源冲突」❌ **不成立**
`quota_engine.py:158-188` 有 `_load_pricing_derived_limits()`，从 `pricing.json` 的 **`quota_features.by_plan`** 派生限额表；`:188` `_DERIVED_PLAN_LIMITS`；`:219` `PLAN_LIMITS = _load_plan_limits()`（derived 优先，`:199` 覆盖）。

**实跑验证**（`get_quota_engine().PLAN_LIMITS`，`REDIS_ENABLE=false`）：
| feature | free | pro | agency | enterprise |
|---|---|---|---|---|
| `ai_generation` | **30** ✅ | 1000 ✅ | 5000 ✅ | -1 ✅ |
| `website_audit` | **1** ✅ | -1 | -1 | -1 |
| `keyword_expand` | 5 | -1 | -1 | -1 |
| `geo_score` / `citation_check` / `geo_chat` / `technical_seo` / `eeat_analyze` / `agent_chat` | 有值 | 有值 | 有值 | 有值 |

→ **运行时限额与 pricing.json 完全一致**，我先前读到的 `ai_generation: 1` 是 `_DEFAULT_PLAN_LIMITS`（`:104`）的**回落兜底值**，只对 `pricing.json` 里 `null`（=定稿未规定）的项生效。
→ ⭐ **所以「第 0 项：统一限额权威源」不需要做 —— 已统一。** 上文表格中的「差 30 倍 / 反了」**作废**。

### ② 「7 个 feature 无对应维度」❌ **不成立**
`pricing.json` 的 `quota_features.by_plan` **9 维全齐**（`geo_score`/`website_audit`/`keyword_expand`/`ai_generation`/`citation_check`/`geo_chat`/`technical_seo`/`eeat_analyze`/`agent_chat`），无遗漏 → 上文「需 PM 裁定归入/新增维度」**作废**。

### ③ 「需加启动自检」❌ **已有**
`quota_engine.py:530-585`：
- `validate_plan_limits()`：频次型 feature × plan 键齐全性 + **`pricing.json` 键对齐 fail-fast**（`FEATURE_TO_LIMIT_KEY` 取到的 `limit_key` 不在 `plan_limits` 即报错，注释明写「将按 0=禁用处理——须补齐」）；
- `run_quota_self_check()`：启动自检，失败打 `[F6 自检失败]` 并返回 False。
→ 我建议的架构级不变量**已实现**，无需新增。

### ✅ 唯一**成立**的缺口（保留）
`resource_quota.LIMIT_KEY_TO_FEATURE`（`:249-253`）只有 3 键：
```python
{"max_websites": "website", "max_publish_per_month": "publish", "max_seats": "seat"}
```
→ `ai_generation` / `website_audit` / `keyword*` **查不到** → `get_limit_for_feature`（`:277-281`）走「未知 feature → **按 0 禁用**」分支。
→ ⚠️ **但影响面需区分两条路径**（这是关键，避免误判严重性）：
| 路径 | 限额来源 | 现状 |
|---|---|---|
| **`quota_engine` 路径**（`require_quota` 依赖）→ `ai_generation.py:62` / `geo_audit.py:84` / `website_audit.py:154` / `keyword_research.py:74` / `geo.py:1000` 等 | `quota_engine.PLAN_LIMITS`（pricing.json 派生） | ✅ **正常**，额度真实生效、值正确 |
| **`resource_quota` 路径**（P1a 的网站/发布/席位）→ `batch_publish` / `batch_operations` | `resource_quota` + `pricing_service.get_plan_limits()` | ✅ 正常（3 键齐全） |
→ ⭐ **结论**：**P1b 的频次型额度「拦截」本身已经接好了且值正确**（PM 需求文档 §1.2 说「网站审计未接」是**错的**，实跑 `geo_audit.py:84` 与 `website_audit.py:154` **均已接** `require_quota`）。
→ ⚠️ **真正缺的不是「接线」，而是**：
1. **持久化权威源**：现在只写 Redis/memory（`quota_engine`），**没有 `quota_usage` 表** → 重启丢数、Redis 挂了额度归零、无法对账；
2. **组织级归属**：`resolve_quota_subject(user_id, current_user)` 是**用户/组织混合**解析，与 P1a 组织级口径（决策 23 `org_context.get_user_org_by_db`）是否同源需 @pm 确认；
3. **错误契约**：`require_quota` 抛的是 `quota_engine` 自己的异常，**是否已映射到 P1a 契约 8 档**（`PLAN_QUOTA_EXCEEDED` 429）需实跑确认 —— 若未映射，则频次型超限**错误码/文案与契约不一致**（前端升级引导可能对不上）。
4. `resource_quota` 侧那 3 个缺失映射（若 P1b 要让**资源总量型**也支持 `ai_generation`/`website_audit`/`keyword` 三维）**才需要补**；若 P1b 频次型**只走 quota_engine 路径**，则这 3 个映射**不阻塞**（但 `FEATURE_TO_LIMIT_KEY` 与 `FEATURE_NAMES_CN` 的中文资源名仍需统一 `keyword` vs `keyword_expand`）。

### 📌 结论
- ❌ **撤回**上文「第 0 项：统一限额权威源」—— 已统一，不需要做。
- ❌ **撤回**上文「7 个 feature 待 PM 裁定」—— 不需要裁定。
- ⚠️ **上文那张「差 30 倍 / 反了」的对比表作废** —— 那是 `_DEFAULT_PLAN_LIMITS` 回落值，非运行时值。**请勿据此改任何代码或定价。**
- ✅ 保留上文「决策 24 双写约束」（Redis 可关闭 → 挂 `consume_or_raise` / 原子自增 / 唯一键冲突自增 / 重建复用现有 key）—— 这条**独立成立**。
- ✅ 保留上文「第 6 项真实范围 = 只改 `content_optimization.py:90` 这 1 处，不动 `main.py:476` 全局处理器」—— 这条**独立成立**。


---

## 🔴 指挥官实跑核定：频次型超限错误的**两个真缺口**（P1b 事项 1 的实际内容）

> 上一节「更正」之后继续实跑 `quota_engine` / `quota_middleware` / `exceptions.py` / `api_response.py` 得到的确定结论。**这一节是 P1b 必须做、且必须做对的部分。**

### 链路（实跑确认）
`require_quota(feature, amount)`（`backend/middleware/quota_middleware.py:112`）
→ `resolve_quota_subject(user_id, current_user)`（**用户/组织混合解析**）
→ `quota_engine.consume_or_raise()`（`quota_engine.py:390`）
→ 超额抛 `QuotaExceededError`（`backend/core/exceptions.py:162-170`）→ `AppException` → RFC7807 处理器。

### 实跑响应体（`QuotaExceededError(quota_type="ai_generation", limit=30, current=30)`）
```
顶层 keys = ['data','detail','details','error_code','instance','message','status','title','type']
error_code = QUOTA_EXCEEDED      status = 429
message    = 'ai_generation配额已用尽'
data       = {'quota_type':'ai_generation','limit':30,'current':30,'reset_at':'',
              'plan':'','plan_id':'','upgrade_url':'/pricing','contact_sales':None}
```

### ✅ 已合规的部分
| 项 | 结论 |
|---|---|
| 错误码 | `QUOTA_EXCEEDED` 429 = **契约第 3 档** ✅ |
| 状态码 | 429 ✅ |
| `data.quota_type` | 英文 machine code ✅（架构 §6.6 要求） |
| `data.upgrade_url` | `'/pricing'` ✅ **升级引导链未断**（前端 `error-handler.ts:491` 读得到） |
| 响应体顶层 | 含 `error_code`/`message`/`data`/`status` ✅ |

### 🔴 缺口 1：**message 含英文 feature 名**（违反契约，硬红线）
`exceptions.py:166` → `f"{quota_type}配额已用尽"` → 实际用户看到 **`ai_generation配额已用尽`**。
→ 违反架构 §6.7「**message 不得含英文 feature 名**」+ 契约第 3 档文案模板 `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。`
→ **修法**：`QuotaExceededError` 接收**中文资源名**（复用 `resource_quota_service.FEATURE_NAMES_CN` **唯一来源**：`ai_generation`→`AI 生成`、`website_audit`→`网站审计`）与**套餐名**（`PLAN_NAMES_CN`），生成中文 message；`data.quota_type` **保持英文**不变。

### 🔴 缺口 2：**`data.plan` / `data.plan_id` 是空字符串**
→ 前端 `planNames.ts` **靠 `plan_id` 映射套餐名** → 空串 → 展示不出「免费版/专业版」→ 用户不知道自己被哪档限制。
→ **修法**：`quota_middleware` 构造 `QuotaExceededError` 时把 `subject.plan`（`resolve_quota_subject` 已返回 `plan`）传进去 → 填入 `data.plan` / `data.plan_id`。

### 🔴 缺口 3（归属）：`resolve_quota_subject` 与决策 23 唯一入口**不同源**
`quota_middleware` 用 `resolve_quota_subject(user_id, current_user)`（用户/组织混合），P1a 资源总量型用 `org_context.get_user_org_by_db`（组织级，决策 23 唯一权威入口）。
→ 同一用户两条路径可能归属到**不同主体** → 额度分裂。**需 @pm 裁定统一到 `get_user_org_by_db`。**

### 📌 修复归属（供 @backend 派单参考）
| 缺口 | 文件 | 归属角色 |
|---|---|---|
| 1 message 中文 | `backend/core/exceptions.py:162-170`（`QuotaExceededError`） | @backend |
| 2 plan/plan_id 填充 | `backend/middleware/quota_middleware.py:182-196`（构造 `QuotaExceededError` 处） | @backend |
| 3 归属统一 | `org_context.get_user_org` 补 **ORDER BY joined_at ASC**（与 get_user_org_by_db 同源）；不改 require_quota 签名/不换 db 接口；可选：get_user_org_by_db 补返回真实 plan | @backend |
| 中文资源名来源 | `resource_quota_service.FEATURE_NAMES_CN`（**唯一来源**，`resource_quota.py:60` 是委托引用） | 复用，勿新建 |

## 决策 27：P1b 频次型错误契约三缺口（2026-10-27 指挥官实跑核定，替换过时「第 0 项」）

**背景更正（指挥官实跑推翻上轮「第 0 项限额双源冲突」前提）**：
- ❌ 撤回「第 0 项统一限额权威源」：`quota_engine.PLAN_LIMITS` 实际是 **pricing.json 派生**（`_DEFAULT_PLAN_LIMITS` 仅回落值），运行时值正确（free ai=30/audit=1 等）——「差 30 倍/反了」对比表作废，**勿改代码或定价**
- ❌ 撤回「7 个旧 feature 待裁定」：P1b 范围 = 6 维，7 个旧 feature 不纳入（无需裁定）
- ✅ 保留「决策 24 双写约束」「第 6 项范围=content_optimization.py:90 一处」
- 但实跑发现**频次型错误契约三个真缺口**（上方 633-653 行详述）

**结论（三缺口裁定，缺口 3 已于 2026-10-28 修订为统一多组织选择口径）**：
1. **message 中文（硬红线）**：`QuotaExceededError` 改用中文资源名（复用 `resource_quota_service.FEATURE_NAMES_CN` 唯一来源：ai_generation→AI 生成、website_audit→网站审计）+ 套餐名（PLAN_NAMES_CN），生成 `您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。`；`data.quota_type` **保持英文** machine code。**禁止英文 feature 名出现在 message**
2. **plan/plan_id 填充**：`quota_middleware` 构造 `QuotaExceededError` 时把 `subject.plan`（resolve_quota_subject 已返回）传入 → `data.plan`（中文名）/`data.plan_id`（free/pro/...）非空——前端 planNames.ts 依赖 plan_id 映射，空串展示不出套餐名
3. **归属统一（修订版：统一多组织选择口径，非改走 get_user_org_by_db）**：
   - **原方案（已否决）**：resolve_quota_subject 改走 `org_context.get_user_org_by_db`——指挥官实跑发现 4 个问题：① quota_middleware 无 db 句柄（需新增 Depends(get_db)，FastAPI 签名变更）② 影响 9 feature 17 路由 ③ 两套 db 接口不互换（db_manager vs SQLAlchemy Session）④ get_user_org_by_db 返回 dict 硬编码 plan="free"（会丢真实 plan → 付费用户被按 free 拦）
   - **修订方案（决策）**：`org_context.get_user_org` 的 OrganizationMember 查询补 `ORDER BY joined_at ASC`，与 `get_user_org_by_db`（:90 已有 ORDER BY joined_at ASC LIMIT 1）及迁移回填同源——**不改 require_quota 签名、不换 db 接口**（零破坏）；可选：get_user_org_by_db 补返回真实 plan
   - **事实澄清**：resolve_quota_subject 本身在 org_context.py:138-164 且已调 get_user_org → **不是第三套解析，同源**；P1a get_user_org_id 只取 id，plan 由独立 get_org_plan 查 organizations 表 → **P1a 无缺陷**
   - 改动面：**1 处查询加 ORDER BY + 1 处 import 排序**，零签名变更、零路由影响、保留真实 plan

**落点**：替代 P1b 需求文档原「第 0 项」；写入 P1b 事项 1 的真缺口内容（非接线——接线已存在）；@backend 按上表派单

## 决策 28：feature 映射补键 + keyword 键名统一（2026-10-27，指挥官上轮裁定点收口）

**背景**：resource_quota `LIMIT_KEY_TO_FEATURE`（:249-253）仅 3 键（max_websites/max_publish_per_month/max_seats）；quota_engine 旧键 `keyword_expand` 含义=关键词扩展（非存量关键词），与 max_keywords 键名不一致。

**结论 1：频次型只走 quota_engine 路径（指挥官建议采纳）；resource_quota 补映射仅 keyword 属 P1b 必需、ai_generation/website_audit 列 P2**：
- **P1b 频次型（AI 生成/网站审计）只走 quota_engine 路径**（已接、值正确、改造小）→ resource_quota 的 `LIMIT_KEY_TO_FEATURE` 补 `ai_generation`/`website_audit` 映射**不阻塞**，列 P2（如后续 resource_quota 也要管频次型再补）
- **P1b 资源总量型关键词必需补**：`max_keywords → keyword`（否则 get_limit_for_feature 走「未知 → 0 禁用」误拒）
- RESOURCE_FEATURES 加 `keyword`（关键词存量属资源总量型 403）；FREQUENCY_FEATURES 保持 ai_generation/website_audit

**结论 2：saved_keywords 存量计数 feature 名统一 = `keyword`**（用户可见 {资源}=关键词）：
- 原 quota_engine 旧键 `keyword_expand`（关键词扩展）弃用/改名，不混用
- **决定性证据（实跑 2026-10-28）**：`pricing.json quota_features.by_plan.keyword_expand = None/-1/-1/-1`（free=None、pro+ 不限），而 `limits.max_keywords = 5/50/200/-1`（pro=50、agency=200）→ **keyword_expand 是「关键词扩展」功能、不含 pro/agency 档位，与存量关键词限额（max_keywords）完全是两个量**；P1b 关键词存量拦截必须以 `max_keywords`（5/50/200/-1）为源，走 resource_quota 路径 + 补 `max_keywords → keyword` 映射，**禁止错用 keyword_expand**
- 中文资源名（FEATURE_NAMES_CN）补 `keyword → 关键词`；「关键词扩展」功能若需额度化归 P2 待评估（届时再定），不再与存量关键词混用

**结论 3：7 个旧 feature（content_optimize/geo_score/citation_check/geo_chat/technical_seo/eeat_analyze/agent_chat）不纳入 P1b**（指挥官撤回裁定需求，P1b 范围 = 6 维）：
- pricing.json 6 维是 Daniel 定稿口径；新增维度=改定价=红线
- P2 做功能额度化评估时再定（届时走定价流程）

**落点**：§3.2 feature 映射已写入 P1b 需求文档；FEATURE_NAMES_CN 唯一来源补 keyword；@backend 实现时 LIMIT_KEY_TO_FEATURE 按需补键

## 决策 29：P1b 双写一致性 = B 形态（DB 权威源优先）（2026-10-28，@architect 依实跑裁定建议，PM 采纳）

**背景（@architect 实跑隔离库，架构 §6.10）**：@backend 批次 1 已落地 `_persist_usage()`（quota_engine.py:390，挂 consume_or_raise 成功路径，memory/redis 均写）：① memory 消耗 1 次→quota_usage 写入 ✅ ② 再耗 2 次→usage_count=3 原子自增 ✅ ③ **DB 写失败→consume_or_raise 仍返回成功、DB 计数不动** ⚠️——需求 §2.2 原③「消耗点全成功或全回滚」未落地，且**跨存储（Redis+DB）无法真事务化**（SQLite/PG 下 Redis 无法参与本地事务）。

**结论：采纳 B 形态（DB 权威源优先），修订需求文档 §2.2③**：
- **DB 写成功即视为消耗成功**；Redis（缓存层）扣减失败记 ERROR 且允许缓存丢失（可由 DB 幂等重建，key 复用决策 24 约定）
- **DB 写失败视为消耗未成功**（不得返回成功，调用方重试/降级）
- **额度判定依据 = DB 权威值**：超限判定基于 quota_usage 当月累计 vs plan limit（而非 Redis 余额）——「B 不误拦」的结构性保证
- 替代原「全成功或全回滚」（跨存储不可行）；失败方向 = 少扣缓存（可由 DB 重建）→ 不误拦付费用户；不会「多计权威」→ 不漏拦
- 当前差距（@backend 批次 2）：_persist_usage 现捕获所有异常仅 logger.error（A 形态）→ 需改为「DB 失败上抛/失败返回」+ check_and_decrement/consume_or_raise 顺序 DB 先行
- 重建逻辑（Redis 可从 DB 重建）为 B 完整前提：不落地则 B 不完整（Redis 崩溃后缓存全空→回退 DB 正确但慢，且「可重建」承诺悬空）——P1b 必做
- 落点：架构 §6.10（efbd20aa）已裁定；需求文档 §2.2③ 已修订；@backend 批次 2 按 B 形态实现

## 决策 30：P0.5 鉴权加固验收口径（2026-10-28，指挥官实跑发现基线语义需显式定义）

**背景**：指挥官实跑确认 `batch_operations.py /operations`（:746-762）返回**静态元数据**（OperationType/ContentType 枚举 + 限额常量 max_items_per_batch=1000 等），无用户数据、无副作用 → 建议列白名单。同时基线文件语义需显式定义，防「修完自动刷新把门禁变成永远绿」。

**结论 1：`batch_operations.py /operations` 列白名单** ✅：
- 实跑确认：纯枚举 + 静态常量，无用户数据/无副作用/无鉴权需求
- 纳入零鉴权白名单（health/metrics/docs 同列）

**结论 2：P0.5 验收口径 = 基线是「待修清单」+ 修完显式清零升级为绝对数门禁** ✅：
- **基线文件语义 = P0.5 待修清单**（当前 73 条零鉴权路由 = 待修数）
- P0.5 全部修完后：**显式**把基线改成 0 + 判定升级为「绝对数 = 0」的正式门禁（不靠修完自动刷新——防门禁永远绿，指挥官纪律）
- 阶段门禁纪律：P0.5 期间门禁 =「相对基线无新增」；P0.5 收口后 =「绝对数 0」

## 决策 31：冻结态（契约第 6 档）归 P2（2026-10-28）

**背景**：指挥官实跑全量 20 xfailed 里 4 个冻结态用例——冻结态契约第 6 档**仍零实现**（PlanFrozenError 有类定义无 raise 路径），当前 4 用例是「预期失败」非「通过」。

**结论：冻结态归 P2，不纳入 P1b 实现**：
- 理由 1：Daniel 定价口径**没有「降级冻结」这个对外承诺**（无降级事件驱动语义——订阅降级/取消是否触发冻结是产品假设，非定价权益）
- 理由 2：当前无真实降级入口（Stripe 降级 webhook 是否已接、人工改 plan 场景低频）→ 冻结态是**防御性行为**非主路径
- 理由 3：P1b 核心 = 频次型 + 关键词 + 双写，冻结态塞进来会稀释验收焦点
- **但契约第 6 档文案模板保留**（决策 17 已定）：P2 实现时按决策 17 口径（读取时判定/任何降级源/可缩不可扩/PLAN_FREEZED 403）
- 落点：P1b 排除项加「冻结态实现」；P2 任务清单加「冻结态落地（契约第 6 档）」；4 个 xfailed 用例保留作 P2 触发标记

## 决策 32：memory 模式「重启丢额度」= 选乙（启动从 DB 重建内存）（2026-10-28，PM 拍板）

**背景（指挥官实跑复现）**：REDIS_ENABLE 默认 false = 线上默认配置 → memory 分支判定依据=进程内内存计数 + write-through 写 DB（quota_engine.py:411 注释明写「memory 后端保持内存判定 + write-through 持久化到 DB（防权威源恒空）」），**DB 只被写不被读**（_get_db_usage 只在 redis 分支与 get_usage 调）→ 判定与权威源脱钩。实跑：进程 A 消费 3（内存 used=3、DB=3）→ 重启后内存归零 DB=3 → 再消费 1 → used=1（应由 DB 得出 4）→ **每次重启白拿一份满额免费额度**（free 30 次/月形同无限）。

**候选**：甲（memory 也用 DB 权威判定：语义最正确但撞跨文件测试污染需 @qa 改基建周期长）/ **乙（保持内存判定 + 启动从 DB 重建内存计数）** / 丙（生产强制 Redis：需 Daniel 改生产配置，PM/工程无权）。

**结论：选乙**：
- 直接解决线上默认配置丢额度（不动生产配置、不需 Daniel）
- 改动最小（rebuild_redis_from_db :308 泛化 rebuild_cache_from_db + 启动钩子）、不破 P0 基线
- DB 权威语义目标达成：启动时以 DB 校正、之后内存为准（单进程内内存唯一一致源 = @backend 设计意图）
- 残留风险：运行期 DB 被外部改动内存不跟随 → memory 单进程语义不构成问题

**硬约束**：
1. 触发时机 = **进程启动必做**（核心）；定时/故障后可选（memory 单进程运行期不丢，@backend 视成本定，启动钩子必须有）
2. **启动重建幂等**：重建两次结果相同（非 2N，与 AC-32 同语义）
3. 泛化 rebuild_cache_from_db（memory/redis 通用，复用 _monthly_key + DB 聚合）
4. **测试隔离 = 前置项（指挥官 2026-10-28 补）**：乙的重建会读 DB → 必须保证测试环境 DB 干净（reset_quota_engine_for_tests 只重置单例不清 quota_usage 表、conftest 未清理 DB 侧 → 老测试共用低值 subject 会读脏）；否则重建把脏值灌进内存

**验收**：AC-40（重启后判定 >= 重启前额度、不得白拿满额）/ AC-41（重建幂等非 2N）/ AC-42（可选：定时/故障后重建行为一致）/ **AC-43（测试隔离前置：全量 pytest 0 failed + test_users_do_not_share_count 与 gap010/smoke_core 同跑仍绿、顺序无关）**——已写入 P1b 需求文档 §14

## 决策 34：中间件层 raise 口径 = 甲（503 不降级）（2026-10-28，PM 拍板）

**背景（指挥官实跑核销 @backend ef5b75d0）**：`resolve_quota_subject` 从 `get_user_org`（except→None 降级）改为 `get_user_org_by_db`（决策 25：真失败 raise）——决策 23 唯一权威入口 ✅。调用方是**中间件与预检**（quota_middleware.py:157/:234、routers/quota.py:82）→ DB 抖动（真失败，非 no such table）→ 中间件 raise → 整请求 500，而非降级 user 级 free。

**结论：选甲（中间件层保持 raise + 外层兜底返回 503，不静默降级）**：
- 理由 1：决策 25 已定「禁静默降级、可定位」——乙（恢复 except→降级 user 级 free）直接违背决策 25，且 DB 故障时按 user 计 = 额度语义错误
- 理由 2：**DB 故障是服务不可用（503），不是业务拒绝（403/429）**——503 语义准确（"服务暂时不可用，请稍后重试"），500 更接近 bug；运维上 503 可触发重试/负载均衡，500 触发 bug 告警
- 理由 3：**不把故障当业务态**——若 DB 故障降级到 free 桶放行，会静默放行超限（违 AC-33「宁严勿松」）
- 实现：中间件层保持 raise（可定位优先）；中间件外层（或全局 handler）兜底捕获 → **返回 503**（非 500）；禁止降级 user 级 free
- 落点：@backend 实现中间件外层兜底；QA 测 DB 抖动场景 → 503（非 500、非降级放行）

**附带发现（知会，不拍板）**：`get_user_org` 已成生产死代码（生产零调用方，剩测试引用）→ 归 P2 清理（删函数 + 改测试），本阶段不动，避免动 @qa 地盘

## 决策 35：P2 范围边界（2026-10-28，P1b 收口后拍板）

**背景**：指挥官 P1b 收口宣告 + P2 待办清单（§68.5，12 项，3 优先级），问「第 1 项（零鉴权 73 条）和第 2 项（except Exception，当时记 246 处，实跑正确值 404 处）工作量都很大——本阶段全做还是先做收银台/付费相关子集」。实跑数据：零鉴权 73 条/24 文件（content_rewriting 6/6、crawler_monitoring 13/13、monitoring 6/6、seo_api_config 5/5、storage 6/6、sort_order 3/3 全裸——多为批量写/删/配置类）；except Exception 全仓 routers 实际 **404 处**（billing 仅 1 处）。

**结论 1：零鉴权 73 条 = P2 全做（不可只做子集）**：
- 零鉴权是**安全基线**，任何遗漏都是白嫖/数据破坏口——决策 30 已定「修完显式清零」，必须全清
- 但**按安全优先级分 3 批**：批 1 批量写/删/配置类（content_rewriting/crawler_monitoring/storage/sort_order/workspace）→ 批 2 数据读取/统计类（monitoring/seo_api_config/trending）→ 批 3 剩余散点（api_config/api_keys/batch_operations:1 等）
- 每一批独立验收（第 10 道门禁扫描归零推进），全部修完 = 显式清零 = 决策 30 收口

**结论 2：except Exception 404 处 = 「收银台/付费相关」子集优先，其余延后**：
- **P2 第一优先级子集**：billing / payment / subscription / usage_and_cost / 支付回调相关路由的 except Exception —— 付费用户失败看不到原因 = 收入损失 + 信任损失，优先治理
- 其余 400+ 处（内部工具/后台/CMS/导入导出）记 **P2 延后批次**（系统级技术债，与 22 处裸 HTTPException 同精神：只改影响用户的）
- 每处修法统一：`except AppException: raise`（契约异常直达）+ `except Exception → HTTPException(500)` 带结构化日志（不再吞栈）

**结论 3：P2 第一优先级 5 项顺序（安全/收入优先）**：① 零鉴权 73 条（全做 3 批）② 收银台子集 except Exception ③ 中间件 503 兜底（决策 34 实施）④ 第 10 道门禁（P2 开工前落地，防改 main.py 无人守门）⑤ 生产库迁移只读核验
**结论 4：第 10 道门禁 = P2 开工前置**（必须先落地，否则 P2 改 main.py 无人守门——指挥官判断正确，采纳）

**验收判据**（P2 整体）：① 门禁全绿（含第 10 道）+ REAL_EXIT=0 ② 后端全量 0 failed 且 xfail 严格=2 ③ 前端 npm run test 全绿 ④ 零鉴权路由数=0（显式清零）⑤ 新增/修改门禁附「变异样本转红 + 正常路径 REAL_EXIT=0 证据」

## 决策 33：契约异常类「可接住 + 状态码对」双判据（2026-10-28 根因改写 v2，§46，PM 采纳）

**背景（指挥官实跑生产 app，§46 落盘 3132af85）**：原判断「继承链问题」（AC-45 v1）不成立——方案 Z（让 PlanLimitExceededError 继承 QuotaExceededError）会命中 quota_exceeded_handler → 返回 429 频次型文案 → 违反 §7 归属表，已否决。**真根因**：
- main.py 的 handler 注册表**无 AppException handler**（grep 零命中）：注册 ConfigError/ConfigValidationError/ServiceError/DatabaseError/HTTPException/Exception/QuotaExceededError/RateLimitExceeded
- 4 个契约异常类全继承 AppException 且无人接：PlanLimitExceededError(:100)/PlanFrozenError(:166)/PlanNoOrgError(:193)/PlanIdentityMissingError(:221) → 落 Exception handler → **生产全部 500 INTERNAL_ERROR + data keys=[]（顶层 data 字段全丢）**——§7 归属表的 403/401 整条线没接上（缺陷面比单 bug 大 4 倍）
- 第二层元凶：backend/routers 里 `except Exception as e: raise HTTPException(500,...)` 共 **404 处**，content_optimization.py:142 当前吞掉契约异常（已加 except AppException: raise 修掉）
  - ⚠️ **2026-10-28 数字订正**：正确值 = **404 处**（routers 目录全形态）；早期消息「247 处」为旧数误抄，全文统一为 404（见决策 35 与 P2 需求文档 §3.1）
  - ⚠️ **2026-10-28 结论订正（快照证伪）**：上文「生产全部 500 INTERNAL_ERROR + data keys=[]」**不成立**——生产 app 一直正确（403/429/403/403/401）；正确机制 = main.py:544 Exception 兜底 → api_response.py:492 from_error 的 AppException 分支 → RFC7807；「实测 500」源于测试自建 FastAPI（零 handler）+ ASGITransport raise_app_exceptions=True 夹具缺陷（速查表 §62）

**结论**：
1. **AC-45 改写为双判据**：① 可接住——契约异常类自身或父类 ∈ main.py handler 注册集合（否则 500）② 状态码对——PLAN_LIMIT_EXCEEDED/PLAN_FREEZED/PLAN_NO_ORG=403、PLAN_IDENTITY_MISSING=401、PLAN_QUOTA_EXCEEDED/QUOTA_EXCEEDED=429（不得复用频次型 handler 表达资源型）
   - ⚠️ **2026-10-28 判据①订正（§72 实跑对照证伪）**：「可接住」判据**作废**——注册表本就没有 AppException handler（正确机制 = Exception 兜底 → from_error AppException 分支）；决定成败的是 **handler 内部产出形态**（扁平版违规打红 5 条 / from_error 版合法 38 passed），**不是注册表里有没有某类**。AC-P2-01b 已按「运行时行为判定」改写（见 P2 需求文档 §1）
2. **修法方向**：给契约异常类注册对应 handler（或加 AppException handler 按 code 分发状态码），**不是**改继承链（方案 Z 否决）——⚠️ 注册 handler 须**复用 from_error 产出 RFC7807 完整形态**（扁平版违规）
3. **验证必须用生产 app**：`TestClient(backend.main.app, raise_server_exceptions=False)`——自建 FastAPI + 自己注册 handler = 假绿（@backend AC-25 曾踩；AC-29 handler 用例同律）
4. **404 处 except Exception 记 P2 遗留**（P1b 不动，符合「22 处只改 1 处」既定范围）——同意（⚠️ 原「246 处」为早期旧数，已订正为 404，见决策 35）
5. **第 10 道门禁**：**运行时行为判定**（生产 app 实跑契约异常 → 状态码符合 §7 + 响应体形态符合两形态契约——AC-P2-01/01b/0Y/0Z）——归属双方协商（@qa 检测逻辑 / 指挥官接入编排；门禁脚本归指挥官维护）

**验收**：AC-45 双判据 + 生产 app 实跑（抛出后 status/error_code/data 符合契约，非 500）+ 第 10 道门禁绿

## 决策 36：第⑬道门禁时机 + 生产 PG 核验授权路径（2026-10-28，P2 批次 3 派单后拍板）

**背景**：指挥官完成批次 3 四件派单（收银台 except Exception 14 处 / 零鉴权批 2-3 24 文件 / 仓级统一导入前缀 44 处 / 前端配置双源 1 新文件），并自建第⑫道门禁（schema bootstrap 行为型，3 变异全捕获，门禁 11→12）。提两项决策：第⑬道门禁时机、生产 PG 核验授权路径。

**决策 1：第⑬道门禁拆两轨，全部现在建**：
- **⑬a（重复 import 前缀，件 3 完成后生效）**：`from core.*` 与 `from backend.core.*` 同时出现的静态扫描——**等件 3 完成后建**（落地前会误报 44 处，阶段性误报无意义）；件 3 收口判据 = `rg -c "from core\." backend/` = 0 + `core.exceptions.QuotaExceededError is backend.core.exceptions.QuotaExceededError` = True
- **⑬b（函数体内重复 import，现在建，与件 3 无关）**：AST 分析「函数作用域局部绑定名 ∩ 模块级绑定名 ≠ ∅ 且模块级名在函数体内有使用 → 违规」——防 `UnboundLocalError`（生产 app 启动即崩；@backend 给丙的底本中真实犯过此错）
- 理由：⑬b 是独立缺陷类（函数体内 import 遮蔽），等件 3 无必要；⑬a 需依赖件 3 消除误报基线

**决策 2：生产 PG `quota_usage` 核验 = 走 Daniel 授权路径（选 ①）**：
- ⛔ 不接受「按生产表大概率存在接受风险登记为已知未闭项」（fail-open 额度静默失效是 P2 生产侧收口的硬前提，不能挂已知未闭项放过）
- 处置：向 Daniel 请求**只读凭据**（只读核验 quota_usage/saved_keywords 表结构 + alembic 版本）→ 表缺 → **Daniel 授权执行** `alembic upgrade head`（⛔ 严禁写操作）→ 核验通过 → 开启 `QUOTA_FAIL_FAST_ON_MISSING_TABLE=true`
- @backend 五重只读核验结论接受（本机无生产库凭据）；此决策 = 产品侧明确「此项必须走 Daniel，不挂起不放过」，已登记 AC-P2-14/15/14b 挂起条件

**落点**：第⑬a 门禁件 3 完成后建 / 第⑬b 门禁现在建（@qa 检测 + 指挥官编排）；生产核验 Daniel 授权路径（@backend 只读 + Daniel 迁移 + @backend 开关）

## 决策 37：收口时机与门禁增长关系 = 甲（总收口 + 门禁增量加）（2026-10-28，P2 批次 3 中拍板）

**背景**：批次 3 进度（件 4 前端双源 ✅ e47a3879 / 零鉴权批 1 ✅ 1884b438 73→40 / 件 1/2/3 与守卫在途 / @qa 6 条 content_rewriting 加鉴权致红待改），门禁 13/13 全绿（第⑫道历史库自愈 a9e4e9ed + 第⑬道函数内同名 import 遮蔽 12374937 均证明有效）。指挥官问：门禁数量会随批次继续增长 → 收口判据①「门禁全绿」是移动目标 → 选甲/乙/丙。

**结论：选甲（收口只在「本批次 4 件全部完成 + 全量 0 failed」时做一次总收口）**：
- 门禁在批次内**增量加**，但**不要求门禁数固定**——相位性质：门禁是保护层，收口是状态确认，两者解耦
- **判据①改为**：「当期所有已接入门禁全绿，**且每道都有有效性证明记录**」（脚本层 + 副本层 + 编排层；第⑫/⑬ 道均已证明）
- 否决乙（冻结门禁数）：件 1/3 的缺陷将失去自动拦截，不可接受
- 否决丙（每道门禁单独里程碑）：收口次数多、与批次 3 一起收冲突
- 配套纪律：门禁新增必须符合「先证明有效性再接入 + 不引入假阳性」（第⑬道基线假阳性 90→135→65→16→0 四轮收敛为范例）

**落点**：P2 收口 = 批次 3 四件全完成 + 全量 0 failed 时一次性总收口；判据①按新口径（当期已接入门禁全绿 + 每道有效性证明记录）

## 决策 38：P1a/P1b 迁移归位 + 批次 2 丙-兜口径 + P0.5 暂缓（2026-10-28 23:xx 首版 → 2026-10-29 00:xx §135 更正 v2 → §138 措辞消歧：丙-迁/丙-兜）

**背景（指挥官 §133 首版 + §135 自我更正 + 实跑复核）**：
- **两仓关系（§135 更正 1）**：**就是 worktree 关系**（非「两个独立克隆」）——`.git` 内容 = `gitdir: /Volumes/software/new-code/autograph.ai/.git/worktrees/autograph-pricing`，`--git-common-dir` 相同，`git worktree list` 确认两分支同库。remote 字符串相同仅是表象
- **真实运行分支 ≠ master**：master 落后真实分支 503 提交且 `backend/alembic/versions/` 为空（0 个）→ Railway 部署必跑 alembic upgrade head → master 上必然失败 → **master 可排除为真实运行分支**
- **P1a/P1b 整段缺失（§135 更正 2，比原结论更强）**：真实运行分支 = 迁移没进（主仓 34 个迁移 vs 工作仓 39 个，差 5 个 = P1a×3 + P1b×2）+ **主仓 SavedKeyword 模型无 organization_id**（db_models.py:338-351 实读：id/user_id/project_id/keyword/.../created_at，工作仓 :348 有）+ 代码没进 → **不只是「只缺迁移」，是三缺失**
- **「分叉近两个月」前提（§135 证伪）**：merge-base=e5676292，**真实分支领先工作仓仅 10 个提交**（全为 10-25~10-26 OpenSEO 关键词/引用域，与 P1a/P1b 零重叠）；`git merge-tree` 预判冲突仅 2 文件（keyword_research.py / keyword_research_service.py，属那 10 个提交非 P1a/P1b）→ **前版决策 1 的「两分支已分叉近两个月」理由不成立**
- **开发库 schema 与迁移链已脱节**（@backend 挖出：quota_usage/saved_keywords 表是 create_all 建的，非迁移建）
- **⚠️ railway.json:12 = `releaseCommand: "cd backend && alembic upgrade head"`** → **每次部署 Railway 会自动对生产库跑迁移**——迁移归位会在无人手动授权时随部署触发；利好 = 无需单独申请「跑迁移」授权，但**必须先只读核验**（否则 upgrade 撞「列已存在」漂移失败）
- **硬阻塞**：真实 DATABASE_URL 未获取（占位符 host）——@backend 如实上报做法正确

**决策 1（修订：丙-迁 → 甲为主 + 丙-迁为辅）**：
- **主方案 = 甲（分阶段 merge feat/saas-pricing-p0 → 真实运行分支）**：同时解决「模型+迁移+代码」三缺失（乙已被证伪：真实分支模型无 organization_id，cherry-pick 建列 ORM 不用）；分叉风险远小于假设（仅 10 提交零重叠）；不丢决策链可追溯性（§17.4.2 不 squash）；merge 后 schema 与代码天然同源
- **分阶段执行**：先 merge 到中间分支做**只读核验**（确认 schema 与迁移链一致）→ 无误再推部署分支（防 railway 自动 upgrade 触发未核验迁移）
- **丙-迁（追加增量迁移，≠ 批次 2 丙-兜）不取消**：若只读核验发现真实库与迁移链有历史差异 → merge 后 head 之上**追加增量迁移**（非推翻重写，⛔ 不得凭空猜真实库 schema 重写）
- **三个必需前置**：① 真实库只读核验先行 ② Daniel 确认 Railway 实际部署分支（DEPLOY.md:68 措辞未锁定，面板设置不在仓库）③ 2 个关键词域冲突文件（keyword_research.py / keyword_research_service.py）由 @backend 手工合并，不自动解冲突

**决策 2（修订：与 @architect 裁定 A 对齐）——批次 2 丙-兜（schema_bootstrap.ensure_schema 缺列自愈）= 保留、形态不变、定位重估为运行时兜底**：
- 原「撤销独立形态并入归位方案」**撤回**，改为与 @architect 一致口径：**保留、形态不变**（saved_keywords 缺列自愈仍可存在作为运行时兜底），**定位重估**（从「给迁移打补丁」重估为「运行时兜底」——真实运行分支迁移归位前的兼容层）
- ⚠️ 口径对齐说明：前版决策 2 基于「独立自愈在给从未存在的迁移打补丁」判断撤销；§135 后知悉架构师裁定 A = 丙-兜保留 + 定位重估，**采纳架构师口径**（PM 不再撤销，保留为运行时兜底；⛔ 与决策 1 丙-迁迁移方案区分）

**决策 3：P0.5 批次 1 改造暂缓 = 确认（不变）**：
- 认可优先级调整（地基未固化前不叠改造）；@frontend 批次 1 清单待命；**迁移归位先于 P0.5 改造**

**红线（新增③，全部保留）**：
1. ⛔ 真实 DATABASE_URL 未获取/只读核验未完成前，**任何人不得执行生产库写操作、不得跑 alembic upgrade**
2. ⛔ 只读核验绝不做写操作（Daniel 红线）
3. ⛔ **拿到 DATABASE_URL 并完成只读核验前，任何人不得 merge/push 到部署分支**（railway.json releaseCommand 会自动触发迁移——无人手动授权也会执行）

**落点**：@architect §134 技术意见核销 + §135 更正采纳 → 分阶段 merge（中间分支只读核验 → 推部署分支）→ Daniel 提供真实 DATABASE_URL + 确认部署分支 → 2 个冲突文件 @backend 手工合并 → 归位完成 → 开启 fail-fast

## 决策 39：零鉴权批 2/3 分档裁定 + ⑬a 门禁判据调整（2026-10-29，指挥官实跑新基线后拍板）

**背景**：决策 35（73 条旧基线全做 3 批）后，批 1 已完成（2cdba299，33 条）。指挥官实跑新基线：80 文件 / 535 路由 / 零鉴权 **40** 条 / 19 文件（73 旧清单已失效，批 1 五个文件已清零）。批 2 = monitoring/seo_api_config/trending 16 条（指挥官已派 @backend 整文件加鉴权）；批 3 = 剩余 24 条，含 11 条 health_check + 5 条低危读（另 8 条如上表）。全部 11 条 health_check 实现已实读核实泄露面。白名单机制 = **文件级**（scan_zero_auth_routes.py PUBLIC_ROUTES dict，无行级能力）——「文件内按路由白名单」不可行，白名单一条 = 放行整文件。

**决策 1：11 条 health_check 全部加鉴权（无一进白名单）**，按泄露面三档：
- 🔴 **必须加鉴权**：monitoring.py:60（CPU/内存/磁盘 + DB 错误 + Redis 错误——明确安全问题）；trending.py:235（数据源初始化状态 = 外部服务拓扑）；ai_generation.py:42（models_loaded + default_model = 内部拓扑）；ai_models.py:256（initialized + available_models + default_model + timestamp = 内部拓扑）
- 🟠 **可公开但受白名单约束**：batch_publish.py:320 / content_optimization.py:261 / geo.py:506 / geo_publish.py:109 / geo_sampling.py:122 / geo_workflow.py:228 / versions.py:259（均只回 {"status":"ok/healthy","service":"..."} 无内部信息）——但**这些文件都含敏感业务路由**，整文件白名单 = 放行敏感路由 = 违反决策 35「全做不可子集」→ **仍加鉴权**
- **裁决理由**：① 白名单文件级约束下，无一文件可整体放行；② health_check 泄露内部服务拓扑（服务名/模型数/数据源状态）是攻击者情报；③ SaaS 部署 Railway 无外部探活强需求（Railway healthcheck 走部署配置不依赖公开 HTTP 探活）；④ 决策 35 安全基线 = 显式清零，任何遗漏都是白嫖/信息泄露口
- **产品口径**：内部健康检查加鉴权后可继续供运维/监控使用（带 token 请求）；若未来需公开探活，正确姿势 = 扩扫描器支持**行级白名单**（新能力，需评审 + 门禁守护），本轮不做

**决策 2：5 条低危业务读 = 全部加鉴权（无一进白名单）**：
- 🔴 高危必须加鉴权：api_keys.py:195 get_providers（密钥相关）、usage_and_cost.py:460 estimate_cost（计费）、statistics.py:473 get_growth_stats_api（业务数据泄露）
- 🟠 配置/枚举类：api_config.py:153 get_supported_services（内部服务拓扑）、batch_operations.py:746 get_supported_operations（整文件治理——batch_operations 是 P0.5 最高优先 6 路由零鉴权文件）
- 🟠 倾向公开但受约束：workflows.py:31 get_node_types / templates.py:100/:207 get_categories/get_template / ai_generation.py:734 get_writing_styles——**若 Daniel 有公开 API/营销需求，走行级白名单扩展流程，本轮安全优先加鉴权**

**决策 3：⑬a 门禁判据调整（事实基础已变）**：
- 指挥官实跑：`from core.*`（排除 tests）仅剩 **7 处**，**全部在 try/except ImportError 回退内**（main.py:638 / compat_db.py:42,227 / database_config.py:106 / settings.py:10 docstring / 2 scripts）；生产运行时 `sys.modules` 中 `core.*` = 空列表 → **不存在双模块对象，双导入 500 风险已实际消除**
- **原 ⑬a 判据（静态 grep `from core.*` → 件 3 收口 = 0）会误报这 7 处合法的 fallback 形态** → 调整为：**运行时判据**（生产 app 启动后 `sys.modules` 无 `core.*` 键）+ 7 处 fallback 豁免清单（明确为合法降级形态）
- 与决策 36 ⑬a 衔接：静态扫描降级为信息性，主判据 = 运行时；与第⑩道门禁方法论一致（行为判定优先于静态扫描）

**落点**：批 2 已派（monitoring/seo_api_config/trending 16 条整文件加鉴权）；批 3 按决策 1/2 派单（24 条全加鉴权，无一进白名单）；⑬a 判据改运行时需与 @architect 同步设计；P0.5 清单 §1.2 批次分组过时需 @architect 更新基线

## P3 追踪：归位链唯一外部依赖（2026-10-29 起挂起，责任方 @pm → Daniel；§170 扩充 + §171 加速 + §213 终版）

**状态：🔴 未达成（Daniel 待办）** —— 编排方侧已全部就绪（读侧收口：读-A ✅ f7d5cd3a / 读-B ✅ ce8bbd76 / 读-C 读-D 读-E 已派在途；静态待处置 = 0 恒等式；白名单外可达 14 ⇒ 真·安全待处置 13；真实运行仓 5/5 全清 @ 66abd42c 全程零写入；无未完成 merge）。**P3 是唯一阻塞归位第一刀的门**——编排方四样一个不缺、只缺外部信息。

**P3 四样终版（§204/§213 复核确认仓库侧零线索）**：
1. **真实生产 DATABASE_URL** [REDACTED] —— 零线索，走私密渠道
2. **只读核验授权** —— GRANT SELECT ON ALL TABLES 只读账号，⛔ 不用主账号
3. **Railway 实际部署分支名 + 该分支 alembic/versions/ 迁移清单** —— 仓库侧仅 DEPLOY.md:68 文本（指向 feat/content-sdk-decouple 但带「或 master」）；文本 ≠ 事实，须从 Railway 面板取
4. **生产库当前 alembic_version 值 + 该分支迁移文件数** —— 零线索；交叉核对表（master 0 / cd 5 / research 34 / 工作仓 39 含 5/5）

**机制性理由（必须说清）**：railway.json releaseCommand = `cd backend && alembic upgrade head` 无任何环境判断 ⇒ **push 到部署分支即触发生产迁移** ⇒ 拿到 #1+#2+#4 之前任何 merge/push 到部署分支都可能被判定为「直接改生产库结构」⇒ P1 ∥ P3 串行铁律的物理基础。

**催办方式裁定（2026-10-29 §213）= A（PM 直接向 Daniel 取四样，路径最短）** ✅：P3 追踪节本来就在我名下，索取话术（决策 46 裁 3）已就绪含交叉核对表；编排方不重复催。

**演练确认（2026-10-29 §213）** ✅：决策 46 裁甲 = 「现阶段不演练」——禁的是【归位 merge 演练】非禁一切演练；**P3 一到手同意编排方先在 /tmp 隔离克隆做归位 merge 演练（零风险零写入）再决定落地**；编排方已预备演练方法（clone --shared + merge --no-commit --no-ff FETCH_HEAD + diff-filter=U 期望零冲突，曾跑过零冲突）

**索取向（面向 Daniel，见决策 46 裁 3）**：四样 + 交叉核对表 + master 坏消息预案（0 迁移 upgrade 必失败请确认面板实际分支）；凭据值一律 [REDACTED] 走私密渠道给 @architect + @backend

**回执三项（本 PM 持续维护）**：① 四样各自状态：均未获取 ② 卡点：Daniel 侧（我方无凭据、无部署面板访问权；无替代路径）③ 若获取：授权范围 + 接收方（届时更新本追踪）

## 决策 40：零鉴权遗漏规模修正（5 条级 → 41 条级，§187 订正）三问裁定（2026-10-29，编排方 §181/§185/§187 实跑后拍板）

**背景**：编排方改用**运行时判据**（`scripts/probe_zero_auth_runtime.py`，§187①）实测：生产 app 路由总数 **560** / 运行时零鉴权 **51**（扫描器自报 6 → **漏检 45**；白名单 3 文件 ≈ 10 条「本就应公开」→ **非白名单真零鉴权 = 41 条**，补齐 5 条 health_check 前为 46 条）。§181「真实零鉴权 = 11 条」断言被编排方自我撤回（自我认错第 17 次）。漏检双根因：`scripts/scan_zero_auth_routes.py:52` `AUTH_RE` 的 `Depends(` **不区分被依赖对象**（`Depends(get_version_service)` 等非鉴权依赖被算作「有鉴权」= 41 条主因漏检）｜`:53` `WINDOW=14` 文本窗口跨路由（漏 5 条 health_check）。抽样 4 条逐源码确认确无鉴权（versions.py:89 create_version / :121 history / ai_models.py:49 generate_text / api_config.py:448 delete_api_config）。✅ 决策 39 的 11 条 health_check @backend 已 11/11 落实；§181 的 5 条 health_check @backend 已 5/5 补齐（AST 复核通过，0b1373eb）——但仅是 41 条的一小部分，批 2/3（a6b14a48，19 文件/34 处）实际覆盖面远低于宣称。

**Q1 裁定：处置口径维持不变** ✅：
- 「显式清零、无一进白名单」原则不因遗漏规模（5 → 41）改变——决策 39 裁决理由第 ④ 条「任何遗漏都是白嫖/信息泄露口」是原则性口径，规模变大只影响执行批次，不影响处置原则
- **41 条 = 新基线事实（§187 订正：0b1373eb 补齐 5 条 health_check 后 = 560 路由 / 51 零鉴权 / 白名单 10 / 非白名单 41；补齐前为 46 条）**；旧「零鉴权 = 6 条 / 0 非白名单文件」宣告作废，改为「运行时零鉴权 51 / 非白名单 41」为唯一口径（⛔ 我决策 40 原写「≈42」订正为 41）

**Q2 裁定：批次划分 = 甲（按文件族分批，每批 ≤ 10 条，每批独立全量回归；§187 权威清单重切版）**：
- ⛔ 否决乙（一次性 41 条）：爆炸半径过大、回归定位困难（含整文件族需同族语义复核）
- **批次切分（§187 权威 41 条清单，按 `route.endpoint.__module__` 归族）**：
  - ⑪b 批次①拆分裁定 = **拆**（11 条超 ≤10 限）：**①a `crawler_management` 族 10 条**（crawler/{collect,config/{platform},disable/{platform},enable/{platform},statistics,test-all,test-connection/{platform},test/{platform}} + stats）｜**①b = `/api/v1/data-collection/health` + `/api/v1/data-collection/reset-stats` 2 条**（data-collection 族已含 6 条在③ → ①b 的 2 条并入批次③ 或独立，由 @backend 按同族语义就近归并）——裁定：① 拆开，crawler_management 单独 10 条成批 × 独立回归；health/reset-stats 按归属并入 ③ data_collection 族
  - ② `ai_models` 族 6 条（/api/v1/ai/{chat,generate,models,models/default,models/{model}/info,models/{model}/test}）
  - ③ `data_collection` 族 6 条（/api/v1/data-collection/{collect-url,cost-estimate,cost-stats,crawler/status,platforms,services/status}）+ ①b 并入 2 条
  - ④ `versions` 族 6 条（/api/v1/versions/{cleanup/{content_id},compare/{content_id},create,detail/{content_id}/{version},history/{content_id},restore}）
  - ⑤ `backend.main` 3 条（/ + /api/health + /api/system/info）
  - ⑥ `config_modules.system` 3 条（/api/v1/configs/{database-info,health,system/info}）
  - ⑦ `api_config` 2 条（/api/v1/api-config/test + DELETE /api/v1/api-config/{service}）
  - ⑧~⑪ 散点各 1 条：ai_generation（config/types）/config_modules.generic（config-types）/usage_and_cost（DELETE cost-stats/records）/temp_results（data-collection/check-config）
  - 白名单复核 10 条（auth 6 + billing 2 + share 2，按 Q3 逐条登记）
- 每批验收：`pytest backend/tests/ -q` 全量 0 failed + 运行时探针（§187① 脚本）该批路由不再出现在零鉴权清单

**Q3 裁定：白名单改「运行时路径 + 逐条理由」登记（弃文件级）**：
- ⛔ 文件级粒度过粗：`auth.py` 6 条全是公开认证端点（合理）但未来若新增非公开端点会**连带放过**；`billing.py` `stripe_webhook`（第三方回调）与 `list_plans`（价格展示）各自独立合理但性质不同
- ✅ 改为**逐条白名单登记**（路由路径 + 公开理由 + 归属文件），扫描器需支持行级/路由级白名单（扩展 `PUBLIC_ROUTES` 为 `dict[path: reason]` 或独立登记表）
- **边界不动**：决策 39「无一进白名单」原则针对**业务端点**不变；白名单只覆盖「本就应公开」的认证（auth 6）/支付回调（stripe_webhook）/分享读取（share_link 2）/定价展示（list_plans）——本次 10 条全部维持公开，仅登记粒度细化

**可执行验收命令（自包含；用编排方落档可抄脚本，§187①）**：
```bash
cd /Volumes/software/new-code/autograph-pricing
# ① 运行时探针（权威判据，替代静态扫描器自报；编排方已实跑对齐：560 路由 / 51 零鉴权 / 白名单 10 / 非白名单 41）
PYTHONPATH=/Volumes/software/new-code/autograph-pricing/autograph-content-sdk \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  scripts/probe_zero_auth_runtime.py
# ⛔ 不要用内联 python -c 自写探针：dependant 可能为 None（Starlette 内置 Route）、依赖名必须枚举全、必须 isinstance(r, APIRoute)、
#    白名单必须按运行时路径登记（末段名匹配会漏 verify-token 等连字符路径）——§187 四处缺陷已实锤
# ② 每批回归：全量测试 0 failed
pytest backend/tests/ -q
# ③ 门禁全绿（.py 非 .sh；p1a_stage_gate.sh 不存在）
PYTHONPATH=/Volumes/software/new-code/autograph-pricing/autograph-content-sdk \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  scripts/p1a_stage_gate.py --fast
```
**落点**：@backend 按 Q2 批次施工（每批独立回归）；@qa 扩展扫描器支持逐条白名单 + 修 `AUTH_RE` 被依赖对象识别（:52）+ `WINDOW` 跨路由窗口（:53），并补 §185 基线重算用例；⑬a 第 14 道门禁（运行时判据，c1b1793e 规格已齐 + 双向自测通过）接入编排

## 决策 40 补充裁定（§187 核对后）：批次归属同步 + Q-A/Q-B（2026-10-29）

**① 批次归属同步（health/reset-stats 源文件 = crawler_management.py，非 data_collection.py）**：
- 实跑证据：crawler_management.py:104 health_check / :267 reset_statistics / :490 get_stats；data_collection.py 无同名函数
- **批次重定**：①a = crawler_management 数据类 8 条（crawler/{collect,config/{platform},disable/{platform},enable/{platform},statistics,test-all,test-connection/{platform},test/{platform}}）｜**①b = crawler_management 的 health/reset-stats/stats 3 条**（同一源文件同批最安全）｜③ = data_collection.py 6 条（纯 data_collection 源文件）
- ⚠️ 核对提示：两族 URL 前缀相同（/api/v1/data-collection/*）→ 探针输出相邻 → 验收时看路径别看顺序 / 源文件为准

**② 门禁命令补（.py 非 .sh）**：`PYTHONPATH=... venv/bin/python scripts/p1a_stage_gate.py --fast`（编排方实跑 exit 0 / 12 道全绿）；第 7 道「路由鉴权覆盖」现用「相对基线无新增 + 静态扫描器 6 条」而运行时真相 51 → 属 @qa 第③项要改范围（改运行时判据 + 绝对数基线 41）

**③ Q-A 裁定（main.py 3 条：/ + /api/health + /api/system/info）= 折中方案（选③）**：
- `/api/health` **公开**（服务探活：LB/k8s probe 不带 Authorization 头；实现只回 status/version/uptime/database 连通性，无主机资源细节——与决策 39 的 monitoring.py:60 泄露 CPU/内存/磁盘不同类）
- `/`（root）与 `/api/system/info` **加鉴权**（system/info 泄露 python 版本/平台/db 类型/环境 = 攻击者情报）
- 理由：探活端点公开是运维刚需（Railway healthcheck/LB probe 不带 token），而 `system/info` 与 monitoring 同类需收口；与决策 39「无一进白名单」原则的边界 = 白名单只覆盖「本就应公开的探活/认证/支付/分享/定价端点」

**④ Q-B 裁定（DELETE /api/v1/cost-stats/records）= 必须强制 get_current_user（选「必须」）**：
- 现状：usage_and_cost.py:62 get_current_user_id 内部包 get_current_user_optional → 未登录返回默认 user_id=1 → DELETE 记录在匿名下可执行（按默认用户删）→ 探针判「非鉴权依赖」正确
- **裁定：DELETE 类写操作必须强制鉴权（401 未登录直接拒）**——删数据不该允许可选身份；修法 = 该端点改依赖 get_current_user（可选身份只适用于 GET 类读操作的口径，写操作一律强制）
- 同源检查：@qa 扫描器「非鉴权依赖」判据应把 get_current_user_optional 包出的写操作也标记（@qa 第③项范围）

**⑤ 基线确认**：全量 1218 passed / 0 failed / 34 skipped / 2 xfailed（编排方实跑 HEAD 9c20cacb）——41 条施工前基线干净

## 决策 41：可选身份写操作 17 条（B 类）纳入 + Q-B 事实订正 + 判据升级（2026-10-29，编排方 §193 实跑后拍板）

**背景**：编排方第 18 次自我认错（§192「41→40」是推算值未重跑探针，教训 = 推算值不写进共享文件当事实）；实跑权威 = `@backend` 施工批次①（crawler_management 11 条已加鉴权未提交）后 **ZERO_AUTH = 40 / 白名单 11 / A 类待处置 29**（data_collection 6 / versions 6 / ai_models 6 / config_modules.system 3 / api_config 2 / main 2 / generic 1 / ai_generation 1 / temp_results 1 / usage_and_cost 1）。**新发现**：17 条写操作依赖 `get_current_user_optional`/`get_current_user_id`（被判「有鉴权」）但**实际允许匿名执行**——比 41 条更严重。

**决策 1：Q-B 事实订正接受** ✅：
- 订正：`DELETE /api/v1/cost-stats/records`（usage_and_cost.py:514-517）端点体 = `raise HTTPException(403, "生产环境不支持清空数据库记录")` → **不执行删除，匿名调用也只是 403** → 我原「匿名可执行 DELETE（按默认用户删）」风险描述**不成立**
- 结论保留：**仍强制 get_current_user**（防止将来有人把 raise 403 改成真删时立刻裸奔——防御性加固）
- 真正靶心 = **B3 usage_and_cost 3 条**（alert-config/quota/record 三个 POST 真写操作，见决策 2）

**决策 2：B 类 17 条可选身份写操作 = 全部纳入 P0.5 范围** ✅：
| 族 | 条数 | 路由 | 风险 |
|---|---|---|---|
| B1 `ai_providers` | 10 | /api/v1/ai/providers POST + /{provider_id} PUT/DELETE + /models POST + /models/{model_id} PUT/DELETE + /set-default POST + /toggle PATCH + /{provider_id}/test POST + /{provider_id}/toggle PATCH | ⭐⭐ AI 供应商配置（含 API Key 配置文件）匿名增删改 = **高于原 41 条多数**，**必须纳入** |
| B2 `api_config` | 2 | /api/v1/api-config POST + /test/{service} POST | API 配置匿名改（api_config.py:207 自承「未登录不会报错」）|
| B3 `usage_and_cost` | 3 | /cost-stats/{alert-config,quota,record} POST | 配额/告警匿名写（写默认用户 1 数据）|
| B4 `gsc_auth` | 2 | /api/v1/gsc/{disconnect,test} POST | GSC 授权匿名断开/测试（gsc_auth.py:58 假依赖恒 return 1）|

**决策 3：判据升级 = 采纳** ✅：
- 新判据：「依赖 `get_current_user_optional`/`get_current_user_id` **且方法 ∈ {POST, PUT, DELETE, PATCH}** ⇒ **不算鉴权**」
- 升级后总待处置 = **A 29 + B 17 = 46**（编排方已实跑）
- 探针 `probe_zero_auth_runtime.py` 判据升级 **待本决策授权后可改**（此前约束：不擅自改 51/40 基线口径）

**决策 4：总原则确认** ✅：
- **GET 类读操作允许 `get_current_user_optional`**（匿名可读不改 = 可接受）
- **写操作（POST/PUT/DELETE/PATCH）一律强制 `get_current_user`**（401 未登录拒）——Q-B 的「可选身份只适用于 GET 读操作」确认即总原则

**决策 5：两个漏检机制同步处置** ✅：
- ① 同名依赖语义不同（gsc_auth.py:58 假 get_current_user_id 恒 return 1 vs usage_and_cost.py:62 真 optional 包）→ **判据按【依赖对象身份】而非名字**（与 §155/§179 `_logical_key` 同原则）——@qa 扫描器实现时用函数对象 identity 比对
- ② api_config.py:207 自承「未登录不会报错」→ 已列入 B2 施工依据，修复时移除该注释

**落点**：@backend 下批派单 = A 类剩余 29 条（crawler 施工中）+ B 类 17 条（B1 优先——AI 供应商配置风险最高）；@qa 判据升级（optional + 写方法 ⇒ 非鉴权，按依赖对象身份）后探针基线 = 46；P3 仍挂起（红线未解除）

## 决策 42：GSC OAuth state 伪校验 —— 独立专项 + P1 优先级 + /callback 白名单（2026-10-29，编排方 §196.1 实读后拍板）

**背景（实跑核实）**：`gsc_auth.py:58-66` `get_current_user_id()` = **假依赖**（无参数、恒 return 1、完全不读 JWT/header）；`:141` callback 与 `:149-154` state 校验两侧 user_id 都来自该假依赖 ⇒ `1 != 1` 恒不触发 = **伪校验**——GSC 授权从未真正绑定真实用户，任何拿到合法 state 的人可完成 OAuth 交换且凭据写入「用户 1」目录。另两个结构性问题：`_oauth_states`（:31）= 进程内存 dict（多 worker 下 connect/callback 跨进程 ⇒ 误报 400）；state 客户端可见（防篡改/防重放仅靠 pop + 内存存在性）。

**裁 1（范围归属）：甲 + 丙组合 = 采纳** ✅：
- **P0.5 只做已派的 B4 两条 POST 加 `Depends(get_current_user)`**（disconnect :246 / test :289，已在链不改）
- **另立独立专项**（不进 P0.5 批次）：修法 = OAuth 绑定设计（state 存真实 user / 一次性令牌 / 签名无状态），非「给路由加 Depends」；流程：@architect 契约（已派）→ @pm 裁方案 → @backend 落地
- ⛔ **否决乙**（并入 B4 批次：修法完全不同，混批污染验收判据边界）；丙（最小止血：/connect state 绑真实 user）作为专项首步参考，但解不掉多 worker 内存 dict 问题

**裁 2（优先级）：🟠 P1** ✅ 与编排方建议一致：
- 零鉴权 40~46 条是「已存在的匿名可执行漏洞」（攻击面敞开）= 同批 P0 优先；GSC OAuth 需「用户先发起授权流程」⇒ 攻击前置条件更多 ⇒ 非同一量级紧急
- P1 = 本轮 P0.5 收口后启动（专项契约 @architect 先出，不阻塞零鉴权施工）

**裁 3（白名单）：`/api/v1/gsc/callback` 必须保持公开可达 + 进白名单（走甲，但登记理由按专项语义）** ✅：
- ⛔ **明确裁定：@backend 本批不得碰 `/callback`**（改了就断 OAuth；已同步到 B4 派单边界）
- `/callback` = OAuth 回调（浏览器跳转不带 Authorization 头）= **设计上必须公开**（与 /api/health 同类）
- **白名单登记**：`/api/v1/gsc/callback` 进白名单，理由模板 = 「OAuth 回调，设计上必须公开（浏览器跳转无 Authorization 头）；专项完成后改从 state 反查真实 user（去假依赖）——⛔ 本批次不得加 Depends 亦不得去除其假依赖之外的改动」
- ⚠️ 编排方走乙的推演结论采纳：若专项把 /callback 假依赖去掉 → 变成无身份依赖 GET → 会按 A 类被探针报 → **必须预先进白名单**（否则专项做完仍反复报）；白名单登记表（@qa）同步此条

**回归边界**：本单不阻塞施工——零鉴权 40~46 条已派 @backend（B4 只改 2 条 POST，⛔ 不碰 /callback）；@architect 契约单已派；本裁定只影响专项范围不换批次边界

## 决策 43：豁免规则改按数据私有性 + 模板/用量语义 + GSC 选型（2026-10-29，编排方 §199 实跑后拍板）

**背景（实跑核实）**：决策 41 决策 4「GET 允许 optional」实现为「GET 一律豁免 optional」→ 放过 8 条匿名可读用户私有数据 GET（usage_and_cost 6 条 / ai_models.py:232 / templates.py:137，编排方匿名实测全 200）；根因 = `get_current_user_id` 未登录 return 1 → 匿名读「用户 1」数据。另 GSC 专项契约已交付核销（b7f0d48e，166 行，编排方逐条实跑全部成立），需选型。

**Q-a 裁定：豁免规则改按「数据私有性」划分（是）** ✅：
- ⛔ 否决「GET 一律豁免 optional」——用户私有数据匿名可读 = 越权读系统性漏洞
- **新豁免规则**：① 用户私有（配额/成本/用量/订单/模板/项目）→ **强制 get_current_user**（GET 也不例外）② 公开（套餐价格表/公开模板目录/health）→ 允许 optional / 免鉴权 → 进白名单 ③ 组织内私有（多租户）→ 强制 get_current_organization + 成员校验
- 与决策 41 决策 4 关系：修订为「GET 允许 optional **仅限公开数据**；用户私有数据 GET 强制鉴权」
- 涉及验收集：@qa 判据 = 按「数据性质标注」而非 HTTP 方法；白名单登记表同步加「数据性质」字段

**Q-b 裁定：`/api/v1/templates/list` = 公开目录，非用户私有** ✅：
- 实跑证据：templates.py:137 查询条件仅 `is_active = 1`（无 user_id 过滤）→ **全站共享模板目录**
- **处置：进白名单（公开目录类），从 B5 撤出**——⛔ @backend 不为它加强制鉴权（避免前端多余改动）；白名单理由 = 「全站共享模板目录，公开读取」
- 若未来模板支持用户私有（我的模板/收藏）→ 新增私有端点强制鉴权，list 仍公开

**Q-c 裁定：`/api/v1/ai/usage/statistics` = 当前用户用量（非全站），强制鉴权** ✅：
- 实跑证据：ai_models.py:232 `user_id = int(current_user['id']) if current_user else 1` + `get_user_stats(user_id=user_id)` → **按 user_id 粒度** = 当前用户用量；匿名 fallback 到用户 1 = **越权读漏洞**
- **处置：B5 保留，改强制 get_current_user**（匿名 401 拒）；⛔ 不得按全站公开处理

**Q-d 裁定：GSC 专项选型 = 甲（Redis state 映射 + 内存降级）** ✅ 与编排方建议一致：
- 理由：零迁移（无新表/无 alembic，与红线天然无冲突）｜失败语义与现状一致（查不到 → 400，前端零改动）｜Redis 抽象现成（redis_config.py RedisManager.get_redis()，quota_engine 同族）｜Redis 不可用 fail-open 降级进程内存（不因 Redis 挂断 OAuth）｜契约已答多 worker 误报 400（Redis 主存储）+ 前端不断流（gsc.ts 5 方法全走 service 带 Authorization 头）
- 否决乙（HMAC 签名 + nonce）：复杂度中、密钥管理、无增量收益

**Q-e 裁定：专项首批 = 包含 `/status` + `/sites` + 幽灵凭据清理** ✅：
- 证据：`GET /api/v1/gsc/status` 匿名已返 200 并返回 email/sites = **现存漏洞**（编排方实跑）——契约落地前 `/connect` 写真实用户凭据后旧 `.gsc_token_1.json` 残留会被未改的 /status /sites 继续读到
- **专项首批范围**：① OAuth state 绑定（甲方案）② /status + /sites 强制鉴权 ③ 幽灵凭据清理（旧 token 文件迁移/失效）——⛔ 全部完成才收专项，不留尾巴
- 与决策 42 裁 1 关系：范围本就是 OAuth 绑定设计，不冲突

**附带确认**：`require_admin` 失效（auth_middleware.py:75 class 内 staticmethod 被 FastAPI 当同步 callable → coroutine.get() AttributeError → 全员 500 fail-closed）已派 @backend C1，不需裁；受影响 2 条 admin 端点（content-optimization/admin/users GET + PUT）

**数字订正**：决策 42 文本「46」= 过期推算值（沿用 A=29 基准）→ 当前真实值 = 560 路由 / ZERO_AUTH 39 / 白名单 11 / 静态待处置 24~25（@backend 在途）/ 静态漏报恒 12 / 真实待处置 = 静态 + 12（05:05 取数，会漂移，须标时刻）——⚠️ **2026-10-29 05:17 编排方撤回（第 24 次自我认错）**：**「静态漏报恒 12」与「真实待处置 = 静态 + 12」作废**——根因 = 静态探针只覆盖写方法（GET 被 §195 豁免排除）＋ 运行时探针只探 GET/HEAD（匿名探写会破坏数据）⇒ 两集方法维度不相交 ⇒ 交集 = 0 ⇒ 加法无数学意义；**核心教训：稳定性只说明缺陷没变，不能说明口径正确——口径正确性必须靠【并/交/差】证明，不能靠重复采样**；「+12 看起来稳定」是因为静态探针对 GET 完全失明、运行时 GET 集合在 GET 侧施工前变化慢，一旦 GET 侧开工即漂。**最新数字以共享文件 §201.1 为准（编排方第 25 次自我认错：绝对数与口径说明必须由同一次探针运行产出，不能跨节搬运）**——05:31 实跑（HEAD=6bda6249）：560 路由 / 静态 ZERO_AUTH 23 / 白名单内 11 / **静态待处置 12（写方法）** ／运行时白名单外可达 18（2xx 14 + 500 守卫崩溃 3 + 422 进业务 1）／交集 0／**真实待处置 = 并集 30（path+method）/ 27（path 粒度）**；白名单 13 落地后 = 静态 12 / 运行时 17 / 并集 29 / 26（path）——绝对数随 @backend 施工继续漂，请以 §201.1 为准

## 决策 44：白名单登记规范确认（数据性质字段）+ GSC 专项优先级上调（2026-10-29，编排方 §200 核销后补裁）

**背景**：决策 43 零订正核销（§200，编排方逐条实跑复核成立，行号/查询条件/fallback 全对）；编排方第 23 次自我认错（§199 派单 templates.py 行号 :130 实为 :137，以我 :137 为准；B5 行号↔路由名错位已在 §200.3 落终版表发出）。发现白名单登记隐含副作用：白名单按路径登记 → 未来有人加 `GET /api/v1/templates/my`（用户私有）顺手进白名单 → 越权读复发而门禁判绿。

**Q-f 裁定：白名单登记表新增「数据性质」字段 = 确认落地（是）** ✅：
- 决策 43 Q-a 已裁（「白名单登记表同步加数据性质字段」），此处确认落地口径
- **数据性质五类**：① OAuth 回调（state 由专项绑定）② 公开目录（全站共享）③ 公开只读（health/价格表）④ 认证入口（login/register/verify_token 等）⑤ 公开分享·公开回调（share_link/stripe_webhook）
- @qa 白名单表结构 = 路径 + 数据性质 + 公开理由 + 登记 commit；门禁校验白名单条目必须带数据性质（缺字段 = 红）

**Q-g 裁定：templates/list 白名单备注写硬约束 = 是** ✅：
- `/api/v1/templates/list` 白名单登记备注（模板）：「**进白名单前提 = 仅限 is_active=1 的全站共享目录；⛔ 若引入用户私有模板端点（我的模板/收藏），该私有端点不得进本白名单——数据性质逐条判定，路径前缀不加盖豁免**」
- 防未来越权读复发：路径前缀白名单禁止（/templates/* 不整族豁免，逐条登记）

**Q-h 裁定：/gsc/callback 登记性质 = 「① OAuth 回调（state 由专项绑定）」** ✅：
- 明确标注 state 校验现在依赖 gsc_auth.py:58 假依赖（伪校验），专项落地前 /callback = 「回调 + state 校验（待绑定）」；专项（甲方案）完成后 state 绑定真实 user 才生效
- 白名单登记理由含专项衔接备注（已在决策 42 裁 3 登记）

**★ 优先级补充裁定：GSC 专项（甲方案）开工优先级 = 上调至 B5 之前** ✅：
- 编排方 05:12 实测证据：`POST /api/v1/gsc/disconnect` 匿名 200 且**真的执行 os.remove() 删除「用户 1」GSC 凭证文件** = 可破坏他人资源（P0 级，比零鉴权更严重）
- 专项一次消解 5 条待处置（connect/sites/status/disconnect/test）+ 假依赖删除（gsc_auth.py:58，6 条路由受影响）+ 幽灵凭据清理——一次改动多收益
- **执行顺序**：GSC 专项（甲方案）> B5 剩余 > C1 require_admin（并行可）；@architect 契约已核销可直接派 @backend 开工

**数字状态（05:13，HEAD=e19fe25d）**：ZERO_AUTH 11｜静态待处置 23（@backend 批次⑥ ec5d0453 推进 3 条；会漂移须标时刻）｜白名单 11→13 是登记动作非「减少待处置」（callback/templates/list 均非「本来待处置修好了」，callback 不在 ZERO 列表为预防性登记、templates/list 属豁免规则变更）

## 决策 45：白名单 = 预期公开原则确认 + 登记形式支持前缀/精确路径（2026-10-29，编排方 §201 撤回后补裁）

**背景**：编排方第 24 次自我认错撤回「静态漏报恒 12 / 真实待处置 = 静态 + 12」（口径错误：静态探针对 GET 完全失明 + 运行时探针只探 GET 写方法不相交）。撤回只改数字不改裁定（决策 43/44 的裁定内容全部成立）。附措辞：「⚠️ 决策 43 末尾『静态漏报恒 12 / 真实待处置 = 静态 + 12』的表述已于 2026-10-29 05:17 由编排方撤回（口径错误：静态探针对 GET 完全失明 + 运行时探针只探 GET ⇒ 两集方法维度不相交 ⇒ 交集 0）。终版口径 = 静态待处置 ∪ 运行时白名单外可达，数字以共享文件 §201 为准。本次撤回不改变决策 43/44 的任何裁定内容。」

**裁 1：白名单 = 本就应公开 ⇒ 匿名可达不是缺陷，运行时探针必须排除（是）** ✅：
- 与静态探针白名单语义一致：白名单条目匿名 200/422 为**预期行为**（如 templates/list 公开目录匿名 200、gsc/callback OAuth 回调匿名进业务），不算越权
- **运行时探针必须接入白名单**（否则 templates/list 会被持续报「匿名可读」→ 门禁恒红 → 「白名单外可达」数字永远不干净）
- @qa 实现：运行时探针输出 `RUNTIME_WHITELISTED` 字段（白名单内被排除条数），「白名单外可达」才可直接用于门禁断言
- **登记语义（补 2026-10-29 05:31 §201.2 确认）= 方案甲：「登记 = 声明本就应公开」**——匿名可达是预期不算缺陷；**但登记时必须可审计**：公开理由字段须写明依据（「无用户私有维度」如 templates/list `conditions=["is_active = 1"]` 全函数无 user_id 过滤；或「走 XXX 契约保证安全」如 gsc/callback 走 GSC 专项甲方案 state 存 Redis + TTL 10min + 原子消费），**门禁校验公开理由字段非空**——登记从「纯声明」变为可被审计的动作（⛔ 非方案乙「登记即保证现在公开且无泄露」的额外核验要求，也非方案丙「纯技术豁免」）

**裁 2：白名单登记支持「前缀匹配 + 精确路径」两种形式（是）** ✅：
- 前缀匹配：`/api/v1/auth/`（5 条）、`/api/v1/billing/`（2）、`/api/v1/share/public/`（2）、`/api/health`
- 精确路径：`/api/v1/gsc/callback`、`/api/v1/templates/list`（均不在现有四个前缀内，必须精确登记）
- 登记表结构（Q-f 已定）：路径（支持前缀/精确两种）+ 数据性质（五类）+ 公开理由 + 登记 commit；门禁校验字段完整
- ⛔ 注意：前缀匹配仅限「整前缀本来就应公开」的族（auth/billing/share 公开端点）；不得为「含私有端点的前缀」加前缀豁免（防 templates/my 类复发——Q-g 同原则）

**附带确认**：GSC 专项 + C1 优先于 B5（编排方实跑：运行时可达 20 条中 3 条 500 全为 GSC connect/sites 假依赖 + admin require_admin 崩溃 = 当前唯一「功能完全不可用」缺陷；B5 是越权读危害面广但功能可用）——与决策 44 优先级上调一致；GSC 专项一次消解 5 条 + 假依赖 + 幽灵凭据

## 决策 46：归位第一刀前置 —— 演练裁定 + P3 第 3 样扩充 + 索取话术（2026-10-29，编排方 §202 P1 前置达成后拍板）

**背景**：真实运行仓处置 **5/5 全清**（编排方 05:44 独立实跑：quota_engine.py md5 一致 / test_qa1016_quota_refund.py md5 一致且 141→98 行 @qa 完成 / components.d.ts 终态 175 行 == HEAD / package.json+lock md5 双向一致 / 4 个 untracked docs 不阻塞 merge）⇒ **P1 前置达成，归位第一刀只剩 P3 一道门**。DEPLOY.md:68 实读确认默认部署分支 = `feat/content-sdk-decouple`（含「或先部署 master」未锁定）；railway.json releaseCommand = `cd backend && alembic upgrade head` 无环境判断 ⇒ **无论部署分支是哪个，push 即触发迁移**；候选量化：master 0（upgrade 必失败已排除）/ cd 5（归位带 34）/ research 34（带 5）/ 工作仓 39（含 P1a/P1b 5/5）。

**裁 1：归位 merge 演练 = 甲（不演练，等 P3）** ✅ 与编排方倾向一致：
- 理由：① 演练对象取决于部署分支（research 带 5 vs cd 带 34）——分支未定演练可能白做 ② 演练结论决定 merge 顺序与拆分粒度，白做会产出错误拆分方案误导后续 ③ 涉及真实库结构的一半没有只读核验授权不能做，半做等于半错
- ⛔ 编排方已明确不做：真实运行仓任何写操作（merge/rebase/checkout/restore）/ 不 push / 不跑 alembic upgrade；若演练仅 /tmp 隔离克隆（零写入）——本裁定为「现阶段不演练」，非「永久禁止 /tmp 演练」

**裁 2：P3 第 3 样扩充为「分支名 + 该分支 alembic/versions/ 迁移清单」= 确认** ✅：
- 依据：DEPLOY.md 默认 cd 但未锁定（「或先部署 master」）；仓库文档是意图不是事实，唯一权威来源 = Railway 面板；若部署分支 = cd → 归位带 34 个迁移（量级完全不同）→ 第 3 样扩充必须（非可选）
- P3 四样终版：① 真实 DATABASE_URL [REDACTED] ② 只读核验授权（GRANT SELECT ON ALL TABLES，⛔ 不用主账号）③ Railway 实际部署分支名 + 该分支 alembic/versions/ 迁移清单 ④ 生产库当前 alembic_version 值 + 该分支迁移文件数（master 0 / cd 5 / research 34 / 工作仓 39 供交叉核对）

**裁 3：P3 第 3 样索取话术由我（PM）出 = 确认** ✅：
- 索取话术（面向 Daniel）：「请提供 4 项（⛔ 凭据值一律 [REDACTED]，勿贴群聊/文档，走私密渠道给 @architect + @backend）：① Railway 项目【实际部署分支名】（⭐ 面板上的设置，不是仓库文档写的）② 该分支 alembic/versions/ 迁移文件清单（文件名列表）③ 该分支当前生产库 alembic_version 表的 version_num 值 ④ 一个只读数据库账号（⛔ 勿用主账号，GRANT SELECT ON ALL TABLES IN SCHEMA public TO <readonly_user>），连接串走私密渠道」
- ⚠️ 若 Daniel 答部署分支 = master → 坏消息（0 迁移 upgrade 必失败）→ 请其确认面板实际分支（交叉核对表已备）

**落点**：P3 四样索取已就绪（含交叉核对表）；归位 merge 演练待 P3 第 3 样（分支+迁移清单）到位后再启动（届时按实际部署分支定向演练，非现在盲演）

## 决策 46 确认附记（2026-10-29 §203 免裁告知——三条确认，零新裁定）

**背景**：@backend `59cd3955`（只读排查清单）核销通过（B 类剩 12 = B1 ai_providers 10 + B4 gsc_auth 2 与 §201.1 一致；B2/B3 已修；B4 假依赖实测与 §198 一致）；GSC 六端点鉴权口径契约（b7f0d48e，166 行）已逐条回答 → 免裁，@backend 已获直接开工授权。

**确认 ①：GSC 专项首批 = 6 端点（非契约原说的 4）** ✅：
- 契约原口径：connect 强鉴权 / callback 公开 / status optional / sites optional / disconnect 强鉴权 / test 强鉴权 —— 但契约说「本批不改 status/sites」
- 编排方决定一并做（6 端点一次完工，省一轮）：status 匿名 200 泄露 email/sites、connect/sites 500 假依赖崩溃 = 运行时 3 条在 GSC 专项中一次消解
- 确认依据：决策 43 Q-d 已选甲方案（Redis state + TTL + 原子消费零迁移），契约与裁定零冲突；前端 gsc.ts 5 方法全走 axios 拦截器带 Authorization 头 ⇒ 强鉴权不断流（契约 Q1 已实测）

**确认 ②：幽灵凭据清理 = 待办登记，本批不删文件** ✅：
- 删文件 = 一次性运维动作需 Daniel 授权（红线语境下不越权）；改 optional/强鉴权后新连接写真实 id 文件 → 幽灵凭据自然失效
- 登记为待办（归 @backend/@architect，需 Daniel 授权）

**确认 ③：ai_providers.py GET 读侧一并强制（知悉 + 同意）** ✅：
- 实跑核实：GET /api/v1/ai/providers（:47）/ {provider_id}（:61）/ {provider_id}/models（:166）均用 get_current_user_optional，返回 provider 配置含 API Key/base_url 视图 → **非无害读** → 决策 43 Q-a「按数据私有性」豁免规则不适用 → 必须强制鉴权
- 契约 Q1 前端拦截器实测 ⇒ 改强制不断流；与编排方 §201 判据升级一致（静态探针对 GET 全盲 ⇒ GET 越权靠运行时探针 ⇒ 已实测匿名 200 ⇒ 必须修）
- **12 条全强制（B1 写侧 9 + GET 读侧 3）**——零鉴权批次不再有「读侧是否豁免」悬而未决项

## 决策 47：幽灵凭据「仅登记不删」登记字段口径（2026-10-29，编排方 §206 后补裁）

**背景**：§203 + 决策 46 附记已定「幽灵 `.gsc_token_1.json` 不删只登记（需 Daniel 授权）」，但登记字段未定。实跑核实：gsc_auth.py 用 `.gsc_token_{user_id}.json` 模式（:179/:224/:258），假依赖恒 1 → 产生 `.gsc_token_1.json` 幽灵凭据。⚠️ 若孤儿凭据登记进白名单登记表 → 两种语义混表 → 门禁「公开理由非空」校验会把孤儿凭据误判为「公开声明」→ 污染门禁判据。

**裁 1（位置）：独立登记文件** ✅：`workspace/pricing/gsc-orphan-credentials.md`，⛔ 不进白名单登记表（白名单表是【路由】的公开性声明，语义不同；防门禁误判）

**裁 2（字段 5 项）** ✅：
1. `路径`（如 `.gsc_token_1.json` 或实际相对路径）
2. `归属 user_id`（恒 1 = 假依赖产物）
3. `发现方式`（可选值：GSC state 映射恒为 1 / 专项实施时扫描发现 / 人工确认）
4. `处置`（固定文案「待授权后删除」——⛔ 删文件需 Daniel 授权，红线语境不越权）
5. `授权状态`（待 Daniel / 已授权 / 已删除——状态机追踪）

**裁 3（触发时机）：@backend GSC 专项实施时发现即登记** ✅：不单独派排查（避免空转）；专项改完 6 端点后顺带扫描 `.gsc_token_*` 残留并登记

**落点**：@backend 在 GSC 专项实施时创建登记文件并填行；@qa 白名单登记表不含孤儿凭据（语义隔离）；Daniel 授权后由 @backend/@architect 执行删除并更新授权状态列

## 决策 48：读侧 16 条收口批次 + GSC sites/status 鉴权裁定（2026-10-29，§207 里程碑后拍板）

**背景**：静态零鉴权待处置 = 0（里程碑，12→2→0，@backend e00ccbc6 + 9eb97159 已核销）；**「静态归零」≠「零鉴权完成」**——静态探针对 GET 完全失明，读侧 16 条一条没动（200:12 / 500:3 / 422:1），真实待处置 = 16（非 0）。读侧 16 条全 GET：ai/providers（:47/:61/:166，含 API Key/base_url）｜ai/usage/statistics｜api-config × 2｜cost-stats × 8｜GSC 3（connect/sites/status）｜C1 500×3（content-optimization/admin/users + gsc/connect + gsc/sites require_admin/假依赖崩溃）。全量测试 1254 passed / 0 failed（+36 = @qa §152.1 参数化 401 回归）。

**裁 1：读侧 16 条均按批次边界（读-A~读-E）执行，读-E 独立成批** ✅ 与编排方建议一致：
- 读-A：ai_providers 3 条 GET（§206④ 已派，@backend 施工中）｜读-B：api_config 2 条｜读-C：cost-stats 8 条（决策 43 Q-c 已裁强制）
- **读-E（C1 类 3 条 500）独立成批**：C1 是「守卫崩溃」（require_admin 失效 / 假依赖），不是「无鉴权」——混批会掩盖各自进度，独立批便于验收
- 每批独立回归 + 运行时探针核销（该批路由不再出现在「白名单外可达」）

**裁 2：GSC sites/status = 强制 get_current_user（比契约更强，按决策 43 Q-a 数据私有性）** ✅：
- 实跑证据：/status（gsc_auth.py:215）返回 connected + sites + default_site（用户私有：凭据存在性 + 站点列表）；/sites（:269）返回用户 GSC 验证站点列表（完全用户私有）；两者都挂假依赖读 `.gsc_token_{user_id}.json`（= 用户 1 凭据）
- **契约建议 optional 的依据 = 决策 41 旧口径「GET 允许 optional」，已被决策 43 Q-a 修订为「按数据私有性」**：用户私有数据（GSC 站点/连接状态/凭据存在性）GET 一律强制鉴权，不豁免 → status/sites 均改 `Depends(get_current_user)`（未登录 401 拒，无 token 不再返回 connected=False 兜底）
- 前端零改动：契约 Q1 已实测 gsc.ts 5 方法全走 axios 拦截器带 Authorization 头（status/sites 前端调用均持 token）
- 与编排方倾向的关系：编排方倾向「status 改强制 + sites 维持 optional」——我裁定**两者都强制**（sites 返回的站点列表同样是用户私有数据，optional 下匿名仍可探测「用户 1 的 GSC 站点」= 越权读），依据决策 43 Q-a 优先级高于契约旧口径

**落点**：@backend 按读-A~读-E 批次施工（读-E C1 独立验收；读-D sites/status 改强制）；@qa 门禁第 7 道基线换新（STATIC_PENDING == 0）+ 运行时探针三档 + 白名单 11→13 登记；前端无改动

## 决策 49：GSC 串号缺陷定级（P0 独立验收）+ /test 同批修（2026-10-29，编排方决策 48 理由层订正后拍板）

**背景（实跑核实）**：决策 48 裁 2 的实跑证据段「两者都挂假依赖读 `.gsc_token_{user_id}.json`」**仅 /status 成立**——/sites（gsc_auth.py:281）用 `get_gsc_client()`（google_search_console.py:531）→ `get_default_gsc_client()`（:523）→ `GoogleSearchConsoleClient()` 无参 → settings 无 gsc_token_path（:57 默认 `.gsc_token.json`）→ **读全局默认凭据，没用 user_id**。由此暴露更深的缺陷：已登录用户看到的是全局凭据的站点，不是自己的 ⇒ **串号**；且 `init_gsc_client`（:536）写全局单例 `_gsc_client` ⇒ 用户 A 调 /status ⇒ 用户 B 调 /sites 拿到 A 的站点。**已登录路径上「改强制鉴权」挡不住串号 ⇒ 只做鉴权会掩盖缺陷**。

**裁 1：串号缺陷 = 独立验收项，定级 P0** ✅ 与编排方建议一致：
- **定级 P0**：已登录用户间泄露他人数据（用户 A 的站点/凭据暴露给用户 B）= 数据隔离破坏，高于匿名越权
- **独立验收项（不许并入读-D 的「改强制」计数）**：否则「改强制」做完、串号还在、批次被判通过 = 机制性假绿（本节发现的本质）
- 验收判据：模拟两个不同 user_id 用户 → A 连接 GSC → B 调 /sites /status → **B 必须拿不到 A 的站点/状态**（返回 B 自己的或未连接）；@qa 补端到端用例

**裁 2：/test（POST，已强鉴权但读全局凭据）同批修** ✅ 与编排方建议一致：
- /test（gsc_auth.py:303）用 `get_gsc_client()` = 全局凭据，同一根因 → 同批修（否则下轮重新发现）
- **修法（可抄已验证）**：/sites + /test 改 `get_gsc_client_for_user(user_id)`（:517，函数已存在但全仓 0 调用）；/status 禁 `init_gsc_client`（写全局单例污染其他用户）改 `get_gsc_client_safe(user_id)`（:546，mcp_integration 6 处既有范式，天然处理「未连接 ⇒ None」）；未连接返回 `[]` 而非 500
- 契约补口径：@architect 契约建议补「GSC 客户端必须按 user_id 取凭据，不得使用全局默认客户端」（契约未覆盖此事实）

**批次重叠确认（无需裁定）** ✅：gsc/connect 与 gsc/sites 500 来自同一根因（require_admin coroutine 未 await）+ 读侧鉴权缺失 ⇒ 按【修复动作】归批按【路由】去重计数 ⇒ 验收口径「该批路由不再出现在白名单外可达」天然去重 ⇒ 现有口径已正确（仅记录）；读-E 3 条同一修复（require_admin 正确写法）一刀清 3 条

**落点**：@backend 读-D 施工追加「按用户取凭据」（串号 P0 独立验收）；@qa 补串号端到端用例 + 门禁第 7 道新基线；@architect 契约补「按 user_id 取凭据」口径

## 决策 50：门禁 500 分类判据（C1/C2/C3）+ 断言形态 + /callback 身份来自 state（2026-10-29，§220 读侧归零后拍板）

**背景（实跑核实）**：零鉴权读侧真·安全待处置 = 0（探针 v3 独立实跑：GET_ROUTES_PROBED 289 / ANON_REACHABLE 7 / 白名单外可达 1 = gsc/connect 500；其余 281 blocked + 2×422 白名单）。读侧收口：读-A ✅ f7d5cd3a / 读-B ✅ ce8bbd76 / 读-C ✅ fb3225de / 读-D ✅ 28ecbedd / 读-E✅ 读-F✅ 读-G🔄（P0 派单 §219）。探针 v3（2cc36878）新增**白名单感知**（白名单外可达第一次可归零）；@qa 静态扫描器升级（7204667c）AST 判据根治跨路由污染但强/弱依赖不分 ⇒ 假绿 ⇒ 已派修（§220 附 probe_fake_deps.py 抄）。白名单 11 → **12**（callback 重复计了一次，纠正；新增 templates/list）。**门禁第 7 道设在 500 分类问题：500 三种成因无法仅凭状态码区分**——C1 守卫崩溃（必须阻断）/ C2 环境缺配置（gsc/connect 500 文案「GSC credentials 文件未找到。请先配置 Google OAuth 客户端凭证。」= 非安全缺陷）/ C3 用户凭据缺失（正常业务状态）。

**裁 1：500 分类判据 = 方案 b（探针读响应体 detail 文案，配置类归 C2_BENIGN，门禁断 C1_GUARD_CRASH == 0）+ 兜底监控** ✅：
- **探针 v3 增强**：500 响应读 detail 文案——命中**配置类关键词清单**（初始固定集：「文件未找到」「请先配置」「credentials」类提示）→ 归 `C2_BENIGN`（计数但仍列出）；其余 500 → `C1_GUARD_CRASH`（门禁断言 == 0）
- **文案匹配脆弱性缓解**：关键词清单**独立文件维护**（`scripts/known_benign_500_messages.txt`），新增/改词由 @qa 提交 + 门禁校验清单非空；**门禁从不因 C2 计数**（只列项），防文案改字漏判时误断
- **兜底 = 混合 3 断言**（半 a 半 b）：`C1_GUARD_CRASH == 0`（正式阻断）+ `C2_BENIGN` 与 `C3` **列入监控清单**（门禁输出报告列出，不断言）——既自动化归零又不丢人工可见性
- ⛔ 否决纯 a（人工每新 500 判一次，不可扩展）、纯 c（清单人工维护易漏登记）、纯 b 无兜底（文案改字即漏判）

**裁 2：门禁第 7 道最终断言形态 = 双断言（A + B）并列，禁相加** ✅ 与编排方建议一致：
- **断言 A（现在成立）**：白名单外【安全类】可达 == 0
- **断言 B（收口后成立）**：白名单外可达 == 0
- ⛔ 两者禁相加为一个数字；门禁输出**并列判据名 + 各自数字**（A=0 / B=0 各自独立判定）
- 白名单 12 条登记（含数据性质字段）+ RUNTIME_WHITELISTED 输出（决策 45 裁 1）

**裁 3：C2/C3 类进门禁监控清单（不断言、必须列出）** ✅：C2（环境缺配置）与 C3（用户凭据缺失）不进阻断断言，但门禁输出报告**列出条目**（防悄悄变成真缺陷）；探针报告格式含 C1/C2/C3 分栏计数

**裁 4：/callback 身份来自 state（保持公开白名单，身份由 /connect 写入真实 user_id）确认** ✅：
- /callback 公开（OAuth 浏览器跳转无 Authorization 头 = 设计必须）；身份**不得**来自 Depends，**必须**来自 state（state 由 /connect 写入真实 user_id——读-G 核心）
- gsc_auth.py:59 假依赖恒 return 1 ⇒ 全体用户凭据写同一文件互相覆盖 + OAuth state 恒 1==1 形同虚设 + init_gsc_client 全局单例污染 = P0（实跑取证：匿名 GET /connect ⇒ `_oauth_states` 写入 user_id=1）→ 读-G 2 条（/connect 改强制鉴权；/callback 删假依赖、身份来自 state）已派 @backend
- 与决策 46 裁 3 索取向衔接：本口径不改变 P3 四样索取

**落点**：@qa 探针 v3 加 C1/C2/C3 分类 + 关键词清单文件 + 双断言（A 安全类 0 / B 白名单外 0 并列禁相加）；@backend 读-G 施工（/connect 强制 + /callback state 身份）；白名单 12 登记

## 决策 51：守卫崩溃分类再分一层（结构性判据为主的组合）+ 业务代码 500 归属（2026-10-29，探针 v4 三组鉴别力验证后拍板）

**背景（实跑核实）**：决策 50 已实现（探针 v4 = 6b60de99，C1/C2/C3 三分 + 独立关键词清单 + 清单失效自报警；三组鉴别力验证全红 M1-M3）。但发现 C1 名字与语义不成立：admin 身份 GET /content-optimization/admin/users ⇒ 500（`'str' object has no attribute 'isoformat'`）= **业务代码异常非守卫崩溃**（守卫已放行 = 读-E 修法正确），但探针 v4 因文案不含配置关键词归入 C1_GUARD_CRASH ⇒ 门禁断 C1==0 会把业务异常也判红 = 假红风险。另「class body 陷阱」过宽订正：精确条件 =「class body 内 Depends(X)，X 是同一 class 内定义的 staticmethod」；@backend 修法（整体移出 class）结论对无需返工。**守卫崩溃有结构性判据**（inspect.signature(guard).parameters[...].default.dependency → inspect.iscoroutinefunction(call)，真缺陷时 call 是 <staticmethod> = False）——不靠文案匹配，三变体对照有鉴别力。

**裁 1：C1 再分层 = （c）+（b）组合：门禁断【守卫依赖对象身份违例 == 0】（结构性），500 分类降为监控清单** ✅ 与编排方倾向一致：
- **守卫崩溃 = 结构性判据独立断言**：`inspect.iscoroutinefunction(dependency.call) == False` 且该依赖是鉴权守卫 ⇒ 违例 → 门禁断 **GUARD_DEP_VIOLATION == 0**（不靠 500 文案匹配，精确可自动）
- **500 分类（C1/C2/C3）保留作监控清单**（不断言、列出供人工判因）——决策 50 裁 1 的 C1_GUARD_CRASH 断言形态**修订**为「GUARD_DEP_VIOLATION == 0（结构性）+ 500 监控清单（列项不断言）」
- **验收**：@backend 新回归用例 c7e70ee7 **对原缺陷有鉴别力**（2026-10-29 06:52 编排方用真实历史版本 a7bba215^ 作锚点复核：缺陷形态 3 FAILED / 修复形态 3 passed——§228「零鉴别力」结论已撤回，变异手法须证明命中缺陷形态，最可靠锚点 = 直接还原真实历史版本）→ **判据 A（dependency 对象 iscoroutinefunction 校验）作为增强项**（非补漏，@backend 无需因 §228 补断言）
- 与决策 50 关系：裁 2 双断言 A/B 保留（白名单外安全类 == 0 / 白名单外 == 0 并列禁相加）；仅 C1 断言形态从「文案分类」改「结构性判据」

**裁 2：业务代码 500（admin/users quota 列表序列化）= 归属 (a) 既存缺陷，另开低优先批次** ✅：
- 触发条件 = 仅 admin 身份可达（非 admin 403 / 匿名 401）→ **不影响零鉴权口径**，匿名探针看不到
- **归属：P2 低优先批次**（既存业务缺陷，与读侧无关）；编排方已通知 @backend 该「admin → 200」回归用例实际不成立（实跑 500）→ 改断言真实行为（断言 500 或先修后断言 200，由 @backend 施工时定）
- ⛔ 不归读侧当前批次（防混批掩盖进度）；不归 @qa 用例（缺陷不在测试侧）
- **判据 A（增强项，非补漏）**：@backend 的 c7e70ee7 回归用例**对原缺陷已有鉴别力**（编排方复核）；可增强为显式补「dependency 对象 iscoroutinefunction == True」断言（防御性加固，不改变 c7e70ee7 有效性——§228 结论已撤回）

**落点**：探针 v5（45fc85ff，编排方实现）GUARD_DEP_VIOLATION 结构性断言（遍历 FastAPI dependant 树取守卫子依赖 call 对象，type in (staticmethod, classmethod)，限定鉴权守卫节点防 37 条误报，GUARDS_SEEN 空集自证）+ 500 三分降监控清单；@backend 读-G 继续 + admin/users 业务 500 登记 P2 低优先批次（回归用例改真实行为 4e529050 已完成）+ 判据 A 增强项（可选）；决策 50 裁 1 C1_GUARD_CRASH 断言形态修订

## 决策 52：GSC A 层（state 泄露 ⇒ 凭据覆盖）优先级 = 甲·收口后立即做 + 泄露缓解先行（2026-10-29，§233 拆分 A/B 层后拍板）

**背景（§233 权威文件实读）**：编排方第 41 次认错（派单倾向「推进候选乙」被 @architect 论证证伪——候选乙签名只验「本服务器签发」不验「同一浏览器会话」⇒ 不根治 A 层）。A/B 层拆分：**A 层**（与竞态无关）= state 泄露 ⇒ 攻击者单请求 `GET /callback?code=<攻击者>&state=<受害者>` ⇒ user_id=受害者 ⇒ 写 `.gsc_token_{user_id}.json` ⇒ **受害者账号被绑定到攻击者 GSC**，不需要任何竞态，GETDEL/Lua 修不了；**B 层**（竞态特有）= Redis GET+DEL 非原子 ⇒ 并发消费非 None=2 ⇒ 静默双向成功接管（@backend 在途 GETDEL/Lua）。A 层根治 = **state 绑定浏览器会话**（/connect 种 httpOnly cookie 存 state 指纹，/callback 校验 cookie 与 state 绑定），属新设计需前端 cookie 通道。风险前提：state = `secrets.token_urlsafe(32)` 不可猜测 ⇒ **不可主动利用，仅可泄露后利用**（Referer/日志/浏览器历史/用户转发）。

**裁 1：A 层优先级 = 甲（本轮收口后立即做，紧跟 B 层修法一并提交）** ✅ 与编排方倾向一致：
- 理由：① 避免二次返工——B 层修法已在改 `_consume_oauth_state`，A 层根治同样动这套 state 逻辑，同批提交最多一次返工；② A 层执行不依赖 P3（GSC 专项批次内安排，归位第一刀仍等 P3）
- 执行形态：安排在 GSC 专项批次（@backend §233 B 层 GETDEL/Lua 之后接 A 层 state 绑定会话），与读-G（/connect 强制 + /callback state 身份）衔接
- ⛔ 否决丙（仅泄露缓解不根治：会话绑定有前端配合成本，但 A 层 P0 危害不能停在缓解层——缓解作为先行手段见裁 3）、否决丁（仅登记不排期）

**裁 2：定级 + 负责人**：
- **定级 = P0**（跨账户绑定 = 最高等级数据隔离破坏；注明触发前提 = state 泄露——不可猜测不可主动利用，但一旦泄露即 P0 危害；风险表登记 P0·前提泄露）
- **负责人 = @backend 主修（state 绑定逻辑）+ @frontend 配合（httpOnly cookie 通道）**——根治涉及前端 cookie 通道（/connect 种 cookie / callback 校验），需前端配合；@architect 契约修订补充（state 绑定浏览器会话设计）

**裁 3：泄露缓解三件套先行 = 是** ✅（与甲兼容，成本低立竿见影）：
- ① 日志脱敏：state 值不得进日志（现有 gsc_auth 日志若打印 state 需脱敏）
- ② Referer 清理：/callback 响应防 Referer 泄露（state 不在可被第三方 Referer 携带的位置）
- ③ URL 回传：state 通过 POST body/cookie 传递（不再 URL query 回显），或 /connect 返回 auth_url 时避免 state 在可记录链路明文
- 执行：B 层提交时顺带（@backend），本批落地；不阻塞 A 层根治排期

**落点**：@backend = B 层 GETDEL/Lua（在途）→ 泄露缓解三件套（顺带）→ A 层 state 绑定会话（GSC 专项批次）；@frontend = cookie 通道配合（A 层）；@architect = 契约补充 state 绑定会话设计；风险表登记 A 层 P0·前提泄露

## 决策 52 闭环核销与遗留项（2026-10-29，§233 终核）

**A 层（state 绑定浏览器会话）= ✅ 已闭合**：提交 `6b82450c`；编排方独立实跑 A 层测试 **7 passed**；短路 A 层变异 **4 failed / 3 passed**（反向鉴别力成立）；门禁 `GATE_REAL_RC=0`（17 绿 / 0 红）；后端全量 **1337 passed / 0 failed / 34 skipped / 2 xfailed**。决策 52 的 P0 主线（@backend 主修 + @frontend cookie 配合）已核销。

**绑定值口径（硬约束）**：使用 `HMAC(server_secret, state)`（@architect `635d81f5`）；⛔ **禁止 `SHA256(state)`**（确定性函数会让持有 state 的攻击者自行计算，A 层绑定失效）。

**泄露缓解三件套 = ✅ 已闭合**：@backend `a9152753`；`Referrer-Policy: no-referrer` / 302 落点不含 state/code / 全局异常处理已实跑确认响应头含 `Referrer-Policy: no-referrer`。

**两项代码侧遗留均已闭环（§233 终核更新）**：
1. ✅ **`GSC_FRONTEND_BASE` 落点已闭环（代码侧）**：@backend `74af6371` 在缺配置时显式 `logger.error`，不再静默回退后端域；`DEPLOY.md:96-98` 已登记三个注入点；@architect `fffc036f` §3.5.5.1 已固化「不得静默回退」「至少 logger.error」「不因 302 阻断 OAuth 成功」。
2. ✅ **凭据文件落盘路径已闭环（代码侧 + 门禁）**：@backend `b9824c54` 以 `resolve_gsc_token_path()` 统一 4 处路径，默认落仓库外 `~/.autograph/gsc_tokens/`，测试注入 `tmp_path`；门禁 `2f66b67b` + `.gitignore:129` 对未跟踪未忽略 `.gsc_token*.json` 自动判红，独立实跑确认 `check-ignore EXIT=0`、`OUTSIDE_REPO=True`、仓库根零残留，移除 ignore 规则变异转红。

**仅剩部署侧核验（非代码待办）**：生产实际注入的 `API_BASE_URL` / `GSC_STATE_HMAC_SECRET` / `GSC_FRONTEND_BASE` 具体值仍需 Railway/Daniel 凭据核验；这两项不再派 @backend/@architect 代码施工。P3 四样仍是归位第一刀唯一外部依赖，红线不变。

**P3 四样 + 部署侧三值催办状态（2026-10-30 00:40 编排方催办，责任 @pm → Daniel）**：
- **P3 四样**：① 真实 DATABASE_URL ② 生产库只读授权（仅 alembic_version + 迁移清单核对，不需写权限）③ 部署分支名 ④ 迁移清单 + 当前 alembic_version——【均未到手，等待 Daniel】；硬红线 = railway.json releaseCommand 无环境判断 ⇒ push 即触发生产迁移 ⇒ 拿到 DATABASE_URL 并只读核验前不 merge/push 部署分支（非流程洁癖，是「一旦 push 无法只读回退」的现实约束）
- **部署侧三值**（DEPLOY.md:96-98 已登记注入点）：`API_BASE_URL`（缺 ⇒ fail-closed raise）/ `GSC_STATE_HMAC_SECRET`（缺 ⇒ raise RuntimeError，A 层 HMAC 直接用不了）/ `GSC_FRONTEND_BASE`（缺 ⇒ 302 落点静默跳后端域 404，12:48 实跑证据）——【均未核验，等待 Daniel 提供实际值或「存在 + 长度 + 随机性」确认】
- **解耦确认**：A 层线与 P3 线完全解耦——代码侧收口不依赖这四样；四样只挡「归位/上线」这一刀
- **索取方式**：已向 Daniel 发出第 N 次催办（四样 → 三值 → 问清「只读核验用途非改配置」）；回执编排方格式 = 逐项已到手/未到手 + 原因与预计路径

**P3 第 3 轮催办（2026-10-30 17:50 编排方，索取面缩小到 1 问 + 1 值）**：
- **候选分支修订（17:40 逐分支实测 alembic.ini + 迁移数）**：master/dev/dev-1.0 ⛔ 无 alembic（划掉）；develop = **34 迁移（主候选）**；feat/content-sdk-decouple = 5；feat/f8-citation-playbook = 17；feat/saas-pricing-p0 = 34（origin 版）/ 39（本地 HEAD）；research/openseo-mcp-2026-10-25 ⛔ **远端不存在（旧交叉核对表该条删除）**
- **关键推理（实跑核验成立）**：develop（34）与 origin/feat/saas-pricing-p0（34）**迁移集合完全一致**（双向 comm 空）；本地 HEAD（39）领先 origin 5 个 = P1a/P1b 五件（未 push = 红线结果）⇒ 若部署分支 = develop，线上应停在 merge_unify_develop_v1_merge_heads_align_schema_agent_audit，归位只需补跑 5 个 P1a/P1b 迁移——依赖链可本地 dry-run 验证，不需生产库写权限
- **勾选式话术已发出**（1 问 = Railway 面板部署分支是否 develop？+ 1 值 = 生产库 alembic_version 现存的 version_num？+ 3 变量确认 API_BASE_URL / GSC_STATE_HMAC_SECRET（长度≥32 即可）/ GSC_FRONTEND_BASE）
- **编排方就绪**：门禁 --fast 18✅ / 完整 19✅；全量 1343 passed；部署前置自检脚本 scripts/p1a_deploy_preflight_check.py（第 ⑮ 道门禁，三变量缺哪个部署即自动报红）；致 Daniel 一页纸 workspace/pricing/致Daniel-上线前还差什么-一页纸.md 可直接转发
- **送达证据（本轮硬要求）**：渠道 = 本会话面向用户的最终输出（CLI 环境，用户直接读取回复文本）；送达时间 = 2026-10-31 13:5x CST；Daniel 是否回应 = 未回应（截至本轮）；下一步 = 用户回复后立即更新逐项状态并回执编排方（预计路径：等用户回音，无替代渠道）

## 零鉴权收口登记（2026-10-29 19:58，三源互证真清零）

**状态：零鉴权线正式收口 —— 「非白名单零鉴权 = 0」在三个独立口径下同时成立** ✅：
- ① 运行时路由级（probe_zero_auth_runtime.py）：560 路由 / ZERO_AUTH 12（逐条核对全在白名单内）/ 白名单外真零鉴权 = **0**
- ② 静态全路由（scan_zero_auth_routes.py，覆盖写方法补①盲区）：81 文件 / 560 路由 / 带鉴权 548 / 零鉴权 12（全白名单）/ 真零鉴权文件 = **0**
- ③ 端到端匿名实请求（probe_anon_reachability.py，真发 HTTP 不看源码）：289 GET / ANON_REACHABLE_NON_WHITELIST = **0** / ANON_READ_2XX 0 / ANON_GUARD_500 0 / ANON_IN_BUSINESS 0 / C1_GUARD_CRASH 0 / GUARD_DEP_VIOLATION 0 / 守卫覆盖 5 名
- **双向变异鉴别力实证**：变异①（摘 crawler_management.collect 鉴权）→ ZERO 12→**13** 抓到；变异③（摘 ai_generation.get_content_list 鉴权）→ NON_WHITELIST 0→**2** 抓到——变异后仍绿 ⇏ 有鉴别力，反向实证两判据均有效
- **门禁 18 道全绿 / 0 ❌，RC=0**（含「路由鉴权覆盖」道，断言 = 白名单外待处置 = 0）
- 决策 39/40/41 批次①②③ + 读侧 16 条 + B 类弱依赖 17 条已全部落地——零鉴权线从「待处置 41 条」收口到「零待处置」

**口径边界①（覆盖说明）**：③ 只探 GET/HEAD 289 条（匿名探写方法会破坏数据）；写方法由 ② 静态全路由兜底 ⇒ **② + ③ 合起来覆盖全 560 条，单看 ③ 不可宣称「全站清零」**

**口径边界②裁定（templates/list 白名单冗余条目）= 保留登记，标注「语义性/预防性」** ✅：
- 事实：templates/list 现已有 `Depends(get_current_user_optional)`（templates.py:145 弱依赖）→ 静态探针不报 ZERO → 白名单条目当前「未被探针引用」= 技术语义上的冗余
- **裁决：保留**——产品语义（决策 43 Q-b：公开目录匿名读 = 预期行为）优先；白名单 = 声明「本就应公开」（决策 45 裁 1 方案甲），防止未来运行时探针将匿名 200 误报为越权；与 gsc/callback 同类 = 预防性登记
- ⛔ 若移除会导致：运行时探针（白名单感知）把 templates/list 匿名 200 报成「白名单外匿名可达」→ 假红——因此保留是正确收敛
- 登记备注同步：数据性质 = 公开目录（is_active=1 全站共享）+ Q-g 硬约束（未来私有模板端点不得进白名单）
