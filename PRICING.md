# 定价口径（唯一事实源）

> 本文件是**人类可读**的定价说明，由仓库根目录 [`pricing.json`](./pricing.json) 派生。
> **机器可读的唯一事实源是 `pricing.json`**。后端 `GET /api/v1/billing/plans`、前端 `Pricing.vue`、`docs/使用说明.md`、`DEVELOPMENT_PLAN.md` 均应从 `pricing.json` 派生，禁止在其它位置硬编码价格或权益。
>
> - 口径定稿人：Daniel
> - 定稿日期：2026-10-21
> - 定价版本：1.0.0
> - 币种：CNY
> - 支付方式：**仅信用卡**

## 1. 套餐总览

> 下表为机器可读口径表，数值与 `pricing.json` 逐项一致，供一致性校验脚本直接解析。
> `0` = 不提供该能力；`-1` = 不限。

| 套餐 | 价格 | 周期 | 网站 | AI 生成 | 关键词 | 发布 | 席位 |
|---|---|---|---:|---:|---:|---:|---:|
| 免费版 | ¥0 | 永久 | 1 | 30 | 5 | 0 | 0 |
| 专业版 | ¥99 | 月 | 5 | 1000 | 50 | 100 | 0 |
| 代理版 | ¥299 | 月 | 20 | 5000 | 200 | -1 | 10 |
| 企业版 | 定制 | 定制 | -1 | -1 | -1 | -1 | -1 |

资源上限字段对照（与 `pricing.json` 的 `limits` 对象一一对应）：

| max_* 字段 | 免费版 | 专业版 | 代理版 | 企业版 |
|---|---:|---:|---:|---:|
| `max_websites` | 1 | 5 | 20 | -1 |
| `max_ai_generation_per_month` | 30 | 1000 | 5000 | -1 |
| `max_keywords` | 5 | 50 | 200 | -1 |
| `max_publish_per_month` | 0 | 100 | -1 | -1 |
| `max_seats` | 0 | 0 | 10 | -1 |
| `max_website_audit_per_month` | 1 | -1 | -1 | -1 |

取值约定：`-1` = 不限；`0` = 不提供该能力（不承诺该维度）；正整数 = 上限。`limits` 中不使用 `null`。

> `max_seats` 特例：`0` = **仅当前使用者本人，不开放团队席位扩展**（不等同于零容量禁用）。此项已由 PM 决策 5 确认（决策人：诗韵，2026-10-27），依据 `workspace/pricing/PM-决策记录.md`。
> 审计维度：`max_website_audit_per_month` free=1 / pro=-1 / agency=-1 / enterprise=-1 为**定稿外推**（来源：前端旧文案「审计每月 1 次」），按 PM 决策 5 保留现值；`PRICING.md` / `pricing.json` 已按该决策落盘。

## 2. 免费版（¥0）

适合个人体验与单站点试用。

**包含**

- 1 个网站
- 每月 30 次 AI 生成
- 基础 SEO 分析
- 5 个关键词追踪
- GEO 只看分（仅评分，不含优化）
- 网站审计 1 次/月

**不包含**

- Answer Block 优化
- 批量生成
- 多平台发布
- API 访问

## 3. 专业版（¥99/月）

适合专业内容创作者与多站点运营。

**包含**

- 5 个网站
- 每月 1000 次 AI 生成
- 50 个关键词追踪
- 高级 SEO 分析
- GEO 优化
- Answer Block 优化
- 趋势追踪
- 流量预警
- 发布 100 篇/月

**不包含**

- 批量生成
- API 访问
- 私有部署

> 原前端标注为「规划中」的团队协作、标注为「实验」的 API 访问，均不进入正式套餐。

## 4. 代理版（¥299/月）

适合代理机构和交付团队。

**包含**

- 20 个网站
- 每月 5000 次 AI 生成
- 200 个关键词追踪
- 10 个团队席位
- 完整 API 访问
- 白标
- 批量生成
- 优先支持

**不包含**

- 私有部署

## 5. 企业版（定制）

适合大型企业私有部署与合规要求。

**包含**

- 不限网站数量
- 不限 AI 生成次数
- 不限关键词追踪
- 不限团队席位
- 私有部署
- SSO 单点登录
- SLA 服务等级协议
- 7×24 专属支持

**不包含**

- API 访问（定稿未授予）

> 企业版不公开价格：JSON 中 `price` 为 `null`，展示使用 `price_display` = 定制。

## 6. 资源上限字段（P1 额度拦截用）

`pricing.json` 中每个套餐的 `limits` 对象直接供后端额度拦截使用，共 6 个字段：

- `max_websites`：可管理网站数
- `max_ai_generation_per_month`：每月 AI 生成次数
- `max_keywords`：关键词追踪数
- `max_publish_per_month`：每月发布篇数
- `max_seats`：团队席位数
- `max_website_audit_per_month`：每月网站审计次数

均为**月度**计量（与「/月」口径一致），避免出现「/天」与「/月」混用导致的跨周期换算问题。

功能开关使用 `capabilities` 布尔对象：`basic_seo`、`advanced_seo`、`geo_score`、`geo_optimization`、`answer_block_optimization`、`trend_tracking`、`traffic_alert`、`batch_generation`、`multi_platform_publish`、`api_access`、`white_label`、`priority_support`、`dedicated_support_24x7`、`private_deployment`、`sso`、`sla`。

`quota_features.by_plan` 按后端 `QuotaFeature` 枚举提供**按次功能**的月度额度，与 `limits`（订阅级上限）并存，计费周期为自然月。

## 7. 变更流程

1. 修改 `pricing.json`（唯一事实源）。
2. 重新生成或同步 `PRICING.md`。
3. 同步后端 `GET /api/v1/billing/plans` 与前端 `Pricing.vue` 的派生逻辑。
4. 同步 `docs/使用说明.md` 与 `DEVELOPMENT_PLAN.md` 的定价表。
5. 运行一致性校验，确认各处与 `pricing.json` 数值完全一致。

价格与权益的变更需要产品定稿，架构与实现不得自行调整数字。
