【编排方实测反馈 · 请纳入本卡范围】

编排方把 quota 卡 + collector 卡（均已 done 并合并）+ 你当前 worktree 的未提交改动
组合到一个隔离 worktree，在真实 PostgreSQL 16 下跑全量：

    15 failed, 1471 passed, 8 skipped, 2 xfailed  (90.97s)

基线：修复前 115 failed ⇒ 三卡合计已消掉 100 条。

剩余 15 条全部失败清单（pytest lastfailed 原文）：

    tests/unit/test_keyword_domain_preexisting_bugs.py::test_geo_score_text_error_path_refunds_quota_exactly_once
    tests/unit/test_p1a_batch_operations_auth.py::test_delete_own_record_releases_monthly_quota
    tests/unit/test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota
    tests/unit/test_p1a_publish_consistency.py::test_alembic_head_has_publish_org_id_column
    tests/unit/test_p1a_publish_consistency.py::test_alembic_publish_org_id_column_nullable_and_indexed
    tests/unit/test_p1a_resource_quota.py::TestSeatQuota::test_seat_agency_eleventh_allowed
    tests/unit/test_p1a_resource_quota.py::TestSeatQuota::test_seat_agency_twelfth_rejected
    tests/unit/test_p1a_resource_quota.py::TestSeatQuota::test_seat_free_max_zero_owner_only_allowed
    tests/unit/test_p1a_resource_quota.py::TestSeatQuota::test_seat_free_two_members_rejected
    tests/unit/test_p1a_resource_quota.py::TestSeatQuota::test_seat_concurrency_second_rejected
    tests/unit/test_p1a_resource_quota.py::TestPublishQuota::test_publish_at_limit_rejects_next
    tests/unit/test_qa_r4_sql_portability.py::test_tag_relation_insert_is_idempotent
    tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_past_expiry_consistent_across_representations
    tests/unit/test_temp_result_repository_tz.py::TestTimeZoneAgnosticExpiry::test_create_writes_aware_utc_expiry_and_session_not_expired
    tests/unit/test_temp_result_repository_tz.py::TestMutationDiscrimination::test_legacy_naive_compare_breaks_aware_row

分类与要求：

1. 你正在改的两个文件仍失败（test_p1a_batch_operations_auth.py 2 条、
   test_p1a_publish_consistency.py 2 条）=> 你的修复不完整，必须继续。
   注意：编排方组合的是你最新一次 patch 之后的状态（17:42:58 改的
   test_qa_r2_batch_publish_status.py 已包含，test_p1a_publish_consistency.py 是 17:21 的版本）。

2. 你尚未覆盖的新文件（必须纳入本卡范围）：
   - backend/tests/unit/test_p1a_resource_quota.py（5 条）
   - backend/tests/unit/test_qa_r4_sql_portability.py（1 条）
   - backend/tests/unit/test_keyword_domain_preexisting_bugs.py（1 条）

3. 不属于本卡的 3 条：test_temp_result_repository_tz.py 的 3 条属于
   BUG-COLLECT-TZ-01（collector 卡）的用例在 PG 下不自洽，
   已由编排方归档到 workspace/t_08eac8c5/collect-tz-regression-findings.md，
   你不要动这三个文件（避免与回归卡并行踩踏）。

4. 口径要求：夹具修复只允许改测试代码（方言适配），
   不得改业务代码；若发现某条失败不是方言问题而是业务缺陷，
   立即停止并写阻塞说明（workspace/t_56b2e02d/阻塞说明.md），
   在看板标注 blocked，不得硬改业务代码让测试变绿。

5. 完成后必须给：
   - 真实 PG 下全量结果（数字 + 命令 + DSN 写 [REDACTED]）
   - SQLite 下全量结果（确认未回归）
   - 逐条说明 15 条中哪些归你、哪些不属于你
   - 交接文档路径：workspace/t_56b2e02d/fix-test-dialect.md
     （必须落在主仓工作区，不是 worktree 内）

6. 变异性要求：你修的夹具必须对旧方言写法仍有鉴别力
   （把 CURRENT_TIMESTAMP 改回 datetime('now') 必须变红），
   否则等于把断言删了。
