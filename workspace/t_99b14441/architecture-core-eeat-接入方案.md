# 架构设计文档 · CORE-EEAT（content-quality-auditor v20.2.0）接入方案

> **任务**: CORE-EEAT-01 · 接入方案设计（vendoring + core_eeat 字段契约 + 配额方案）
> **任务 ID**: `t_99b14441`
> **作者**: architect（墨轩）
> **日期**: 2026-11-12（Asia/Shanghai）
> **交付形态**: 方案设计文档（非实现）。后端任务 `t_6fee22e1` 照此实现，前端照此取字段。
> **基线**: 本仓库 develop tip = `1e94c2ce4c4cfa6274cda2534564e8e45f8560a1`（2026-11-12 复核：`origin/develop`（Gitee）、`github/develop`、本地 `develop` 三端一致，未前移）。

---

## 0. 文档地图

| 章节 | 内容 | 对应验收 |
|------|------|---------|
| §1 | 背景与口径来源 | — |
| §2 | 系统架构图（接入形态总览） | — |
| §3 | 上游实体核实清单（已实测） | — |
| §4 | Vendoring 布局与运行时定位 | 验收 1 |
| §5 | Runtime 契约与 NOT_SCORED 降级语义 | 验收 2 |
| §6 | `core_eeat` 字段契约（含 JSON Schema 与错误码） | 验收 3 |
| §7 | `overall_passed` 纳入规则与送审否决 | 验收 4 |
| §8 | 独立配额方案（`core_eeat_audit`） | 验收 5 |
| §9 | 80 项观察的产出方式（证据契约） | 验收 6 |
| §10 | 既有接口改动点清单（开发指引） | — |
| §11 | 边界（不做清单） | 验收 7 |
| §12 | API 与文案口径 | 验收 8 |
| §13 | ADR 记录 | — |
| §14 | 技术风险与应对 | — |
| §15 | 待确认 / 未核实事项 | — |

---

## 1. 背景与目标

### 1.1 口径来源（唯一事实源）

- **林辰交接卡**（`~/.hermes/shared/handoff/from-linchen/content-quality-auditor-20261112.md`，2026-11-12 14:12）：用户 2026-11-12 14:09 确认「按这个口径交给林辰写卡给凌霄」，产品口径由江予 2026-11-12 评估给出。本任务按此执行。
- **产品口径要点**（林辰卡 §用户口径 + §门禁口径）：
  1. 只接 Aaron Marketing Skills（Apache-2.0，**v20.2.0**）里的 `content-quality-auditor`，作为写/发前的 80 项 CORE-EEAT 发布门禁。
  2. 合入目标 **develop**，**不要合 main**、不改生产、不建/推 release。
  3. 现有 `GEOQualityGateService` 四类确定性门禁（`fact_consistency`/`source_coverage`/`prohibited_claim`/`geo_structure`）**不要改写、不要替换**。
  4. 现有 `/geo/eeat` + `EEATAnalyzer`（启发式四维、阈值 60）**不要替换**，只做并存的发布门禁。
  5. 实现上 **vendoring 并钉死**（runbook、scoring-semantics、core-eeat-benchmark、`rubric-score.py`，保留 NOTICE），**不用 `npx skills add`、不装 120 个技能**。
  6. 缺 runtime / 缺 scorer 时 `NOT_SCORED`、无门禁结论，**禁止编造分数**；运行时不得拉可变 `main`。
  7. 额度：**独立配额或新 feature**，禁止默默消耗 `eeat_analyze`；失败按既有规则退配额；要有配额测试（含失败退配额）。

### 1.2 本方案目标

为后端实现（`t_6fee22e1`）提供**可直接照做的契约**：
vendoring 落点、runtime/scorer 可用性判定（`NOT_SCORED` 语义）、`core_eeat` 字段契约、`overall_passed` 与送审否决判定表、独立配额 feature 方案、80 项观察证据契约、API 与文案口径。

---

## 2. 系统架构图

```mermaid
flowchart LR
    subgraph Frontend["前端 (Vue 3)"]
        AW["AssetWorkspace.vue<br/>质量门列 + CORE-EEAT 徽标"]
        RD["审核对话框<br/>展示 fix_items / veto_items_failed"]
    end

    subgraph Backend["后端 (FastAPI + SQLAlchemy)"]
        API["POST /assets/{id}/versions/{vid}/core-eeat-audit<br/>(新 · 独立配额 core_eeat_audit)"]
        SUB["POST /assets/{id}/review-submissions<br/>(改 · 送审否决)"]
        SRV["CoreEeaTAuditService<br/>(新)"]
        SC["rubric-score.py<br/>(vendored, 子进程调用)"]
        VENDOR["backend/vendor/aaron-marketing-skills-v20.2.0/"]
        QG["GEOQualityGateService.evaluate()<br/>(不动 · 原四门)"]
        REV["GEOAssetReviewService<br/>submit_for_review (改)"]
        QE["QuotaEngine<br/>core_eeat_audit (新增)"]
    end

    subgraph Data["数据"]
        VR["GEOAssetVersion.quality_report<br/>+ gates(原四门) + core_eeat(新)"]
    end

    AW --> API
    AW --> SUB
    API --> SRV
    SRV --> SC
    SRV --> QE
    SC --> VENDOR
    QG -. 生成 worker 路径(不动) .-> VR
    SRV --> VR
    SUB --> REV --> VR
    RD --> VR
```

**接入形态总览**：

- **原四门路径不动**：`geo_generation_worker.py:110-115` 继续只调 `GEOQualityGateService.evaluate()`（四门确定性规则），`overall_passed` 初值由其决定。
- **CORE-EEAT 独立路径**：新增审计 API + `CoreEeaTAuditService`，结果作为**独立字段 `core_eeat`** 写入 `version.quality_report`（不覆盖 `gates`）。
- **送审关口**：`submit_for_review` 读取 `quality_report`，按 §7 判定表决定放行/否决。
- **发布路径不动**：`publish_asset` / `can_publish` 只认 `approval_status == "approved"`（人工审批产物），CORE-EEAT 不进入自动批准/发布。

---

## 3. 上游实体核实清单（已实测）

### 3.1 下载与完整性

- 下载来源固定为 **tag `v20.2.0`**（codeload tarball）：`https://codeload.github.com/aaron-he-zhu/aaron-marketing-skills/tar.gz/refs/tags/v20.2.0`
- 实测（2026-11-12 15:0x）：tarball 大小 **3,022,373 字节**（与编排方此前实测一致），sha256 = `d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`
- `git clone` 在本机不可用（连不上 github.com:443）——**下载通道只走 codeload tarball**。
- 解压目录：`aaron-marketing-skills-20.2.0/`

### 3.2 本任务所需上游文件（v20.2.0 已核实存在；sha256 供后端任务落盘比对）

| 上游路径 | 说明 | sha256 |
|---------|------|--------|
| `LICENSE` | Apache-2.0 全文（Appendix 含 `Copyright 2024 Aaron He Zhu`） | `664cd12e1c315650bf14cb1385359d13d4724ac03940ac10918390ef78e4f5e7` |
| `seo-geo/tune/content-quality-auditor/SKILL.md` | 技能契约（193 行，version/license/compat 声明） | `24d7edeaf3692404b19e3b87d9605a2f9281e9ebe2145591fc4c99e0974de08c` |
| `references/auditor-runbook.md` | 审计 runbook（285 行，含 Status-is-not-Verdict 表） | `2fddd2dd19dd4b95676715bec812c8e3866bac9e3399b204977b37c017cf70c4` |
| `references/scoring-semantics.md` | 计分语义（117 行，item states / 100% coverage / veto / fail-closed） | `c4e3eb8c5dc6d3e5dd2d30594a85b2610df2addce829e305c365ce9311b6b59b` |
| `references/core-eeat-benchmark.md` | CORE-EEAT 80 项基准（801 行，全套项定义） | `70177b0f097301ea8451cec228f10b0f8b66e49027c33631c185ec39d8771a96` |
| `references/framework-catalog.json` | 可执行目录（1234 行，catalog_version=20.2.0） | `931ac8f66f96d211ec704713f88f5a98d15250659e83c9fffc6c71987d37ba68` |
| `references/framework-catalog.schema.json` | catalog 校验 schema（可选 vendor，供测试/自检） | `84d45e42a62b365f5e97c7a19740a66a5e6d09b10d89feec01029e6f3b72ec13` |
| `references/audit-run.schema.json` | run 输入结构 schema（63 行） | `2e1ba86c930a6d1a6385fed60a9351c9811cf2610b50af374e7691b6412ae5ba` |
| `scripts/rubric-score.py` | 确定性计分器（804 行，子命令 `score`/`check-catalog`，`--catalog` 可指定） | `c328acfa495c432d2b7f70ade64804ac5b8227ca39be9e69c4e1db3d1d745915` |

**上游 v20.2.0 无 NOTICE 文件**（已 find 核实）⇒ vendoring 时必须按 Apache-2.0 §4(d) 补写本地 `NOTICE`（§4.2）。

### 3.3 上游契约关键事实（已逐行核实）

**3.3.1 `rubric-score.py`（已实际执行验证）**

- 用法：`python3 scripts/rubric-score.py score <run.json>`；`check-catalog` 校验目录（实测输出 `framework catalog valid: 8 frameworks`，exit 0）。
- `ROOT = dirname(dirname(abspath(__file__)))`（L20）⇒ **`rubric-score.py` 与 `references/` 必须保持在同一根目录下的 `scripts/` 与 `references/` 相对布局**，否则 `DEFAULT_CATALOG`（L21 `ROOT/references/framework-catalog.json`）失效。**vendoring 不得平铺打散**。
- 输出（`score_run` L720-776）核心字段：`schema_version="3.0"`、`catalog_version`、`advisory=true`、`external_validity="advisory-until-outcome-calibrated"`、`score_state=SCORED|NOT_SCORED`、`evidence_coverage`、`dimension_coverage`、`score_interval`、`score_confidence`、`veto_items_failed`、`veto_count`、`flags`、`cap_applied`、`gaps`，完整时另有 `raw_overall_score` / `final_overall_score` / `dimension_scores`。
- 判定逻辑（L741-776）：
  - **覆盖不完整**（有 applicable unknown / na 不满足 / 覆盖率 < 100）→ `score_state: NOT_SCORED`，`status` 与 `verdict`：veto≥2 → `DONE`/`BLOCK`；否则 `NEEDS_INPUT`/`UNDECIDED`；**无 raw/final score**。
  - **覆盖完整**（SCORED）：
    - veto≥2 → `DONE`/`BLOCK`，**无 final**（cap_applied 保持 false）
    - veto==1 → `DONE_WITH_CONCERNS`/`FIX`，`cap_applied=true`，`final_overall_score = min(raw, 59)`
    - veto==0 → 无 fail 且 raw≥75 → `DONE`/`SHIP`，final=raw；否则 `DONE_WITH_CONCERNS`/`FIX`，final=raw
    - `SHIP` + `score_confidence=low` → 追加 `confidence_caveat`
- **实测**（构造 80 项全 pass 的 product-review run）：输出 `SCORED`/`DONE`/`SHIP`、raw=final=100、coverage=100、confidence=high ✓（输出落盘 `/tmp/core-eeat-test-output.json`，临时验证用，不 commit）。

**3.3.2 `audit-run.schema.json`（run 输入契约）**

```json
{
  "required": ["framework", "profile", "target", "observed_at", "context", "items"],
  "properties": {
    "framework": {"type": "string"},
    "profile": {"type": "string"},
    "target": {"type": "string", "minLength": 1},
    "observed_at": {"type": "string", "format": "date"},
    "context": {"type": "object"},
    "items": {
      "type": "array", "maxItems": 80,
      "items": {
        "required": ["id", "state"],
        "properties": {
          "id": {"type": "string"},
          "state": {"enum": ["pass", "partial", "fail", "unknown", "na"]},
          "reason": {"type": "string"},
          "evidence": {
            "required": ["type", "source", "observed_at", "confidence"],
            "properties": {
              "type": {"enum": ["measured", "user-provided", "calculated", "estimated", "proxy"]},
              "source": {"type": "string", "minLength": 1},
              "observed_at": {"type": "string", "format": "date"},
              "confidence": {"enum": ["high", "medium", "low"]}
            }
          }
        }
      }
    }
  }
}
```

**3.3.3 `scoring-semantics.md` 关键语义**

- Item states：`pass`=10 分 / `partial`=5 / `fail`=0（证据必需）；`unknown`=适用但未观察到（无分，需 gap 理由）；`na`=仅 catalog 声明 conditional 且条件不满足时可用（排除出分母，需理由）。**省略项一律视为 `unknown`，绝不视为 `partial`/`fail`；缺失项不得重新分配权重（无 renormalization）**。
- 证据类型 `measured`/`user-provided`/`calculated`/`estimated`/`proxy`；置信度 `high`/`medium`/`low`；**证据 dated after 观察日无效**。
- **100% applicable coverage 才出可比总分**；不完整 run 返回维度覆盖率、best/worst 区间、gaps、`NOT_SCORED`、正常 `UNDECIDED`。
- 分数 bands：Excellent 90–100 / **Good 75–89** / Medium 60–74 / Low 40–59 / Poor 0–39（labels，非结果概率）。
- **staus 与 verdict 正交**：`status` 是执行状态，`verdict` 是门禁决定。
- **fail-closed**（§7）：`AARON_SKILLS_ROOT` 解析后若缺 `scripts/rubric-score.py` 或 `references/framework-catalog.json` → `NOT_SCORED` without verdict or persistent artifact；**不手工算分、不猜缺失策略**。

**3.3.4 `framework-catalog.json`（CORE-EEAT 条目，L71-347）**

- `catalog_version: "20.2.0"`；semantics：`required_coverage=100`、`veto_ceiling=59`、`multi_veto={minimum:2, verdict:"BLOCK", emit_final_score:false}`、`rounding="floor"`、bands Good 75–89。
- CORE-EEAT：8 维度（C/O/R/E/Exp/Ept/A/T）× 10 项（`item_count=10, id_width=2`）= **80 项**。
- 9 个 profile（权重不同）：`product-review` / `how-to-guide` / `comparison` / `landing-page` / `blog-post` / `faq-page` / `alternative` / `best-of` / `testimonial`。
- item_policies：条件适用项（na 合法）含 O03/O05/O10/E01-E05/E10/Exp01/02/04/05/07/09/A07/T04/T08；其中 **T04 标 `veto:true`**。
- `veto_items: ["T04", "C01", "R10"]`：
  - **CORE-EEAT-C01**：材料性标题/承诺与内容不符（Intent Alignment）
  - **CORE-EEAT-R10**：材料性内部事实矛盾（孤立坏链 → 可修复发现，不触发否决）
  - **CORE-EEAT-T04**：存在材料性关联/付费位/联盟关系而必要披露缺失或实质性隐蔽（无关联 → N/A，不是 Partial）

**3.3.5 `auditor-runbook.md`「Status Is Not Verdict」表（L105-116）**

| 情形 | status | verdict | score_state |
|------|--------|---------|-------------|
| 审计完成且可发 | `DONE` | `SHIP` | `SCORED` |
| 审计完成需修复 | `DONE_WITH_CONCERNS` | `FIX` | `SCORED` |
| 审计完成 2+ 否决 | `DONE` | `BLOCK` | `SCORED`, 无 final |
| 2+ 否决已定门禁、其余项仍 Unknown | `DONE` | `BLOCK` | `NOT_SCORED`, 无 raw/final |
| 采集完成但适用证据缺失 | `NEEDS_INPUT` | `UNDECIDED` | `NOT_SCORED` |
| 执行本身被技术/安全阻断 | `BLOCKED` | `UNDECIDED` | `NOT_SCORED` |

**结论**：`status: BLOCKED` 绝不表示「业务门禁说不」；`status: DONE` 不隐含 SHIP。

**3.3.6 `core-eeat-benchmark.md`**

- 80 项完整清单（C01–C10 / O01–O10 / R01–R10 / E01–E10 = CORE 40 项；Exp01–Exp10 / Ept01–Ept10 / A01–A10 / T01–T10 = EEAT 40 项）。
- 否决项定义：C01（L57）/ R10（L86）/ T04（L135，conditional veto）。
- 计分：Pass 10 / Partial 5 / Fail 0；维度分 = 适用项均值 × 10；GEO diagnostic=(C+O+R+E)/4、SEO diagnostic=(Exp+Ept+A+T)/4 仅当对应四维度完整时作为诊断展示（**不参与总分**）。

---

## 4. Vendoring 布局与运行时定位

### 4.1 落点（决策）

**建议落点：`backend/vendor/aaron-marketing-skills-v20.2.0/`**（仓库内钉死副本；`backend/` 下，随后端应用打包部署）。

理由：
- scorer 是 Python 脚本，由后端进程子进程调用，放 `backend/` 下与后端代码同生命周期、同打包边界。
- 版本号进目录名（`-v20.2.0`），未来升版可并排共存、原子替换。
- 不采用仓库根 `third_party/`（与后端部署形态脱节）。

> ⚠️ 本方案是「建议」vendoring 位于 `backend/vendor/`；若后端任务出于部署/打包原因需要移到仓库根，必须保持 §4.4 的「根定位规则」一致性（`rubric-score.py` 与 `references/` 的相对布局与 `dirname` 锚定），并在实现报告说明。

### 4.2 目录结构与文件清单

```
backend/vendor/aaron-marketing-skills-v20.2.0/
├── LICENSE                          # 上游 Apache-2.0 全文（逐字保留）
├── NOTICE                           # 本地补写（Apache-2.0 §4(d)，见下）
├── README.vendored.md               # 本地说明（来源/tag/许可证/vendoring 日期/升级流程/改动记录）
├── MANIFEST.sha256                  # 本地生成：上游文件 sha256 清单（§3.2 表），启动自检/审计用
├── references/
│   ├── auditor-runbook.md           # 上游逐字
│   ├── scoring-semantics.md         # 上游逐字
│   ├── core-eeat-benchmark.md       # 上游逐字
│   ├── framework-catalog.json       # 上游逐字
│   ├── framework-catalog.schema.json# 上游逐字（可选，供测试/自检）
│   └── audit-run.schema.json        # 上游逐字
├── scripts/
│   └── rubric-score.py              # 上游逐字（执行入口）
└── seo-geo/tune/content-quality-auditor/
    └── SKILL.md                     # 上游逐字（口径锚点文档；本系统不把 SKILL.md 当运行入口）
```

- **上游文件逐字未改**（sha256 与 §3.2 表一致；改动任何上游文件必须在 `README.vendored.md` + `NOTICE` 逐项列出改动理由，本方案默认**零改动**）。
- **不 vendor**：其余 119 个技能、其余 references/scripts（`validate-audit-artifact.py` 等仅与 memory/audits 工件持久化相关，本产品不落这类工件，不必要）。
- `README.vendored.md` 必含：上游 repo、钉死 tag `v20.2.0`、许可证 Apache-2.0、vendoring 日期、从哪个 tarball URL 下载、sha256、升级流程（人工下载新 tag tarball → 替换目录 → 更新 MANIFEST/NOTICE → 跑 `check-catalog` + 复现三类结果 + 全量测试）。
- `NOTICE`（本地新增，Apache-2.0 §4(d) 要求）示例内容：
  ```text
  Aaron Marketing Skills (content-quality-auditor subset)
  Copyright 2024 Aaron He Zhu
  Homepage: https://github.com/aaron-he-zhu/aaron-marketing-skills
  Licensed under the Apache License, Version 2.0 (the "License").
  This distribution vendors an unmodified subset of the upstream repository
  pinned at tag v20.2.0 (downloaded from
  https://codeload.github.com/aaron-he-zhu/aaron-marketing-skills/tar.gz/refs/tags/v20.2.0).
  Vendoring date: 2026-11-12. Local modifications: none (see README.vendored.md).
  ```

### 4.3 MANIFEST.sha256（可选但建议）

后端实现时生成 `MANIFEST.sha256`（`sha256sum` 风格，`<hash>  <相对路径>`），内容对应 §3.2 表。启动自检或单测可读取比对，防误改/防误删。

### 4.4 运行时定位规则（钉死，禁止拉 main）

- **禁止**任何运行时 `git clone` / `git fetch` / 拉取 `main` / `npx skills add` / 可变远端引用。代码中不得出现 `main` 分支引用（后端任务验收要求 grep 自证落盘）。
- 定位方式（二选一，建议 A）：
  - **A（配置锚定）**：新增配置项 `CORE_EEAT_VENDOR_ROOT`（env 可覆盖）。默认值 = `backend/vendor/aaron-marketing-skills-v20.2.0`（计算方式：以 `backend/services/` 下服务文件为锚，`Path(__file__).resolve().parents[1] / "vendor" / "aaron-marketing-skills-v20.2.0"`，或复用后端项目根解析——参考 `quota_engine.py` 的 `_project_root` 先例）。
  - B（绝对路径校验）：若后端打包形态导致相对路径漂移，允许环境变量显式指定，但必须校验 `LICENSE` + `scripts/rubric-score.py` + `references/framework-catalog.json` 存在，否则视为 runtime 不可用。
- **启动可用性探测**（`CoreEeaTAuditService` 构造或首次调用时）：
  1. `VENDOR_ROOT` 目录存在；
  2. 以下文件存在：`scripts/rubric-score.py`、`references/framework-catalog.json`、`references/audit-run.schema.json`、`LICENSE`、`seo-geo/tune/content-quality-auditor/SKILL.md`（前两者为 runbook §7 fail-closed 的最低要求，其余为完整性）；可选：`python3 scripts/rubric-score.py check-catalog` 通过；
  3. 失败 ⇒ runtime 不可用 ⇒ 进入 §5 的 `NOT_SCORED`/`BLOCKED` 降级路径，**绝不 crash 主服务、绝不返回编造分数**。
- scorer 执行：`python3 {VENDOR_ROOT}/scripts/rubric-score.py score <run.json>` **子进程**调用（隔离、超时约束，见 §5.3）。**不做** `import rubric_score` 的进程内调用（避免耦合上游内部函数签名；上游本身就是 CLI 契约）。

---

## 5. Runtime 契约与 NOT_SCORED 降级语义

### 5.1 分数来源的唯一性（禁止编造的代码路径约束）

- **本系统唯一分数来源 = `rubric-score.py` 子进程 stdout 的 JSON 输出**（`raw_overall_score` / `final_overall_score`）。
- 代码路径约束（后端实现必须遵守，测试固化）：
  1. 服务内**不允许**出现任何「启发式默认分」「兜底分数常量」（如 `score = 60`、`default_score`、`final_score = min(...) if X else 60` 之类）；
  2. `score_state` 从 scorer 输出的 `score_state` **原样透传**，不得由本系统自行推导为 SCORED；
  3. `raw_score`/`final_score` 只允许从 scorer 输出的同名键读取；**scorer 未输出该键时，本系统结果中也不得出现该键**（缺省即缺省，不填 0/null）；
  4. 自测：把 scorer 路径改坏（改 PATH、删文件、喂畸形输出），断言输出**只有** `score_state=NOT_SCORED` 且无任何分数键——验收标准 B 的「自证」。
- **模型判定的角色边界**：LLM（模型）只负责**产出 80 项观察（item states + 证据）**，**不产出总分**；总分只能由 scorer 计算（见 §9）。装配 run 的代码不触碰任何汇总/加权逻辑。

### 5.2 NOT_SCORED 的两种来源与对外一致性

| # | 触发场景 | 本系统 `core_eeat` 输出 | 配额 | 落库 |
|---|---------|------------------------|------|------|
| 1 | scorer 正常执行，但 run 覆盖不完整（存在 applicable unknown / na 不满足）<br/>且 veto<2 | `score_state=NOT_SCORED`<br/>`status=NEEDS_INPUT`<br/>`verdict=UNDECIDED`<br/>无 raw/final | **扣**（服务已成功提供审计结论：未出分是有信息量的结果） | 写 |
| 2 | scorer 正常执行，veto≥2 且其余项仍 unknown | `score_state=NOT_SCORED`<br/>`status=DONE`<br/>`verdict=BLOCK`<br/>无 raw/final（门禁已定） | 扣 | 写 |
| 3 | **runtime/scorer 不可用**（vendor 缺文件 / `check-catalog` 失败 / `python3` 缺失 / 子进程超时 / 非零退出 / 输出非 JSON） | `score_state=NOT_SCORED`<br/>`status=BLOCKED`（本系统本地扩展，runbook 表 L114 语义）<br/>`verdict=UNDECIDED`<br/>无 raw/final；`error`/`runtime_error` 描述 | **不扣**（未成功提供服务） | 写 |
| 4 | 内容/证据不足导致模型无法判定适用项（等同 #1 判定层） | 同 #1 | 扣 | 写 |

> 注意 #3 与 #1 的差别：**#1 是「审计完成但证据不足」，#3 是「审计根本没执行」**。二者对前端都显示「未出分」，但 #3 附带 `runtime_error` 且不计配额。#1 的用户路径是「补齐证据重跑」；#3 的用户路径是「系统暂不可用，稍后重试」。

### 5.3 子进程调用契约

- 命令：`python3 {VENDOR_ROOT}/scripts/rubric-score.py score <run 临时文件>`（run 写入临时目录，遵循既有时效清理策略，如 `TMPDIR`）。
- 超时：建议 **30s**（scorer 为确定性纯计算，毫秒级；超时余量给足）。超时 → 按 #3 处理（NOT_SCORED/BLOCKED）。
- 返回码/输出契约：
  - exit 0 + 合法 JSON → 正常解析使用；
  - exit ≠ 0 或输出非 JSON → 按 #3 处理，`runtime_error` 记录 stderr 摘要（不落敏感信息）。
- run 输入与 scorer 输出应一并保留于 `core_eeat`（§6），满足上游「Preserve the typed input and scorer output for reproducibility」。

---

## 6. `core_eeat` 字段契约

### 6.1 字段定义

`core_eeat` 是 `version.quality_report` 下的**独立对象字段**，与 `gates`（原四门）平级，**不覆盖、不合并、不改写 `gates`**。gates/overall_passed/status/error_code 原语义保留（§7 会定义 overall_passed 的联动规则）。

| 字段 | 类型 | 必填 | 取值 / 说明 |
|------|------|------|------------|
| `verdict` | string | ✅ | `SHIP` / `FIX` / `BLOCK` / `UNDECIDED`（门禁决定；由 scorer 输出映射，#3 时为 UNDECIDED） |
| `status` | string | ✅ | `DONE` / `DONE_WITH_CONCERNS` / `NEEDS_INPUT` / `BLOCKED`（执行状态；`BLOCKED` 仅 #3 场景） |
| `score_state` | string | ✅ | `SCORED` / `NOT_SCORED` |
| `raw_score` | number | 条件 | **scorer 输出 `raw_overall_score` 时**出现；否则**该键缺省**（不填 0、不填 null） |
| `final_score` | number | 条件 | **scorer 输出 `final_overall_score` 时**出现；否则缺省。BLOCK 无 final；NOT_SCORED 无 raw/final |
| `cap_applied` | bool | 条件 | 一票否决封顶 `min(raw,59)` 应用时 `true`；无否决/两票时为 `false`（与 scorer 一致） |
| `veto_items_failed` | array | ✅ | 否决项 ID 列表，**元素限定** `CORE-EEAT-C01` / `CORE-EEAT-R10` / `CORE-EEAT-T04`；无则 `[]` |
| `veto_count` | int | ✅ | `len(veto_items_failed)` |
| `fix_items` | array | ✅ | **本系统派生字段**（非上游 scorer 字段）：`run.items` 中 `state ∈ {fail, partial}` 的项（含否决项），元素 `{id, state, reason, source?}`，供审核页展示修复项 |
| `coverage` | number | ✅ | `evidence_coverage`（0–100） |
| `score_confidence` | string | ✅ | `high` / `medium` / `low` / `not_scored` |
| `score_interval` | array | 条件 | `[lower, upper]`（0–100），NOT_SCORED 时给出（best/worst 区间） |
| `dimension_coverage` | object | 可选 | 8 维度覆盖率 `{C:…, O:…, …}` |
| `dimension_scores` | object | 可选 | 完整时 `{C:…,…}`（诊断展示，非总分） |
| `gaps` | array | 条件 | unknown/na 项 `{id, reason}` 列表（scorer 输出重名键；na 需说明理由） |
| `profile` | string | ✅ | 使用的 profile（`product-review` 等 9 选 1） |
| `content_type` | string | ✅ | 声明的内容类型 |
| `market` | string | ✅ | 声明市场/司法辖区 |
| `target` | string | ✅ | 审计目标（资产标题/版本标识） |
| `observed_at` | string | ✅ | 证据冻结日期（ISO date） |
| `run` | object | ✅ | 输入 run JSON（符合 audit-run.schema.json；含 80 项与证据） |
| `scorer_output` | object | ✅ | rubric-score.py 原样输出（可复现性；#3 时缺省并给 `runtime_error`） |
| `skip_confirmations` | array | 条件 | 用户确认跳过 unknown 项的留痕 `[{item_id, reason, confirmed_by, confirmed_at}]`（§7.3） |
| `confidence_caveat` | string | 条件 | SHIP + low confidence 时的守则文本 |
| `runtime_error` | string | 条件 | 仅 #3 场景：错误摘要 |
| `upstream_version` | string | ✅ | **固定 `"20.2.0"`** |
| `license` | string | ✅ | **固定 `"Apache-2.0"`** |
| `catalog_version` | string | ✅ | **固定 `"20.2.0"`** |
| `schema_version` | string | ✅ | **固定 `"3.0"`**（上游 scorer 输出） |

### 6.2 JSON Schema 片段（可直接抄进代码）

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "quality_report.core_eeat",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "verdict", "status", "score_state", "veto_items_failed", "veto_count",
    "fix_items", "coverage", "score_confidence",
    "profile", "content_type", "market", "target", "observed_at",
    "run", "scorer_output",
    "upstream_version", "license", "catalog_version", "schema_version"
  ],
  "properties": {
    "verdict": { "enum": ["SHIP", "FIX", "BLOCK", "UNDECIDED"] },
    "status": { "enum": ["DONE", "DONE_WITH_CONCERNS", "NEEDS_INPUT", "BLOCKED"] },
    "score_state": { "enum": ["SCORED", "NOT_SCORED"] },
    "raw_score": { "type": "number", "description": "仅 SCORED 且 scorer 输出 raw_overall_score 时出现；缺省=未出分，禁止 0 冒充" },
    "final_score": { "type": "number", "description": "仅 SCORED 且 scorer 输出 final_overall_score 时出现；BLOCK/NOT_SCORED 不出现" },
    "cap_applied": { "type": "boolean" },
    "veto_items_failed": {
      "type": "array",
      "items": { "enum": ["CORE-EEAT-C01", "CORE-EEAT-R10", "CORE-EEAT-T04"] }
    },
    "veto_count": { "type": "integer", "minimum": 0 },
    "fix_items": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "state", "reason"],
        "properties": {
          "id": { "type": "string" },
          "state": { "enum": ["fail", "partial"] },
          "reason": { "type": "string" },
          "source": { "type": "string" }
        }
      }
    },
    "coverage": { "type": "number", "minimum": 0, "maximum": 100 },
    "score_confidence": { "enum": ["high", "medium", "low", "not_scored"] },
    "score_interval": {
      "type": "array", "minItems": 2, "maxItems": 2, "items": { "type": "number" }
    },
    "dimension_coverage": { "type": "object" },
    "dimension_scores": { "type": "object" },
    "gaps": {
      "type": "array",
      "items": { "type": "object", "required": ["id", "reason"], "properties": { "id": {"type":"string"}, "reason": {"type":"string"} } }
    },
    "profile": { "type": "string" },
    "content_type": { "type": "string" },
    "market": { "type": "string" },
    "target": { "type": "string", "minLength": 1 },
    "observed_at": { "type": "string", "format": "date" },
    "run": { "type": "object", "description": "符合 references/audit-run.schema.json" },
    "scorer_output": { "type": "object" },
    "skip_confirmations": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["item_id", "reason", "confirmed_by", "confirmed_at"],
        "properties": {
          "item_id": { "type": "string" },
          "reason": { "type": "string" },
          "confirmed_by": { "type": "integer" },
          "confirmed_at": { "type": "string", "format": "date-time" }
        }
      }
    },
    "confidence_caveat": { "type": "string" },
    "runtime_error": { "type": "string" },
    "upstream_version": { "const": "20.2.0" },
    "license": { "const": "Apache-2.0" },
    "catalog_version": { "const": "20.2.0" },
    "schema_version": { "const": "3.0" }
  }
}
```

### 6.3 错误码清单（新增到 `GEOErrorCode`，`backend/schemas/geo_trusted.py:23-56` 附近）

| 错误码 | 场景 | HTTP |
|--------|------|------|
| `GEO_CORE_EEAT_BLOCKED` | `core_eeat.verdict == "BLOCK"`（≥2 否决）⇒ 送审被拒 | 409（沿现有 `AssetReviewError` 映射，非 `GEO_NOT_FOUND` → 409） |
| `GEO_CORE_EEAT_UNDECIDED` | （可选/防御性）`core_eeat` 存在但 `UNDECIDED` 且用户请求「当作已通过」类动作（本方案默认不拦截送审 ⇒ 正常路径不应出现） | 409 |
| `GEO_CORE_EEAT_RUNTIME_UNAVAILABLE` | 审计 API 在 runtime 不可用（#3）时随 200+`core_eeat`（NOT_SCORED/BLOCKED）落库返回；或作为错误提示码 | — |

> 现有 `GEOErrorCode` 已含 `QUALITY_GATE_FAILED`/`UNSUPPORTED_FACT`，**不更改**其语义。`GEO_CORE_EEAT_BLOCKED` 为新码，需在 `geo_trusted.py` 补充。

---

## 7. `overall_passed` 纳入规则与送审否决

### 7.1 判定表（后端实现的唯一判定口径）

设 `report = version.quality_report or {}`，`core = report.get("core_eeat") or {}`。

| CORE-EEAT verdict | 原四门（gates） | `overall_passed` 最终值 | `error_code` | 送审（submit_for_review） |
|-------------------|----------------|------------------------|--------------|--------------------------|
| 无 core_eeat（未审计） | 全过 | `true`（维持现状） | 无 | **放行**（现状兼容） |
| 无 core_eeat（未审计） | 任一失败 | `false`（维持现状） | 沿用现有（`GEO_UNSUPPORTED_FACT`/`GEO_QUALITY_GATE_FAILED`） | **拒绝**（现有逻辑） |
| `SHIP` | 全过 | `true` | 无 | 放行（人审仍必需） |
| `SHIP` | 任一失败 | `false` | 沿用现有 | **拒绝**——CORE-EEAT=SHIP 也不得放行四门失败（验收 4） |
| `FIX` | 全过 | `true`（**不因此 false**） | 无 | **放行**（审核页展示 fix_items；人审不可省，不得自动批准/发布） |
| `FIX` | 任一失败 | `false` | 沿用现有 | 拒绝（四门硬门禁优先） |
| `BLOCK` | 任意 | `false` | **`GEO_CORE_EEAT_BLOCKED`** | **拒绝**，优先于四门检查 |
| `UNDECIDED`（含 NOT_SCORED 两种来源） | 全过 | `true`（**不算失败、不置 false**） | 无 | **放行**（见 §7.3 细化），但**前端必须展示「未出分/未知项」**，且**不得当 SHIP 处理** |
| `UNDECIDED` | 任一失败 | `false` | 沿用现有 | 拒绝（四门硬门禁优先） |

**关键语义（代码注释 + 测试必须固化）**：
1. 原四门失败 = 绝对否决，任何 CORE-EEAT 结论（含 SHIP）都不能放行；
2. `BLOCK` = 绝对否决，且 `error_code=GEO_CORE_EEAT_BLOCKED`（无论四门如何）；
3. `FIX` **不**置 `overall_passed=false`——允许送审，但「不得自动批准/发布」由现状保证（`review_version` approve 永远人工触发；`publish_asset` 只认 `approved`）；
4. `UNDECIDED`/`NOT_SCORED` **不算失败**（不置 false），**不得当 SHIP**（前端不渲染通过态、后端不产生任何「CORE-EEAT 通过」断言、审计 API 不返回分数）。

### 7.2 实现位置建议

1. **审计落库时联动**（主路径）：`CoreEeaTAuditService` 写回 `quality_report` 时调用统一归一函数 `_apply_core_eeat_to_report(report)`：
   - 若 `core.verdict == "BLOCK"` ⇒ `report["overall_passed"]=False`、`report["status"]="quality_failed"`、`report["error_code"]="GEO_CORE_EEAT_BLOCKED"`；
   - 否则 **overall_passed/status/error_code 保持四门评估结果**（FIX/UNDECIDED 不改）。
2. **送审兜底**（`submit_for_review`，`geo_asset_review_service.py:33`）：在现有 40-43 行**之前**加显式检查：
   ```python
   core = report.get("core_eeat") or {}
   if core.get("verdict") == "BLOCK":
       raise AssetReviewError("CORE-EEAT 存在 2 个及以上否决项，禁止提交审核",
                              error_code="GEO_CORE_EEAT_BLOCKED")
   # 原有：if report.get("overall_passed") is not True: ... (40-43 行保持不变)
   ```
   （示意伪代码，实现细节由后端任务落；核心是 BLOCK 显式优先、四门逻辑零改动。）
3. **`GEOQualityGateService.evaluate()` 不改**：原四门、`overall_passed` 初值、`status=quality_failed` 写回均不动（边界 §11）。`overall_passed` 的 CORE-EEAT 联动只发生在审计落库与送审两级。

### 7.3 `UNDECIDED` 对送审的实际影响口径（验收 4 明确要求「写清」）

- **对 `overall_passed`**：不影响（不算失败，不置 false）。
- **对送审**：**默认放行**（与未审计一致，维持既有流程兼容；强制 CORE-EEAT 是产品开关，不在本方案默认范围，见 §15 待确认）。
- **但不得当 SHIP** 的落地：
  1. 前端 `AssetWorkspace.vue` 质量门列/徽标**不得**在 `UNDECIDED`/`NOT_SCORED` 时渲染「通过/成功」样式；渲染「未出分/需人工检视」；
  2. 后端**不存在**任何把 `UNDECIDED`/`NOT_SCORED` 视为门禁通过的布尔逻辑（grep 自证）；
  3. `approve` 永远只由人工 `review_version` 触发（现状已天然满足「不得自动批准/发布」）。
- **「补齐证据，或用户明确确认跳过未知项并留痕后，才能再跑」**（林辰卡）落实：
  - 再次发起审计（重跑）时，若上一次审计为 UNDECIDED 且有 unknown 项：
    - 允许直接重跑（视为「补齐证据路径」，run 内容/证据变化由模型重新判定）；
    - 或请求携带 `skip_confirmations: [{item_id, reason}]`（用户确认跳过的 unknown 项），后端持久化到 `core_eeat.skip_confirmations`（含 confirmed_by/confirmed_at）——**留痕不改变 run/scorer 输出**（unknown 仍是 unknown、分数仍不出现），只作为人工知悉的证据登记；
  - `skip_confirmations` 在前端审核页展示，供人审参考。

---

## 8. 独立配额方案

### 8.1 新 feature：`core_eeat_audit`（禁止复用 `eeat_analyze`）

- `QuotaFeature`（`backend/services/quota_engine.py:111-125`）新增：
  ```python
  CORE_EEAT_AUDIT = "core_eeat_audit"   # CORE-EEAT 80 项发布审计（独立配额，F 复用 eeat_analyze）
  ```
- **禁止**在 CORE-EEAT 路径上引用 `EEAT_ANALYZE = "eeat_analyze"`（后端任务 grep 自证：CORE-EEAT 服务/路由/测试代码不出现 `eeat_analyze` 扣费）。
- feature 中文名映射（两处）：
  - `backend/services/resource_quota_service.py:53-71` `FEATURE_NAMES_CN` 增加 `"core_eeat_audit": "CORE-EEAT 审计"`；
  - `backend/routers/quota.py:27-36` `QUOTA_FEATURE_LABELS` 增加 `QuotaFeature.CORE_EEAT_AUDIT: "CORE-EEAT 审计"`。

### 8.2 限额表落点（两处）

**① `quota_engine._DEFAULT_PLAN_LIMITS`（`quota_engine.py:133-184`）** 各 plan 增加（建议初值，与 `eeat_analyze` 现状对齐）：

| plan | `core_eeat_audit` 默认兜底 | 备注 |
|------|------------------------|------|
| free | 2 | 建议值 |
| pro | -1 | 不限 |
| agency | -1 | 不限 |
| enterprise | -1 | 不限 |

**② 仓库根 `pricing.json` `quota_features`（L327-386）**：
- `enum`（L329-339）追加 `"core_eeat_audit"`；
- `by_plan` 四 plan（L341-384）各追加 `"core_eeat_audit": <值>`。建议初值 `free: 2`、`pro/agency/enterprise: -1`；**具体数值以定价方（PM/Daniel 口径）定稿为准**——`pricing.json` 是定价唯一事实源，`quota_engine._load_pricing_derived_limits`（L187-226）会自动以非 null 值覆盖默认表。若定价方未定稿，先用建议值并在实现报告与 NOTICE 注明「待定价确认」。

> 加载路径无需新代码：`_load_pricing_derived_limits` 已按 feature 键通用派生；只要 `quota_features.by_plan` 里出现 `core_eeat_audit`，限额自动生效。

### 8.3 扣费与退款挂载点

- **审计 API**：`require_quota(QuotaFeature.CORE_EEAT_AUDIT, mode="manual")`（`quota_middleware.py` 依赖工厂）：
  - 进入端点后先做 §4.4 runtime 可用性探测：
    - **不可用（#3）** ⇒ **不调用 `quota.consume()`**（未成功提供服务），返回带 `core_eeat`（NOT_SCORED/BLOCKED + `runtime_error`）的 200 响应（或按产品口径返 503 `GEO_CORE_EEAT_RUNTIME_UNAVAILABLE`——**推荐 200 + NOT_SCORED 落库**，与验收 B「只产出 NOT_SCORED」一致）；
    - **可用** ⇒ `await quota.consume()` 后执行审计。
  - **端点抛异常（审计执行失败/落库失败等）** ⇒ `require_quota` yield 依赖异常路径（`quota_middleware.py:221-232`）自动 `refund()`（幂等 `_refunded` 已防双退；429 不退）。
  - **审计成功返回（无论 SHIP/FIX/BLOCK/UNDECIDED/NOT_SCORED）** ⇒ 不退款（服务已提供结论；结论好坏不退款，与 GEO_SCORE 等分析类语义一致）。
- 由此「失败退配额」两条路径都已覆盖：runtime 不可用（未扣）、执行异常（依赖自动退）。**新增配额测试**：
  1. 正常审计成功 ⇒ 扣 1；
  2. 超配额 ⇒ 429 `QUOTA_EXCEEDED`；
  3. 审计端点抛 5xx（如 scorer 超时）⇒ 配额退回（断言 usage 恢复）；
  4. runtime 不可用 ⇒ 未扣费（断言 usage 不变）。

---

## 9. 80 项观察的产出方式（证据契约）

### 9.1 判定责任划分

- **谁判定**：本系统后端新增 `CoreEeaTAuditService`，通过现有 LLM 适配层（参照 `geo_generation_worker.py:103` 的 `GEOGenerationService(adapter=make_generation_adapter())` 模式）调用模型，**逐项**依据 `core-eeat-benchmark.md` 的项标准 + 证据池判定状态。
- **权重的可执行来源**：`framework-catalog.json` 的 `profiles[<profile>].dimensions`（如 product-review 的 C0.1/O0.1/R0.15/E0.2/Exp0.2/Ept0.05/A0.05/T0.15）。**任何代码/提示不得修改、重新分配、重归一化这些权重**；分数只由 scorer 计算。
- **谁不判定**：本系统不写任何计分逻辑、不写任何「项 → 分」的换算（换算在 scorer 内部）。

### 9.2 run 装配流程

1. **声明**（SKILL.md L66-76）：`profile`/`content_type`/`market`/`target`/`observed_at`（证据冻结日）+ `publication_state`。content_type 从资产/版本元数据映射；无法安全推断时默认 `blog-post` 或要求用户显式声明（产品口径：不得「挑分高的 profile」）。
2. **证据池**：正文内容、标题、结构化字段（facts/entities/faq…）、知识快照（`GEOKnowledgeSnapshot.member_manifest` 事实与来源）、来源 URL/修订记录（evaluate 同款输入）。
3. **逐项判定**（80 项）：模型对每项输出 `state` + `reason`；`pass/partial/fail` 必须附 `evidence{type, source, observed_at, confidence}`；判不了的适用项 → `unknown` + gap 理由；仅 catalog conditional 项（§3.3.4 列表）且条件不满足 → `na` + 理由。
4. **证据字段来源**：
   - `type`：`measured`（正文/快照直接观察）、`calculated`（可复现换算）、`user-provided`（用户提交未经独立核验）、`estimated`（模型假设/推断）、`proxy`（相邻信号）；
   - `source`：正文段落/版本/快照事实 ID/URL；
   - `observed_at`：≤ run 的 `observed_at`（**晚于观察日的证据无效**）；
   - `confidence`：`high/medium/low`（描述证据可靠性，不是「审计者热情」）。
5. **调用 scorer**：run JSON 写临时文件 → `rubric-score.py score`（§5.3）。
6. **落库**：`core_eeat`（§6.1）+ `_apply_core_eeat_to_report`（§7.2）。

### 9.3 缺证据 → unknown 的规则（验收 6）

- 适用项证据不足 ⇒ `unknown`（不视为 partial/fail），size 无分、不参与分母之外的计算；
- **不得为了凑分而**：把 unknown 改判、对 unknown 重新分配权重（无 renormalization）、把 na 当 unknown 的兜底（na 仅在 catalog conditional 下合法且必须给理由）、挑 profile 提高分数；
- 单测固化：含 1 个 unknown 的 run ⇒ `NOT_SCORED`/`UNDECIDED` 且无分数；`na` 项必须声明于 catalog conditional 集。

---

## 10. 既有接口改动点清单（后端实现指引）

| 文件 | 位置 | 改动 |
|------|------|------|
| `backend/schemas/geo_trusted.py` | `GEOErrorCode` L23-56 | 新增 `GEO_CORE_EEAT_BLOCKED`（+可选 `GEO_CORE_EEAT_UNDECIDED`/`GEO_CORE_EEAT_RUNTIME_UNAVAILABLE`） |
| `backend/services/quota_engine.py` | `QuotaFeature` L111-125；`_DEFAULT_PLAN_LIMITS` L133-184 | 新增 `CORE_EEAT_AUDIT`；四 plan 默认值 |
| `pricing.json` | `quota_features.enum` L329-339；`by_plan` L340-385 | 追加 `core_eeat_audit`（数值以定价为准） |
| `backend/services/resource_quota_service.py` | `FEATURE_NAMES_CN` L53-71 | `"core_eeat_audit": "CORE-EEAT 审计"` |
| `backend/routers/quota.py` | `QUOTA_FEATURE_LABELS` L27-36 | 同上中文名 |
| `backend/services/geo_asset_review_service.py` | `submit_for_review` L33-49 | BLOCK 显式否决（§7.2） |
| `frontend/src/views/GEO/components/AssetWorkspace.vue` | 质量门列 L74-85 | 增加 CORE-EEAT 徽标（SHIP/FIX/BLOCK/UNDECIDED/NOT_SCORED），不渲染「通过/失败」误导态（§12.3） |
| 前端审核对话框 | 审核页 | 展示 `core_eeat.fix_items` 与 `veto_items_failed`、`skip_confirmations` |

**新增文件（建议）**：
- `backend/services/core_eeat_audit_service.py`（审计服务：探测 vendor → 装配 run → 调 scorer → 落库 + 联动 overall_passed）
- `backend/routers/core_eeat_audit.py`（或并入 `geo_promotion_business.py`）——审计 API
- `backend/vendor/aaron-marketing-skills-v20.2.0/`（§4）
- `backend/tests/test_core_eeat_audit.py`（字段、判定、配额、NOT_SCORED 自证）

**不动的文件**：`geo_quality_gate_service.py`（四门/`evaluate`）、`geo_generation_worker.py`（调用点）、`geo_asset_review_service.py` 除 submit_for_review 外、`geo_promotion_business.py` 现有端点（仅新增审计端点）。

---

## 11. 边界（不做清单）

| # | 不做 | 依据 |
|---|------|------|
| 1 | 不改写/替换原四门 `fact_consistency`/`source_coverage`/`prohibited_claim`/`geo_structure` | 林辰卡 + 验收 |
| 2 | 不替换 `/geo/eeat` + `EEATAnalyzer`（启发式四维、阈值 60） | 并存门禁 |
| 3 | 不做 `geo-content-optimizer` / `serp-markup-builder` | 林辰卡「本窗口明确不跟」 |
| 4 | 不装 120 个技能、不用 `npx skills add` 当产品接入 | vendoring 唯一通道 |
| 5 | 不合 main、不建/推 release、不改 Railway/生产面板 | 无生产部署；合 main 走林辰门禁 |
| 6 | 不自动写审计结论进已发布正文 | 审计结论只存 quality_report |
| 7 | 不自动批准/发布（approve/publish 保持人工） | 现状流程 |
| 8 | 不为了「跑通」编造分数、跳过 scorer、把 NOT_SCORED 降级成数字、放宽原四门 | 验收 F 硬约束 |

---

## 12. API 与文案口径

### 12.1 新审计 API（建议）

```
POST /assets/{asset_id}/versions/{version_id}/core-eeat-audit
Authorization: Bearer <token>
Content-Type: application/json
Body: {
  "profile": "product-review",           // 可选，默认按 content_type 映射
  "content_type": "product-review",       // 可选
  "market": "us",                         // 可选，默认 us
  "skip_confirmations": [                 // 可选：上次 UNDECIDED 后用户确认跳过的 unknown 项
    {"item_id": "CORE-EEAT-T04", "reason": "本内容无任何付费/联盟关系"}
  ]
}
成功: 200 { success: true, data: { core_eeat: {...§6.1 字段...} } }
配额: 扣 core_eeat_audit × 1（manual 模式；runtime 不可用不扣）
```

- 响应中的 `core_eeat` 与落库到 `quality_report.core_eeat` 一致（不额外包装）。
- 送审/审核/发布 API 的响应 schema 不需要新字段（前端从 `quality_report.core_eeat` 读取）；若送审被 BLOCK 拒，错误响应携带 `error_code: GEO_CORE_EEAT_BLOCKED`。

### 12.2 对外文案硬性要求（验收 8）

1. 审计 API 文档/OpenAPI summary/description 必须写明：**「CORE-EEAT 审计为内容质量质检摘要，不保证排名或 AI 引用；本审计不构成对搜索结果、引用或流量的任何承诺。」**（上游 scoring-semantics §1 advisory boundary）
2. 前端展示「质量门」列与任何 CORE-EEAT 徽标/文案不得出现「提升排名」「保证被 AI 引用」等承诺性表述；分数仅作为质检摘要。
3. 审计结论（`core_eeat`）**不自动写入已发布正文**；代码路径上不存在对已发布版本 content 的自动改写（现状 `publish_asset` 只改状态，不改 content）。
4. **高风险领域（医疗/法律/金融等 YMYL）**：审计只审证据与表述（对应 T08 等项的披露/免责声明证据），**不得伪造专家审阅**（不要生成「经 XX 专家审核」这类声明）；对外文案不宣称专家背书。

### 12.3 前端取字段指引

- 质量门徽标（`AssetWorkspace.vue` L74-85 扩展）：`row.quality_report.overall_passed` 保持（四门+BLOCK 联动后的终值）；新增 CORE-EEAT 徽标读 `row.quality_report.core_eeat`：
  - `verdict=SHIP && score_state=SCORED` → 绿色「SHIP · 可送审（仍需人审）」
  - `verdict=FIX` → 橙色「FIX · 有修复项」+ 展开 `fix_items`
  - `verdict=BLOCK` → 红色「BLOCK · 禁止送审」+ `veto_items_failed`（C01/R10/T04 限定）
  - `verdict=UNDECIDED / score_state=NOT_SCORED` → 灰色「未出分 · 需补齐证据或人工检视」（**不得渲染通过态**，若有 `runtime_error` 显示「审计暂不可用」）
  - 无 `core_eeat` → 不显示该徽标（或显示「未审计」）
- 审核对话框：展示 `core_eeat.fix_items` 与 `skip_confirmations`，供人审决策。

---

## 13. ADR

### ADR-001: vendoring 钉死 v20.2.0（含 NOTICE 补写）
- **状态**: 已接受（本方案定稿）
- **背景**: 上游是 Claude Code / agent host 契约；运行时拉可变 `main` 违反可复现性；Apache-2.0 要求保留版权与 NOTICE。
- **决策**: `backend/vendor/aaron-marketing-skills-v20.2.0/` 存放 §4.2 清单；上游文件逐字未改（sha256 锁定）；补写本地 `NOTICE`/`README.vendored.md`；运行时只读仓库内副本。
- **后果**: 可复现、许可合规；升级需人工换目录并回归。

### ADR-002: CORE-EEAT 走独立审计 API + 独立配额 feature
- **状态**: 已接受
- **背景**: 80 项模型判定成本/时延高，与四门确定性规则机制不同；禁止默默消耗 `eeat_analyze`。
- **决策**: 新增 `POST /assets/{id}/versions/{vid}/core-eeat-audit` + `QuotaFeature.CORE_EEAT_AUDIT=core_eeat_audit`；结果独立字段写入 `quality_report.core_eeat`；不并入生成 worker。
- **后果**: 门禁路径清晰、配额可计量可退款、原四门与 `/geo/eeat` 完全不动。

### ADR-003: 送审口径——BLOCK 否决 / FIX 放行留痕 / UNDECIDED 不拦不放行
- **状态**: 已接受
- **背景**: 验收要求 BLOCK 禁送审、FIX 允许送审但需展示修复项、UNDECIDED 不算失败但不得当 SHIP。
- **决策**: 判定表 §7.1；BLOCK → `overall_passed=false`+`GEO_CORE_EEAT_BLOCKED` 且 submit_for_review 显式优先否决；FIX/UNDECIDED 不改 `overall_passed`；UNDECIDED 默认放行但前端展示提示且任何自动批准/发布路径不存在；skip_confirmations 留痕不篡改分数。
- **后果**: 兼容既有流程（未审计/UNDECIDED 不阻塞送审），同时满足「不得当 SHIP」「不得自动批准/发布」；强制审计为未来产品开关（§15）。

### ADR-004: 分数唯一来源 = rubric-score.py（禁止编造）
- **状态**: 已接受
- **背景**: 上游 fail-closed 语义 + 验收「禁止编造分数」。
- **决策**: 本系统唯一分数来源是 vendored scorer 子进程 stdout；NOT_SCORED 的 raw/final 键缺省；runtime 不可用按 #3 处理且不扣配额；测试自证「改坏 scorer 路径 → 只有 NOT_SCORED、无数字」。
- **后果**: 无假结论路径；审计结论可复现（run + scorer_output 保留）。

---

## 14. 技术风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| 80 项模型判定成本/时延高 | 审计慢、成本高 | 独立配额限频（core_eeat_audit）；审计 API 同步执行但 scorer 纯计算快；模型阶段超时/重试由后端控制；后续可异步化（本方案不做） |
| vendor 许可证合规 | Apache-2.0 要求 | LICENSE 逐字保留 + NOTICE/README 补写；sha256 锁文件 |
| runtime 不可用（无 python3、缺文件、网络无关） | 审计不可执行 | §4.4 探测 + §5.2 #3 降级：NOT_SCORED/BLOCKED、不扣配额、不 crash 主服务 |
| **编造分数风险** | 假门禁结论 | ADR-004 唯一分数来源 + 自证测试 + 代码 review 禁兜底分 |
| UNDECIDED 被前端误显示为通过 | 误导用户 | §12.3 徽标映射硬编码，单测/快照测试覆盖 |
| BLOCK 送审被绕过（旧数据 direct DB 写） | 门禁失效 | submit_for_review 显式 BLOCK 检查（§7.2 兜底） |
| pricing.json 数值未定稿 | 配额语义漂移 | pricing.json 是定价唯一事实源；先用建议值并注明「待定价确认」；一致性测试（`backend/tests/test_pricing_consistency.py` 体系）覆盖 |

---

## 15. 待确认 / 未核实事项

1. **`core_eeat_audit` 数值**（free=2 / pro=-1 / agency=-1 / enterprise=-1）为架构建议初值，**需定价方（PM/Daniel 口径）定稿**后写入 `pricing.json`；在定稿前后端任务可先用建议值并在实现报告标注。
2. **强制审计开关**：本方案默认「UNDECIDED/未审计不阻塞送审」（兼容现状）。若产品要求「送审前必须完成 CORE-EEAT 且不得为 UNDECIDED」，需产品/指挥官明示，另加 feature flag（本方案预留判定表结构，不加开关）。
3. **未逐行核实的上游文件**：`references/runtime-invocation.md`、`references/auditor-runtime.md`、`references/framework-catalog.schema.json`（schema 文件存在，未逐行阅读其内容）、`references/audit-artifact.schema.json`、`scripts/validate-audit-artifact.py` 等——这些**不在**本方案 vendoring 必需清单（除 framework-catalog.schema.json 标记为可选）。若后端任务需要 artifact 持久化验证，再评估是否 vendor 后两者。
4. **BLOCK + NOT_SCORED 的展示**：veto≥2 且仍有 unknown 时，scorer 输出 `DONE/BLOCK/NOT_SCORED`（runbook L112）。本方案判定表已覆盖（verdict=BLOCK → 禁送审）；前端徽标按 verdict 优先渲染（BLOCK 红色），score_state 展示「未出分」小字。
5. 本方案文档**不 commit 到 develop**（只写文件入 `workspace/t_99b14441/`）；是否入库由后端任务 `t_6fee22e1` 决定。

---

## 附：本方案引用的现码基线（复核于 develop tip `1e94c2ce`）

| 文件 | 关键位置（行号） |
|------|-----------------|
| `backend/services/geo_quality_gate_service.py` | `GEOQualityGateService` L42；`evaluate()` L47-83；`gates` L62-67；`overall_passed` L68；失败写 L76-82；`QualityReport` L30-39 |
| `backend/services/geo_asset_review_service.py` | `submit_for_review` L33-49；否决 L40-43；`AssetReviewError` L17-23；`review_version` L51-107；`publish_asset` L114-125 |
| `backend/services/quota_engine.py` | `QuotaFeature` L111-125；`_DEFAULT_PLAN_LIMITS` L133-184；`_load_pricing_derived_limits` L187-226；`_DERIVED_PLAN_LIMITS` L230；`_load_plan_limits` L233-251；`consume_or_raise` L662-682；`refund` L684-725 |
| `backend/workers/geo_generation_worker.py` | `_process_job` L57-135；`GEOQualityGateService()` L110；`evaluate` 调用 L111-115；`complete_success` L127 |
| `backend/routers/geo_promotion_business.py` | `POST /assets/{asset_id}/review-submissions` L200-224；`AssetReviewError` → 404/409 映射 L211-214；`POST /asset-versions/{version_id}/reviews` L227-255 |
| `backend/middleware/quota_middleware.py` | `QuotaInfo` L57-115（`refund` 幂等 `_refunded` L84、L102-115）；`require_quota` L122-234（auto 扣费 L193-216；yield 异常退款 L221-232）；`check_quota` L241-271 |
| `backend/services/resource_quota_service.py` | `FEATURE_NAMES_CN` L53-71（`eeat_analyze` L70） |
| `backend/routers/quota.py` | `QUOTA_FEATURE_LABELS` L27-36 |
| `backend/schemas/geo_trusted.py` | `GEOErrorCode` L23-56 |
| `frontend/src/views/GEO/components/AssetWorkspace.vue` | 质量门列 L74-85（读 `row.quality_report.overall_passed` L77-81） |
| `pricing.json` | `quota_features` L327-386（enum L329-339；by_plan L340-385） |