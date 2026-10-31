# 给 @backend：🔴 P0 —— `releaseCommand` 会把生产迁移【跑进 SQLite 文件】（⭐⭐ 归位第一刀的前置修复）

> 发出方：指挥官（orchestrator）｜发出时刻：2026-10-31 22:30 CST
> 权威依据：`workspace/pricing/P1b-权威口径速查表.md` 第二十八节（`d283d86d`）
> ⛔ **本单只处理下面第 ① 项（部署配置缺陷）。⭐⭐ 不要碰归位 merge、不要碰 §233、不要碰定价页。**

---

## 目标

让 `alembic upgrade head` 在 Railway 生产上**真正落到 PostgreSQL**，而不是落进容器内一个 SQLite 文件。

⭐⭐ **为什么这是 P0（⭐⭐ 编排方实跑实证，⭐⭐ 不是推理）**

---

## 上下文文件

- `workspace/pricing/P1b-权威口径速查表.md` → **第二十八节**（⭐⭐ 完整实证链）
- `backend/alembic/env.py` → `:15`（`REPO_DIR`）、`:22`（`load_dotenv`）、`:44-76`（⭐⭐ **DB URL 决策逻辑**）
- `railway.json` → `:12`（`releaseCommand` = `cd backend && alembic upgrade head`）
- `backend/.env.production` → 含 `DATABASE_TYPE=postgresql`（⭐⭐ 但 `env.py` **不读它**）
- `.gitignore:32` → `.env` 被忽略（⭐⭐ 仓库根 `.env` 在 Railway 上**不存在**）

---

## 事实链（⭐⭐ 编排方逐条实跑核过，⭐⭐ 请勿凭推理推翻，⭐⭐ 如你实测不一致请在回执里写明）

| # | 事实 | 证据 |
|---|---|---|
| 1 | ⭐⭐ `env.py:48` ⭐⭐ `_db_type = os.getenv("DATABASE_TYPE", "sqlite").lower()` ⇒ **默认 `sqlite`** | 实读源码 |
| 2 | ⭐⭐ `env.py:52-56` ⭐⭐ `if _db_type == "sqlite":` ⇒ **`DATABASE_URL` 被完全忽略**（`elif _db_url:` 永远到不了） | 实读源码 |
| 3 | ⭐⭐ `env.py:22` ⭐⭐ **只** `load_dotenv(REPO_DIR / ".env")`（仓库根）⇒ **不读 `backend/.env.production`** | 实读源码 |
| 4 | ⭐⭐ 仓库根 `.env` ⭐⭐ **被 `.gitignore:32` 忽略** ⇒ Railway 上**不存在** ⇒ `DATABASE_TYPE` 取默认 `sqlite` | `git check-ignore -v .env` |
| 5 | ⭐⭐ `railway.json:12` releaseCommand **无任何 `DATABASE_TYPE` 设置** | 实读文件 |
| 6 | ⭐⭐⭐⭐⭐ **实证**：只设 `DATABASE_URL`（不设 `DATABASE_TYPE`）跑 `alembic upgrade head` ⇒ ⭐⭐ **RC=0、log 全绿**，⭐⭐ 但 ⭐⭐ **PG 库 `alembic_version` 为空、5 个迁移的列/表 `count=0`**，⭐⭐ **迁移全落进了 `<repo>/database/autograph_ai.db` 这个 SQLite 文件**（⭐⭐ 该文件 `alembic_version=p1b_saved_keywords_org_v1`、⭐⭐ 5 个列/表全在 ⇒ 铁证） | ⭐⭐ 编排方本地 PG 演练 |
| 7 | ⭐⭐⭐⭐ **`env.py:45` 的注释自称优先级是「命令行 --postgres > DATABASE_TYPE > DATABASE_URL > 默认 SQLite」**，⭐⭐ **而代码在 `DATABASE_TYPE` 缺省时直接跳到 SQLite，⭐⭐ 根本没让 `DATABASE_URL` 生效** ⇒ ⭐⭐ **注释与实现矛盾 ⇒ 本身即缺陷** | 实读源码 |
| 8 | ⭐⭐ **同一逻辑也在应用侧**：`backend/core/database_config.py:21` `load_dotenv()`（**无参** ⇒ 读 cwd 的 `.env`）＋ `:24` `DATABASE_TYPE = os.getenv('DATABASE_TYPE', 'sqlite')` ⇒ ⭐⭐ **应用与迁移对库的判断可能不一致** | 实读源码 |

⭐⭐ **⇒ 危害（⭐⭐ 比「迁移没跑」更隐蔽）**：⭐⭐ 即使 push 成功、releaseCommand 跑成功、**RC=0 无报错**，⭐⭐ **线上 schema 与代码仍永久不一致**，⭐⭐ 且**没有任何错误信号**。

⭐⭐ **⇒ 叠加红线**：⭐⭐ `railway.json` releaseCommand 无环境判断 ⇒ **push 即触发生产迁移**。⭐⭐ **⇒ 本缺陷不修，归位第一刀也不该开。**

---

## 验收标准

- [ ] ⭐⭐ **【第一选择】让 `env.py` 兑现自己的注释**：⭐⭐ `DATABASE_URL` 存在且以 `postgres` 开头 ⇒ ⭐⭐ **优先使用该 URL**，⭐⭐ **不再要求外部必须设置 `DATABASE_TYPE`**
  - ⭐⭐ 理由：⭐⭐ Railway PostgreSQL add-on **只注入 `DATABASE_URL`**（⭐⭐ 不保证有 `DATABASE_TYPE`）；⭐⭐ 运维侧多设一个变量不是代码的正确性保证
  - ⭐⭐ ⭐⭐ **必须保留 `DATABASE_TYPE=sqlite` 的本地开发语义**（⭐⭐ `.env.example:11` 就是 `sqlite`，⭐⭐ 本地开发与测试依赖它）⇒ ⭐⭐ **不能简单地把默认值改成 `postgresql`**
  - ⭐⭐ ⭐⭐⭐ **建议判据（⭐⭐ 编排方倾向，⭐⭐ 你可给更优方案但必须在回执里说明）**：⭐⭐ **只有当 `DATABASE_URL` 以 `postgres` 开头时才用 URL；⭐⭐ 否则回落到 `DATABASE_TYPE`/默认 SQLite** ⇒ ⭐⭐ 本地 sqlite 语义完全不变
- [ ] ⭐⭐ **同源问题一并核**：`backend/core/database_config.py:21` 的 `load_dotenv()`（无参）⇒ ⭐⭐ **它读 cwd 的 `.env`**；⭐⭐ **迁移与应用是否可能指向不同的库？** ⭐⭐ 若是，⭐⭐ **一并修**（⭐⭐ 或在回执里说明为何不修）
- [ ] ⭐⭐ **必须配一个判据（⭐⭐ 关键）**：⭐⭐ ⭐⭐ **一条能抓住「`DATABASE_URL` 被忽略」的自动化判据**
  - ⭐⭐ **判据形态建议**：⭐⭐ 用 `alembic/env.py` 的 URL 决策逻辑构造一个【可单测的纯函数/入口】，⭐⭐ 断言：⭐⭐ ① 给 `DATABASE_URL=postgresql://...` 且**不给** `DATABASE_TYPE` ⇒ 解析结果是**postgres URL**（⭐⭐ 而非 sqlite）；⭐⭐ ② 给 `DATABASE_TYPE=sqlite` ＋ postgres URL ⇒ 解析结果是 **sqlite**（⭐⭐ 本地语义不变）；⭐⭐ ③ 只给 `DATABASE_TYPE=postgresql` 无 URL ⇒ 走 `PG_*` 回退分支
  - ⭐⭐ ⭐⭐⭐⭐ **判据必须做【变异法自查】（⭐⭐ 硬性）**：⭐⭐ 把判据读的那段逻辑改回旧行为（⭐⭐ 即 `DATABASE_URL` 被忽略）⇒ ⭐⭐ **判据必须转红**，⭐⭐ 并在回执里写出**变异前后的 failed/passed 具体数字**
  - ⭐⭐ ⭐⭐ **⭐⭐ 门禁环境无生产凭据 ⇒ 判据【不得】读真实 env / 不得连真实库**（⭐⭐ 只能用构造的假 URL）
- [ ] ⭐⭐ **验证「真实落库」**：⭐⭐ 在本地 PostgreSQL 上，⭐⭐ **只设 `DATABASE_URL` 不设 `DATABASE_TYPE`** ⇒ ⭐⭐ `alembic upgrade head` ⇒ ⭐⭐ ⭐⭐ **必须能在这个 PG 库里看到 `alembic_version` 与新增表/列**（⭐⭐ 而不是在 `database/autograph_ai.db` 里）
  - ⭐⭐ 编排方已提供可复现的本地演练环境（⭐⭐ 见下「编排方已实测的演练基线」），⭐⭐ 你可以直接用
- [ ] ⭐⭐ **`railway.json` 是否需要同步改**：⭐⭐ 请给出结论 ＋ 理由；⭐⭐ **若你认为只改 `env.py` 就足够 ⇒ 在回执里明确写「railway.json 无需改」并说明依据**
- [ ] ⭐⭐ **⛔ 零生产数据影响**：⭐⭐ 本单**只改 URL 决策逻辑与判据**，⭐⭐ **不改任何业务表、不改数据、不碰 §233、不碰归位 merge**
- [ ] ⭐⭐ **零密钥泄漏**：⭐⭐ 回执与判据里**不得出现真实密钥明文**；⭐⭐ 假 URL 用明显占位（如 `postgresql://u:p@127.0.0.1:55432/dryrun`）

---

## 编排方已实测的演练基线（⭐⭐ 你可直接复用，⭐⭐ 免去重搭环境）

⭐⭐ **本地 PostgreSQL 起法（⭐⭐ 注意 `LC_ALL`，⭐⭐ 否则报 `postmaster became multithreaded during startup`）**：
```bash
export LC_ALL=C LANG=C
/opt/homebrew/bin/pg_ctl -D /opt/homebrew/var/postgresql@15 -o '-p 55432 -k /tmp' -l /tmp/pg_dryrun.log start
/opt/homebrew/bin/psql -h 127.0.0.1 -p 55432 -d postgres -c 'CREATE DATABASE dryrun_g19;'
```

⭐⭐ **归位第一刀的迁移链（⭐⭐ 已双向验证，⭐⭐ 与本单无关但你复现时可用）**：
- ⭐⭐ `develop` 34 迁移 → head = `geo_mentions_sentiment_v1`
- ⭐⭐ 本仓领先 5 个：`p1a_publish_org_id_v1` → `p1a_org_ownership_v1` → `p1a_publish_batch_id_v1` → `p1b_quota_usage_v1` → `p1b_saved_keywords_org_v1`
- ⭐⭐ upgrade RC=0、⭐⭐ downgrade 回 develop head RC=0 且**零残留**、⭐⭐ 连续 3 次 upgrade 幂等（no-op）

⭐⭐ **判据必须遵守的环境约定（⭐⭐ 编排方铁律）**：
```bash
env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python <脚本>
```
⭐⭐ ⭐⭐ **主仓 venv 才有 pytest/fastapi**（⭐⭐ 本仓 `backend/venv` 无 pytest；⭐⭐ Hermes 自带 python3 也无 pytest ⇒ **别用错解释器，否则门禁会假红**）。

---

## 产出路径

- 代码改动：`backend/alembic/env.py`（⭐⭐ ⛔ **只改 URL 决策逻辑段**，⭐⭐ 不要重排文件）
- 判据：`backend/tests/test_alembic_db_url_resolution.py`（⭐⭐ 路径自定，⭐⭐ 但**必须能被 pytest 收集**）
- 回执：`workspace/pricing/部署迁移落库修复-回执-backend.md`

---

## 阻塞上报

遇到以下情况，⭐⭐ **停下并写进回执**，⭐⭐ **不要硬猜硬做**：

1. ⭐⭐ **你认为本单的「事实链」某条不成立**（⭐⭐ 比如你实测 `DATABASE_URL` 其实生效了）：
   - ⭐⭐ **先在回执里写清你的实测命令 ＋ 真实输出**，⭐⭐ **不要直接按你的理解改代码**（⭐⭐ 编排方会复核）
   - ⭐⭐ ⭐⭐ **大概率成立**：⭐⭐ 编排方第一次 dry-run 就是踩中这个坑才查出来的
2. ⭐⭐ **改 `env.py` 会影响应用侧行为**（⭐⭐ 担心本地开发/测试被带偏）：
   - ⭐⭐ **必须同时给出「本地 sqlite 语义不变」的实测证据**（⭐⭐ 即验收标准第 ① 项的判据 ②）
3. ⭐⭐ **本地 PG 起不来**（⭐⭐ 端口占用/数据目录锁）：
   - ⭐⭐ 换端口（⭐⭐ 如 55433）即可，⭐⭐ **不要删现有数据目录**
4. ⭐⭐ **环境缺依赖**：⭐⭐ 用主仓 venv（⭐⭐ 见上）

⭐⭐ **一律把阻塞写进 `workspace/pricing/部署迁移落库修复-回执-backend.md` ＋ 在回执标题行标注 `blocked`。**
