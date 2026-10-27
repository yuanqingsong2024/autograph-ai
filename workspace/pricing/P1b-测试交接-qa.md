# P1b 测试交接 —— @qa（2026-10-28 更新：T1~T4 全部转绿）

> 权威源：`workspace/pricing/P1b-权威口径速查表.md`（冲突时以它为准）
> 需求文档：`workspace/pricing/P1b-需求文档.md`
> 本文件记录：每个 AC 对应用例编号、实跑证据、变异自测记录、已知未覆盖项。

## 0.0 最终状态（2026-10-28 更新）

**P1b 4 文件 36 用例全部转绿**（@backend 批次 1/2/3 落地后随实现逐批转绿）：
- T1 quota_usage：8 passed（@backend 594c8558 批次1）
- T2 频次型错误体：11 passed（@backend 81394042 批次2）
- T3 关键词维度：12 passed（@backend 批次3）
- T4 归属统一：5 passed
- 全量：1170 passed / 34 skipped / 2 xfailed / 0 failed（基线 1134 + 36 P1b 用例）
- 卫生门禁 EXIT=0、P1a 门禁 REAL_EXIT=0

⚠️ 本文件后文保留每用例的「最初判定 + 转绿记录」，便于追溯 xfail→passed 的演进。

## 0.1 ⚠️ 指挥官自我更正（速查表 §12，2026-10-28）—— 关键词超限 = 资源总量型

原派单写「free 存满 5 个后第 6 个被 429 + QUOTA_EXCEEDED 拦截」——**已作废**。
正确口径（PM §3.3 + 指挥官实跑 resource_quota.py）：
- 关键词限额 = **存量追踪个数**（free 5 / pro 50 / agency 200 / enterprise -1）→ **资源总量型**
- 错误码 **PLAN_LIMIT_EXCEEDED**（403），❌ 不是 QUOTA_EXCEEDED（429）
- 文案：`您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。`
- 实现要点：`RESOURCE_FEATURES` 补 keyword **且** `check_resource_quota` 加 `elif feature == "keyword"` 分支
  + `count_saved_keywords(db, org_id)`（按 organization_id COUNT）——否则 else 分支 ValueError → 500 硬崩
- 限额权威源 = pricing.json `limits.max_keywords`（resource_quota 路径），❌ 不是 quota_engine / keyword_expand
- 删除立即释放（物理删，与 website/seat 同语义）
- T2（频次型 AI 生成/网站审计）**不受影响**，仍 429 频次型 ✅

## 0. 概览

| 批次 | 测试文件 | 用例数 | 状态（2026-10-28 实跑） |
|---|---|---|---|
| T1 quota_usage | `backend/tests/unit/test_p1b_quota_usage.py` | 8 | **8 passed**（@backend 已落地，全绿） |
| T2 频次型错误体 | `backend/tests/unit/test_p1b_quota_contract.py` | 11 | 6 passed / 5 xfailed（3 缺口未落地） |
| T3 关键词维度 | `backend/tests/unit/test_p1b_keyword_quota.py` | 10 | 10 xfailed（全部未落地） |
| T4 归属统一 | `backend/tests/unit/test_p1b_org_unification.py` | 5 | 2 passed / 3 xfailed（ORDER BY 未落地） |
| 合计 | 4 文件 | 34 | **16 passed / 18 xfailed / 0 failed** |

- 卫生门禁：`scripts/qa_test_hygiene_check.py` EXIT=0（独占段 997_500 / 997_600 / 997_700 / 997_800 全仓唯一）
- xfail 语义：`strict=False`，@backend 落地后转绿（移除标记）；当前红 = 真实待实现项

## 1. T1 quota_usage（`test_p1b_quota_usage.py`，8 用例，已转绿）

### AC 对应

| AC（需求 §2.4） | 用例 | 断言要点 | 实跑 |
|---|---|---|---|
| AC-9 表结构 | `test_quota_usage_table_exists_with_required_columns` | 6 列齐全（subject_type/subject_id/feature/month/usage_count/updated_at） | ✅ |
| AC-9 唯一键 | `test_quota_usage_unique_constraint_on_subject_feature_month` | 同一组合重复写 → 1 行 + usage_count 自增（非新增行） | ✅ |
| AC-9 原子自增 | `test_quota_usage_atomic_increment_accumulates` | **走实现路径** consume_or_raise×20 → usage_count==20 | ✅ |
| AC-10 memory 写库（静默失效防线） | `test_memory_mode_writes_quota_usage_db` | REDIS_ENABLE=0（默认）consume 一次 → DB 有行（subject_type=org / month 正确 / count=1） | ✅ |
| AC-10 连续累计 | `test_consume_or_raise_repeated_increments_db` | consume×3 website_audit → count==3（非恒 1 / 非新行） | ✅ |
| 失败不写 | `test_consume_failure_does_not_write_quota_usage` | free 耗尽后第 N+1 次抛 QuotaExceededError → DB 仍 == limit（失败不计数） | ✅ |
| 跨月 | `test_month_rollover_creates_new_row` | 上月/本月各写 → 2 个独立行（不累加） | ✅ |
| 迁移 | `test_alembic_single_head_and_upgrade_isolated_db` | 隔离库 alembic upgrade 成功 + 单 head | ✅ |

### 变异自测（隔离副本 /tmp，工作区未动）

| # | 变异 | 目标用例 | 结果 |
|---|---|---|---|
| A | 删掉 `consume_or_raise` 成功路径的 `_persist_usage` 调用（memory 不写库） | `test_memory_mode_writes_quota_usage_db` | ✅ 红 |
| B | upsert `DO UPDATE` → `DO NOTHING`（第二次漏计） | `test_quota_usage_atomic_increment_accumulates` | ✅ 红 |
| C | `_persist_usage` 移到 raise 之前（失败也写库） | `test_consume_failure_does_not_write_quota_usage` | ✅ 红 |
| D | upsert `SET usage_count = excluded`（覆盖为 1 不累计） | `test_quota_usage_atomic_increment_accumulates` | ✅ 红 |

> ⚠️ 教训：`test_quota_usage_atomic_increment_accumulates` 最初用测试自写 SQL 直接插库 → 变异 B/D 抓不到（用例绿）。
> 改为**走实现路径**（consume_or_raise）后变异被抓。**关键用例必须走实现路径，否则变异失效。**

## 2. T2 频次型错误体（`test_p1b_quota_contract.py`，11 用例）

### AC 对应

| AC | 用例 | 断言要点 | 实跑 |
|---|---|---|---|
| AC-28 message 无英文 | `test_frequency_exceeded_message_no_english_feature` | `not re.search(r'[a-z_]{4,}', message)` + 含「AI 生成」 | ❌ xfail（exceptions.py:166 仍 `f"{quota_type}配额已用尽"`） |
| AC-28 契约模板 | `test_plan_quota_exceeded_message_matches_contract_template` | PlanQuotaExceededError 已含模板片段（您的/本月/次/额度已用完/已用/额度将于下月1日重置…） | ✅ passed |
| AC-29 data.plan 非空 | `test_frequency_exceeded_data_plan_nonempty` | details.plan/plan_id/upgrade_url 非空 | ❌ xfail（QuotaExceededError 构造无 plan） |
| AC-29 真实套餐 | `test_frequency_exceeded_data_plan_is_real_tier` | pro 组织超限 → details.plan=='pro'（防硬编码 free） | ❌ xfail（quota_middleware 未传 plan） |
| quota_type machine code | `test_frequency_exceeded_data_quota_type_machine_code` | details.quota_type=='ai_generation'（保持英文） | ✅ passed |
| FEATURE_NAMES_CN | `test_feature_names_cn_mapping` | ai_generation→AI 生成 / website_audit→网站审计（唯一来源） | ✅ passed |
| FEATURE_NAMES_CN keyword | `test_feature_names_cn_has_keyword` | keyword→关键词（T3 需要） | ❌ xfail（现只有 keyword_expand） |
| LIMIT_KEY_TO_FEATURE | `test_limit_key_to_feature_extended` | max_ai_generation_per_month/max_website_audit_per_month/max_keywords 三映射 | ❌ xfail（现只有 website/publish/seat） |
| pricing.json 限额 | `test_pricing_json_frequency_limits` | free ai_generation=30/website_audit=1/keyword=5；pro keyword=50；agency keyword=200；四档都含 max_keywords | ✅ passed |
| enterprise 不限 | `test_enterprise_unlimited_never_rejected` | enterprise -1 → 连耗 5 次全成功 | ✅ passed |
| P1a 回归 | `test_p1a_error_codes_regression` | PLAN_LIMIT_EXCEEDED 403 / PLAN_QUOTA_EXCEEDED 429 / QUOTA_EXCEEDED 429 / PLAN_NO_ORG 403 / PLAN_IDENTITY_MISSING 401 | ✅ passed |

### 变异自测

| # | 变异 | 目标用例 | 结果 |
|---|---|---|---|
| 1 | pricing.json free ai_generation 30→99 | `test_pricing_json_frequency_limits` | ✅ 红 |
| 2 | FEATURE_NAMES_CN ai_generation→'AI生成X' | `test_feature_names_cn_mapping` | ✅ 红 |
| 3 | PlanQuotaExceededError message 去「额度将于下月1日重置」 | `test_plan_quota_exceeded_message_matches_contract_template` | ✅ 红 |

## 3. T3 关键词维度（`test_p1b_keyword_quota.py`，10 用例，全部 xfail = 未落地）

| AC | 用例 | 断言要点 |
|---|---|---|
| 模型列 | `test_saved_keyword_has_organization_id_column` | SavedKeyword.organization_id 列 + 索引（p1b_saved_keywords_org_v1） |
| 表列 | `test_saved_keywords_table_has_org_column` | PRAGMA 含 organization_id |
| 组织级计数（速查表 §6.2） | `test_org_level_count_two_members_three_each` | 2 人×3 → 组织总量 6（非每人 3）→ `_get_tracked_keywords` 必须按 organization_id 过滤 |
| 第 6 个 403（§12 更正） | `test_free_sixth_keyword_rejected_403_limit_exceeded` | free 存满 5 → 第 6 个 **403 + PLAN_LIMIT_EXCEEDED**（❌ 非 429）+ 文案「最多支持 5 个关键词，当前已有 5 个」+「升级套餐可解锁更多」 |
| 不硬崩 500（§12.3.2） | `test_keyword_over_limit_not_500` | `check_resource_quota(db, "keyword", ...)` 不得 raise ValueError（500）→ allowed=False/limit=5/usage=5 |
| pro=50（§6 陷阱 + §12） | `test_keyword_limit_pro_50_not_keyword_expand` | pricing.json limits.max_keywords：pro=50/agency=200/free=5/enterprise=-1 + LIMIT_KEY_TO_FEATURE.max_keywords→keyword + RESOURCE_FEATURES 含 keyword（⚠️ 不是 keyword_expand -1；resource_quota 权威源，非 quota_engine） |
| 计数口径（§12.3.5） | `test_count_saved_keywords_by_org` | count_saved_keywords 按 organization_id：组织 A 2人×2=4、组织 B 1=1 |
| 删除释放（AC-13） | `test_delete_keyword_releases_quota` | 存 5 删 1 → 能再存 1 |
| Session 归属链（§11 陷阱） | `test_session_context_org_parsing_returns_real_org_id` | Session 语境下 get_user_org_by_db 返回真实 org（非 None）→ 需 Session 兼容解析 |
| 无静默降级（§11.6） | `test_org_parsing_failure_logs_error_not_silent` | 解析失败必须抛错或 logger.error（禁 except→None） |
| 跨组织隔离 | `test_cross_org_isolation` | 组织 B 用户看不到组织 A 关键词 |
| 拦截点位置（§6.3） | `test_track_endpoint_quota_check_before_write` | 校验出现在 `_add_tracked_keyword` 之前（三形态入参共用一处） |

> 未做变异自测：当前全 xfail（实现未落地），变异目标不存在。@backend 落地后**必须补变异**（尤其：组织级计数改回 user_id 过滤应红、pro 用 keyword_expand 应红、Session 解析 None 应红）。

## 4. T4 归属统一（`test_p1b_org_unification.py`，5 用例）

| AC | 用例 | 断言要点 | 实跑 |
|---|---|---|---|
| ORDER BY（速查表 §5.3 [5]） | `test_get_user_org_has_order_by_joined_at` | get_user_org 的 OrganizationMember 查询含 ORDER BY joined_at ASC | ❌ xfail（仍 .first() 无 ORDER BY） |
| 两路径同 org | `test_multi_org_user_both_paths_same_org` | 多组织用户 get_user_org 与 get_user_org_by_db 选同一 org（**插入序与 joined_at 序故意相反**——无 ORDER BY 时必不一致，能区分实现） | ❌ xfail |
| 签名未变更（§8.1） | `test_require_quota_signature_no_db_depends` | require_quota 无 db 参数、无 Depends(get_db) | ✅ passed |
| 17 路由零变更 | `test_frequency_router_signatures_unchanged` | 11 个路由文件 require_quota 调用无 db 扩展 | ✅ passed |
| plan 真实（§8.4 方案二） | `test_get_user_org_by_db_returns_real_plan` | get_user_org_by_db 返回真实 plan（pro）非硬编码 free | ❌ xfail |

> 变异自测：`test_require_quota_signature_no_db_depends` 变异（require_quota 加 db 参数）→ ✅ 红。
> ⚠️ 关键：`test_multi_org_user_both_paths_same_org` 的种子**插入序与 joined_at 序相反**（先插较晚 org 再插最早）——否则 `.first()` 碰巧选对 → xpass 假绿（曾踩过，已修正）。

## 5. 已知未覆盖项

1. **T2 message 逐字模板**：断言为「片段包含」（您的/本月/次/额度已用完/已用/重置句）——@backend 落地后建议核对**逐字**（含「{套餐名}」中文映射 PLAN_NAMES_CN、空格细节）。
2. **T2 data.plan 中文名**：`test_frequency_exceeded_data_plan_is_real_tier` 断言 `plan=='pro'`（machine code 形态）。需求文档说 data.plan 是**中文名**（前端 planNames.ts 映射 plan_id）——@backend 落地后需按实际契约确认 plan 字段存中文还是 plan_id 存英文，两者都非空即可。
3. **T3 存量回填**：速查表 §6.1 要求「存量数据回填正确（无法归属的留 NULL，不瞎猜）」——当前用例未覆盖回填迁移（saved_keywords 存量 0 行，需求 §2.3 说无存量负担；若实际有存量需补迁移测试）。
4. **T3 POST /track 三形态入参**：`test_track_endpoint_quota_check_before_write` 是源码位置断言（校验在写入前）——@backend 落地后建议补**运行时**三形态测试（Query / Body(dict) / 直传 str 各调一次）。
5. **T4 方案二（plan 真实）**：指挥官 §8.4 说"可选"——若 @backend 不实现方案二，`test_get_user_org_by_db_returns_real_plan` 保持 xfail 并**与 @pm 确认是否必须**（P1a 不依赖它，非阻塞）。
6. **quota_usage 回滚语义**：需求 §2.2 约束③「消耗点全成功或全回滚」——@backend 实现为「双写失败记 ERROR 不回滚」（决策 29 B 形态 DB 权威源优先）。我的测试**未断言回滚**（与决策 29 一致）。若后续改回 A 形态需补用例。
7. **Redis 重建**（AC-11）：需求 §2.4 AC-11「Redis 丢数 → 从 quota_usage COUNT 幂等重建」——**未覆盖**（本机无 Redis，跳过；需 @backend 提供重建函数后补单测）。

## 6. 提交状态

- 测试文件 4 个：`backend/tests/unit/test_p1b_*.py`（属 @qa，未提交——等指挥官验收口径）
- 本交接文档：`workspace/pricing/P1b-测试交接-qa.md`（新增，未提交）
- 未动：`backend/services|routers|models|alembic`、`frontend`、`scripts`（各属 @backend/@frontend/@orchestrator）
- 卫生门禁 EXIT=0；P1b 汇总 16 passed / 18 xfailed / 0 failed；全量待跑
