# 定价口径一致性校验 - 用法说明与基线差异清单

**产出人**: QA (@qa)
**日期**: 2026-10-27（增强版）
**关联任务**: P0 定价统一（Daniel 定稿为唯一真值）
**分支**: `feat/saas-pricing-p0`

---

## 1. 一句话说明

一套可重复执行的自动化校验，把「定价口径统一」的 4 处（+2 处）数据源逐项比对，
任何一处不一致都会让命令以非 0 退出码失败，并打印出**第几处 / 第几项 / 具体文件与字段**。

---

## 2. 快速开始

### 2.1 一条命令跑完

```bash
cd /Volumes/software/new-code/autograph-pricing
python3.12 -m pytest backend/tests/test_pricing_consistency.py -v
```

**退出码语义**：

| 退出码 | 含义 |
|---|---|
| `0` | 全部一致（改造完成后应为此） |
| `1` | 存在不一致 |

### 2.2 独立入口（不依赖 pytest 的断言收集，适合 CI）

```bash
cd /Volumes/software/new-code/autograph-pricing
python3.12 scripts/pricing_consistency_check.py            # 人类可读，逐项打印
python3.12 scripts/pricing_consistency_check.py --json     # 机器可读（CI 解析）
python3.12 scripts/pricing_consistency_check.py --quiet    # 只看失败项
```

独立入口与 pytest 入口**共用同一套校验逻辑**（复用
`backend/tests/test_pricing_consistency.py` 里的函数），不会出现两套标准。
`pytest.skip` 在独立入口里记为 `SKIP` 而非 `FAIL`。

### 2.3 生成/更新基线快照

```bash
cd /Volumes/software/new-code/autograph-pricing
python3.12 scripts/pricing_consistency_baseline.py
```

输出人类可读清单，并写入 `workspace/pricing/baseline.json`（机器可读，供 diff 对比）。
该脚本用 `--junit-xml` 解析结构化结果，不依赖终端文本格式，状态与用例名一一对应。

### 2.4 只看失败明细（推荐日常使用）

```bash
cd /Volumes/software/new-code/autograph-pricing
python3.12 -m pytest backend/tests/test_pricing_consistency.py --tb=short -q
```

失败信息形如：

```
[GET /api/v1/billing/plans] free.limits.max_websites 不一致
    期望: '<应存在>'
    实际: '<缺失>'
    说明: 接口需返回 5 项资源上限，供前端从 API 派生
```

---

## 3. 环境与依赖

| 项目 | 要求 |
|---|---|
| Python | 3.12（worktree 内**没有** venv，用 `python3.12`） |
| pytest | 已随项目环境提供 |
| fastapi / httpx | 已有（用于 `TestClient` 实跑 `/plans`，**无需起服务**） |
| 数据库 | **不需要**。校验不访问业务库 |
| Redis / 外部服务 | **不需要** |
| 工作目录 | 仓库根目录（脚本内部用绝对路径定位，任意目录调用亦可） |

**worktree 内没有 venv 时的调用方式**：

```bash
# 方式 A（推荐）：用系统 python3.12
cd /Volumes/software/new-code/autograph-pricing
python3.12 -m pytest backend/tests/test_pricing_consistency.py -v

# 方式 B（fallback）：用主仓 venv 的解释器
/Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
  -m pytest backend/tests/test_pricing_consistency.py -v
```

---

## 4. 文件布局与设计要点

| 路径 | 作用 |
|---|---|
| `backend/tests/pricing_expectations.py` | **唯一可编辑的期望值来源**（口径表 + 语义标签 + 豁免清单） |
| `backend/tests/test_pricing_consistency.py` | 校验逻辑（断言都在这里，期望值不在这里） |
| `scripts/pricing_consistency_check.py` | 独立入口（CI 友好，逐项打印 + JSON 输出） |
| `scripts/pricing_consistency_baseline.py` | 基线快照生成器 |
| `workspace/pricing/baseline.json` | 机器可读基线快照 |
| `workspace/pricing/阻塞说明.md` | 口径歧义阻塞说明 + 推荐 |

> **核心设计：期望值与断言逻辑完全分离。**
> PM 裁决落地后只需改 `pricing_expectations.py` 一处，脚本即刻变严格，
> 不需要改任何断言。这解决了「口径散落在多个断言里，改一处要改十处」的问题。

---

## 5. 唯一口径（Daniel 定稿）

| plan id | 名称 | 价格 | 周期 | 网站 | AI生成/月 | 关键词 | 发布/月 | 席位 |
|---|---|---|---|---|---|---|---|---|
| free | 免费版 | 0 | 永久 | 1 | 30 | 5 | 0（禁用） | 0（仅本人） |
| pro | 专业版 | 99 | 月 | 5 | 1000 | 50 | 100 | 0（仅本人） |
| agency | 代理版 | 299 | 月 | 20 | 5000 | 200 | -1（不限） | 10 |
| enterprise | 企业版 | 定制 | 定制 | -1 | -1 | -1 | -1 | -1 |

免费版 `excluded_features` **恰好 4 项**（key 固定）：

- `answer_block_optimization`（Answer Block 优化）
- `batch_generation`（批量生成）
- `multi_platform_publish`（多平台发布）
- `api_access`（API 访问）

这 4 项**不得**出现在 free 的 included 权益里；`pro`/`agency`/`enterprise`
的 `excluded_features` 必须为空数组。

---

## 6. 校验范围

### 6.1 两层校验模型

| 层 | 含义 | 失败后果 |
|---|---|---|
| **A 层** | 三处交叉一致：`pricing.json` ↔ `PRICING.md` ↔ `GET /api/v1/billing/plans` 的 5 项 limits 与价格必须相等 | 硬失败 |
| **B 层** | 与唯一口径（Daniel 定稿）一致：口径表写明数值的字段精确匹配 | 硬失败 |
| **附加** | 措辞 / 支付方式 / 免费版不含项 / 旧标识残留 / 前端硬编码 / 文档表格 | 硬失败 |

口径表中写 `-` 的字段（free 发布、free/pro 席位、agency 发布）在 B 层使用容忍集合
`{0, null, -1, 1}`，因为 `-` 在当前实现中有多种语义 —— 详见
[阻塞说明](../../workspace/pricing/阻塞说明.md)。

### 6.2 六处校验对象

| # | 对象 | 路径 | 校验内容 |
|---|---|---|---|
| 1 | 前端定价页 | `frontend/src/views/Billing/Pricing.vue` | 无硬编码价格字面量；支付方式只留信用卡 |
| 2 | 后端接口 | `GET /api/v1/billing/plans` | 与口径一致；与 pricing.json 派生关系一致 |
| 3 | 定价文档 | `PRICING.md` | 概览表 + `max_*` 字段对照表 与 pricing.json 一致 |
| 4 | 数据源 | `pricing.json` | 4 档 plan 的 id/名称/价格/周期/5 项 limits 与口径一致 |
| 5 | 使用说明 | `docs/使用说明.md` | 套餐表逐项与 pricing.json 一致；无旧名 |
| 6 | 开发计划 | `DEVELOPMENT_PLAN.md` | 同上 |

### 6.3 硬性交付物：缺失 = **fail**，不是 skip

| 校验项 | 说明 |
|---|---|
| `test_pricing_json_exists` | `pricing.json` 必须存在且 plans 非空 |
| `test_pricing_md_exists` | `PRICING.md` 必须存在且含套餐概览表 |
| `test_api_plans_endpoint_reachable` | `/plans` 必须返回 200 且含 plans 数组 |

> 早期版本这 3 项在文件/端点缺失时会 **skip**。
> 已改为 **fail** —— `pricing.json` / `PRICING.md` 是 P0 硬性交付物，
> 静默放过等于把「缺失」当「通过」。

### 6.4 新增校验 1：excluded_features 透出

| 校验项 | 覆盖 |
|---|---|
| `test_api_plans_expose_excluded_features` | 每个 plan 都返回 `excluded_features` 字段 |
| `test_api_plans_free_excluded_features_exact` | free 恰好 4 项且 key 集合**精确相等** |
| `test_api_plans_other_plans_excluded_features_empty` | pro/agency/enterprise 为空数组 |
| `test_free_excluded_items_not_in_free_features` | 4 项禁止能力未混入 free 的 included 权益 |

### 6.5 新增校验 2：旧标识残留扫描

| 校验项 | 覆盖 |
|---|---|
| `test_no_legacy_plan_id_usage` | 全库不再把 `personal`/`team` 当 plan id 用 |
| `test_no_legacy_plan_names` | 全库不再出现「个人版」「团队版」 |
| `test_no_legacy_price_values` | 定价语境下不再出现 `19`/`499`/`999` |

**上下文判定规则**（避免误报）：

- 旧 plan id：只在 **plan id 语境** 命中才算
  （`plan="team"`、`"personal": {`、`PLAN_LIMITS[...personal]`、`plan_id: "team"` 等）。
  普通业务词（如「团队协作 / team collaboration」）不误报。
- 旧套餐名：全库字面匹配。
- 旧价格：**只在价格语境**命中（`¥19` / `price: 19` / `价格 19` 等）。
  - `100` **不全局禁止** —— 新口径里 100 是 pro 的发布篇数。
    额度语境（发布 / 篇每月 / 次每月 / 生成 / 关键词 / 席位 / 网站 / 审计）
    且无货币符号 → 放过。
  - 模型 token 计费字段（`input_price` / `output_price` / `unit_price` …）→ 放过。
    这类单价属 AI 供应商计费，与套餐定价无关。

**豁免目录**（在 `pricing_expectations.py` 中**显式登记**并附原因，不是静默漏检）：

| 路径 | 原因 |
|---|---|
| `workspace/` | QA 报告 / PM 核验记录，需引用旧名旧价描述待修项 |
| `docs/design/` | P0 架构方案文档，内容是「旧值 → 新值」改造清单 |
| `docs/qa/` | QA 自身产出的校验文档 |
| `autograph-content-sdk/` | 独立 SDK，不属本项目定价口径范围 |
| `backend/tests/` | **仅价格扫描豁免**；测试用例中的故意错误样本非产品残留 |
| `frontend/src/test/` | 前端测试目录 |

> `backend/tests` **不**在旧 plan id 扫描的豁免里 ——
> 测试代码引用旧 plan id 同样是残留，需与生产代码一并整改。

### 6.6 新增校验 3：enterprise.price 表达

| 校验项 | 覆盖 |
|---|---|
| `test_enterprise_price_expression` | `price` ∈ {`null`, `0`}，且 `price_display` **必须**含「定制」 |
| `test_price_display_matches_expected` | 各 plan 的 `price_display` 与口径一致 |

两种合规表达（`null` / `0`）在跨源比对时归一到同一语义目标「定制」，
但**不接受**其他裸数字。定案后收紧方式见第 9 节。

### 6.7 新增校验 4：limits 键集合严格性

| 校验项 | 覆盖 |
|---|---|
| `test_api_plans_limits_keyset_exact` | `/plans` 的 `limits` 键集合**精确等于** 5 个 `max_*` 键 |

用集合相等（`==`）而非包含关系：旧短名（`sites` / `ai_generations_per_month` /
`keywords` / `articles_per_month` / `seats`）出现即红，多余维度（如
`max_website_audit_per_month`）出现也红，缺键同样红。
失败信息会分别列出「旧短名 / 多余键 / 缺失键」。

### 6.8 新增校验 5：文档两处

| 校验项 | 覆盖 |
|---|---|
| `test_doc_tables_match_pricing_json[使用说明.md]` | 套餐表逐项与 pricing.json 比对 |
| `test_doc_tables_match_pricing_json[DEVELOPMENT_PLAN.md]` | 同上 |

比对内容：套餐名 / 价格 / 周期 / 5 项 limits；旧套餐名（个人版/团队版）
在表中出现也判为不一致。

表格解析兼容：套餐名可在任意列、价格可带周期后缀（`¥99/月` → `99`）、
表格**没有**某列时**跳过**该列比对（列缺失 ≠ 值为「定制」）。

### 6.8b 新增校验 6：派生文档列完整性（防自洽盲区）

| 校验项 | 覆盖 |
|---|---|
| `test_derived_pricing_docs_cover_all_limit_dimensions[使用说明.md]` | 展示定价表的派生文档必须覆盖 pricing.json 全部 limits 维度 |
| `test_derived_pricing_docs_cover_all_limit_dimensions[DEVELOPMENT_PLAN.md]` | 同上 |
| `test_derived_pricing_docs_cover_all_limit_dimensions[PRICING.md]` | 同上（PRICING.md 允许用独立字段对照表覆盖） |

**设计动机**：`test_doc_tables_match_pricing_json` 只比对文档表格里**存在**的列——
若某维列整体缺失（如「网站审计/月」），该测试会静默跳过那列 → 两份文档一起缺列时
测试仍绿，形成**自洽盲区**（双方都只实现到同一处）。本用例要求**所有展示定价表的
派生文档必须覆盖 pricing.json limits 的**全部** `max_*` 维度**。

**判定口径**：
- 表头列数/列名不足 → 报「定价表未覆盖 limits 维度: [...]」并列出实际表头列名
- 列够但某档数值与 pricing.json 不一致 → 报具体档位 + 期望/实际值 + 取值来源
- **识别两种合法覆盖形式**：
  1. 表格内列（表头含对应中文列名，与 `LIMIT_LABELS` 一致）
  2. 独立字段对照表（PRICING.md 的 `max_*` 字段对照表，表格本身可缺列）
- `norm_limit('-1') → None`（不限）是**合法值**，不代表「无值」；
  「无法取得文档值」只在原文确实取不到时才报。

**反向验证（已实跑）**：临时删掉使用说明.md/DEVELOPMENT_PLAN.md 表头的
「网站审计/月」列 → 该用例红（`未覆盖 limits 维度: ['网站审计/月']` +
每档「无法取得文档值」）；还原 → 全绿 ✅

### 6.9 A 层三处交叉 + 前端 + 措辞 + 支付 + 自检

| 校验项 | 覆盖 |
|---|---|
| `test_three_sources_cross_consistent_limits` | pricing.json ↔ PRICING.md ↔ `/plans` 的 5 项 limits 与价格 |
| `test_pricing_md_field_table_matches_pricing_json` | PRICING.md 的 `max_*` 字段对照表 ↔ pricing.json |
| `test_frontend_vue_has_no_hardcoded_price` | Pricing.vue 无硬编码价格字面量 |
| `test_frontend_vue_plans_match_canonical` | 静态 plans 与口径一致（已纯 API 派生时 skip，原因明确） |
| `test_no_planning_or_experiment_wording_in_features` | 权益中无「规划中/实验」 |
| `test_only_credit_card_payment_method` | 支付方式仅信用卡 |
| `test_canonical_spec_selfcheck` | 期望表自身完整性（防止期望表写错） |

---

## 7. 脚本可信度自证（防假绿）

校验脚本最大的风险是**假绿**（口径已经不一致但测试仍通过）。
因此内置两类自证用例，它们与外部文件状态无关，恒定可跑。

### 7.1 注入式变异测试（自动，随主套件执行）

| 用例 | 验证什么 |
|---|---|
| `test_mutation_detects_inconsistency`（5 参数化场景） | 改 price / name / period / limit / plan id 后，校验逻辑**必须**抛错 |
| `test_mutation_detects_limits_keyset_violation` | limits 混入旧短名与多余维度时，键集合校验**必须**抛错 |
| `test_mutation_detects_excluded_features_violation` | excluded_features 缺失 / key 不精确 / 付费 plan 非空，3 个场景**必须**全被抓到 |
| `test_mutation_detects_legacy_identifier_scanning` | 旧 plan id 语境能识别、普通业务词不误判、旧价格能抓到、模型计费字段能排除 |

若有人放宽了断言让这些用例变红，说明校验能力被削弱了 —— 这是**自证失效**的信号。

### 7.2 端到端变异验证（手工复核，已执行）

在同一进程内「注入变异 → 跑全量 → 还原」，消除并发写入的时间窗：

| 场景 | 注入内容 | 结果 |
|---|---|---|
| 基线 | 无 | `33 passed, 0 skipped`，exit=0 |
| 变异 1 | `pricing.json` pro.price `99 → 199` | **exit=1**，`[pricing.json] pro.price 不一致`；同时连带 `[使用说明.md]`、`[DEVELOPMENT_PLAN.md]` 与 pricing.json 不一致 |
| 变异 2 | `PRICING.md` 代理版 `¥299 → ¥399` | **exit=1**，`[PRICING.md] agency.price 不一致` |
| 还原 | — | 回到 `33 passed, 0 skipped`，exit=0 |

**结论：红灯 = 真实问题，绿灯 = 真的一致。**

---

## 8. 当前基线

`workspace/pricing/baseline.json`（最新）：

```
summary: {failed: 0, passed: 32, skipped: 1}
skipped: test_frontend_vue_plans_match_canonical
         （Pricing.vue 已改为纯 API 派生，无静态 plans 数组可比对）
```

唯一 skip 是**真实且有明确原因**的：前端已改为从 API 派生，
源码里不再有静态 `plans` 数组，无可比对的静态数据。

基线使用方式：每次改动后重新生成快照并 diff ——
若 `failed` 集合新增，即引入了新的口径不一致。

### 8.1 改造前后的对比

| 指标 | 改造前（初版脚本） | 当前 |
|---|---|---|
| failed | 3 | **0** |
| passed | 11 | **32** |
| skipped | 3（其中 2 项属"缺失即 skip"的缺陷） | 1（有明确原因） |
| 退出码 | 1 | **0** |

---

## 9. PM 裁决落地后如何收紧（已执行完毕：2026-10-27 PM 决策 5）

PM 决策 5 已落地，以下收紧**已全部完成**：

1. ✅ `STRICT_SEMANTICS = True`（`pricing_expectations.py`）
2. ✅ `EXPECTED_LIMITS` 期望值精确化：
   - `free.max_publish_per_month = 0`（SEMANTIC_DISABLED）
   - `agency.max_publish_per_month = -1`（SEMANTIC_UNLIMITED）
   - `free/pro.max_seats = 0`（SEMANTIC_SELF_ONLY）
3. ✅ `ENTERPRISE_PRICE_ACCEPTED` 收紧为 `{None}`（`Optional[int]`，price_display 必须含「定制」）

**只改 `pricing_expectations.py` 一处，断言逻辑不动。**

严格模式下失败信息输出「期望值 + 语义标签」：`0（禁用/不提供）` 与 `0（仅本人）`
语义不同一眼可辨。实现细节：期望值也经 `norm_limit` 归一化再比较
（`-1` 与 `null` 均表示不限，归一为同一语义），避免 `-1（期望）vs None（实际）` 误报；
`SEMANTIC_LIMITED` 的正整数不受影响。

> 若未来 PM 再裁决调整语义，仍遵循「只改此期望表」原则。

---

## 9.5 剩余失败清单与责任人（当前状态：全绿，追溯用）

> 截至 2026-10-27 第 6 轮（收尾）：`33 passed / 0 skipped / 0 failed`。
> 本表记录此前各轮扫描失败项的**最终归属与处置结果**，供后续回归与追溯。
> 若未来出现这些测试变红，先按「归属」找对应角色，勿擅自放宽断言。

| 失败项 | 归属 | 处置结果 |
|---|---|---|
| `test_api_plans_limits_keyset_exact`（5 键 vs 6 键） | QA（期望表）→ 已补第 6 维 | ✅ 已修复（`max_website_audit_per_month` 为定稿第 6 维） |
| `test_three_sources_cross_consistent_limits` | @backend + @architect | ✅ /plans 删旧短名 + PRICING.md 对照表补第 6 行 |
| `test_api_plans_matches_canonical`（enterprise.price） | @backend | ✅ price=null + price_display='定制' |
| `test_no_stale_agency_plan_name`（旧名） | @frontend | ✅ 4 处旧名清理 + planNames.ts 单一事实源；注释误报由 QA 剥离逻辑消除 |
| `test_no_legacy_plan_id_usage`（seo_quota personal/team） | @backend | ✅ PLAN_LIMITS 改新 id + 夹具改 plan="pro" + 归一化测试 |
| `test_no_legacy_price_values`（migrations 模型单价误报） | QA | ✅ `MODEL_PRICE_FIELD_NAMES` 排除模型计费键 |
| `test_pricing_service.py` 旧断言（==5 / 团队版 / sites） | @backend | ✅ test_pricing_service.py 41 passed 全绿 |
| `test_only_credit_card_payment_method`（正则） | QA | ✅ 支持单/双引号，反向验证注入微信红、还原绿 |
| 3 个 skipped（文件不存在/端点不可用） | QA | ✅ 改为 fail；剩 1 个 skip（Pricing.vue 纯 API 派生）原因明确 |

**不可放宽的红线**：以上任一项若因口径真实变化而变红，应走「期望表单点修改 + 阻塞说明」，不允许删除/放宽正确断言。

---

## 10. 接入 CI 的建议

```yaml
# 在 CI 的 pytest 步骤后追加
- name: 定价口径一致性校验
  run: |
    cd $REPO_ROOT
    python3.12 -m pytest backend/tests/test_pricing_consistency.py --tb=short -q
```

或用独立入口（输出更适合 CI 日志）：

```yaml
- name: 定价口径一致性校验
  run: |
    cd $REPO_ROOT
    python3.12 scripts/pricing_consistency_check.py --json
```

建议加到**必过**门禁（P0 定价口径不允许回归）。

---

## 11. 维护提示

**修改唯一口径时**：只改 `backend/tests/pricing_expectations.py`
（`EXPECTED_LIMITS` / `EXPECTED_PRICES` / `EXPECTED_PERIODS` 等），
其余解析与比对逻辑无需改动。

**新增校验维度时**：在 `LIMIT_FIELDS` 加字段名，并在
`pricing.json` / `PRICING.md` / `pricing_service.py` 三处同步支持该字段。

**归一化规则集中在** `norm_limit` / `norm_price` / `norm_period` / `norm_plan_price`
四个函数，遇到新的表述形式（如「不限」「不含」「30 次/月」「¥99/月」）只需在这些函数中扩展。

**豁免目录**必须登记在 `pricing_expectations.py` 的
`SCAN_EXEMPT_PATHS` / `PLAN_ID_SCAN_EXEMPT_PATHS`，并附原因 —— 不允许静默漏检。
