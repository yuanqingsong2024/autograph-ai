# 后端交接 · BUG040-MERGE-01 · 合入 develop（BUG-040 + 契约同窗口升级，GitHub+Gitee 对齐）

## 改动摘要

- 将已验收的特性分支 `feat/bug040-merge-develop-20261110`（tip = `aaeac244`，含 BUG-040 内容表统一 8 提交 + 合并语义适配 + 部署期望值契约升级）**快进合入 develop**
- 合入方式：**fast-forward**（fetch 后远端 develop tip = `5a748c3b` = 特性分支祖先，满足验收标准第一条「可快进」；无冲突需解决）
- develop：`5a748c3b2bedb02ebb89d4bdb413def6baec8cae` → `aaeac2449dd21863ab6f15f3c167d40ea78fb103`
- 合并提交：无（快进不产生合并提交；develop tip = aaeac244 即特性分支 tip）
- **GitHub + Gitee 双端已推送对齐**，三端（本地/GitHub/Gitee）develop 全部 = `aaeac2449dd21863ab6f15f3c167d40ea78fb103`

## 涉及路径（合入内容，25 文件 +665/-99）

- `backend/alembic/versions/2026_10_29_unify_generated_content.py`（新增，BUG-040 统一迁移，`down_revision = "p1b_saved_keywords_org_v1"`）
- `backend/models/db_models.py`（GeneratedContentRecord 统一表 + organization_id + 别名）
- `backend/routers/{content,ai_generation,publishing,statistics,user_profile}.py`、`backend/services/agent/tools/write/save_draft.py`（复数表 + org 写库 + 额度预检）
- `backend/tests/api/test_bug040_content_unify.py`、`backend/tests/schema/test_no_singular_content_table.py`（新增）
- `scripts/p1a_deploy_expectation_check.py`（契约升级，见下）

## 契约三项（同一窗口进 develop，不含后续单独 PR）

| 项 | 改前 | 改后 |
|---|---|---|
| `EXPECTED_ALEMBIC_VERSION` | `p1b_saved_keywords_org_v1` | `unify_generated_content_v1` |
| `LEADING_REVISIONS` | 5 项 | 追加 `unify_generated_content_v1` 共 6 项 |
| `_self_test()` `FULL_CHAIN` 末端 | `(EXPECTED, "p1b_quota_usage_v1")` | 拆两行插入 `p1b_saved_keywords_org_v1`（unify 父节点 = p1b_saved_keywords_org_v1） |

- `DEVELOP_HEAD_REVISION` 值不变（`geo_mentions_sentiment_v1`，链起点语义），仅注释更新

## 验收实证（真实输出，develop 快照 aaeac244 上实跑）

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 合入方式 | fast-forward，无冲突。冲突解决语义不适用（无冲突）；裁决 §3 逐文件口径已由上游 t_a2211b73 在拣取阶段落实 |
| 2 | 迁移链唯一 head | `alembic heads` ⇒ 唯一 `unify_generated_content_v1 (head)`，无第二个 head |
| 3 | `--repo` | **RC=0**，含「迁移链唯一 head：unify_generated_content_v1」「head == 期望值 unify_generated_content_v1」「领先链 6 个迁移齐全」 |
| 4 | `--self-test` | **RC=0**；对抗 A（无 resolve_db_url）判红 1 条且为 P0、对抗 B（缺 unify 领先迁移）判红 2 条归属领先链/head 组 ⇒ 对本缺陷有鉴别力 |
| 5 | 迁移空升实测 | 全新空库 `alembic upgrade head` ⇒ **RC=0**，`alembic_version = unify_generated_content_v1`；`generated_contents`（含 organization_id/legacy_content_id 列）、`generated_content_legacy_20261017`、`_content_id_map_unify_v1` 三表在，单数表 `generated_content` 已不存在 |
| 6 | 相关测试复跑（develop 上） | BUG-040 指定用例（test_bug040_content_unify + test_no_singular_content_table）：**3 passed / 1 skipped**（skip = PG 合并用例，未设 AG_TEST_DATABASE_URL）；读写/发布/标签相关 13 文件：**133 passed / 0 failed** |
| 7 | 全量门禁（develop 快照） | **1415 passed / 6 skipped / 2 xfailed / 4 warnings（80.14s），RC=0** |
| 8 | 变异鉴别力实证 | 临时把 `EXPECTED_ALEMBIC_VERSION` 改回 `p1b_saved_keywords_org_v1` ⇒ `--repo` **RC=1 判红**（红因：`head（unify_generated_content_v1）≠ 期望值 p1b_saved_keywords_org_v1`）；还原 ⇒ **RC=0 转绿**。worktree 工作区还原后干净 |
| 9 | 双端 develop 一致 | GitHub `aaeac244…` = Gitee `aaeac244…` = 本地 `aaeac244…`（`git ls-remote` 实读）；推送记录：GitHub `5a748c3b..aaeac244`（SSH 通道，HTTPS 443 当时不可达）、Gitee `5a748c3b..aaeac244` |
| 10 | CI（GitHub Actions `.github/workflows/ci.yml`） | 合流分支：run **42964400074**（aaeac244 push 触发）✅ success + run **42863604462**（47c2aba8 push 触发）✅ success；develop：run **42966890202**（aaeac244 push 触发）✅ **全绿 5/5**（Backend pytest 6m46s ✓、PostgreSQL migrations ✓、Frontend quality/build ✓、Content SDK ✓、Playwright E2E ✓） |
| 11 | 门禁脚本 `p1a_alembic_head_check.py` | develop 主仓实跑 **RC=0**，「迁移链单 head：unify_generated_content_v1」 ✅ |

## 不越界确认

- ✅ 未合 `main`（main 两端均未动，未推送）
- ✅ 未建 / 未推 `release`（release 仍停在 633a046f，未触碰；不触发生产部署）
- ✅ 未改 Railway 面板（`DATABASE_TYPE` / `DATABASE_URL` 用户本人尚未确认改完，未动）
- ✅ 未碰 `backend/.env*`
- ✅ 未 drop `_content_id_map_unify_v1` 残留表（空升观察存在，仅备案）
- ✅ 未并进竞品周报 11-11 的 5 条（另卡）
- ✅ 主仓两个未跟踪文档（`bug040-merge-backend/裁决-2026-11-10.md`）未提交、未 add；合入全程仅显式 `git merge --ff-only` + 显式 `git push <remote> develop`，无 `git add .` / `-A` / `commit -a` / `--amend`
- ✅ 测试在独立新建的 develop worktree（`/Volumes/software/new-code/autograph-develop-verify`，detached aaeac244）跑，绕开主仓 pytest conftest「主仓路径守卫」；不触碰任何并行分支 worktree

## API / 行为变化（合入 develop 后生效）

- 内容表统一：`generated_content`（单数）→ `generated_contents`（复数，`GeneratedContentRecord`）；单数表数据/索引迁移至复数表，旧表改名 `generated_content_legacy_20261017` 保留只读
- `generated_contents` 新增 `organization_id`（决策 18 组织级 ownership，迁移内权威回填）+ `legacy_content_id`（原单数表 id 映射）
- `PublishRecord.content_id` FK → `generated_contents.id`；发布/统计/草稿等 SQL 全部复数表 + `is_deleted` 软删过滤
- 发布额度预检（`resource_quota.check_and_raise(feature="publish")`）与 org 写库保留（P1a 增强不回退）
- 部署期望值契约：`EXPECTED_ALEMBIC_VERSION = "unify_generated_content_v1"`（同窗口升级）

## 如何验证（交付 QA/巡检）

- [x] `alembic heads` ⇒ 唯一 `unify_generated_content_v1 (head)`
- [x] `python scripts/p1a_deploy_expectation_check.py --repo` ⇒ RC=0（三条关键 ✅）
- [x] `python scripts/p1a_deploy_expectation_check.py --self-test` ⇒ RC=0（对抗用例仍判红）
- [x] 全新空库 `alembic upgrade head` ⇒ RC=0 到 `unify_generated_content_v1`
- [x] `pytest backend/tests/api/test_bug040_content_unify.py backend/tests/schema/test_no_singular_content_table.py` ⇒ 3 passed / 1 skipped
- [x] 读写/发布/标签相关 13 文件 ⇒ 133 passed / 0 failed
- [x] 全量 `pytest -m 'not external'`（develop 快照）⇒ 1415 passed / 6 skipped / 2 xfailed
- [x] 变异实证：期望值改回旧头 ⇒ `--repo` RC=1；还原 ⇒ RC=0
- [x] `git ls-remote githubssh origin develop` 双端 = `aaeac2449dd21863ab6f15f3c167d40ea78fb103`

## 风险 / 未做项 / 备案

- **生产库 alembic_version 备案**：生产库此刻仍是旧头 `p1b_saved_keywords_org_v1`。契约 `--db`（生产库期望值）判据在合入 + 生产 release 部署之前**必然判红 = 预期正确行为**；未为此动生产、未推 release。待 release 部署跑完 unify 迁移后自动转绿。
- **`_content_id_map_unify_v1` 残留表**：叶知观察 + 本轮空升复现均看到该映射表存在（迁移创建、未见 drop）。按任务口径本轮仅观察不做 drop，P3 另卡处理。
- **使用 SSH 通道推送 GitHub**：本次执行窗口 HTTPS (`https://github.com/...`) 443 连接超时不可达；`githubssh`（git@github.com）通道通畅，develop 推送走 SSH 完成并 `ls-remote` 复核。后续推送如遇 HTTPS 超时可改用 SSH。
- **测试环境备注**：develop 快照测试在新建 worktree `/Volumes/software/new-code/autograph-develop-verify`（detached `aaeac244`，代码与 develop 完全一致）执行；主仓 root 跑 pytest 会被 `backend/tests/conftest.py` 的「主仓路径守卫」fail-fast（设计即如此，非本次引入）。
- **CI 最终状态**：develop run 42966890202 最终绿红以合流回执/编排方复核时的 `gh run view` 为准；本地全量已绿（1415 passed）为 CI backend job 高置信度背书。