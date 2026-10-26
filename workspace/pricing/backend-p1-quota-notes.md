# P1 额度管控实现要点备忘（backend，2026-10-27）

> 依据指挥官「P1 前置」消息 + quota_engine.py 实读。本文件为**实现要点备忘**，非代码。
> 硬约束：P1 派单前不改 backend/frontend/docs/pricing.json/PRICING.md，不 commit。

## 0. P0 终态基线（备忘时点）

- HEAD 28625d95 / 91a96e67（本地领先 origin 29 提交，push 待指挥官授权）
- 全量 1052 passed / 34 skipped / 2 xfailed（2 个 xfailed 为既有，无 failed）
- price_display 终局 ¥0/¥99/¥299/定制；G5 严格独立数组绝对终局；contact_email 走 SALES_CONTACT_EMAIL 环境变量
- 定价专项 84 passed / 0 failed

## 1. 两条实现陷阱（P1 必须避免）

### 陷阱 1：`limits.get(feature, 0)` —— 新增 feature 缺键 = 静默禁用
- 位置：quota_engine.py:257 `limits = self.PLAN_LIMITS.get(plan, {}).get(feature, 0)`
- 风险：0 的语义是「禁用」。P1 新增 website/publish/seat 任一 feature 忘记在 4 档补键 → 该维度静默变「完全禁用」，无报错无日志
- P1 硬性要求：
  - 新增 feature 必须同时在 `_DEFAULT_PLAN_LIMITS` 为全部 4 档补齐键
  - 启动期自检：`_DEFAULT_PLAN_LIMITS` 每 plan 的键集合与 pricing.json 派生的维度**完全对齐**，缺一个 fail-fast
- 现状：已存在 `validate_plan_limits()`（:508，检查 QuotaFeature × plan 缺键）与 `run_quota_self_check()`（:529，启动打印并返回 bool）——**P1 应扩展这两个，不新写一套**

### 陷阱 2：自然月窗口用服务器本地日期，非 UTC
- 位置：quota_engine.py:253 `f"quota:{subject}:{feature}:{date.today().strftime('%Y-%m')}"`
- 风险：服务器若跑 UTC、用户 UTC+8 → 每月 1 日北京 08:00 才重置。免费档 30 次/月最敏感（月初用完要等"还有 8 小时"）
- P1 硬性要求：
  - 窗口 key 时区口径显式化（建议 Asia/Shanghai = Daniel CST），代码注明理由，不依赖服务器默认
  - 加跨月边界测试
- ⚠️ 行为变更：会改变现有 AI 生成额度重置时刻——**P1 交接文档必须显式记录**，让 Daniel 知情

## 2. P1 现状底稿

### 额度当前是「展示」而非「管控」
- max_websites/max_seats/max_publish 仅 5 处引用，全在只读透出（pricing_service.py LIMIT_KEYS 等），无校验
- 用户 free 档可建 100 品牌、发 5000 篇，系统不拦

### 拦截点现状
| P1 维度 | 拦截点 | 现状 |
|---|---|---|
| AI 生成 | ai_generation.py:62 | ✅ 唯一已接 require_quota(AI_GENERATION) |
| 关键词 | seo_keywords.py:68 | ⚠️ KEYWORD_EXPAND 枚举存在，未见 require_quota 接入 |
| 网站数 | brand.py / brand_profiles.py | ❌ 无配额检查 |
| 发布篇数 | publishing.py:70(:210 /batch-publish) / batch_publish.py:60 | ❌ 无配额检查 |
| 席位数 | organizations.py:138 /members/invite | ❌ 无配额检查 |

### 两套机制
| 类型 | 维度 | 机制 | 计数 |
|---|---|---|---|
| 频次型 | AI 生成/关键词 | quota_engine（Redis + 自然月窗口） | 窗口计数，已有 |
| 资源总量型 | 网站/席位 | ❌ 不存在 | 需 DB COUNT，要新建 |

- QuotaFeature 枚举现有 9 项，**无 website/publish/seat** → P1 需新增（陷阱 1 相关）
- `_DEFAULT_PLAN_LIMITS` key 是 feature 名（ai_generation），pricing.json 6 维是资源维度名（max_publish_per_month）——**两套 key 需一层映射**

### 现有错误契约
- 超限 `QuotaExceededError` → 统一 429
- 响应体：quota_type/limit/current（缺套餐名、缺升级提示）
- P1 目标三分：PLAN_LIMIT_EXCEEDED(403) / PLAN_QUOTA_EXCEEDED(429) / PLAN_FROZEN(403)，message 必含「套餐名+当前用量+上限+升级提示」

### 发布计数口径（待 PM）
- publish_records 一行 = 一次平台发布（有 platform/platform_post_id）
- "发布 100 篇" = 100 条 publish_record（一篇发 3 平台算 3 次）？还是 100 篇去重内容？——**计费口径，产品定**

### 数据源
| 维度 | 表 | 关键字段 |
|---|---|---|
| 网站数 | brand_profiles（db_models.py:860） | user_id/organization_id/status(active/archived) |
| 席位数 | organization_members（organization_models.py:31） | organization_id/user_id/role |
| 发布篇数 | publish_records（db_models.py:196） | user_id/platform/publish_time/created_at/status |

## 3. 零风险提前项（可选）

- 读 quota_engine.py 四处：_get_quota_limit / _monthly_key / validate_plan_limits / run_quota_self_check（本备忘已完成）

## 4. 待决策（P1 派单依赖）
1. PM：网站数按哪张表计 / 资源总量 vs 频次 403-429 分界 / 归档是否释放额度
2. 用户：P1 范围（倾向 P1a 资源总量型 3 维 + P1b 频次型 2 维）与 SALES_CONTACT_EMAIL 确认