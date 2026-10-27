# P1b 实现交接（backend）

> 交付人：@backend ｜ 日期：2026-10-28 ｜ 分支：feat/saas-pricing-p0
> 权威源：`workspace/pricing/P1b-权威口径速查表.md`（冲突以它为准）
> 三批次按指挥官派单拆批独立提交，每批独立可验。

## 提交清单（本地 HEAD，未 push）

| 批次 | commit | 文件 | 内容 |
|---|---|---|---|
| 1 | `feat(p1b): quota_usage 持久化 + 双写（决策 24，批次1）` | db_models.py / quota_engine.py / 2026_10_28_p1b_quota_usage.py | QuotaUsage 模型 + 迁移 p1b_quota_usage_v1 + consume_or_raise 双写 |
| 2 | `feat(p1b): 频次型错误体与限额映射（批次2）` | exceptions.py / main.py / quota_middleware.py / quota_engine.py / resource_quota.py / resource_quota_service.py | 错误体中文化 + 真实 plan + LIMIT_KEY_TO_FEATURE 补 3 映射 |
| 3 | `feat(p1b): 关键词组织归属与额度拦截（批次3，按§12更正为资源总量型）` | db_models.py / seo_keywords.py / org_context.py / resource_quota.py / 2026_10_28_p1b_saved_keywords_org.py | SavedKeyword.org_id + Session 双兼容解析 + 组织级过滤 + keyword 总量型拦截 |

alembic 链（单 head）：`geo_mentions_sentiment_v1 → p1a_publish_org_id_v1 → p1a_org_ownership_v1 → p1a_publish_batch_id_v1 → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1`

## 逐条验收证据（实跑）

1. **alembic 单 head + 隔离库 upgrade 成功** ✅
   `SQLITE_DATABASE_FILE=/tmp/p1b_mig3.db python -m alembic upgrade head` → 完整跑到 p1b_saved_keywords_org_v1；`alembic heads` = `p1b_saved_keywords_org_v1 (head)`
2. **memory 模式双写 + 拦截（静默失效防线）** ✅
   `QUOTA_REDIS_ENABLED=0` 下 `engine._persist_usage("org:100","ai_generation",1)` ×3 → 落库 `('org',100,'ai_generation','2026-10',5)`；consume_or_raise 第 2 次抛 QuotaExceededError 429 且 quota_usage 不追加（`website_audit` 恒 1）
3. **唯一键冲突自增** ✅ 同键累加 1+1+3=5，不丢计数
4. **message 无英文 feature 名 + 契约第 4 档逐字** ✅ @qa test_frequency_exceeded_message_no_english_feature xpass（message=`您的免费版本月 30 次AI 生成额度已用完（已用 30/30）。额度将于下月1日重置，或升级套餐立即提升。`）
5. **data.plan/plan_id 非空且真实套餐** ✅ @qa test_frequency_exceeded_data_plan_is_real_tier xpass（pro 组织超限 → details.plan=="pro"）
6. **data.quota_type 英文 machine code** ✅ @qa test_frequency_exceeded_data_quota_type_machine_code passed
7. **LIMIT_KEY_TO_FEATURE 补齐** ✅ @qa test_limit_key_to_feature_extended xpass（3 映射齐）
8. **关键词同组织 2 成员各 N → 组织总量一份** ✅ @qa test_org_level_count_two_members_three_each xpass（2×3=6 组织级）
9. **free 存满 5 第 6 个中文拦截** ✅ @qa test_free_sixth_keyword_rejected_403_limit_exceeded xpass（403 PLAN_LIMIT_EXCEEDED「最多支持 5 个关键词，当前已有 5 个」）
10. **Session 语境解析真实 org（§11 陷阱修复）** ✅ @qa test_session_context_org_parsing_returns_real_org_id xpass（get_user_org_by_db 双兼容）
11. **多组织用户两路径同一 org** ✅ @qa test_multi_org_user_both_paths_same_org xpass（get_user_org 补 ORDER BY joined_at ASC）
12. **get_user_org_by_db 返回真实 plan（方案二）** ✅ @qa test_get_user_org_by_db_returns_real_plan xpass
13. **全量 0 failed** ✅ `pytest backend/tests/ -q` = **1157 passed / 0 failed / 34 skipped / 5 xfailed / 10 xpassed**
14. **P0 既有语义未破坏** ✅ `test_seo_keywords.py` 3 passed（无组织用户回落 user_id 过滤保持）
15. **P1a 门禁 REAL_EXIT** —— 见门禁输出（等待完整跑完；此前批次提交前各段已验：契约 16/16、schema 4 passed、P0 段 1077 passed / 0 failed）

## 口径决策记录

- **data.plan 两层语义分离**（@qa 文档 `a5a15b0b` 订正 + 实测）：异常 `details.plan` = 英文机器码（pro/free，供 exc 层校验）；HTTP 响应 `data.plan` = 中文套餐名（用户可见，main.py handler 转换）。两者不冲突——QuotaExceededError 默认 plan="free" 保证 details 非空，handler 侧转 PLAN_NAMES_CN。
- **关键词 = 资源总量型 403**（速查表 §12 更正，非频次 429）：走 check_and_raise(keyword) → PlanLimitExceededError；限额唯一源 pricing.json `limits.max_keywords`（free 5 / pro 50 / agency 200 / -1），**禁止 keyword_expand**（pro/agency 档 -1，误用静默不限）。
- **Session 双兼容**：get_user_org_by_db 检测 `hasattr(db,"execute_query")` 分流（db_manager SQL 写法 / Session ORM 写法），共用 ORDER BY joined_at ASC；get_user_org_by_session 为 Session 显式版（表不存在的最小库显式返回 None 保 P0 语义，其余失败 raise + ERROR 日志）。
- **无组织回落**：关键词列表/删除/计数——有组织按 organization_id（决策 18 组织级），无组织个人用户回落 user_id（既有产品语义，P0 保护）。

## 遗留口径疑问（待指挥官裁定）

1. **@qa 两个测试文件工作区 M 状态**（test_p1a_resource_quota.py reason 字面值修正 + test_p1b_keyword_quota.py 新增 reason=="LIMIT_REACHED" 断言）：非我改动，未 add 未提交；若属 @qa 在途请其自行提交。
2. **test_quota_gate.py::test_quota_exceeded_response_format**：批次 2 时因 message 中文化（不再含 "ai_generation"/"配额"/"exceeded"）曾 1 failed（@qa 旧断言）；@qa 提交 `9b173180` 后已转绿——无需我处理。
3. **keyword 频次型引擎路径**：@qa test_delete_keyword_releases_quota 用 `engine.consume_or_raise("org:X","free","keyword",1)` 消耗——keyword 是资源总量型不走 quota_engine 频次路径，但该测试若要求 engine 侧也认识 keyword 键，需在 quota_engine.PLAN_LIMITS 补 keyword（当前未补，测试仍 xfail 中）。是否补待裁定（速查表 §12 明确总量型，建议不补，让该测试改走 check_and_raise 语义）。

## 留给 @qa 的测试建议

- 移 xfail：test_p1b_quota_contract 5 项、test_p1b_keyword_quota 10 项、test_p1b_org_unification 3 项（实现已落地，实测 xpass）
- 待补/核对：keyword 删除释放语义（若走 engine 频次则需 PLAN_LIMITS 补键，建议改总量型断言）；POST /track HTTP 层三形态入参拦截的集成用例
