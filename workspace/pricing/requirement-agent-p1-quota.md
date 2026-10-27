# P1 需求预研：资源额度拦截（五维）

- 阶段：P1（P0 定价统一验收通过后启动）
- 预研人：诗韵（PM）
- 日期：2026-10-26
- 状态：预研文档，**未动代码**；供架构与后端方案评审
- 唯一口径：Daniel 定稿（pricing.json limits + capabilities + quota_features.by_plan）

> **重要事实修正（2026-10-27，指挥官实跑核实 + PM 复跑确认）——P0 终态下额度是「展示」而非「管控」：**
> - `max_websites` / `max_seats` / `max_publish_per_month` 三个额度在 backend 里**只出现在 `pricing_service.py` 的只读透出逻辑**（:51/:54/:55/:613 均为列表现），**没有一处真正用它们做拦截**。
> - 5 个维度的拦截现状（逐个文件 grep 核实）：
>   | 维度 | 拦截点 | 现状 |
>   |---|---|---|
>   | AI 生成次数 | ai_generation.py:62 | ✅ 唯一已接（require_quota(AI_GENERATION)）|
>   | 关键词数 | seo_keywords.py:68 | ⚠️ 有 KEYWORD_EXPAND 枚举，但无 require_quota 接入 |
>   | 网站数 | brand.py / brand_profiles.py | ❌ 无配额检查 |
>   | 发布篇数 | publishing.py / batch_publish.py | ❌ 无配额检查 |
>   | 席位数 | organizations.py:138 /members/invite | ❌ 无配额检查 |
> - **商业含义**：free 用户现在可建任意多个品牌、发布任意多篇，系统不拦。**P1 的真实工作量是「把展示变为管控」**——5 维中 4 维需新接/新建拦截（仅 AI 生成机制现成）。

---

## 0.5 两套机制：资源总量型 vs 频次型（PM 决策结论 2026-10-27）

P1 需区分两类额度，机制与错误语义不同（PM 决策，随指挥官 P1 派单执行）：

| 类型 | 维度 | 计数方式 | 超限错误码 | 重置 |
|---|---|---|---|---|
| **资源总量型** | 网站 / 关键词* / 席位 | DB COUNT（存量累积，archived/停用不占） | **403 PLAN_LIMIT_EXCEEDED** | 不重置（升级放宽、降级冻结） |

> *关键词虽属资源总量型（存量累积），但因 `saved_keywords` 无 organization_id 且历史回填不可解，**在 P1b 实现**（归属链复用 publish_records 迁移），不在 P1a（见 0.5 节拆单与 PM 决策 16）。|
| **频次型** | AI 生成 / 发布 / 网站审计 | 自然月窗口计数（quota_engine 月度） | **429 PLAN_QUOTA_EXCEEDED** | 每月 1 日 00:00 |

**决策 A（网站计数主表）= brand_profiles**：`COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active'`；不查 brands 表（旧模型无组织维度、无前端入口）。归档（archived）释放额度（决策 B4）。

**决策 B1-B5**：
- B1 资源总量超限 → 403 PLAN_LIMIT_EXCEEDED，拒绝创建
- B2 频次配额超限 → 429 PLAN_QUOTA_EXCEEDED，拒绝执行
- B3 资源已满 → 拒绝响应 detail 含 upgrade_url/contact_sales 字段；前端提示带"升级套餐"可点击入口
- B4 **归档释放额度**（status='archived' 不占；降级冻结≠归档，冻结仅停新增）
- B5 防滥用（多账号规避）→ P2；P1 只做单主体（organization_id）计数

**错误提示模板（P1 硬性，message 必含「套餐名+当前用量+上限+升级提示」，套餐名用中文）**：
- 资源总量型：`您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。`
- 频次型：`您的{套餐名}本月{N}次{资源}额度已用完（已用{M}/{N}）。额度将于下月1日重置，或升级套餐立即提升。`
- 冻结态（降级后）：`您已降级至{套餐名}，当前{资源}超出上限（{M}/{N}）。超限部分已冻结：可查看/编辑，但无法新增。升级即可恢复。`
- 响应体 detail 同时带 `plan_id`（机器可读），展示层用中文名

**P1 拆单（指挥官方案 B 修订，2026-10-27 边界裁决：关键词移出 P1a 归 P1b）**：
- **P1a**：资源总量型 **2 维**（网站 + 席位）+ 发布月度（含 organization_id 迁移，决策 14 已兜底）+ 错误契约 + DB COUNT 机制——商业风险最高，先做
- **P1b**：频次型（AI 生成 / 网站审计）+ **关键词存量**
- **关键词归 P1b 且与发布维度同批**（都要解决 organization_id 归属链；publish_records 迁移是链条第一环，关键词迁移复用它）
- 关键词移出 P1a 的裁决依据（指挥官实跑）：
  ① `saved_keywords` 只有 user_id 无 organization_id（另三张关键词表 GSCKeywordSnapshot/KeywordQuickWin/TrackedKeyword→rank_tracking_configs 也无 org 维度）
  ② 按组织计数需加列+迁移+回填，但**回填不可解**（用户可能多组织、组织成员可共享账号；发布维度的 organization_id 是写入时有，saved_keywords 是历史数据）
  ③ 按用户计数会开「加人即放大额度」口子（agency 10 人×200 关键词=2000）——与决策 14 拒绝发布按用户计**同一理由**，两维计数主体不能自相矛盾
  ④ 语义上关键词是用户级工具（"我的关键词"），与网站（组织级资产）性质不同

**P1b 两个追加裁决（PM，2026-10-27）**：
- **关键词删除释放额度**：删除即释放（类比 B4 归档释放——关键词无 soft-delete 只有物理删）；降级冻结态：存量超限关键词**保留可查看/编辑、不可新增**（与网站/席位同语义，冻结态模板已覆盖）
- **max_website_audit_per_month（第 6 维）**：**纳入 P1b 拦截**（决策 14d 体系内属频次型；free 的"1 次审计/月"不能是空承诺，必须真拦）——free=1 当月第 2 次审计 429 PLAN_QUOTA_EXCEEDED

---

## 1. 背景与目标

P0 已统一定价口径（pricing.json 为唯一事实源）。P1 要使五个资源维度**真正拦截**：
网站数（max_websites）、每月 AI 生成次数（max_ai_generation_per_month）、关键词数（max_keywords）、每月发布篇数（max_publish_per_month）、团队席位（max_seats）。

业务规则（Daniel 定稿）：
1. 超额返回内容必须包含：**套餐名 + 当前用量 + 上限 + 升级提示**
2. 升级立即放宽；降级不删数据只冻结
3. 验收用例：免费版第 2 个网站被拦、第 31 次生成被拦；专业版第 6 个网站被拦；代理版第 11 个席位被拦

---

## 2. 五项限额定义与计数口径

统一约定：
- **会计周期 = 自然月**（每月 1 日 00:00 重置），与 pricing.json 注释一致；不用订阅周期（订阅周期锚定开通日会与免费版/自然月配额引擎冲突）
- 计数主体 = **组织（Organization）**，不是个人用户；与 Organization.plan 绑定
- 五项限额取值来自 `pricing.json`（-1 = 不限，0 = 不提供）

| 维度 | 上限字段 | free | pro | agency | enterprise | 计数口径 | 重置 |
|---|---|---|---|---|---|---|---|
| 网站数 | max_websites | 1 | 5 | 20 | -1 | **存量有效网站/品牌总数**：`COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active'`（决策 A）；**archived 不占额度**（决策 B4） | 不重置（存量累积；升级即放宽，降级冻结不删） |
| AI 生成次数 | max_ai_generation_per_month | 30 | 1000 | 5000 | -1 | 当月成功发起的 AI 生成调用（generate/generate-content/generate-image/prompt-optimize 合并计费？按 QuotaFeature 区分），**失败/超时回滚不计**（遵循 quota refund 语义） | 每月 1 日 00:00 |
| 关键词数 | max_keywords | 5 | 50 | 200 | -1 | 存量有效追踪关键词数（seo_keywords tracked 状态） | 不重置（存量累积） |
| 发布篇数 | max_publish_per_month | 0 | 100 | -1 | -1 | 当月成功发布到目标平台的内容篇数（platform publish_success 计数；批量发布按篇数计，非按批次） | 每月 1 日 00:00 |
| 团队席位 | max_seats | 0 | 0 | 10 | -1 | **该组织的成员行数**（organization_members，邀请即建行、无待接受态/无 status 字段，即"已邀请"口径；含 OWNER+ADMIN+MEMBER）；**判定式排除"本人"= 排除该组织创建者（role==OWNER 的一个或多个）**；**0 = 该维度不提供（仅使用者本人，不开放团队席位扩展）** | 不重置（存量累积） |
| 网站审计（外推）| max_website_audit_per_month | 1 | -1 | -1 | -1 | 每月网站审计次数；free=1 来自前端旧文案（Daniel 口径未列，属定稿外推，QA 按 A 层校验） | 每月 1 日 00:00 |

> **语义约定（决策 5，写入 PRICING.md limit_conventions）**：`-1`=不限；`0`=该维度不提供/禁用；`max_seats=0` 特指「仅当前使用者本人，不开放团队席位扩展」；正整数=上限。禁止 null/0 表示不限。

> 边界说明：
> - "上线前存量"处理：P1 上线时已超配的用户（如免费版已有 3 网站）——**只冻结不删**，冻结后禁止继续创建/使用新配额，直到升级或清理。业务数据不删除。
> - 发布篇数 free=0：意味免费版**完全不提供发布**（即使 publish_records 有历史，也拦截新建发布）。
> - AI 生成次数 30 对 free：**含 Agent 场景？** 建议 agent_chat 与 ai_generation 分开计（QuotaFeature 不同），但 agent 触发的 save_draft 内容生成走 ai_generation 计数；此点需与架构确认。

---

## 3. 各档上限值（来自 pricing.json，与唯一口径一致）

| 维度 | free | pro | agency | enterprise |
|---|---|---|---|---|
| max_websites | 1 | 5 | 20 | -1 |
| max_ai_generation_per_month | 30 | 1000 | 5000 | -1 |
| max_keywords | 5 | 50 | 200 | -1 |
| max_publish_per_month | 0 | 100 | -1 | -1 |
| max_seats | 0 | 0 | 10 | -1 |
| max_website_audit_per_month | 1 | -1 | -1 | -1 |

> 注：验收用例与定稿一致：free 第 2 个网站拦截、free 第 31 次生成拦截、pro 第 6 个网站拦截、agency 第 11 个席位拦截。**注意 free/pro.max_seats=0（= 该维度不提供，仅使用者本人）是定稿结论（规划中协作权益剔除）**——P1 验收需补充"pro 第 1 个新增席位即被拦（0/0）"用例（任何新增席位都不可创建）。

---

## 4. 拦截点清单（业务入口）

| 维度 | 拦截位置 | 触发动作 | 前置检查 |
|---|---|---|---|
| 网站/品牌 | `backend/routers/brand_profiles.py:61` POST /api/v1/brand-profiles | 创建品牌档案（网站主表，决策 6） | 创建前 `COUNT(*) FROM brand_profiles WHERE organization_id=:org AND status='active'`；≥max → 拒绝 |
| 网站/品牌 | `backend/routers/brand.py:76` POST /api/v1/brands | 品牌辅助创建入口 | 按同一组织口径计数（决策 6 附表） |
| AI 生成 | `backend/routers/ai_generation.py:56/57` POST /generate、/generate-content | 生成内容 | 已有 require_quota(AI_GENERATION)；改为消费 pricing.json 上限并按月重置 |
| AI 生成 | `ai_generation.py:252/319` /generate-image、/generate-image/async | 生成图片 | 视产品定是否与文本生成合并计数（建议合并：都属于"AI 生成次数"） |
| AI 生成 | `ai_generation.py:671` /prompt/optimize | 提示词优化 | 同上（建议合并或单独 QuotaFeature） |
| 关键词 | `backend/routers/seo_keywords.py:68` POST /seo/keywords/track | 添加追踪关键词 | 创建前 count 已追踪关键词；≥max → 拒绝 |
| 发布 | `backend/routers/publishing.py:70` POST /publish | 单篇发布 | 当月已成功发布篇数 ≥ max → 拒绝；free=0 直接拒绝 |
| 发布 | `publishing.py:208/209` /batchPublish、/batch-publish；`batch_publish.py:60` POST /batch-publish/publish | 批量发布 | 按"本次将发布篇数 + 当月已发布篇数"预检，逐篇计数；部分篇数超限需明确：整批拒绝 or 只发可发部分（建议：整批拒绝并提示超限，避免部分成功语义复杂） |
| 席位 | `backend/routers/organizations.py:138` POST /members/invite（**已存在，无需新建**） | 邀请成员 | **判定式（2026-10-27 修正，排除 OWNER 计数，全项目统一此式不得混用）**：`超限 = (成员行数 - OWNER数) > max_seats`；等价式（含 OWNER）：`成员行数 > max_seats + OWNER数`。`max_seats=0` 时：仅创建者（1 OWNER）→ `(1-1)=0>0` False 允许邀请第 1 人；再邀 1 人（2 行：1 OWNER+1 member）→ `1>0` True 拒绝。agency（10）：11 行（1 OWNER+10 member）→ `10>10` False 允许；12 行 → `11>10` True 拒绝。**"本人"= 排除该组织 role==OWNER 的一个或多个创建者；成员行数 = 已邀请口径（邀请即建行，无待接受态/无 status）** |

---

## 5. 超额错误码与响应体契约

统一错误结构（对齐现有 AppException 模式）：

```json
{
  "status": "error",
  "error_code": "PLAN_LIMIT_EXCEEDED",
  "message": "当前套餐（免费版）网站数量已达上限：已用 1/1。请升级套餐或删除已有网站后重试。",
  "detail": {
    "plan_id": "free",
    "plan_name": "免费版",
    "dimension": "websites",
    "limit": 1,
    "usage": 1,
    "upgrade_hint": "升级到专业版可创建 5 个网站"
  }
}
```

错误码：
| 错误码 | HTTP | 场景 |
|---|---|---|
| `PLAN_LIMIT_EXCEEDED` | 403 | 资源维度超限（网站/关键词/席位）——**不含发布**（发布月度属频次型，见下） |
| `PLAN_QUOTA_EXCEEDED` | 429 | 月度功能配额超限（**发布月度**/AI 生成/网站审计等，可沿用 QUOTA_EXCEEDED；统一为 PLAN_QUOTA 便于与资源维区分） |
| `PLAN_FREEZED` | 403 | 降级冻结状态下的受限操作 |

message 必须包含：**套餐名 + 当前用量 + 上限 + 升级提示**（验收硬性要求）。

---

## 6. 升级/降级行为

### 6.1 升级
- **立即生效**：切换 plan 后，limits 立即取新档（pricing.json 读取），已超限维度即刻放宽（如 free→pro，网站 1→5，第 2 个网站立即可建）
- 计费：升级走 Stripe 订阅 proration，P0 已有 create_subscription；切换后 webhook 更新 org.plan
- 当月 AI 生成计数是否重置？：**不重置**（自然月内已用 800 次 pro 升级到 agency 后仍以当月已用 800 计，上限 5000 立即放宽）；release 说明
- 发布计数同 AI：不重置，仅放宽上限

### 6.2 降级（只冻结不删）
- 降级后 affected 维度进入**冻结态**：
  - 网站数：存量网站保留、可查看/编辑（非配额操作），禁止创建新网站；提示"删除 N 个网站后可恢复创建"
  - 关键词：存量追踪保留并继续展示，禁止新增追踪
  - AI 生成：当月已用 > 新档上限 → 禁止继续生成（显示当前/上限）；≤ 上限则继续可用
  - 发布：free 档直接禁止发布；pro→free 时存量发布记录保留
  - 席位：存量成员保留可登录，禁止新增邀请；超席成员不被移除
- **数据永不删除**：冻结只影响配额消耗型操作（create/add/invite/generate/publish）
- 提示：冻结操作返回 `PLAN_FREEZED`，detail 带"降级后当前用量 X/Y，达标需 Y≤上限"文案
- 展示：前端套餐页/相关管理页显示"已冻结"徽标 + 升级 CTA

---

## 7. 审计与计费口径边界

- **超额尝试是否计入用量？** 否。只有真正成功的消耗才计数（AI 生成成功、发布成功、创建成功、邀请成功、关键词追踪成功）；被拦截的请求不计入 usage，不扣 quota（遵循现有 refund 语义）。
- 审计：拦截事件记录 `audit_log`（dimension、plan、limit、usage、要求主体、结果 blocked），供管理员回溯；成功的消耗沿用现有 usage_tracker/quotas 表。
- 计费边界：免费版无计费问题；升级/intermediate billing 由 Stripe 处理（P0 已建）；**P1 不引入新计费维度**，仅控制 Plan 字段与 limits 读取。

---

## 8. 与现有配额系统的关系：扩展 quota_engine（修正表述，决策 7）

现状（2026-10-27 指挥官实跑修正，与「月度对外+日度内部」双层模型不同）——当前是**两套并行配额系统**：
- **系统① `quota_engine`**：自然月窗口（_monthly_key），feature 维度（9 个 QuotaFeature），Redis + DB 兜底，consume_or_raise + refund，QUOTA_EXCEEDED 错误；AI 生成上限已由 `_load_pricing_derived_limits()` 从 pricing.json 派生（free=30/pro=1000/agency=5000/enterprise=-1 ✅）
- **系统② `seo_quota`**：独立按日窗口的「每日内容优化次数」（daily_optimize_limit=1/10/100/100），走 seo_quota 表与独立按日重置，与 quota_engine 完全不是同一套

P1 需要的是 **资源维度**（存量计数：websites/keywords/seats 为累积型，publish/audit 为月度型）。

**建议：扩展 quota_engine（系统①），不另起炉灶，也不改 seo_quota（系统②）**，理由：
1. AI 生成次数已走 quota_engine（feature=ai_generation），上限已由 pricing.json 派生（P0 完成）；P1b 改 quota_engine 层即可
2. 月度型维度（publish、website_audit）与现有 feature 月度计数语义完全一致，可复用 Redis 键与重置逻辑
3. 存量型维度（websites/keywords/seats）新增"资源配额"子模块：check_exceeded(resource, org, count) → 上限来自 pricing.json limits，计数来自业务表 COUNT(*)，不需要 Redis 流水

落地建议：
- `quota_engine` 上层新增 `ResourceQuotaGuard` / 装饰器或依赖 `require_resource(resource)`，在创建类入口校验
- limits 统一读 `PricingService.get_plan_limits(plan_id)`（P0 已建），`_DEFAULT_PLAN_LIMITS` 仅作 fallback 或删除
- 月度 AI 生成上限：pricing.json 的 max_ai_generation_per_month 与 quota_features.by_plan ai_generation 合并为同一数字（30/1000/5000/-1），避免两个来源
- feature 维度（geo_score/website_audit/citation_check/geo_chat 等）仍走 QuotaFeature，数值按 pricing.json quota_features.by_plan 对齐
- **死键清理（P1）**：`content_optimize` 出现在 _DEFAULT_PLAN_LIMITS 但不在 QuotaFeature 枚举/不在 pricing.json enum/无路由使用 → 派生时原样保留（null 不覆盖），建议清理或补 enum 说明

明确不建议：新建独立的 plan_limit_service 大量复制 quota_engine 逻辑——P1 后每个维度仍需配额/审计/重置，复用框架更稳。

---

## 9. 验收用例（P1，可勾选）

- [ ] **L-01** 免费版第 2 个网站创建被拦（403 PLAN_LIMIT_EXCEEDED，message 含 免费版/1/1/升级提示），第 1 个正常
- [ ] **L-02** 免费版第 31 次 AI 生成被拦（429 PLAN_QUOTA_EXCEEDED，message 含 当前用量 30/上限 30）
- [ ] **L-03** 专业版第 6 个网站创建被拦（5/5）
- [ ] **L-04** 代理版第 11 个席位邀请被拦（10/10）
- [ ] **L-05** 免费版/专业版新增第 1 个席位邀请被拦（max_seats=0，0/0）；已存在本人使用者不受影响
- [ ] **L-06** 关键词：免费版第 6 个追踪被拦（5/5）
- [ ] **L-07** 发布：免费版任何发布被拦（0/0）；专业版月内第 101 篇被拦（100/100）
- [ ] **L-08** 升级立即放宽：free→pro 后第 2 个网站可创建、第 31 次生成可继续
- [ ] **L-09** 降级冻结：pro→free（已 3 网站）后，第 4 个网站创建被拦（PLAN_FREEZED），存量网站可查看，数据未删
- [ ] **L-10** 超额尝试不计入用量：被拦请求后 usage 不变
- [ ] **L-11** 拦截事件有审计记录
- [ ] **L-12** 企业版无任何拦截（-1 不限）

---

## 10. 依赖与前置

- [ ] P0 验收通过（quota_engine ai_generation 由 pricing.json 派生，P0 必修）
- [ ] 席位拦截复用已有邀请端点（backend/routers/organizations.py:138 POST /members/invite，只需加配额拦截，无需新端点）
- [ ] 网站计数主表确认 = brand_profiles（决策 6 已定）
- [ ] agent 触发的生成是否计入 ai_generation 上限（建议计入，同 feature）

---

## 11. 风险与开放问题

| 项 | 风险/问题 | 建议 |
|---|---|---|
| 存量超配用户 | 冻结语义复杂 | 全局开关 `quota.freeze.on_upgrade_check=false` 兼容期 |
| 批量发布部分成功 | 语义歧义 | 整批拒绝并提示 |
| brand vs brand_profile 双表 | 网站计数口径不唯一 | 确认主表后统一 |
| pro.max_seats=0（仅使用者本人） | 若按"0=禁用全部席位"实现会拦死本人 | 已列 L-05；须按**决策 15**判定式 `(成员行数 - OWNER数) > max_seats` 实现（OWNER 恒合法）|
| 自然月 vs 订阅周期 | 免费版无订阅锚定 | 明确自然月（本文件） |
| quota_engine 双源 | 与 pricing.json 冲突 | P0 完成数值对齐/派生后关闭 _DEFAULT_PLAN_LIMITS |

---