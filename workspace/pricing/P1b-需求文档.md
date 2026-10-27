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

### 1.2 拦截点（唯一）

| 维度 | 唯一拦截点 | 现状 |
|---|---|---|
| AI 生成 | `backend/routers/ai_generation.py:62` `Depends(require_quota(QuotaFeature.AI_GENERATION))` | ✅ 已接（P1a），P1b 接 quota_usage 权威源 |
| 网站审计 | `backend/routers/geo_audit.py:80` `audit_website_geo` | ❌ 未接，P1b 新增 `Depends(require_quota(QuotaFeature.WEBSITE_AUDIT))` |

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

### 1.5 验收标准

- [ ] AC-1：free 用户当月第 31 次 AI 生成请求 → 429 `PLAN_QUOTA_EXCEEDED`，中文文案含「免费版本月 30 次 AI 生成额度已用完」，detail 含 plan_id=free、usage=30、limit=30
- [ ] AC-2：free 用户当月第 2 次网站审计 → 429 `PLAN_QUOTA_EXCEEDED`（free=1 审计/月）
- [ ] AC-3：pro 用户第 1001 次 AI 生成 → 429；agency 第 5001 次 → 429
- [ ] AC-4：enterprise（-1）无限额拦截，正常放行
- [ ] AC-5：跨月重置：当月用尽后，下月 1 日第 1 次请求放行（自然月窗口）
- [ ] AC-6：Redis 不可用/关闭（memory 模式）时，DB 权威源仍正确计数拦截（指挥官约束①）
- [ ] AC-7：Redis 重启丢数后，从 quota_usage COUNT 幂等重建（决策 20/24；QA 测重建场景）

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

### 2.2 写入约束（指挥官两条硬要求，必须满足）

- **① Redis 可关闭 → 双写挂统一消耗逻辑**：`quota_engine.py:228-236` backend 可为 redis/memory；「与 Redis INCR 同点双写」必须挂在**统一的消耗逻辑**（与 backend 选择无关），memory 模式也必须写 DB——否则 memory 模式 DB 权威源为空、额度恒不超
- **② 幂等原子自增**：quota_usage 用 `usage_count = usage_count + delta` 的**原子自增**（SQL `UPDATE ... SET usage_count = usage_count + 1`，不存在则 INSERT 初始 delta），**不是读改写**；消耗点要么全成功要么全回滚（同一事务内，或先 DB 后 Redis 且失败可重放）——防重放重复计数

### 2.3 迁移

- Alembic 迁移 `p1b_quota_usage_v1`，单 head（接在 `p1a_publish_batch_id_v1` 之后）
- 无存量负担（audit 无存量、saved_keywords 0 行、AI 生成此前走 Redis 无历史 DB 计数——**不做历史回填**，P1b 上线日重置计数基准）

### 2.4 验收标准

- [ ] AC-8：迁移可正向 + 降级（upgrade + downgrade）
- [ ] AC-9：消耗点原子自增并发安全（QA 并发场景：同组织同 feature 同时扣减，计数精确）
- [ ] AC-10：memory 模式（QUOTA_REDIS_ENABLED=0）下 AI 生成仍正确写 quota_usage 并拦截（约束①）
- [ ] AC-11：Redis 丢数 → 从 quota_usage 重建 Redis key（决策 20/24）

## 3. 关键词归属链（saved_keywords）

### 3.1 归属链（决策 21/25，最终口径）

```
organization_members 首选（UniqueConstraint(org,user)）
→ users.organization_id 回落
→ 不可解（多组织无唯一 org / 无 member 且 users.organization_id 空）→ 留 NULL + logger.warning
```

- **必须复用 `org_context.get_user_org_by_db`**（决策 23 唯一权威入口，P1b 禁止写第三套 org 解析）
- 不可解时 WARNING 形式 = `logger.warning` 带结构化字段（user_id / keyword_id / reason=ambiguous_org），可选响应头 `X-Quota-Warning: ambiguous-org`（实现时评估）
- **不做**管理端告警表/告警中心

### 3.2 表与拦截点

- `saved_keywords` 补 `organization_id` 列 + 索引（迁移 `p1b_saved_keywords_org_v1`）
- 写入点唯一：`seo_keywords.py:23-29 _add_tracked_keyword`（补 `organization_id`，从 get_user_org_by_db 取）
- 拦截：`seo_keywords.py:68`（POST /seo/keywords/track）接 `max_keywords` 额度校验（free=5 / pro=50 / agency=200 / enterprise=-1）
- 存量 0 行 → **无需回填**（实跑确认 database/autograph_ai.db saved_keywords=0）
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
- [ ] AC-14：关键词归属正确写入 organization_id（走 org_context.get_user_org_by_db）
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

## 6. 裸 HTTPException 补 data（全站错误体统一）

### 6.1 范围（架构 §6.7 扩展；main.py:476 全局处理器）

- 全站裸 `HTTPException`（无 data 的错误体）补 `data` 字段，与 P1a 错误体统一（success/status/error_code/message/data）
- 目标：前端错误契约可统一消费所有错误（含非额度错误）

### 6.2 风险与回归

- **回归风险**：动 `main.py` 全局处理器，需全量回归（P0 基线 1134 用例）
- 建议：P1b 做，但**独立提交、独立验证**（不与其他 P1b 改动混提交）

### 6.3 验收标准

- [ ] AC-25：全站错误响应体统一（抽查 5 类裸 HTTPException → 均含 data 字段）
- [ ] AC-26：P0 基线全量回归 0 failed（1134 passed 不降）

## 7. 明确排除项（防范围蔓延）

- ❌ P0.5 鉴权加固（78 零鉴权路由，决策 19）——独立阶段，**不并入 P1b**
- ❌ Open API / api_access 对外文案（决策 10）——P2 前置
- ❌ 管理端告警表/告警中心（决策 25）——P1b 范围外
- ❌ saved_keywords 历史回填（存量 0，无需）
- ❌ 死代码 repository.save_keywords 删除（留桩）
- ❌ 新造错误码（复用契约 8 档；确需新码先提指挥官定档）
- ❌ 速率限制/QPS 限流（决策 8 修订：单独需求，需另出需求说明）

## 8. 交付要求（给 @backend / @frontend / @qa）

1. **拦截点唯一 + 落点唯一**（架构 §7 格式）
2. **错误码 + 文案复用契约 8 档**，不得新造码
3. **边界三路径归档清晰**（免费 0 配额 / 冻结态 / 无组织）
4. **明确排除项**（§7）——防止范围蔓延
5. 迁移单 head、可升降级
6. 提交规范：只 add 归属文件、禁 git add -A、不 push（五角色 worktree）
7. P1b 门禁建议：P1a 门禁 7 道 + 新增「quota_usage 写入约束」「归属唯一入口」检查
