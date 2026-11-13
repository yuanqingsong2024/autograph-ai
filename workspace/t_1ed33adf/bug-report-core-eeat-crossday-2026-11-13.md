# Bug 报告 / 测试报告 · BUG-CROSSDAY-01：CORE-EEAT 审计测试跨日必红（硬编码 observed_at vs date.today()）

## 基本信息

- **任务/关联文档**: t_1ed33adf（BUG-CROSSDAY-01）· CI run `43432767168`（develop `53fee989`）· 引入提交 `5efae3cd`（2026-11-12 16:58:55 +0800，已确认为当前 HEAD 祖先）
- **严重程度**: **P1**（CI 每日转红，阻断主分支持续集成；非生产运行时故障，故不到 P0）
- **环境**: 本机 worktree `/Volumes/software/new-code/autograph.ai/.worktrees/t_1ed33adf`（分支 `wt/t_1ed33adf`，HEAD `53fee989`，工作区初始干净）
- **权威解释器**: `/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（Python 3.12.11，pytest 9.1.1）
- **执行时间**: 2026-11-13 21:35–21:50 CST

---

## 一、结论摘要

**复现成功**。`backend/tests/unit/test_core_eeat_audit.py::test_ship_field_contract` 在今天（2026-11-13）真实运行必然失败：

```
AssertionError: assert '2026-11-13' == '2026-11-12'
```

根因：测试把「观察日期」硬编码为常量 `OBSERVED_AT = "2026-11-12"`（L40），但被测代码 `CoreEeaTAuditService.audit()` 在未显式传 `observed_at` 时取 `date.today()`（`core_eeat_audit_service.py` L433），测试调用 `audit()`（L113）时**未传 `observed_at`**，却在 L129 断言 `core["observed_at"] == OBSERVED_AT`。跨日即错位：测试只在 `OBSERVED_AT` 所指日期的**当天**能过，其他任何一天必红。CI 于 2026-11-13 首次转红与缺陷引入日（11-12）隔了一天，完全吻合。

**修复方向判定（反向问题结论）**：**应修测试，不修实现**。`observed_at` 在生产契约中是「证据冻结日期（ISO date）」，请求模型明确「缺省为当前 UTC 日期」（动态语义），服务端 `observed_at or date.today().isoformat()` 是设计意图；缺陷在测试侧（断言一个过期的硬编码日期，却不把该日期作为入参传给被测函数）。

---

## 二、复现步骤（逐字命令）

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_1ed33adf
date '+%Y-%m-%d %H:%M:%S %Z'          # → 2026-11-13 21:35:48 CST
env -u PYTHONPATH -u VIRTUAL_ENV \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest \
  backend/tests/unit/test_core_eeat_audit.py -x -q
```

- 解释器路径：`/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`（主仓 venv；worktree 内无 venv，属编排方告知的权威解释器）
- cwd：worktree 根（`backend` 包可导入，pytest rootdir=`<worktree>/backend`，configfile=`pytest.ini`）
- env 处理：`env -u PYTHONPATH -u VIRTUAL_ENV` 清除外部变量，避免串到系统解释器（按编排方给出命令逐字执行）

### 实际结果（复现输出）

```
collected 18 items
backend/tests/unit/test_core_eeat_audit.py .F
___________________________ test_ship_field_contract ___________________________
backend/tests/unit/test_core_eeat_audit.py:129: in test_ship_field_contract
    assert core["observed_at"] == OBSERVED_AT
E   AssertionError: assert '2026-11-13' == '2026-11-12'
======================== 1 failed, 1 passed, 1 warning in 2.52s ================
```

与 CI `43432767168` 失败点、断言内容**逐字一致**。

### 期望结果

- 测试应 `passed`（19 项全绿）；或至少不依赖墙钟日期——同一份测试在任何一天跑都应是确定结果。

---

## 三、证明「跨日问题」而非「固定失败」（三条独立证据）

### 证据 1（无侵入·monkeypatch 冻结 `date.today()` → 常量所指日期：18 passed）

驱动器脚本（存于 scratch，不改任何仓库文件）：在 pytest 进程内把 `backend.services.core_eeat_audit_service.date` 替换为 `today()` 恒返回 `datetime.date(2026, 11, 12)` 的桩，运行**整个 unit 文件**：

```bash
env -u PYTHONPATH -u VIRTUAL_ENV \
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  /Users/yuanqingsong/.hermes/profiles/qa/cache/scratch/freeze_crossday_proof.py
# → backend/tests/unit/test_core_eeat_audit.py .................. [100%]
# → 18 passed, 1 warning in 2.19s        ← 与证据 0 完全相同的代码，仅「今天」不同
```

同一份代码 + 同一 `OBSERVED_AT="2026-11-12"`，仅把 `date.today()` 钉在常量所指日期 → **全绿**。差异只有时间 ⇒ 是跨日错位。

### 证据 2（无侵入·冻结未来任意日期 → 必红）

冻结 `date.today()` → `2026-12-31`，跑同一用例：

```
E   AssertionError: assert '2026-12-31' == '2026-11-12'
```

⇒ 与固定失败（与日期无关）矛盾：若与日期无关，冻结到任何日期都应恒红/恒绿；实际「常量当天绿、任意其他日期红」正是「跨日必红」特征。

### 证据 3（临时改常量→绿→还原→复跑回红，工作区最终干净）

1. 临时把 `backend/tests/unit/test_core_eeat_audit.py` L40 改为 `OBSERVED_AT = "2026-11-13"`（今天）：
   ```
   test_ship_field_contract → 1 passed
   ```
2. 还原为 `"2026-11-12"` 并复跑：
   ```
   E   AssertionError: assert '2026-11-13' == '2026-11-12'
   → 1 failed
   ```
3. 最终 `git status --short` **输出为空（干净）**，确认未遗留任何修改。

## 四、第二处同款常量核实：`backend/tests/api/test_core_eeat_audit_routes.py`

**结论：该文件当前跨日不变红（已实测证明），但它是「休眠炸弹」——P2 潜伏风险。**

### 实测

| 场景 | 结果 |
|---|---|
| 真实今天 2026-11-13 实跑 | `6 passed` |
| 冻结 `date.today()` → 2026-12-31 实跑 | `6 passed` |

### 为什么不红的机制（代码证据）

该文件 `observed_at` 仅出现在两处，**无任何断言引用**：

```python
# backend/tests/api/test_core_eeat_audit_routes.py
L36:  OBSERVED_AT = "2026-11-12"              # 常量定义
L58:  "observed_at": OBSERVED_AT,             # _make_items() 的 item evidence（输入）
L130: "observed_at": OBSERVED_AT,             # 唯一显式传 observed_at 的请求体（test_audit_success_persists_and_consumes_quota）
```

- 全文件 `grep -n "assert.*observed_at"` → **0 命中**：没有任何断言把响应/落库中的 `observed_at` 与常量比较。
- `test_audit_success`（L120）请求体**显式传** `observed_at`（L130）→ 服务端使用显式值，不落 `date.today()`；且该测试只断言 verdict/score_state/upstream_version/license/veto_items_failed，**不断言 observed_at**。
- 其余 5 条测试请求体不传 `observed_at`（服务端走 `date.today()`），但也都**不断言 observed_at**。

⇒ API 测试不会跨日红，不是因为逻辑上安全，而是因为**没有任何断言把动态产物与常量做比较**（不传参 + 不比较）。一旦未来有人补一条「不传 observed_at 且断言 `data["observed_at"] == OBSERVED_AT`」的用例，会立刻重蹈 unit 文件覆辙。

---

## 五、反向问题：`observed_at` 是契约钉死还是本应动态？（决定修测试还是修实现）

**结论：`observed_at` 本应动态（证据冻结日期=审计当天），生产链路缺省即取当天。缺陷在测试侧，应修测试，不修实现。**

证据链：

| # | 证据 | 位置 | 含义 |
|---|---|---|---|
| 1 | 请求模型 `observed_at: Optional[date] = Field(None, description="证据冻结日期（ISO date）；缺省为当前 UTC 日期")` | `backend/schemas/geo_trusted.py` L672–674 | API 契约明示缺省=当前日期（动态） |
| 2 | 架构文档「`observed_at` \| string \| ✅ \| 证据冻结日期（ISO date）」 | `workspace/t_99b14441/architecture-core-eeat-接入方案.md` §9 L345 | 「证据冻结日期」是审计时的观察日期，非固定契约值 |
| 3 | 生产调用方 `observed_at = payload.observed_at.isoformat() if payload.observed_at else None` | `backend/routers/geo_promotion_business.py` L267 | 客户端不传 → None → 服务端落 `date.today()` |
| 4 | 服务端 `observed_date = observed_at or date.today().isoformat()` | `backend/services/core_eeat_audit_service.py` L433 | 缺省当天是**有意的**设计行为 |
| 5 | run schema `observed_at: {"type": "string", "format": "date"}`（required） | `backend/vendor/aaron-marketing-skills-v20.2.0/references/audit-run.schema.json` L7/L12 | 只需是合法日期，无固定值约束 |
| 6 | `build_core_eeat` 从 `run["observed_at"]` 复制到 `core["observed_at"]`（透传，不生成） | `core_eeat_audit_service.py` L304 | 服务端不对值做强校验/钉死 |

**缺陷本质**：测试 `test_ship_field_contract` 模拟的是「调用方未传 observed_at」的真实场景（生产最短路径），却断言一个**过期的硬编码日期**。正确的测试应该要么（a）显式把 `observed_at=OBSERVED_AT` 传给 `audit()`，要么（b）断言值与入参一致/用动态日期。当前写法把「墙钟日期」混进断言，是不可复现/跨日必红测试。

---

## 六、同类问题全仓清单（扫描口径 + 完整结果）

扫描范围：`backend/tests`、`autograph-content-sdk/tests`、`frontend/src`（含 `__tests__`）的全部测试文件；排除 vendor（第三方钉死副本）、node_modules、workspace 历史产物。扫描器识别三种危险模式：A=文件级日期常量被断言行引用、B=断言行含日期字面量、C=断言行同时含日期字面量与动态日期函数；另补扫 `date()/datetime()` 构造常量与 strftime 断言、freezegun/time_machine 使用（0 个文件）。

### 跨日必红（真实缺陷）

| 文件:行 | 模式 | 判定 | 依据 |
|---|---|---|---|
| `backend/tests/unit/test_core_eeat_audit.py` L40（常量）+ L129（断言） | A | **P1 跨日必红（本缺陷）** | 未传 `observed_at` + 断言恒量；当天绿、任意其他日红（三条证据，见§三） |

### 已被排除的候选（逐个人工核验，均为安全）

| 文件:行 | 模式 | 判定 | 依据 |
|---|---|---|---|
| `backend/tests/api/test_core_eeat_audit_routes.py` L36/L58/L130 | A 半拉 | **P2 潜伏（当前免疫）** | 详见§四：不传参 + 不断言；冻结未来日期实测 6 passed |
| `autograph-content-sdk/tests/test_geo_enhancement.py` L275/L328 | B | 安全（输入透传） | `date_published="2024-01-15"` 显式入参 → 断言 `schema["datePublished"] == 同值`；被测 `SchemaGenerator` 透传，非 `now()` 生成 |
| `backend/tests/services/test_usage_tracker.py` L55 | B | 安全（输入透传） | `get_user_stats(3, datetime(2026,8,1), datetime(2026,8,28))` 显式传日期范围（L53），daily date 来自 mock 数据对象（L51）；断言回读 == 输入；被测函数虽缺省用 `datetime.now()`，但本测试显式传参，不触碰缺省路径 |
| `backend/tests/services/test_geo_sampling_persistence.py` L38（`NOW=datetime(2026,8,11,…)`）+ L149/L212 | 构造常量 | 安全（显式入参回读） | 所有调用均以 `now=NOW` / `frozen_at=NOW` 显式传参；断言 `== NOW + timedelta(...)`，被测服务接受显式 `now` 参数 |
| `backend/tests/api/test_qa_r9_pg_timezone.py` L85 | strftime | 安全（动态自洽） | `written` 为 DB `CURRENT_TIMESTAMP` 写后读回，断言 `trend[date] == written.strftime(...)` 同源比较，非硬编码日期 |
| `backend/tests/unit/test_month_window_boundary.py` L162 | B | 安全（时钟注入） | 通过 `monkeypatch.setattr(mw, "_utc_now_fn", lambda: frozen)`（L43）显式注入读取时刻，断言打桩时间；不依赖墙钟 |
| `backend/tests/unit/test_g203_sqlite_dict_order.py` L105–108 | B | 安全（纯函数） | 被测 `_normalize_month_start_str/_normalize_month_start` 是字符串归一化纯函数，输入输出皆硬编码，无时钟参与 |
| `backend/tests/unit/test_p1a_resource_quota.py` | 混杂 | 安全 | 日期常量仅在**注释**（L44）；代码中 `now/month_start` 为 `utcnow()` 动态自洽输入（L131–132），无硬编码日期断言 |
| `backend/tests/unit/test_skills_advanced.py` L259–266/L329 | B | 安全（日志文本） | `2024-01-01 …` 为被测日志压缩器的输入文本样例，断言语义是类型识别（ContentType.LOG），与日期无关 |
| `frontend/src/views/GEO/__tests__/CoreEeatDisplay.spec.ts` L59、`CoreEeatRenderEvidence.spec.ts` L55 | fixture | 安全（纯渲染数据） | `observed_at: "2026-11-12"` 只是组件渲染用的 fixture 字段；被测组件（Badge/Panel）不从系统取日期，测试断言均为渲染文本/类名，无日期比较 |
| `backend/tests/integration/*`（test_publishing_routes / test_ai_generation_routes / test_content_optimization_routes 等） | B（种子） | 安全（输入数据） | `created_at/published_at` 等日期均为插入 DB 的**历史种子输入**，断言多为状态码/结构，无「断言 == 今天」的碰撞 |

**结论：本次全仓扫描仅发现 1 处跨日必红（unit 测试），1 处休眠同款（API 测试），无第三处活跃缺陷。** 扫描边界明确：未覆盖 vendor 第三方副本（非本仓测试逻辑）与 workspace/ 历史 QA 产物（非 CI 测试套件）；如需要可扩大口径重扫。

---

## 七、严重程度与修复方向

### 严重程度

- **P1**（主缺陷，unit 测试）：CI 每天午夜后必红，阻塞 develop 主分支；影响所有依赖该测试的合入。非生产运行时故障，故不升 P0。
- **P2**（潜伏，API 测试）：当前不红，但同款常量+弱断言组合是显而易见的回归地雷，建议在修复时一并处理。

### 建议修复方向（只给方向，不改代码；按推荐序）

1. **【推荐】测试侧显式传参**：`test_ship_field_contract`（及同文件内其他 `audit()` 调用）显式 `observed_at=OBSERVED_AT` 传给被测函数——语义即「本次审计的证据冻结日期为 2026-11-12」，断言与入参自洽，与墙钟无关。
2. **【推荐】二选一（结合 1）**：API 测试 `test_audit_success_persists_and_consumes_quota` 已是「显式传参」范式（L130），保持即可；如需防呆，可给 API 测试补一条「**不传** observed_at 时响应 `observed_at` 应等于当天」的动态断言（用 `date.today().isoformat()` 而非硬编码常量），把「缺省=当天」契约也钉进测试。
3. **常量改为动态**（次要辅助）：若保留「未传参」场景，断言侧改为 `== date.today().isoformat()`（从 `datetime` 导入），但**会造成测试结果依赖运行时间**，仅适合与 freezegun/time_machine 冻结时钟配合使用；项目当前无 freezegun 依赖，需评估是否引入。
4. **防回归加固**（可选）：引入 `freezegun`（或 time_machine）作为 dev 依赖，并在 CORE-EEAT 测试模块加 autouse fixture 冻结「常量所指日期」，使任何未传参断言都在受控时钟下测试——根治「当天过、隔天红」类缺陷的通用手段。

### 涉及模块

- `backend/tests/unit/test_core_eeat_audit.py`（缺陷落点）
- `backend/tests/api/test_core_eeat_audit_routes.py`（潜伏同类）
- `backend/services/core_eeat_audit_service.py`（被测代码，**无需修改**：L433 缺省当天是契约行为）
- `backend/schemas/geo_trusted.py`（契约依据，无需修改）
- `backend/routers/geo_promotion_business.py`（生产调用方，无需修改）

---

## 八、影响范围

- CI `43432767168` 及此后所有 develop 分支后端 pytest：每天 00:00（CST）后 `test_ship_field_contract` 必失败 → 1 failed / 1437+ passed。
- 波及所有依赖 develop 的合并/发布门禁（本缺陷与编排方本轮文档提交无关，CI 转红为跨日自然触发）。

---

## 九、测试环境与可复现性

- 本机 macOS；解释器 `/Volumes/software/new-code/autograph.ai/backend/venv/bin/python`；cwd=`<worktree>/`；`env -u PYTHONPATH -u VIRTUAL_ENV`。
- 复现依赖 vendored scorer 子进程（`rubric-score.py score <run.json>`，纯 stdlib，不读写网络/不访问数据库/不依赖 API key），单用例耗时约 1.5–2.5s。
- 跨日证明驱动器脚本存于 `~/.hermes/profiles/qa/cache/scratch/`（`freeze_crossday_proof.py`、`freeze_unit_future.py`、`freeze_api_future.py`），如需复核可复用。

## 十、工作区清洁确认

- 复现/验证过程中**未修改任何业务代码或测试代码**（唯一临时改动为证据 3 的常量改今天，已**还原并复跑确认回到失败态**）。
- 最终 `git status --short` **为空**（工作区干净，仅新增本报告文件于 `workspace/t_1ed33adf/`）。
- 报告中无任何密钥/token/DSN/连接串/口令；`PG_URL` 等真实连接串未收录（仅以符号表示），如需可在修复卡中另行安全交接。