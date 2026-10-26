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

## 决策 7：quota_engine 与定稿冲突（缺口 A）

**结论：P0 阶段把「AI 生成次数」限额改为从 pricing.json 派生，月度口径；保留原按日 feature 作为内部过载保护，不改变对外限额。**

现状冲突（实跑）：
- `quota_engine.py:78` free `"ai_generation": 1`（按日/按次）、`:91` pro `"ai_generation": 100`；
- 定稿：free 30 次/月、pro 1000 次/月。

迁移方案：
1. **对外拦截**：`require_quota(AI_GENERATION)` 改读 `PricingService.get_plan_limits(plan)['max_ai_generation_per_month']`，按月窗口（自然月）计数，超过返回 429 PLAN_QUOTA_EXCEEDED；
2. **保留按日保护**：原 `_DEFAULT_PLAN_LIMITS` 的按日值降级为内部过载保护（最高日额度），不直接作为对外定价上限；注释标注 `# internal daily guard, not pricing limit`；
3. **双源消除**：`_DEFAULT_PLAN_LIMITS` 中 ai_generation 键改为从 pricing.json 派生（P0 实施），删除硬编码 1/100；其他 feature（keyword_expand/geo_score 等）按 pricing.json quota_features.by_plan 对齐后同理派生；
4. 校验脚本 `test_pricing_consistency` 补充断言：quota_engine 的 ai_generation 与 pricing.json 一致（A 层交叉一致）。

**不采纳**「P0 不动、P1 再改」：免费版真实只能生成 1 次与定稿 30 次直接矛盾，P0 验收即失败。此决策列为 P0 必修。

## 决策 8：agency 发布成本护栏（配合决策 2，-1 不限）

**结论：-1（不限）为定价；后端加工程护栏，不改变定价数字。**

护栏方案（P1 实施，非定价）：
1. 发布接口请求速率限制（每分钟最大发布请求数，防脚本刷）；
2. 单次批量发布篇数上限（如 ≤50 篇/批，防止一次性全量导出打爆外部平台 API）；
3. 发布失败率与告警：连续失败 / 外部平台 4xx/5xx 超阈值触发管理员告警；
4. 月度发布量审计报表（观察 agency 实际发布量，为后续是否调整商业额度提供数据）——如严重超预期再走 Daniel 定价变更流程。

## P2 任务清单（由本决策产生）

- [ ] 完整 Open API 交付（agency 商业承诺硬性前置）
- [ ] API key 生命周期、组织隔离、权限 scope、审计与配额
- [ ] OpenAPI 文档、SDK/示例、端到端调用验收
- [ ] agency 发布不限的成本/速率护栏与使用监控
- [ ] personal/team → pro/agency 兼容迁移完成后，清理旧名与旧 id
- [ ] 免费版「不包含」4 项在定价页灰字渲染（G5/excluded_features 透出，P0 必修，非 P2）
