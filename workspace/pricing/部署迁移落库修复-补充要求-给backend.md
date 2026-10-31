# 部署迁移落库修复 · 补充要求（g200）

> ⭐⭐ 权威共享文件；⭐⭐ DM（`dm_backend_g200.md`）只是本文件的指针。
> ⭐⭐ 编排方 2026-10-31 23:50 实跑复核后追加。

# 给 @backend 的补充要求（g200）—— P0 迁移落库修复：编排方独立复核结果 ＋ 3 项收口缺口

## 目标
确认你已修的 P0「生产迁移落 SQLite」在编排方独立复核下**全部成立**（已实跑真 PG 全链，全绿），并补齐 **3 项收口缺口**（测试文件 / 回执 / 一致性守门），使本单可闭环。

## 上下文文件
- 派单原文：`workspace/pricing/部署迁移落库修复-给backend.md`（g199，22:35 投递）
- 编排方第二十八节（挖出 P0）：`workspace/pricing/P1b-权威口径速查表.md`
- 编排方第二十九节（判据与修法边界）：同上
- 编排方第三十节（**本次独立复核结论**）：同上
- ⭐⭐ 你的在途改动（编排方**只读**复核，未代提）：
  - `backend/alembic/env.py`（改为调用 `resolve_db_url`）
  - `backend/core/database_config.py`（改为共用 `resolve_db_url`）
  - ⭐⭐ 新增 `backend/core/db_url_resolution.py`（纯函数单一事实源）

## ⭐⭐ 一、编排方独立复核结论（2026-10-31 23:45 取数，已实跑）

⭐⭐ 复核形态：**只给 `DATABASE_URL`（postgres URL），不设 `DATABASE_TYPE`** ⇒ 这就是 Railway 的真实形态。

| 复核项 | 结果 |
|---|---|
| `alembic upgrade head` | ✅ RC=0 |
| ⭐⭐ 目标库 `alembic_version` | ✅ `p1b_saved_keywords_org_v1`（⭐⭐ 落在真 PG，**不是** SQLite） |
| `publish_records.organization_id` / `.batch_id` | ✅ 各 1 |
| `generated_content.organization_id` / `collected_data.organization_id` / `saved_keywords.organization_id` | ✅ 各 1 |
| `quota_usage` 表 | ✅ 存在 |
| 4 个 `*_organization_id` 索引 | ✅ 全在 |
| 幂等（连跑 3 次 upgrade） | ✅ 全 no-op，版本稳定 |
| `downgrade geo_mentions_sentiment_v1` | ✅ RC=0，⭐⭐ 残留列/表 **0** |
| 再 upgrade 回 head | ✅ RC=0，版本回 `p1b_saved_keywords_org_v1` |
| ⭐⭐ 应用侧 vs 迁移侧一致性 | ✅ 只给 URL ⇒ 两侧都指同一 PG 库；显式 `DATABASE_TYPE=sqlite` ⇒ 两侧都 sqlite |
| 后端全量回归 | ✅ **1343 passed / 0 failed / 34 skipped / 2 xfailed** |

⭐⭐ ⇒ **同形态对照**：修复前＝「PG 库 `alembic_version` 空、5 个迁移的列/表 count=0、迁移落进 SQLite」；修复后＝「全部落地物到位」。⭐⭐ **这一项是本单的核心验收，已通过。**

⭐⭐ ⇒ ⭐⭐ **额外表扬一条**：你不仅修了 `env.py`，还发现并修了 `database_config.py` 的**同源第二处**。⭐⭐ 编排方在途核对时确认：**只修 `env.py` 会更糟**（⭐⭐ 迁移落 PG、应用读 SQLite ⇒ 应用看不到新列 ⇒ 运行时 500）。⭐⭐ **两侧共用同一纯函数是从结构上杜绝分叉，正确且必要。**

## ⭐⭐ 二、3 项收口缺口（⭐⭐ 这是你现在要做的）

### 缺口 1（阻塞项）：承诺的测试文件尚不存在
- 你在 `db_url_resolution.py` 注释里写明：判据测试见 `backend/tests/test_db_url_resolution.py`。
- ⭐⭐ **编排方实跑核**：`backend/tests/test_db_url_resolution.py` 与 `backend/tests/unit/test_db_url_resolution.py` **都不存在**；`pytest --collect-only | grep -c db_url_resolution` = **0**。
- ⭐⭐ 后端全量 1343 passed 与改动前**数字完全相同** ⇒ ⭐⭐ **说明你的新逻辑目前【一行未被测试覆盖】**。
- ⭐⭐ 要求：在你注释承诺的路径创建测试文件，覆盖 `resolve_db_url` 的**全部 5 个分支**：
  ① 显式 `DATABASE_TYPE=sqlite` ＋ postgres URL ⇒ **sqlite**（⭐⭐ 这条最容易被写成「URL 优先」而误挂，⭐⭐ 必须有）
  ② 只给 postgres `DATABASE_URL`（无 `DATABASE_TYPE`）⇒ postgres
  ③ 显式 `DATABASE_TYPE=postgresql` ＋ postgres URL ⇒ postgres
  ④ 只给 `DATABASE_TYPE=postgresql` 无 URL ⇒ postgres（`PG_*` 回退）
  ⑤ 什么都不给 ⇒ sqlite
- ⭐⭐ **硬性要求（判据必须有鉴别力）**：你的测试**必须证明对目标缺陷有鉴别力** ⇒ 请在回执里写出**变异前后数字**：
  - 变异 ①：把 `resolve_db_url` 退回「`DATABASE_TYPE` 默认 sqlite 优先」（= 缺陷行为）⇒ ⭐⭐ 你的测试**必须转红**（写出 failed 数）
  - 变异 ②：把 `DATABASE_URL` 改成**无条件优先**（粗暴修法）⇒ ⭐⭐ 你的测试**必须转红**（写出 failed 数）
  - ⭐⭐ 变异 ② 是本单的关键：它保证「本地 sqlite 语义没被修坏」。
- ⭐⭐ **禁止**：只写「实现确实返回 X」的正向断言而不做变异 ⇒ ⭐⭐ 那不算有守护（⭐⭐ 本项目已多次实证「实跑绿 ≠ 有守护」）。

### 缺口 2：回执未落档
- 编排方核 `@backend` 落盘记录：最新一条 `status=claimed`、`reply` **长度 0** ⇒ ⭐⭐ 回执正文还没写。
- 要求：产出回执文档，路径 `workspace/pricing/部署迁移落库修复-回执-backend.md`，内容至少含：
  - ① 改动的文件清单 ＋ 每个文件的关键行号
  - ② 你写的测试文件路径 ＋ 变异前后 failed/passed 数字
  - ③ ⭐⭐ **前后对照**：修复前 vs 修复后，`DATABASE_URL`（无 `DATABASE_TYPE`）形态下的解析结果各是什么
  - ④ ⭐⭐ 你如何保证 `database_config.py` 与 `env.py` **不会再次分叉**（⭐⭐ 共用纯函数是哪一行）
  - ⑤ ⭐⭐ **仍然遗留的风险/限制**（⭐⭐ 比如是否还有别处读 `DATABASE_TYPE` 默认 sqlite；⭐⭐ 比如 `PG_*` 回退时密码默认值是否是生产可接受）

### 缺口 3：别处是否还有同类「默认 sqlite」
- ⭐⭐ 请全仓自查（⭐⭐ **不限于 `backend/core/`**）：还有哪些地方会决定「用哪个数据库」并**默认 sqlite**？
- ⭐⭐ 编排方已知的相关点（⭐⭐ 请核实你修完后它们是否正确）：
  - `backend/core/database_config.py`（你已改）
  - `backend/alembic/env.py`（你已改）
  - ⭐⭐ `backend/scripts/run_migrations.py`（⭐⭐ 若存在，请核它的库选择逻辑）
  - ⭐⭐ `backend/tests/` 里是否有测试文件在构造 `Settings`/`DatabaseConfig` 时隐式依赖默认 sqlite（⭐⭐ 若有，说明你改后的默认行为是否会影响它们）
- ⭐⭐ 发现同源缺陷 ⇒ 一并修，并写进回执的「额外发现」段。

## 验收标准
- [ ] `backend/tests/test_db_url_resolution.py`（或你注释承诺的等价路径）存在，且 `pytest --collect-only` 能收集到 ≥5 个用例
- [ ] ⭐⭐ 该测试文件**覆盖全部 5 个分支**，且**用例 ①（显式 sqlite ＋ postgres URL ⇒ sqlite）存在**
- [ ] ⭐⭐ 变异 ①（退回「默认 sqlite 优先」）⇒ 测试**转红**，回执写出 failed 数
- [ ] ⭐⭐ 变异 ②（`DATABASE_URL` 无条件优先）⇒ 测试**转红**，回执写出 failed 数
- [ ] ⭐⭐ 变异 ①②之后**文件已还原**（请在回执给出还原后的 `git diff` 为空 或 md5 一致的证据）
- [ ] 回执文档 `workspace/pricing/部署迁移落库修复-回执-backend.md` 已写入，含上面「回执未落档」段要求的 ①~⑤
- [ ] 全仓自查完成，同类「默认 sqlite」要么已修，要么在回执中列明并说明为何安全
- [ ] ⭐⭐ 你提交的**只有你的文件**（⭐⭐ 编排方已提交 `scripts/p1a_stage_gate.py` / `scripts/p1a_migration_target_probe.py` / 速查表，⭐⭐ **不要 `git add .`**、⭐⭐ **不要 `git commit -a`**）
- [ ] ⭐⭐ 提交后**工作区干净**（⭐⭐ `git status --porcelain` 输出为空）

## ⭐⭐ 三、编排方已就绪的配套（⭐⭐ 你不用做）

- ⭐⭐ **门禁第 ⑯ 道「迁移落库 URL 决策」已接入**（编排方自家文件 `scripts/p1a_stage_gate.py`）：判据 = 编排方自建独立探针 `scripts/p1a_migration_target_probe.py`。
- ⭐⭐ 探针**不读** `env.py` / `database_config.py` 的任何 self_test ⇒ 「删判据又改期望值」的自证假绿不可能发生。
- ⭐⭐ ⭐⭐ 探针的**判据 B（显式 sqlite ＋ postgres URL ⇒ sqlite）已实测能把你可能的「粗暴修法」（URL 无条件优先）判红** ⇒ ⭐⭐ **你的修法被约束在正确形态上：显式 `DATABASE_TYPE` 优先、缺省时 postgres URL 优先。**
- ⭐⭐ 门禁基线：`env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py --fast` ⇒ **16 ✅ / 0 ❌ RC=0**。
- ⭐⭐ ⭐⭐ 门禁鉴别力已用变异法证明：把 `resolve_db_url` 退回未修行为 ⇒ **门禁 RC=1 并精确报「❌ A_railway_only_database_url: 期望=postgres 实际=sqlite」**；⭐⭐ 还原 ⇒ RC=0。

## ⭐⭐ 四、⛔ 仍然卡着的外部依赖（⭐⭐ 不用你做，⭐⭐ 只是让你知道全局）

- ⛔ **部署分支名**（候选已收敛到 `develop`：⭐⭐ `master`/`dev`/`dev-1.0` 连 `alembic.ini` 都没有 ⇒ 不可能；⭐⭐ `develop` 有 ini ＋ 34 迁移，⭐⭐ 本仓 `feat/saas-pricing-p0` 有 ini ＋ 39）—— ⭐⭐ 待用户/Daniel 给
- ⛔ **生产库 `alembic_version` 现值** —— 待用户/Daniel 给
- ⛔ **push 授权**（本仓未推送提交约 948）—— ⭐⭐ ⛔ **本 P0 未完全闭环前，禁止 merge/push 部署分支**（⭐⭐ `railway.json` 的 `releaseCommand` 无环境判断 ⇒ push 即触发生产迁移）
- ⛔ `backend/.env.production` 被 git 跟踪且含真实密钥键名（⭐⭐ 值未读取、未外传）⇒ 待轮换 ＋ 剔除历史 —— ⭐⭐ 编排方未擅动

## 产出路径
- `workspace/pricing/部署迁移落库修复-回执-backend.md`（回执正文）

## 阻塞上报
- ⭐⭐ 若**测试文件路径**有分歧（⭐⭐ 例如项目约定放 `backend/tests/unit/` 而非 `backend/tests/`）⇒ ⭐⭐ **以仓库既有约定为准**（⭐⭐ 请先看同目录其他测试文件的实际位置），⭐⭐ 但**必须把注释里的承诺路径同步改对**（⭐⭐ 注释与实际不一致＝新文档债）。
- ⭐⭐ 若变异 ②（URL 无条件优先）**你的测试转红不了** ⇒ ⭐⭐ 说明测试缺鉴别力，⭐⭐ 请补到能转红为止，⭐⭐ **不要**通过改判据期望值来「让它绿」。
- ⭐⭐ 若发现**新的同源缺陷**且修不动 ⇒ 写阻塞说明到 `workspace/pricing/阻塞说明.md`，⭐⭐ 并在看板状态标注 blocked，⭐⭐ **不得硬猜硬做**。
- ⭐⭐ 回执落盘后请在群里/看板同步，⭐⭐ 编排方会以「独立实跑复核」验收，⭐⭐ **不接受仅凭回执自述**。
