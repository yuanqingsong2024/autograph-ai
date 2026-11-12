# README.vendored.md — content-quality-auditor (CORE-EEAT) 钉死副本

## 来源

- 上游仓库: `https://github.com/aaron-he-zhu/aaron-marketing-skills`
- 钉死 tag: **`v20.2.0`**
- 许可证: **Apache-2.0**（`LICENSE` 全文逐字保留，202 行）
- 下载来源（固定 tag，非可变 main）:
  `https://codeload.github.com/aaron-he-zhu/aaron-marketing-skills/tar.gz/refs/tags/v20.2.0`
- tarball sha256: `d58a12de58827161337f32ab0760cc9d6e3c033c0a72a709f4a8a2d5e43c36cf`
- Vendoring 日期: **2026-11-12**（Asia/Shanghai）
- 上游文件 sha256 清单: `MANIFEST.sha256`（`shasum -a 256 -c MANIFEST.sha256` 可校验）

## Vendored 文件（全部逐字未改）

| 相对路径 | 说明 |
|---------|------|
| `LICENSE` | 上游 Apache-2.0 全文（逐字保留） |
| `seo-geo/tune/content-quality-auditor/SKILL.md` | 技能契约（口径锚点文档；本系统**不**把 SKILL.md 当运行入口） |
| `references/auditor-runbook.md` | 审计 runbook |
| `references/scoring-semantics.md` | 计分语义 |
| `references/core-eeat-benchmark.md` | CORE-EEAT 80 项基准 |
| `references/framework-catalog.json` | 可执行目录（catalog_version=20.2.0） |
| `references/framework-catalog.schema.json` | catalog 校验 schema（供测试/自检） |
| `references/audit-run.schema.json` | run 输入结构 schema |
| `scripts/rubric-score.py` | 确定性计分器（唯一分数来源；本系统只作子进程调用） |

## 本地新增文件（非上游）

- `NOTICE` — Apache-2.0 §4(d) 归属说明（上游 v20.2.0 无 NOTICE，本地补写）
- `README.vendored.md` — 本说明
- `MANIFEST.sha256` — 上游文件 sha256 清单（启动自检/审计用）

## 修改记录

- **上游文件改动: 无**（全部逐字未改，sha256 与 tarball 原件一致）。
  若未来必须改动上游文件，必须在此逐项列出改动内容与理由，并同步更新
  `NOTICE` 与 `MANIFEST.sha256`。

## 运行时定位规则（钉死，禁止拉可变 main）

- 本副本由 `backend/services/core_eeat_audit_service.py` 只读定位：
  `Path(__file__).resolve().parents[1] / "vendor" / "aaron-marketing-skills-v20.2.0"`
  （`backend/services/` 上两级即 `backend/`），可用环境变量
  `CORE_EEAT_VENDOR_ROOT` 覆盖。
- **禁止**任何运行时 `git clone` / `git fetch` / 拉取 `main` / `npx skills add` /
  可变远端引用。代码中不得出现 `main` 分支引用。
- `rubric-score.py` 依赖 `references/` 的相对布局（`ROOT = dirname(dirname(__file__))`
  + `DEFAULT_CATALOG = ROOT/references/framework-catalog.json`），**不得平铺打散**。
- 可用性探测（失败 ⇒ runtime 不可用 ⇒ `NOT_SCORED`/`BLOCKED` 降级，绝不 crash 主服务、绝不编造分数）：
  1. 目录存在；
  2. `scripts/rubric-score.py`、`references/framework-catalog.json`、
     `references/audit-run.schema.json`、`LICENSE`、
     `seo-geo/tune/content-quality-auditor/SKILL.md` 均存在；
  3. 可选：`python3 scripts/rubric-score.py check-catalog` 通过。

## 升级流程（未来升版时执行）

1. 人工下载新 tag tarball（例：`https://codeload.github.com/aaron-he-zhu/aaron-marketing-skills/tar.gz/refs/tags/v20.3.0`）；
2. 核验 tarball sha256；解压；
3. 核对本目录上游文件清单 → 替换对应文件（逐字）；
4. 更新 `MANIFEST.sha256`、`NOTICE`（版本号）、本文件（版本号/日期/改动记录）；
5. 跑 `python3 scripts/rubric-score.py check-catalog` + 复现三类结果
   （一票 FIX 封顶 59 / 二票 BLOCK 无 final / 缺证据 UNDECIDED 无分数）+ 全量后端测试。