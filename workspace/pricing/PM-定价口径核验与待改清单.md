# P0 定价口径核验与待改清单

- 仓库：`/Volumes/software/new-code/autograph-pricing`（feat/saas-pricing-p0）
- 核验人：诗韵（PM）
- 首次核验：2026-10-26；第二轮更新：2026-10-27（按指挥官实跑纠正 + 8 项决策落定）
- 唯一口径：Daniel 定稿（pricing.json / PRICING.md），free ¥0 / pro ¥99 / agency ¥299 / enterprise 定制
- 决策记录：见 workspace/pricing/PM-决策记录.md（8 项决策）

---

## 0. 现状基线（2026-10-27 第二轮实跑纠正）

| 事项 | 首轮判断 | 第二轮实况 | 结论 |
|---|---|---|---|
| billing.py GET /plans | 未接入 pricing_service | **已接入**（指挥官实跑：调 `get_pricing_service().get_plans()`） | ✅ 已修复，不派 backend |
| 前端 Pricing.vue 硬编码 | 已改造未提交 | **已提交 a12c49c0**（API 派生、仅信用卡、无假开通） | ✅ 已修复 |
| 旧名「团队版」残留 | 4 处待修 | **前端已修并抽出 planNames.ts**（个人版/团队版仅存历史 id 兼容映射与防回归断言） | ✅ 前端侧已修 |
| seo_quota personal/team | 待迁移 | **已迁移**：新四档 PLAN_LIMITS + `_LEGACY_PLAN_ID_MAP` 兼容读取 | ✅ 已迁移 |
| test_pricing_service.py "团队版" 夹具 | 待改 | 确认 3 处（:68/:170/:351）为测试夹具数据 | 🔄 指挥官已派 @backend 修 |
| pro.max_seats | 不确定（1?） | **已确认为 0**（pricing.json） | ✅ 决策 1 定案 |

> 首轮清单中 B1/B2/B3(seo_quota)/F4 等已标记修复；以下只列**仍真实待办**。

---

## 1. 剩余真实待办清单（2026-10-27）

### 1.1 后端

| # | 文件:行号 | 现状 | 应改为 | 责任人 |
|---|---|---|---|---|
| B1a | pricing_service.py to_api_dict | **N1**：limits 双键（5 个 max_* + 5 个旧短名 sites/...），QA「五维完整」断言无法成立 | 只保留 max_* | @backend |
| B1b | pricing_service.py | **N2**：enterprise price=0 + display='定制'；free price=0 + display='免费' 语义不统一 | enterprise `price=null`；free `price_display='¥0'`；前端类型 number\|null | @backend |
| B1c | billing.py / pricing_service | **G5（P0 必修/商业表达）**：free excluded_features 未透出，定价页看不到「不含」4 项 | schema + 透出 + 前端灰字 | @architect+@backend+@frontend |
| B3b | content_optimization.py:249 | `VALID_PLANS = ("free","personal","team")` admin 端点校验仍旧，挡 agency/enterprise | 改四档 + 复用 _LEGACY_PLAN_ID_MAP | @backend |
| B4 | quota_engine.py:74-125 | free.ai_generation=1 / pro=100 与定稿 30/1000 冲突（**决策 7 定案**） | 对外拦截改读 pricing.json 月度限额；按日值降级为内部 guard | @backend |
| B5 | stripe_service.py:34-39 | price_ids 键已对新档位，需确认 Stripe Price 实际对应 | 核对 STRIPE_PRICE_PRO/AGENCY/ENTERPRISE | @backend/QA 核验 |
| B6 | organization_models.py:22 | Organization.plan 无值域约束；存量 personal/team 待查 | P1 上线前数据查询+迁移（决策 4） | @backend/QA |

### 1.2 前端（等后端迁移完成后）

| # | 文件 | 现状 | 应改为 |
|---|---|---|---|
| F1 | zh-CN.json:54 | agency 显示「团队版」 | 等后端迁移后「代理版」（决策 4：前端不可先行） |
| F2 | SEO/Optimize.vue:365-370 | planLabel 按旧 personal/team 映射 | 等后端迁移后四档映射 |
| F3 | SEOQuotaAdmin.vue:127-133 | 枚举 personal/team | 等后端迁移后四档枚举 |
| F5 | Pricing.vue | 已 API 派生 | 待 B1c excluded_features 透出后补灰字渲染 |

### 1.3 文档（**PM 统一改**，已定案）

| # | 文件:行号 | 现状 | 应改为 |
|---|---|---|---|
| D1 | docs/使用说明.md:224-229 | 免费 5 网站 100 次 / 专业无限 3 人协作 / ¥999 等旧口径 | 对齐定稿四档；删「3 人协作」「无限网站」 |
| D2 | docs/使用说明.md:229 | "支付为前端演示实现" | 改为已对接 Stripe、仅信用卡 |
| D3 | DEVELOPMENT_PLAN.md:116-122 | 个人版/团队版/¥999 | 对齐四档（免费版/专业版/代理版/企业版定制） |

### 1.4 测试

| # | 文件 | 说明 | 责任人 |
|---|---|---|---|
| T1 | backend/tests/test_pricing_service.py:68/170/351 | "团队版"测试夹具 | @backend（指挥官已派） |
| T2 | test_pricing_consistency.py | 待纳入 CI；补决策 5/7 断言（-1/0 语义、quota_engine 一致） | @qa |

---

## 2. "规划中/实验"权益处置结论（Daniel 规则，决策 1/3 已定案）

| 权益项 | 原标注 | 处置 | 依据 |
|---|---|---|---|
| 团队协作（3 人） | 规划中 | 剔除；free/pro.max_seats=0（仅本人） | 决策 1 |
| 基础 API 访问 | 实验 | 剔除；free/pro/enterprise api_access=false | 决策 3 |
| 完整 API 访问 | agency 定稿授予 | 进 agency（true）；未实质交付 → P2 硬性前置补齐 | 决策 3（方案 b） |
| 白标/趋势/流量预警/批量生成 | agency/pro 定稿含 | 保留 | 定稿 |
| 无限团队成员 | enterprise 定稿 | enterprise max_seats=-1 | 定稿 |

---

## 3. 决策落定汇总（8 项，详见 PM-决策记录.md）

1. pro.max_seats=0（仅本人）✅
2. agency.max_publish_per_month=-1（不限）+ 成本护栏（决策 8）✅
3. agency.api_access=true + P2 硬性前置交付（端点查证已附）✅
4. 旧名 personal/team：后端兼容迁移先行（seo_quota 已迁、content_optimization 待补），docs 由 PM 统一改 ✅
5. `-` 语义：-1=不限 / 0=禁用 / max_seats=0=仅本人（PRICING.md 已写特例）✅
6. 网站计数主表 = brand_profiles（organization_id + status）✅
7. quota_engine ai_generation 改由 pricing.json 派生（P0 必修），按日降级为内部 guard ✅
8. agency 发布成本护栏：速率限制/批量上限/告警/月度审计（非定价）✅

---

## 4. 核验结论（2026-10-27 更新）

P0 主要缺口集中在 **N1/N2/G5（后端契约）**、**content_optimization VALID_PLANS（遗留旧 id）**、**quota_engine 数值（决策 7）** 与 **docs 两处旧价表（PM 负责）**。
其余任务单点名的"硬编码、支付方式、假开通、旧名"均已由各方修复。
产品口径 8 项决策已定案，@backend/@qa 可据 P M-决策记录.md 收紧断言与实现。