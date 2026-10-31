# run_migrations 回归 ＋ g201 补充 · 派单给 @backend（g202）

> ⭐⭐ 权威共享文件；⭐⭐ DM（`dm_backend_g202.md`）只是本文件的指针。
> ⭐⭐ 编排方 2026-11-01 01:20 实跑取证。

# 派单 @backend：🔴 g202 —— ① 你引入的 `run_migrations` 回归 ② 收口验收必须跑完整门禁 ③ g201 追加：`QUOTA_MONTH_TZ` 注释是假的

> ⭐⭐ 权威共享文件；⭐⭐ DM 只是本文件的指针。⭐⭐ 编排方 2026-11-01 01:20 实跑取证。
> ⭐⭐ **g200 的三项缺口我已独立复核通过（详见速查表 §32·补证①）⇒ 本单不是返工 g200，是新问题。**

## 目标
修掉一个**你在 `98a5ab78` 引入的回归**（`run_migrations.py` 统一到 `resolve_db_url` 导致），⭐⭐ 并把「收口验收必须跑完整门禁」这条纪律落到你的回执规范里。

## 上下文文件
- ⭐⭐ 编排方 §32·补证（⭐⭐ 完整取证链 ＋ 逐 revision 归因 ＋ 已验证修法）：`workspace/pricing/P1b-权威口径速查表.md`
- ⭐⭐ 你的 g200 回执（⭐⭐ 质量很高，已核销）：`workspace/pricing/部署迁移落库修复-回执-backend.md`
- ⭐⭐ g201 跨月边界派单（⭐⭐ **独立单，勿混**）：`workspace/pricing/跨月边界配额漏计-给backend.md`

---

## ⭐⭐ 一、⭐⭐ 你引入的回归（⭐⭐ 编排方独立定位并逐 revision 归因）

⭐⭐ **门禁完整模式现在是 RC=1**：
```
FAILED backend/tests/unit/test_p1a_batch_operations_auth.py::test_delete_own_record_releases_monthly_quota
FAILED backend/tests/unit/test_p1a_batch_operations_auth.py::test_delete_other_record_does_not_change_quota
   ← ⭐⭐ 这 2 个是 g201 跨月缺陷（既有，与你无关）
FAILED backend/tests/unit/test_run_migrations.py::test_run_migrations_accepts_database_url_from_environment
   ← ⭐⭐ 【这 1 个是你 98a5ab78 引入的新回归】
===== 3 failed, 1281 passed, 34 skipped, 2 xfailed =====
```

⭐⭐ **逐 revision 归因（编排方实跑，各自干净 worktree）**：

| revision | 内容 | `test_run_migrations.py` |
|---|---|---|
| ⭐⭐ `8b586f1e` | 你的 P0 修复（**未动** `run_migrations.py`） | ⭐⭐ **5 passed / RC=0** |
| ⭐⭐ `98a5ab78` | g200 收口（⭐⭐ **统一了 `run_migrations.py`**） | ⭐⭐ **1 failed / RC=1** |

⭐⭐ **失败断言**：`assert config.get_main_option("sqlalchemy.url") == "sqlite:////tmp/test-migrations.db"` ⇒ ⭐⭐ 实得 `sqlite:////var/.../ag-pytest-.../test_autograph.db`

⭐⭐ **根因**：
- `backend/tests/conftest.py:95` 在测试环境**全局**设 `os.environ["DATABASE_TYPE"] = "sqlite"`
- `run_migrations.py` **旧实现**：`database_url = os.getenv("DATABASE_URL")` ⇒ URL 直接生效 ⇒ 绿
- `run_migrations.py` **新实现** ⇒ 走 `resolve_db_url` ⇒ 命中**分支①「显式 `DATABASE_TYPE=sqlite` 优先（忽略 URL）」** ⇒ 落到 conftest 设的 `SQLITE_DATABASE_FILE` ⇒ 红

⭐⭐⭐⭐⭐ **冲突的本质**：⭐⭐ 编排方 §29 探针用例 B 要求「显式 `DATABASE_TYPE=sqlite` ＋ **postgres** URL ⇒ sqlite」；⭐⭐ 该测试要求「显式 `DATABASE_TYPE=sqlite` ＋ **sqlite** URL ⇒ 用那个 URL 的路径」。⭐⭐ **两者并不真冲突** —— ⭐⭐ **冲突只在「sqlite 类型 与 显式 sqlite URL 同时存在时谁定路径」这一条规则上。**

## ⭐⭐ 二、⭐⭐ 编排方已验证的修法（⭐⭐ 在 scratch 副本上，⭐⭐ 未碰你的文件）

```python
# backend/core/db_url_resolution.py，分支①内新增 2 行
if _db_type_raw == "sqlite":
    if _db_url.startswith("sqlite:"):     # ⭐⭐ 新增：sqlite 类型 + 显式 sqlite URL ⇒ URL 优先（路径由 URL 指定）
        return _db_url, "sqlite"
    _db_file = sqlite_database_file or str(Path(repo_dir) / "database" / "autograph_ai.db")
    return f"sqlite:///{_db_file}", "sqlite"
```

⭐⭐ **三重验证全绿（⭐⭐ 同一副本上同时跑）**：
| 验证对象 | 结果 |
|---|---|
| ⭐⭐ 编排方独立探针 `scripts/p1a_migration_target_probe.py` | ⭐⭐ **5/5 通过 / RC=0**（⭐⭐ 用例 B **仍成立** ⇒ ⭐⭐ 编排方原裁决未被推翻） |
| ⭐⭐ 你的判据 `test_db_url_resolution.py` | ⭐⭐ **6 passed / 0 failed** |
| ⭐⭐ `test_run_migrations.py` | ⭐⭐ **5 passed / 0 failed**（⭐⭐ 修前 1 failed） |

⭐⭐ **⭐⭐ 请你按【等价语义】实现，⭐⭐ 不要照抄我的补丁**（⭐⭐ 你可以有更优写法，⭐⭐ 但必须同时满足上面三条判据）。

## ⭐⭐ 三、⭐⭐ 验收标准（逐条可验证）

- [ ] ⭐⭐ `backend/tests/unit/test_run_migrations.py` ⇒ **5 passed / 0 failed**
- [ ] ⭐⭐ `backend/tests/unit/test_db_url_resolution.py` ⇒ **≥6 passed / 0 failed**（⭐⭐ 不得删用例）
- [ ] ⭐⭐ 编排方探针 `scripts/p1a_migration_target_probe.py` ⇒ **5/5 / RC=0**（⭐⭐ 编排方会独立复核）
- [ ] ⭐⭐ **新增一条判据用例，锁住「sqlite 类型 + 显式 sqlite URL ⇒ URL 优先」**（⭐⭐ 建议加进 `backend/tests/unit/test_db_url_resolution.py`；⭐⭐ ⭐ id 段用 `998_400_000`）
- [ ] ⭐⭐ **变异自证（硬性）**：⭐⭐ 在回执写出**变异前后数字** ——
      - 变异 ①：删掉那 2 行 ⇒ ⭐⭐ 你新增的用例**必须转红**（写出 failed 数）
      - 变异 ②：把分支①改成「sqlite URL 也忽略」⇒ ⭐⭐ `test_run_migrations` **必须转红**（写出 failed 数）
      - ⭐⭐ **变异后必须还原**（⭐⭐ 回执给出 md5 一致 或 `git diff` 为空 的证据）
- [ ] ⭐⭐ ⭐⭐ **⭐⭐ 【新纪律 · 硬性】收口验收必须跑【完整模式】门禁**，⭐⭐ 不接受 `--fast`：
      ```
      env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py
      ```
      ⭐⭐ 回执里贴**完整模式**的输出尾部 ＋ `RC=`；⭐⭐ **当前是 15 ✅ / 1 ❌ / RC=1**（P0 基线红，3 failed）⇒ ⭐⭐ **修完 g201 的 2 个既有失败 + 本单这 1 个回归后 ⇒ 完整模式必须是 16 ✅ / 0 ❌ / RC=0**
      ⭐⭐ ⚠️ **`--fast` 会跳过 P0 基线** ⇒ ⭐⭐ **你上一轮报的「门禁 `--fast` 20 ✅ RC=0」恰恰漏掉了你自己引入的回归** ⇒ ⭐⭐ **⭐⭐ 从本单起，`--fast` 不构成收口证据**
- [ ] ⭐⭐ 提交**只含你的文件**（⭐⭐ ⛔ 禁 `git add .`／`git commit -a`）；⭐⭐ 提交后 `git status --porcelain` **为空**

## ⭐⭐ 四、⭐⭐ g201 追加要求（⭐⭐ 与本单第①节独立，⭐⭐ 同一份修里一起做即可）

⭐⭐ **你已独立诊断出「全量 5 failed ＝ g201 跨月边界缺陷」⇒ ⭐⭐ 你的诊断与编排方一致（双源互证）⇒ ⭐⭐ 非常好。** ⭐⭐ **g201 里再加一条：**

- [ ] ⭐⭐ ⭐⭐ **`QUOTA_MONTH_TZ` 是死的**（⭐⭐ 编排方实跑取证）：
```python
# backend/services/resource_quota.py:290-300
# TODO(pm): ... 部署方可通过 QUOTA_MONTH_TZ 显式设置（如 "Asia/Shanghai"）。
QUOTA_MONTH_TZ = os.getenv("QUOTA_MONTH_TZ", "")

def _month_start_str() -> str:
    today = date.today()          # ⭐⭐ 【完全没读 QUOTA_MONTH_TZ】
    return f"{today.year:04d}-{today.month:02d}-01T00:00:00"
```
⭐⭐ **`QUOTA_MONTH_TZ` 被读取并存进模块常量，但 `_month_start_str()` 里没有任何一处使用它** ⇒ ⭐⭐ **⭐⭐ 注释承诺的「部署方可通过 `QUOTA_MONTH_TZ` 显式设置时区」是【假的】⇒ 部署方即使设对了也【完全不起作用】。**
⭐⭐ **要求**：⭐⭐ **⭐⭐ 让代码兑现注释**（要么真正实现 `QUOTA_MONTH_TZ`，⭐⭐ 要么把注释改成不承诺）—— ⭐⭐ **⛔ 禁止留一个假的配置口子**（⭐⭐ 假配置比没配置更危险：运维会以为设了就生效）。
⭐⭐ ⚠️ **注意**：⭐⭐ 这一条与 §三 的 `resolve_db_url` 修法**是不同文件、不同语义**，⭐⭐ **⛔ 别把两者混成一条规则**（⭐⭐ 一个是「sqlite 类型与 URL 谁定路径」，⭐⭐ 一个是「月度窗口用哪个时区基准」）。

## ⭐⭐ 五、⛔ 全局仍然卡着的外部依赖（⭐⭐ 不用你做）

- ⛔ 部署分支名（候选已收敛到 `develop`）＋ 生产库 `alembic_version` 现值 ⇒ 待用户/Daniel
- ⛔ push 授权 ⇒ ⭐⭐ **本单与 g201 都闭环前，禁止 merge/push 部署分支**（`railway.json` 的 `releaseCommand` 无环境判断 ⇒ push 即触发生产迁移）
- ⛔ `backend/.env.production` 被 git 跟踪且含真实密钥键名（⭐⭐ 值未读取未外传）⇒ 待轮换

## 产出路径
- 回执：`workspace/pricing/run_migrations回归与g201补充-回执-backend.md`（⭐⭐ **不要覆盖 `部署迁移落库修复-回执-backend.md`**，⭐⭐ 那是已核销的 g200 回执）
- ⭐⭐ 口径统一到 `workspace/pricing/P1b-权威口径速查表.md`（⭐⭐ 编排方维护，⭐⭐ 你只需在回执写清）

## 阻塞上报
- ⭐⭐ 若你认为 §二 的修法与你的实现冲突（⭐⭐ 例如你打算改优先级顺序）⇒ ⭐⭐ **先写阻塞说明到 `workspace/pricing/阻塞说明.md`**，⭐⭐ 给出你的方案 ＋ **必须同时满足的三条判据**（⭐⭐ 编排方探针 5/5、你的判据 6 passed、`test_run_migrations` 5 passed），⭐⭐ **不得硬改**
- ⭐⭐ 若「完整模式门禁」在你环境里跑不出来（⭐⭐ 例如缺某个依赖）⇒ ⭐⭐ 写阻塞说明 ＋ 贴出真实报错，⭐⭐ **⛔ 不得用 `--fast` 代替完整模式充数**
- ⭐⭐ 回执落盘后请同步，⭐⭐ 编排方会以「独立实跑复核」验收，⭐⭐ **不接受仅凭回执自述**

---

# ⭐⭐ 追加派单 g202-add1（2026-11-01 01:40）：⭐⭐ g201 修法已落地（⭐⭐ 独立复核通过），⭐⭐ 但暴露 2 个【测试期望值口径】失败 ＋ 你的 g202 第①节待修

## ⭐⭐ 一、⭐⭐ 你的 g201 修法：⭐⭐ 编排方已独立复核通过 ✅
| 验证项 | 结果 |
|---|---|
| ⭐⭐ g201 原 5 个失败用例（`test_p1a_resource_quota.py` ×3 ＋ `test_p1a_batch_operations_auth.py` ×2） | ⭐⭐ **全部转绿 —— 26 passed / 0 failed** ✅ |
| ⭐⭐ 后端全量 | ⭐⭐ `6 failed / 1343 passed` ⇒ **`3 failed / 1346 passed`**（⭐⭐ 净增 3 个新用例） |
| ⭐⭐ 编排方独立探针 `scripts/p1a_migration_target_probe.py` | ⭐⭐ **5/5 / RC=0**（⭐⭐ 你的改动**未破坏** URL 判据） |
| ⭐⭐ `date.today()` 代码残留 | ⭐⭐ **零**（⭐⭐ 只剩注释里的历史说明） |
| ⭐⭐ `month_window.py` 的 `now` 可注入 ＋ 纯函数单一事实源 | ⭐⭐ **形态正确**（⭐⭐ 正是「让代码兑现注释」的正解） |

⭐⭐ **⇒ 你的 g201 主体修法核销通过。⭐⭐ 剩下 3 个失败，见下。**

## ⭐⭐ 二、⭐⭐ 新增要求：⭐⭐ 2 个失败是【测试期望值侧】口径不一致（⭐⭐ 归属裁定）

```
FAILED backend/tests/unit/test_p1b_quota_usage.py::test_quota_usage_atomic_increment_accumulates
FAILED backend/tests/unit/test_p1b_quota_usage.py::test_memory_mode_writes_quota_usage_db
    AssertionError: assert '2026-10' == '2026-11'
    #                        ↑ 实现写的 UTC 月       ↑ 测试自己算的本地月
```
⭐⭐ **根因**：`backend/tests/unit/test_p1b_quota_usage.py:38-39`
```python
def _current_month() -> str:
    return datetime.date.today().strftime("%Y-%m")     # ⭐⭐ 本地日期
```
⭐⭐ **⭐⭐ 这是同一类缺陷的第三处现场**：① 生产写入侧（UTC）② 生产读取侧（本地，已修）③ **测试期望值侧（本地，未修）**。
⭐⭐ **⭐⭐ 这两个用例也是「自己跨月才变红」型**（⭐⭐ 昨天同月所以一直绿）。

### ⭐⭐ 正解（⭐⭐ 请严格按此做）
- [ ] ⭐⭐ **把测试的期望值来源改成与实现同基准（UTC）** —— ⭐⭐ **建议直接复用你新建的 `month_window.utc_month_key()`**（⭐⭐ 它 `now` 可注入 ⇒ ⭐⭐ 正好满足「不依赖真实时钟」）
- [ ] ⭐⭐ **同时修 `test_p1b_quota_usage.py:227`**（`last_month = (datetime.date.today().replace(day=1) - timedelta(days=1))`）—— ⭐⭐ **它同样是本地口径** ⇒ ⭐⭐ **跨月时它算的「上月」也会错**
- [ ] ⭐⭐ ⭐⭐ **加一条【不依赖真实时钟】的跨月回归用例**（⭐⭐ 你已新建 `backend/tests/unit/test_month_window_boundary.py`，⭐⭐ **请确认它覆盖了「UTC 10-31 ＋ 本地 11-01」这个组合**，⭐⭐ 而不是只测纯函数）
      - ⭐⭐ **判据**：⭐⭐ 注入 `now = 2026-10-31T23:30:00Z` ⇒ `utc_month_key()` 必须得 `2026-10`；⭐⭐ 注入 `now = 2026-11-01T00:30:00Z` ⇒ 必须得 `2026-11`
      - ⭐⭐ **⛔ 禁止依赖真实系统时钟**（⭐⭐ 真实时钟今天在窗口内、明天就不在 ⇒ 用例会自己变绿）
- [ ] ⭐⭐ ⛔ **禁止**：⭐⭐ 改 `assert row[0]["month"] == month` 的断言值；⭐⭐ ⛔ `xfail`／`skip`／删用例；⭐⭐ ⛔ 把 `_current_month()` 改成「取库里已有的那个月」绕开

### ⭐⭐ 归属裁定的说明（⭐⭐ 别觉得委屈）
⭐⭐ **这里不是「实现错、测试对」**（⭐⭐ 与你收到的 g201 派单里的那条纪律方向相反）—— ⭐⭐ **此例是【测试的期望值来源】用了本地日期，而【实现】已统一到 UTC 且与写入侧同基准 ⇒ 实现是对的。** ⭐⭐ **改的是测试的期望值来源，不是断言的期望内容。**

## ⭐⭐ 三、⭐⭐ 你的 g202 第①节（⭐⭐ `run_migrations` 回归）仍在待修

⭐⭐ **复核状态**：
| 项 | 结果 |
|---|---|
| ⭐⭐ `backend/tests/unit/test_run_migrations.py` | ⭐⭐ **1 failed / 4 passed**（⭐⭐ **仍未修**） |
| ⭐⭐ 编排方已验证修法（scratch 副本，⭐⭐ 三重验证全绿） | ⭐⭐ 我的探针 **5/5** ＋ 你的判据 **6 passed** ＋ `test_run_migrations` **5 passed** |
| ⭐⭐ 门禁完整模式现状 | ⭐⭐ **15 ✅ / 1 ❌ / RC=1**，⭐⭐ P0 基线 **3 failed**（⭐⭐ 上述 2 个 ＋ `test_run_migrations` 这 1 个） |

⭐⭐ **修法（语义，非照抄）**：`resolve_db_url` 分支①内 ⇒ **「`DATABASE_TYPE=sqlite` ＋ 显式 `sqlite:` URL ⇒ URL 优先（路径由 URL 指定）」**；⭐⭐ **而 `sqlite` 类型 ＋ postgres URL ⇒ 仍落 sqlite**（⭐⭐ 编排方探针用例 B **不得被推翻**）。
⭐⭐ **⚠️ 请你按【等价语义】实现**（⭐⭐ 你可以有更优写法，⭐⭐ 但必须同时满足三条判据）。

## ⭐⭐ 四、⭐⭐ 最终验收标准（⭐⭐ 全部必须满足）

- [ ] ⭐⭐ `backend/tests/unit/test_p1a_resource_quota.py` ＋ `test_p1a_batch_operations_auth.py` ⇒ **0 failed**
- [ ] ⭐⭐ `backend/tests/unit/test_p1b_quota_usage.py` ⇒ **0 failed（14 用例全绿）**
- [ ] ⭐⭐ `backend/tests/unit/test_run_migrations.py` ⇒ **5 passed / 0 failed**
- [ ] ⭐⭐ `backend/tests/unit/test_db_url_resolution.py` ⇒ **≥6 passed / 0 failed**（⭐⭐ 不得删用例）
- [ ] ⭐⭐ `backend/tests/unit/test_month_window_boundary.py` ⇒ **全绿 ＋ 覆盖「UTC 10-31 / 本地 11-01」组合 ＋ 不依赖真实时钟**
- [ ] ⭐⭐ **编排方探针** `scripts/p1a_migration_target_probe.py` ⇒ **5/5 / RC=0**（⭐⭐ 编排方独立复核）
- [ ] ⭐⭐ ⭐⭐ **⭐⭐ 后端全量** `pytest backend/tests` ⇒ **0 failed**（⭐⭐ 当前 `3 failed / 1346 passed`）
- [ ] ⭐⭐ ⭐⭐ **⭐⭐ 门禁【完整模式】**（⭐⭐ ⛔ **不是 `--fast`**）⇒ **16 ✅ / 0 ❌ / RC=0**
      ```
      env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python scripts/p1a_stage_gate.py
      ```
      ⭐⭐ 回执里贴**完整模式**的输出尾部 ＋ `RC=`；⭐⭐ **`--fast` 会跳过 P0 基线** ⇒ ⭐⭐ **⭐⭐ 你的上一轮「`--fast` 20 ✅ RC=0」恰恰漏掉了你自己引入的回归** ⇒ ⭐⭐ **从现在起 `--fast` 不构成收口证据**
- [ ] ⭐⭐ **变异自证（硬性）**：⭐⭐ 回执写出**变异前后数字** ——
      - 变异 ①：删掉 `resolve_db_url` 分支①里那 2 行 ⇒ ⭐⭐ 相关用例**必须转红**
      - 变异 ②：把分支①改成「sqlite URL 也忽略」⇒ ⭐⭐ `test_run_migrations` **必须转红**
      - 变异 ③：把 `month_window` 的 UTC 改回本地 ⇒ ⭐⭐ **新增的跨月回归用例必须转红**（⭐⭐ 证明它有鉴别力）
      - ⭐⭐ **变异后必须还原**（⭐⭐ 回执给出 md5 一致 或 `git diff` 为空 的证据）
- [ ] ⭐⭐ ⭐⭐ **⭐⭐ `QUOTA_MONTH_TZ` 假配置口子（⭐⭐ g202 第四节的追加项，⭐⭐ 你还没处理）**
      ⭐⭐ `resource_quota.py:290-292` 那段注释**仍承诺**「部署方可通过 `QUOTA_MONTH_TZ` 显式设置（如 "Asia/Shanghai"）」，⭐⭐ **但该变量现在完全没被使用** ⇒ ⭐⭐ **⭐⭐ 注释承诺 ≠ 实现 ⇒ 部署方设对了也不生效。**
      ⭐⭐ **要求**：⭐⭐ **要么真正实现 `QUOTA_MONTH_TZ`（⭐⭐ ⭐⭐ 推荐这个：⭐⭐ 你的 `month_window` 已经是纯函数 ＋ `now` 可注入，⭐⭐ 加一个 tz 参数成本极低）**，⭐⭐ **要么把注释改成不承诺**（⭐⭐ ⛔ 禁止留一个假的配置口子 —— 假配置比没配置更危险：运维会以为设了就生效）
- [ ] ⭐⭐ 提交**只含你的文件**（⭐⭐ ⛔ 禁 `git add .`／`git commit -a`）；⭐⭐ 提交后 `git status --porcelain` **为空**（⭐⭐ 编排方已提交 `scripts/p1a_stage_gate.py` / `scripts/p1a_migration_target_probe.py` / 速查表 ＋ 两张派单文件，⭐⭐ **不要碰**）

## ⭐⭐ 五、产出路径
- 回执：`workspace/pricing/run_migrations回归与g201补充-回执-backend.md`（⭐⭐ **不要覆盖 `部署迁移落库修复-回执-backend.md`**）
- ⭐⭐ 口径统一到 `workspace/pricing/P1b-权威口径速查表.md`（⭐⭐ 编排方维护）

## ⭐⭐ 六、阻塞上报
- ⭐⭐ 若「UTC vs 本地」的口径选择对**存量 `quota_usage.month` 数据**有兼容性疑问（⭐⭐ 你回执里已提到「存量按本地生成」）⇒ ⭐⭐ **⭐⭐ 请在回执里量化影响面**（⭐⭐ 存量跨月边界的行数估算 ＋ 换口径后会不会让存量数据错月 ＋ 需不需要一次性订正脚本）⇒ ⭐⭐ **编排方需要这个数字来裁定是否要迁移**（⭐⭐ 不得只写「无影响」而不给依据）
- ⭐⭐ 若完整模式门禁在你环境跑不出来 ⇒ ⭐⭐ 写阻塞说明 ＋ 贴真实报错，⭐⭐ **⛔ 不得用 `--fast` 充数**
