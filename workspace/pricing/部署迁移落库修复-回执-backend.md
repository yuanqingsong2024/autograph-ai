# 部署迁移落库修复——回执（@backend，2026-11-01）

> 派单：指挥官 2026-10-31 22:30「P0 —— releaseCommand 会把生产迁移跑进 SQLite 文件」
> 权威依据：`workspace/pricing/P1b-权威口径速查表.md` 第二十八节（`d283d86d`）
> 工作仓：`/Volumes/software/new-code/autograph-pricing`｜提交：见文末

## 一、事实链核实结论（全部成立，零推翻）

编排方第二十八节 8 条事实逐条实读源码/实跑核过，**全部成立**：
1. `env.py:48` 默认 `DATABASE_TYPE=sqlite` ✅（已实读）
2. `env.py:52-56` sqlite 首分支完全忽略 `DATABASE_URL` ✅
3. `env.py:22` 只 `load_dotenv(REPO_DIR/".env")`，不读 `backend/.env.production` ✅
4. 仓库根 `.env` 被 `.gitignore:32` 忽略 ⇒ Railway 上不存在 ✅
5. `railway.json:12` releaseCommand 无 `DATABASE_TYPE` ✅
6. 只设 `DATABASE_URL` ⇒ 迁移落 `database/autograph_ai.db`（SQLite）✅
7. `env.py:45` 注释自称优先级与实现矛盾（本身即缺陷）✅
8. `database_config.py:21` `load_dotenv()` 无参 + `:24` 同款默认 sqlite ⇒ **应用与迁移对库判断可能不一致** ✅（本轮一并修）

## 二、改动（4 文件）

| 文件 | 改动 |
|---|---|
| `backend/core/db_url_resolution.py`（新增） | 单一事实源纯函数 `resolve_db_url()`：返回值 `(DB_URL, chosen_type)`。决策优先级：显式 `DATABASE_TYPE=sqlite`（本地语义，忽略 URL）> `DATABASE_URL` 以 `postgres` 开头（Railway 主路径，**不再要求 DATABASE_TYPE**）> 显式 postgresql 的 PG_* 回退 > 其他 URL > 默认 SQLite。纯函数零副作用（不读 env、不连库），可单测。 |
| `backend/alembic/env.py` | URL 决策段改为调用 `resolve_db_url`（只改 44-76 决策逻辑段，未重排文件）。兑现注释优先级：Railway 只注入 `DATABASE_URL` 时真正落 PG。 |
| `backend/core/database_config.py` | 同源修复：`DATABASE_TYPE` 不再 `os.getenv(..., 'sqlite')` 硬默认，改由 `resolve_db_url` 统一判定；`POSTGRESQL_DATABASE_URL` 与迁移用同一解析结果（sqlite 模式保留占位默认 `postgresql://postgres:postgres@localhost:5432/autograph`，与 env.py PG_* 回退口径一致）。 |
| `backend/tests/unit/test_db_url_resolution.py`（新增） | 判据 6 用例 + 内嵌 `_legacy_resolve_db_url` 对照（变异鉴别力）。 |

## 三、验收标准逐条

| 项 | 结果 | 证据 |
|---|---|---|
| `DATABASE_URL` 存在且 postgres 开头 ⇒ 优先使用（不要求 DATABASE_TYPE） | ✅ | `test_postgres_url_without_database_type_uses_url`（仅给 URL ⇒ postgres）+ 本地 PG 实跑 |
| 保留 `DATABASE_TYPE=sqlite` 本地语义 | ✅ | `test_explicit_sqlite_keeps_local_semantics`（显式 sqlite + postgres URL ⇒ sqlite）|
| `DATABASE_TYPE=postgresql` 无 URL ⇒ PG_* 回退 | ✅ | `test_postgresql_type_without_url_falls_back_to_pg_parts` |
| 同源问题（database_config.py） | ✅ | 与迁移共用 `resolve_db_url` 单一事实源；`DATABASE_TYPE` 判定与 env.py 完全一致 |
| 自动化判据（守 DATABASE_URL 被忽略） | ✅ | 6 passed（见变异自查）|
| **变异法自查**（硬性） | ✅ | 把 `resolve_db_url` 改回旧行为（缺省 sqlite 忽略 URL）⇒ **2 failed / 4 passed**（判据① `test_postgres_url_without_database_type_uses_url` + 判据④ `test_other_scheme_url_used_as_is` 转红）；还原后 **6 passed** |
| 真实落库验证（本地 PG，只设 DATABASE_URL） | ✅ | 见下节 |
| railway.json 是否需要同步改 | ✅ 不需要 | 见下节 |
| 零生产数据影响 | ✅ | 只改 URL 决策逻辑 + 判据；未动任何业务表/数据/§233/归位 merge |
| 零密钥泄漏 | ✅ | 假 URL 占位（`postgresql://u:p@127.0.0.1:55432/dryrun`）；回执无真实密钥 |

## 四、真实落库验证（本地 PostgreSQL 实跑）

环境：local PostgreSQL 15.19（homebrew），端口 55432，专用库 `dryrun_g19b`（复用编排方起法，`LC_ALL=C`；用完 DROP + 停服，未触碰既有数据目录与 dryrun_g19）。

命令（隔离副本 `git archive HEAD` + 同步 4 文件，防污染工作仓）：
```
cd /tmp/dryrun_g19b_copy/backend
env -u PYTHONPATH -u VIRTUAL_ENV \
  DATABASE_URL='postgresql://postgres:postgres@127.0.0.1:55432/dryrun_g19b' \
  <主仓venv>/bin/python -m alembic upgrade head
```
结果：
- `UPGRADE_RC=0`（39 个迁移全跑）
- **PG `alembic_version` = `p1b_saved_keywords_org_v1`**（归位第一刀最终 head）✅
- PG 关键列/表 count 核验（全 1）：
  - `publish_records.organization_id`=1、`publish_records.batch_id`=1
  - `generated_content.organization_id`=1、`collected_data.organization_id`=1
  - `quota_usage` 表存在、`saved_keywords.organization_id`=1
- **副本内无 `database/autograph_ai.db`**（SQLite 文件未生成）⇒ 迁移真正落到了 PG，旧缺陷已闭合

## 五、railway.json 结论：无需改

理由：
1. Railway PostgreSQL add-on **只注入 `DATABASE_URL`**（不保证 `DATABASE_TYPE`）——修复后 `env.py` 在 URL 以 postgres 开头时直接采用，不再依赖外部显式设置 `DATABASE_TYPE`。
2. 在 releaseCommand 里前置 `DATABASE_TYPE=postgresql`（候选 A）是「要求运维多设一个变量」，而本修法是「代码兑现自己的注释」——正确性归代码，不依赖部署侧配合。
3. 深度防御已覆盖：`resolve_db_url` 对「显式 sqlite」与「URL postgres」两种形态都正确处理；`if DATABASE_TYPE=postgresql + URL` 原本就工作，未回归。
4. `railway.json` 属于部署配置，其 releaseCommand 形态（`cd backend && alembic upgrade head`）本身无错——错在 env.py 的 URL 决策。故**railway.json 无需改**。

## 六、变异自查明细（硬性要求）

| 形态 | 结果 | 说明 |
|---|---|---|
| 正常态 | **6 passed** | 全部判据绿 |
| 变异态（`database_type or "sqlite"`，模拟旧行为：`DATABASE_TYPE` 缺省即 sqlite、URL 被忽略） | **2 failed / 4 passed** | `test_postgres_url_without_database_type_uses_url`（判据①=核心）与 `test_other_scheme_url_used_as_is`（判据④）转红 ⇒ 两条判据都能抓住「DATABASE_URL 被忽略」缺陷 |
| 还原 | **6 passed** | 无残留 |

⇒ 判据对目标缺陷有鉴别力（变异后仍绿 = 无鉴别力，本判据不存在此问题）。

## 七、回归与门禁

- 判据测试 `test_db_url_resolution.py`：**6 passed / 0 failed**
- 门禁 `--fast`：**GATE_RC=0，20 ✅ / 0 ❌**（全绿）
- 全量 `backend/tests`：1344 passed / **5 failed** / 34 skipped / 2 xfailed —— ⚠️ **5 条失败与本次改动无关**：编排方第三十二节（`8a795ff8`）已记录「后端全量 5 failed 经**干净 worktree 对照**证明与 @backend 无关·根因=date.today() 本地日期 vs 写入侧 utcnow()·跨月边界配额漏计」，并已另派 g201（跨月边界配额漏计，HEAD=056cbb2a）。本轮已用 **git stash 对照**独立复证：暂存我的 4 处改动后跑同一批失败文件，仍 **5 failed / 21 passed**（与改动无关，归属 g201）。
- 红线：未 push / 未 merge / 未跑生产 alembic；本地 PG 为临时专用演练库，已清理（DROP dryrun_g19b + 停服），生产零影响。

## 八、待编排方复核

1. 提交态独立抽副本复核（门禁 20 道 + 判据 6 passed + 变异自查 2 failed/6 passed）
2. 部署侧最终注入值核验仍归 Daniel（非本单范围）
3. g201（跨月边界配额漏计）为独立派单，不在本单

## 九、提交

- 脚本与判据：commit（见 git log 最新）
- 回执：本文档

---

## 附录：g200 收口补齐（2026-11-01）

### ① 改动文件清单 + 关键行号

| 文件 | 关键内容/行号 |
|---|---|
| `backend/core/db_url_resolution.py`（新增） | `resolve_db_url()`：`:48-49` 读取入参（缺省空串，不默认 sqlite）；`:51-54` 分支①显式 sqlite；`:56-58` 分支②postgres URL 优先；`:60-67` 分支③显式 postgresql PG_* 回退；`:69-71` 分支④其他 URL；`:73-75` 分支⑤默认 SQLite |
| `backend/alembic/env.py` | `:44-53` 决策注释（已同步修正测试路径为 `backend/tests/unit/`）；`:54` import `resolve_db_url`；`:56-66` 调用（从 os.environ 取全部入参）；`:68` set sqlalchemy.url |
| `backend/core/database_config.py` | `:21-34` 共用 `resolve_db_url`（`:27-32` 调用；`DATABASE_TYPE` 由 `_db_resolved_type` 赋值）；`:35-44` SQLITE_FILE / POSTGRESQL_URL 从同一结果派生 |
| `backend/tests/unit/test_db_url_resolution.py`（新增） | 6 用例 + 内嵌 `_legacy_resolve_db_url`（`:126-133` 对照） |
| `backend/run_migrations.py`（g200 额外发现，一并修） | 兼容入口 URL 决策改为统一调用 `resolve_db_url`（`:25-41`）——修复后与 env.py/database_config.py 同一事实源 |

### ② 测试文件路径 + 变异前后数字

- 测试文件：`backend/tests/unit/test_db_url_resolution.py`（`pytest --collect-only` = **6 tests collected**）
- 正常态：**6 passed / 0 failed**
- **变异①**（`database_type or "sqlite"` 缺省=sqlite，模拟缺陷行为「DATABASE_URL 被忽略」）：**2 failed / 4 passed** —— `test_postgres_url_without_database_type_uses_url`（判据①核心）+ `test_other_scheme_url_used_as_is`（判据④）转红
- **变异②**（URL 无条件优先：分支①显式 sqlite 改 `if False`，粗暴修法）：**1 failed / 5 passed** —— `test_explicit_sqlite_keeps_local_semantics`（判据②显式 sqlite ⇒ sqlite 本地语义）转红
- 还原后：**6 passed / 0 failed**；`grep MUTATION` 零命中；md5(`db_url_resolution.py`) == `8b586f1e` 提交版本（`8797df6595780f915113dab2eeacfba6`）一致

⇒ 判据对两种「错误修法」（退回缺陷 / 粗暴 URL 优先）都有鉴别力；本地 sqlite 语义未被修坏。

### ③ 前后对照（DATABASE_URL postgres + 无 DATABASE_TYPE 形态）

| 项 | 修复前（`os.getenv("DATABASE_TYPE", "sqlite")` 默认 sqlite） | 修复后（`resolve_db_url`） |
|---|---|---|
| `DATABASE_URL=postgresql://...`，无 `DATABASE_TYPE` | `_db_type="sqlite"` ⇒ 首分支忽略 URL ⇒ `sqlite:///.../autograph_ai.db` | `_db_type_raw=""` ≠ "sqlite" ⇒ 分支②命中 ⇒ **`postgresql://...`（原样）** |
| `DATABASE_TYPE=sqlite` + postgres URL | `sqlite:///...` | `sqlite:///...`（分支①，本地语义不变） |
| `DATABASE_TYPE=postgresql` 无 URL | 拼 `postgresql://postgres:postgres@localhost:5432/autograph` | 拼 `postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_database}`（分支③，参数化） |

### ④ env.py 与 database_config.py 不再次分叉的保证

- 两者都调用**同一纯函数** `backend/core/db_url_resolution.resolve_db_url`：
  - `env.py:54` `from backend.core.db_url_resolution import resolve_db_url as _resolve_db_url`
  - `database_config.py:24` `from backend.core.db_url_resolution import resolve_db_url as _resolve_db_url`
- 决策逻辑只存在于**一个文件**（`db_url_resolution.py`），两侧只做「读 os.environ → 传参 → 取结果」。
- 纯函数零副作用（不读 env、不连库），判据可直接单测守护。
- `backend/run_migrations.py`（g200 额外发现）也已统一到同一函数（`run_migrations.py:25` import / `:27-41` 调用），三条入口全部同源。

### ⑤ 遗留风险/限制

1. **后端全量 5 failed 为 g201 既有缺陷**（跨月边界配额漏计，`8a795ff8` 已归因，`056cbb2a` 已派单）——与本改动无关，但全量非 0 failed 状态持续到 g201 修复为止。
2. **`backend/migrations/007_create_data_collection_api_configs.py:167`** 仍是 `os.getenv('DATABASE_TYPE', 'sqlite')` 默认 sqlite —— 属**遗留裸 SQL 迁移体系**，不在 alembic 链（`alembic/versions/` 未引用），生产由 `railway.json` 只走 `alembic upgrade head` 不会执行它。故**登记不修**；若未来启用该体系需同步统一。
3. **`PG_*` 回退的密码默认值 `postgres`**（`env.py`/`resolve_db_url` 分支③）——本地开发默认可接受；生产若走 PG_* 回退分支（无 DATABASE_URL 时）需显式设置 `PG_PASSWORD`。Railway 主路径（DATABASE_URL）不受影响。
4. **`database_config.py` 的 `load_dotenv()` 无参**读 cwd `.env`——与 env.py 读 `REPO_DIR/.env` 的**文件来源不同**（Railway 上两者都无 .env，靠注入 env 变量，故实际一致）。若本地同时在 `.env` 与根 `.env` 配置不同值会分叉——建议后续统一 load_dotenv 路径（低优先改进项，已登记）。