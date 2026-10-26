# P1 `_normalize_plan` 技术方案（backend，2026-10-27）

> 依据指挥官 P1 前置派单 + `workspace/pricing/P1-技术底数.md`（§4/§8/§7.3 实读，技术输入）。
> 性质：**方案文档，非代码**。硬约束：不改 backend/、pricing.json、PRICING.md、frontend/、docs/；不 commit。
> 更新：2026-10-27 v3 —— ①增补 Q5 错误契约扩展（据「现有 handler 已够用」修正）；②增补 Q6 Stripe webhook 默认 pro 漏洞；③增补 Q7 并发竞态与席位判定（QA 结论采纳）；④三处自问定案（大小写/空白兼容采纳）。

---

## Q6：Stripe webhook 默认 pro 漏洞（指挥官实跑发现）

**位置**：`stripe_service.py:184`（`_handle_subscription_created`）`org.plan = subscription.get("metadata", {}).get("plan", "pro")` —— 默认 `"pro"`。

**风险**：P1 真按套餐拦截后，免费用户可能被当成专业版（1000 AI 生成 / 5 网站额度）。对比 `updated` 处理器（:189-201）正确写法：`new_plan = metadata.get("plan"); if new_plan: org.plan = new_plan`（有才写）。

**方案**：
- **默认值改 `"free"`**（安全默认，未明确指定套餐时不得给付费权益）
- 或：缺 plan 时不写 org.plan（保持原值）+ warning 告警
- **测试必须**：metadata 无 plan / plan 空串 / plan 未知值
- ⚠️ `create_subscription`（:95）正常路径已正确（metadata 总有 plan），**不要动它**——本条只针对 webhook 兜底默认值

**附带确认**：`price_ids` 硬编码字典（free/pro/agency/enterprise + 环境变量值）设计正确，pricing.json 不含 price_id（Stripe Price 属 P2），记录在案不误改。

---

## Q7：并发竞态与席位判定（QA 结论采纳，需配合实现）

**QA 结论**：P1 必须做 DB 层保护，不接受裸 COUNT 竞态（席位/网站超卖 = P0 商业风险）。测法改用**确定性状态构造**：DB 里 count=limit-1 + 连续调两次 checker，断言第二次 False（不依赖 SQLite 锁脆弱行为）。

**两点配合**：
1. **拦截逻辑独立于路由**：checker 必须是可单独调用的纯逻辑单元（QA 直接构造 DB 状态测），不只内联在路由里
2. **席位两层约束分开**：
   - 同一人重复邀请 → 靠 `organization_members` 已有 `UniqueConstraint('organization_id','user_id')` 天然防重（不需额外逻辑）
   - 总人数超 `max_seats` → 需计数判断

**max_seats=0 判定式（PM 已确认公式）**：`max_seats=0` =「仅保证当前使用者本人」——约束的是「额外开放给谁的席位」。

**判定式（措辞按实跑修正）：`(成员行数 - 排除的OWNER数) > max_seats`** → max_seats=0 时成员行数达 2 即超限（1 人=本人正常）

**计数口径（实跑事实，指挥官核验）**：
- `organization_members` **无 status 字段**（organization_models.py:31-46：id/organization_id/user_id/role/invited_by/joined_at + uq_org_member 唯一约束）——不存在「active 成员数」
- **邀请时即建行**（organizations.py:164 `db.add(new_member)` + commit）——计数 = **已邀请数**（符合产品意图：超席成员不被移除、存量保留可登录）
- 计数 SQL：`SELECT COUNT(*) FROM organization_members WHERE organization_id = :org`
- 同人重复邀请靠 `uq_org_member` 唯一约束天然防重（不额外处理）
- **排除本人：待 PM 定**（建议排除 `role==OWNER`，语义稳定不随「谁点邀请」变化；若允许多 OWNER 需写清语义）

---

## 三处自问定案（指挥官已确认）

1. **大写/空白变体兼容**：采纳「小写化 + strip」——`"PRO"`/`"Pro"`/`" Agency "` 均先小写+去空白再走映射（"pro" 原样 / "personal"→"pro" 等）
2. **batch-publish 走方案 2**（独立判定 + 公共计数函数）——采纳；产品口径（记录条数 vs content_id 去重）PM 未答，保持口径不预设，计数函数入参抽象「本次消耗 N」
3. **Q2 迁移**：列 Daniel 可选后续清理项，非 P1 必要（采纳）

---

## 背景

`backend/services/org_context.py:77-94` 的 `_normalize_plan`：

```python
def _normalize_plan(plan: Optional[str]) -> str:
    """... 未知一律按 free ..."""          # 注释：未知→free
    ...
    return dict(legacy_pairs).get(key, key)  # 实现：未知原样透传
```

**注释与实现不一致**。后果链：未知 plan → `_get_quota_limit`（quota_engine.py:257）`PLAN_LIMITS.get(plan, {}).get(feature, 0)` → **0 = 禁用**。付费用户脏数据 → 全部配额归零，前端只显示「额度 0」，无法自助排查。

脏数据来源：`organization_models.py:22` `plan = Column(String(50), default='free')`，无 CHECK/枚举/外键，任意字符串可写入。

---

## Q1：未知 plan 怎么处理？

**推荐：选项 A + warning 告警（"降级但不沉默"）**，即你的倾向，我认为可行且最优：

- 实现：`_normalize_plan` 尾部改为 `legacy_map.get(key, "free")`（未知 → "free"，与注释一致）
- 同时 `logger.warning("未知 plan '%s' 降级为 free（subject 来源需排查）", plan)` —— 保留可观测性，不静默
- 理由：
  - 付费用户脏数据 → 降级 free（额度小但**能用**），前端显示免费版额度可自助理解，可用性风险最低
  - 付费用户自动**降级到免费**在商业上可接受——但需在告警里带 user_id/org_id 便于运维定位（生产告警渠道待定）
  - 相比选项 B（显式抛错）：付费用户一次脏数据全操作报错，可用性风险更高，且 429/403 语义可能被误读为"套餐冻结"，诊断更困难
- **第三种做法补充**（比 A 更优的可选演进）：降级 free + 在 `/plans` 或额度响应里带上 `plan_normalized: true` / `original_plan` 标记，让用户/前端能看出"额度来自归一化"——但这是 P1 范围外的增强，先做 A+告警即可

**测试要求**：未知 plan / 空 plan / 大小写变体 / 空白变体 / personal / team 各一条用例（见 Q4 测试清单）。

---

## Q2：personal/team 旧值要不要数据迁移？

**结论：不需要生产写操作，组合「写入侧校验 + 读取侧兼容」已足够（选项 2 可选但非必需）。**

理由：
- **写入侧校验（加在 stripe_service 的 org.plan 赋值 + content_optimization VALID_PLANS 已做）**：只允许 4 个新 id，杜绝新脏值写入
- **读取侧兼容（org_context._normalize_plan + seo_quota._LEGACY_PLAN_ID_MAP 已做）**：存量 personal/team 读为 pro/agency，功能正确
- 存量值留在库里不影响正确性——所有读取都过归一化，语义已定
- 一次性 UPDATE 迁移（选项 2）需要生产库写权限 + 窗口 + 回滚，收益是"库干净"但风险/成本高，且不改变任何行为——**建议列为 Daniel 可选的后续清理项**，非 P1 必要

**补充保障（低成本）**：Q4 的应用层写入校验一旦上线，新脏值被挡在门外；旧脏值只读兼容。这已是"不做生产写操作也保证一致性"的答案。

---

## Q3：organizations.plan 写入路径

实跑 `grep` 结果（backend 非测试）：

| 路径 | 位置 | 写入值 | 风险 |
|---|---|---|---|
| stripe_service.create_subscription | `stripe_service.py:102` | `org.plan = plan`（请求透传） | ⚠️ **高危**：plan 来自 checkout 请求体，可写任意字符串 |
| stripe_service.create_subscription（无价格 id 时） | `stripe_service.py:123` | `org.plan = "free"` | 安全 |
| webhook 订阅更新 | `stripe_service.py:184` | `org.plan = metadata.get("plan", "pro")` | ⚠️ metadata 来自 Stripe，理论可控但建议校验 |
| 订阅切换 | `stripe_service.py:201` | `org.plan = new_plan` | ⚠️ 同 create，需校验 |
| 取消订阅 | `stripe_service.py:216` | `org.plan = "free"` | 安全 |
| seo_quota.set_plan | `seo_quota.py:247` | `quota.plan = plan_id`（已走 _normalize_plan_id） | ✅ 已归一化 |

**结论**：
- **存在代码路径会写入任意字符串**：`stripe_service.py:102`（checkout `plan` 请求体透传）与 `:201`（切换订阅的 new_plan）——这两个是 dirty 值主要入口，P1 写入校验必须覆盖它们
- `stripe_service` 的 plan 来源是 Stripe Price/metadata，实际生产由 Stripe 配置约束，但应用层不校验 = 单点失控
- **写入校验点建议**：统一在 `stripe_service` 写 org.plan 的 3 处（:102/:184/:201）加 `_normalize_plan`（或白名单判定），形成"写入前归一化"；`content_optimization VALID_PLANS` 已做（admin 写入）

---

## Q4：写入侧校验 + 存量脏值

**推荐组合（同意你的建议）：应用层写入校验（只允许 4 个新 id）+ 不设 DB CHECK 约束。**

- 不加 DB CHECK：存量行若含其他值，CHECK 会导致迁移失败——正确
- 应用层校验：放 `stripe_service` 3 处 + `content_optimization VALID_PLANS`（已有）+ seo_quota set_plan（已有归一）
- 存量脏值：读取侧 `_normalize_plan` 已兜底为 free（Q1 修复后），不因写入校验而故障

**测试要求**（P1 实现单时逐条入测试）：

| 用例 | 输入 | 期望 |
|---|---|---|
| 未知 plan | `"unknown_plan"` | 归一化为 `"free"` + warning 日志 |
| 空 plan | `""` | `"free"` |
| None plan | `None` | `"free"` |
| 大小写变体 | `"PRO"` / `"Pro"` / `"Agency"` |（建议：小写化后走相同逻辑；`"pro"` 原样 / `"personal"`→`"pro"`，大写变体需明确是否兼容——建议兼容小写化） |
| 空白变体 | `"  pro  "` | `"pro"`（strip 后）|
| 旧值 personal | `"personal"` | `"pro"` |
| 旧值 team | `"team"` | `"agency"` |
| 合法新值 | `"pro"` / `"agency"` | 原样 |

---

## 附：发布计数绕过复核（指挥官 §五）

**复核结论：绕过属实**。

- 单发：`publishing.py:162` / `:283` 写 `publish_records`（两处 INSERT 实读确认）
- 工作流：`workflow_engine.py:472` 写 `publish_records`
- 批量：`batch_publish_service.py` 全文 **无任何 publish_records 写入**（grep INSERT/PublishRecord/session.add 全部为空），`batch_publish.py:60` 走 `_publish_to_platform`（:254）自实现发布
- **若 P1 发布拦截只查 publish_records，`/api/v1/batch-publish` 可绕过**

方案评估：
- **方案 1（根治）**：batch_publish_service 统一走 publishing.py 写库函数 → 改动面大，需回归全部批量发布路径 + 避免双写
- **方案 2（务实，推荐）**：在 `batch_publish.py:60` 独立做配额判定（不依赖 publish_records 计数），用量计入同一计数器 → 改动小，两处计数逻辑需保证 key 一致（建议抽公共计数函数）

产品口径（记录条数 vs content_id 去重）**不预设**，两方案都应支持：计数函数入参抽象为「本次发布消耗 N 次」，口径 A 时 N=发布平台数，口径 B 时 N=去重内容数——由 PM 定后填充。

---

## Q5：P1 错误契约扩展（据指挥官实跑「现有机制已够用」修正）

**结论：不新造错误机制，扩展现有 `quota_exceeded_handler`（main.py:623）+ `QuotaExceededError`（exceptions.py:162）即可。**

### 5.1 现状（实读确认）
- `main.py:623` handler 已返回完整形态 `{success, status, error_code, message, data, timestamp}`，`data` 已有 `quota_type/limit/current/reset_at/plan/upgrade_url` 字段位
- **缺口 G1**：`plan` 硬编码空串 `""`
- **缺口 G2**：`message` = `f"{quota_type}配额已用尽"`，`quota_type` 是英文 feature 名（`ai_generation`）
- `AppException.to_dict()`（exceptions.py:52）已提供 `{code, message, details, timestamp}`，13 个子类现成
- 启动自检 `run_quota_self_check()` 已在 main.py 末尾调用（扩展它纳入键对齐 fail-fast，不新写）

### 5.2 P1 目标错误契约（技术底数 §4.4）
| 错误码 | HTTP | 语义 |
|---|---|---|
| `PLAN_LIMIT_EXCEEDED` | 403 | 资源总量超限（网站/席位已达上限） |
| `PLAN_QUOTA_EXCEEDED` | 429 | 频次配额超限（本月额度用完） |
| `PLAN_FROZEN` | 403 | 套餐被冻结 |

message 必含：套餐名 + 当前用量 + 上限 + 升级提示。

### 5.3 Q5 决策：`plan` 字段填什么？

**推荐方案 iii：`plan` 填中文名（用户可读）+ 另加 `plan_id`（机器可读）**，标注待 PM 确认：
- `plan`: 免费版/专业版/代理版/企业版（用户看到中文，不是 agency）
- `plan_id`: free/pro/agency/enterprise（前端逻辑判断「是否可升级」等）
- 前端已有 `planNames.ts` 单一事实源，中文名映射现成
- 备选：方案 i（只中文名）或方案 ii（只 id）——均可行，但 iii 最全

### 5.4 实施要点（P1 实现单时）
1. 扩展 `QuotaExceededError`（或新增 3 个子类）携带 plan_name/plan_id/current/limit/upgrade_url
2. 扩展 `quota_exceeded_handler`：填 plan/plan_id、改 message 文案（套餐名+用量+上限+升级提示）
3. 前端工作量应很小：确认新错误码可识别 + 中文文案（error-handler 已有消费范式）
4. 复用既有 403/429 全局映射，不新造机制

---

## Q8：发布计数维度预留（指挥官方案 A 推荐，PM 硬阻塞未答）

**现状事实**：`publish_records` 只有 `user_id`、无 `organization_id`（db_models.py:196）；网站（brand_profiles）与席位（organization_members）都有 org 维度。按用户计 → agency 10 席位 = 每人各 100 篇（10 人 1000 篇/月），成本敞口大。

**推荐方案 A（预留抽象，按指挥官建议）**：publish_records 加 `organization_id` 字段 + 迁移，与另两维一致。P1 计数函数入参用 org_id，内部 join 或直查。

**预留设计（不改表，方案层面）**：
- 计数函数签名抽象：`count_delta(plan, subject_type, subject_id, amount) -> (ok, current, limit)`，subject_type ∈ {user, org}，P1 实现时按 PM 拍板填充：
  - 若 PM 选「按用户计」：subject_id = user_id（SQL `WHERE user_id=:id`）
  - 若 PM 选「按组织计」（方案 A）：subject_id = org_id（需 publish_records 加 org_id 列或 join user->org）
- 内部统一走 quota_engine 或 DB COUNT 抽象，路由层不感知口径差异
- free.max_publish_per_month=0（Daniel 定稿）是否拦免费用户发布 —— **待 PM 确认**（① 影响 P1 是否拦免费发布）
- 归档是否释放网站额度 —— 待 PM 确认

**测试要求**：两种口径各一条用例（同一 org 两人发布 / 同一 user 两 org 发布），切换口径只需换 subject_id 解析

---

## 给 PM/指挥官的待确认清单

1. 未知 plan 降级 free + 告警：确认「降级但不沉默」为最终策略？
2. 大写/空白变体是否兼容（建议兼容小写化+strip）？
3. batch-publish 计数走方案 2（独立判定 + 公共计数函数）？
4. 发布计数口径 A/B 由 PM 定，P1 实现时传入计数函数
5. **错误响应 plan 字段：方案 iii（中文名 + plan_id）待 PM 确认？**
6. 三码 message 文案模板待 PM 确认（中文套餐名）