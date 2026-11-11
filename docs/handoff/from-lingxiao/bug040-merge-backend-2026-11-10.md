# 后端交接 - BUG-040 合入 develop（拣取 8 提交 + 冲突解决 + 迁移单 head + 测试/变异验证）

- From: 雷霆（后端/backend）
- To: 编排方、QA、林辰
- Date: 2026-11-11
- 任务: BUG040-02 · t_a2211b73
- 分支: `feat/bug040-merge-develop-20261110`（基于最新 develop `5a748c3b`）
- 最终 tip SHA: **`47c2aba8991514d61e52840eca56b9a6de0c4aff`**（已推 GitHub，两端核对一致）

---

## 一、执行方式

在 worktree `/Volumes/software/new-code/autograph-bug040-be`（起点 = `cb174164`）上执行：

```
git rebase --onto origin/develop e5676292 feat/bug040-merge-develop-20261110
```

- merge-base：`e5676292`（与裁决卡 §0 一致）；behind 1111 / ahead 8。
- 8 个独有提交逐个重放（含迁移、模型、SQL 切换、schema guard、users FK、测试加固），随后以 1 个适配提交（`47c2aba8`）收口冲突处理与迁移链对齐。
- **未推 develop / release / main**；只推了本分支到 GitHub。

提交清单（相对 develop 共 9 个）：

| SHA | 说明 |
|---|---|
| 12674a74 | feat(db): unify 迁移（generated_content → generated_contents） |
| 3875fd35 | feat(models): GeneratedContentRecord / PublishRecord FK / legacy_content_id / 别名 |
| 35d3f8ec | feat: 全部内容/发布/统计/草稿 SQL 切复数表 + 软删过滤 + stats JOIN 一致 |
| 366f9ac6 | test+docs: 合并迁移测试（SQLite+PG）/ 端点统一校验 / schema guard |
| 50351548 | test: 规避 test_database 无效 PG URL 的 DNS 挂起 |
| da7cc91e | fix(models): generated_contents.user_id 加 users FK（ORM 关系可解析） |
| 0d7aaad8 | test: 强化异常 Traceback 断言 + PG 共享库唯一 tag 名 |
| 7ab03d3c | fix(test): agent_db 建 generated_contents；合并测试隔离 alembic env |
| 47c2aba8 | **适配提交**：迁移链对齐 + org 落统一表 + 守卫适配 + 测试 seed 更新（本卡） |

---

## 二、冲突逐文件处理（严格遵循裁决卡 §3 逐文件裁决表）

merge-tree 实测：changed-in-both = 8 文件 + 新增 unify 迁移 = 任务口径 9 文件；真冲突 **3 文件 4 hunk**，其余 5 文件自动合并但经语义核对。

| # | 文件 | 处理 |
|---|---|---|
| 1 | `backend/models/db_models.py`（真冲突 ×2 hunk） | hunk①：删除 develop 侧旧单数 `GeneratedContent` 类，保留 fix 侧 `GeneratedContentRecord`（统一表），并按其 §4.1 **补 `organization_id` 列**；hunk②：PublishRecord 保留 develop 的 `organization_id` + `batch_id` 两列，`content_id` FK → `generated_contents.id`（fix 侧）。`QuotaUsage`、`CollectedData.organization_id`、`SavedKeyword.organization_id` 经 auto-merge 保留，未删 |
| 2 | `backend/routers/content.py`（真冲突 ×1 hunk） | `generate_content` INSERT 合并为**复数表 + 组织归属列**：`INSERT INTO generated_contents (user_id, organization_id, ...)`，参数 `[user_id, _org_id, ...]`；保留 develop org 解析段（users 表查 organization_id，无 → NULL）；其余表名复数 + `execute_insert` RETURNING 已由 fix 侧带上 |
| 3 | `backend/services/agent/tools/write/save_draft.py`（真冲突 ×1 hunk） | INSERT 合并为 **14 列**（fix 复数表 + develop organization_id），占位符 14 个，值序 `[user_id, _org_id, ...]`；docstring 同步复数表 |
| 4 | `backend/routers/ai_generation.py`（自动合并） | 同时保留 develop 的 3 处 `Depends(get_current_user)` 与 fix 的 5 处 `is_deleted` 过滤（列表/详情/统计/今日） |
| 5 | `backend/routers/publishing.py`（自动合并） | 保留 develop 发布额度预检（`check_and_raise` ×2）+ INSERT organization_id + AppException 透传 ×5 + 批次 ≤50 注释；fix 的 4 处复数表读写保留 |
| 6 | `backend/routers/statistics.py`（自动合并） | develop 鉴权 2 处 + fix 复数表/软删/JOIN 8 处，两者保留 |
| 7 | `backend/tests/api/test_qa_r6_endpoint_smoke.py`（自动合并） | develop `_ensure_user_1` 对称清理 + fix 复数表 seed（status='draft'），保留 |
| 8 | `backend/tests/unit/test_qa_r4_sql_portability.py`（自动合并） | develop docstring 散文 ast 排除 + fix uuid 唯一 tag 名，保留 |
| 9 | `backend/alembic/versions/2026_10_29_unify_generated_content.py`（fix 独有） | 见下「迁移链」 |

**裁决卡 §3 约定均遵守**：develop 侧增强（publish_records.organization_id / batch_id、quota_usage 表、content.py 组织归属写入、发布额度预检、schemas 相关）全部保留，未回退。

---

## 三、迁移链最终形态（裁决 §1）

- `down_revision`：`geo_mentions_sentiment_v1` → **`p1b_saved_keywords_org_v1`**（revision id 与文件名不变）。
- 最终链：`... → p1a_publish_org_id_v1 → p1a_org_ownership_v1 → p1a_publish_batch_id_v1 → p1b_quota_usage_v1 → p1b_saved_keywords_org_v1 → unify_generated_content_v1`
- **`alembic heads` 实测输出唯一一行**：`unify_generated_content_v1 (head)`
- `organization_id` 落点（裁决 §5.2 首选方案，改 unify 迁移本体、不新增独立迁移）：
  1. `generated_contents.organization_id` 加列（`_cols` 守卫幂等）
  2. INSERT...SELECT 目标列加 `organization_id`（源 = 单数表 `gc.organization_id`，源无列则 NULL）
  3. 存量 NULL 回填两段：①按 `legacy_content_id` 从单数表带过；②权威口径 = `organization_members` 最早 `joined_at`（与 p1a_org_ownership_v1 完全一致），解析不出保持 NULL
  4. 索引 `ix_generated_contents_organization_id`（`_has` 守卫）
  5. early-return 幂等分支也补一次 org 列/回填（覆盖旧版 unify 已跑的库）
- `p1a_deploy_expectation_check.py` **未改**（裁决 §2.3：需用户/PM 拍板）。

---

## 四、测试与门禁真实结果（命令 + 退出码）

### 4.1 相关 pytest（任务点名文件 + 增量）

```
cd /Volumes/software/new-code/autograph-bug040-be/backend
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  tests/api/test_bug040_content_unify.py tests/schema/test_no_singular_content_table.py \
  tests/api/test_qa_r6_endpoint_smoke.py tests/api/test_qa_r7_ai_generation_stats.py \
  tests/api/test_qa_r7_content_list_filter.py tests/api/test_qa_r7_statistics_auth.py \
  tests/unit/test_qa_r4_sql_portability.py tests/unit/test_database.py \
  tests/unit/test_p1b_quota_usage.py tests/unit/test_p2_quota_reset_guard.py -q
=> 92 passed, 1 skipped（PG skipif 未设 AG_TEST_DATABASE_URL）, exit 0
```

PG 模式（`AG_TEST_DATABASE_URL=postgresql://autograph:REDACTED@127.0.0.1:5433/autograph_test`，专用测试库，库名含 test 标识满足守卫）：

```
... pytest tests/api/test_bug040_content_unify.py -v
=> 3 passed（SQLite 迁移 + 真实 PG 迁移 + 端点统一表），exit 0
```

### 4.2 后端全量 pytest（同机同口径基线对比）

| 环境 | 结果 |
|---|---|
| develop 基线（新 worktree 检出 `5a748c3b`，主仓 venv 实跑） | **1411 passed / 0 failed / 5 skipped / 2 xfailed**（64.99s） |
| 本分支（合入后） | **1415 passed / 0 failed / 6 skipped / 2 xfailed**（63.57s） |

差异解释：新增测试 `test_bug040_content_unify.py`（3 个：SQLite 迁移、PG 迁移、端点统一）其中 PG 用例在无 `AG_TEST_DATABASE_URL` 时 skip → +2 passed +1 skipped；新增 `test_no_singular_content_table.py`（+1 passed）→ 合计 **+4 passed / +1 skipped / 0 failed**。无回归失败项。

> ⚠️ 主仓 autograph.ai 自身目录不能直接跑全量 pytest（conftest 的 `_assert_no_main_repo_in_syspath` 会拦，属既有设计）；基线用独立 worktree 检出 develop 实跑取得。

### 4.3 迁移验证

SQLite 空库（临时 DB，脚本执行，非 heredoc/rm）：

```
DATABASE_TYPE=sqlite SQLITE_DATABASE_FILE=/tmp/bug040_verify.db python -m alembic upgrade head
=> exit 0
alembic heads => unify_generated_content_v1 (head)（唯一一行）
alembic_version => unify_generated_content_v1
generated_content 表不存在 / generated_content_legacy_20261017 存在
generated_contents 含 organization_id 列 + ix_generated_contents_organization_id 索引
```

真实 PostgreSQL 空库（docker `autograph-pg` 宿主 5433，自建 `bug040_verify` 库，验后删除）：

```
DATABASE_TYPE=postgresql DATABASE_URL=postgresql://autograph:REDACTED@127.0.0.1:5433/bug040_verify python -m alembic upgrade head
=> exit 0（全链 p1a→p1b→unify 跑通）
alembic_version => unify_generated_content_v1
publish_records FK = fk_publish_records_content_id_generated_contents（指向复数表）
org 列 + 索引在位；遗留备份表在位
```

### 4.4 门禁脚本

| 脚本 | 结果 |
|---|---|
| `python scripts/p1a_alembic_head_check.py` | **exit 0**，✅ 迁移链单 head：unify_generated_content_v1 |
| `python scripts/p1a_alembic_head_check.py --self-test` | **exit 0**，双向变异自测通过（基线绿 → 注入第二 head 转红 → 还原回绿，无假红） |
| `python scripts/p1a_deploy_expectation_check.py --repo` | **exit 1（预期内判红）**：`❌ head（unify_generated_content_v1）≠ 期望值 p1b_saved_keywords_org_v1` |

> **部署期望值门禁此刻判红是预期内的**（裁决卡 §2.3/§8 待用户/PM 拍板项），**脚本未改**。拟改值见下文 §六。

---

## 五、变异验证证据（鉴别力）

### 变异 1：save_draft INSERT 改回单数表

```
sed -i '' 's/INSERT INTO generated_contents (/INSERT INTO generated_content (/' services/agent/tools/write/save_draft.py
python -m pytest tests/test_agent_p1.py::TestSaveDraftTool::test_save_draft_success -q
=> 1 failed（sqlite3.OperationalError: no such table: generated_content）✅ 转红
还原（cp 备份回来）
=> 1 passed ✅ 回绿
```

### 变异 2：破坏迁移链（down_revision 改回 geo_mentions）

```
sed -i '' 's/down_revision = "p1b_saved_keywords_org_v1"/down_revision = "geo_mentions_sentiment_v1"/'
python -m alembic heads => 2 个 head（p1b_saved_keywords_org_v1 + unify_generated_content_v1）
python scripts/p1a_alembic_head_check.py => ❌ 分叉 2 head，GATE_RC=1 ✅ 转红
还原 => 单 head，GATE_RC=0 ✅ 回绿（git status 干净）
```

两次变异均为「变异 → 红、还原 → 绿」完整闭环，证明用例对本次缺陷（复数表替换 + 迁移链单 head）有鉴别力；变异仅在 worktree 副本内临时修改并还原，未污染提交。

---

## 六、待用户/林辰/PM 拍板与后续项

1. **部署期望值契约升级（裁决 §8 待拍板，本卡未做）**：合入 develop 后链头变为 `unify_generated_content_v1`，`scripts/p1a_deploy_expectation_check.py` 需升级：
   - `EXPECTED_ALEMBIC_VERSION`: `"p1b_saved_keywords_org_v1"` → `"unify_generated_content_v1"`
   - `LEADING_REVISIONS`: 追加 `"unify_generated_content_v1"`（5 → 6 元组）
   - `_self_test()` 的 `FULL_CHAIN` 末端改为两行：
     `("p1b_saved_keywords_org_v1", "p1b_quota_usage_v1")` + `("unify_generated_content_v1", "p1b_saved_keywords_org_v1")`
   - `DEVELOP_HEAD_REVISION`（`geo_mentions_sentiment_v1`）**保持不变**（链起点语义）
   - 脚本文件头铁律要求「不得由被测者改本文件」→ **需用户/PM 拍板后单独提交**（合入 PR 后可在同一 PR 或后续 PR 升级）
   - 用户拍板前，`--repo` 门禁判红为预期内，勿视为回归
2. **合入 develop 由下一张编排卡执行**（本卡不推 develop）。
3. **开发库注记**（裁决 §5.2）：曾在修复分支本地跑过旧版 unify 迁移的 SQLite 开发库，`upgrade head` 会因 version 已 stamp 不重跑 → 需重建或手动补 org 列（开发库数据可弃）。生产/CI 空库一次到位，无此问题。
4. **`backend/services/content_service.py`**：不可 import 的死代码（`database/models/content.py` 不存在，无人引用），裁决 §4.4 明确本卡不改，仅白名单说明；schema guard 不扫它。
5. **测试环境 note（合入后暴露并已修复的既有问题）**：`backend/tests/test_pricing_service.py` 原硬编码把兄弟 worktree `autograph-pricing/backend` 插到 sys.path 最前——`backend` 是无 `__init__.py` 的 namespace 包，该路径置顶会使 `backend.services.*` 全部解析到 autograph-pricing 副本（其 save_draft 等停留在旧单数表链），与本 worktree 复数表实现分歧导致假红/假绿。develop 上未暴露仅因双方代码恰好一致。本卡已移除该硬编码注入（本 worktree 的 pricing_service 与副本同源一致，行为不变；pricing 相关测试 81 passed 验证）。**注意：CI/其他 worktree 若仍依赖旧行为（自动解析到 autograph-pricing），需知悉此变更。**

## 七、验收对照

- [x] 分支基于最新 develop（`5a748c3b`），不含被覆盖旧状态
- [x] 8 独有提交语义全部落在分支上（迁移/模型/SQL/schema guard/users FK/测试加固）
- [x] 冲突按裁决卡解决，零未解决标记（`git diff --check` RC=0；`git grep '^<<<<<<<' backend/` 无匹配）
- [x] `alembic heads` 唯一一行；`p1a_alembic_head_check.py` exit 0（self-test 也过）
- [x] SQLite 空库 upgrade head exit 0；真实 PG 空库 upgrade head exit 0
- [x] 相关 pytest 全绿（真实命令 + 计数见 §四）；全量基线对比（1411→1415 passed，0 failed）
- [x] 2 次变异闭环（红→绿），贴真实输出
- [x] 分支已推 GitHub，tip = `47c2aba8991514d61e52840eca56b9a6de0c4aff`（40 位完整）

## 八、产出

- 分支/worktree：`/Volumes/software/new-code/autograph-bug040-be` @ `feat/bug040-merge-develop-20261110`，tip `47c2aba8991514d61e52840eca56b9a6de0c4aff`（GitHub `githubssh` 已推，远端核对一致）
- 本报告：`docs/handoff/from-lingxiao/bug040-merge-backend-2026-11-10.md`（本卡不 commit 进 develop，留待下一张合入卡）
- 上游裁决卡：`docs/handoff/from-lingxiao/bug040-merge-裁决-2026-11-10.md`（architect t_4aeb9880 产出）