# 独立回归报告 · BUG040-VERIFY-01（develop 门禁 + 迁移 + BUG-040 用例 + 变异鉴别力）

- 任务: t_dd8ab26c · BUG040-VERIFY-01
- 执行: qa（瑾瑜）
- 日期: 2026-11-11
- 结论: **验收通过（PASS）** —— 全部 10 项判据实测达标；另有 1 项上下文缺失备案 + 2 项观察/方法学备注（均不构成失败）

---

## 0. 测试环境与方法

| 项 | 值 | 证据 |
|---|---|---|
| 工作目录 | `/Volumes/software/new-code/autograph-bug040-verify`（独立 detached worktree，sha=aaeac244，只读复跑） | `git worktree add` + `git log -1` |
| Python | `/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（Python 3.12.11，含 alembic/fastapi/sqlalchemy） | venv 实跑 `alembic --version` = 1.18.4 |
| PYTHONPATH | `export PYTHONPATH=$PWD/autograph-content-sdk`（防 import 混入错误 site-packages） | 全程按此执行 |
| PG | docker `autograph-pg`（PG 16.14, localhost:5433, autograph/autograph123）；未设 AG_TEST_DATABASE_URL 环境变量，但本地测试 PG 容器可用 ⇒ 灌数路径**实际执行**（PASS_MERGE），非 SKIPPED | `docker ps` + 探针实跑 |
| 生产库 | **未触碰**（未跑 `--db`、未连生产 URL、未动 Railway / `.env*`） | — |

> ⚠️ 上下文文件备案：任务引用上游 `workspace/t_7b4966c8/contract-契约升级报告.md`，该路径在仓库 `workspace/` 下**不存在**（`ls` 无此目录）。契约三项改用两份等价证据核实：① 合流报告 `workspace/t_44254339/merge-合流报告.md` §契约三项表；② 脚本本体实读（`grep` 确认 `EXPECTED_ALEMBIC_VERSION="unify_generated_content_v1"`、`LEADING_REVISIONS` 6 项、`FULL_CHAIN` 末端含 unify 父节点 p1b_saved_keywords_org_v1）。不阻塞结论。

---

## 1. 判据逐条结果

### 1.1 ✅ develop tip sha 三端一致
- 本地: `git rev-parse develop` = `aaeac2449dd21863ab6f15f3c167d40ea78fb103`
- GitHub: `git ls-remote githubssh refs/heads/develop` = `aaeac2449dd21863ab6f15f3c167d40ea78fb103`
- Gitee: `git ls-remote origin refs/heads/develop` = `aaeac2449dd21863ab6f15f3c167d40ea78fb103`
- **三者一致**（RC=0 ×3）

### 1.2 ✅ `--repo` 门禁 RC=0 + 3 关键行
实跑输出（real，RC=0）：
```
=== 仓库迁移链 ===
  ✅ 迁移链唯一 head：unify_generated_content_v1
  ✅ head == 期望值 unify_generated_content_v1
  ✅ 领先链 6 个迁移齐全
  ✅ develop head（geo_mentions_sentiment_v1）在链上
  ✅ env.py 已统一到 resolve_db_url（★ P0 修复在位 · 真实 import 通过）
REPO_RC=0
```
三条关键输出行全部命中。

### 1.3 ✅ `--self-test` RC=0
- 环境变量形态判据 10/10（正例全绿 + 9 对抗全红，红因各归其位）
- 仓库迁移链判据 5/5 绿
- 对抗 A（无 resolve_db_url）⇒ 判红 1 条且为 P0；对抗 B（缺最后领先迁移）⇒ 判红 2 条归属领先链/head 组
- **SELFTEST_RC=0**

### 1.4 ✅ `alembic heads` 唯一 head
实跑（backend 目录，venv）：
```
unify_generated_content_v1 (head)
```
`(head)` 行数 = **1**（唯一）。

### 1.5 ✅ 迁移空升（全新空库）
命令：`DATABASE_TYPE=sqlite DATABASE_URL=sqlite:///<scratch>/empty_upgrade.db venv -m alembic upgrade head`
- **EMPTY_UPGRADE_RC=0**，链尾行：`Running upgrade p1b_saved_keywords_org_v1 -> unify_generated_content_v1, 统一 generated_content → generated_contents（BUG-040）`
- 升级后库表实读：`alembic_version = [('unify_generated_content_v1',)]`
- `generated_contents` EXISTS（含 `organization_id` + `legacy_content_id` 列、索引 `ix_generated_contents_organization_id` 在）
- `generated_content`（单数）**ABSENT**；`generated_content_legacy_20261017` EXISTS
- `_content_id_map_unify_v1` EXISTS（见 §1.7 残留观察）

### 1.6 ✅ 迁移灌数路径（PG）—— PASS_MERGE（实际执行，非 SKIPPED）
虽然 `AG_TEST_DATABASE_URL` 环境变量未设，但本地 docker PG（autograph-pg:5433）可用，故**实际执行**灌数路径（比 SKIPPED 更强的证据）：

独立探针 `/Users/yuanqingsong/.hermes/profiles/qa/cache/scratch/bug040_verify/probe_pg_seed_merge.py`（自建一次性库 `ag_unify_verify_<rand>`，用完即弃）：
1. 全新库 `alembic upgrade p1b_saved_keywords_org_v1` ⇒ alembic_version = `p1b_saved_keywords_org_v1`
2. 灌数：单数表 ×2（user1 有组织 / user2 无组织）+ 复数表 ×1 + publish_records 指向单数 id 101 + content_tag_relations 指向 101 + organization_members（权威口径）
3. `alembic upgrade head` ⇒ alembic_version = `unify_generated_content_v1`
4. 12 项校验 **12/12 PASS**：
   - 单数表已不存在 / 遗留备份表在 / 统一表在
   - 合并后 3 行（201+101+102）
   - legacy 101 组织回填 = 10（P1a 决策 18/23 members 权威口径）
   - legacy 102（无组织用户）组织保持 NULL（不猜测）
   - publish_records.content_id 重映射到新 id；content_tag_relations.content_id 重映射到新 id
   - `ix_generated_contents_organization_id` 存在
   - publish_records FK 指向 `generated_contents`
- **PROBE_RC=0，输出 `PASS_MERGE`**
- 一次性库已清理（`DROP DATABASE` 探针内自清）

补充（测试层）：设置 `AG_TEST_DATABASE_URL=postgresql://autograph:REDACTED@localhost:5433/autograph_test_bug040_verify` 后跑官方 PG 用例 ⇒ `test_bug040_content_unify.py + test_no_singular_content_table.py` = **4 passed / 0 skipped**（PG 合并用例不再跳过）。测试专用库事后已清理（0 残留库）。

### 1.7 ✅ BUG-040 相关用例复跑（develop 上）
| 测试集 | 结果 | RC |
|---|---|---|
| `test_bug040_content_unify.py` + `test_no_singular_content_table.py`（SQLite，无 AG_TEST_DATABASE_URL） | **3 passed / 1 skipped**（skip = PG 合并用例，此项已在 §1.6 补跑通过） | 0 |
| 同上（PG 模式，AG_TEST_DATABASE_URL 指向专用测试库） | **4 passed / 0 skipped** | 0 |
| 读写/发布/标签相关 14 文件（干净 SQLite）：`test_publishing.py, integration/test_publishing_routes.py, integration/test_ai_generation_routes.py, unit/test_p1a_publish_consistency.py, unit/test_qa_r2_batch_publish_status.py, unit/test_publishers.py, unit/test_qa_r5_generated_contents.py, unit/test_content_generate_no_fake.py, unit/test_content_generator_service.py, unit/test_content_stats.py, api/test_qa_r6_endpoint_smoke.py, api/test_qa_r7_content_list_filter.py, api/test_qa_r7_ai_generation_stats.py, api/test_qa_r7_statistics_auth.py` | **127 passed / 2 xfailed / 0 failed**（`SUBSET_CLEAN_RC=0`） | 0 |
| 全量（`-m 'not external'`，干净 SQLite） | **1415 passed / 6 skipped / 2 xfailed / 4 warnings in 96.69s**（`FULL_CLEAN_RC=0`） | 0 |

> 方法学备注（环境污染甄别）：本轮曾出现过一次 `8 failed / 119 passed` 的子集结果。经查根因为**此前为跑 PG 用例 export 过 `AG_TEST_DATABASE_URL`，terminal 持久环境把它带进了下一次子集运行** ⇒ 子集在 PG 模式执行，而 `test_p1a_publish_consistency`（PRAGMA）、`test_qa_r2_batch_publish_status`（`datetime()`）、`test_ai_generation_routes`（配额读取）含 SQLite 专有语法/语义，在 PG 上失败属预期。**`unset AG_TEST_DATABASE_URL` 后重跑同一子集 = 127 passed / 0 failed（RC=0）**。判定：该 8 failed 为环境人造产物，**非代码回归**，不记失败。全量对应地在干净环境复跑 RC=0。

### 1.8 ✅ 变异鉴别力实证（实跑，落真实输出）
在 verify worktree 内临时把 `EXPECTED_ALEMBIC_VERSION` 改回 `p1b_saved_keywords_org_v1`：

变异态 `--repo`（real）：
```
=== 仓库迁移链 ===
  ✅ 迁移链唯一 head：unify_generated_content_v1
  ❌ head（unify_generated_content_v1）≠ 期望值 p1b_saved_keywords_org_v1   ← 唯一红因
  ✅ 领先链 6 个迁移齐全
  ✅ develop head（geo_mentions_sentiment_v1）在链上
  ✅ env.py 已统一到 resolve_db_url
MUTATED_RC=1   ← 判红
```
还原后 `--repo`：
```
  ✅ 迁移链唯一 head：unify_generated_content_v1
  ✅ head == 期望值 unify_generated_content_v1
  ✅ 领先链 6 个迁移齐全
  ✅ develop head（geo_mentions_sentiment_v1）在链上
  ✅ env.py 已统一到 resolve_db_url
RESTORED_RC=0   ← 转绿
```
- `git status --porcelain` 还原后**空输出 = 工作区干净**
- **结论：契约升级判据对本缺陷（期望头与链尾不一致）有真实鉴别力**，非恒真/恒假。

### 1.9 ✅ 残留表观察（只报告，不 drop、不改迁移）
| 路径 | `_content_id_map_unify_v1` |
|---|---|
| 空升路径（SQLite 全新库升级到 head 后） | **存在** |
| 灌数路径（PG 从 p1b_saved_keywords_org_v1 灌数升到 head 后） | **存在** |
- 迁移脚本实读确认：`MAP = "_content_id_map_unify_v1"`，`op.create_table` 创建、未见 drop 语句；downgrade 为 no-op。
- 按任务口径**未做 drop、未改迁移**，备案为 P3 观察项（建议另卡清理）。

### 1.10 ✅ 不越界确认
| 项 | 证据 |
|---|---|
| 未合 main | GitHub 无 main 分支；Gitee master 未动（本卡未推送任何东西） |
| 未建/未推 release | `ls-remote githubssh/refs/heads/release` = `5a748c3b…`（未动）、`ls-remote origin/refs/heads/release` = `5a748c3b…`（未动） |
| 未改 Railway / `.env*` | 全程未触碰（worktree 内也未见改动；`git status --porcelain` 干净） |
| 未动生产库 / 未跑 `--db` | 生产库此刻仍是旧头 `p1b_saved_keywords_org_v1`，`--db` 判红属预期正确行为；**未为此动生产、未推 release**。本卡未执行 `--db`（无生产连接信息需求且任务明示不得为转绿动生产） |
| 测试库环保 | 灌数探针一次性库自清；`autograph_test_bug040_verify`（本卡自建 PG 测试库）已清理，PG 上 0 残留 |

---

## 2. 附加证据（非验收项，佐证回归）

- **CI 独立复核**（`gh run view 42966890202`）：conclusion=success，headBranch=develop，headSha=`aaeac2449dd21863ab6f15f3c167d40ea78fb103`，**5/5 jobs 全绿**：Frontend quality/build、Content SDK pytest、Frontend Playwright E2E、Backend pytest、PostgreSQL Alembic migrations。
- **全量 pytest**（干净 SQLite）：1415 passed / 6 skipped / 2 xfailed，与父任务基线（1415/6/2）一致。

---

## 3. 结论

- **验收结论：通过（PASS）**。10 项验收判据全部实测达标，均有真实 RC / 输出行佐证。
- **关键事实链**：develop=GitHub=Gitee=`aaeac244`；唯一 head `unify_generated_content_v1`；`--repo`/`--self-test` RC=0；空升 RC=0；灌数路径（PG）PASS_MERGE；BUG-040 用例 SQLite 3P/1S + PG 4P；读写/发布/标签 127P/2X/0F；全量 1415P/6S/2X RC=0；变异判红 RC=1 → 还原转绿 RC=0；残留表两条路径均在（P3 备案）；全程零越界。
- **P3 观察项（不阻塞）**：`_content_id_map_unify_v1` 残留表在空升/灌数两路径均存在（迁移创建、未见 drop），建议另卡清理。
- **上下文备案**：`workspace/t_7b4966c8/contract-契约升级报告.md` 路径不存在（上游产物缺失），契约以合流报告 + 脚本本体双重核实，不影响结论。
- **无「看起来没问题」式结论**：以上每条均有 RC 或输出行附录于 §1。