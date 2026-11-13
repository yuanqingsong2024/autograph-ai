# 后端交接 - BUG-CROSSDAY-FIX-01：CORE-EEAT 审计测试跨日必红修复

- 任务卡：`t_7935bf04`
- 提交人：backend（雷霆）
- 日期：2026-11-14
- 上游判据：QA bug 报告 `workspace/t_1ed33adf/bug-report-core-eeat-crossday-2026-11-13.md` + 编排方 2026-11-13 独立复核结论
- **变更原则：生产代码零改动**（`core_eeat_audit_service.py` / `geo_trusted.py` / `geo_promotion_business.py` 一律未改）

---

## 一、改了什么

### 1. `backend/tests/unit/test_core_eeat_audit.py`（缺陷落点）

**根因**：`test_ship_field_contract` 调 `audit()` 时未传 `observed_at`（服务端 L433 缺省取 `date.today()`），
断言却比较硬编码常量 `OBSERVED_AT = "2026-11-12"` —— 跨日错位必红。

**修法（QA 推荐方案 1：测试侧显式传参 + 断言与入参自洽）**：

- 全部 6 处 `audit()` 调用点（`test_ship_field_contract` / `test_fix_one_veto_caps_final_at_59` /
  `test_block_two_vetoes_has_no_final_score` / `test_undecided_missing_evidence_has_no_scores` /
  `test_core_eeat_does_not_overwrite_four_gates` / `test_invalid_items_fail_closed`）
  显式传 `observed_at=OBSERVED_AT`，语义即「本次审计的证据冻结日期为 2026-11-12」。
- **断言未削弱**：`assert core["observed_at"] == OBSERVED_AT` 原样保留，未被注释/删除/改永真。
- 常量上新增防回归注释：禁止「不传 observed_at + 断言恒量」组合（即本缺陷模式）。

### 2. `backend/tests/api/test_core_eeat_audit_routes.py`（QA 判 P2 潜伏点，**一并处理**）

- 新增 `from datetime import date` 导入。
- 新增测试 `test_audit_without_observed_at_defaults_to_today`：请求体**不传** `observed_at`，
  断言响应 `data["observed_at"] == date.today().isoformat()`（**动态断言**，与墙钟日期无关：
  服务端与断言侧同进程同本地时区，任何一天运行恒等）。把「缺省=当前日期」契约钉进 API 层，
  杜绝未来「有人补一条不传参 + 断言恒量」的用例重蹈覆辙。
- `OBSERVED_AT` 常量加注释：仅供显式入参使用，禁止在缺省路径断言中引用。

两处改动在**同一个 git 提交**内（同源一起改，见 §六）。

---

## 二、为什么这个改法与墙钟无关

修复的核心把「**断言对象**」从「服务端缺省生成的动态 `date.today()` 产物」改为「**显式传入的固定入参**」：

- 修复前：`audit(未传 observed_at)` → 服务端 `observed_at or date.today()` 生成当天 → 断言常量 → 只有常量所指当天能过。
- 修复后：`audit(observed_at=OBSERVED_AT)` → 服务端 `observed_at or …` 取显式值（固定 "2026-11-12"）→ 断言同一常量 → **任意墙钟日期恒等**。

等价性论证（为何语义不变）：被测契约是「`observed_at` 显式传入时原样透传到 `core["observed_at"]`」
（`build_core_eeat` L304 `"observed_at": run["observed_at"]` 透传不生成）。显式传参后断言验证的正是这条
透传契约，且同时保留了对「缺省=当天」的独立覆盖（新增 API 动态断言）。**两条契约都被钉住，断言强度未降**。

---

## 三、变异鉴别力自证（反向变异证明）

### 变异 1：生产侧缺省路径写死

把 `backend/services/core_eeat_audit_service.py` L433
`observed_date = observed_at or date.today().isoformat()` 临时改为 `observed_date = observed_at or "2099-01-01"`，
跑**新增 API 动态断言测试**：

```
assert data["observed_at"] == date.today().isoformat()
E   AssertionError: assert '2099-01-01' == '2026-11-14'
→ 1 failed（正确转红，证明新测试真在测「缺省=当天」契约）
```

### 变异 2：生产侧透传层写死

把 `build_core_eeat` L304 `"observed_at": run["observed_at"]` 临时改为 `"observed_at": "1999-01-01"`，
跑 `test_ship_field_contract`：

```
assert core["observed_at"] == OBSERVED_AT
E   AssertionError: assert '1999-01-01' == '2026-11-12'
→ 1 failed（正确转红，证明该用例在测「observed_at 显式透传」契约而非恒绿）
```

**两条变异均已还原**，还原后复跑两文件回到全绿（25 passed），
最终 `git diff backend/services/core_eeat_audit_service.py` 为空（生产代码零残留），
`git status --short` 仅两个测试文件。

---

## 四、验收实验输出（全部真实运行）

### 1. 今天（2026-11-14）真实运行

```
$ env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
    -m pytest backend/tests/unit/test_core_eeat_audit.py backend/tests/api/test_core_eeat_audit_routes.py -q
backend/tests/unit/test_core_eeat_audit.py ..................   [ 72%]
backend/tests/api/test_core_eeat_audit_routes.py .......        [100%]
======================== 25 passed, 6 warnings in 3.39s ========================
```

### 2. 冻结 `backend.services.core_eeat_audit_service.date` → 2026-12-31（unit）

```
======================== 18 passed, 1 warning in 2.37s =========================
```

### 3. 冻结 → 2026-11-12（unit）

```
======================== 18 passed, 1 warning in 2.20s =========================
```

### 4. 冻结 → 2026-12-31（api，断言侧同钟）

```
[driver] 冻结 date.today() → 2026-12-31 （audit_svc.date + 断言侧 ['tests.api.test_core_eeat_audit_routes']）
======================== 7 passed, 6 warnings in 3.11s =========================
```

### 5. 冻结 → 2026-11-12（api，断言侧同钟）

```
[driver] 冻结 date.today() → 2026-11-12 （audit_svc.date + 断言侧 ['tests.api.test_core_eeat_audit_routes']）
======================== 7 passed, 6 warnings in 2.44s =========================
```

冻结驱动器（无侵入，不落仓库）：`~/.hermes/profiles/backend/cache/scratch/freeze_crossday_driver.py`
（pytest 插件钩子 `pytest_collection_finish` 内冻结，保证 conftest 临时库环境先就绪、后端模块按临时库导入后才 patch）。

### 6. 后端全量 pytest（权威解释器，worktree 无 venv → 主仓 venv）

```
$ cd <worktree> && env -u PYTHONPATH -u VIRTUAL_ENV /Volumes/software/new-code/autograph.ai/backend/venv/bin/python -m pytest -q
= 13 failed, 1440 passed, 6 skipped, 2 xfailed, 49 warnings in 65.97s =

$ ... -m pytest -q --ignore=backend/tests/api/test_ai_visibility_api.py
====== 1440 passed, 6 skipped, 2 xfailed, 49 warnings in 63.03s ======
```

- **全量总数：1440 passed / 6 skipped / 2 xfailed**（失败 0，排除上方单独说明的 AI-VIS 文件后）。
- 13 failed **全部**来自 `backend/tests/api/test_ai_visibility_api.py` —— 与本卡跨日缺陷无关的独立缺陷（详见 §五）。

---

## 五、必须上报的独立问题（本卡一律未修，遵照编排方边界）

### 1. AI-VIS 新测试文件 `test_ai_visibility_api.py` 13 个失败（真缺陷，非环境）

编排方 2026-11-14 00:3x 在 develop `85f4c3c8` 实跑实证（已还原全部变异，worktree 干净），三个根因：

1. **中文进 HTTP header ⇒ UnicodeEncodeError**：`build_brand_and_frozen_set` 默认 `campaign_name="活动"`、`name="测试品牌"`
   拼进 `Idempotency-Key` 请求头 → `UnicodeEncodeError: 'ascii' codec can't encode ...`。HTTP 头必须 ASCII；
   幂等键应改 ASCII（或 hash），中文只留在 body（JSON 无此限制）。
2. **幂等键跨测试复用 ⇒ 测试互相污染**：幂等键仅由 `campaign_name` 派生，全部测试同用默认名 ⇒ 第二个测试 409
   `GEO_BRAND_CONFLICT`。幂等键必须按测试隔离（唯一 `campaign_name` 或键内加测试名/唯一后缀）。
3. **12 个失败同源**：修完 1+2 后重跑应全绿（编排方实测：仅改 ASCII 后 13 failed → 12 failed / 1 passed，
   剩余 12 个为 409 连锁）；若修完仍红需继续查根因并上报，不得交差。

**属 AI-VIS 实现链验收范围（t_15dd06e4 / t_2e62c1d0 / t_722588bf / t_72db57ce 相关），本卡不碰，请编排方转交。**

### 2. `core_eeat_observation.py` L79 提示词模板硬编码 `"observed_at": "2026-11-12"`

**评估结论：构成轻微生产语义问题（低-中严重度），建议后续裁决，本卡未改。**

- 位置：提示词中给模型的 JSON **输出格式示例**（`"evidence": {... "observed_at": "2026-11-12" ...}`）。
- 上下文背景字段（L64/L72）用的是**动态** `observed_at`（审计当天/显式值），但示例里的具体日期是写死的。
- 风险：模型可能照抄示例日期 2026-11-12 作为证据 observed_at，与真实审计观察日不一致 →
  审计轨迹中证据冻结日期的语义真实性受损（评分判定不受影响，scorer 只吃 state 与分数）。
- 建议（供架构/产品决策，非本卡执行）：示例日期改为占位符（如 `<审计当天>`/`{当日日期}`）或动态填充
  审计当天；或至少在示例旁注明「日期须取本次审计的证据冻结日」。

### 3. 守卫链头同步（已达成的基线，非缺陷，仅记录）

本卡 worktree 初建时基于 `57786e48`（早于 AI-VIS 链头修复），全量测试因 `quota_reset_guard.py`
`_KNOWN_CHAIN_HEADS` 缺 `geo_ai_visibility_p0_v1` 而全部 ERROR。按编排方指示，worktree 已 ff-only
同步到 develop `85f4c3c8`（守卫修复提交），链头同步后全量可跑。`backend/core/quota_reset_guard.py` 白名单
现为 `("unify_generated_content_v1", "geo_ai_visibility_p0_v1")`。

---

## 六、同类问题全仓复核（QA 清单有效性确认）

QA 报告 §六 已给出全仓扫描清单（1 处活跃 P1 + 1 处潜伏 P2 + 11 处排除项）。本卡**复核**该清单有效性，
未重扫交差：

| QA 排除项 | 复核方式 | 结论 |
|---|---|---|
| `backend/tests/api/test_core_eeat_audit_routes.py` L36/L58/L130（P2 潜伏） | 全文件 grep 无任何 `assert … observed_at`；L130 显式传参 | 判定成立 → **本卡已处理（补动态断言）** |
| `autograph-content-sdk/tests/test_geo_enhancement.py` L275/L328 | 读代码：`date_published="2024-01-15"` 显式入参 → 断言回读同值（透传） | 判定成立（安全） |
| `backend/tests/services/test_usage_tracker.py` L55 | `get_user_stats(3, datetime(2026,8,1), datetime(2026,8,28))` 显式入参回读 | 判定成立（安全） |
| `backend/tests/services/test_geo_sampling_persistence.py` | 所有调用均 `now=NOW`/`frozen_at=NOW` 显式入参，断言 `== NOW+delta` | 判定成立（安全） |
| `backend/tests/api/test_qa_r9_pg_timezone.py` L85 | DB `CURRENT_TIMESTAMP` 写后读回，断言 `written.strftime(...)` 同源 + 5 分钟宽限 | 判定成立（动态自洽） |
| 其余（month_window_boundary / g203 / p1a_resource_quota / skills_advanced / GEO 前端 fixture / integration 种子） | 抽查各判定依据（时钟注入 / 纯函数 / 注释 / 日志文本 / fixture / 种子输入） | 判定成立（安全） |

**复核结论：无第二处活跃缺陷。** 补充扫描：`grep 'date.today()|datetime.now()|utcnow()' backend/tests`
仅 4 处断言侧引用，全部落于 CORE-EEAT 两文件（本卡已处理）与 `test_qa_r9_pg_timezone`（动态自洽）——
与 QA 清单一致，无遗漏。

---

## 七、涉及路径

- `backend/tests/unit/test_core_eeat_audit.py`（改：6 处 audit() 显式传参 + 常量注释）
- `backend/tests/api/test_core_eeat_audit_routes.py`（改：新增动态断言测试 + date 导入 + 常量注释）

**生产代码（`backend/services/core_eeat_audit_service.py` 等）：零改动。**

## 八、如何验证（复现清单）

- [ ] 真实今天跑两个文件：`25 passed`（见 §四.1）
- [ ] 冻结 `core_eeat_audit_service.date` → 2026-12-31 与 2026-11-12，unit 均 `18 passed`（见 §四.2/3）
- [ ] 冻结同上（断言侧同钟），api 均 `7 passed`（见 §四.4/5）
- [ ] 变异 1（缺省写死）→ 新 API 动态断言转红；变异 2（透传写死）→ `test_ship_field_contract` 转红；均还原（见 §三）
- [ ] 全量 pytest（排除 AI-VIS 文件）：`1440 passed / 6 skipped / 2 xfailed`，失败 0（见 §四.6）
- [ ] `git status --short` 仅两个测试文件；生产代码 `git diff` 为空

## 九、风险 / 未做项

- 未做：AI-VIS 13 failed（越界，转交）；`core_eeat_observation.py` L79 示例日期（记录待裁决）。
- 风险：API 新增动态断言依赖测试进程与服务端**同一本地时钟**（任何真实运行日恒等；仅「冻结服务端模块而
  不冻结断言侧」的人为场景会假红 —— 并非被测代码缺陷，驱动器已做两边同钟处理）。
- 本卡 commit 仅本地，未推远端（local-only 契约；develop 合入走既有流程）。

## 十、文档清洁声明

本报告不含任何真实密钥、token、DSN、连接串、口令（无此类内容；如涉及外部 URL/凭据一律 [REDACTED] 处理）。
全文不含星级装饰符号。